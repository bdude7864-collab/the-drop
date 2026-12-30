// THE DROP - mission 2.6 in a level. See TDMissionFlood.h.
#include "Mission/TDMissionFlood.h"

#include "Animation/AnimSequence.h"
#include "Body/TDColdComponent.h"
#include "Body/TDHeadMotionComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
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
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UI/TDFonts.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Text/STextBlock.h"
#include "World/TDWadeZone.h"

namespace
{
	namespace A26 = TD::Mission::FloodPulse;

	FAutoConsoleCommandWithWorldAndArgs CommandM26(TEXT("TD_M26"), TEXT("Mission 2.6: TD_M26 step | goto <step> [scene] | goto up|rise <seconds> | auto [quit] [from <stage>] | level <m>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionFlood> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m26] no mission 2.6 in this level"));
		}));

	constexpr double LevelWest26 = -26.4, LevelEast26 = -6.5, LevelRise26 = 0.7;     // m: the level's two ends, and how much higher the west one lies
	constexpr float ClimbSpeed26 = 0.62f;                                             // m/s, hand over hand, in wet gloves
	constexpr double LadderTop26 = A26::LoftFloor + 0.05;
	const FVector OffLadder26(0.55, 3.85, A26::LoftFloor);                            // m: where he stands when he is up
	const FVector HerLoft26(1.05, 3.72, A26::LoftFloor), HerSeat26(2.35, 4.35, A26::LoftFloor), HisSeat26(1.55, 4.28, A26::LoftFloor);
	constexpr double FrontFrom26 = 91.0, FrontSpeed26 = 3.2, StreamDeep26 = 0.34;    // s after the first sign, m/s, m: what runs along the level before the room fills
	const TCHAR* const HourText26[] = {TEXT(""), TEXT("THE FIRST HOUR"), TEXT("THE SECOND HOUR"), TEXT("THE THIRD HOUR"), TEXT(""), TEXT("THE FIFTH HOUR"), TEXT("THE SIXTH HOUR"), TEXT("THE SEVENTH HOUR"), TEXT("THE EIGHTH HOUR"), TEXT("THE NINTH HOUR")};
}

ATDMissionFlood::ATDMissionFlood()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;                  // after his own step: on the ladder the ladder says where he is
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void ATDMissionFlood::BeginPlay()
{
	Super::BeginPlay();
	Fades = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fades->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(300.0, 0.0, 0.0);
	A.FalloffDistance = 6500.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;

	TArray<ATDMissionSpot*> All = {LinesSpot.Get(), PacketSpot.Get(), ScratchSpot.Get(), HandSpot.Get(), LadderSpot.Get(), TogetherSpot.Get(), PipeSpot.Get(), ChalkSpot.Get(), StubSpot.Get(), TinSpot.Get(), AnswerSpot.Get(), OpeningSpot.Get()};
	for (const TObjectPtr<ATDMissionSpot>& S : BagSpots) { All.Add(S.Get()); }
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionFlood::HandleSpot);
	}
	if (LadderSpot != nullptr)
	{
		LadderSpot->bHoldsOn = true;
		LadderSpot->OnHoldProgress.AddUObject(this, &ATDMissionFlood::HandleClimb);
		LadderSpot->OnHoldCancelled.AddUObject(this, &ATDMissionFlood::HandleClimbOff);
	}
	for (int32 I = 0; I < Bags.Num(); ++I) { BagUp.Add(-1.f); BagThere.Add(false); }
	for (int32 I = 0; I < Floats.Num(); ++I)
	{
		FloatAt.Add(FVector(0.31 + 1.618 * I, 0.55 + 0.36 * FMath::Frac(0.618 * I), Floats[I] != nullptr && I == 0 ? 0.10 : 0.02));
		Shown(Floats[I], false);
	}
	for (AActor* Later : {GantryGone.Get(), Open.Get(), FoilBag.Get(), Chalk.Get(), Tin.Get(), Water.Get()}) { Shown(Later, false); }

	UStaticMesh* Ball = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UStaticMesh* Rod = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	const auto Shape = [this](UStaticMesh* Mesh)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetupAttachment(RootComponent);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->RegisterComponent();
		C->SetVisibility(false);
		return C;
	};
	FlameShape = Shape(Ball);
	if (FlameGlow != nullptr) { FlameShape->SetMaterial(0, FlameGlow); }
	// what runs along the level, the roller before it, and what comes down the shaft
	UStaticMesh* Sheet = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	Stream = Shape(Sheet);
	UStaticMesh* Tongue = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/TheDrop/Props/Under26/SM_Under26_Tongue.SM_Under26_Tongue"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	bTongue = Tongue != nullptr;
	Apron = Shape(bTongue ? Tongue : Sheet);
	Roller = Shape(Ball);
	Fall = Shape(Rod);
	if (WaterPaint != nullptr)
	{
		for (UStaticMeshComponent* C : {Stream.Get(), Apron.Get(), Roller.Get()})
		{
			if (UMaterialInstanceDynamic* M = C->CreateDynamicMaterialInstance(0, WaterPaint))
			{
				M->SetScalarParameterValue(TEXT("Rough"), 1.f);
				M->SetScalarParameterValue(TEXT("White"), C == Roller ? 0.85f : C == Apron ? 0.55f : 0.22f);
				M->SetScalarParameterValue(TEXT("Rim"), C == Roller ? 2.f : C == Apron ? 1.f : 0.f);       // what is torn at its edges
			}
		}
	}
	if (FallPaint != nullptr) { FallLook = Fall->CreateDynamicMaterialInstance(0, FallPaint); }
	LineShape = Shape(Rod);                                                          // what she pulls the bags up by
	FlameLight = NewObject<UPointLightComponent>(this);
	FlameLight->SetupAttachment(RootComponent);
	FlameLight->SetMobility(EComponentMobility::Movable);
	FlameLight->SetIntensityUnits(ELightUnits::Candelas);
	FlameLight->SetAttenuationRadius(1100.f);
	FlameLight->SetSourceRadius(0.8f);
	FlameLight->bUseTemperature = true;
	FlameLight->Temperature = 2250.f;
	FlameLight->RegisterComponent();
	FlameLight->SetVisibility(false);
	// nobody walks off the loft in the dark: there is only the ladder
	Guard = NewObject<UBoxComponent>(this);
	Guard->SetupAttachment(RootComponent);
	Guard->SetMobility(EComponentMobility::Movable);
	Guard->SetBoxExtent(FVector(310.0, 6.0, 110.0));
	Guard->SetRelativeLocation(FVector(220.0, 334.0, 100.0 * A26::LoftFloor + 110.0));
	Guard->SetCollisionObjectType(ECC_WorldDynamic);
	Guard->SetCollisionResponseToAllChannels(ECR_Ignore);
	Guard->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Guard->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Guard->RegisterComponent();
	if (UStaticMeshComponent* Face = Water != nullptr ? Water->FindComponentByClass<UStaticMeshComponent>() : nullptr) { WaterLook = Face->CreateDynamicMaterialInstance(0); }
	if (Wade != nullptr) { Wade->SurfaceZ = static_cast<float>(GetActorLocation().Z) - 1.0e5f; }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6 flood pulse: Priya %s, %d bags, %d things that swim, water %s, wading %s, gantry %s, heading %s"), *GetNameSafe(Priya), Bags.Num(), Floats.Num(), *GetNameSafe(Water), *GetNameSafe(Wade), *GetNameSafe(Gantry), *GetNameSafe(Shut));
}

void ATDMissionFlood::EndPlay(const EEndPlayReason::Type Reason)
{
	Card(FString());
	Super::EndPlay(Reason);
}

void ATDMissionFlood::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	Logic = A26::Mission();
	if (Who->HeadLamp != nullptr)
	{
		Who->HeadLamp->SetMode(TD::Gear::LampMode::White);
		Who->HeadLamp->SetDarkestExposure(-0.7f);
	}
	if (Who->Cold != nullptr) { Who->Cold->AirC = 8.f; Who->Cold->WindKmh = 0.f; }
	if (Priya != nullptr) { Priya->Follow(TFunction<double(const FVector&)>()); bSheFollows = true; }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6 begins with the player at %s"), *Local(Who->GetActorLocation()).ToCompactString());
}

bool ATDMissionFlood::IsUsingPad() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return It->IsUsingPad(); }
	return false;
}

bool ATDMissionFlood::IsLampOn(const ATDCharacter* Who) const
{
	return Who != nullptr && Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() != TD::Gear::LampMode::Off;
}

void ATDMissionFlood::Shown(AActor* What, bool bThere) const
{
	if (What == nullptr) { return; }
	What->SetActorHiddenInGame(!bThere);
	What->SetActorEnableCollision(bThere);
}

USoundBase* ATDMissionFlood::Load(const TCHAR* Path)
{
	TObjectPtr<USoundBase>* Known = Heard.Find(Path);
	if (Known == nullptr)
	{
		Known = &Heard.Add(Path, LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/%s.%s"), Path, *FPaths::GetCleanFilename(Path)), nullptr, LOAD_Quiet | LOAD_NoWarn));
		if (*Known == nullptr) { UE_LOG(LogTemp, Warning, TEXT("[TD mission] 2.6: no sound %s"), Path); }
	}
	return *Known;
}

void ATDMissionFlood::Sound(const TCHAR* Path, const FVector& Where, float Loud, float Pitch)
{
	if (USoundBase* S = Load(Path)) { UGameplayStatics::PlaySoundAtLocation(this, S, Where, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fades); }
}

// A sound that goes on for as long as it is wanted. Volume 0: not at the moment.
void ATDMissionFlood::Loop(FName Name, const FVector& Where, float Volume, float Pitch)
{
	TObjectPtr<UAudioComponent>* C = Loops.Find(Name);
	if (C == nullptr)
	{
		if (Volume < 0.004f) { return; }
		USoundBase* S = Load(*FString::Printf(TEXT("Flood/S_TD_Flood_%s"), *Name.ToString()));
		if (S == nullptr) { Loops.Add(Name, nullptr); return; }
		C = &Loops.Add(Name, UGameplayStatics::SpawnSoundAtLocation(this, S, Where, FRotator::ZeroRotator, FMath::Max(Volume, 0.001f), Pitch, FMath::FRandRange(0.f, 2.f), Fades, nullptr, false));
	}
	if (*C == nullptr) { return; }
	(*C)->SetWorldLocation(Where);
	(*C)->SetVolumeMultiplier(FMath::Max(Volume, 0.001f));
	(*C)->SetPitchMultiplier(Pitch);
}

double ATDMissionFlood::FloorAt(double X) const
{
	if (X >= 6.5) { return -1.2 * FMath::Clamp((X - 6.5) / 7.0, 0.0, 1.0); }
	return LevelRise26 * FMath::Clamp((LevelEast26 - X) / (LevelEast26 - LevelWest26), 0.0, 1.0);
}

void ATDMissionFlood::Goes(ATDCharacter* Who, const FVector& M, const FVector& LooksAt) const
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	const FVector To = Here(M.X, M.Y, M.Z) + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.0);
	Who->SetActorLocation(To, false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((Here(LooksAt.X, LooksAt.Y, LooksAt.Z) - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionFlood::SheIs(const FVector& M, double Yaw, bool bSits)
{
	if (Priya == nullptr) { return; }
	Priya->Stay();                                             // she may still be on her way to somewhere
	bSheFollows = false;
	Priya->SetActorLocationAndRotation(Here(M.X, M.Y, M.Z) + FVector(0.0, 0.0, bSits ? ATDPerson::SitsAt : 92.0), FRotator(0.0, Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
	if (bSits ? HerSit != nullptr : HerStand != nullptr) { Priya->Change(bSits ? HerSit : HerStand, bSits, 0.3f); }
}

// ------------------------------------------------------------------ what he uses
void ATDMissionFlood::HandleClimb(ATDMissionSpot* /*Spot*/, float /*Progress*/) { bClimbs = true; }
void ATDMissionFlood::HandleClimbOff(ATDMissionSpot* /*Spot*/) { bClimbs = false; }

void ATDMissionFlood::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr || Spot == LadderSpot) { return; }
	const FVector Where = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6 used: %s"), *Spot->SpotId.ToString());
	Used.Add(Spot);
	if (const int32 I = BagSpots.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; }); I != INDEX_NONE)
	{
		Carries = I;
		if (Bags.IsValidIndex(I)) { Shown(Bags[I], false); }
		Sound(TEXT("Flood/S_TD_Flood_Haul"), Where, 0.6f, 1.12f);
		return;
	}
	if (Spot == LinesSpot) { bLines = true; }
	else if (Spot == PacketSpot) { bPacket = true; }
	else if (Spot == ScratchSpot) { bScratch = true; }
	else if (Spot == HandSpot)
	{
		Used.Remove(Spot);
		if (Bags.IsValidIndex(Carries))
		{
			BagUp[Carries] = 0.f;
			if (Bags[Carries] != nullptr) { Bags[Carries]->SetActorHiddenInGame(false); }
			Sound(TEXT("Flood/S_TD_Flood_Haul"), Where, 0.9f);
		}
		Carries = INDEX_NONE;
	}
	else if (Spot == TogetherSpot)
	{
		bTogether = true;
		const bool bFoil = BagThere.IsValidIndex(0) && BagThere[0];
		Shown(FoilBag, bFoil);
		if (FoilBag != nullptr) { FoilBag->SetActorEnableCollision(false); }
		Sound(bFoil ? TEXT("Flood/S_TD_Flood_Foil") : TEXT("Flood/S_TD_Flood_Haul"), Where, 0.8f);
		Goes(Who, HisSeat26, FVector(2.0, 0.0, 3.6));
		Who->Crouch();
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->SetIgnoreMoveInput(true); }
		Chill(Who, bFoil ? 36.3f : 35.8f, 60.f);
	}
	else if (Spot == PipeSpot)
	{
		bBagHigh = true;
		for (int32 I = 0; I < Bags.Num(); ++I)
		{
			if (BagThere[I] && Bags[I] != nullptr) { Bags[I]->SetActorLocation(Here(3.05 + 0.42 * I, 4.42, 4.55)); }
		}
		Sound(TEXT("Flood/S_TD_Flood_Haul"), Where, 0.8f, 0.94f);
	}
	else if (Spot == ChalkSpot)
	{
		bChalk = true;
		if (Chalk != nullptr) { Chalk->SetActorLocation(FVector(Chalk->GetActorLocation().X, Chalk->GetActorLocation().Y, Here(0.0, 0.0, Level + 0.01).Z)); }
		Shown(Chalk, true);
		Sound(TEXT("Flood/S_TD_Flood_Chalk"), Where, 0.8f);
	}
	else if (Spot == StubSpot) { bCandle = true; Sound(TEXT("BadAir/S_TD_BadAir_Light"), Where, 0.7f); }
	else if (Spot == TinSpot) { Heats = 5.5f; Sound(TEXT("Flood/S_TD_Flood_Boil"), Where, 0.6f); }
	else if (Spot == AnswerSpot) { Used.Remove(Spot); bAnswers = true; }
	else if (Spot == OpeningSpot) { bOpening = true; }
}

void ATDMissionFlood::OpenSpots(ATDCharacter* Who)
{
	const auto Set = [this](ATDMissionSpot* Spot, bool bWanted)
	{
		if (Spot == nullptr) { return; }
		const bool bOn = bWanted && !Used.Contains(Spot) && Darkness == EDark::No && !bSwept && !bOnLadder;
		if (Spot->bEnabled != bOn) { Spot->SetEnabled(bOn); }
	};
	const bool bBefore = LastStep == EStep::Marks || LastStep == EStep::Foot, bUpNow = LastStep == EStep::Up || LastStep == EStep::Signs, bWait = LastStep == EStep::Wait;
	Set(LinesSpot, bBefore);
	Set(PacketSpot, bBefore);
	Set(ScratchSpot, bBefore);
	for (ATDMissionSpot* S : BagSpots) { Set(S, bUpNow && Carries == INDEX_NONE); }
	Set(HandSpot, LastStep == EStep::Up && Carries != INDEX_NONE && bSheIsUp && !bHeIsUp);
	const bool bCamp = BagThere.IsValidIndex(0) && BagThere[0];
	Set(TogetherSpot, bWait && LastScene == EScene::Cold);
	if (TogetherSpot != nullptr && TogetherSpot->bEnabled)
	{
		TogetherSpot->Verb = FText::FromString(bCamp ? TEXT("Get into") : TEXT("Sit down"));
		TogetherSpot->SpotName = FText::FromString(bCamp ? TEXT("the foil bag") : TEXT("back to back"));
	}
	Set(PipeSpot, bWait && LastScene == EScene::Second && Level > 3.5 && Handed > 0);
	if (bWait && LastScene == EScene::Second && Handed == 0) { bBagHigh = true; }                     // nothing to hang up
	Set(ChalkSpot, bWait && LastScene == EScene::Candle);
	Set(StubSpot, bWait && LastScene == EScene::Candle && bChalk && bCamp);
	Set(TinSpot, bWait && LastScene == EScene::Candle && bCandle && bCamp && FlameSize > 0.6f);
	Set(OpeningSpot, LastStep == EStep::Down && bGantryGone && Him.Z < 1.2);
	Set(AnswerSpot, bAsked && !bAnswers);
	if (AnswerSpot != nullptr && AnswerSpot->bEnabled)
	{
		AnswerSpot->SetActorLocation(Who->GetPawnViewLocation() + Who->GetControlRotation().Vector() * 95.0);
	}
	// the ladder: from below while there is something to climb away from, from above when the water has gone
	const bool bWants = (LastStep == EStep::Up && !bHeIsUp) || (LastStep == EStep::Down && Him.Z > 2.0 && !bHeIsUp) || (LastStep == EStep::Down && bHeIsUp);
	if (LadderSpot != nullptr)
	{
		const bool bOn = bWants && Darkness == EDark::No && !bSwept && Carries == INDEX_NONE;
		if (LadderSpot->bEnabled != bOn) { LadderSpot->SetEnabled(bOn); }
		const bool bDown = LastStep == EStep::Down;
		LadderSpot->Verb = FText::FromString(bDown ? TEXT("Climb down") : TEXT("Climb"));
		LadderSpot->SetActorLocation(bOnLadder ? Who->GetPawnViewLocation() + FVector(0.0, 46.0, -14.0) : bDown ? Here(Ladder.X, Ladder.Y + 0.05, A26::LoftFloor + 0.75) : Here(Ladder.X, Ladder.Y - 0.05, FloorAt(0.0) + 1.45));
	}
}

// ------------------------------------------------------------------ the water
double ATDMissionFlood::LevelNow(float DeltaSeconds)
{
	if (FixedLevel > -99.0) { return FixedLevel; }
	switch (LastStep)
	{
	case EStep::Signs:
	case EStep::Up:
	case EStep::Rise:
		if (FloodClock < 0.0) { return -1.0; }
		FloodClock += DeltaSeconds;
		return A26::LevelAfter(FloodClock);
	case EStep::Wait: return HourNow > 2.9 && HourNow < 3.1 ? A26::SecondPulse(LastScene == EScene::Second ? Logic.GetSceneClock() : 900.0) : A26::LevelInHour(HourNow);
	case EStep::Down:
	case EStep::Done: return FMath::Max(0.08, A26::LevelInHour(9.0) - 0.0012 * Logic.GetSceneClock());
	default: return -1.0;
	}
}

void ATDMissionFlood::TickWater(float DeltaSeconds, ATDCharacter* Who)
{
	Level = LevelNow(DeltaSeconds);
	Highest = FMath::Max(Highest, Level);
	const double Current = LastStep <= EStep::Rise && FloodClock >= 0.0 ? A26::CurrentAfter(FloodClock) : LastStep == EStep::Wait && LastScene == EScene::Second ? 0.35 : 0.04;
	Rough = FMath::FInterpTo(Rough, static_cast<float>(FMath::Clamp(Current / 1.3, 0.03, 1.0)), DeltaSeconds, 0.8f);
	TickStream();
	const double Z = Here(0.0, 0.0, Level).Z;
	if (Water != nullptr)
	{
		const bool bThere = Level > -0.03;
		if (Water->IsHidden() == bThere) { Water->SetActorHiddenInGame(!bThere); }
		FVector P = Water->GetActorLocation();
		P.Z = Z;
		Water->SetActorLocation(P);
		if (WaterLook != nullptr) { WaterLook->SetScalarParameterValue(TEXT("Rough"), Rough); }
	}
	if (Wade != nullptr) { Wade->SurfaceZ = Level > -0.03 ? static_cast<float>(Z) : static_cast<float>(GetActorLocation().Z) - 1.0e5f; }
	Mud = FMath::FInterpConstantTo(Mud, LastStep >= EStep::Wait ? 1.f : 0.f, DeltaSeconds, 0.05f);
	if (Lines != nullptr)
	{
		if (UMaterialParameterCollectionInstance* Now = GetWorld()->GetParameterCollectionInstance(Lines))
		{
			Now->SetScalarParameterValue(TEXT("LevelZ"), static_cast<float>(Level > -0.03 ? Z : -1.0e6));
			Now->SetScalarParameterValue(TEXT("HighZ"), static_cast<float>(Highest > -0.03 ? Here(0.0, 0.0, Highest).Z : -1.0e6));
			Now->SetScalarParameterValue(TEXT("Mud"), LastStep >= EStep::Down ? 1.f : Mud);
		}
	}
	if (!bGantryGone && Level > A26::GantryGoes)
	{
		bGantryGone = true;
		Shown(Gantry, false);
		Shown(GantryGone, true);
		Sound(TEXT("Flood/S_TD_Flood_Crack"), Here(-3.5, -2.6, 2.6), 1.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6: the gantry goes, %.0f s after the first sign"), FloodClock);
	}
	// what it does to somebody who stands in it
	if (bSwept || bOnLadder || LastStep > EStep::Up || LastStep < EStep::Up || Darkness != EDark::No) { return; }
	const double Runs = Him.X < LevelEast26 && Him.X < FrontAt ? FloorAt(Him.X) + StreamDeep26 - Him.Z : -1.0;
	const double Depth = FMath::Max(Level - Him.Z, Runs);
	const A26::Footing How = A26::FootingIn(Depth, Current);
	if (How == A26::Footing::Pushed) { Who->AddActorWorldOffset(FVector(Current * 55.0 * DeltaSeconds, 0.0, 0.0), true); }
	Lost = How == A26::Footing::Taken ? Lost + DeltaSeconds : 0.f;
	if (Lost > 0.35f) { Swept(Who); }
}

// Before the room fills it runs along the level, knee high, with a roller in front; and the shaft is a waterfall by then.
void ATDMissionFlood::TickStream()
{
	const bool bNow = LastStep <= EStep::Rise && FloodClock >= 0.0;
	FrontAt = bNow && FloodClock > FrontFrom26 ? FMath::Min(LevelWest26 - 1.0 + (FloodClock - FrontFrom26) * FrontSpeed26, LevelEast26 + 1.6) : -100.0;
	const bool bRuns = FrontAt > LevelWest26 && Level < LevelRise26 + StreamDeep26;
	if (Stream != nullptr && Stream->IsVisible() != bRuns) { Stream->SetVisibility(bRuns); }
	const bool bRolls = bRuns && FrontAt < LevelEast26 + 1.5, bPours = bRuns && FrontAt > LevelEast26 && Level < StreamDeep26 + 0.05;
	if (Apron != nullptr && Apron->IsVisible() != bPours) { Apron->SetVisibility(bPours); }
	if (Roller != nullptr && Roller->IsVisible() != bRolls) { Roller->SetVisibility(bRolls); }
	if (bRuns)
	{
		const double From = LevelWest26 - 2.2, To = FMath::Min(FrontAt, LevelEast26 - 0.3), Mid = 0.5 * (From + To);
		const double High = FloorAt(From) + StreamDeep26, Low = FloorAt(To) + StreamDeep26;
		Stream->SetRelativeLocationAndRotation(FVector(Mid, 0.6, 0.5 * (High + Low)) * 100.0, FRotator(FMath::RadiansToDegrees(FMath::Atan2(Low - High, To - From)), 0.0, 0.0));
		Stream->SetRelativeScale3D(FVector(To - From, 2.1, 1.0));
		// out of the mouth it runs down into what stands in the room already
		if (bPours)
		{
			const double Under = FMath::Max(Level, 0.0) - 0.07, Long = FMath::Min(2.4, FrontAt - LevelEast26 + 0.35);
			if (bTongue)
			{
				// a tongue of water over the sill: it falls, heaps up once and runs out to all sides; its rim lies under what stands there
				// it begins before the stream ends and a little above it, so that nobody sees a gap between the two
				Apron->SetRelativeLocation(FVector(LevelEast26 - 0.50, 0.6, Under) * 100.0);
				Apron->SetRelativeScale3D(FVector(1.15 * Long + 0.18, 2.02, FMath::Max(Low - Under + 0.04, 0.02)));
				if (UMaterialInstanceDynamic* Look = Cast<UMaterialInstanceDynamic>(Apron->GetMaterial(0)))
				{
					Look->SetScalarParameterValue(TEXT("Water"), static_cast<float>(Here(0.0, 0.0, FMath::Max(Level, 0.0)).Z));
				}
			}
			else
			{
				Apron->SetRelativeLocationAndRotation(FVector(LevelEast26 - 0.35 + 0.5 * Long, 0.6, 0.5 * (Low + Under)) * 100.0, FRotator(FMath::RadiansToDegrees(FMath::Atan2(Under - Low, Long)), 0.0, 0.0));
				Apron->SetRelativeScale3D(FVector(FMath::Sqrt(Long * Long + (Low - Under) * (Low - Under)) * 1.02, 2.04, 1.0));
			}
		}
		const double Time = GetWorld()->GetTimeSeconds();
		Roller->SetRelativeLocationAndRotation(FVector(FrontAt - 0.35, 0.6 + 0.05 * FMath::Sin(9.0 * Time), FloorAt(FrontAt) + 0.13) * 100.0, FRotator(6.0 * FMath::Sin(11.0 * Time), 4.0 * FMath::Sin(7.0 * Time), 0.0));
		Roller->SetRelativeScale3D(FVector(1.15 + 0.12 * FMath::Sin(13.0 * Time), 2.1, 0.50 + 0.06 * FMath::Sin(17.0 * Time)));
	}
	if (Fall != nullptr)
	{
		const double Amount = bNow ? FMath::Clamp(FloodClock / 92.0, 0.02, 1.0) : 0.0;
		const bool bFalls = Amount > 0.0 && Level < 2.5;
		if (Fall->IsVisible() != bFalls) { Fall->SetVisibility(bFalls); }
		if (bFalls)
		{
			const double Wide = 0.05 + 1.15 * Amount * Amount;
			Fall->SetRelativeLocation(FVector(-27.75, 0.35 + 0.25 * Amount, LevelRise26 + 3.6) * 100.0);
			Fall->SetRelativeScale3D(FVector(Wide, Wide, 7.2));
			if (FallLook != nullptr) { FallLook->SetScalarParameterValue(TEXT("Amount"), static_cast<float>(Amount)); }
		}
	}
}

// It takes his legs away. Black, and then they are at the foot of the shaft again, with the first water on the rope.
void ATDMissionFlood::Swept(ATDCharacter* Who)
{
	bSwept = true;
	++Times;
	Lost = 0.f;
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6: the water takes him at %s, %.0f s after the first sign, level %.2f m"), *Him.ToCompactString(), FloodClock, Level);
	Who->Interaction->StopHold(true);
	Who->Interaction->ShowToast(FText::FromString(TEXT("It takes your legs away")), 2.6f);
	Sound(TEXT("Flood/S_TD_Flood_Front"), Who->GetActorLocation(), 1.f, 0.9f);
	Fade(0.f, 1.f, 1.1f, true);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->SetIgnoreMoveInput(true); }
	DarkFor = 3.2f;
}

void ATDMissionFlood::Again(ATDCharacter* Who)
{
	bSwept = false;
	Carries = INDEX_NONE;
	Handed = 0;
	FloodClock = -1.0;
	Highest = -1.0;
	Rough = 0.f;
	bSheIsUp = bSheGoes = bBagHigh = false;
	SheFor = 0.f;
	if (bGantryGone) { bGantryGone = false; Shown(Gantry, true); Shown(GantryGone, false); }
	for (int32 I = 0; I < Bags.Num(); ++I)
	{
		BagUp[I] = -1.f;
		BagThere[I] = false;
		if (BagSpots.IsValidIndex(I) && BagSpots[I] != nullptr && Bags[I] != nullptr)
		{
			Used.Remove(BagSpots[I].Get());
			Bags[I]->SetActorLocation(BagSpots[I]->GetActorLocation() - FVector(0.0, 0.0, 33.0));
			Shown(Bags[I], true);
		}
	}
	Goes(Who, FVector(-2.0, 1.4, 0.0), FVector(-6.5, 0.6, 1.4));
	SheIs(FVector(-1.2, 1.9, 0.0), 180.0, false);
	for (const A26::Cue& C : Logic.GoTo(EStep::Signs)) { Act(C, Who); }
	LastStep = Logic.GetStep();
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ResetIgnoreMoveInput(); }
	Fade(1.f, 0.f, 1.4f, false);
}

// ------------------------------------------------------------------ the ladder
void ATDMissionFlood::TickClimb(float DeltaSeconds, ATDCharacter* Who)
{
	UCharacterMovementComponent* Legs = Who->GetCharacterMovement();
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (bClimbs && !bOnLadder)
	{
		bOnLadder = true;
		bUp = LastStep != EStep::Down;
		ClimbT = bUp ? static_cast<float>(FMath::Max(Him.Z, 0.0) + 0.25) : static_cast<float>(LadderTop26 - 0.35);
		ClimbClock = 0.f;
		Legs->StopMovementImmediately();
		Legs->SetMovementMode(MOVE_Flying);
		if (PC != nullptr) { PC->SetIgnoreMoveInput(true); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6: on the ladder at %.1f m, level %.2f m"), ClimbT, Level);
	}
	if (!bOnLadder) { return; }
	const float Hands = Who->Cold != nullptr ? FMath::Max(Who->Cold->GetHandTime(), 1.f) : 1.f;
	if (bClimbs)
	{
		const float Was = ClimbClock;
		ClimbClock += DeltaSeconds;
		// a rung, and a rung, and a rung
		const float Pull = FMath::Max(0.15f, 1.f + 0.9f * FMath::Sin(2.f * PI * ClimbClock / 0.62f));
		ClimbT += (bUp ? 1.f : -1.f) * ClimbSpeed26 * Pull * DeltaSeconds / FMath::Min(Hands, 1.6f);
		if (FMath::FloorToInt32(ClimbClock / 0.62f) != FMath::FloorToInt32(Was / 0.62f)) { Sound(TEXT("Flood/S_TD_Flood_Climb"), Who->GetActorLocation() + FVector(0.0, 30.0, 40.0), 0.6f, FMath::FRandRange(0.93f, 1.07f)); }
	}
	if (LadderSpot != nullptr) { LadderSpot->Share = FMath::Clamp(ClimbT / static_cast<float>(LadderTop26), 0.f, 1.f); }
	const float Half = Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Goal = Here(Ladder.X + 0.035 * FMath::Sin(PI * ClimbClock / 0.62f), Ladder.Y - 0.46, ClimbT) + FVector(0.0, 0.0, Half);
	Who->SetActorLocation(FMath::VInterpTo(Who->GetActorLocation(), Goal, DeltaSeconds, 9.f), false, nullptr, ETeleportType::TeleportPhysics);
	Legs->Velocity = FVector::ZeroVector;
	if (PC != nullptr && ClimbClock < 0.8f)
	{
		const FRotator Look = (Here(Ladder.X, Ladder.Y, ClimbT + 2.4) - Who->GetPawnViewLocation()).Rotation();
		PC->SetControlRotation(FMath::RInterpTo(PC->GetControlRotation(), Look, DeltaSeconds, 5.f));
	}
	const bool bTop = bUp && ClimbT > LadderTop26, bFoot = !bUp && ClimbT < 0.12f;
	if (!bTop && !bFoot) { return; }
	bOnLadder = bClimbs = false;
	Legs->SetMovementMode(MOVE_Walking);
	Who->Interaction->StopHold(true);
	if (PC != nullptr) { PC->ResetIgnoreMoveInput(); }
	if (bTop)
	{
		Goes(Who, OffLadder26, FVector(2.0, -1.0, 2.6));
		bHeIsUp = true;
	}
	else
	{
		Goes(Who, FVector(Ladder.X, Ladder.Y - 0.75, 0.0), FVector(3.0, -1.0, 0.8));
		bHeIsUp = false;
		SheFor = 0.f;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6: %s after %.1f s on the ladder, level %.2f m, %.0f s after the first sign"), bTop ? TEXT("up") : TEXT("down"), ClimbClock, Level, FloodClock);
}

// ------------------------------------------------------------------ her, the bags, what swims, the candle
void ATDMissionFlood::TickHer(float DeltaSeconds, ATDCharacter* Who)
{
	if (Priya == nullptr) { return; }
	const FVector Hers = Local(Priya->GetActorLocation());
	if (LastStep == EStep::Down && !bHeIsUp && !bOnLadder && !bSheFollows && Him.Z < 1.0)
	{
		// she comes after him as soon as he looks the other way
		SheFor += DeltaSeconds;
		const FVector Up = Priya->GetActorLocation() - Who->GetPawnViewLocation();
		const FVector Foot(Ladder.X + 0.1, Ladder.Y - 0.8, 0.0);
		if (SheFor < 2.0f || FVector::Dist2D(Him, Foot) < 1.7 || (SheFor < 14.f && FVector::DotProduct(Up.GetSafeNormal(), Who->GetControlRotation().Vector()) > 0.3)) { return; }
		SheIs(Foot, -100.0, false);
		Priya->Follow(TFunction<double(const FVector&)>());
		bSheFollows = true;
		return;
	}
	if (!bSheGoes) { return; }
	SheFor += DeltaSeconds;
	if (SheUp <= 0.f)
	{
		const FVector Foot(Ladder.X, Ladder.Y - 0.55, 0.0);
		const FVector To = Priya->GetActorLocation() - Who->GetPawnViewLocation();
		const bool bUnseen = FVector::DotProduct(To.GetSafeNormal(), Who->GetControlRotation().Vector()) < 0.35 || To.Size() > 1100.0;
		if ((bUnseen && SheFor > 7.f) || SheFor > 14.f) { SheUp = 6.f; }                                     // nobody has seen how
		else if (FVector::Dist2D(Hers, Foot) < 0.45) { SheUp = 0.01f; Priya->Stay(); }
		return;
	}
	if (SheUp < 5.f)
	{
		SheUp += 0.95f * DeltaSeconds;
		Priya->SetActorLocationAndRotation(Here(Ladder.X, Ladder.Y - 0.42, SheUp) + FVector(0.0, 0.0, 92.0), FRotator(0.0, 90.0, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
		if (SheUp < LadderTop26) { return; }
	}
	bSheGoes = false;
	bSheIsUp = true;
	SheIs(HerLoft26, -100.0, false);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6: she is up after %.1f s"), SheFor);
}

void ATDMissionFlood::TickBags(float DeltaSeconds)
{
	bool bLine = false;
	for (int32 I = 0; I < Bags.Num(); ++I)
	{
		if (BagUp[I] < 0.f || Bags[I] == nullptr) { continue; }
		BagUp[I] += DeltaSeconds / 2.6f;
		const double T = FMath::Clamp(static_cast<double>(BagUp[I]), 0.0, 1.0);
		const double High = FMath::Lerp(0.55, A26::LoftFloor + 0.12, T), Swing = 9.0 * FMath::Sin(7.0 * T) * (1.0 - T);
		Bags[I]->SetActorLocationAndRotation(Here(0.62, 3.02 + 0.01 * Swing, High), FRotator(Swing * 0.6, 40.0 * T + 60.0 * I, Swing));
		if (LineShape != nullptr)
		{
			const double From = High + 0.66, To = A26::LoftFloor + 1.0;
			bLine = To > From;
			LineShape->SetRelativeLocation(FVector(62.0, 302.0, 50.0 * (From + To)));
			LineShape->SetRelativeScale3D(FVector(0.009, 0.009, FMath::Max(To - From, 0.01)));
		}
		if (T < 1.0) { continue; }
		BagUp[I] = -1.f;
		BagThere[I] = true;
		++Handed;
		Bags[I]->SetActorLocationAndRotation(Here(3.35 + 0.55 * I, 4.25, A26::LoftFloor), FRotator(0.0, 20.0 + 70.0 * I, 4.0));
		Bags[I]->SetActorEnableCollision(false);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6: bag %d is up, %.0f s after the first sign"), I + 1, FloodClock);
	}
	if (LineShape != nullptr) { LineShape->SetVisibility(bLine); }
}

void ATDMissionFlood::TickFloats(float DeltaSeconds)
{
	const float Now = GetWorld()->GetTimeSeconds();
	const bool bDone = LastStep >= EStep::Down;
	for (int32 I = 0; I < Floats.Num(); ++I)
	{
		if (Floats[I] == nullptr) { continue; }
		// the timber of the gantry swims only when there is no gantry any more
		if (bDone || bNightOver) { continue; }                                                              // NightOver has put them down
		const bool bThere = Level > 0.45 + 0.1 * I && (I < 2 || bGantryGone);
		if (Floats[I]->IsHidden() == bThere) { Floats[I]->SetActorHiddenInGame(!bThere); }
		if (!bThere) { continue; }
		FVector& F = FloatAt[I];
		F.X += DeltaSeconds * (0.05 + 0.42 * Rough) * (I % 2 == 0 ? 1.0 : 0.8);
		const double Out = F.Y + 0.05 * FMath::Sin(0.31 * Now + 2.0 * I);
		const FVector P(5.4 * Out * FMath::Cos(F.X), 2.75 * Out * FMath::Sin(F.X), Level + F.Z + 0.012 * FMath::Sin(1.3 * Now + I) + 0.03 * Rough * FMath::Sin(3.1 * Now + 2.0 * I));
		Floats[I]->SetActorLocationAndRotation(Here(P.X, P.Y, P.Z), FRotator(2.5 * FMath::Sin(0.9 * Now + I), FMath::RadiansToDegrees(F.X) * 1.4 + 57.0 * I, (I == 0 ? 82.0 : 0.0) + 4.0 * FMath::Sin(1.1 * Now + 1.7 * I)));
	}
}

void ATDMissionFlood::TickFlame(float DeltaSeconds)
{
	if (Tin == nullptr || FlameShape == nullptr) { return; }
	const bool bTin = LastStep == EStep::Wait && (LastScene == EScene::Candle || LastScene == EScene::Mother || LastScene == EScene::Dark) && BagThere.IsValidIndex(0) && BagThere[0];
	if (Tin->IsHidden() == bTin) { Tin->SetActorHiddenInGame(!bTin); Tin->SetActorEnableCollision(false); }
	const bool bBurns = bTin && bCandle && LastScene != EScene::Dark;
	FlameSize = FMath::FInterpTo(FlameSize, bBurns ? 1.f : 0.f, DeltaSeconds, bBurns ? 3.f : 9.f);
	const bool bSeen = FlameSize > 0.03f;
	FlameShape->SetVisibility(bSeen);
	FlameLight->SetVisibility(bSeen);
	if (Heats > 0.f && (Heats -= DeltaSeconds) <= 0.f)
	{
		bHot = true;
		if (ATDCharacter* Who = BoundTo.Get()) { Chill(Who, 36.6f, 40.f); }
	}
	if (!bSeen) { return; }
	const float Now = GetWorld()->GetTimeSeconds();
	const float Dance = 0.5f + 0.5f * FMath::PerlinNoise1D(Now * 2.7f), Quick = FMath::PerlinNoise1D(Now * 8.f + 5.f);
	const double High = 0.030 * FlameSize * (0.86 + 0.28 * Dance);
	const FQuat Turn(FVector(0.0, 1.0, 0.0), FMath::DegreesToRadians(4.0 * Quick));
	const FVector Mid = GetActorTransform().InverseTransformPosition(Tin->GetActorTransform().TransformPosition(Wick)) + Turn.RotateVector(FVector(0.0, 0.0, 50.0 * High));
	FlameShape->SetRelativeLocationAndRotation(Mid, Turn);
	FlameShape->SetRelativeScale3D(FVector(0.0085 * FMath::Sqrt(FlameSize), 0.0085 * FMath::Sqrt(FlameSize), High));
	FlameLight->SetRelativeLocation(Mid + FVector(0.0, -9.0, 6.0));
	FlameLight->SetIntensity(3.2f * FlameSize * (0.82f + 0.26f * Dance + 0.07f * Quick));
}

// How cold he is by now. The body reckons by itself in minutes; here an hour passes in one.
void ATDMissionFlood::Chill(ATDCharacter* Who, float CoreC, float /*Seconds*/)
{
	CoreGoal = CoreC;
	if (Who->Cold != nullptr) { Who->Cold->Set(CoreC, FMath::Clamp(Who->Cold->GetWet(), 0.f, 1.f) * 0.85f); }
}

void ATDMissionFlood::TickNoise(float DeltaSeconds, ATDCharacter* Who)
{
	const double S = FloodClock;
	const bool bComes = LastStep <= EStep::Rise && S >= 0.0;
	const auto Ramp = [](double X, double A, double B) { return static_cast<float>(FMath::SmoothStep(A, B, X)); };
	const FVector Mouth = Here(-7.5, 0.6, FMath::Max(Level, 1.0)), Shaft = Here(-27.6, 0.6, 1.5), Face = Here(1.0, -0.5, FMath::Max(Level, 0.0)), East = Here(9.5, 0.4, 0.2);
	const float Quiet = Darkness == EDark::Black ? 0.35f : 1.f;
	const bool bPulse = LastStep == EStep::Wait && LastScene == EScene::Second;
	const float Again2 = bPulse ? 0.25f + 0.55f * Ramp(Logic.GetSceneClock(), 0.0, 14.0) * (1.f - 0.8f * Ramp(Logic.GetSceneClock(), 72.0, 90.0)) : 0.f;
	const bool bAfter = LastStep >= EStep::Down;
	const bool bSlept = LastStep == EStep::Wait && LastScene == EScene::Sleep;
	const float Far = LastStep == EStep::Wait ? (HourNow < 4.0 ? 0.28f : HourNow < 7.5 ? 0.16f : 0.0f) : 0.f;
	Loop(TEXT("Drip"), Here(-2.0, 1.5, 3.0), bComes && S > 40.0 ? 0.f : bPulse ? 0.f : 0.55f);
	Loop(TEXT("Trickle"), Shaft, bComes ? 0.15f + 0.9f * Ramp(S, 0.0, 30.0) * (1.f - Ramp(S, 90.0, 107.0)) : 0.10f);
	Loop(TEXT("Wind"), Mouth, bComes ? 0.9f * Ramp(S, 9.0, 40.0) * (1.f - Ramp(S, 112.0, 152.0)) : bAfter ? 0.28f : 0.f, bAfter ? 0.8f : 1.f);
	Loop(TEXT("Low"), Mouth, (bComes ? 0.95f * Ramp(S, 20.0, 90.0) * (1.f - 0.75f * Ramp(S, 182.0, 292.0)) : FMath::Max(Again2 * 0.8f, Far)) * Quiet);
	Loop(TEXT("Rush"), Mouth, (bComes ? Ramp(S, 82.0, 104.0) * (1.f - 0.9f * Ramp(S, 212.0, 302.0)) : Again2) * Quiet);
	Loop(TEXT("Lap"), Face, Level > 0.3 && !bSlept ? 0.55f * Ramp(Level, 0.3, 1.5) * (LastStep >= EStep::Rise ? 1.f : 0.3f) * Quiet : 0.f);
	Loop(TEXT("River"), East, bAfter ? 0.75f : 0.f);
	static_cast<void>(DeltaSeconds);
	// the ground shakes with it, a little
	const float Amp = bComes ? 0.16f * Ramp(S, 70.0, 104.0) * (1.f - Ramp(S, 162.0, 272.0)) : 0.10f * Again2;
	if (UTDHeadMotionComponent* Head = Who->FindComponentByClass<UTDHeadMotionComponent>())
	{
		const float T = GetWorld()->GetTimeSeconds() * 2.f * PI;
		const FRotator View(Amp * (0.55f * FMath::Sin(1.3f * T) + 0.34f * FMath::Sin(5.1f * T + 1.2f)), Amp * 0.30f * FMath::Sin(1.1f * T + 0.6f), Amp * 0.75f * FMath::Sin(0.9f * T));
		Head->SetTremor(Amp > 0.004f ? View : FRotator::ZeroRotator, FVector2D::ZeroVector);
	}
}

// ------------------------------------------------------------------ an hour goes by
void ATDMissionFlood::Fade(float From, float To, float Seconds, bool bHold)
{
	const ATDCharacter* Who = BoundTo.Get();
	APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
	if (PC != nullptr && PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(From, To, Seconds, FLinearColor::Black, false, bHold); }
}

void ATDMissionFlood::Card(const FString& Text)
{
	UGameViewportClient* View = GetWorld() != nullptr ? GetWorld()->GetGameViewport() : nullptr;
	if (View == nullptr) { return; }
	if (Text.IsEmpty())
	{
		if (CardWidget.IsValid()) { View->RemoveViewportWidgetContent(CardWidget.ToSharedRef()); }
		CardWidget.Reset();
		CardText.Reset();
		return;
	}
	if (!CardWidget.IsValid())
	{
		CardWidget = SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
			[
				SAssignNew(CardText, STextBlock).Font(TDFonts::Title(26.f, 220)).ColorAndOpacity(FLinearColor(0.62f, 0.60f, 0.55f, 1.f))
			];
		CardWidget->SetVisibility(EVisibility::HitTestInvisible);
		View->AddViewportWidgetContent(CardWidget.ToSharedRef(), 40);
	}
	CardText->SetText(FText::FromString(Text));
}

void ATDMissionFlood::HourComes(int32 Hour, ATDCharacter* Who)
{
	NextHour = Hour;
	bAsked = bAnswers = false;
	Who->Interaction->StopHold(true);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->SetIgnoreMoveInput(true); }
	Darkness = EDark::Going;
	DarkFor = 1.1f;
	Fade(0.f, 1.f, 1.0f, true);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6: hour %d, core %.1f, wet %.2f, bags %d"), Hour, Who->Cold != nullptr ? Who->Cold->GetCore() : 0.f, Who->Cold != nullptr ? Who->Cold->GetWet() : 0.f, Handed);
}

// Everybody sits, or stands, where that hour finds them.
void ATDMissionFlood::SetHour(int32 Hour, ATDCharacter* Who)
{
	HourNow = Hour;
	const bool bCamp = BagThere.IsValidIndex(0) && BagThere[0];
	const bool bSits = Hour == 6 || Hour == 7 || Hour == 8;                       // he stays where he sat down
	if (Who->bIsCrouched && !bSits) { Who->UnCrouch(); }
	const float Cores[] = {36.6f, 36.3f, 35.6f, 35.8f, 35.7f, 35.7f, 35.9f, 35.8f, 35.7f, 35.8f};
	Chill(Who, Cores[FMath::Clamp(Hour, 0, 9)] - (bCamp || Hour < 3 ? 0.f : 0.6f), 0.f);
	Shown(FoilBag, bCamp && (Hour == 6 || Hour == 7 || Hour == 8));
	if (FoilBag != nullptr) { FoilBag->SetActorEnableCollision(false); }
	switch (Hour)
	{
	case 1: Goes(Who, FVector(1.35, 4.05, A26::LoftFloor), FVector(1.2, -1.0, 3.3)); SheIs(HerSeat26, -96.0, true); break;
	case 2: Goes(Who, FVector(1.10, 4.05, A26::LoftFloor), FVector(HerSeat26.X, HerSeat26.Y, HerSeat26.Z + 0.7)); SheIs(HerSeat26, -110.0, true); break;
	case 3: Goes(Who, FVector(1.20, 3.75, A26::LoftFloor), FVector(-2.0, -0.5, 3.2)); SheIs(FVector(2.2, 4.0, A26::LoftFloor), -120.0, false); break;
	case 5: Goes(Who, FVector(1.30, 3.85, A26::LoftFloor), FVector(0.2, 2.6, 3.4)); SheIs(HerSeat26, -110.0, true); break;
	case 6:
	case 7:
	case 8:
		Goes(Who, HisSeat26, FVector(1.2, 1.6, Hour == 6 ? 3.95 : 3.6));
		if (!Who->bIsCrouched) { Who->Crouch(); }
		SheIs(HerSeat26, -110.0, true);
		break;
	default: break;
	}
	if (bSits && Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); }   // he can put it on again
	if (Hour >= 6 && !bCamp) { bCandle = false; }
}

// While he sleeps it goes down, and leaves everything where it does not belong.
void ATDMissionFlood::NightOver()
{
	bNightOver = true;
	HourNow = 9.0;
	Shown(Shut, false);
	Shown(Open, true);
	static const FVector Lies[] = {FVector(-4.3, -1.6, 0.32), FVector(3.6, 1.7, 0.06), FVector(-0.9, -2.4, 0.08), FVector(5.4, -0.4, 0.06), FVector(-5.4, 1.9, 0.05), FVector(2.2, -2.6, 0.06)};
	for (int32 I = 0; I < Floats.Num(); ++I)
	{
		if (Floats[I] == nullptr) { continue; }
		Floats[I]->SetActorHiddenInGame(false);
		Floats[I]->SetActorLocationAndRotation(Here(Lies[I % 6].X, Lies[I % 6].Y, Lies[I % 6].Z), FRotator(3.0 * I, 71.0 * I, I == 0 ? 88.0 : 6.0));
	}
}

// Up on their feet again.
void ATDMissionFlood::GetsUp(ATDCharacter* Who)
{
	if (!bNightOver) { NightOver(); }
	Shown(FoilBag, false);
	if (Who->bIsCrouched) { Who->UnCrouch(); }
	Goes(Who, FVector(0.45, 3.82, A26::LoftFloor), FVector(-0.9, 2.8, 2.4));
	SheIs(FVector(2.25, 4.05, A26::LoftFloor), -140.0, false);                         // not between him and the ladder
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ResetIgnoreMoveInput(); }
}

void ATDMissionFlood::TickDark(float DeltaSeconds, ATDCharacter* Who)
{
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (bSwept)
	{
		DarkFor -= DeltaSeconds;
		if (DarkFor <= 0.f) { Again(Who); }
		return;
	}
	if (SleepsFor > 0.f && (SleepsFor -= DeltaSeconds) <= 0.f) { NightOver(); }
	if (Darkness == EDark::No) { return; }
	DarkFor -= DeltaSeconds;
	if (DarkFor > 0.f) { return; }
	if (Darkness == EDark::Going)
	{
		Darkness = EDark::Black;
		DarkFor = 2.6f;
		SetHour(NextHour, Who);
		Card(HourText26[FMath::Clamp(NextHour, 0, 9)]);
	}
	else if (Darkness == EDark::Black)
	{
		Darkness = EDark::Coming;
		DarkFor = 0.9f;
		Card(FString());
		Fade(1.f, 0.f, 1.3f, false);
	}
	else
	{
		Darkness = EDark::No;
		const bool bSits = NextHour == 6 || NextHour == 7 || NextHour == 8;
		if (PC != nullptr && !bSits) { PC->ResetIgnoreMoveInput(); }
	}
}

// ------------------------------------------------------------------ every frame
void ATDMissionFlood::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr || Who->Interaction == nullptr) { return; }
	BindTo(Who);
	Him = Local(Who->GetActorLocation() - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));

	A26::Input In;
	In.bInHouse = Him.X > -5.9;
	In.bLines = bLines;
	In.bPacket = bPacket;
	In.bScratch = bScratch;
	In.Level = Level;
	In.bInWater = Level - Him.Z > 0.18 && !bOnLadder;
	In.Handed = Handed;
	In.bCamp = BagThere.IsValidIndex(0) && BagThere[0];
	In.bHeIsUp = bHeIsUp;
	In.bGantryGone = bGantryGone;
	In.bLamp = IsLampOn(Who);
	In.bTogether = bTogether;
	In.bBagHigh = bBagHigh;
	In.bChalk = bChalk;
	In.bCandle = bCandle;
	In.bHot = bHot;
	In.bAnswers = bAnswers;
	In.bIsDown = !bHeIsUp && Him.Z < 0.8;
	In.bOpening = bOpening;
	In.bSpoken = Who->Radio != nullptr && Who->Radio->IsTalking();
	const FString Toast = Who->Interaction->GetToast().ToString();
	In.bBusy = (Who->Talk != nullptr && Who->Talk->IsTalking()) || Who->Interaction->IsHoldingInteract() || bOnLadder || (!Toast.IsEmpty() && Toast != LastPrompt);
	// while it is black nothing goes on, but for the clock on the wall
	if (Darkness == EDark::No && !bSwept)
	{
		const std::vector<A26::Cue> Cues = Logic.Tick(DeltaSeconds, In);
		for (const A26::Cue& Cue : Cues) { Act(Cue, Who); }
	}
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6 step: %s; he at %s, level %.2f m, marks %d%d%d, bags %d"), UTF8_TO_TCHAR(A26::StepName(LastStep)), *Him.ToCompactString(), Level, bLines, bPacket, bScratch, Handed);
		if (LastStep == EStep::Rise) { SheIs(HerSeat26, -110.0, true); }
		if (LastStep == EStep::Down) { GetsUp(Who); }
	}
	LastScene = Logic.GetScene();
	if (Guard != nullptr && (Guard->GetCollisionEnabled() != ECollisionEnabled::NoCollision) != bHeIsUp) { Guard->SetCollisionEnabled(bHeIsUp ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision); }
	TickDark(DeltaSeconds, Who);
	TickWater(DeltaSeconds, Who);
	OpenSpots(Who);
	TickClimb(DeltaSeconds, Who);
	TickHer(DeltaSeconds, Who);
	TickBags(DeltaSeconds);
	TickFloats(DeltaSeconds);
	TickFlame(DeltaSeconds);
	TickNoise(DeltaSeconds, Who);
	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD m26] auto: does not go on to the next mission")); }
			else if (!Game->MissionDone(TEXT("M26"), 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionFlood::Act(const A26::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A26::CueKind::Say:
		if (Who->Radio != nullptr)
		{
			const bool bOk = Who->Radio->SayAloud(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] aloud %s%s"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A26::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A26::CueKind::Flood:
		FloodClock = 0.0;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6: the first sign"));
		break;
	case A26::CueKind::SheGoes:
		bSheGoes = true;
		SheFor = SheUp = 0.f;
		if (Priya != nullptr)
		{
			bSheFollows = false;
			Priya->Stay();
			Priya->GoTo(Here(Ladder.X, Ladder.Y - 0.55, 0.0));
		}
		break;
	case A26::CueKind::HerLamp:
		if (Priya != nullptr) { Priya->SetLamp(Cue.Number > 0.5); }
		break;
	case A26::CueKind::Hour: HourComes(FMath::RoundToInt32(Cue.Number), Who); break;
	case A26::CueKind::Ask: bAsked = true; bAnswers = false; break;
	case A26::CueKind::NoAnswer: bAsked = bAnswers = false; break;
	case A26::CueKind::Noise: Sound(TEXT("Flood/S_TD_Flood_Front"), Here(-12.0, 0.6, 2.0), 0.55f, 0.82f); break;
	case A26::CueKind::Sleep: Fade(0.f, 1.f, 2.4f, true); SleepsFor = 3.2f; break;
	case A26::CueKind::Wake: Fade(1.f, 0.f, 2.6f, false); break;
	case A26::CueKind::SheReaches: break;
	case A26::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.6 done; swept away %d times, bags %d, answered %d%d%d"), Times, Handed, Logic.WasAnswered(0), Logic.WasAnswered(1), Logic.WasAnswered(2));
		Fade(0.f, 1.f, 2.8f, true);
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->SetIgnoreMoveInput(true); }
		HomeIn = 3.6f;
		break;
	}
}

// ------------------------------------------------------------------ TD_M26
void ATDMissionFlood::Command(const TArray<FString>& Args)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Args.Num() == 0 || Args[0] == TEXT("step"))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m26] step %s, scene %s, he at %s, level %.2f m, %.0f s after the first sign, bags %d"), UTF8_TO_TCHAR(A26::StepName(Logic.GetStep())), UTF8_TO_TCHAR(A26::SceneName(Logic.GetScene())), *Him.ToCompactString(), Level, FloodClock, Handed);
		return;
	}
	if (Args[0] == TEXT("level") && Args.Num() > 1) { FixedLevel = FCString::Atod(*Args[1]); return; }
	if (Args[0] == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep To = A26::StepFromName(TCHAR_TO_UTF8(*Args[1]));
		const bool bSecond = (To == EStep::Up || To == EStep::Rise) && Args.Num() > 2 && Args[2].IsNumeric();          // goto up 84: so many seconds after the first sign
		const EScene S = Args.Num() > 2 && !bSecond ? A26::SceneFromName(TCHAR_TO_UTF8(*Args[2])) : EScene::Lamps;
		if (To == EStep::Done || S == EScene::Count) { UE_LOG(LogTemp, Display, TEXT("[TD m26] no step or scene called that")); return; }
		if (To > EStep::Marks) { bLines = bPacket = bScratch = true; }
		if (To >= EStep::Rise)
		{
			bHeIsUp = bSheIsUp = true;
			for (int32 I = 0; I < Bags.Num(); ++I) { if (!BagThere[I]) { BagUp[I] = 0.98f; if (Bags[I] != nullptr) { Bags[I]->SetActorHiddenInGame(false); } } }
			SheIs(HerSeat26, -110.0, true);
			Goes(Who, OffLadder26, FVector(2.0, -1.0, 2.6));
			if (To == EStep::Rise) { FloodClock = 107.0; }
		}
		else if (To > EStep::Foot) { Goes(Who, FVector(-4.6, 0.6, 0.0), FVector(2.0, 0.0, 1.2)); }
		if (To >= EStep::Wait) { Highest = A26::FirstCrest; bGantryGone = true; Shown(Gantry, false); Shown(GantryGone, true); }
		for (const A26::Cue& C : Logic.GoTo(To, S)) { Act(C, Who); }
		if (bSecond) { FloodClock = FCString::Atod(*Args[2]); }
		LastStep = Logic.GetStep();
		LastScene = Logic.GetScene();
		UE_LOG(LogTemp, Display, TEXT("[TD m26] goto %s %s"), *Args[1], Args.Num() > 2 ? *Args[2] : TEXT(""));
		return;
	}
	if (Args[0] == TEXT("auto"))
	{
		bAuto = true;
		for (int32 I = 1; I < Args.Num(); ++I)
		{
			if (Args[I] == TEXT("quit")) { bQuits = true; }
			if (Args[I] == TEXT("slow")) { bSlow = true; }                                         // too late on purpose
			if (Args[I] == TEXT("from") && Args.IsValidIndex(I + 1)) { AutoStage = FCString::Atoi(*Args[I + 1]); }
		}
		AutoClock = AutoWait = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m26] auto from stage %d"), AutoStage);
	}
}

void ATDMissionFlood::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m26] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionFlood::AutoLook(ATDCharacter* Who, const FVector& Where) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((Where - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionFlood::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f || Darkness != EDark::No || bSwept) { return; }
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m26] auto: NOT there after %.0f s, stage %d, step %s %s"), Longest, AutoStage, UTF8_TO_TCHAR(A26::StepName(LastStep)), UTF8_TO_TCHAR(A26::SceneName(LastScene))); }
		return true;
	};
	const auto Use = [Who](AActor* Target, const TCHAR* What)
	{
		const bool bSeen = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m26] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
	};
	const auto WalkTo = [this, Who, DeltaSeconds](const FVector& To, double Near, float Longest)
	{
		const FVector From = Who->GetActorLocation();
		const double Left = FVector::Dist2D(From, To);
		if (Left < Near) { return true; }
		if (!To.Equals(AutoGoal, 1.0)) { AutoGoal = To; AutoBest = Left + 10.0; AutoStill = 0.f; }
		AutoStill = Left < AutoBest - 4.0 ? 0.f : AutoStill + DeltaSeconds;
		AutoBest = FMath::Min(AutoBest, Left);
		if (AutoStill > 1.6f && !Who->bIsCrouched) { Who->Jump(); AutoStill = 0.f; }
		if (AutoClock > Longest)
		{
			FHitResult Hit;
			const FCollisionQueryParams Params(SCENE_QUERY_STAT(TDAutoFeet26), false, Who);
			const FVector Step(0.0, 0.0, 4.0);
			GetWorld()->SweepSingleByChannel(Hit, From + Step, From + (To - From).GetSafeNormal2D() * 40.0 + Step, FQuat::Identity, ECC_Pawn, Who->GetCapsuleComponent()->GetCollisionShape(), Params);
			UE_LOG(LogTemp, Display, TEXT("[TD m26] feet: STUCK at %s, %.0f cm from %s, held by %s at %s"), *Local(From).ToCompactString(), Left, *Local(To).ToCompactString(),
				Hit.GetActor() != nullptr ? *Hit.GetActor()->GetActorNameOrLabel() : TEXT("nothing"), *Local(Hit.ImpactPoint).ToCompactString());
			AutoShot(TEXT("stuck"));
			Who->SetActorLocation(To + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 10.0), false, nullptr, ETeleportType::TeleportPhysics);
			return true;
		}
		AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 14.0));
		Who->AddMovementInput((To - From).GetSafeNormal2D(), 1.f);
		return false;
	};
	const auto Along = [&](std::initializer_list<FVector> Through, double Near = 26.0)
	{
		if (AutoPlace >= static_cast<int32>(Through.size())) { return true; }
		const FVector M = *(Through.begin() + AutoPlace);
		if (WalkTo(Here(M.X, M.Y, M.Z), Near, 16.f)) { ++AutoPlace; AutoClock = 0.f; }
		return AutoPlace >= static_cast<int32>(Through.size());
	};
	const auto Do = [&](ATDMissionSpot* S, bool bDone, const TCHAR* What, float Then, float Longest = 24.f)
	{
		if (bDone) { AutoNext(Then); return; }
		if (Who->Interaction->IsHoldingInteract()) { AutoWait = 0.15f; return; }
		if (AutoClock > Longest) { UE_LOG(LogTemp, Display, TEXT("[TD m26] auto: %s: NOT done after %.0f s"), What, AutoClock); AutoNext(0.1f); return; }
		if (S != nullptr) { AutoLook(Who, S->GetActorLocation()); }
		if (S != nullptr && S->bEnabled) { Use(S, What); }
		AutoWait = 0.7f;
	};
	const auto Lamp = [Who](bool bOn) { if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(bOn ? TD::Gear::LampMode::White : TD::Gear::LampMode::Off); } };
	const auto In = [this](EScene S) { return LastStep > EStep::Wait || (LastStep == EStep::Wait && LastScene >= S); };
	const auto Bag = [this](int32 I) { return BagSpots.IsValidIndex(I) ? BagSpots[I].Get() : nullptr; };
	switch (AutoStage)
	{
	case 0: AutoShot(TEXT("the foot of the winze")); AutoNext(16.f); break;
	case 1: if (Along({FVector(-24.0, 0.6, 0.6), FVector(-16.0, 0.6, 0.35)})) { AutoNext(0.2f); } break;
	case 2: AutoShot(TEXT("the level")); AutoNext(0.2f); break;
	case 3: if (Along({FVector(-8.0, 0.6, 0.1), FVector(-5.2, 1.6, 0.0)})) { AutoLook(Who, Here(1.5, -0.6, 1.3)); AutoNext(1.2f); } break;
	case 4: AutoShot(TEXT("the pump house")); AutoNext(6.f); break;
	case 5: if (LinesSpot != nullptr) { const FVector L = Local(LinesSpot->GetActorLocation()); if (Along({FVector(L.X, L.Y - 0.9, 0.0)}, 18.0)) { AutoNext(0.3f); } } else { AutoNext(0.f); } break;
	case 6: Do(LinesSpot, bLines, TEXT("the brown lines"), 0.5f); break;
	case 7: AutoShot(TEXT("the brown lines")); AutoNext(6.f); break;
	case 8: if (Along({FVector(-3.6, 1.6, 0.0), FVector(-4.9, 0.0, 0.0), FVector(-5.9, -1.4, 0.0)}, 30.0)) { AutoNext(0.2f); } break;
	case 9: AutoShot(TEXT("the gantry")); AutoNext(0.2f); break;
	case 10: if (Along({FVector(-3.4, -1.3, 0.0), FVector(-0.6, -1.7, 0.0), FVector(1.25, -2.8, 0.0), FVector(-0.2, -2.8, 1.2), FVector(-1.9, -2.7, A26::GantryFloor), FVector(-3.2, -2.6, A26::GantryFloor)}, 26.0)) { AutoNext(0.3f); } break;
	case 11: Do(PacketSpot, bPacket, TEXT("the crisp packet"), 0.5f); break;
	case 12: AutoShot(TEXT("the crisp packet")); AutoNext(8.f); break;
	case 13: AutoLook(Who, Here(2.2, 3.6, 4.4)); AutoWait = 0.4f; ++AutoStage; AutoClock = 0.f; break;
	case 14: AutoShot(TEXT("the hole in the wall, from the gantry")); AutoNext(0.3f); break;
	case 15: if (Along({FVector(-1.9, -2.7, A26::GantryFloor), FVector(-0.2, -2.8, 1.2), FVector(1.25, -2.8, 0.0), FVector(3.2, -2.6, 0.0), FVector(3.4, 0.9, 0.0), FVector(-0.8, 2.35, 0.0)}, 28.0)) { AutoNext(0.3f); } break;
	case 16: Do(ScratchSpot, bScratch, TEXT("the scratch"), 0.5f); break;
	case 17: AutoShot(TEXT("Mr Hebden")); AutoNext(1.f); break;
	case 18: if (Until(LastStep >= EStep::Signs, 60.f)) { AutoNext(1.f); } break;
	case 19: if (Until(LastStep >= EStep::Up, 40.f)) { AutoNext(0.8f); } break;
	case 20: if (bSlow) { if (Along({FVector(-3.0, 0.6, 0.0)})) { AutoLook(Who, Here(-9.0, 0.6, 1.2)); if (Until(Times > 0, 90.f)) { bSlow = false; AutoStage = 18; AutoNext(0.5f); } } break; } AutoNext(0.f); break;
	case 21: if (Along({FVector(-4.6, 0.9, 0.0), FVector(-7.0, 0.6, 0.1), FVector(-16.0, 0.6, 0.35), FVector(-24.9, 0.6, 0.65)}, 40.0)) { AutoNext(0.1f); } break;
	case 22: AutoShot(TEXT("water on the rope")); AutoNext(0.1f); break;
	case 23: Do(Bag(0), Carries == 0 || (BagThere.IsValidIndex(0) && BagThere[0]), TEXT("the camp bag"), 0.1f, 8.f); break;
	case 24: if (Along({FVector(-16.0, 0.6, 0.35), FVector(-7.0, 0.6, 0.1), FVector(-4.6, 0.9, 0.0), FVector(0.35, 2.1, 0.0)}, 34.0)) { AutoNext(0.1f); } break;
	case 25: Do(HandSpot, Carries == INDEX_NONE, TEXT("hands the bag up"), 0.1f, 10.f); break;
	case 26: AutoShot(TEXT("the bag goes up")); AutoNext(0.1f); break;
	case 27: if (FloodClock > 74.0) { AutoStage = 30; AutoNext(0.f); break; } if (Along({FVector(-4.6, 0.9, 0.0), FVector(-7.0, 0.6, 0.1), FVector(-16.0, 0.6, 0.35), FVector(-24.9, 0.6, 0.65)}, 40.0)) { AutoNext(0.1f); } break;
	case 28: Do(Bag(1), Carries == 1 || (BagThere.IsValidIndex(1) && BagThere[1]), TEXT("the rope bag"), 0.1f, 8.f); break;
	case 29: if (Along({FVector(-16.0, 0.6, 0.35), FVector(-7.0, 0.6, 0.1), FVector(-4.6, 0.9, 0.0), FVector(0.35, 2.1, 0.0)}, 34.0)) { AutoNext(0.1f); } break;
	case 30: Do(HandSpot, Carries == INDEX_NONE, TEXT("hands the second bag up"), 0.1f, 10.f); break;
	case 31:
		if (AutoPlace == 0) { if (WalkTo(Here(-3.4, 0.9, 0.0), 24.0, 9.f)) { AutoPlace = 1; AutoClock = 0.f; } break; }
		AutoLook(Who, Here(-14.0, 0.6, 0.55));
		if (AutoPlace == 1) { if (FrontAt > -17.0 || AutoClock > 100.f) { AutoShot(TEXT("the front")); AutoPlace = 2; AutoClock = 0.f; } break; }
		if (Until(Level > 0.05 || LastStep > EStep::Up, 30.f)) { AutoNext(0.f); }
		break;
	case 32: AutoShot(TEXT("it comes in")); AutoNext(0.2f); break;
	case 33: if (Along({FVector(-0.15, 2.45, 0.0)}, 16.0)) { AutoNext(0.1f); } break;
	case 34: Do(LadderSpot, bOnLadder || bHeIsUp, TEXT("the ladder"), 0.3f, 20.f); break;
	case 35: if (Until(bHeIsUp, 25.f)) { AutoNext(0.4f); } break;
	case 36: AutoLook(Who, Here(0.5, -1.0, 1.0)); AutoWait = 0.3f; ++AutoStage; AutoClock = 0.f; break;
	case 37: AutoShot(TEXT("from the loft")); AutoNext(0.2f); break;
	case 38: AutoLook(Who, Here(0.5, -1.0, 1.4)); if (Until(Level > 1.6, 60.f)) { AutoShot(TEXT("there goes the pump")); AutoNext(0.2f); } break;
	case 39: AutoLook(Who, Here(-3.4, -2.6, 2.4)); if (Until(Level > 2.6, 90.f)) { AutoShot(TEXT("the bench")); AutoNext(0.2f); } break;
	case 40: AutoLook(Who, Here(-3.4, -2.6, 2.6)); if (Until(bGantryGone, 60.f)) { AutoNext(1.2f); } break;
	case 41: AutoShot(TEXT("the gantry goes")); AutoNext(0.2f); break;
	case 42: AutoLook(Who, Here(-0.9, 1.5, 3.0)); if (Until(Level > 3.41, 120.f)) { AutoShot(TEXT("it stands")); AutoNext(0.3f); } break;
	case 43: if (Until(In(EScene::Lamps), 60.f)) { AutoNext(5.f); } break;
	case 44: AutoShot(TEXT("the first hour")); AutoNext(1.f); break;
	case 45: Lamp(false); AutoNext(5.f); break;
	case 46: AutoShot(TEXT("dark")); AutoNext(0.5f); break;
	case 47: if (Until(In(EScene::Cold), 60.f)) { AutoNext(2.f); } break;
	case 48: Lamp(true); AutoNext(3.f); break;
	case 49: Do(TogetherSpot, bTogether, TEXT("sits down with her"), 2.f); break;
	case 50: if (Priya != nullptr) { AutoLook(Who, Priya->GetActorLocation() + FVector(0.0, 0.0, 20.0)); } AutoWait = 0.4f; ++AutoStage; AutoClock = 0.f; break;
	case 51: AutoShot(TEXT("the second hour")); AutoNext(0.5f); break;
	case 52: if (Until(In(EScene::Second), 60.f)) { AutoNext(3.f); } break;
	case 53: Lamp(true); AutoLook(Who, Here(-2.0, -0.6, 3.2)); if (Until(Level > 3.6, 60.f)) { AutoShot(TEXT("the third hour: it comes again")); AutoNext(0.3f); } break;
	case 54: Do(PipeSpot, bBagHigh, TEXT("the bags on the pipe"), 0.4f); break;
	case 55: AutoLook(Who, Here(1.2, 2.0, 3.7)); if (Until(Level > A26::LoftFloor + 0.012, 90.f)) { AutoNext(4.f); } break;
	case 56: AutoShot(TEXT("over his boots")); AutoNext(3.f); break;
	case 57: Do(AnswerSpot, bAnswers || Logic.WasAnswered(2), TEXT("answers: beans on toast"), 1.f, 16.f); break;
	case 58: if (Until(In(EScene::Candle), 90.f)) { AutoNext(12.f); } break;
	case 59: Do(ChalkSpot, bChalk, TEXT("draws a line"), 1.f); break;
	case 60: AutoShot(TEXT("a chalk line")); AutoNext(1.f); break;
	case 61: Do(StubSpot, bCandle, TEXT("the stub"), 3.f, 10.f); break;
	case 62: Lamp(false); AutoWait = 1.5f; ++AutoStage; AutoClock = 0.f; break;
	case 63: AutoShot(TEXT("candle light")); AutoNext(1.f); break;
	case 64: Do(TinSpot, bHot || Heats > 0.f, TEXT("hot water"), 1.f, 12.f); break;
	case 65: if (Until(In(EScene::Mother), 60.f)) { AutoNext(3.f); } break;
	case 66: Lamp(false); if (Priya != nullptr) { AutoLook(Who, Priya->GetActorLocation() + FVector(-20.0, -40.0, 20.0)); } AutoWait = 0.6f; ++AutoStage; AutoClock = 0.f; break;
	case 67: AutoShot(TEXT("the sixth hour")); AutoNext(1.f); break;
	case 68: if (Until(bAsked || LastScene > EScene::Mother, 40.f)) { AutoNext(1.f); } break;
	case 69: Do(AnswerSpot, bAnswers || Logic.WasAnswered(0), TEXT("answers: his mother"), 1.f, 16.f); break;
	case 70: if (Until(In(EScene::Dark), 90.f)) { AutoNext(1.f); } break;
	case 71: if (Until(bAsked || LastScene > EScene::Dark, 60.f)) { AutoNext(1.f); } break;
	case 72: Do(AnswerSpot, bAnswers || Logic.WasAnswered(1), TEXT("asks"), 1.f, 16.f); break;
	case 73: if (Until(LastStep >= EStep::Down, 150.f)) { AutoNext(1.f); } break;
	case 74: Lamp(true); AutoLook(Who, Here(-1.0, 0.5, 1.0)); AutoWait = 1.5f; ++AutoStage; AutoClock = 0.f; break;
	case 75: AutoShot(TEXT("the ninth hour")); AutoNext(0.5f); break;
	case 76: Do(LadderSpot, bOnLadder || !bHeIsUp, TEXT("down the ladder"), 0.3f, 20.f); break;
	case 77: if (Until(!bHeIsUp && !bOnLadder, 25.f)) { AutoNext(3.f); } break;
	case 78: AutoLook(Who, Here(-3.5, -2.6, 1.8)); AutoWait = 0.4f; ++AutoStage; AutoClock = 0.f; break;
	case 79: AutoShot(TEXT("what is left of the gantry")); AutoNext(1.f); break;
	case 80: if (Along({FVector(3.3, 1.6, 0.0), FVector(5.6, 0.4, 0.0)}, 28.0)) { AutoNext(0.3f); } break;
	case 81: Do(OpeningSpot, bOpening, TEXT("looks into the opening"), 1.f); break;
	case 82: AutoShot(TEXT("the opening")); AutoNext(1.f); break;
	case 83: if (Until(LastStep >= EStep::Done, 90.f)) { AutoNext(1.f); } break;
	case 84: UE_LOG(LogTemp, Display, TEXT("[TD m26] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A26::StepName(LastStep)), AutoShots); AutoNext(4.5f); break;
	case 85:
		if (bQuits) { if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ConsoleCommand(TEXT("quit")); } }
		bAuto = false;
		break;
	default: bAuto = false; break;
	}
}
