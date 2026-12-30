// THE DROP - mission 1.7 in a level. See TDMissionShop.h.
#include "Mission/TDMissionShop.h"

#include "Animation/AnimSequence.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Cast/TDFearSubsystem.h"
#include "Cast/TDHumanComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/LightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"
#include "World/TDSqueeze.h"
#include "World/TDWadeZone.h"

#define LOCTEXT_NAMESPACE "TDMissionShop"

namespace
{
	namespace A17 = TD::Mission::CornerShop;

	FAutoConsoleCommandWithWorldAndArgs CommandM17(TEXT("TD_M17"), TEXT("Mission 1.7: TD_M17 step | goto <step> | auto [quit] [from <stage>]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionShop> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m17] no mission 1.7 in this level"));
		}));

	constexpr double SlideAt17 = 150.0;       // cm/s2 the freezer gains on the wet lino
	constexpr double HoistTop17 = 130.0;      // cm/s of the winch
	constexpr float HoistLong17 = 27.f;       // s until he is out of sight
	constexpr double HookOver17 = 34.0;       // cm from his waist up to the hook

	const TCHAR* const Heard17[] = {TEXT("Ring"), TEXT("Lift"), TEXT("Bell"), TEXT("Shutter"), TEXT("ShutterStop"), TEXT("Lid"), TEXT("Bag_01"), TEXT("Bag_02"), TEXT("Bag_03"), TEXT("Bag_04"),
		TEXT("Slide"), TEXT("Crash"), TEXT("Hatch"), TEXT("Buzz"), TEXT("Rise"), TEXT("Swirl_01"), TEXT("Swirl_02"), TEXT("Winch"), TEXT("Crate"), TEXT("Torch")};
}

bool ATDMissionShop::FMove::Tick(float DeltaSeconds)
{
	if (Now == Want) { return false; }
	Now = FMath::FInterpConstantTo(Now, Want, DeltaSeconds, 1.f / FMath::Max(Seconds, 0.05f));
	return Now == Want;
}

ATDMissionShop::ATDMissionShop()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	const auto Rope = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(RootComponent);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->bAffectDistanceFieldLighting = false;
		return C;
	};
	WinchLine = Rope(TEXT("WinchLine"));
	OwnLine = Rope(TEXT("OwnLine"));
	BoxCord = Rope(TEXT("BoxCord"));
	Torch = Rope(TEXT("Torch"));
	const auto Light = [this](const TCHAR* Name, float Candela, float Inner, float Outer, bool bShadows)
	{
		USpotLightComponent* L = CreateDefaultSubobject<USpotLightComponent>(Name);
		L->SetupAttachment(RootComponent);
		L->SetMobility(EComponentMobility::Movable);
		L->IntensityUnits = ELightUnits::Candelas;
		L->Intensity = Candela;
		L->bUseTemperature = true;
		L->Temperature = 3100.f;
		L->InnerConeAngle = Inner;
		L->OuterConeAngle = Outer;
		L->AttenuationRadius = 3200.f;
		L->SourceRadius = 2.5f;
		L->SetCastShadows(bShadows);
		L->ShadowResolutionScale = 0.35f;      // his own hand and legs are right before it: at full size they flood the shadow map
		L->VolumetricScatteringIntensity = 2.6f;
		L->SetVisibility(false);
		return L;
	};
	Beam = Light(TEXT("Beam"), 1500.f, 5.f, 16.f, true);
	Spill = Light(TEXT("Spill"), 170.f, 14.f, 52.f, false);
}

void ATDMissionShop::BeginPlay()
{
	Super::BeginPlay();
	for (const TCHAR* Name : Heard17)
	{
		const FString Path = FString::Printf(TEXT("/Game/TheDrop/Audio/Shop/S_TD_Shop_%s.S_TD_Shop_%s"), Name, Name);
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn)) { Sounds.Add(Name, S); }
		else { UE_LOG(LogTemp, Warning, TEXT("[TD mission] 1.7: no sound %s"), *Path); }
	}
	Fade = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fade->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(220.0, 0.0, 0.0);
	A.FalloffDistance = 4200.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;

	UStaticMesh* Round = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UMaterialInterface* RopeMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Materials/M_TD_Rope.M_TD_Rope"), nullptr, LOAD_NoWarn);
	for (UStaticMeshComponent* C : {WinchLine.Get(), OwnLine.Get(), BoxCord.Get()})
	{
		C->SetStaticMesh(Round);
		if (RopeMat != nullptr) { C->SetMaterial(0, RopeMat); }
	}
	BoxCord->SetVisibility(false);

	TArray<ATDMissionSpot*> All = {Lift.Get(), Shove.Get(), OpenHatch.Get(), TakeBox.Get(), ClipHim.Get(), ClipSelf.Get()};
	for (const TObjectPtr<ATDMissionSpot>& F : Frozen) { All.Add(F.Get()); }
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionShop::HandleSpot);
		Spot->OnHoldProgress.AddUObject(this, &ATDMissionShop::HandleHold);
	}
	if (Under != nullptr) { Under->bOpen = false; Under->OnThrough.AddUObject(this, &ATDMissionShop::HandleShutter); }
	if (Steps != nullptr) { Steps->bOpen = false; Steps->OnThrough.AddUObject(this, &ATDMissionShop::HandleSteps); }
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { It->bShowReadout = false; }

	const auto At = [](const AActor* What) { return What != nullptr ? What->GetActorLocation() : FVector::ZeroVector; };
	ShutterBase = At(Shutter);
	FreezerBase = At(Freezer);
	LidBase = At(FreezerLid);
	LidOffset = LidBase - FreezerBase;
	if (Hatch != nullptr) { HatchBase = Hatch->GetActorQuat(); }
	if (FreezerLid != nullptr) { LidTurn = FreezerLid->GetActorQuat(); }
	if (Bell != nullptr) { BellBase = Bell->GetActorQuat(); }
	for (const TObjectPtr<AActor>& F : Floats) { FloatBase.Add(At(F)); }
	for (const TObjectPtr<AActor>& F : FloatsBelow) { BelowBase.Add(At(F)); }
	if (Water != nullptr) { SurfaceBase = Water->SurfaceZ; }
	if (Okafor != nullptr) { Okafor->TalkFirst = NAME_None; }
	ShutterMove.Seconds = 1.6f;
	LidMove.Seconds = 0.9f;
	HatchMove.Seconds = 0.8f;
	BeamAt = LineAt;
	WetTheShop();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.7 corner shop: Mr Okafor %s, shutter %s, freezer %s with %d things, hatch %s, box %s, %d floats, the water at %.0f, %.1f m down the street"), *GetNameSafe(Okafor), *GetNameSafe(Shutter),
		*GetNameSafe(Freezer), Frozen.Num(), *GetNameSafe(Hatch), *GetNameSafe(Box), Floats.Num(), SurfaceBase, WaterMetres());
}

void ATDMissionShop::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UTDTalkComponent* Talk = BoundTalk.Get()) { Talk->OnOutcome.RemoveAll(this); }
	if (ATDCharacter* Who = BoundTo.Get()) { if (Who->Injury != nullptr) { Who->Injury->ComeTo = nullptr; } }
	Super::EndPlay(EndPlayReason);
}

void ATDMissionShop::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	if (UTDTalkComponent* Old = BoundTalk.Get()) { Old->OnOutcome.RemoveAll(this); }
	BoundTalk = Who->Talk.Get();
	if (Who->Talk != nullptr) { Who->Talk->OnOutcome.AddUObject(this, &ATDMissionShop::HandleOutcome); }
	if (Who->Injury != nullptr)
	{
		TWeakObjectPtr<ATDMissionShop> Self(this);
		TWeakObjectPtr<ATDCharacter> Body(Who);
		Who->Injury->ComeTo = [Self, Body]() { return Self.IsValid() && Body.IsValid() && Self->ComeTo(Body.Get()); };
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.7 begins with the player at %s"), *Who->GetActorLocation().ToCompactString());
}

bool ATDMissionShop::IsUsingPad() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return It->IsUsingPad(); }
	return false;
}

bool ATDMissionShop::ComeTo(ATDCharacter* Who)
{
	const FVector Feet = bInCellar && Steps != nullptr ? Steps->GetActorTransform().TransformPosition(Steps->InsideFeet) : bInShop && Under != nullptr ? Under->GetActorTransform().TransformPosition(Under->InsideFeet) : OwnAt;
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->TeleportTo(Feet + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 6.0), Who->GetActorRotation(), false, true);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
	{
		if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.8f, FLinearColor::Black, true, false); }
	}
	if (Who->Injury != nullptr) { Who->Injury->Heal(); }
	return true;
}

void ATDMissionShop::Sound(const TCHAR* What, const FVector& At, float Loud, float Pitch)
{
	if (USoundBase* S = Sounds.FindRef(What)) { UGameplayStatics::PlaySoundAtLocation(this, S, At, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fade); }
}

void ATDMissionShop::Sound2D(const TCHAR* What, float Loud)
{
	if (USoundBase* S = Sounds.FindRef(What)) { UGameplayStatics::PlaySound2D(this, S, Loud); }
}

double ATDMissionShop::StreetMetres(const FVector& At) const
{
	return ((At - StreetAt) | StreetAlong.GetSafeNormal()) / 100.0;
}

double ATDMissionShop::WaterMetres() const
{
	const FVector Along = StreetAlong.GetSafeNormal();
	const double Surface = Water != nullptr ? Water->SurfaceZ : -1.0e6;
	return Along.Z < -0.01 ? (StreetAt.Z - Surface) / -Along.Z / 100.0 : 100.0;
}

// ------------------------------------------------------------------ what he does
void ATDMissionShop::HandleOutcome(FName Outcome, AActor* /*With*/)
{
	if (Outcome == FName(TEXT("M17_Buzz")))
	{
		bBuzzes = true;
		BuzzIn = 0.f;
		UStaticMeshComponent* Screen = Phone != nullptr ? Phone->FindComponentByClass<UStaticMeshComponent>() : nullptr;
		if (UMaterialInterface* On = Screen != nullptr ? PhoneOn.LoadSynchronous() : nullptr)
		{
			const int32 Slot = Screen->GetMaterialIndex(TEXT("M_Shop_PhoneScreen"));
			Screen->SetMaterial(FMath::Max(Slot, 0), On);
		}
	}
	bAsked |= Outcome == FName(TEXT("M17_Go"));
	bEnded |= Outcome == FName(TEXT("M17_End"));
}

void ATDMissionShop::HandleShutter(bool bThroughIn)
{
	bInShop = bThroughIn;
	if (!bThroughIn && bBox)
	{
		bOut = true;
		Goes = FVector::ZeroVector;
		ComeAlong(OutAt, StreetAt);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] he is %s"), bInShop ? TEXT("in the shop") : TEXT("in the street"));
}

void ATDMissionShop::HandleSteps(bool bThroughIn)
{
	bInCellar = bThroughIn;
	if (!bThroughIn && bBox) { ComesIn = 1.9f; }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] he is %s"), bInCellar ? TEXT("in the cellar") : TEXT("up in the shop"));
}

void ATDMissionShop::HandleHold(ATDMissionSpot* Spot, float Progress01)
{
	if (Spot == Lift)
	{
		// it sticks: up a little, nothing for a while, then the rest
		const float Up = Progress01 < 0.3f ? 0.30f * Progress01 / 0.3f : Progress01 < 0.55f ? 0.30f : 0.30f + 0.70f * FMath::SmoothStep(0.55f, 1.f, Progress01);
		if (ShutterMove.Want <= 0.f) { Sound(TEXT("Shutter"), Spot->GetActorLocation(), 0.9f); }
		ShutterMove.Want = FMath::Max(ShutterMove.Want, Up);
	}
	else if (Frozen.Contains(Spot))
	{
		if (LidMove.Want < 1.f && FreezerLid != nullptr)
		{
			LidMove.Want = 1.f;
			Sound(TEXT("Lid"), FreezerLid->GetActorLocation(), 0.8f);
		}
	}
}

void ATDMissionShop::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	const FVector At = Spot->GetActorLocation();
	if (Spot == Lift)
	{
		bLifted = true;
		ShutterMove.Want = 1.f;
		Sound(TEXT("ShutterStop"), At, 0.8f);
	}
	else if (Frozen.Contains(Spot))
	{
		if (FrozenThings.IsValidIndex(Taken) && FrozenThings[Taken] != nullptr && FrozenOut.IsValidIndex(Taken))
		{
			FrozenThings[Taken]->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
			FrozenThings[Taken]->SetActorTransform(FrozenOut[Taken]);
		}
		++Taken;
		Sound(*FString::Printf(TEXT("Bag_%02d"), FMath::Clamp(Taken, 1, 4)), At, 0.8f);
	}
	else if (Spot == Shove)
	{
		bShoved = true;
		LidMove.Want = 0.f;
		SlideSpeed = 24.0;
		Sound(TEXT("Slide"), At, 1.f);
	}
	else if (Spot == OpenHatch)
	{
		bHatch = true;
		HatchMove.Want = 1.f;
		Sound(TEXT("Hatch"), At, 0.9f);
	}
	else if (Spot == TakeBox)
	{
		if (Who != nullptr) { TakeTheBox(Who); }
	}
	else if (Spot == ClipHim)
	{
		bClipped = true;
		Sound2D(TEXT("Crate"), 0.5f);
		if (Who != nullptr) { LeaveTheBox(Who); }
	}
	else if (Spot == ClipSelf)
	{
		bSelf = true;
	}
}

// The box goes over his head: no hand is left for his lamp then.
void ATDMissionShop::TakeTheBox(ATDCharacter* Who)
{
	bBox = bCarries = true;
	CrateDown = 0.6f;
	if (Box != nullptr)
	{
		TArray<AActor*> In = {Box.Get()};
		Box->GetAttachedActors(In, false, true);      // what lies in it comes along
		for (AActor* One : In)
		{
			One->SetActorEnableCollision(false);
			One->ForEachComponent<UPrimitiveComponent>(false, [](UPrimitiveComponent* C) { C->SetCastShadow(false); });      // right before the lamp, or over his head under the tube: it would fill the shadow map
		}
		if (UCameraComponent* Eye = Who->FindComponentByClass<UCameraComponent>()) { Box->AttachToComponent(Eye, FAttachmentTransformRules::KeepWorldTransform); }
	}
	Sound2D(TEXT("Crate"), 0.7f);
}

void ATDMissionShop::LeaveTheBox(ATDCharacter* Who)
{
	if (!bCarries) { return; }
	bCarries = false;
	if (Who->Hands != nullptr) { Who->Hands->Crate = -1.f; }
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetSuppressedForSleep(false); }
	if (Box != nullptr)
	{
		Box->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		Box->SetActorLocationAndRotation(BoxAt, FRotator(0.0, StreetAlong.Rotation().Yaw + 74.0, 0.0));
		BoxBase = BoxAt;
		TArray<AActor*> In = {Box.Get()};
		Box->GetAttachedActors(In, false, true);
		for (AActor* One : In) { One->ForEachComponent<UPrimitiveComponent>(false, [](UPrimitiveComponent* C) { C->SetCastShadow(true); }); }
	}
	BoxCord->SetVisibility(true);
}

// Up from his crates; from now on the light is his.
void ATDMissionShop::GetUp()
{
	if (Okafor == nullptr || bStands) { return; }
	bStands = true;
	Okafor->Change(StandLoop.LoadSynchronous(), false, 1.5f, Okafor->GetActorForwardVector() * 34.0);
}

void ATDMissionShop::ComeAlong(const FVector& Feet, const FVector& Looks)
{
	if (Okafor == nullptr) { return; }
	GetUp();
	ComesIn = -1.f;
	Okafor->SetActorEnableCollision(false);      // whoever carries a box over his head cannot get past somebody in a doorway
	Okafor->SetActorLocationAndRotation(Feet + FVector(0.0, 0.0, 90.0), FRotator(0.0, (Looks - Feet).Rotation().Yaw, 0.0));
	TWeakObjectPtr<ATDWadeZone> Zone(Water);
	Okafor->Follow([Zone](const FVector& Floor) { return Zone.IsValid() ? Zone->GetDepthAt(Floor) : 0.0; });
	UE_LOG(LogTemp, Display, TEXT("[TD mission] Mr Okafor is behind him, at %s"), *Feet.ToCompactString());
}

// ------------------------------------------------------------------ the shop
void ATDMissionShop::TickShop(float DeltaSeconds)
{
	const FVector Up = ShopFrame.GetUnitAxis(EAxis::Z), Front = -ShopFrame.GetUnitAxis(EAxis::X);
	LightIndoors(ShutterMove.Want > 0.f);
	if (ShutterMove.Now != ShutterMove.Want)
	{
		ShutterMove.Tick(DeltaSeconds);
		if (Shutter != nullptr) { Shutter->SetActorLocation(ShutterBase + Up * (ShutterUp * ShutterMove.Now)); }
	}
	// the freezer goes by itself once it moves, and stops where the shelves stop it
	if (bShoved && Slid < SlidesBy && Freezer != nullptr)
	{
		SlideSpeed += SlideAt17 * DeltaSeconds;
		Slid = FMath::Min(Slid + SlideSpeed * DeltaSeconds, static_cast<double>(SlidesBy));
		const FQuat Turn(Up, FMath::DegreesToRadians(9.0 * FMath::Square(Slid / SlidesBy)));
		const FVector Now = FreezerBase + Front * Slid;
		Freezer->SetActorLocationAndRotation(Now, Turn * ShopFrame.GetRotation());
		if (FreezerLid != nullptr) { LidBase = Now + Turn.RotateVector(LidOffset); }
		if (Slid >= SlidesBy)
		{
			Sound(TEXT("Crash"), Now, 1.f);
			if (Water != nullptr) { Water->RingAt(Now + Front * 60.0, 3.4f); }
			UE_LOG(LogTemp, Display, TEXT("[TD mission] the freezer has stopped, %.0f cm further down"), Slid);
		}
	}
	const bool bLidMoves = LidMove.Now != LidMove.Want;
	LidMove.Tick(DeltaSeconds);
	if (FreezerLid != nullptr && (bLidMoves || (bShoved && Slid <= SlidesBy)))
	{
		const FQuat Turn(Up, bShoved ? FMath::DegreesToRadians(9.0 * FMath::Square(Slid / SlidesBy)) : 0.0);
		const float Open = FMath::InterpEaseInOut(0.f, 1.f, LidMove.Now, 2.f);
		FreezerLid->SetActorLocationAndRotation(LidBase, Turn * LidTurn * FQuat::Slerp(FQuat::Identity, LidOpen.Quaternion(), Open));
	}
	if (HatchMove.Now != HatchMove.Want && Hatch != nullptr)
	{
		HatchMove.Tick(DeltaSeconds);
		Hatch->SetActorRotation(HatchBase * FQuat::Slerp(FQuat::Identity, HatchOpen.Quaternion(), FMath::InterpEaseIn(0.f, 1.f, HatchMove.Now, 1.6f)));
	}
	if (BellFor >= 0.f && Bell != nullptr)
	{
		BellFor += DeltaSeconds;
		const double Swing = 26.0 * BellLoud * FMath::Exp(-1.5 * BellFor) * FMath::Sin(BellFor * 2.0 * PI * 3.4);
		Bell->SetActorRotation(BellBase * FQuat(FVector::YAxisVector, FMath::DegreesToRadians(Swing)));
		if (BellFor > 4.f) { BellFor = -1.f; Bell->SetActorRotation(BellBase); }
	}
	if (RingsLeft > 0 && (RingIn -= DeltaSeconds) <= 0.f)
	{
		// two rings, two seconds of nothing: as they have rung here since before either of them was born
		--RingsLeft;
		RingIn = 3.f;
		Sound2D(TEXT("Ring"), 0.55f);
	}
	if (bBuzzes && !bAsked && (BuzzIn -= DeltaSeconds) <= 0.f)
	{
		BuzzIn = 2.6f;
		Sound(TEXT("Buzz"), Phone != nullptr ? Phone->GetActorLocation() : GetActorLocation(), 0.8f);
	}
}

void ATDMissionShop::WetTheShop()
{
	UMaterialParameterCollection* Set = WetBy.LoadSynchronous();
	if (Set == nullptr) { return; }
	FLinearColor Heights = UKismetMaterialLibrary::GetVectorParameterValue(this, Set, TEXT("Water"));
	Heights.R = static_cast<float>(SurfaceBase + Risen);
	UKismetMaterialLibrary::SetVectorParameterValue(this, Set, TEXT("Water"), Heights);
}

// Water takes the light of lamps through a wall: with the shutter shut the ceiling's tube stood in it before the door. Nobody can see in, so they wait until it goes up.
void ATDMissionShop::LightIndoors(bool bLit)
{
	if (bLit == bIndoorsLit) { return; }
	bIndoorsLit = bLit;
	for (AActor* One : Indoors)
	{
		if (One == nullptr) { continue; }
		One->SetActorHiddenInGame(!bLit);
		One->ForEachComponent<ULightComponent>(false, [bLit](ULightComponent* L) { L->SetVisibility(bLit); });
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] %d lamps in the shop are %s"), Indoors.Num(), bLit ? TEXT("lit") : TEXT("dark"));
}

void ATDMissionShop::KeepRainOut(bool bInside)
{
	if (bInside == bRainOut) { return; }
	bRainOut = bInside;
	if (Rain.Num() == 0)
	{
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
		{
			const UStaticMesh* Mesh = It->GetStaticMeshComponent()->GetStaticMesh();
			if (Mesh != nullptr && Mesh->GetName().StartsWith(TEXT("SM_TD_Rain"))) { Rain.Add(*It); }
		}
	}
	for (const TWeakObjectPtr<AActor>& One : Rain) { if (One.IsValid()) { One->SetActorHiddenInGame(bInside); } }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] the rain stays %s (%d kinds of drops)"), bInside ? TEXT("outside") : TEXT("where he is"), Rain.Num());
}

void ATDMissionShop::TickWater(float DeltaSeconds)
{
	if (Rises > Risen)
	{
		// slowly at first, then as fast as it comes, and it settles
		const double Left = Rises - Risen;
		Risen = FMath::Min(Risen + DeltaSeconds * FMath::Max(Rises / FMath::Max(RiseSeconds, 1.f) * FMath::Min(1.0, Left / (0.25 * Rises)), 0.02), Rises);
		if (Water != nullptr) { Water->SurfaceZ = static_cast<float>(SurfaceBase + Risen); }
		for (const TObjectPtr<AActor>& Plane : WaterPlanes)
		{
			if (Plane == nullptr) { continue; }
			FVector At = Plane->GetActorLocation();
			At.Z = SurfaceBase + Risen;
			Plane->SetActorLocation(At);
		}
		WetTheShop();
	}
	if (WakeFor >= 0.f && Water != nullptr)
	{
		// a wake of rings from one car to the next, at the pace of somebody who swims and is in no hurry
		const double Long = FMath::Max(FVector::Dist2D(WakeFrom, WakeTo), 1.0), Gone = 80.0 * WakeFor;
		const FVector Along = (WakeTo - WakeFrom).GetSafeNormal2D(), Side(-Along.Y, Along.X, 0.0);
		RingAt = WakeFrom + Along * FMath::Min(Gone, Long) + Side * (22.0 * FMath::Sin(2.1 * WakeFor));
		RingAt.Z = Water->SurfaceZ;
		WakeFor += DeltaSeconds;
		if ((RippleIn -= DeltaSeconds) <= 0.f)
		{
			RippleIn = 0.34f;
			Water->RingAt(RingAt, 1.5f + 1.1f * FMath::Sin(PI * FMath::Clamp(Gone / Long, 0.0, 1.0)));
		}
		if (Gone >= Long) { WakeFor = -1.f; }
	}
	const float Now = GetWorld()->GetTimeSeconds();
	const auto Bob = [Now](const TArray<TObjectPtr<AActor>>& Things, const TArray<FVector>& Base, double Up)
	{
		for (int32 I = 0; I < Things.Num() && I < Base.Num(); ++I)
		{
			if (Things[I] == nullptr) { continue; }
			const float P = 1.7f * I;
			Things[I]->SetActorLocation(Base[I] + FVector(1.6f * FMath::Sin(0.23f * Now + P), 1.6f * FMath::Cos(0.19f * Now + 2.f * P), Up + 0.6f * FMath::Sin(0.9f * Now + P)));
		}
	};
	if (bInShop || bInCellar)
	{
		Bob(Floats, FloatBase, Risen);
		if (bInCellar) { Bob(FloatsBelow, BelowBase, 0.0); }
	}
}

// ------------------------------------------------------------------ the box, the old man and his light
void ATDMissionShop::TickBox(float DeltaSeconds, ATDCharacter* Who)
{
	if (!bCarries || Who->Hands == nullptr) { return; }
	const bool bLow = (Under != nullptr && Under->IsBusy()) || (Steps != nullptr && Steps->IsBusy());
	CrateDown = FMath::FInterpConstantTo(CrateDown, bLow ? 1.f : 0.f, DeltaSeconds, bLow ? 2.4f : 1.3f);
	Who->Hands->Crate = CrateDown;
	if (Who->HeadLamp != nullptr && bTorch) { Who->HeadLamp->SetSuppressedForSleep(true); }
	if (Box != nullptr)
	{
		const FTransform Want = UTDHandsComponent::CratePlace(CrateDown);
		const FTransform Is = Box->GetRootComponent()->GetRelativeTransform();
		const float Share = FMath::Clamp(DeltaSeconds * 9.f, 0.f, 1.f);
		Box->SetActorRelativeLocation(FMath::Lerp(Is.GetLocation(), Want.GetLocation(), Share));
		Box->SetActorRelativeRotation(FQuat::Slerp(Is.GetRotation(), Want.GetRotation(), Share));
	}
}

void ATDMissionShop::TickHim(float DeltaSeconds, ATDCharacter* Who)
{
	if (Okafor == nullptr) { return; }
	if (ComesIn > 0.f && (ComesIn -= DeltaSeconds) <= 0.f)
	{
		// up the steps behind him; nobody has to see the first second of it
		const FVector View = Who->GetControlRotation().Vector();
		if (((UpAt - Who->GetActorLocation()).GetSafeNormal() | View) > 0.55) { ComesIn = 0.1f; ComesInFor += 0.1f; }
		if (ComesIn <= 0.f || ComesInFor > 3.f) { ComeAlong(UpAt, Who->GetActorLocation()); }
	}
	if (LastStep == EStep::Clip && Okafor->IsFollowing() && !bToLine)
	{
		bToLine = true;
		Okafor->GoTo(LineAt);
	}
	bCalls = Okafor->IsFollowing() && !bToLine && Okafor->TakeCall();

	// on the line
	if (HoistFor >= 0.f)
	{
		HoistFor += DeltaSeconds;
		HoistSpeed = FMath::Min(HoistTop17, 9.0 + 13.0 * HoistFor);
		Height += HoistSpeed * DeltaSeconds;
		const double Turn = 7.0 * FMath::Sin(0.5 * HoistFor);
		const FVector Sway(4.0 * FMath::Sin(0.8 * HoistFor), 3.0 * FMath::Sin(0.63 * HoistFor), 0.0);
		Okafor->SetActorLocationAndRotation(LineAt + FVector(0.0, 0.0, ATDPerson::SitsAt + Height) + Sway, FRotator(0.0, HangYaw + Turn, 0.0));
		if (Winch != nullptr) { Winch->SetWorldLocation(FVector(LineAt.X, LineAt.Y, LineAt.Z + 900.0)); }
		bUp |= HoistFor > HoistLong17;
	}
	else if (bEnded && bClipped && (HoistWait += DeltaSeconds) > 1.1f && !Logic.HasMoreToSay())
	{
		HoistFor = 0.f;
		HangYaw = Okafor->GetActorRotation().Yaw;
		Okafor->Stay();
		Okafor->SetActorEnableCollision(false);
		Okafor->Change(HangLoop.IsNull() ? nullptr : HangLoop.LoadSynchronous(), true, 1.3f);
		if (USoundBase* S = Sounds.FindRef(TEXT("Winch"))) { Winch = UGameplayStatics::SpawnSoundAtLocation(this, S, LineAt + FVector(0.0, 0.0, 900.0), FRotator::ZeroRotator, 0.7f, 1.f, 0.f, Fade); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] the winch takes him up"));
	}

	// the torch goes with his fist, its light where he looks
	if (!bTorch) { return; }
	const FTransform Hand = Torch->GetComponentTransform();
	const FVector Lens = Hand.TransformPosition(TorchLens);
	LooksFor -= DeltaSeconds;
	FVector Want;
	const FVector Eli = Who->GetActorLocation();
	if (LooksFor > 0.f) { Want = RingAt; }
	else if (HoistFor >= 0.f) { Want = LineAt + StreetAlong.GetSafeNormal2D() * 420.0 + FVector(120.0 * FMath::Sin(0.6 * HoistFor), 90.0 * FMath::Sin(0.43 * HoistFor), 0.0); }
	else if (bClipped || bToLine) { Want = Eli + FVector(0.0, 0.0, -45.0); }
	else
	{
		// past Eli, on to where he goes
		if (Who->GetVelocity().Size2D() > 25.0) { Goes = Who->GetVelocity().GetSafeNormal2D(); }
		else if (Goes.IsNearlyZero()) { Goes = bOut ? -StreetAlong.GetSafeNormal2D() : -ShopFrame.GetUnitAxis(EAxis::X).GetSafeNormal2D(); }
		const float Clock = GetWorld()->GetTimeSeconds();      // he looks at what he likes on the way
		Want = Eli + Goes * 640.0 + FVector::CrossProduct(FVector::UpVector, Goes) * (70.0 + 170.0 * FMath::Sin(0.31f * Clock)) + FVector(0.0, 0.0, -35.0 + 55.0 * FMath::Sin(0.22f * Clock + 1.3f));
	}
	BeamAt = BeamAt.IsZero() ? Want : FMath::VInterpTo(BeamAt, Want, DeltaSeconds, 2.6f);
	const float Now = GetWorld()->GetTimeSeconds();
	const FVector Shiver(3.0 * FMath::Sin(3.1f * Now), 3.0 * FMath::Sin(2.3f * Now + 1.f), 2.0 * FMath::Sin(4.3f * Now));      // an old man's hand
	const FRotator Way = (BeamAt + Shiver - Lens).Rotation();
	Beam->SetWorldLocationAndRotation(Lens, Way);
	Spill->SetWorldLocationAndRotation(Lens, Way);
}

void ATDMissionShop::PlaceSpanning(UStaticMeshComponent* Rope, const FVector& A, const FVector& B, float Thick) const
{
	const FVector Span = B - A;
	const double Long = FMath::Max(Span.Size(), 1.0);
	Rope->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(Span / Long).ToQuat(), (A + B) * 0.5, FVector(Thick / 100.0, Thick / 100.0, Long / 100.0)));
}

void ATDMissionShop::TickLines(ATDCharacter* /*Who*/)
{
	FVector Hook = LineAt + FVector(0.0, 0.0, 118.0);
	if (bClipped && Okafor != nullptr)
	{
		const FVector Waist = Okafor->GetActorLocation() + FVector(0.0, 0.0, HoistFor >= 0.f ? 24.0 : 14.0) + Okafor->GetActorForwardVector() * 16.0;
		Hook = Waist + FVector(0.0, 0.0, HookOver17);
		// the box goes up after him on a cord of its own
		const double Cord = 190.0;
		if (Box != nullptr && HoistFor >= 0.f)
		{
			const FVector Top = Waist - FVector(0.0, 0.0, Cord);
			const FVector Was = Box->GetActorLocation();
			if (Top.Z > BoxBase.Z) { Box->SetActorLocation(FVector(FMath::Lerp(Was.X, Top.X, 0.05), FMath::Lerp(Was.Y, Top.Y, 0.05), Top.Z)); }
		}
		if (Box != nullptr) { PlaceSpanning(BoxCord, Waist, Box->GetActorLocation() + FVector(0.0, 0.0, 27.0), 0.7f); }
	}
	PlaceSpanning(WinchLine, Hook, FVector(LineAt.X, LineAt.Y, RimZ), 1.3f);
	PlaceSpanning(OwnLine, OwnAt + FVector(0.0, 0.0, 4.0), FVector(OwnAt.X, OwnAt.Y, RimZ), 1.05f);
}

// ------------------------------------------------------------------ the mission
void ATDMissionShop::SwitchSpots()
{
	const auto Set = [](ATDMissionSpot* Spot, bool bOn) { if (Spot != nullptr) { Spot->SetEnabled(bOn); } };
	Set(Lift, (LastStep == EStep::Shutter || LastStep == EStep::Wade) && !bLifted);
	for (int32 I = 0; I < Frozen.Num(); ++I) { Set(Frozen[I], LastStep == EStep::Empty && I == Taken && !bShoved && !Logic.HasMoreToSay()); }      // one price at a time
	Set(Shove, LastStep == EStep::Shove && !bShoved && !Logic.HasMoreToSay());
	Set(OpenHatch, LastStep == EStep::Hatch && !bHatch && Slid >= SlidesBy);
	Set(TakeBox, LastStep == EStep::Box && !bBox);
	Set(ClipHim, LastStep == EStep::Clip && !bClipped && Okafor != nullptr && FVector::Dist2D(Okafor->GetActorLocation(), LineAt) < 60.0);
	Set(ClipSelf, LastStep == EStep::Self && !bSelf && !Logic.HasMoreToSay());
	if (Under != nullptr) { Under->bOpen = bLifted && !bInCellar && (LastStep < EStep::Climb || (LastStep == EStep::Out && ComesIn < 0.f)); }
	if (Steps != nullptr) { Steps->bOpen = bHatch && HatchMove.Now >= 1.f && (LastStep == EStep::Down || (LastStep == EStep::Climb && bTorch && !Logic.HasMoreToSay())); }
	if (Okafor != nullptr)
	{
		Okafor->TalkFirst = LastStep == EStep::Okafor && !bAsked ? FName(TEXT("M17_Okafor_01")) : LastStep == EStep::Word && !bEnded && !Logic.HasMoreToSay() ? FName(TEXT("M17_Okafor_11")) : NAME_None;
		if (LastStep == EStep::Word) { Okafor->SetActorEnableCollision(HoistFor < 0.f); }
	}
}

void ATDMissionShop::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr) { return; }
	BindTo(Who);
	const FVector Feet = Who->GetActorLocation() - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());

	if (Water != nullptr) { Water->bLetsHimBe = bInCellar || (Steps != nullptr && Steps->IsBusy()); }      // the cellar has its own

	A17::Input In;
	In.ToWater = WaterMetres() - StreetMetres(Feet);
	In.Depth = Water != nullptr && !Water->bLetsHimBe ? Water->GetDepthAt(Feet) : 0.0;
	In.ToShop = Shutter != nullptr ? FVector::Dist2D(Feet, ShutterBase) / 100.0 : 100.0;
	In.bLifted = bLifted;
	In.bInShop = bInShop && !bInCellar;
	In.ToFreezer = Freezer != nullptr ? FVector::Dist2D(Feet, Freezer->GetActorLocation()) / 100.0 : 100.0;
	In.Taken = Taken;
	In.bShoved = bShoved && Slid >= SlidesBy;
	In.bHatch = bHatch;
	In.bInCellar = bInCellar;
	In.bAsked = bAsked;
	In.bBox = bBox;
	In.bOut = bOut;
	In.Behind = Okafor != nullptr && Okafor->IsFollowing() ? Okafor->GetBehind() / 100.0 : 0.0;
	In.ToLine = FVector::Dist2D(Feet, LineAt) / 100.0;
	In.bClipped = bClipped;
	In.bEnded = bEnded;
	In.bUp = bUp;
	In.bSelf = bSelf;
	In.bCalls = bCalls;
	In.bSpoken = (Who->Radio != nullptr && Who->Radio->IsTalking()) || (Who->Talk != nullptr && Who->Talk->IsTalking()) || RingsLeft > 0 || RingIn > 1.7f;
	const FString Up = Who->Interaction != nullptr ? Who->Interaction->GetToast().ToString() : FString();
	In.bBusy = (Who->Talk != nullptr && Who->Talk->IsTalking()) || (Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract()) || (!Up.IsEmpty() && Up != LastPrompt) || (Under != nullptr && Under->IsBusy())
		|| (Steps != nullptr && Steps->IsBusy()) || (LastStep == EStep::Word && (bEnded || HoistFor >= 0.f)) || (LastStep == EStep::Hatch && Slid < SlidesBy);
	const std::vector<A17::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.7 step: %s; %.1f m down the street, %.0f cm of water, %s, he is %.1f m behind"), UTF8_TO_TCHAR(A17::StepName(LastStep)), StreetMetres(Feet), In.Depth,
			bInCellar ? TEXT("in the cellar") : bInShop ? TEXT("in the shop") : TEXT("outside"), In.Behind);
	}
	for (const A17::Cue& Cue : Cues) { Act(Cue, Who); }
	RingIn = RingsLeft > 0 ? RingIn : FMath::Max(RingIn - DeltaSeconds, 0.f);

	KeepRainOut(((Who->GetPawnViewLocation() - ShopFrame.GetLocation()) | ShopFrame.GetUnitAxis(EAxis::X)) > -8.0 && (bInShop || bInCellar || (Under != nullptr && Under->IsBusy())));
	SwitchSpots();
	TickShop(DeltaSeconds);
	TickWater(DeltaSeconds);
	TickBox(DeltaSeconds, Who);
	TickHim(DeltaSeconds, Who);
	TickLines(Who);

	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits)
			{
				UE_LOG(LogTemp, Display, TEXT("[TD m17] auto: does not go on to the next mission"));
				if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 2.f, FLinearColor::Black, true, false); }
			}
			else if (!Game->MissionDone(TEXT("M17"), 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionShop::Act(const A17::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A17::CueKind::Radio:
	case A17::CueKind::Phone:
	case A17::CueKind::Say:
		if (Who->Radio != nullptr)
		{
			// the shop's telephone is held to Moss's radio at the other end, so both come out of the same earpiece
			const bool bAloud = Cue.Kind == A17::CueKind::Say;
			const bool bOk = bAloud ? Who->Radio->SayAloud(FName(*Text)) : Who->Radio->Say(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), bAloud ? TEXT("aloud") : TEXT("radio"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A17::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A17::CueKind::Ring:
		RingsLeft = FMath::RoundToInt32(Cue.Number);
		RingIn = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] the shop's telephone rings, %d times"), RingsLeft);
		break;
	case A17::CueKind::Lift:
		Sound2D(TEXT("Lift"), 0.7f);
		break;
	case A17::CueKind::Bell:
		BellLoud = FMath::Clamp(static_cast<float>(Cue.Number), 0.1f, 1.f);
		BellFor = 0.f;
		if (Bell != nullptr) { Sound(TEXT("Bell"), Bell->GetActorLocation(), 0.5f + 0.5f * BellLoud); }
		if (BellLoud < 0.6f) { UTDFearSubsystem::ReportScare(this, ShutterBase, 0.5f, 6000.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] the shop bell"));
		break;
	case A17::CueKind::Rings:
	{
		// the place that is nearest to so many metres from him and that he can see
		const FVector Eyes = Who->GetPawnViewLocation(), View = Who->GetControlRotation().Vector();
		double Best = TNumericLimits<double>::Max();
		for (const FVector2D& P : RingPlaces)
		{
			const FVector At(P.X, P.Y, Water != nullptr ? Water->SurfaceZ : Eyes.Z);
			const double Off = FMath::Abs(FVector::Dist2D(At, Eyes) / 100.0 - Cue.Number) + (((At - Eyes).GetSafeNormal2D() | View) > 0.3 ? 0.0 : 6.0);
			if (Off < Best) { Best = Off; RingAt = At; }
		}
		if (Water != nullptr && RingPlaces.Num() > 0)
		{
			Water->RingAt(RingAt, 4.2f);
			RippleIn = 0.8f;
			WakeFrom = WakeTo = RingAt;
			Best = TNumericLimits<double>::Max();
			for (const FVector2D& P : RingPlaces)
			{
				// on to the place that lies four metres on and not nearer to him
				const FVector At(P.X, P.Y, RingAt.Z);
				const double Off = FMath::Abs(FVector::Dist2D(At, RingAt) - 420.0) + FMath::Max(0.0, FVector::Dist2D(RingAt, Eyes) - FVector::Dist2D(At, Eyes));
				if (FVector::Dist2D(At, RingAt) > 120.0 && Off < Best) { Best = Off; WakeTo = At; }
			}
			WakeFor = 0.f;
		}
		Sound(RipplesSeen++ % 2 == 0 ? TEXT("Swirl_01") : TEXT("Swirl_02"), RingAt, 0.9f);
		UTDFearSubsystem::ReportScare(this, RingAt, 0.32f, 2200.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] rings on the water, %.1f m from him"), FVector::Dist2D(RingAt, Eyes) / 100.0);
		break;
	}
	case A17::CueKind::Rise:
		Rises = Cue.Number;
		Sound(TEXT("Rise"), Shutter != nullptr ? ShutterBase : Who->GetActorLocation(), 0.8f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] the water comes up by %.0f cm"), Rises);
		break;
	case A17::CueKind::Look:
		LooksFor = 4.5f;
		if (Okafor != nullptr) { Okafor->TurnTo(RingAt, 4.f); }
		break;
	case A17::CueKind::Lamp:
		GetUp();
		bTorch = true;
		Sound(TEXT("Torch"), Okafor != nullptr ? Okafor->GetActorLocation() : Who->GetActorLocation(), 0.8f);
		if (UStaticMesh* Mesh = TorchMesh.LoadSynchronous()) { Torch->SetStaticMesh(Mesh); }
		if (Okafor != nullptr && Okafor->GetHuman() != nullptr)
		{
			Okafor->GetHuman()->Fix(Torch, TEXT("hand_r"), FTransform::Identity);
			Torch->SetRelativeTransform(TorchOnHand);
			if (UMaterialInstanceDynamic* Lens = Torch->CreateDynamicMaterialInstance(FMath::Max(Torch->GetMaterialIndex(TEXT("M_Okafor_TorchLens")), 0))) { Lens->SetScalarParameterValue(TEXT("Glow"), 30.f); }
		}
		Beam->SetVisibility(true);
		Spill->SetVisibility(true);
		break;
	case A17::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.7 done"));
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.8f, FLinearColor::Black, true, true); }
		}
		HomeIn = 2.8f;
		break;
	}
}

// ------------------------------------------------------------------ TD_M17
void ATDMissionShop::Command(const TArray<FString>& Args)
{
	const FString What = Args.Num() > 0 ? Args[0].ToLower() : FString();
	ATDCharacter* Who = BoundTo.Get();
	if (What == TEXT("auto"))
	{
		bAuto = true;
		bQuits = Args.Contains(TEXT("quit"));
		const int32 First = Args.Find(TEXT("from"));
		AutoStage = First != INDEX_NONE && Args.IsValidIndex(First + 1) ? FCString::Atoi(*Args[First + 1]) : 0;
		AutoWait = 3.f;
		AutoClock = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m17] auto: on"));
		return;
	}
	if (What == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep Step = A17::StepFromName(TCHAR_TO_UTF8(*Args[1].ToLower()));
		const auto Feet = [](const ATDSqueeze* Gap, bool bIn) { return Gap->GetActorTransform().TransformPosition(bIn ? Gap->InsideFeet : Gap->OutsideFeet); };
		bLifted = Step > EStep::Shutter;
		ShutterMove.Want = bLifted ? 1.f : 0.f;
		bInCellar = Step >= EStep::Okafor && Step <= EStep::Climb;
		bInShop = (Step > EStep::Under && Step <= EStep::Out);
		Taken = Step > EStep::Empty ? Frozen.Num() : 0;
		for (int32 I = 0; I < Taken && I < FrozenThings.Num() && I < FrozenOut.Num(); ++I) { if (FrozenThings[I] != nullptr) { FrozenThings[I]->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); FrozenThings[I]->SetActorTransform(FrozenOut[I]); } }
		bShoved = Step > EStep::Shove;
		if (bShoved) { SlideSpeed = 400.0; }
		bHatch = Step > EStep::Hatch;
		HatchMove.Want = bHatch ? 1.f : 0.f;
		bAsked = Step > EStep::Okafor;
		if (Step > EStep::Box && !bBox) { TakeTheBox(Who); }
		bOut = Step > EStep::Out;
		if (Step > EStep::Climb) { A17::Cue Lamp; Lamp.Kind = A17::CueKind::Lamp; Act(Lamp, Who); }
		if (Step > EStep::Out) { Rises = 20.0; }
		if (bInCellar && Steps != nullptr) { AutoAt(Who, Feet(Steps, true), Okafor != nullptr ? Okafor->GetActorLocation() : GetActorLocation()); }
		else if (Step == EStep::Out && Steps != nullptr) { AutoAt(Who, Feet(Steps, false), ShutterBase); ComesIn = 0.5f; }
		else if (bInShop && Under != nullptr) { AutoAt(Who, Feet(Under, true), Freezer != nullptr ? Freezer->GetActorLocation() : GetActorLocation()); }
		else if (Step >= EStep::Clip) { AutoAt(Who, LineAt + StreetAlong * 170.0, LineAt); ComeAlong(LineAt + StreetAlong * 330.0, LineAt); }
		else if (Step >= EStep::Shutter && Under != nullptr) { AutoAt(Who, Feet(Under, false), bOut ? StreetAt : ShutterBase); if (bOut) { ComeAlong(OutAt, StreetAt); } }
		const std::vector<A17::Cue> Cues = Logic.GoTo(Step);
		LastStep = Logic.GetStep();
		for (const A17::Cue& Cue : Cues) { if (Cue.Kind != A17::CueKind::Done) { Act(Cue, Who); } }
	}
	UE_LOG(LogTemp, Display, TEXT("[TD m17] step: %s; %d of %d things out, freezer %.0f cm down, water +%.0f cm, he is %.0f cm behind"), UTF8_TO_TCHAR(A17::StepName(Logic.GetStep())), Taken, Frozen.Num(), Slid, Risen, Okafor != nullptr ? Okafor->GetBehind() : -1.0);
}

void ATDMissionShop::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m17] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionShop::AutoLook(ATDCharacter* Who, const FVector& At) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((At - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionShop::AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt) const
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->SetActorLocation(Feet + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 6.0), false, nullptr, ETeleportType::TeleportPhysics);
	AutoLook(Who, LookAt);
}

// The whole mission by itself, through the functions the keys use, on his own feet all the way.
void ATDMissionShop::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f || Who->Interaction == nullptr) { return; }
	if (Who->Talk != nullptr && Who->Talk->IsTalking())
	{
		Who->Talk->Pick(0);
		AutoWait = 0.8f;
		return;
	}
	const auto Use = [this, Who](AActor* Target, const TCHAR* What)
	{
		const bool bSeen = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m17] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
	};
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m17] auto: NOT there after %.0f s, step %s"), Longest, UTF8_TO_TCHAR(A17::StepName(LastStep))); }
		return true;
	};
	const auto WalkTo = [this, Who](const FVector& To, double Near, float Longest)
	{
		const FVector Here = Who->GetActorLocation();
		if (FVector::Dist2D(Here, To) < Near) { return true; }
		const FVector Dir = (To - Here).GetSafeNormal2D();
		if (AutoClock > Longest)
		{
			FHitResult Hit;
			const FCollisionQueryParams Params(SCENE_QUERY_STAT(TDAutoFeet17), false, Who);
			GetWorld()->SweepSingleByChannel(Hit, Here + FVector(0.0, 0.0, 4.0), Here + Dir * 40.0 + FVector(0.0, 0.0, 4.0), FQuat::Identity, ECC_Pawn, Who->GetCapsuleComponent()->GetCollisionShape(), Params);
			UE_LOG(LogTemp, Display, TEXT("[TD m17] feet: STUCK at %s, %.0f cm from %s, held by %s at %s"), *Here.ToCompactString(), FVector::Dist2D(Here, To), *To.ToCompactString(),
				Hit.GetActor() != nullptr ? *Hit.GetActor()->GetActorNameOrLabel() : TEXT("nothing"), *Hit.ImpactPoint.ToCompactString());
			AutoShot(TEXT("stuck"));
			AutoAt(Who, FVector(To.X, To.Y, Here.Z - Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 20.0), To + Dir * 200.0);
			return true;
		}
		Who->AddMovementInput(Dir, 1.f);
		return false;
	};
	const auto Route = [this, &WalkTo](std::initializer_list<FVector> Points, double Near, float Longest)
	{
		if (AutoLeg < static_cast<int32>(Points.size()) && WalkTo(*(Points.begin() + AutoLeg), Near, Longest * (AutoLeg + 1))) { ++AutoLeg; }
		return AutoLeg >= static_cast<int32>(Points.size());
	};
	const auto Once = [this](const TCHAR* What) { if (ShotStage != AutoStage) { ShotStage = AutoStage; AutoShot(What); } };
	const auto OnRoad = [this](double S, double Q)
	{
		const FVector Along = StreetAlong.GetSafeNormal(), Right = FVector::CrossProduct(FVector::UpVector, Along).GetSafeNormal();
		return StreetAt + Along * (100.0 * S) + Right * (100.0 * Q);
	};
	const FVector His = Okafor != nullptr ? Okafor->GetActorLocation() + FVector(0.0, 0.0, 45.0) : FVector::ZeroVector;
	const FVector Icebox = Freezer != nullptr ? Freezer->GetActorLocation() : FVector::ZeroVector;
	switch (AutoStage)
	{
	case 0: if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); } AutoLook(Who, OnRoad(18.0, 0.0) + FVector(0.0, 0.0, 150.0)); AutoNext(0.8f); break;
	case 1: AutoShot(TEXT("the start")); AutoNext(1.f); break;
	case 2: Once(TEXT("the line at his back")); if (Until(LastStep >= EStep::Street, 75.f)) { AutoNext(0.5f); } break;
	case 3: AutoLook(Who, OnRoad(20.0, 0.0) + FVector(0.0, 0.0, 150.0)); if (WalkTo(OnRoad(8.5, 0.1), 60.0, 12.f)) { AutoNext(0.4f); } break;
	case 4: AutoShot(TEXT("down the street")); AutoNext(0.1f); break;
	case 5: AutoLook(Who, OnRoad(5.0, -9.0) + FVector(0.0, 0.0, 250.0)); AutoNext(0.6f); break;
	case 6: AutoShot(TEXT("the houses")); AutoNext(0.2f); break;
	case 7: AutoLook(Who, ShutterBase + FVector(0.0, 0.0, 130.0)); if (WalkTo(OnRoad(WaterMetres() + 2.0, 0.0), 60.0, 14.f)) { AutoNext(1.2f); } break;
	case 8: AutoShot(TEXT("in the water")); AutoNext(0.1f); break;
	case 9: AutoLook(Who, ShutterBase + FVector(0.0, 0.0, 130.0)); if (WalkTo(OnRoad(22.5, 0.4), 60.0, 40.f)) { AutoNext(0.5f); } break;
	case 10: AutoShot(TEXT("before the shop")); AutoNext(0.1f); break;
	case 11: if (WalkTo(Under != nullptr ? Under->GetOutsideFeet() : ShutterBase, 45.0, 20.f)) { if (Lift != nullptr) { AutoLook(Who, Lift->GetActorLocation()); } AutoNext(1.4f); } break;
	case 12: AutoShot(TEXT("the shutter")); if (Until(LastStep >= EStep::Shutter, 6.f)) { Use(Lift, TEXT("lift the shutter")); AutoNext(1.6f); } break;
	case 13: AutoShot(TEXT("half way up")); AutoNext(0.1f); break;
	case 14: if (Until(bLifted, 12.f)) { if (Under != nullptr) { AutoLook(Who, Under->GetActorLocation()); } AutoNext(1.8f); } break;
	case 15: AutoShot(TEXT("under it")); Use(Under, TEXT("in")); AutoNext(1.5f); break;
	case 16: AutoShot(TEXT("in between")); AutoNext(0.1f); break;
	case 17: if (Until(bInShop, 12.f)) { AutoLook(Who, InShop(600.0, 0.0, 110.0)); AutoNext(1.0f); } break;
	case 18: AutoShot(TEXT("the shop")); AutoNext(2.5f); break;
	case 19: AutoLook(Who, InShop(640.0, 60.0, 90.0)); if (Route({InShop(140.0, -100.0, 0.0), InShop(220.0, -72.0, 0.0)}, 32.0, 9.f)) { AutoNext(0.4f); } break;
	case 20: AutoShot(TEXT("along the counter")); AutoNext(0.1f); break;
	case 21: AutoLook(Who, Icebox + FVector(0.0, 0.0, 60.0)); if (Route({InShop(480.0, -62.0, 0.0), InShop(585.0, -30.0, 0.0)}, 32.0, 10.f)) { AutoNext(0.8f); } break;
	case 22: Once(TEXT("the freezer")); if (Until(LastStep >= EStep::Empty && !Logic.HasMoreToSay(), 40.f)) { AutoGoal = 0; AutoNext(0.4f); } break;
	case 23:
		if (Taken < AutoGoal && AutoClock < 9.f) { break; }
		if (AutoGoal > 0 && ShotStage != 100 + AutoGoal) { ShotStage = 100 + AutoGoal; AutoShot(TEXT("one thing out")); }
		if (AutoGoal >= Frozen.Num()) { AutoNext(2.5f); break; }
		if (Frozen[AutoGoal] != nullptr) { AutoLook(Who, Frozen[AutoGoal]->GetActorLocation()); }
		if (Frozen[AutoGoal] != nullptr && !Frozen[AutoGoal]->bEnabled && AutoClock < 20.f) { AutoGoalAt = AutoClock; break; }
		if (AutoClock < AutoGoalAt + 0.7f) { break; }
		Use(Frozen[AutoGoal], TEXT("take it out"));
		++AutoGoal;
		AutoGoalAt = 0.f;
		AutoClock = 0.f;
		break;
	case 24: if (Until(LastStep >= EStep::Shove && Shove != nullptr && Shove->bEnabled, 25.f)) { if (Shove != nullptr) { AutoLook(Who, Shove->GetActorLocation()); } AutoNext(1.f); } break;
	case 25: Use(Shove, TEXT("push the freezer")); AutoNext(2.4f); break;
	case 26: AutoShot(TEXT("it goes")); AutoNext(0.1f); break;
	case 27: if (Until(Slid >= SlidesBy, 9.f)) { AutoShot(TEXT("where it stopped")); if (OpenHatch != nullptr) { AutoLook(Who, OpenHatch->GetActorLocation()); } AutoNext(4.f); } break;
	case 28: AutoShot(TEXT("the hatch")); Use(OpenHatch, TEXT("open the hatch")); AutoNext(3.f); break;
	case 29: if (Until(HatchMove.Now >= 1.f, 9.f)) { AutoLook(Who, InShop(635.0, 70.0, 6.0)); AutoNext(1.f); } break;
	case 30: AutoShot(TEXT("down the hatch")); Use(Steps, TEXT("climb down")); AutoNext(0.5f); break;
	case 31: if (Until(bInCellar, 12.f)) { AutoLook(Who, His); AutoNext(1.f); } break;
	case 32: Once(TEXT("Mr Okafor")); if (WalkTo(His + (Who->GetActorLocation() - His).GetSafeNormal2D() * 130.0, 30.0, 6.f)) { AutoLook(Who, His); AutoNext(0.8f); } break;
	case 33: AutoShot(TEXT("his face")); Use(Okafor, TEXT("talk to him")); AutoNext(1.f); break;
	case 34: if (Until(bAsked, 60.f) && (TakeBox == nullptr || WalkTo(TakeBox->GetActorLocation(), 105.0, 70.f))) { if (TakeBox != nullptr) { AutoLook(Who, TakeBox->GetActorLocation()); } AutoNext(2.5f); } break;
	case 35: AutoShot(TEXT("the box")); Use(TakeBox, TEXT("take the box")); AutoNext(1.f); break;
	case 36: if (Until(bBox, 8.f)) { AutoLook(Who, His); AutoNext(1.6f); } break;
	case 37: AutoShot(TEXT("the box over his head")); AutoNext(0.1f); break;
	case 38: if (Until(bTorch && !Logic.HasMoreToSay(), 45.f)) { AutoLook(Who, His); AutoNext(1.f); } break;
	case 39: AutoShot(TEXT("his light")); AutoNext(0.1f); break;
	case 40: if (Steps != nullptr && WalkTo(Steps->GetActorTransform().TransformPosition(Steps->InsideFeet), 45.0, 8.f)) { AutoLook(Who, Steps->GetActorLocation()); AutoNext(1.f); } break;
	case 41: Use(Steps, TEXT("climb up")); AutoNext(1.f); break;
	case 42: if (Until(!bInCellar, 12.f)) { AutoLook(Who, ShutterBase + FVector(0.0, 0.0, 90.0)); AutoNext(3.f); } break;
	case 43: AutoLook(Who, His); AutoNext(0.6f); break;
	case 44: AutoShot(TEXT("he has come up")); AutoNext(0.1f); break;
	case 45: AutoLook(Who, ShutterBase + FVector(0.0, 0.0, 90.0)); if (Route({InShop(480.0, -62.0, 0.0), InShop(220.0, -72.0, 0.0)}, 38.0, 9.f)) { AutoNext(0.05f); } break;
	case 46: AutoLook(Who, ShutterBase + FVector(0.0, 0.0, 90.0)); if (Under != nullptr && WalkTo(Under->GetActorTransform().TransformPosition(Under->InsideFeet), 45.0, 14.f)) { AutoLook(Who, Under->GetActorLocation()); AutoNext(1.5f); } break;
	case 47: AutoShot(TEXT("out under the shutter")); Use(Under, TEXT("out")); AutoNext(1.f); break;
	case 48: Once(TEXT("the box before him")); if (Until(bOut, 12.f)) { AutoLook(Who, OnRoad(12.0, 0.0) + FVector(0.0, 0.0, 150.0)); AutoNext(0.8f); } break;
	case 49: AutoShot(TEXT("the street again")); AutoNext(0.1f); break;
	case 50: AutoLook(Who, OnRoad(0.0, 0.0) + FVector(0.0, 0.0, 150.0)); if (WalkTo(OnRoad(20.0, 0.0), 60.0, 30.f)) { AutoNext(3.f); } break;
	case 51: AutoShot(TEXT("his light on the way")); AutoLook(Who, His); AutoNext(0.5f); break;
	case 52: AutoShot(TEXT("he wades after him")); AutoNext(0.1f); break;
	case 53: AutoLook(Who, OnRoad(0.0, 0.0) + FVector(0.0, 0.0, 150.0)); if (WalkTo(OnRoad(13.0, 0.0), 60.0, 30.f)) { AutoNext(5.f); } break;
	case 54: AutoLook(Who, RingAt); AutoShot(TEXT("where the rings were")); AutoNext(1.f); break;
	case 55: AutoLook(Who, LineAt + FVector(0.0, 0.0, 120.0)); if (WalkTo(LineAt + StreetAlong * 165.0, 40.0, 30.f)) { AutoNext(1.f); } break;
	case 56: Once(TEXT("at the line")); AutoLook(Who, His); if (Until(ClipHim != nullptr && ClipHim->bEnabled, 60.f)) { AutoLook(Who, ClipHim != nullptr ? ClipHim->GetActorLocation() : His); AutoNext(1.f); } break;
	case 57: AutoShot(TEXT("he stands under the line")); Use(ClipHim, TEXT("clip him in")); AutoNext(1.f); break;
	case 58: if (Until(bClipped && LastStep == EStep::Word, 9.f)) { AutoLook(Who, His); AutoNext(1.2f); } break;
	case 59: AutoShot(TEXT("clipped in")); Use(Okafor, TEXT("a word")); AutoNext(1.5f); break;
	case 60: if (Until(HoistFor > 1.2f, 45.f)) { AutoLook(Who, His); AutoNext(0.3f); } break;
	case 61: AutoShot(TEXT("he goes up")); AutoNext(3.f); break;
	case 62: AutoLook(Who, His); AutoShot(TEXT("and up")); AutoNext(4.f); break;
	case 63: AutoLook(Who, His); AutoShot(TEXT("the light goes with him")); AutoNext(1.f); break;
	case 64: if (Until(LastStep == EStep::Self && !Logic.HasMoreToSay(), 70.f)) { AutoLook(Who, ShutterBase + FVector(0.0, 0.0, 150.0)); AutoNext(0.8f); } break;
	case 65: Once(TEXT("nobody there")); if (ClipSelf != nullptr && WalkTo(ClipSelf->GetActorLocation(), 110.0, 8.f)) { AutoLook(Who, ClipSelf->GetActorLocation()); AutoNext(1.f); } break;
	case 66: Use(ClipSelf, TEXT("clip himself in")); AutoNext(2.f); break;
	case 67: if (Until(LastStep == EStep::Done, 12.f)) { AutoNext(4.5f); } break;
	default:
		UE_LOG(LogTemp, Display, TEXT("[TD m17] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A17::StepName(LastStep)), AutoShots);
		bAuto = false;
		if (APlayerController* PC = bQuits ? Cast<APlayerController>(Who->GetController()) : nullptr) { PC->ConsoleCommand(TEXT("quit")); }
		break;
	}
}

#undef LOCTEXT_NAMESPACE
