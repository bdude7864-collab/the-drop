// THE DROP - the head lamp in play. See TDHeadLampComponent.h.
#include "Gear/TDHeadLampComponent.h"

#include "Body/TDColdComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Cast/TDHumanComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/TextureLightProfile.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Inventory/TDCraftingComponent.h"
#include "Inventory/TDInventoryComponent.h"
#include "Inventory/TDWorkbenchActor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Kismet/GameplayStatics.h"
#include "Playtest/TDPlaytestLogComponent.h"
#include "Rope/TDRopeRay.h"
#include "Sound/SoundBase.h"
#include "UObject/UObjectIterator.h"

#define LOCTEXT_NAMESPACE "TDHeadLamp"

namespace
{
	constexpr float LampCandelaPerLumen = 6.4f;     // IES_TD_HeadLamp peak candela per lumen
	constexpr float RedCandelaPerLumen = 0.41f;     // a cone of 52 degrees to each side
	constexpr float HandGlowShare = 0.034f;         // of the beam's candela: about a sixth of what the beam gives the hands
	constexpr float ReactiveFullDistanceCm = 250.f; // 2.5 m: full output at or past this range
	constexpr float ReactiveMinShare = 0.12f;       // closest reactive dim floor
	constexpr float FaceFullDistanceCm = 500.f;     // somebody's face takes the full beam only from here on: nearer it would burn out
	// what is left of the beam for a face at arm's length
	TAutoConsoleVariable<float> CVarFace(TEXT("TD_LampFace"), 0.05f, TEXT("How far the head lamp goes down for a face at arm's length: a share of its light."));
	// lux times exposure: what the eye, as far as it is open, takes from things at arm's length and from people he talks to before they burn out (td_ue_lamp_near.py)
	TAutoConsoleVariable<float> CVarArm(TEXT("TD_LampArm"), 3.2f, TEXT("How bright the head lamp makes what is at arm's length, at the most."));
	TAutoConsoleVariable<float> CVarTalk(TEXT("TD_LampTalk"), 6.f, TEXT("How bright the head lamp makes what is 1.4 to 1.8 m away, at the most."));
	constexpr float FaceInBeamDeg = 14.f;           // as long as it is this near to the middle of the beam
	constexpr float FaceOffBeamDeg = 40.f;
	constexpr float ReactiveTraceHz = 10.f;         // 10 traces a second along the view
	constexpr float ReactiveEaseRate = 10.f;        // ~95 % settled in 0.3 s

	const TCHAR* LampModeName(TD::Gear::LampMode M)
	{
		return M == TD::Gear::LampMode::White ? TEXT("white") : M == TD::Gear::LampMode::Red ? TEXT("red") : TEXT("off");
	}
}

UTDHeadLampComponent::UTDHeadLampComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	ClickSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Craft/S_TD_Lamp_Switch.S_TD_Lamp_Switch"));
	SwapSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Craft/S_TD_Lamp_Swap.S_TD_Lamp_Swap"));
	WhiteLightProfile = FSoftObjectPath(TEXT("/Game/TheDrop/Gear/IES_TD_HeadLamp.IES_TD_HeadLamp"));
	NearLightFunction = FSoftObjectPath(TEXT("/Game/TheDrop/Gear/M_TD_LampNear.M_TD_LampNear"));
	HandLightFunction = FSoftObjectPath(TEXT("/Game/TheDrop/Gear/M_TD_LampHands.M_TD_LampHands"));
}

void UTDHeadLampComponent::BeginPlay()
{
	Super::BeginPlay();
	AActor* Owner = GetOwner();
	Inventory = Owner->FindComponentByClass<UTDInventoryComponent>();
	Injury = Owner->FindComponentByClass<UTDInjuryComponent>();
	Chill = Owner->FindComponentByClass<UTDColdComponent>();
	PlaytestLog = Owner->FindComponentByClass<UTDPlaytestLogComponent>();
	Crafting = Owner->FindComponentByClass<UTDCraftingComponent>();
	Camera = Owner->FindComponentByClass<UCameraComponent>();
	WhiteProfile = Cast<UTextureLightProfile>(WhiteLightProfile.TryLoad());

	// On the front of the helmet, a few centimetres above and ahead of the eyes, looking where you look.
	USceneComponent* Head = Camera != nullptr ? static_cast<USceneComponent*>(Camera.Get()) : Owner->GetRootComponent();
	Beam = NewObject<USpotLightComponent>(Owner, TEXT("TDHeadLampBeam"));
	Beam->SetMobility(EComponentMobility::Movable);
	Beam->SetupAttachment(Head);
	Beam->SetRelativeLocation(FVector(2.f, 0.f, 10.f));   // M_TD_LampNear reckons with this place
	Beam->IntensityUnits = ELightUnits::Lumens;
	Beam->Intensity = 0.f;
	Beam->CastShadows = true;
	Beam->SourceRadius = 1.5f;
	Beam->SpecularScale = 0.75f;   // the lens is wider than that: bright metal at arm's length must not turn white
	Beam->VolumetricScatteringIntensity = 0.6f;   // a beam you can see in the haze and the dust
	if (UMaterialInterface* Near = Cast<UMaterialInterface>(NearLightFunction.TryLoad()))
	{
		BeamLook = UMaterialInstanceDynamic::Create(Near, this);
		Beam->SetLightFunctionMaterial(BeamLook);   // the gloves and the rope keep their colour at arm's length
		Beam->bAllowMegaLights = false;             // lamps that are done by rays (the deck of 2.1) know no light function that asks for the place, and would burn his gloves out
	}
	LampNumbers = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/TheDrop/Gear/MPC_TD_Lamp.MPC_TD_Lamp"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	Beam->RegisterComponent();

	// A hand beside the beam gets light back from the walls, your jacket and the helmet's rim. Without it, it is a black hole in the
	// picture. This light stands behind the eyes, reaches only what is in your hands (lighting channel 1) and casts no shadow.
	HandGlow = NewObject<UPointLightComponent>(Owner, TEXT("TDHandGlow"));
	HandGlow->SetMobility(EComponentMobility::Movable);
	HandGlow->SetupAttachment(Head);
	HandGlow->SetRelativeLocation(FVector(-90.f, 0.f, 45.f));   // so far back that the shoulder gets little more than the hands
	HandGlow->IntensityUnits = ELightUnits::Candelas;
	HandGlow->Intensity = 0.f;
	HandGlow->AttenuationRadius = 260.f;
	HandGlow->SourceRadius = 15.f;
	HandGlow->SpecularScale = 0.3f;
	HandGlow->IndirectLightingIntensity = 0.f;
	HandGlow->VolumetricScatteringIntensity = 0.f;
	HandGlow->CastShadows = false;
	HandGlow->LightingChannels.bChannel0 = false;
	HandGlow->LightingChannels.bChannel1 = true;
	if (UMaterialInterface* Hands = Cast<UMaterialInterface>(HandLightFunction.TryLoad()))
	{
		HandLook = UMaterialInstanceDynamic::Create(Hands, this);
		HandGlow->SetLightFunctionMaterial(HandLook);
		HandGlow->bAllowMegaLights = false;
	}
	HandGlow->RegisterComponent();

	// Unbound low-priority post-process volume on the body so Eli's eye metering applies everywhere while any level
	// APostProcessVolume (default priority 0+) still wins on every setting it overrides.
	EyePostProcess = NewObject<UPostProcessComponent>(Owner, TEXT("TDEyeExposure"));
	EyePostProcess->SetupAttachment(Owner->GetRootComponent());
	EyePostProcess->bUnbound = true;
	EyePostProcess->Priority = -100.f;
	EyePostProcess->RegisterComponent();
	ConfigureEye();

	ApplyUpgrades();
	UE_LOG(LogTemp, Display, TEXT("[TD lamp] ready: IES %s, darkest EV %.2f"),
		WhiteProfile != nullptr ? *WhiteProfile->GetName() : TEXT("none (cone fallback)"), DarkestExposureEV);
}

void UTDHeadLampComponent::ConfigureEye()
{
	if (Camera != nullptr)
	{
		// Clear camera-level override so level post-process volumes win over EyePostProcess where they set something.
		Camera->PostProcessSettings.bOverride_AutoExposureMinBrightness = false;
	}
	if (EyePostProcess == nullptr)
	{
		return;
	}
	FPostProcessSettings& S = EyePostProcess->Settings;
	S.bOverride_AutoExposureMethod = true;
	S.AutoExposureMethod = AEM_Histogram;
	S.bOverride_AutoExposureLowPercent = true;
	S.AutoExposureLowPercent = 70.f;
	S.bOverride_AutoExposureHighPercent = true;
	S.AutoExposureHighPercent = 97.f;
	S.bOverride_AutoExposureSpeedUp = true;
	S.AutoExposureSpeedUp = 4.f;
	S.bOverride_AutoExposureSpeedDown = true;
	S.AutoExposureSpeedDown = 1.2f;
	S.bOverride_AutoExposureMinBrightness = true;
	S.AutoExposureMinBrightness = DarkestExposureEV;
	S.bOverride_LocalExposureHighlightContrastScale = true;
	S.LocalExposureHighlightContrastScale = 0.65f;
	S.bOverride_LocalExposureShadowContrastScale = true;
	S.LocalExposureShadowContrastScale = 0.85f;
}

void UTDHeadLampComponent::SetDarkestExposure(float EV)
{
	DarkestExposureEV = EV;
	ConfigureEye();
}

void UTDHeadLampComponent::ApplyUpgrades()
{
	const TD::Craft::LampTuning T = TD::Craft::LampFor(TDBench::Finished(this));
	const TD::Gear::LampSpec Base;
	Lamp.Spec.WhiteLumens = Base.WhiteLumens * T.WhiteLumens;
	Lamp.Spec.RedLumens = Base.RedLumens * T.RedLumens;
	Lamp.Spec.CellSecondsWhite = Base.CellSecondsWhite * T.CellLife;
	Lamp.Spec.CellSecondsRed = Base.CellSecondsRed * T.CellLife;
	WhiteReach = static_cast<float>(T.WhiteReach);
	RedReach = static_cast<float>(T.RedReach);
	ApplyMode();
}

void UTDHeadLampComponent::Flicker(float DurationSeconds)
{
	FlickerLeft = FMath::Max(FlickerLeft, DurationSeconds);
}

void UTDHeadLampComponent::SetSuppressedForSleep(bool bAsleep)
{
	bSuppressedForSleep = bAsleep;
}

void UTDHeadLampComponent::ApplyMode()
{
	if (Beam == nullptr)
	{
		return;
	}
	if (HandGlow != nullptr)
	{
		HandGlow->SetLightColor(Lamp.GetMode() == TD::Gear::LampMode::Red ? RedColour : WhiteColour);
	}
	if (Lamp.GetMode() == TD::Gear::LampMode::Red)
	{
		// A wide, short, dim flood without the IES profile: enough to find your feet.
		Beam->SetIESTexture(nullptr);
		Beam->SetUseIESBrightness(false);
		Beam->SetIntensityUnits(ELightUnits::Lumens);
		Beam->SetLightColor(RedColour);
		Beam->SetInnerConeAngle(25.f);
		Beam->SetOuterConeAngle(52.f);
		Beam->SetAttenuationRadius(700.f * RedReach);
	}
	else if (WhiteProfile != nullptr)
	{
		Beam->SetIESTexture(WhiteProfile);
		Beam->SetUseIESBrightness(false);
		Beam->SetIntensityUnits(ELightUnits::Candelas);
		Beam->SetLightColor(WhiteColour);
		Beam->SetInnerConeAngle(60.f);
		Beam->SetOuterConeAngle(68.f);
		Beam->SetAttenuationRadius(4000.f * WhiteReach);
	}
	else
	{
		// Fallback cone if IES_TD_HeadLamp is absent.
		Beam->SetIESTexture(nullptr);
		Beam->SetUseIESBrightness(false);
		Beam->SetIntensityUnits(ELightUnits::Lumens);
		Beam->SetLightColor(WhiteColour);
		Beam->SetInnerConeAngle(12.f);
		Beam->SetOuterConeAngle(38.f);
		Beam->SetAttenuationRadius(4000.f * WhiteReach);
	}
}

float UTDHeadLampComponent::MeasureReactiveTarget() const
{
	const UWorld* World = GetWorld();
	const AActor* Owner = GetOwner();
	if (World == nullptr || Owner == nullptr)
	{
		return 1.f;
	}
	FVector Start = FVector::ZeroVector;
	FVector Dir = FVector::ForwardVector;
	if (Camera != nullptr)
	{
		Start = Camera->GetComponentLocation();
		Dir = Camera->GetForwardVector();
	}
	else if (Beam != nullptr)
	{
		Start = Beam->GetComponentLocation();
		Dir = Beam->GetForwardVector();
	}
	else
	{
		Start = Owner->GetActorLocation();
		Dir = Owner->GetActorForwardVector();
	}
	float Share = 1.f;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDHeadLampReactive), false, Owner);
	FHitResult Hit;
	for (int32 I = 0; I < 8 && World->LineTraceSingleByChannel(Hit, Start, Start + Dir * (ReactiveFullDistanceCm + 50.f), ECC_Visibility, Params); ++I)
	{
		// the box of a prompt gives no light back: he may even stand in it, and the lamp went down to its least in the open
		const UPrimitiveComponent* What = Hit.GetComponent();
		if (TDRopeRay::IsOnlyForTheEye(What) && !What->IsA<UCapsuleComponent>())
		{
			Params.AddIgnoredComponent(What);
			continue;
		}
		Share = FMath::Clamp(Hit.Distance / ReactiveFullDistanceCm, ReactiveMinShare, 1.f);
		break;
	}
	DimmedBy = Share < 1.f ? Hit.GetActor() : nullptr;
	// People are lit so that their faces keep their features, however near they stand.
	const auto Spares = [&Share, &Start, &Dir](const FVector& What)
	{
		const FVector To = What - Start;
		const float Cm = static_cast<float>(To.Size());
		if (Cm < 1.f || Cm > FaceFullDistanceCm)
		{
			return;
		}
		const float Off = FMath::RadiansToDegrees(static_cast<float>(FMath::Acos(FMath::Clamp(FVector::DotProduct(To / Cm, Dir), -1.0, 1.0))));
		const float Lit = FMath::GetMappedRangeValueClamped(FVector2f(FaceInBeamDeg, FaceOffBeamDeg), FVector2f(1.f, 0.f), Off);
		Share = FMath::Min(Share, FMath::Lerp(1.f, FMath::Clamp(FMath::Square(Cm / FaceFullDistanceCm), FMath::Clamp(CVarFace.GetValueOnGameThread(), 0.f, 1.f), 1.f), Lit));
	};
	for (TObjectIterator<UTDHumanComponent> It; It; ++It)
	{
		FVector Face = FVector::ZeroVector;
		FRotator Look = FRotator::ZeroRotator;
		const AActor* Whose = It->GetOwner();
		if (It->GetWorld() != World || Whose == nullptr || Whose->IsHidden() || !It->GetFacing(0.f, 0.f, 0.f, Face, Look))
		{
			continue;
		}
		const float Before = Share;
		Spares(Face);
		if (Share < Before)
		{
			// Whoever stands behind a wall, or waits hidden for her scene, gets none of this light: nobody would understand why the lamp is dim.
			FCollisionQueryParams Past(SCENE_QUERY_STAT(TDHeadLampFace), false, Owner);
			Past.AddIgnoredActor(Whose);
			if (World->LineTraceTestByChannel(Start, Face, ECC_Visibility, Past))
			{
				Share = Before;
			}
			else
			{
				DimmedBy = Whose;
			}
		}
	}
	return Share;
}

FString UTDHeadLampComponent::WhyDim() const
{
	const AActor* What = DimmedBy.Get();
	return FString::Printf(TEXT("%s, gives %.2f of its light%s, darkest EV %.1f"), LampModeName(Lamp.GetMode()), ReactiveCurrent,
		What != nullptr ? *FString::Printf(TEXT(" because of %s, %.0f cm away"), *What->GetName(), FVector::Dist(What->GetActorLocation(), GetOwner()->GetActorLocation())) : TEXT(""),
		Lamp.GetMode() == TD::Gear::LampMode::White ? FMath::Max(DarkestExposureEV, WhiteLampExposureEV) : DarkestExposureEV);
}

void UTDHeadLampComponent::Cycle()
{
	if (IsSwapping() || (Injury != nullptr && Injury->IsDead()))
	{
		return;
	}
	SetMode(Lamp.Cycle());
}

void UTDHeadLampComponent::SetMode(TD::Gear::LampMode Mode)
{
	const bool bWasOff = Lamp.GetMode() == TD::Gear::LampMode::Off;
	Lamp.SetMode(Mode);
	ApplyMode();
	if (Mode == TD::Gear::LampMode::White)
	{
		ReactiveTarget = MeasureReactiveTarget();
		ReactiveTraceLeft = 1.f / ReactiveTraceHz;
		if (bWasOff)
		{
			ReactiveCurrent = ReactiveTarget;
		}
	}
	else
	{
		ReactiveTarget = 1.f;
		ReactiveCurrent = 1.f;
	}
	if (USoundBase* S = Cast<USoundBase>(ClickSound.TryLoad()))
	{
		UGameplayStatics::PlaySound2D(this, S, 0.7f);   // the switch on the lamp body, by your ear
	}
	if (Mode != TD::Gear::LampMode::Off)
	{
		Toast(Describe());
	}
	if (PlaytestLog != nullptr)
	{
		PlaytestLog->Mark(TEXT("lamp"), LampModeName(Mode));
	}
}

bool UTDHeadLampComponent::StartSwap(bool bFromPack)
{
	if (IsSwapping() || (bFromPack && (Inventory == nullptr || !Inventory->Consume(ETDItem::Battery, 1))))
	{
		return false;
	}
	ModeBeforeSwap = Lamp.GetMode() != TD::Gear::LampMode::Off ? Lamp.GetMode() : TD::Gear::LampMode::White;
	SwapLeft = static_cast<float>(Lamp.Spec.SwapSeconds);
	if (USoundBase* S = Cast<USoundBase>(SwapSound.TryLoad()))
	{
		UGameplayStatics::PlaySound2D(this, S, 0.8f);
	}
	return true;
}

float UTDHeadLampComponent::GetSwapProgress() const
{
	return IsSwapping() ? 1.f - SwapLeft / FMath::Max(static_cast<float>(Lamp.Spec.SwapSeconds), 0.01f) : 0.f;
}

FText UTDHeadLampComponent::Describe() const
{
	if (IsSwapping())
	{
		return LOCTEXT("Swapping", "SWAPPING THE CELL");
	}
	const TD::Gear::LampMode Mode = Lamp.GetMode();
	const FText ModeText = Mode == TD::Gear::LampMode::White ? LOCTEXT("White", "WHITE")
		: Mode == TD::Gear::LampMode::Red ? LOCTEXT("Red", "RED") : LOCTEXT("Off", "OFF");
	if (Lamp.IsDead())
	{
		return FText::Format(LOCTEXT("DeadCell", "LAMP {0}  ·  CELL DEAD"), ModeText);
	}
	const int32 Minutes = FMath::Max(1, FMath::RoundToInt(static_cast<float>(Lamp.SecondsLeft() / 60.0)));
	return FText::Format(LOCTEXT("Lamp", "LAMP {0}  ·  {1} %  ·  {2} MIN ON {3}"), ModeText,
		FMath::RoundToInt(static_cast<float>(Lamp.GetCharge() * 100.0)), Minutes,
		Mode == TD::Gear::LampMode::Red ? LOCTEXT("OnRed", "RED") : LOCTEXT("OnWhite", "WHITE"));
}

void UTDHeadLampComponent::Toast(const FText& Text) const
{
	if (UTDInteractionComponent* Interaction = GetOwner()->FindComponentByClass<UTDInteractionComponent>())
	{
		Interaction->ShowToast(Text, 2.f);
	}
}

void UTDHeadLampComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const APlayerController* PC = Pawn != nullptr ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	if (!bSuppressedForSleep && PC != nullptr && (Crafting == nullptr || !Crafting->IsOpen())
		&& (PC->WasInputKeyJustPressed(EKeys::L) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Up)))
	{
		Cycle();
	}

	if (bSuppressedForSleep)
	{
		// Lamp is off while Eli sleeps at camp; cell charge is preserved.
	}
	else if (IsSwapping())
	{
		SwapLeft -= DeltaTime / (Chill != nullptr ? Chill->GetHandTime() : 1.f);
		if (SwapLeft < 0.f)
		{
			SwapLeft = -1.f;
			Lamp.Recharge();
			bWasDead = false;
			SetMode(ModeBeforeSwap);
			if (PlaytestLog != nullptr)
			{
				PlaytestLog->Mark(TEXT("lamp_cell"), TEXT("fresh cell"));
			}
		}
	}
	else
	{
		Lamp.Tick(DeltaTime);
		if (Lamp.IsDead() && !bWasDead && Lamp.GetMode() != TD::Gear::LampMode::Off)
		{
			bWasDead = true;
			// hands go to the pack for a fresh cell if there is one
			if (!(Injury != nullptr && Injury->IsDead()) && StartSwap())
			{
				Toast(LOCTEXT("AutoSwap", "Cell dead. Swapping in a fresh one"));
			}
			else
			{
				Toast(LOCTEXT("NoCell", "Cell dead. No spare cells"));
			}
		}
	}

	if (Beam != nullptr)
	{
		const UWorld* World = GetWorld();
		const TD::Gear::LampMode CurMode = Lamp.GetMode();
		if (!IsSwapping() && CurMode == TD::Gear::LampMode::White)
		{
			ReactiveTraceLeft -= DeltaTime;
			if (ReactiveTraceLeft <= 0.f)
			{
				ReactiveTraceLeft = 1.f / ReactiveTraceHz;
				ReactiveTarget = MeasureReactiveTarget();
			}
			ReactiveCurrent = FMath::FInterpTo(ReactiveCurrent, ReactiveTarget, DeltaTime, ReactiveEaseRate);
		}
		else
		{
			ReactiveTarget = 1.f;
			ReactiveCurrent = 1.f;
		}

		if (FlickerLeft > 0.f)
		{
			FlickerLeft = FMath::Max(0.f, FlickerLeft - DeltaTime);
		}
		const float NowS = World != nullptr ? World->GetTimeSeconds() : 0.f;
		const float FlickerShare = FlickerLeft > 0.f ? (0.35f + 0.65f * FMath::Abs(FMath::Sin(NowS * 7.2f))) : 1.f;
		const float RawLumens = (IsSwapping() || bSuppressedForSleep) ? 0.f : static_cast<float>(Lamp.Lumens(NowS)) * FlickerShare;
		const float ReactiveLumens = (CurMode == TD::Gear::LampMode::White) ? (RawLumens * ReactiveCurrent) : RawLumens;
		const float Intensity = (CurMode == TD::Gear::LampMode::White && WhiteProfile != nullptr)
			? (ReactiveLumens * LampCandelaPerLumen)
			: ReactiveLumens;
		Beam->SetIntensity(Intensity);
		Beam->SetVisibility(RawLumens > 0.f);
		// a head is never quite still. It also keeps the shadows fresh: those that were drawn while a wall was still being loaded would stand there as black fields until he moves
		const float Now = GetWorld()->GetTimeSeconds();
		Beam->SetRelativeRotation(FRotator(0.20f * FMath::Sin(1.5f * Now) + 0.07f * FMath::Sin(3.7f * Now), 0.16f * FMath::Sin(1.1f * Now + 1.f), 0.f));
		const bool bCandela = CurMode == TD::Gear::LampMode::White && WhiteProfile != nullptr;
		const float Candela = bCandela ? Intensity : Intensity * RedCandelaPerLumen;
		if (BeamLook != nullptr)
		{
			BeamLook->SetScalarParameterValue(TEXT("Candela"), FMath::Max(Candela, 1.f));
			BeamLook->SetScalarParameterValue(TEXT("Arm"), CVarArm.GetValueOnGameThread());
			BeamLook->SetScalarParameterValue(TEXT("Talk"), CVarTalk.GetValueOnGameThread());
		}
		if (UMaterialParameterCollectionInstance* Numbers = LampNumbers != nullptr ? GetWorld()->GetParameterCollectionInstance(LampNumbers) : nullptr)
		{
			Numbers->SetScalarParameterValue(TEXT("Candela"), RawLumens > 0.f ? FMath::Max(Candela, 1.f) : 1.f);
			Numbers->SetScalarParameterValue(TEXT("Arm"), CVarArm.GetValueOnGameThread());
			Numbers->SetScalarParameterValue(TEXT("Talk"), CVarTalk.GetValueOnGameThread());
		}
		if (HandGlow != nullptr)
		{
			HandGlow->SetIntensity(HandShare * HandGlowShare * Candela);
			HandGlow->SetVisibility(RawLumens > 0.f);
		}
		if (HandLook != nullptr)
		{
			HandLook->SetScalarParameterValue(TEXT("Candela"), FMath::Max(HandShare * HandGlowShare * Candela, 0.01f));
		}
		if (EyePostProcess != nullptr)
		{
			// Behind a white beam the eye stays with the beam: it must not open for the black beyond and burn the gloves out.
			const bool bWhiteOn = CurMode == TD::Gear::LampMode::White && RawLumens > 0.f;
			EyePostProcess->Settings.AutoExposureMinBrightness = bWhiteOn ? FMath::Max(DarkestExposureEV, WhiteLampExposureEV) : DarkestExposureEV;
		}
	}
}

#undef LOCTEXT_NAMESPACE
