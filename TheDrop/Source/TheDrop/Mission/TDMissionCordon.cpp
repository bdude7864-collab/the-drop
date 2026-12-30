// THE DROP - mission 1.8 in a level. See TDMissionCordon.h.
#include "Mission/TDMissionCordon.h"

#include "Body/TDInjuryComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Cast/TDFearSubsystem.h"
#include "CollisionQueryParams.h"
#include "Components/CapsuleComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"

#define LOCTEXT_NAMESPACE "TDMissionCordon"

namespace
{
	namespace A18 = TD::Mission::Cordon;

	FAutoConsoleCommandWithWorldAndArgs CommandM18(TEXT("TD_M18"), TEXT("Mission 1.8: TD_M18 step | goto <step> | auto [quit] [from <stage>]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionCordon> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m18] no mission 1.8 in this level"));
		}));

	const TCHAR* const Heard18[] = {TEXT("Kara"), TEXT("Nut_01"), TEXT("Nut_02"), TEXT("Nut_03"), TEXT("Hanger"), TEXT("Mud_01"), TEXT("Mud_02"), TEXT("Mud_03"), TEXT("Knock"),
		TEXT("Tug"), TEXT("Run"), TEXT("Lorry"), TEXT("Gate"), TEXT("Ring"), TEXT("Answer"), TEXT("Van")};
	constexpr float HalfAt = 0.55f;       // of the hold: the nut is half off when somebody begins to pull
	constexpr int32 NutTurns = 7;
}

ATDMissionCordon::ATDMissionCordon()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	StickGlow = CreateDefaultSubobject<UPointLightComponent>(TEXT("StickGlow"));
	StickGlow->SetupAttachment(RootComponent);
	StickGlow->SetMobility(EComponentMobility::Movable);
	StickGlow->SetIntensityUnits(ELightUnits::Lumens);
	StickGlow->SetIntensity(0.f);
	StickGlow->SetLightColor(FLinearColor(0.28f, 1.f, 0.10f));
	StickGlow->SetAttenuationRadius(900.f);
	StickGlow->SetSourceRadius(0.8f);
	StickGlow->SetSourceLength(11.f);
	StickGlow->SetCastShadows(true);
	StickGlow->SetVolumetricScatteringIntensity(4.f);      // it hangs round a corner: what gives it away is its light in the mist
	StickGlow->SetVisibility(false);
	Hangs = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Hangs"));
	Hangs->SetupAttachment(RootComponent);
	Hangs->SetMobility(EComponentMobility::Movable);
	Hangs->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Hangs->SetUsingAbsoluteLocation(true);
	Hangs->SetUsingAbsoluteRotation(true);
	Hangs->SetUsingAbsoluteScale(true);
	Hangs->SetVisibility(false);
}

void ATDMissionCordon::BeginPlay()
{
	Super::BeginPlay();
	for (const TCHAR* Name : Heard18)
	{
		const FString Path = FString::Printf(TEXT("/Game/TheDrop/Audio/Cordon/S_TD_Cordon_%s.S_TD_Cordon_%s"), Name, Name);
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn)) { Sounds.Add(Name, S); }
		else { UE_LOG(LogTemp, Warning, TEXT("[TD mission] 1.8: no sound %s"), *Path); }
	}
	Fade = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fade->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(220.0, 0.0, 0.0);
	A.FalloffDistance = 4200.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;

	TArray<ATDMissionSpot*> All = {ClipBack.Get(), Wipe.Get(), TakeStick.Get(), PickUp.Get(), Line.Get()};
	for (const TObjectPtr<ATDMissionSpot>& S : TakeOut) { All.Add(S.Get()); }
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionCordon::HandleSpot);
		Spot->OnHoldProgress.AddUObject(this, &ATDMissionCordon::HandleHold);
		Spot->OnHoldCancelled.AddUObject(this, &ATDMissionCordon::HandleHoldOff);
	}
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It)
	{
		Harness = *It;
		It->bShowReadout = false;
		It->ClipReachCm = 260.f;
		break;
	}
	Hangs->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Materials/M_TD_Rope.M_TD_Rope"), nullptr, LOAD_NoWarn)) { Hangs->SetMaterial(0, M); }
	for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It)
	{
		if (It->GetLevel() == GetLevel()) { Sky = It->GetLightComponent(); }
	}
	for (TActorIterator<AExponentialHeightFog> It(GetWorld()); It; ++It)
	{
		if (It->GetLevel() == GetLevel()) { Air = It->GetComponent(); }
	}
	for (TActorIterator<APostProcessVolume> It(GetWorld()); It; ++It)
	{
		if (It->GetLevel() == GetLevel() && It->bUnbound && It->Settings.bOverride_AutoExposureBias) { Exposure = *It; DayBias = It->Settings.AutoExposureBias; }
	}
	if (Sky != nullptr) { SkyMist = Sky->VolumetricScatteringIntensity; }
	if (Air != nullptr) { AirThick = Air->FogDensity; }
	if (Council != nullptr) { Council->TalkFirst = NAME_None; }
	if (Boss != nullptr) { Boss->TalkFirst = NAME_None; }
	if (GateLeft != nullptr) { GateLeftFrom = GateLeft->GetActorQuat(); }
	if (GateRight != nullptr) { GateRightFrom = GateRight->GetActorQuat(); }
	if (Stick != nullptr)
	{
		StickGlow->SetWorldLocation(Stick->GetActorLocation() + FVector(0.0, 0.0, 6.0) + OutOfWall.GetSafeNormal() * 2.0);
		TArray<UStaticMeshComponent*> Parts;
		Stick->GetComponents(Parts);
		for (UStaticMeshComponent* Part : Parts)
		{
			for (int32 I = 0; I < Part->GetNumMaterials(); ++I)
			{
				float Full = 0.f;
				UMaterialInterface* M = Part->GetMaterial(I);
				if (M == nullptr || !M->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Glow")), Full)) { continue; }
				StickSkin.Add(Part->CreateDynamicMaterialInstance(I));
				StickFull.Add(Full);
			}
		}
		StickClock = 7.0;
	}
	ShowParty(false);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.8 cordon: Ruiz %s, council %s, Carrick %s with %d, anchors %d (%d hangers, %d karabiners), mud %d, stick %s with %d skins, gate %s %s, rope harness %s"),
		*GetNameSafe(Captain), *GetNameSafe(Council), *GetNameSafe(Boss), WithBoss.Num(), TakeOut.Num(), Hangers.Num(), Karabiners.Num(), Mud.Num(), *GetNameSafe(Stick), StickSkin.Num(),
		*GetNameSafe(GateLeft), *GetNameSafe(GateRight), Harness.IsValid() ? TEXT("there") : TEXT("MISSING"));
}

void ATDMissionCordon::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UTDTalkComponent* Talk = BoundTalk.Get()) { Talk->OnOutcome.RemoveAll(this); }
	if (ATDCharacter* Who = BoundTo.Get())
	{
		if (Who->Injury != nullptr) { Who->Injury->ComeTo = nullptr; }
	}
	Super::EndPlay(EndPlayReason);
}

void ATDMissionCordon::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	if (UTDTalkComponent* Old = BoundTalk.Get()) { Old->OnOutcome.RemoveAll(this); }
	BoundTalk = Who->Talk.Get();
	if (Who->Talk != nullptr) { Who->Talk->OnOutcome.AddUObject(this, &ATDMissionCordon::HandleOutcome); }
	SafePlace = Who->GetActorLocation();
	SafeFacing = Who->GetControlRotation();
	if (Who->Injury != nullptr)
	{
		TWeakObjectPtr<ATDMissionCordon> Self(this);
		TWeakObjectPtr<ATDCharacter> Body(Who);
		Who->Injury->ComeTo = [Self, Body]() { return Self.IsValid() && Body.IsValid() && Self->ComeTo(Body.Get(), TEXT("a fatal fall")); };
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.8 begins with the player at %s"), *Who->GetActorLocation().ToCompactString());
}

bool ATDMissionCordon::IsUsingPad() const
{
	return Harness.IsValid() && Harness->IsUsingPad();
}

void ATDMissionCordon::Sound(const TCHAR* What, const FVector& At, float Loud, float Pitch)
{
	if (USoundBase* S = Sounds.FindRef(What)) { UGameplayStatics::PlaySoundAtLocation(this, S, At, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fade); }
}

void ATDMissionCordon::Sound2D(const TCHAR* What, float Loud)
{
	if (USoundBase* S = Sounds.FindRef(What)) { UGameplayStatics::PlaySound2D(this, S, Loud); }
}

void ATDMissionCordon::HandleOutcome(FName Outcome, AActor* /*With*/)
{
	const FString What = Outcome.ToString();
	bListed |= What == TEXT("M18_List");
	bPaper |= What == TEXT("M18_Paper");
	if (What == TEXT("M18_Shown")) { Chosen = A18::Choice::Shown; }
	if (What == TEXT("M18_Hidden")) { Chosen = A18::Choice::Hidden; }
	if (Chosen != A18::Choice::None)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(Chosen == A18::Choice::Shown ? TEXT("CarrickSawTag") : TEXT("CarrickToldNut")); }
	}
	if (bPaper && Council != nullptr) { Council->TalkFirst = NAME_None; }
	if (bListed && Captain != nullptr) { Captain->TalkFirst = NAME_None; }
	if (Chosen != A18::Choice::None && Boss != nullptr) { Boss->TalkFirst = NAME_None; }
}

void ATDMissionCordon::HandleHold(ATDMissionSpot* Spot, float Progress)
{
	const int32 I = TakeOut.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; });
	if (I == INDEX_NONE) { return; }
	const FVector At = Spot->GetActorLocation();
	if (Progress > 0.10f && !bKaraOff)
	{
		bKaraOff = true;
		if (Karabiners.IsValidIndex(I) && Karabiners[I] != nullptr) { Karabiners[I]->SetActorHiddenInGame(true); }
		Sound(TEXT("Kara"), At, 0.8f);
	}
	const int32 Turns = FMath::Clamp(FMath::FloorToInt32((Progress - 0.20f) / 0.70f * NutTurns), 0, NutTurns);
	if (Turns > NutTold)
	{
		NutTold = Turns;
		static const TCHAR* const Clicks[] = {TEXT("Nut_01"), TEXT("Nut_02"), TEXT("Nut_03")};
		Sound(Clicks[FMath::RandRange(0, 2)], At, 0.75f, FMath::FRandRange(0.94f, 1.06f));
		if (Hangers.IsValidIndex(I) && Hangers[I] != nullptr) { Hangers[I]->AddActorLocalRotation(FRotator(0.f, 0.f, FMath::FRandRange(-5.f, 7.f))); }
	}
	if (LastStep == EStep::Second && I == 2 && Progress >= HalfAt && !bHalf)
	{
		// somebody up there has hold of the rope: he lets go of the spanner
		bHalf = true;
		Spot->SetEnabled(false);
		if (ATDCharacter* Who = BoundTo.Get(); Who != nullptr && Who->Interaction != nullptr) { Who->Interaction->StopHold(true); }
	}
}

void ATDMissionCordon::HandleHoldOff(ATDMissionSpot* Spot)
{
	const int32 I = TakeOut.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; });
	if (I == INDEX_NONE || (bHalf && I == 2 && !bBack)) { return; }
	// he has let go of it: the karabiner goes back in before anything else
	bKaraOff = false;
	NutTold = 0;
	if (Karabiners.IsValidIndex(I) && Karabiners[I] != nullptr) { Karabiners[I]->SetActorHiddenInGame(false); }
}

void ATDMissionCordon::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] spot used: %s"), *Spot->SpotId.ToString());
	const int32 I = TakeOut.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; });
	if (I != INDEX_NONE)
	{
		for (TArray<TObjectPtr<AActor>>* Part : {&Hangers, &Karabiners})
		{
			if (Part->IsValidIndex(I) && (*Part)[I] != nullptr) { (*Part)[I]->SetActorHiddenInGame(true); }
		}
		Sound(TEXT("Hanger"), Spot->GetActorLocation(), 0.85f);
		Out = FMath::Max(Out, I + 1);
		bKaraOff = false;
		NutTold = 0;
		if (Who != nullptr && Who->Interaction != nullptr)
		{
			Who->Interaction->ShowToast(FText::Format(LOCTEXT("Bag", "Hanger and karabiner, in the bag: {0} of {1}"), FText::AsNumber(Out), FText::AsNumber(A18::Anchors)), 4.f);
		}
	}
	else if (Spot == Wipe)
	{
		if (Mud.IsValidIndex(MudOff) && Mud[MudOff] != nullptr) { Mud[MudOff]->SetActorHiddenInGame(true); }
		static const TCHAR* const Rubs[] = {TEXT("Mud_01"), TEXT("Mud_02"), TEXT("Mud_03")};
		Sound(Rubs[FMath::Clamp(MudOff, 0, 2)], Spot->GetActorLocation(), 0.8f);
		++MudOff;
	}
	else if (Spot == ClipBack)
	{
		bBack = true;
		if (Karabiners.IsValidIndex(2) && Karabiners[2] != nullptr) { Karabiners[2]->SetActorHiddenInGame(false); }
		Sound(TEXT("Kara"), Spot->GetActorLocation(), 1.f);
		// the nut is still half off: the second time it goes quicker
		if (TakeOut.IsValidIndex(2) && TakeOut[2] != nullptr) { TakeOut[2]->HoldSeconds *= 0.6f; }
		bKaraOff = false;
		NutTold = 0;
	}
	else if (Spot == TakeStick)
	{
		bHasStick = true;
		if (Stick != nullptr) { Stick->SetActorHiddenInGame(true); }
		StickGlow->SetVisibility(false);
		if (Who != nullptr && Who->Interaction != nullptr) { Who->Interaction->ShowToast(LOCTEXT("Stick", "The light stick. It is out"), 4.f); }
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(TEXT("FoundStick")); }
	}
	else if (Spot == Line)
	{
		if (Who != nullptr && Who->Rope != nullptr && bParked && !Who->Rope->IsClippedIn())
		{
			// the same rope, over the same edges: only he has come back to it
			Who->Rope->ClipIn(RopeAnchor(), 100.f);
			Who->Rope->GetSolver() = Parked;
			Who->Rope->SetFeed(0.f);
			Who->Rope->SlackenFromHere(12.f);
		}
	}
	else if (Spot == PickUp)
	{
		bPicked = true;
		RingsLeft = 0;
		Sound2D(TEXT("Answer"), 0.8f);
	}
	Spot->SetEnabled(false);
	OpenSpots();
}

// Which of the places can be used now.
void ATDMissionCordon::OpenSpots()
{
	const int32 Next = LastStep == EStep::Lowest ? 0 : LastStep == EStep::First ? 1 : (LastStep == EStep::Second && !bHalf) || LastStep == EStep::Third ? 2 : LastStep == EStep::Last ? 3 : INDEX_NONE;
	for (int32 I = 0; I < TakeOut.Num(); ++I)
	{
		if (TakeOut[I] != nullptr && TakeOut[I]->bEnabled != (I == Next && Out <= I)) { TakeOut[I]->SetEnabled(I == Next && Out <= I); }
	}
	const auto Open = [](ATDMissionSpot* Spot, bool bOpen) { if (Spot != nullptr && Spot->bEnabled != bOpen) { Spot->SetEnabled(bOpen); } };
	Open(Wipe, LastStep == EStep::Mud && MudOff < A18::MudPieces);
	Open(ClipBack, LastStep == EStep::Hold && !bBack);
	Open(TakeStick, !bHasStick && LastStep >= EStep::Descend && LastStep < EStep::Edge);
	Open(PickUp, bEvening && !bPicked);
	const ATDCharacter* Who = BoundTo.Get();
	Open(Line, bParked && bEverDown && LastStep < EStep::Edge && Who != nullptr && Who->Rope != nullptr && !Who->Rope->IsClippedIn());
}

void ATDMissionCordon::ShowParty(bool bThere)
{
	const auto Show = [bThere](AActor* What)
	{
		if (What == nullptr) { return; }
		What->SetActorHiddenInGame(!bThere);
		What->SetActorEnableCollision(bThere);
	};
	Show(Boss);
	for (const TObjectPtr<AActor>& What : WithBoss) { Show(What.Get()); }
}

// ------------------------------------------------------------------ what he looks at
bool ATDMissionCordon::Sees(const ATDCharacter* Who, const FVector& At, double Reach, double Degrees) const
{
	const FVector Eye = Who->GetPawnViewLocation(), To = At - Eye;
	if (To.SizeSquared() > Reach * Reach || At.IsZero()) { return false; }
	if ((To.GetSafeNormal() | Who->GetControlRotation().Vector()) < FMath::Cos(FMath::DegreesToRadians(Degrees))) { return false; }
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDCordonSees), true, Who);
	FHitResult Hit;
	const FVector Before = At - To.GetSafeNormal() * 14.0;       // it is fixed to the wall: the wall itself does not count
	return !GetWorld()->LineTraceSingleByChannel(Hit, Eye, Before, ECC_Visibility, Q);
}

void ATDMissionCordon::TickEyes(float DeltaSeconds, const ATDCharacter* Who)
{
	const auto Rest = [DeltaSeconds](float& For, bool bOn) { For = bOn ? For + DeltaSeconds : FMath::Max(0.f, For - 0.5f * DeltaSeconds); };
	Rest(TagFor, MudOff >= A18::MudPieces && Sees(Who, TagAt, 150.0, 11.0));
	const bool bLight = Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() != TD::Gear::LampMode::Off;
	if (LastStep >= EStep::Below)
	{
		Rest(SecondFor, bLight && Sees(Who, SecondAt, 1400.0, 9.0));
		Rest(ThirdFor, bLight && Sees(Who, ThirdAt, 1800.0, 8.0));
	}
}

// ------------------------------------------------------------------ somebody pulls on his rope
void ATDMissionCordon::TickPull(float DeltaSeconds, ATDCharacter* Who)
{
	if (Pull <= 0.f || Who->Rope == nullptr || !Who->Rope->IsClippedIn()) { return; }
	const float Beat = FMath::Lerp(1.5f, 0.85f, Pull);
	const float Was = PullClock;
	PullClock += DeltaSeconds;
	if (PullClock >= Beat || Was == 0.f)
	{
		PullClock = FMath::Max(UE_SMALL_NUMBER, FMath::Fmod(PullClock, Beat));
		Sound(TEXT("Tug"), Who->GetPawnViewLocation() + FVector(0.0, 0.0, 120.0), 0.5f + 0.5f * Pull, FMath::FRandRange(0.94f, 1.05f));
	}
	// each tug lifts him a hand's breadth and lets him drop back
	const float U = PullClock / 0.34f;
	const double Up = U < 1.f ? FMath::Sin(U * UE_PI) * FMath::Lerp(420.0, 980.0, static_cast<double>(Pull)) : 0.0;
	Who->Rope->SetExternalForce(FVector(0.0, 0.0, Up));
}

// ------------------------------------------------------------------ the light that is out, and now and then is not
void ATDMissionCordon::TickStick(float DeltaSeconds)
{
	if (Stick == nullptr || bHasStick) { return; }
	StickClock += DeltaSeconds;
	const float G = static_cast<float>(A18::StickGlow(StickClock));
	const bool bLit = G > 0.004f;
	if (StickGlow->IsVisible() != bLit) { StickGlow->SetVisibility(bLit); }
	if (bLit) { StickGlow->SetIntensity(StickLumens * G); }
	for (int32 I = 0; I < StickSkin.Num(); ++I)
	{
		if (StickSkin[I] != nullptr) { StickSkin[I]->SetScalarParameterValue(TEXT("Glow"), StickFull[I] * (0.0015f + G)); }
	}
}

FVector ATDMissionCordon::RopeAnchor() const
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(TEXT("TD_Anchor"))) { return It->GetActorLocation(); }
	}
	return FVector::ZeroVector;
}

// While he has it, how it lies is kept; once he lets go of it on the shelf, it hangs there and can be taken up again.
void ATDMissionCordon::TickLine(float DeltaSeconds, ATDCharacter* Who)
{
	if (Who->Rope == nullptr) { return; }
	const bool bRope = Who->Rope->IsClippedIn();
	const FVector At = Who->GetActorLocation();
	if (bRope && Shelf.IsInsideOrOn(At) && (ParkIn -= DeltaSeconds) <= 0.f)
	{
		ParkIn = 0.25f;
		Parked = Who->Rope->GetSolver();
		TArray<FVector> Points;
		Who->Rope->GetRopePoints(Points, 1);
		if (Points.Num() > 1)
		{
			bParked = true;
			const FVector Top = Points[Points.Num() - 2], Foot = Points.Last() - FVector(0.0, 0.0, 70.0);
			FootAt = Points.Last();
			const FVector Along = Foot - Top;
			Hangs->SetWorldLocationAndRotation(Top + Along * 0.5, FRotationMatrix::MakeFromZ(Along).ToQuat());
			Hangs->SetWorldScale3D(FVector(0.0105, 0.0105, Along.Size() / 100.0));
			if (Line != nullptr) { Line->SetActorLocation(FootAt); }
		}
	}
	const bool bShow = bParked && !bRope && LastStep < EStep::Edge;
	if (Hangs->IsVisible() != bShow) { Hangs->SetVisibility(bShow); }
}

// The sky's light in the mist has no shadows: on the way down it is taken away, or the hole would glow from inside. And the mist lies on the town, not in the
// deep: it thins out towards the place where the daylight ends, or his lamp would light nothing but mist down there.
void ATDMissionCordon::TickMist(const ATDCharacter* Who)
{
	const double Below = (LipZ - Who->GetPawnViewLocation().Z) / 100.0;
	const float Share = static_cast<float>(1.0 - FMath::SmoothStep(8.0, 45.0, Below));
	if (FMath::Abs(Share - MistNow) < 0.004f) { return; }
	MistNow = Share;
	if (Sky != nullptr) { Sky->SetVolumetricScatteringIntensity(SkyMist * FMath::Max(0.01f, Share * Share)); }
	if (Air != nullptr) { Air->SetFogDensity(FMath::Lerp(DeepMist, AirThick, Share)); }
	if (Exposure != nullptr) { Exposure->Settings.AutoExposureBias = FMath::Lerp(DeepBias, DayBias, Share); }
}

// He puts his face to it: the tag is as long as a thumb nail is wide, and nobody reads that from where he stands.
void ATDMissionCordon::LookClose(ATDCharacter* Who, const FVector& At, const FVector& Facing, float Cm, float Seconds)
{
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (PC == nullptr || At.IsZero() || FVector::Dist(Who->GetPawnViewLocation(), At) > 320.0) { return; }
	const FVector Face = Facing.GetSafeNormal(UE_SMALL_NUMBER, OutOfWall.GetSafeNormal());
	const FVector Eye = At + (Face + FVector(0.0, 0.0, 0.10) + FVector::CrossProduct(FVector::UpVector, Face) * 0.12).GetSafeNormal() * Cm;
	if (Close == nullptr)
	{
		FActorSpawnParameters Spawn;
		Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Close = GetWorld()->SpawnActor<ACameraActor>(Eye, FRotator::ZeroRotator, Spawn);
	}
	if (Close == nullptr) { return; }
	Close->SetActorLocationAndRotation(Eye, (At - Eye).Rotation());
	UCameraComponent* C = Close->GetCameraComponent();
	C->SetConstraintAspectRatio(false);
	C->SetFieldOfView(42.f);
	C->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
	C->PostProcessSettings.DepthOfFieldFocalDistance = Cm;
	C->PostProcessSettings.bOverride_DepthOfFieldFstop = true;
	C->PostProcessSettings.DepthOfFieldFstop = 9.f;
	if (CloseFor <= 0.f)
	{
		PC->SetIgnoreMoveInput(true);
		PC->SetIgnoreLookInput(true);
	}
	PC->SetViewTargetWithBlend(Close, 0.9f, VTBlend_EaseInOut, 2.f);
	CloseFor = Seconds;
	TagFor = FMath::Max(TagFor, 5.f);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] he looks at it from %.0f cm"), Cm);
}

void ATDMissionCordon::TickClose(float DeltaSeconds, ATDCharacter* Who)
{
	if (CloseFor <= 0.f || (CloseFor -= DeltaSeconds) > 0.f) { return; }
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
	{
		PC->SetViewTargetWithBlend(Who, 0.8f, VTBlend_EaseInOut, 2.f);
		PC->SetIgnoreMoveInput(false);
		PC->SetIgnoreLookInput(false);
	}
}

void ATDMissionCordon::TickThings(float DeltaSeconds)
{
	if (KnocksLeft > 0 && (KnockIn -= DeltaSeconds) <= 0.f)
	{
		--KnocksLeft;
		KnockIn = 0.95f;
		// from under him, out of the rock: far away and all the same in the soles of his boots
		const FVector From = !ThirdAt.IsZero() ? ThirdAt - FVector(0.0, 0.0, 900.0) : Shelf.GetCenter() - FVector(0.0, 0.0, 1800.0);
		Sound(TEXT("Knock"), From, 1.f, 0.96f);
		if (KnocksLeft == 2) { UTDFearSubsystem::ReportScare(this, From, 0.55f, 6000.f); }
	}
	if (RingsLeft > 0 && !bPicked && (RingIn -= DeltaSeconds) <= 0.f)
	{
		--RingsLeft;
		RingIn = 3.f;
		Sound2D(TEXT("Ring"), 0.75f);
	}
	if (GateFor >= 0.f && GateFor < 2.6f)
	{
		GateFor += DeltaSeconds;
		const float U = FMath::Clamp(GateFor / 2.4f, 0.f, 1.f);
		const float Turn = GateSwing * U * U * (3.f - 2.f * U);
		if (GateLeft != nullptr) { GateLeft->SetActorRotation(FQuat(FVector::UpVector, FMath::DegreesToRadians(Turn)) * GateLeftFrom); }
		if (GateRight != nullptr) { GateRight->SetActorRotation(FQuat(FVector::UpVector, FMath::DegreesToRadians(-Turn)) * GateRightFrom); }
	}
}

void ATDMissionCordon::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr) { return; }
	BindTo(Who);
	const FVector At = Who->GetActorLocation();
	const UCharacterMovementComponent* Move = Who->GetCharacterMovement();
	const bool bDead = Who->Injury != nullptr && Who->Injury->IsDead();
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	bEverDown |= At.Z < LipZ - 4000.0;
	const bool bStands = bRope ? !Who->Rope->IsWeighted() : Move != nullptr && Move->IsMovingOnGround();
	UpFor = Out >= A18::Anchors && !bDead && At.Z > LipZ + 50.0 && bStands ? UpFor + DeltaSeconds : 0.f;
	bUp |= UpFor > 0.5f;
	TickEyes(DeltaSeconds, Who);

	A18::Input In;
	In.ToBoard = Captain != nullptr ? FVector::Dist2D(At, Captain->GetActorLocation()) / 100.0 : 0.0;
	In.bListed = bListed;
	In.bPaper = bPaper;
	In.bOnRope = bRope && At.Z < LipZ + 220.0;
	In.Below = (LipZ - At.Z) / 100.0;
	In.ToLowest = TakeOut.IsValidIndex(0) && TakeOut[0] != nullptr ? FVector::Dist(Who->GetPawnViewLocation(), TakeOut[0]->GetActorLocation()) / 100.0 : 100.0;
	In.Out = Out;
	In.bHalfOut = bHalf;
	In.bClippedBack = bBack;
	In.MudOff = MudOff;
	In.bTagRead = TagFor > 1.8f;
	In.bSawSecond = SecondFor > 0.7f;
	In.bSawThird = ThirdFor > 0.7f;
	In.bUp = bUp;
	In.Chosen = Chosen;
	In.bOutside = ((At - GateAt) | GateOut.GetSafeNormal2D()) > 130.0;
	In.bPicked = bPicked;
	In.bStick = bHasStick;
	In.bSpoken = RingsLeft > 0 || (Who->Radio != nullptr && Who->Radio->IsTalking());
	const FString Shown = Who->Interaction != nullptr ? Who->Interaction->GetToast().ToString() : FString();
	In.bBusy = (Who->Talk != nullptr && Who->Talk->IsTalking()) || (Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract()) || (!Shown.IsEmpty() && Shown != LastPrompt);
	const std::vector<A18::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.8 step: %s; %.1f m below the edge, %s, %d anchors out, mud %d"), UTF8_TO_TCHAR(A18::StepName(LastStep)), In.Below, bRope ? TEXT("on the rope") : TEXT("off it"), Out, MudOff);
		if (LastStep == EStep::Paper && Council != nullptr) { Council->TalkFirst = TEXT("M18_Lyle_01"); }
		if (LastStep == EStep::Carrick)
		{
			ShowParty(true);
			if (Boss != nullptr) { Boss->TalkFirst = TEXT("M18_Carrick_01"); }
			if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); }      // it is broad daylight up here
		}
	}
	for (const A18::Cue& Cue : Cues) { Act(Cue, Who); }
	OpenSpots();
	TickPull(DeltaSeconds, Who);
	TickStick(DeltaSeconds);
	TickThings(DeltaSeconds);
	TickLine(DeltaSeconds, Who);
	TickMist(Who);
	TickClose(DeltaSeconds, Who);

	const bool bTalks = Who->Radio != nullptr && Who->Radio->IsTalking();
	HomeFor += HomeIn > 0.f ? DeltaSeconds : 0.f;
	if (HomeIn > 0.f && (!bTalks || HomeFor > 12.f) && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD m18] auto: does not go on to the next mission")); }
			else if (!Game->MissionDone(TEXT("M18"), 0.f)) { Game->TD_End(); }
		}
	}
	TickSafety(DeltaSeconds, Who);
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionCordon::Act(const A18::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A18::CueKind::Radio:
	case A18::CueKind::Say:
	case A18::CueKind::Phone:
		if (Who->Radio != nullptr)
		{
			const bool bAloud = Cue.Kind != A18::CueKind::Radio;
			const bool bOk = bAloud ? Who->Radio->SayAloud(FName(*Text)) : Who->Radio->Say(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), bAloud ? TEXT("aloud") : TEXT("radio"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		if (Text == TEXT("M18_Eli_Tag")) { LookClose(Who, TagAt, TagOut, 17.f, 6.5f); }
		if (Text == TEXT("M18_Eli_Which")) { LookClose(Who, EyeAt.IsZero() ? TagAt : EyeAt, EyeOut, 13.f, 4.f); }
		break;
	case A18::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A18::CueKind::Knocks:
		KnocksLeft = FMath::RoundToInt32(Cue.Number);
		KnockIn = 0.f;
		if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(LOCTEXT("Below", "Three knocks. From below"), 4.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] knocks from below: %d"), KnocksLeft);
		break;
	case A18::CueKind::Early:
		ShowParty(true);
		Sound(TEXT("Lorry"), Boss != nullptr ? Boss->GetActorLocation() : Who->GetActorLocation() + FVector(0.0, 0.0, 3000.0), 1.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] they are early"));
		break;
	case A18::CueKind::Pull:
		Pull = static_cast<float>(Cue.Number);
		PullClock = 0.f;
		if (Pull > 0.f) { UTDFearSubsystem::ReportScare(this, Who->GetActorLocation(), 0.35f + 0.4f * Pull, 3000.f); }
		else if (Who->Rope != nullptr) { Who->Rope->SetExternalForce(FVector::ZeroVector); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] somebody pulls on the rope: %.2f"), Pull);
		break;
	case A18::CueKind::Slip:
		if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->SlackenFromHere(static_cast<float>(Cue.Number)); }
		Sound(TEXT("Run"), Who->GetPawnViewLocation() + FVector(0.0, 0.0, 60.0), 1.f);
		UTDFearSubsystem::ReportScare(this, Who->GetActorLocation(), 0.9f, 3000.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] the rope runs, %.0f cm"), Cue.Number);
		break;
	case A18::CueKind::Shut:
		GateFor = 0.f;
		Sound(TEXT("Gate"), GateAt, 1.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] the gate shuts"));
		break;
	case A18::CueKind::Evening:
		// from here it is only heard: rain on the van's roof, and the telephone
		bEvening = true;
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 2.4f, FLinearColor::Black, false, true); }
			PC->SetIgnoreMoveInput(true);
		}
		Sound2D(TEXT("Van"), 0.8f);
		if (PickUp != nullptr) { PickUp->SetActorLocation(Who->GetPawnViewLocation() + Who->GetControlRotation().Vector() * 60.0); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] evening, in the van"));
		break;
	case A18::CueKind::Ring:
		RingsLeft = FMath::RoundToInt32(Cue.Number) * 20;      // it rings until he picks up
		RingIn = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] the telephone rings"));
		break;
	case A18::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.8 done; the tag %s, the stick %s"), Chosen == A18::Choice::Shown ? TEXT("shown") : TEXT("kept to himself"), bHasStick ? TEXT("found") : TEXT("not found"));
		HomeIn = 2.5f;
		break;
	}
}

// ------------------------------------------------------------------ falling
void ATDMissionCordon::TickSafety(float DeltaSeconds, ATDCharacter* Who)
{
	const UCharacterMovementComponent* Move = Who->GetCharacterMovement();
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const FVector At = Who->GetActorLocation();
	SafeClock -= DeltaSeconds;
	if (SafeClock <= 0.f && Move != nullptr && Move->IsMovingOnGround() && !bRope && At.Z > LipZ - 60.0)
	{
		SafeClock = 0.5f;
		if (((At - WallAt) | OutOfWall.GetSafeNormal2D()) < -330.0)
		{
			SafePlace = At;
			SafeFacing = Who->GetControlRotation();
		}
	}
	const bool bDead = Who->Injury != nullptr && Who->Injury->IsDead();
	const bool bLost = !bRope && !bDead && !bEvening && At.Z < Shelf.Min.Z - 250.0;
	DownClock = bLost ? DownClock + DeltaSeconds : 0.f;
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if ((DownClock > 0.4f || bDead) && !bFading && PC != nullptr && PC->PlayerCameraManager != nullptr)
	{
		bFading = true;
		PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.1f, FLinearColor::Black, true, true);
	}
	if (DownClock > 1.8f && ComeTo(Who, TEXT("a fall")))
	{
		DownClock = 0.f;
		if (Who->Injury != nullptr) { Who->Injury->Heal(); }
	}
}

bool ATDMissionCordon::ComeTo(ATDCharacter* Who, const TCHAR* Why)
{
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
	const bool bBelow = bEverDown && LastStep < EStep::Edge;
	const FVector Wake = bBelow ? WallAt + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 6.0) : SafePlace + FVector(0.0, 0.0, 4.0);
	const double Yaw = bBelow ? OutOfWall.Rotation().Yaw : SafeFacing.Yaw;
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->TeleportTo(Wake, FRotator(0.0, Yaw, 0.0), false, true);
	Who->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
	{
		PC->SetControlRotation(FRotator(-6.0, Yaw, 0.0));
		if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.8f, FLinearColor::Black, true, false); }
	}
	bFading = false;
	if (Who->Interaction != nullptr)
	{
		Who->Interaction->ShowToast(bBelow ? LOCTEXT("CameToShelf", "The wall is at your back. Keep it there") : LOCTEXT("CameTo", "Hale has you by the collar. Not without the rope"), 6.f);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.8: came to at %s after %s; still at: %s"), *Wake.ToCompactString(), Why, UTF8_TO_TCHAR(A18::StepName(LastStep)));
	return true;
}

// ------------------------------------------------------------------ TD_M18
void ATDMissionCordon::Command(const TArray<FString>& Args)
{
	const FString What = Args.Num() > 0 ? Args[0].ToLower() : FString();
	ATDCharacter* Who = BoundTo.Get();
	if (What == TEXT("auto"))
	{
		bAuto = true;
		bQuits = Args.Contains(TEXT("quit"));
		const int32 First = Args.Find(TEXT("from"));
		AutoStage = First != INDEX_NONE && Args.IsValidIndex(First + 1) ? FCString::Atoi(*Args[First + 1]) : 0;
		AutoWait = 3.5f;
		AutoClock = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m18] auto: on"));
		return;
	}
	if (What == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep Step = A18::StepFromName(TCHAR_TO_UTF8(*Args[1].ToLower()));
		bListed = Step > EStep::List;
		bPaper = Step > EStep::Paper;
		if (bListed && Captain != nullptr) { Captain->TalkFirst = NAME_None; }
		Out = Step > EStep::Last ? 4 : Step > EStep::Third ? 3 : Step > EStep::First ? 2 : Step > EStep::Lowest ? 1 : 0;
		MudOff = Step > EStep::Mud ? A18::MudPieces : 0;
		TagFor = Step > EStep::Tag ? 5.f : 0.f;
		SecondFor = ThirdFor = Step > EStep::Below ? 5.f : 0.f;
		bHalf = Step > EStep::Second;
		bBack = Step > EStep::Hold;
		bUp = Step > EStep::Edge;
		for (int32 I = 0; I < TakeOut.Num(); ++I)
		{
			for (TArray<TObjectPtr<AActor>>* Part : {&Hangers, &Karabiners})
			{
				if (Part->IsValidIndex(I) && (*Part)[I] != nullptr) { (*Part)[I]->SetActorHiddenInGame(I < Out); }
			}
		}
		for (int32 I = 0; I < Mud.Num(); ++I) { if (Mud[I] != nullptr) { Mud[I]->SetActorHiddenInGame(I < MudOff); } }
		ShowParty(Step > EStep::Second);
		if (Step > EStep::Clip && Step < EStep::Edge && TakeOut.IsValidIndex(FMath::Min(Out, 3)) && TakeOut[FMath::Min(Out, 3)] != nullptr)
		{
			// on to the rope at its anchor; the way down is his own
			if (Who->Rope != nullptr && !Who->Rope->IsClippedIn())
			{
				const FVector Point = RopeAnchor();
				AutoAt(Who, FVector(Point.X + 60.0, Point.Y + 60.0, Point.Z - 10.0), Point);
				if (Harness.IsValid()) { Harness->ScriptRope(TEXT("clip"), 0.f); }
			}
		}
		const std::vector<A18::Cue> Cues = Logic.GoTo(Step);
		LastStep = Logic.GetStep();
		if (LastStep == EStep::Paper && Council != nullptr) { Council->TalkFirst = TEXT("M18_Lyle_01"); }
		if (LastStep == EStep::Carrick && Boss != nullptr) { Boss->TalkFirst = TEXT("M18_Carrick_01"); }
		for (const A18::Cue& Cue : Cues) { if (Cue.Kind != A18::CueKind::Done) { Act(Cue, Who); } }
	}
	UE_LOG(LogTemp, Display, TEXT("[TD m18] step: %s; %d anchors out, mud %d, tag %.1f s, second %.1f, third %.1f, stick %s"), UTF8_TO_TCHAR(A18::StepName(Logic.GetStep())), Out, MudOff, TagFor, SecondFor, ThirdFor,
		bHasStick ? TEXT("found") : TEXT("there"));
}

void ATDMissionCordon::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m18] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionCordon::AutoLook(ATDCharacter* Who, const FVector& At) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((At - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionCordon::AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt) const
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->SetActorLocation(Feet + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 8.0), false, nullptr, ETeleportType::TeleportPhysics);
	AutoLook(Who, LookAt);
}

// Up his rope, until he hangs at this height; true once he is there.
bool ATDMissionCordon::AutoClimb(ATDCharacter* Who, const FVector& LookAt, float ToZ)
{
	if (Who->GetActorLocation().Z >= ToZ) { return true; }
	if (Harness.IsValid() && FMath::Fmod(AutoClock, 1.f) < 0.1f) { Harness->ScriptRope(TEXT("up"), 1.1f); }
	AutoLook(Who, LookAt);
	return false;
}

// The whole mission by itself, through the functions the keys use.
void ATDMissionCordon::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f || Who->Interaction == nullptr) { return; }
	if (Who->Talk != nullptr && Who->Talk->IsTalking())
	{
		Who->Talk->Pick(LastStep == EStep::Carrick ? 1 : 0);
		AutoWait = 0.9f;
		return;
	}
	const auto Use = [this, Who](AActor* Target, const TCHAR* What)
	{
		const bool bSeen = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m18] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
	};
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m18] auto: NOT there after %.0f s, step %s"), Longest, UTF8_TO_TCHAR(A18::StepName(LastStep))); }
		return true;
	};
	const auto WalkTo = [this, Who, DeltaSeconds](const FVector& To, double Near, float Longest)
	{
		const FVector Here = Who->GetActorLocation();
		const double Left = FVector::Dist2D(Here, To);
		if (Left < Near) { return true; }
		if (!To.Equals(AutoGoal, 1.0)) { AutoGoal = To; AutoBest = Left + 10.0; AutoStill = 0.f; }
		AutoStill = Left < AutoBest - 4.0 ? 0.f : AutoStill + DeltaSeconds;
		AutoBest = FMath::Min(AutoBest, Left);
		if (AutoStill > 1.2f) { Who->Jump(); AutoStill = 0.f; }      // up on to what is in the way, as a player would
		if (AutoClock > Longest)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD m18] feet: STUCK at %s, %.0f cm from %s"), *Here.ToCompactString(), FVector::Dist2D(Here, To), *To.ToCompactString());
			AutoShot(TEXT("stuck"));
			AutoAt(Who, FVector(To.X, To.Y, Here.Z - Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 25.0), To + (To - Here));
			return true;
		}
		Who->AddMovementInput((To - Here).GetSafeNormal2D(), 1.f);
		return false;
	};
	const auto Beside = [](const AActor* Him, double Far) { return Him->GetActorLocation() + Him->GetActorForwardVector().GetSafeNormal2D() * Far; };
	const auto Face = [](const AActor* Him) { return Him->GetActorLocation() + FVector(0.0, 0.0, 62.0); };
	const auto Spot = [this](int32 I) { return TakeOut.IsValidIndex(I) && TakeOut[I] != nullptr ? TakeOut[I]->GetActorLocation() : FVector::ZeroVector; };
	const FVector Wall = OutOfWall.GetSafeNormal();
	const auto Once = [this](const TCHAR* What) { if (ShotStage != AutoStage) { ShotStage = AutoStage; AutoShot(What); } };
	const auto Take = [this](int32 I) { return TakeOut.IsValidIndex(I) ? TakeOut[I].Get() : nullptr; };
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const double Below = (LipZ - Who->GetActorLocation().Z) / 100.0;
	switch (AutoStage)
	{
	case 0: AutoShot(TEXT("the morning")); AutoNext(2.f); break;
	case 1: if (Captain == nullptr || WalkTo(Beside(Captain, 150.0), 40.0, 26.f)) { if (Captain != nullptr) { AutoLook(Who, Face(Captain)); } AutoNext(1.2f); } break;
	case 2: AutoShot(TEXT("Ruiz and the board")); Use(Captain, TEXT("talk to Ruiz")); AutoNext(1.5f); break;
	case 3: if (Until(LastStep >= EStep::Paper, 25.f)) { if (Council != nullptr) { AutoLook(Who, Face(Council)); } AutoNext(1.f); } break;
	case 4: if (Council == nullptr || WalkTo(Beside(Council, 140.0), 45.0, 12.f)) { if (Council != nullptr) { AutoLook(Who, Face(Council)); } AutoNext(0.8f); } break;
	case 5: AutoShot(TEXT("the man from the council")); Use(Council, TEXT("talk to him")); AutoNext(1.5f); break;
	case 6: if (Until(LastStep >= EStep::Clip, 25.f)) { AutoNext(3.f); } break;
	case 7:
	{
		const FVector Point = RopeAnchor();
		if (AutoClock < 14.f && !WalkTo(FVector(Point.X + 90.0, Point.Y + 90.0, Point.Z), 60.0, 13.f)) { break; }
		AutoAt(Who, FVector(Point.X + 60.0, Point.Y + 60.0, Point.Z - 10.0), Point);
		AutoNext(1.4f);
		break;
	}
	case 8: AutoShot(TEXT("the edge by daylight")); if (Harness.IsValid()) { Harness->ScriptRope(TEXT("clip"), 0.f); } AutoNext(1.6f); break;
	case 9:
	{
		const FVector Over = FVector(Spot(3).X, Spot(3).Y, 0.0) + Wall * 200.0;
		AutoLook(Who, FVector(Over.X, Over.Y, Who->GetPawnViewLocation().Z - 60.0));
		Who->TD_Walk(static_cast<float>(FVector::Dist2D(Who->GetActorLocation(), Over) / 100.0), 0.f);
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 150.f); }
		AutoPlace = 0;
		AutoNext(1.f);
		break;
	}
	case 10:      // down by daylight, with a look round at six places
	{
		constexpr int32 Looks = 6, LampOn = 4;
		static const double Places[Looks] = {3.5, 9.0, 17.0, 32.0, 46.0, 51.0}, Away[Looks] = {900.0, 60.0, 900.0, 900.0, 900.0, 70.0}, Rise[Looks] = {-350.0, -130.0, 40.0, 750.0, -500.0, -60.0};
		static const TCHAR* const Names[Looks] = {TEXT("under the edge"), TEXT("his hands on the rope"), TEXT("across the hole"), TEXT("the light from above"), TEXT("where the daylight stops"), TEXT("his hands by the lamp")};
		if (AutoPlace < Looks && Below > Places[AutoPlace])
		{
			const FVector Eye = Who->GetPawnViewLocation();
			AutoLook(Who, Eye + Wall * Away[AutoPlace] + FVector(0.0, 0.0, Rise[AutoPlace]));
			if (AutoPlace == LampOn && Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); }
			if (Below < Places[AutoPlace] + 0.75) { break; }      // half a second for the rope, the hands and the light to come after him
			AutoShot(Names[AutoPlace]);
			++AutoPlace;
			AutoWait = 0.15f;
			break;
		}
		if (Below > 2.0 && (AutoPlace == 0 || Below > Places[AutoPlace - 1] + 1.0)) { AutoLook(Who, Who->GetPawnViewLocation() - Wall * 160.0 - FVector(0.0, 0.0, 90.0)); }
		if (Below < 55.0 && AutoClock < 160.f) { break; }
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 4.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD m18] auto: down after %.0f s at %s, step %s"), AutoClock, *Who->GetActorLocation().ToCompactString(), UTF8_TO_TCHAR(A18::StepName(LastStep)));
		AutoNext(4.5f);
		break;
	}
	case 11: if (bRope && Harness.IsValid()) { Harness->ScriptRope(TEXT("out"), 0.f); } AutoPlace = 0; AutoNext(1.f); break;
	case 12:
		if (AutoPlace < Way.Num())
		{
			AutoLook(Who, FVector(Way[AutoPlace].X, Way[AutoPlace].Y, Who->GetPawnViewLocation().Z - 40.0));
			if (WalkTo(Way[AutoPlace], 45.0, 9.f)) { ++AutoPlace; AutoClock = 0.f; }
			break;
		}
		if (Way.Num() > 0 || WalkTo(Spot(0) + Wall * 130.0, 30.0, 9.f)) { AutoLook(Who, Spot(0)); AutoNext(5.f); } break;
	case 13: AutoLook(Who, Spot(0)); AutoShot(TEXT("the lowest anchor")); Use(Take(0), TEXT("take it out")); AutoNext(2.2f); break;
	case 14: AutoShot(TEXT("the spanner on the nut")); AutoNext(0.2f); break;
	case 15: if (Until(LastStep >= EStep::Mud && !Logic.HasMoreToSay(), 25.f)) { AutoLook(Who, TagAt); AutoNext(1.f); } break;
	case 16: AutoShot(TEXT("mud beside it")); AutoNext(0.2f); break;
	case 17: if (MudOff < A18::MudPieces && AutoClock < 14.f) { if (!Who->Interaction->IsHoldingInteract()) { Use(Wipe, TEXT("wipe")); } AutoWait = 0.9f; break; } AutoLook(Who, TagAt); AutoNext(1.6f); break;
	case 18: if (Until(CloseFor > 0.f && CloseFor < 4.6f, 8.f)) { AutoShot(TEXT("the tag")); AutoNext(8.f); } break;
	case 19: if (CloseFor > 0.f && CloseFor < 2.3f) { Once(TEXT("worn on top")); } if (LastStep >= EStep::Below || AutoClock > 70.f) { AutoNext(1.f); } break;
	case 20:
		if (AutoPlace < Way.Num() + WayOut.Num())
		{
			const FVector To = WayOut[AutoPlace - Way.Num()];
			AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 60.0));
			if (WalkTo(To, 45.0, 9.f)) { ++AutoPlace; AutoClock = 0.f; }
			break;
		}
		if (WalkTo(EndAt, 20.0, 7.f))
		{
			UE_LOG(LogTemp, Display, TEXT("[TD m18] feet: looks down from %s, his eyes at %.0f"), *Who->GetActorLocation().ToCompactString(), Who->GetPawnViewLocation().Z);
			AutoNext(0.4f);
		}
		break;
	case 21: AutoLook(Who, SecondAt); if (Until(SecondFor > 0.8f, 6.f)) { AutoShot(TEXT("the second")); AutoNext(1.2f); } break;
	case 22: AutoLook(Who, ThirdAt); if (Until(ThirdFor > 0.8f, 6.f)) { AutoShot(TEXT("the third, and on")); AutoNext(1.f); } break;
	case 23:
		if (Until(LastStep >= EStep::First && !Logic.HasMoreToSay(), 45.f)) { AutoNext(0.5f); if (Stick != nullptr && !bHasStick) { AutoStage = 100; } }
		break;
	case 24:
		if (AutoPlace > 0)
		{
			const FVector To = AutoPlace > Way.Num() ? WayOut[AutoPlace - 1 - Way.Num()] : Way[AutoPlace - 1];
			AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 60.0));
			if (WalkTo(To, 45.0, 9.f)) { --AutoPlace; AutoClock = 0.f; }
			break;
		}
		if (WalkTo(FootAt, 60.0, 8.f)) { AutoLook(Who, FootAt); AutoNext(1.f); }
		break;
	// 100 to 102: the light stick beside him, which nobody has told him of
	case 100:
		AutoLook(Who, Stick->GetActorLocation());
		if (ShotStage != AutoStage && StickGlow->IsVisible() && StickGlow->Intensity > 0.45f * StickLumens) { Once(TEXT("the light stick, round the corner")); }
		if (ShotStage == AutoStage || AutoClock > 32.f) { AutoNext(1.5f); }
		break;
	case 101: Use(TakeStick, TEXT("take the light stick")); AutoNext(1.6f); break;
	case 102: if (Until(bHasStick && !Logic.HasMoreToSay(), 9.f)) { AutoNext(0.3f); AutoStage = 24; } break;
	case 25: if (!bRope) { Use(Line, TEXT("the rope again")); } AutoNext(2.5f); break;
	case 26: if (AutoClimb(Who, Spot(1), static_cast<float>(Spot(1).Z - 34.0)) || AutoClock > 60.f) { AutoLook(Who, Spot(1)); AutoNext(1.2f); } break;
	case 27: AutoShot(TEXT("the second anchor")); Use(Take(1), TEXT("take it out")); AutoNext(1.f); break;
	case 28: if (Until(LastStep >= EStep::Second, 14.f)) { AutoNext(0.2f); } break;
	case 29: if (AutoClimb(Who, Spot(2), static_cast<float>(Spot(2).Z - 34.0)) || AutoClock > 60.f) { AutoLook(Who, Spot(2)); AutoNext(1.2f); } break;
	case 30: Use(Take(2), TEXT("take it out")); AutoNext(1.f); break;
	case 31: if (Until(LastStep >= EStep::Hold, 12.f)) { AutoNext(2.4f); } break;
	case 32: AutoShot(TEXT("somebody pulls")); AutoLook(Who, Spot(2)); AutoNext(0.5f); break;
	case 33: AutoLook(Who, Spot(2)); Use(ClipBack, TEXT("clip back in")); AutoNext(1.f); break;
	case 34: AutoLook(Who, Spot(2)); if (Until(LastStep >= EStep::Third && !Logic.HasMoreToSay(), 30.f)) { AutoNext(1.f); } break;
	case 35: if (AutoClimb(Who, Spot(2), static_cast<float>(Spot(2).Z - 40.0)) || AutoClock > 8.f) { AutoLook(Who, Spot(2)); Use(Take(2), TEXT("take it out")); AutoNext(1.f); } break;
	case 36: if (Until(LastStep >= EStep::Last, 14.f)) { AutoNext(0.2f); } break;
	case 37: if (AutoClimb(Who, Spot(3), static_cast<float>(Spot(3).Z - 34.0)) || AutoClock > 60.f) { AutoLook(Who, Spot(3)); AutoNext(1.2f); } break;
	case 38: AutoShot(TEXT("the last one")); Use(Take(3), TEXT("take it out")); AutoNext(1.f); break;
	case 39: if (Until(LastStep >= EStep::Edge, 14.f)) { AutoNext(0.5f); } break;
	case 40:      // up to the edge and over it
		if (LastStep < EStep::Carrick && AutoClock < 60.f)
		{
			AutoLook(Who, Who->GetPawnViewLocation() - Wall * 200.0 + FVector(0.0, 0.0, 60.0));
			if (Harness.IsValid() && FMath::Fmod(AutoClock, 1.f) < 0.1f) { Harness->ScriptRope(Below > 1.6 ? TEXT("up") : TEXT("lip"), 1.1f); }
			break;
		}
		UE_LOG(LogTemp, Display, TEXT("[TD m18] auto: over the edge after %.0f s at %s"), AutoClock, *Who->GetActorLocation().ToCompactString());
		if (bRope && Harness.IsValid()) { Harness->ScriptRope(TEXT("out"), 0.f); }
		AutoNext(1.5f);
		break;
	case 41: if (Boss == nullptr || WalkTo(Beside(Boss, 140.0), 45.0, 30.f)) { if (Boss != nullptr) { AutoLook(Who, Face(Boss)); } AutoNext(1.2f); } break;
	case 42: AutoShot(TEXT("the man who never gets dirty")); Use(Boss, TEXT("talk to him")); AutoNext(1.5f); break;
	case 43: if (Until(LastStep >= EStep::Gate, 35.f)) { AutoLook(Who, GateAt + FVector(0.0, 0.0, 150.0)); AutoNext(1.f); } break;
	case 44: AutoShot(TEXT("to the gate")); AutoNext(0.1f); break;
	case 45: if (WalkTo(GateAt + GateOut.GetSafeNormal2D() * 260.0, 70.0, 45.f)) { AutoLook(Who, GateAt + FVector(0.0, 0.0, 130.0)); AutoNext(1.3f); } break;
	case 46: Once(TEXT("it shuts")); if (Until(bEvening && RingsLeft > 0 && RingsLeft < 58, 30.f)) { Use(PickUp, TEXT("pick up")); AutoNext(1.f); } break;
	case 47: if (Until(LastStep == EStep::Done, 60.f)) { AutoNext(3.f); } break;
	default:
		UE_LOG(LogTemp, Display, TEXT("[TD m18] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A18::StepName(LastStep)), AutoShots);
		bAuto = false;
		if (APlayerController* PC = bQuits ? Cast<APlayerController>(Who->GetController()) : nullptr) { PC->ConsoleCommand(TEXT("quit")); }
		break;
	}
}

#undef LOCTEXT_NAMESPACE
