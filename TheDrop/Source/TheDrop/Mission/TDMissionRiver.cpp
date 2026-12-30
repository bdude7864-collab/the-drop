// THE DROP - mission 2.7 in a level. See TDMissionRiver.h.
#include "Mission/TDMissionRiver.h"

#include "Animation/AnimSequence.h"
#include "Body/TDColdComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDNumberDots.h"
#include "Mission/TDPerson.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRiggingComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Rope/TDRopeVisual.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "TimerManager.h"
#include "UI/TDFonts.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	namespace A27 = TD::Mission::River;
	namespace R27 = TD::Rope;

	FAutoConsoleCommandWithWorldAndArgs CommandM27(TEXT("TD_M27"), TEXT("Mission 2.7: TD_M27 step | goto <step> | auto [quit] [tight] [slack] [from <stage>] | rope <m>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionRiver> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m27] no mission 2.7 in this level"));
		}));

	constexpr double Him27 = 1.05, Her27 = 0.80, Bag27 = 0.25;     // kN on the line, with all that hangs on them
	constexpr double Longest27 = 12.52, Stroke27 = 0.04;            // m
	constexpr float StrokeTime27 = 0.62f, LetTime27 = 0.38f;        // s
	constexpr double Hauls27 = 1.75;                                // kN: tighter than that the two of them do not get it
	constexpr double Eyes27 = 0.42;                                 // m under the rope, when he hangs on it
}

ATDMissionRiver::ATDMissionRiver()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;                  // after his own step: on the line the line says where he is
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Dots = CreateDefaultSubobject<UTDNumberDots>(TEXT("Dots"));
}

void ATDMissionRiver::BeginPlay()
{
	Super::BeginPlay();
	Fades = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fades->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(400.0, 0.0, 0.0);
	A.FalloffDistance = 9000.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;

	TArray<ATDMissionSpot*> All = {TwigsSpot.Get(), StaffSpot.Get(), ThrowSpot.Get(), HaulSpot.Get(), LetSpot.Get(), BagSpot.Get(), OnSpot.Get(), TurnSpot.Get(), BoltSpot.Get(), ThreadSpot.Get(), MoveSpot.Get(), ReadSpot.Get()};
	for (const TObjectPtr<ATDMissionSpot>& S : CampSpots) { All.Add(S.Get()); }
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionRiver::HandleSpot);
	}
	for (ATDMissionSpot* Held : {ThrowSpot.Get(), HaulSpot.Get(), LetSpot.Get()})
	{
		if (Held == nullptr) { continue; }
		Held->bHoldsOn = true;
		Held->OnHoldProgress.AddUObject(this, &ATDMissionRiver::HandleHeld);
		Held->OnHoldCancelled.AddUObject(this, &ATDMissionRiver::HandleLetGo);
	}
	Dots->Begin(Numbers, TagsOnTheWay, Priya);
	for (AActor* Later : {Staff.Get(), Stump.Get(), Knot.Get(), Wheel.Get()}) { Shown(Later, false); }
	for (const TObjectPtr<AActor>& Thing : CampThings) { Shown(Thing, false); }

	Ropes = TDRopeVisual::Make(this, TEXT("Line27"));
	if (Ropes != nullptr && RopePaint != nullptr) { Ropes->SetMaterial(0, RopePaint); }
	Edge = NewObject<UBoxComponent>(this);
	Edge->SetupAttachment(RootComponent);
	Edge->SetMobility(EComponentMobility::Movable);
	Edge->SetBoxExtent(FVector(560.0, 8.0, 120.0));
	Edge->SetRelativeLocation(FVector(-680.0, -88.0, 210.0));
	Edge->SetCollisionObjectType(ECC_WorldDynamic);
	Edge->SetCollisionResponseToAllChannels(ECR_Ignore);
	Edge->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Edge->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Edge->RegisterComponent();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7 the river: Priya %s, %d tags (%d on the way), %d bags, %d things for the camp, rib bolt %s, spike %s"), *GetNameSafe(Priya), Numbers.Num(), TagsOnTheWay, Bags.Num(), CampThings.Num(),
		*GetNameSafe(RibBolt), *GetNameSafe(Spike));
}

void ATDMissionRiver::EndPlay(const EEndPlayReason::Type Reason)
{
	Card(FString());
	Super::EndPlay(Reason);
}

void ATDMissionRiver::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	Logic = A27::Mission();
	if (Who->HeadLamp != nullptr)
	{
		Who->HeadLamp->SetMode(TD::Gear::LampMode::White);
	}
	if (Who->Cold != nullptr) { Who->Cold->AirC = 9.f; Who->Cold->WindKmh = 4.f; }
	bPart2 = FVector::Dist(Local(Who->GetActorLocation()), Part1) > 90.0;
	SheAlong();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7 begins with the player at %s, %s"), *Local(Who->GetActorLocation()).ToCompactString(), bPart2 ? TEXT("at the river") : TEXT("in the gap"));
}

bool ATDMissionRiver::IsUsingPad() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return It->IsUsingPad(); }
	return false;
}

void ATDMissionRiver::Shown(AActor* What, bool bThere) const
{
	if (What == nullptr) { return; }
	What->SetActorHiddenInGame(!bThere);
	What->SetActorEnableCollision(bThere);
}

USoundBase* ATDMissionRiver::Load(const TCHAR* Path)
{
	TObjectPtr<USoundBase>* Known = Heard.Find(Path);
	if (Known == nullptr)
	{
		Known = &Heard.Add(Path, LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/%s.%s"), Path, *FPaths::GetCleanFilename(Path)), nullptr, LOAD_Quiet | LOAD_NoWarn));
		if (*Known == nullptr) { UE_LOG(LogTemp, Warning, TEXT("[TD mission] 2.7: no sound %s"), Path); }
	}
	return *Known;
}

void ATDMissionRiver::Sound(const TCHAR* Path, const FVector& Where, float Loud, float Pitch)
{
	if (USoundBase* S = Load(Path)) { UGameplayStatics::PlaySoundAtLocation(this, S, Where, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fades); }
}

// A sound that goes on for as long as it is wanted. Volume 0: not at the moment.
void ATDMissionRiver::Loop(FName Name, const FVector& Where, float Volume, float Pitch)
{
	TObjectPtr<UAudioComponent>* C = Loops.Find(Name);
	if (C == nullptr)
	{
		if (Volume < 0.004f) { return; }
		USoundBase* S = Load(*FString::Printf(TEXT("River/S_TD_River_%s"), *Name.ToString()));
		if (S == nullptr) { Loops.Add(Name, nullptr); return; }
		C = &Loops.Add(Name, UGameplayStatics::SpawnSoundAtLocation(this, S, Where, FRotator::ZeroRotator, FMath::Max(Volume, 0.001f), Pitch, FMath::FRandRange(0.f, 2.f), Fades, nullptr, false));
	}
	if (*C == nullptr) { return; }
	(*C)->SetWorldLocation(Where);
	(*C)->SetVolumeMultiplier(FMath::Max(Volume, 0.001f));
	(*C)->SetPitchMultiplier(Pitch);
}

void ATDMissionRiver::Goes(ATDCharacter* Who, const FVector& M, const FVector& LooksAt) const
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->SetActorLocation(Here(M) + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.0), false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((Here(LooksAt) - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionRiver::SheIs(const FVector& M, double Yaw, bool bSits)
{
	if (Priya == nullptr) { return; }
	Priya->Stay();                                             // she may still be on her way to somewhere
	Priya->SetActorLocationAndRotation(Here(M) + FVector(0.0, 0.0, bSits ? ATDPerson::SitsAt : 92.0), FRotator(0.0, Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
	if (bSits ? HerSit != nullptr : HerStand != nullptr) { Priya->Change(bSits ? HerSit : HerStand, bSits, 0.3f); }
}

void ATDMissionRiver::HerAt(const FVector& M, double Yaw, bool bSits) const
{
	Priya->SetActorLocationAndRotation(Here(M) + FVector(0.0, 0.0, bSits ? ATDPerson::SitsAt : 92.0), FRotator(0.0, Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
}

void ATDMissionRiver::SheAlong()
{
	if (Priya != nullptr) { Priya->Follow(TFunction<double(const FVector&)>()); }
}

// ------------------------------------------------------------------ what he uses
void ATDMissionRiver::HandleHeld(ATDMissionSpot* Spot, float /*Progress*/)
{
	if (Spot == ThrowSpot) { Charge = FMath::Min(1.f, Charge + GetWorld()->GetDeltaSeconds() / 1.3f); Spot->Share = Charge; }
	else if (Spot == HaulSpot) { bHauls = true; }
	else if (Spot == LetSpot) { bLets = true; }
}

void ATDMissionRiver::HandleLetGo(ATDMissionSpot* Spot)
{
	bHauls = bLets = false;
	const ATDCharacter* Who = BoundTo.Get();
	if (Spot != ThrowSpot || Who == nullptr) { return; }
	if (Charge > 0.08f && Line == ELine::None)
	{
		const FVector Way = Who->GetControlRotation().Vector();
		LoopAt = Who->GetPawnViewLocation() + Way * 45.0 - FVector(0.0, 0.0, 12.0);
		LoopV = Way * (650.0 + 750.0 * Charge);
		Line = ELine::Flying;
		Sound(TEXT("River/S_TD_River_Throw"), LoopAt, 0.9f, 0.9f + 0.25f * Charge);
	}
	Charge = 0.f;
	Spot->Share = 0.f;
}

void ATDMissionRiver::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr || Spot == ThrowSpot || Spot == HaulSpot || Spot == LetSpot) { return; }
	const FVector Where = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7 used: %s"), *Spot->SpotId.ToString());
	Used.Add(Spot);
	if (Spot == TwigsSpot) { bTwigs = true; }
	else if (Spot == StaffSpot) { bStaff = true; Shown(Staff, true); Sound(TEXT("Bus/S_TD_Rock_Knock_02"), Where, 0.7f, 1.5f); }
	else if (Spot == BagSpot)
	{
		Used.Remove(Spot);
		if (Bags.IsValidIndex(0) && Bags[0] != nullptr)
		{
			FRider R;
			R.What = Bags[0].Get();
			R.At = 0.9f;
			R.Load = static_cast<float>(Bag27);
			R.bBack = true;
			Riders.Add(R);
		}
		else { ++Tried; }
	}
	else if (Spot == OnSpot)
	{
		Used.Remove(Spot);
		R27::Crosser C;
		C.Load = Him27;
		C.NearHigh = NearAnchor.Z;
		C.Holds = Bears();
		Over.Begin(TheLine(), C);
		bOnLine = true;
		StuckFor = 0.f;
		Who->GetCharacterMovement()->StopMovementImmediately();
		Who->GetCharacterMovement()->SetMovementMode(MOVE_Flying);
		Sound(TEXT("Craft/S_TD_Lamp_Switch"), Where, 0.9f, 0.8f);
		const R27::Hang Mid = R27::Worst(TheLine(), Him27);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7: on the line, %.2f m of rope, it pulls %.2f kN empty, with him %.2f of %.1f kN, boots %.2f m over the water"), LineLength, R27::PullOf(TheLine()), Mid.Tension, Bears(), C.NearHigh - Mid.Below - C.Reach);
	}
	else if (Spot == TurnSpot)
	{
		bTurned = true;
		if (LooseBolt != nullptr) { LooseBolt->AddActorLocalRotation(FRotator(0.0, 0.0, 70.0)); }
		Sound(TEXT("River/S_TD_River_Creak"), Where, 0.5f, 1.8f);
	}
	else if (Spot == BoltSpot) { bBoltGood = true; Sound(TEXT("Bus/S_TD_Rock_Knock_02"), Where, 0.8f, 1.3f); }
	else if (Spot == ThreadSpot) { bThread = true; Sound(TEXT("River/S_TD_River_Stroke"), Where, 0.8f, 0.9f); }
	else if (Spot == MoveSpot)
	{
		bMoved = true;
		Line = ELine::Lies;
		LineLength = R27::LengthForPull(TheLine(), 1.3) - (TheLine().Span - 12.0);
		Sound(TEXT("River/S_TD_River_Stroke"), Where, 1.f, 0.8f);
	}
	else if (Spot == ReadSpot) { bRead = true; }
	else if (const int32 I = CampSpots.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; }); I != INDEX_NONE)
	{
		++Camp;
		if (CampThings.IsValidIndex(I)) { Shown(CampThings[I], true); }
		if (I == 3) { LightLantern(); }
		Sound(I == 1 ? TEXT("BadAir/S_TD_BadAir_Light") : TEXT("Flood/S_TD_Flood_Foil"), Where, 0.7f, 0.9f + 0.08f * I);
		if (Camp == A27::CampParts && Who->Cold != nullptr) { Who->Cold->Set(FMath::Max(Who->Cold->GetCore(), 36.4f), Who->Cold->GetWet() * 0.4f); }
	}
}

void ATDMissionRiver::LightLantern()
{
	AActor* Lantern = CampThings.IsValidIndex(3) ? CampThings[3].Get() : nullptr;
	if (Lantern == nullptr || LanternLight != nullptr) { return; }
	if (UStaticMeshComponent* Shape = Lantern->FindComponentByClass<UStaticMeshComponent>()) { Shape->SetCustomPrimitiveDataFloat(1, 1000.f); }      // its window
	LanternLight = NewObject<UPointLightComponent>(this);
	LanternLight->SetupAttachment(RootComponent);
	LanternLight->SetMobility(EComponentMobility::Movable);
	LanternLight->SetIntensityUnits(ELightUnits::Lumens);
	LanternLight->SetIntensity(95.f);
	LanternLight->SetUseTemperature(true);
	LanternLight->SetTemperature(4200.f);
	LanternLight->SetAttenuationRadius(1100.f);
	LanternLight->SetSourceRadius(3.f);
	LanternLight->RegisterComponent();
	LanternLight->SetWorldLocation(Lantern->GetActorLocation() - FVector(0.0, 0.0, 16.0));
	FHitResult Rock;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDLantern27), true, Lantern);
	LampHook = Lantern->GetActorLocation() + FVector(0.0, 0.0, 60.0);
	if (GetWorld()->LineTraceSingleByChannel(Rock, Lantern->GetActorLocation() + FVector(0.0, 0.0, 4.0), Lantern->GetActorLocation() + FVector(0.0, 0.0, 400.0), ECC_Visibility, Params)) { LampHook = Rock.ImpactPoint; }
}

void ATDMissionRiver::OpenSpots(ATDCharacter* Who)
{
	const bool bFree = DarkFor < 0.f && !bLater && !bOnLine && !bFalls;
	const auto Set = [this, bFree](ATDMissionSpot* Spot, bool bWanted)
	{
		if (Spot == nullptr) { return; }
		const bool bOn = bWanted && bFree && !Used.Contains(Spot);
		if (Spot->bEnabled != bOn) { Spot->SetEnabled(bOn); }
	};
	const bool bHere = bPart2 && bOffRope, bLineStep = LastStep == EStep::Line, bLies = Line == ELine::Lies;
	Set(TwigsSpot, bHere && LastStep == EStep::Bank && bSheIsDown);
	Set(StaffSpot, bHere && LastStep == EStep::Bank && bTwigs);
	Set(ThrowSpot, bLineStep && Line == ELine::None);
	Set(HaulSpot, bLineStep && bLies && Riders.IsEmpty() && R27::PullOf(TheLine()) < Hauls27);
	Set(LetSpot, bLineStep && bLies && Riders.IsEmpty() && LineLength < Longest27);
	Set(BagSpot, bLineStep && bLies && Riders.IsEmpty());
	Set(OnSpot, bLineStep && bLies && Riders.IsEmpty());
	const bool bFix = LastStep == EStep::Fix && !bMoved;
	Set(TurnSpot, bFix);
	Set(BoltSpot, bFix);
	Set(ThreadSpot, bFix);
	Set(MoveSpot, bFix && bBoltGood && bThread);
	for (ATDMissionSpot* S : CampSpots) { Set(S, LastStep == EStep::Camp); }
	Set(ReadSpot, LastStep == EStep::Camp && Camp >= 1);
	// what is held goes with his eyes: he looks across the river while he throws and hauls
	if (ThrowSpot != nullptr && ThrowSpot->bEnabled && FVector::Dist2D(Him, NearAnchor) < 4.5) { ThrowSpot->SetActorLocation(Who->GetPawnViewLocation() + Who->GetControlRotation().Vector() * 90.0); }
}

// ------------------------------------------------------------------ the whistle
void ATDMissionRiver::Blow(int32 Blasts, const FVector& From, bool bFar)
{
	for (int32 I = 0; I < Blasts; ++I)
	{
		FTimerHandle Wait;
		const FTimerDelegate Now = FTimerDelegate::CreateWeakLambda(this, [this, From, bFar]() { Sound(bFar ? TEXT("River/S_TD_River_WhistleFar") : TEXT("River/S_TD_River_Whistle"), From, 1.f, FMath::FRandRange(0.985f, 1.015f)); });
		if (I == 0) { Now.Execute(); }
		else { GetWorldTimerManager().SetTimer(Wait, Now, 0.56f * I, false); }
	}
}

void ATDMissionRiver::TickWhistle(float DeltaSeconds, ATDCharacter* Who)
{
	const APlayerController* PC = Cast<APlayerController>(Who->GetController());
	const bool bMay = LastStep >= EStep::Signals && LastStep <= EStep::Fix && !bFalls && DarkFor < 0.f && !bLater;
	if (bMay && PC != nullptr && (PC->WasInputKeyJustPressed(EKeys::H) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left)))
	{
		const int32 Was = Pipe.GetBlasts();
		Pipe.Blow();
		if (Pipe.GetBlasts() != Was) { Blow(1, Who->GetPawnViewLocation(), false); }
	}
	Signal = static_cast<int32>(Pipe.Tick(DeltaSeconds));
	if (Signal > 0) { UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7: he whistles %d"), Signal); }
	if (ReplyIn > 0.f && (ReplyIn -= DeltaSeconds) <= 0.f)
	{
		const FVector From = Priya != nullptr ? Priya->GetActorLocation() : Here(Lip);
		Blow(Replies, From, FVector::Dist(From, Who->GetActorLocation()) > 1500.0);
	}
}

// ------------------------------------------------------------------ down, and she after him
void ATDMissionRiver::TickPitch(ATDCharacter* Who)
{
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	if (bRope != bWasRope)
	{
		bWasRope = bRope;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7: %s at %s"), bRope ? TEXT("on the rope") : TEXT("off the rope"), *Him.ToCompactString());
	}
	if (!bPart2 || LastStep > EStep::Pitch) { return; }
	if (bRope && RibBolt != nullptr && !bBolt)
	{
		bBolt = Who->Rope->IsHeldAt(RibBolt->GetActorLocation());
		if (bBolt) { UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7: the rope runs through the bolt on the rib")); }
	}
	if (bRope && Him.Z < 0.1 && !bRiver)
	{
		// into the edge of it: it does not let anybody stand
		bRiver = true;
		Sound(TEXT("River/S_TD_River_Splash"), Who->GetActorLocation(), 1.f, 1.05f);
		if (Who->Cold != nullptr) { Who->Cold->Set(Who->Cold->GetCore() - 0.6f, 0.9f); }
		Who->Interaction->ShowToast(FText::FromString(TEXT("It pulls at you like a lorry")), 2.6f);
		Fade(0.f, 1.f, 1.6f, true);
		DarkFor = 3.0f;
	}
	bOffRope = !bRope && Him.Z > 0.4 && Him.Z < 2.2 && Him.Y < 0.0 && DarkFor < 0.f;
}

void ATDMissionRiver::TickHer(float DeltaSeconds)
{
	if (Priya == nullptr || !bSheComes) { return; }
	SheClock += DeltaSeconds;
	const double Z = Lip.Z - 0.6 - 1.55 * SheClock;
	const FVector On = bBolt ? FVector(-2.6, -1.75, 0.0) : FVector(-1.4, -1.5, 0.0);
	if (Z > HerPlace.Z + 0.2)
	{
		// free above the rib, along its foot below it; she turns on the rope as everybody does
		const double In = FMath::SmoothStep(14.6, 24.0, Z);
		HerAt(FVector(FMath::Lerp(On.X, 0.0, In), FMath::Lerp(On.Y, 0.0, In), Z), 24.0 * SheClock, true);
		return;
	}
	bSheComes = false;
	bSheIsDown = true;
	SheIs(HerPlace, 80.0, false);
	SheAlong();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7: she is down after %.0f s"), SheClock);
}

void ATDMissionRiver::AnHourLater(ATDCharacter* Who)
{
	bLater = true;
	DarkFor = 4.4f;
	Who->Interaction->StopHold(true);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->SetIgnoreMoveInput(true); }
	Fade(0.f, 1.f, 1.2f, true);
}

// Out of the water, on this side: she has pulled, he has crawled.
void ATDMissionRiver::Bank(ATDCharacter* Who)
{
	bFalls = bOnLine = false;
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
	Who->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	Goes(Who, FVector(-3.2, -2.6, 0.95), FVector(-5.0, 4.0, 1.4));
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ResetIgnoreMoveInput(); }
	Fade(1.f, 0.f, 1.8f, false);
}

// ------------------------------------------------------------------ the line
R27::LineAcross ATDMissionRiver::TheLine() const
{
	R27::LineAcross L;
	const FVector Far = FarAnchor();
	L.Span = FVector::Dist2D(NearAnchor, Far);
	L.Rise = Far.Z - NearAnchor.Z;
	L.Length = LineLength + (L.Span - 12.0);                    // the numbers in the spec are for twelve metres
	return L;
}

FVector ATDMissionRiver::OnLine(double Along, double Load) const
{
	const R27::LineAcross L = TheLine();
	const FVector Way = (FarAnchor() - NearAnchor).GetSafeNormal2D();
	const FVector Flat(NearAnchor.X, NearAnchor.Y, 0.0);
	return Flat + Way * Along + FVector(0.0, 0.0, NearAnchor.Z - R27::HangAt(L, Along, Load).Below);
}

void ATDMissionRiver::TickThrow(float DeltaSeconds, ATDCharacter* Who)
{
	if (Line == ELine::Back && (BackFor -= DeltaSeconds) <= 0.f) { Line = ELine::None; }
	if (Line == ELine::Flying)
	{
		const FVector Goal = Here(FarAnchor() + FVector(0.0, 0.25, 0.08));
		constexpr int32 Steps = 4;
		for (int32 I = 0; I < Steps && Line == ELine::Flying; ++I)
		{
			const double Dt = DeltaSeconds / Steps;
			LoopV += FVector(0.0, 0.0, -981.0) * Dt - LoopV * 0.10 * Dt;
			LoopAt += LoopV * Dt;
			const FVector M = Local(LoopAt);
			if (LoopV.Z < 150.0 && FVector::Dist(LoopAt, Goal) < 55.0)
			{
				Line = ELine::Lies;
				LineLength = 12.40;
				Tried = 0;
				Sound(TEXT("River/S_TD_River_Catch"), Goal, 1.f);
				UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7: the loop lies behind the spike, %.0f cm off, after %d misses"), FVector::Dist(LoopAt, Goal), Missed);
			}
			else if (M.Z < 0.0 || M.Y > 13.0 || (M.Z < 1.4 && M.Y > 9.6) || M.Y < -6.4)
			{
				Line = ELine::Back;
				BackFor = 2.2f;
				++Missed;
				Sound(M.Z < 0.05 ? TEXT("River/S_TD_River_Splash") : TEXT("River/S_TD_River_Catch"), LoopAt, 0.4f, 1.5f);
				UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7: missed, it came down at %s"), *M.ToCompactString());
			}
		}
	}
	if (Line != ELine::Lies || (!bHauls && !bLets)) { StrokeIn = 0.f; return; }
	if ((StrokeIn += DeltaSeconds) < (bHauls ? StrokeTime27 : LetTime27)) { return; }
	StrokeIn = 0.f;
	if (bHauls && R27::PullOf(TheLine()) < Hauls27) { LineLength -= Stroke27; }
	else if (bLets) { LineLength = FMath::Min(LineLength + Stroke27, Longest27); }
	Sound(TEXT("River/S_TD_River_Stroke"), Here(NearAnchor), bHauls ? 0.9f : 0.5f, static_cast<float>(bHauls ? 0.92 + 0.10 * R27::PullOf(TheLine()) : 1.2));
	Who->Interaction->ShowToast(FText::FromString(R27::PullOf(TheLine()) <= 0.0 ? TEXT("Slack") : R27::PullOf(TheLine()) < 0.4 ? TEXT("Taut") : R27::PullOf(TheLine()) < 1.2 ? TEXT("Tight") : TEXT("As hard as a rail")), 0.9f);
}

void ATDMissionRiver::Fall(ATDCharacter* Who, const TCHAR* Why)
{
	bFalls = true;
	FallFor = 0.f;
	DarkFor = 3.4f;
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7: into the river: %s, at %.1f m, boots %.2f m over the water, share %.2f"), Why, Over.GetAlong(), Over.GetClear(), Over.GetShare());
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->SetIgnoreMoveInput(true); }
	Fade(0.f, 1.f, 0.9f, true);
	if (Who->Cold != nullptr) { Who->Cold->Set(Who->Cold->GetCore() - 0.7f, 1.f); }
}

void ATDMissionRiver::TickOver(float DeltaSeconds, ATDCharacter* Who)
{
	if (!bOnLine) { return; }
	UCharacterMovementComponent* Legs = Who->GetCharacterMovement();
	const FVector Way = (FarAnchor() - NearAnchor).GetSafeNormal2D();
	FVector On = OnLine(Over.GetAlong(), Him27);
	if (!bFalls)
	{
		const double Asks = FVector::DotProduct(Who->GetLastMovementInputVector(), Way);
		const float Hands = Who->Cold != nullptr ? 1.f / FMath::Max(Who->Cold->GetHandTime(), 1.f) : 1.f;
		const R27::CrossState S = Over.Tick(DeltaSeconds, FMath::Abs(Asks) > 0.25 ? (Asks > 0.0 ? 1.0 : -1.0) : 0.0, FMath::Abs(Asks) <= 0.25, Hands);
		On = OnLine(Over.GetAlong(), Him27);
		if (Over.GetClear() < 0.0 && Who->Cold != nullptr) { Who->Cold->Set(Who->Cold->GetCore() - 0.012f * DeltaSeconds, FMath::Min(1.f, Who->Cold->GetWet() + 0.25f * DeltaSeconds)); }
		StuckFor = Over.GetClear() < 0.0 && FMath::Abs(Over.GetSpeed()) < 0.06 ? StuckFor + DeltaSeconds : 0.f;
		if (S == R27::CrossState::Broken)
		{
			bBroken = true;
			Shown(Spike, false);
			Shown(Stump, true);
			Line = ELine::None;
			Sound(TEXT("River/S_TD_River_Break"), Here(SpikeAt), 1.f);
			Fall(Who, TEXT("the spike has gone"));
		}
		else if (StuckFor > 8.f) { bStuck = true; Sound(TEXT("River/S_TD_River_Splash"), Who->GetActorLocation(), 0.8f); Fall(Who, TEXT("he hangs in it and gets no farther")); }
		else if (S == R27::CrossState::Over || S == R27::CrossState::Back)
		{
			bOnLine = false;
			Legs->SetMovementMode(MOVE_Walking);
			if (S == R27::CrossState::Over) { bOver = true; Goes(Who, Landing, FVector(-4.0, 13.0, 2.8)); }
			else { Goes(Who, FVector(NearAnchor.X + 0.9, NearAnchor.Y - 1.0, 0.95), FarAnchor()); }
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7: %s"), bOver ? TEXT("over") : TEXT("back on this bank"));
			return;
		}
	}
	else
	{
		FallFor += DeltaSeconds;
		On.Z = FMath::Max(On.Z - 4.9 * FallFor * FallFor, 0.4);
	}
	// he hangs on his back in the harness; his eyes are a forearm under the rope
	Sway += DeltaSeconds * (1.6f + 0.8f * static_cast<float>(FMath::Abs(Over.GetSpeed())));
	const FVector Side(-Way.Y, Way.X, 0.0);
	const double EyeUp = Who->GetPawnViewLocation().Z - Who->GetActorLocation().Z;
	// and a forearm behind the pulley, or he would look at the world through its slings
	const FVector Goal = Here(On + Side * 0.03 * FMath::Sin(Sway) - Way * 0.27) - FVector(0.0, 0.0, 100.0 * Eyes27 + EyeUp);
	Who->SetActorLocation(FMath::VInterpTo(Who->GetActorLocation(), Goal, DeltaSeconds, bFalls ? 30.f : 14.f), false, nullptr, ETeleportType::TeleportPhysics);
	Legs->Velocity = FVector::ZeroVector;
}

// Bags on the line, and she.
void ATDMissionRiver::TickRiders(float DeltaSeconds)
{
	const R27::LineAcross L = TheLine();
	for (int32 I = Riders.Num() - 1; I >= 0; --I)
	{
		FRider& R = Riders[I];
		if (R.What == nullptr || Line != ELine::Lies) { Riders.RemoveAt(I); continue; }
		const double End = R.bBack ? 0.5 * L.Span : L.Span - 0.9;
		const bool bHome = R.bBack && R.Speed < 0.f;
		const float Wish = bHome ? -1.25f : 1.25f;
		R.Speed = FMath::FInterpTo(R.Speed, Wish, DeltaSeconds, 2.5f);
		R.At += R.Speed * DeltaSeconds;
		const FVector On = OnLine(FMath::Clamp(static_cast<double>(R.At), 0.5, L.Span - 0.5), R.Load);
		const bool bShe = Priya != nullptr && R.What == Priya.Get();
		if (bShe) { HerAt(On - FVector(0.0, 0.0, R.Hangs), 100.0, true); }
		else { R.What->SetActorLocationAndRotation(Here(On - FVector(0.0, 0.0, R.Hangs + 0.62)), FRotator(4.0 * FMath::Sin(2.0 * R.At), 30.0 * R.At, 5.0 * FMath::Cos(1.7 * R.At))); }
		if (R.bBack && !bHome && R.At >= End) { R.Speed = -0.01f; continue; }
		if (bHome ? R.At > 0.9f : R.At < End) { continue; }
		if (R.bBack)
		{
			++Tried;
			R.What->SetActorLocationAndRotation(Here(FVector(NearAnchor.X + 1.4, NearAnchor.Y - 1.2, 0.92)), FRotator(0.0, 40.0, 3.0));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7: the bag is back, it hung %.2f m down; he would hang %.2f m, boots %.2f m over the water, share %.2f"), R27::HangAt(L, 0.5 * L.Span, Bag27).Sag, R27::HangAt(L, 0.5 * L.Span, Him27).Sag,
				NearAnchor.Z - R27::Worst(L, Him27).Below - 1.35, R27::Worst(L, Him27).Tension / Bears());
		}
		else if (bShe)
		{
			bSheIsOver = true;
			SheIs(Landing + FVector(1.2, 0.8, 0.0), 60.0, false);
			SheAlong();
		}
		else
		{
			R.What->SetActorLocationAndRotation(Here(Landing + FVector(1.6 + 0.7 * BagsOver, 1.3, 0.0)), FRotator(0.0, 70.0 * BagsOver, 4.0));
			++BagsOver;
		}
		Riders.RemoveAt(I);
	}
}

// The rope of the pitch hangs between two bolts: a loop to each of them from one knot over the edge. While nobody is on it, it hangs down the shaft.
void ATDMissionRiver::DrawPitch(const ATDCharacter* Who, TArray<FTransform>& Out)
{
	if (!bPart2 || PitchHead == nullptr || PitchEyes.IsEmpty()) { return; }
	const FVector Meet = PitchHead->GetActorLocation() + PitchHead->GetActorForwardVector() * 14.0;      // where his own rope begins once he is on it (BoltEyeCm in Rope/TDRopeTestHarness.h)
	for (const FVector& Eye : PitchEyes)
	{
		const FVector To = (Eye - Meet).GetSafeNormal(), S = FVector::CrossProduct(To, FVector::UpVector).GetSafeNormal() * 0.65;
		TDRopeVisual::AddRope({Meet + To * 3.0 + S, Eye - To * 1.2 + S, Eye - To * 0.3 + S * 0.6, Eye - To * 0.3 - S * 0.6, Eye - To * 1.2 - S, Meet + To * 3.0 - S}, 1.05, Out);
	}
	TDRopeVisual::AddKnot(Meet, FVector::UpVector, 1.05, Out);
	if (bWasRope) { return; }      // his own is drawn from there
	if (PitchEdge.IsZero())
	{
		// the last of the floor before the drop
		PitchEdge = Here(Lip);
		for (double X = -0.4; X < 1.2; X += 0.03)
		{
			FHitResult Hit;
			if (GetWorld()->LineTraceSingleByObjectType(Hit, Here(Lip + FVector(X, 0.0, 1.2)), Here(Lip + FVector(X, 0.0, -0.3)), FCollisionObjectQueryParams(ECC_WorldStatic))) { PitchEdge = Hit.ImpactPoint + FVector(1.5, 0.0, 0.6); }
		}
	}
	TArray<FVector> Way = {Meet, PitchEdge};
	if (bBolt && RibBolt != nullptr) { Way.Add(RibBolt->GetActorLocation()); Way.Add(Here(FVector(-2.6, -1.75, 0.95))); }
	else { Way.Add(FVector(PitchEdge.X + 1.0, PitchEdge.Y, Here(FVector::ZeroVector).Z)); }
	const FVector From = Who->GetPawnViewLocation();
	for (int32 I = 1; I < Way.Num(); ++I)
	{
		const int32 Parts = FMath::Clamp(FMath::CeilToInt32(FVector::Dist(Way[I - 1], Way[I]) / 300.0), 1, 24);
		for (int32 K = 0; K < Parts; ++K)
		{
			// far away it gets no thinner than a point of the picture, or it falls into dashes
			const FVector A = FMath::Lerp(Way[I - 1], Way[I], static_cast<double>(K) / Parts), B = FMath::Lerp(Way[I - 1], Way[I], (K + 1.0) / Parts);
			TDRopeVisual::AddRope({A, B}, FMath::Max(1.05, 0.0013 * FVector::Dist(From, 0.5 * (A + B))), Out);
		}
	}
}

void ATDMissionRiver::DrawRopes(const ATDCharacter* Who)
{
	TArray<FTransform> Out;
	DrawPitch(Who, Out);
	const FVector Near = Here(NearAnchor), Far = Here(FarAnchor());
	const auto Hanging = [&Out](const FVector& A, const FVector& B, double SagCm, double Thick, int32 Pieces)
	{
		TArray<FVector> P;
		for (int32 I = 0; I <= Pieces; ++I)
		{
			const double T = static_cast<double>(I) / Pieces;
			P.Add(FMath::Lerp(A, B, T) - FVector(0.0, 0.0, 4.0 * SagCm * T * (1.0 - T)));
		}
		TDRopeVisual::AddRope(P, Thick, Out);
	};
	if (LanternLight != nullptr && CampThings.IsValidIndex(3) && CampThings[3] != nullptr) { TDRopeVisual::AddRope({LampHook, CampThings[3]->GetActorLocation() - FVector(0.0, 0.0, 1.0)}, 0.4, Out); }
	if (Line == ELine::Lies)
	{
		TArray<FVector> On = {Near};
		if (bOnLine && !bFalls) { On.Add(Here(OnLine(Over.GetAlong(), Him27))); }
		else { for (const FRider& R : Riders) { On.Add(Here(OnLine(FMath::Clamp(static_cast<double>(R.At), 0.5, TheLine().Span - 0.5), R.Load))); } }
		On.Add(Far);
		if (On.Num() > 2) { TDRopeVisual::AddRope(On, 1.05, Out); }
		else
		{
			const R27::LineAcross L = TheLine();
			const double Spare = L.Length - R27::StraightOf(L), Pull = R27::PullOf(L);
			const double Sag = Spare > 0.001 ? FMath::Sqrt(0.375 * L.Span * Spare) : 0.00067 * L.Span * L.Span / (8.0 * FMath::Max(Pull, 0.03));
			Hanging(Near, Far, 100.0 * Sag, 1.05, 14);
		}
	}
	else if (Line == ELine::Flying) { Hanging(Who->GetPawnViewLocation() - FVector(0.0, 0.0, 45.0), LoopAt, 12.0, 0.9, 10); }
	// the end that was thrown, and the wheel
	if (Knot != nullptr)
	{
		const bool bThere = Line == ELine::Flying || (Line == ELine::Lies && !bMoved);
		if (Knot->IsHidden() == bThere) { Knot->SetActorHiddenInGame(!bThere); }
		if (Line == ELine::Flying) { Knot->SetActorLocationAndRotation(LoopAt, FRotator(0.0, (-LoopV).Rotation().Yaw, 0.0)); }
		else if (bThere) { Knot->SetActorLocationAndRotation(Far + FVector(0.0, 9.0, -6.0), FRotator(0.0, (Near - Far).Rotation().Yaw, 0.0)); }
	}
	if (Wheel != nullptr)
	{
		const bool bThere = Line == ELine::Lies && ((bOnLine && !bFalls) || !Riders.IsEmpty());
		if (Wheel->IsHidden() == bThere) { Wheel->SetActorHiddenInGame(!bThere); }
		if (bThere)
		{
			const FVector On = bOnLine ? OnLine(Over.GetAlong(), Him27) : OnLine(FMath::Clamp(static_cast<double>(Riders[0].At), 0.5, TheLine().Span - 0.5), Riders[0].Load);
			Wheel->SetActorLocationAndRotation(Here(On), FRotator(0.0, (Far - Near).Rotation().Yaw, 0.0));
		}
	}
	// the other rope, from his harness to her
	if (bOnLine && Priya != nullptr) { Hanging(Here(OnLine(Over.GetAlong(), Him27)) - FVector(0.0, 0.0, 70.0), Priya->GetActorLocation() + FVector(20.0, 20.0, 15.0), 60.0, 0.9, 12); }
	TDRopeVisual::Show(Ropes, Out);
}

// ------------------------------------------------------------------ the noise
void ATDMissionRiver::TickNoise(ATDCharacter* Who)
{
	const auto Ramp = [](double X, double A, double B) { return static_cast<float>(FMath::SmoothStep(A, B, X)); };
	const float Black = DarkFor >= 0.f ? 0.5f : 1.f;
	if (!bPart2)
	{
		// far away, and a little less far with every number
		Loop(TEXT("Corner"), Here(Part1 + FVector(60.0, 3.0, -20.0)), Black * (0.25f + 0.75f * Ramp(HimIn1.X, 15.0, 46.0)));
		return;
	}
	const float In = 1.f - Ramp(Him.Z, 8.0, 46.0);                                                                           // how deep in the gallery
	const float Behind = Ramp(Him.X, 3.5, 8.0) * Ramp(Him.Z, 2.5, 5.5) * (1.f - 0.45f * (1.f - Ramp(FVector::Dist2D(Him, Window), 0.8, 3.0)));     // round the corner; the window lets some of it in
	const FVector Face = Here(FVector(FMath::Clamp(Him.X, -20.0, 30.0), FMath::Clamp(Him.Y, 0.0, 9.0), 0.0));
	Loop(TEXT("Near"), Face, Black * In * In * (1.f - 0.93f * Behind));
	Loop(TEXT("Far"), Here(FVector(0.0, 3.0, FMath::Min(Him.Z, 38.0))), Black * (Him.Z > 48.0 ? 0.35f + 0.5f * Ramp(Him.X, -14.0, 0.0) : 0.9f * (1.f - 0.6f * In)) * (1.f - 0.95f * Behind));
	Loop(TEXT("Corner"), Here(FVector(6.0, 13.0, 4.0)), Black * 0.5f * Behind);
	Loop(TEXT("CampDrip"), Here(FVector(9.0, 18.0, 8.0)), 0.5f * Behind);
	const float Rolls = bOnLine && !bFalls ? FMath::Clamp(static_cast<float>(FMath::Abs(Over.GetSpeed())) / 1.4f, 0.f, 1.f) : Riders.IsEmpty() ? 0.f : 0.5f;
	Loop(TEXT("Pulley"), bOnLine ? Who->GetPawnViewLocation() + FVector(0.0, 0.0, 30.0) : Here(0.5 * (NearAnchor + FarAnchor())), 0.6f * Rolls, 0.8f + 0.5f * Rolls);
}

void ATDMissionRiver::Fade(float From, float To, float Seconds, bool bHold)
{
	const ATDCharacter* Who = BoundTo.Get();
	APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
	if (PC != nullptr && PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(From, To, Seconds, FLinearColor::Black, false, bHold); }
}

void ATDMissionRiver::Card(const FString& Text)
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
				SAssignNew(CardText, STextBlock).Font(TDFonts::Title(26.f, 220)).Justification(ETextJustify::Center).ColorAndOpacity(FLinearColor(0.62f, 0.60f, 0.55f, 1.f))
			];
		CardWidget->SetVisibility(EVisibility::HitTestInvisible);
		View->AddViewportWidgetContent(CardWidget.ToSharedRef(), 40);
	}
	CardText->SetText(FText::FromString(Text));
}

// ------------------------------------------------------------------ every frame
void ATDMissionRiver::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr || Who->Interaction == nullptr) { return; }
	BindTo(Who);
	Him = Local(Who->GetActorLocation() - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
	HimIn1 = Him - Part1;
	Dots->Look(DeltaSeconds, Who, LastStep >= EStep::Bank && Dots->GetFound() < 9 ? 9 : 0, LastStep >= EStep::Lights);           // on the bank it is the one across the river
	TickWhistle(DeltaSeconds, Who);
	TickPitch(Who);

	const bool bTalks = Who->Radio != nullptr && Who->Radio->IsTalking();
	A27::Input In;
	In.bInGap = !bPart2 && HimIn1.X > 13.8;
	In.bThrough = bPart2 || HimIn1.X > 17.3;
	In.Tag = Dots->GetStood();
	In.Seen = Dots->GetFound();
	In.bHead = bPart2 && (Him.X > -3.4 || Him.Z < 50.0);
	In.Signal = Signal;
	In.Down = bPart2 && bWasRope ? FMath::Max(0.0, Lip.Z - Him.Z) : 0.0;
	In.bBolt = bBolt;
	In.bRiver = bRiver;
	In.bOffRope = bOffRope;
	In.bSheIsDown = bSheIsDown;
	In.bTwigs = bTwigs;
	In.bGauge = bStaff;
	In.Missed = Missed;
	In.bHooked = Line == ELine::Lies;
	In.Tried = Tried;
	if (Line == ELine::Lies)
	{
		const R27::Hang Mid = R27::Worst(TheLine(), Him27);
		In.Clear = NearAnchor.Z - Mid.Below - 1.35;
		In.Share = Mid.Tension / Bears();
	}
	In.bOnLine = bOnLine;
	In.NowClear = bOnLine ? Over.GetClear() : 1.0;
	In.NowShare = bOnLine ? Over.GetShare() : 0.0;
	In.bBroken = bFalls && !bStuck;
	In.bStuck = bStuck;
	In.bBackOnBank = bOnBank;
	In.bOver = bOver;
	In.bTurned = bTurned;
	In.bThread = bThread;
	In.Good = (bBoltGood ? 1 : 0) + (bThread ? 1 : 0);
	In.bMoved = bMoved;
	In.Bags = BagsOver;
	In.bSheIsOver = bSheIsOver;
	In.bQuiet = Him.X > 6.0 && Him.Z > 4.8;
	In.Camp = Camp;
	In.bRead = bRead;
	In.Shone = Dots->GetLit();
	In.bSpoken = bTalks;
	const FString Toast = Who->Interaction->GetToast().ToString();
	In.bBusy = (Who->Talk != nullptr && Who->Talk->IsTalking()) || Who->Interaction->IsHoldingInteract() || (!Toast.IsEmpty() && Toast != LastPrompt);
	if (!bLater)
	{
		const std::vector<A27::Cue> Cues = Logic.Tick(DeltaSeconds, In);
		for (const A27::Cue& Cue : Cues) { Act(Cue, Who); }
	}
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		if (LastStep == EStep::Line) { bOnBank = bStuck = false; }
		if (LastStep == EStep::Over && Priya != nullptr) { Priya->GoTo(Here(NearAnchor + FVector(0.9, -1.1, -2.4))); }                 // to the other rope
		if (LastStep == EStep::Camp && Priya != nullptr) { SheAlong(); }
		if (LastStep == EStep::Lights) { SheIs(HerCampPlace, -60.0, true); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7 step: %s; he at %s, tag %d, line %.2f m, misses %d, tried %d, camp %d"), UTF8_TO_TCHAR(A27::StepName(LastStep)), *Him.ToCompactString(), Dots->GetStood(), LineLength, Missed, Tried, Camp);
	}
	// the tube ends in the dark; what lies between here and the pitch is an hour of the same
	if (!bPart2 && !bLater && HimIn1.X > 44.2 && (!bTalks || HimIn1.X > 45.4)) { AnHourLater(Who); }
	if (DarkFor >= 0.f && (DarkFor -= DeltaSeconds) < 0.f)
	{
		DarkFor = -1.f;
		if (bLater)
		{
			Card(FString());
			bLater = false;
			bPart2 = true;
			Goes(Who, FVector(-14.6, 0.0, Lip.Z), FVector(0.0, 0.0, Lip.Z + 1.5));
			SheIs(FVector(-15.7, 0.3, Lip.Z), 0.0, false);
			SheAlong();
			if (Who->Rope != nullptr) { Who->Rope->RopeLengthCm = 6200.f; }
			PC->ResetIgnoreMoveInput();
			Fade(1.f, 0.f, 1.6f, false);
		}
		else if (bRiver && LastStep == EStep::Pitch) { Bank(Who); }
		else if (bFalls) { Bank(Who); bOnBank = true; }
	}
	else if (bLater && DarkFor < 3.0f && !CardWidget.IsValid()) { Card(TEXT("AN HOUR LATER\n248 M")); }
	if (const float Wanted = bPart2 && Him.Z < 40.0 ? -2.3f : -0.9f; Who->HeadLamp != nullptr && Wanted != EyeEV) { EyeEV = Wanted; Who->HeadLamp->SetDarkestExposure(EyeEV); }
	const bool bShut = bPart2 && LastStep >= EStep::Bank && LastStep <= EStep::Line && !bOnLine && Him.Y < 0.0;
	if ((Edge->GetCollisionEnabled() != ECollisionEnabled::NoCollision) != bShut) { Edge->SetCollisionEnabled(bShut ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision); }

	OpenSpots(Who);
	TickHer(DeltaSeconds);
	TickThrow(DeltaSeconds, Who);
	TickOver(DeltaSeconds, Who);
	TickRiders(DeltaSeconds);
	DrawRopes(Who);
	TickNoise(Who);
	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD m27] auto: does not go on to the next mission")); }
			else if (!Game->MissionDone(TEXT("M27"), 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionRiver::Act(const A27::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A27::CueKind::Say:
	case A27::CueKind::Shout:
		if (Who->Radio != nullptr)
		{
			const bool bOk = Who->Radio->SayAloud(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), Cue.Kind == A27::CueKind::Shout ? TEXT("shouted") : TEXT("aloud"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A27::CueKind::Prompt:
	{
		FString Shows = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (Logic.GetAsked() > 0 || LastStep == EStep::Pitch || LastStep == EStep::Fix)
		{
			if (Logic.GetAsked() > 0 || Text.StartsWith(TEXT("Tell her"))) { Shows += IsUsingPad() ? TEXT("  (D-pad left: whistle)") : TEXT("  ([H]: whistle)"); }
		}
		LastPrompt = Shows;
		Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	}
	case A27::CueKind::Asks: UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7: she waits for %d"), Cue.Number); break;
	case A27::CueKind::Answers:
		Replies = Cue.Number;
		ReplyIn = 0.8f;
		break;
	case A27::CueKind::SheComes:
		bSheComes = true;
		SheClock = 0.f;
		if (Priya != nullptr) { SheIs(Lip - FVector(0.0, 0.0, 0.6), 0.0, true); Priya->SetLamp(true); }
		break;
	case A27::CueKind::SheHauls: break;                         // the picture is black by then
	case A27::CueKind::SheSends:
	{
		const int32 I = Cue.Number - 1;
		FRider R;
		R.What = Bags.IsValidIndex(I) ? Bags[I].Get() : nullptr;
		R.At = 0.9f;
		R.Load = static_cast<float>(Bag27);
		if (R.What != nullptr) { Riders.Add(R); }
		else { ++BagsOver; }
		break;
	}
	case A27::CueKind::SheCrosses:
	{
		FRider R;
		R.What = Priya.Get();
		R.At = 1.0f;
		R.Load = static_cast<float>(Her27);
		R.Hangs = 1.0f;
		if (R.What != nullptr) { SheIs(OnLine(1.0, Her27) - FVector(0.0, 0.0, 1.0), 100.0, true); Riders.Add(R); }
		else { bSheIsOver = true; }
		break;
	}
	case A27::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.7 done; pulled out %d times, %d misses, %d dots"), Logic.GetTumbles(), Missed, Dots->GetLit());
		Fade(0.f, 1.f, 3.2f, true);
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->SetIgnoreMoveInput(true); }
		HomeIn = 4.0f;
		break;
	}
}

// ------------------------------------------------------------------ TD_M27
void ATDMissionRiver::Command(const TArray<FString>& Args)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Args.Num() == 0 || Args[0] == TEXT("step"))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m27] step %s, he at %s (passage %s), tag %d found %d, line %.2f m, dots %d"), UTF8_TO_TCHAR(A27::StepName(Logic.GetStep())), *Him.ToCompactString(), *HimIn1.ToCompactString(), Dots->GetStood(), Dots->GetFound(), LineLength, Dots->GetLit());
		return;
	}
	if (Args[0] == TEXT("rope") && Args.Num() > 1) { LineLength = FCString::Atod(*Args[1]); return; }
	if (Args[0] == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep To = A27::StepFromName(TCHAR_TO_UTF8(*Args[1]));
		if (To == EStep::Done) { UE_LOG(LogTemp, Display, TEXT("[TD m27] no step called that")); return; }
		bPart2 = To >= EStep::Signals;
		if (bPart2 && Who->Rope != nullptr) { Who->Rope->RopeLengthCm = 6200.f; }
		const int32 Knows = To >= EStep::Line ? 8 : To >= EStep::Bank ? 7 : To >= EStep::Signals ? 5 : 0;
		Dots->Set(Knows, Knows);
		if (To == EStep::Tags) { Goes(Who, Part1 + FVector(17.5, 0.6, -1.5), Part1 + FVector(24.0, 0.8, -2.0)); SheIs(Part1 + FVector(18.6, 1.4, -1.6), 180.0, false); SheAlong(); }
		else if (To == EStep::Signals || To == EStep::Pitch) { Goes(Who, FVector(-2.2, 0.0, Lip.Z), Lip); SheIs(FVector(-3.6, 0.4, Lip.Z), 0.0, false); }
		else if (To == EStep::Bank || To == EStep::Line)
		{
			bOffRope = bBolt = true;
			Goes(Who, FVector(-3.4, -2.4, 0.95), FVector(-5.0, 9.0, 2.4));
			if (To == EStep::Line) { bSheIsDown = bTwigs = bStaff = true; Shown(Staff, true); SheIs(HerPlace, 80.0, false); SheAlong(); }
			else { SheIs(FVector(-1.6, 0.0, Lip.Z), 0.0, false); }
		}
		else if (To >= EStep::Over)
		{
			bOffRope = bBolt = bSheIsDown = bTwigs = bStaff = true;
			Shown(Staff, true);
			Line = ELine::Lies;
			LineLength = 11.72;
			Goes(Who, Landing, FVector(-4.0, 13.0, 2.8));
			SheIs(HerPlace, 80.0, false);
			if (To > EStep::Fix)
			{
				bMoved = bSheIsOver = bOver = true;
				BagsOver = A27::BagsOver;
				for (int32 I = 0; I < Bags.Num(); ++I) { if (Bags[I] != nullptr) { Bags[I]->SetActorLocation(Here(FVector(8.0 + 0.7 * I, 15.2, 6.0))); } }
				Goes(Who, FVector(7.2, 15.8, 6.0), FVector(12.0, 16.5, 7.0));
				SheIs(HerCampPlace, -140.0, false);
			}
			if (To == EStep::Lights) { Camp = A27::CampParts; for (const TObjectPtr<AActor>& T : CampThings) { Shown(T, true); } LightLantern(); }
		}
		for (const A27::Cue& C : Logic.GoTo(To)) { Act(C, Who); }
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD m27] goto %s"), *Args[1]);
		return;
	}
	if (Args[0] == TEXT("auto"))
	{
		bAuto = true;
		for (int32 I = 1; I < Args.Num(); ++I)
		{
			if (Args[I] == TEXT("quit")) { bQuits = true; }
			if (Args[I] == TEXT("tight")) { AutoWrong = 1; }
			if (Args[I] == TEXT("slack")) { AutoWrong = 2; }
			if (Args[I] == TEXT("from") && Args.IsValidIndex(I + 1)) { AutoStage = FCString::Atoi(*Args[I + 1]); }
		}
		AutoClock = AutoWait = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m27] auto from stage %d"), AutoStage);
	}
}

void ATDMissionRiver::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m27] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionRiver::AutoLook(ATDCharacter* Who, const FVector& Where) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((Where - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionRiver::AutoWhistle(int32 Blasts)
{
	for (int32 I = 0; I < Blasts; ++I)
	{
		FTimerHandle Wait;
		GetWorldTimerManager().SetTimer(Wait, FTimerDelegate::CreateWeakLambda(this, [this]()
		{
			Pipe.Blow();
			if (const ATDCharacter* Who = BoundTo.Get()) { Blow(1, Who->GetPawnViewLocation(), false); }
		}), 0.05f + 0.42f * I, false);
	}
}

double ATDMissionRiver::AutoAim(const ATDCharacter* Who, float WithCharge) const
{
	const FVector From = Who->GetPawnViewLocation(), Goal = Here(FarAnchor() + FVector(0.0, 0.25, 0.08));
	const FVector Flat = (Goal - From).GetSafeNormal2D();
	double Best = 1.0e9, BestAt = 20.0;
	for (double Up = -10.0; Up <= 65.0; Up += 0.5)
	{
		const FVector Way = FRotator(Up, Flat.Rotation().Yaw, 0.0).Vector();
		FVector P = From + Way * 45.0 - FVector(0.0, 0.0, 12.0), V = Way * (650.0 + 750.0 * WithCharge);
		for (int32 I = 0; I < 900; ++I)
		{
			V += FVector(0.0, 0.0, -981.0) * 0.004 - V * 0.0004;
			P += V * 0.004;
			if (V.Z < 150.0 && FVector::Dist(P, Goal) < Best) { Best = FVector::Dist(P, Goal); BestAt = Up; }
		}
	}
	return BestAt;
}

void ATDMissionRiver::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	const FVector Way = (FarAnchor() - NearAnchor).GetSafeNormal2D();
	if (bOnLine && !bFalls) { Who->AddMovementInput(Way, 1.f); }                                                   // on the line his hands do not wait for the next stage
	if (AutoStage == 24 && RibBolt != nullptr && !bBolt && (Who->Rigging == nullptr || !Who->Rigging->IsRigging()))
	{
		// he hangs a little away from the rib: he pushes himself over, as the help text says
		const FVector To = RibBolt->GetActorLocation() - Who->GetActorLocation(), Way2 = To.GetSafeNormal2D();
		Who->AddMovementInput(Way2, static_cast<float>(FMath::Clamp(0.25 + 0.012 * (To.Size2D() - 50.0) - 0.02 * (Who->GetVelocity() | Way2), -1.0, 1.0)));      // and holds himself there
	}
	if (AutoWait > 0.f || bLater) { return; }
	ATDRopeTestHarness* Harness = nullptr;
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { Harness = *It; break; }
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m27] auto: NOT there after %.0f s, stage %d, step %s"), Longest, AutoStage, UTF8_TO_TCHAR(A27::StepName(LastStep))); }
		return true;
	};
	const auto Use = [Who](AActor* Target, const TCHAR* What)
	{
		const bool bUp = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bUp ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m27] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bUp ? TEXT("was up") : TEXT("was NOT up"), *Why);
	};
	const auto WalkTo = [this, Who, DeltaSeconds](const FVector& To, double Near, float Longest)
	{
		const FVector From = Who->GetActorLocation();
		const double Left = FVector::Dist2D(From, To);
		if (Left < Near) { return true; }
		if (!To.Equals(AutoGoal, 1.0)) { AutoGoal = To; AutoBest = Left + 10.0; AutoStill = 0.f; }
		AutoStill = Left < AutoBest - 4.0 ? 0.f : AutoStill + DeltaSeconds;
		AutoBest = FMath::Min(AutoBest, Left);
		if (AutoStill > 1.6f) { Who->Jump(); AutoStill = 0.f; }
		if (AutoClock > Longest)
		{
			FHitResult Hit;
			const FCollisionQueryParams Params(SCENE_QUERY_STAT(TDAutoFeet27), false, Who);
			const FVector Up(0.0, 0.0, 4.0);
			GetWorld()->SweepSingleByChannel(Hit, From + Up, From + (To - From).GetSafeNormal2D() * 40.0 + Up, FQuat::Identity, ECC_Pawn, Who->GetCapsuleComponent()->GetCollisionShape(), Params);
			UE_LOG(LogTemp, Display, TEXT("[TD m27] feet: STUCK at %s, %.0f cm from %s, held by %s at %s"), *Local(From).ToCompactString(), Left, *Local(To).ToCompactString(),
				Hit.GetActor() != nullptr ? *Hit.GetActor()->GetActorNameOrLabel() : TEXT("nothing"), *Local(Hit.ImpactPoint).ToCompactString());
			AutoShot(TEXT("stuck"));
			Who->SetActorLocation(To + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 10.0), false, nullptr, ETeleportType::TeleportPhysics);
			return true;
		}
		AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 14.0));
		Who->AddMovementInput((To - From).GetSafeNormal2D(), 1.f);
		return false;
	};
	const auto Along = [&](std::initializer_list<FVector> Through, double Near = 28.0)
	{
		if (AutoPlace >= static_cast<int32>(Through.size())) { return true; }
		if (WalkTo(Here(*(Through.begin() + AutoPlace)), Near, 18.f)) { ++AutoPlace; AutoClock = 0.f; }
		return AutoPlace >= static_cast<int32>(Through.size());
	};
	const auto Do = [&](ATDMissionSpot* S, bool bDone, const TCHAR* What, float Then, float Longest = 24.f)
	{
		if (bDone) { AutoNext(Then); return; }
		if (Who->Interaction->IsHoldingInteract()) { AutoWait = 0.15f; return; }
		if (AutoClock > Longest) { UE_LOG(LogTemp, Display, TEXT("[TD m27] auto: %s: NOT done after %.0f s"), What, AutoClock); AutoNext(0.1f); return; }
		if (S != nullptr)
		{
			const FVector At = S->GetActorLocation();
			if (FVector::Dist2D(At, Who->GetActorLocation()) > 130.0) { WalkTo(At, 95.0, Longest - 2.f); return; }
			AutoLook(Who, At);
			if (S->bEnabled) { Use(S, What); }
		}
		AutoWait = 0.7f;
	};
	const auto Tag = [this](int32 Number) { return Numbers.IsValidIndex(Number - 1) && Numbers[Number - 1] != nullptr ? Numbers[Number - 1]->GetActorLocation() : GetActorLocation(); };
	const auto P1 = [this](double X, double Y, double Z) { return Part1 + FVector(X, Y, Z); };
	const auto Down = [Harness](float Seconds) { if (Harness != nullptr) { Harness->ScriptRope(TEXT("down"), Seconds); } };
	const auto Camping = [this](int32 I) { return CampSpots.IsValidIndex(I) ? CampSpots[I].Get() : nullptr; };
	const double Goal = AutoWrong == 1 ? 11.36 : AutoWrong == 2 ? 12.24 : bBroken ? 11.52 : 11.72;
	switch (AutoStage)
	{
	case 0: AutoShot(TEXT("the hole in the heading")); AutoNext(5.f); break;
	case 1: if (Along({P1(13.9, 0.4, -1.2), P1(15.3, 0.5, -1.3), P1(17.6, 0.6, -1.5)}, 24.0)) { AutoNext(5.f); } break;
	case 2: AutoShot(TEXT("nobody dug this")); AutoNext(12.f); break;
	case 3: if (Dots->GetStood() >= 1) { AutoNext(0.6f); } else if (WalkTo(Tag(1), 110.0, 20.f)) { AutoLook(Who, Tag(1)); if (Until(false, 26.f)) { AutoNext(0.f); } } break;
	case 4: AutoLook(Who, Tag(1)); AutoShot(TEXT("one")); AutoNext(6.f); break;
	case 5: AutoLook(Who, Tag(2)); if (Until(Dots->GetFound() >= 2, 8.f)) { AutoNext(0.3f); } break;
	case 6: AutoShot(TEXT("something shines")); AutoNext(12.f); break;
	case 7:
		if (AutoPlace >= 3) { AutoNext(0.4f); break; }
		if (Dots->GetStood() >= AutoPlace + 2 || AutoClock > 40.f) { ++AutoPlace; AutoClock = 0.f; AutoWait = 6.f; break; }
		if (WalkTo(Tag(AutoPlace + 2), 110.0, 30.f)) { AutoLook(Who, Tag(AutoPlace + 2)); }
		break;
	case 8: AutoLook(Who, Tag(4)); AutoShot(TEXT("four")); AutoNext(4.f); break;
	case 9: if (bPart2) { AutoNext(3.f); } else if (Along({P1(42.0, 3.0, -9.2), P1(47.0, 3.0, -11.0)}) && Until(bPart2, 20.f)) { AutoNext(0.f); } break;
	case 10: AutoShot(TEXT("an hour later")); AutoNext(0.5f); break;
	case 11: if (WalkTo(Tag(5), 110.0, 20.f)) { AutoLook(Who, Tag(5)); if (Until(Dots->GetStood() >= 5, 26.f)) { AutoNext(5.f); } } break;
	case 12: if (WalkTo(Here(FVector(-2.0, 0.0, Lip.Z)), 26.0, 20.f)) { AutoLook(Who, Here(Lip - FVector(-0.4, 0.0, 6.0))); AutoNext(1.f); } break;
	case 13: AutoShot(TEXT("the head of the pitch")); AutoNext(0.5f); break;
	case 14: if (Until(Logic.GetAsked() == 3, 60.f)) { AutoWhistle(2); AutoNext(3.f); } break;
	case 15: if (Until(Logic.GetAsked() == 3, 30.f)) { AutoWhistle(3); AutoNext(3.f); } break;
	case 16: if (Until(Logic.GetAsked() == 4, 30.f)) { AutoWhistle(4); AutoNext(3.f); } break;
	case 17: if (Until(LastStep >= EStep::Pitch, 40.f)) { if (Harness != nullptr) { Harness->ScriptRope(TEXT("clip"), 0.f); } AutoNext(1.f); } break;
	case 18:
		if (Him.Z < Lip.Z - 0.8 || AutoClock > 14.f) { AutoNext(0.5f); break; }
		AutoLook(Who, Here(Lip + FVector(3.0, 0.0, 0.8)));
		Who->AddMovementInput(FVector(1.0, 0.0, 0.0), 0.7f);
		Down(0.2f);
		break;
	case 19: if (Him.Z < Lip.Z - 8.5 || AutoClock > 60.f) { AutoShot(TEXT("the shaft")); AutoNext(0.2f); } else { Down(0.4f); AutoWait = 0.3f; } break;
	case 20: if (Him.Z < Lip.Z - 18.0 || AutoClock > 60.f) { AutoLook(Who, Here(FVector(12.0, 6.0, 18.0))); AutoNext(0.6f); } else { Down(0.4f); AutoWait = 0.3f; } break;
	case 21: AutoShot(TEXT("the walls have gone")); AutoNext(0.2f); break;
	case 22: if (Him.Z < 13.6 || AutoClock > 90.f) { AutoLook(Who, Tag(6)); AutoNext(1.6f); } else { Down(0.4f); AutoWait = 0.3f; } break;
	case 23: AutoShot(TEXT("twenty-four, and a bolt")); AutoNext(1.f); break;
	case 24:
	{
		UTDRiggingComponent* Rig = Who->FindComponentByClass<UTDRiggingComponent>();
		if (Rig == nullptr || RibBolt == nullptr || bBolt || AutoClock > 80.f) { if (!bBolt) { UE_LOG(LogTemp, Display, TEXT("[TD m27] auto: the rib's bolt is NOT rigged")); } AutoNext(4.f); break; }
		const bool bOk = Rig->IsRigging() ? Rig->AdvanceStep() : Rig->BeginDeviation(RibBolt->GetActorLocation());
		UE_LOG(LogTemp, Display, TEXT("[TD m27] auto: rib: %s %s"), bOk ? TEXT("ok") : TEXT("refused"), *Rig->GetLastProblemText());
		if (!bOk && Rig->GetLastProblemText().Contains(TEXT("below"))) { Down(0.3f); }
		AutoWait = 1.4f;
		break;
	}
	case 25: AutoLook(Who, Here(FVector(6.0, 5.0, 0.0))); AutoShot(TEXT("over the river")); AutoNext(0.2f); break;
	case 26: if ((bWasRope && Who->Rope != nullptr && !Who->Rope->IsWeighted() && Him.Z < 2.0) || !bWasRope || AutoClock > 60.f) { Down(1.2f); AutoNext(1.6f); } else { Down(0.4f); AutoWait = 0.3f; } break;
	case 27: if (bWasRope && Harness != nullptr) { Harness->ScriptRope(TEXT("out"), 0.f); AutoWait = 0.6f; if (AutoClock > 10.f) { AutoNext(0.f); } } else if (Until(bOffRope, 8.f)) { AutoNext(3.f); } break;
	case 28: AutoWhistle(4); AutoNext(4.f); break;
	case 29: AutoLook(Who, Here(FVector(-0.6, -0.4, 40.0))); if (Until(bSheComes && SheClock > 11.f, 20.f)) { AutoShot(TEXT("her lamp")); AutoNext(0.2f); } break;
	case 30: if (Until(bSheIsDown, 60.f)) { AutoNext(5.f); } break;
	case 31: Do(TwigsSpot, bTwigs, TEXT("the twigs"), 0.5f); break;
	case 32: AutoShot(TEXT("higher than his head")); AutoNext(8.f); break;
	case 33: Do(StaffSpot, bStaff, TEXT("the staff"), 1.f); break;
	case 34: AutoShot(TEXT("the staff")); AutoNext(1.f); break;
	case 35: AutoLook(Who, Tag(9)); if (Until(Dots->GetFound() >= 9, 8.f)) { AutoShot(TEXT("the other side")); AutoNext(0.5f); } break;
	case 36: if (Until(LastStep >= EStep::Line, 60.f)) { AutoNext(1.f); } break;
	case 37: if (WalkTo(Here(FVector(-3.9, -2.3, 0.95)), 24.0, 20.f)) { AutoNext(0.6f); } break;
	case 38:
	{
		if (Line == ELine::Lies) { AutoNext(1.f); break; }
		if (Line != ELine::None || ThrowSpot == nullptr) { AutoWait = 0.2f; if (AutoClock > 60.f) { AutoNext(0.f); } break; }
		const float Power = 0.72f;
		const bool bShort = Missed == 0;                                                                              // the first one falls short, as it does
		const FVector Flat = (Here(FarAnchor()) - Who->GetPawnViewLocation()).GetSafeNormal2D();
		if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(FRotator(AutoAim(Who, Power) - (bShort ? 16.0 : 0.0), Flat.Rotation().Yaw, 0.0)); }
		Charge = Power;
		HandleLetGo(ThrowSpot);
		AutoWait = 0.3f;
		break;
	}
	case 39: AutoLook(Who, Here(FarAnchor())); AutoShot(TEXT("the loop lies behind the spike")); AutoNext(1.f); break;
	case 40:
		if (LineLength <= Goal + 0.001 || AutoClock > 50.f) { Who->Interaction->StopHold(true); bHauls = false; AutoNext(1.f); break; }
		if (!Who->Interaction->IsHoldingInteract() && HaulSpot != nullptr) { AutoLook(Who, HaulSpot->GetActorLocation()); Use(HaulSpot, TEXT("hauls it in")); AutoWait = 0.4f; }
		break;
	case 41: AutoLook(Who, Here(0.5 * (NearAnchor + FarAnchor()))); AutoShot(TEXT("as tight as that")); AutoNext(0.5f); break;
	case 42: Do(BagSpot, !Riders.IsEmpty() || Tried > 0, TEXT("a bag goes first"), 4.6f); break;
	case 43: AutoLook(Who, Here(OnLine(0.5 * TheLine().Span, Bag27))); AutoShot(TEXT("the bag in the middle")); AutoNext(0.5f); break;
	case 44: if (Until(Tried > 0, 30.f)) { AutoNext(7.f); } break;
	case 45: Do(OnSpot, bOnLine, TEXT("clips on"), 0.5f); break;
	case 46:
		if (bFalls) { AutoShot(TEXT("into the river")); AutoNext(1.f); break; }
		if (AutoPlace == 0 && Over.GetAlong() > 5.6) { AutoLook(Who, Here(FarAnchor() + FVector(4.0, 0.0, -1.6))); AutoPlace = 1; AutoWait = 0.3f; break; }
		if (AutoPlace == 1) { AutoShot(TEXT("in the middle")); AutoPlace = 2; break; }
		if (AutoPlace == 0) { AutoLook(Who, Here(FarAnchor() - FVector(0.0, 0.0, 0.3))); }
		if (bOver || AutoClock > 90.f) { AutoNext(1.f); }
		break;
	case 47: if (bOver) { AutoNext(0.f); break; } if (Until(LastStep == EStep::Line && !bFalls, 20.f)) { AutoWrong = 0; AutoStage = 36; AutoNext(5.f); } break;
	case 48: AutoLook(Who, Here(FVector(-2.0, -2.0, 2.0))); AutoWait = 0.4f; ++AutoStage; AutoClock = 0.f; break;
	case 49: AutoShot(TEXT("over; this is where he was")); AutoWhistle(4); AutoNext(6.f); break;
	case 50: Do(TurnSpot, bTurned, TEXT("the bolt that turns"), 3.f); break;
	case 51: Do(BoltSpot, bBoltGood, TEXT("the bolt that holds"), 3.f); break;
	case 52: Do(ThreadSpot, bThread, TEXT("the hole through the rock"), 0.4f); break;
	case 53: AutoShot(TEXT("the hole through the rock")); AutoNext(3.f); break;
	case 54: Do(MoveSpot, bMoved, TEXT("the line, onto what holds"), 3.f); break;
	case 55: AutoWhistle(4); AutoLook(Who, Here(FVector(-4.6, 2.0, 2.0))); AutoNext(8.f); break;
	case 56: AutoShot(TEXT("a bag comes")); AutoNext(1.f); break;
	case 57: AutoLook(Who, Here(FVector(-4.4, 4.0, 2.0))); if (Until(BagsOver >= 2, 40.f)) { AutoNext(6.f); } break;
	case 58: if (Priya != nullptr) { AutoLook(Who, Priya->GetActorLocation()); } AutoShot(TEXT("she comes")); AutoNext(1.f); break;
	case 59: if (Until(LastStep >= EStep::Camp, 40.f)) { AutoNext(3.f); } break;
	case 60: if (Along({FVector(0.5, 11.5, 1.4), FVector(3.3, 11.8, 1.4), FVector(4.25, 12.4, 1.6), FVector(5.0, 13.9, 3.0), FVector(5.45, 15.2, 4.4), FVector(7.4, 15.9, 6.0)})) { AutoNext(1.f); } break;
	case 61: AutoLook(Who, Here(FVector(12.0, 17.0, 6.6))); AutoWait = 0.4f; ++AutoStage; AutoClock = 0.f; break;
	case 62: AutoShot(TEXT("round the corner")); AutoNext(12.f); break;
	case 63: Do(Camping(0), Camp >= 1, TEXT("the ground sheet"), 1.f); break;
	case 64: Do(Camping(1), Camp >= 2, TEXT("the stove"), 1.f); break;
	case 65: Do(Camping(2), Camp >= 3, TEXT("the washing line"), 1.f); break;
	case 66: Do(Camping(3), Camp >= 4, TEXT("the lantern"), 1.f); break;
	case 67: AutoLook(Who, Here(HerCampPlace + FVector(0.0, 0.0, 0.8))); AutoShot(TEXT("camp three")); AutoNext(4.f); break;
	case 68: Do(ReadSpot, bRead, TEXT("reads the staff"), 0.5f); break;
	case 69: AutoShot(TEXT("nought point five five")); AutoNext(1.f); break;
	case 70: if (Until(LastStep >= EStep::Lights, 60.f)) { AutoNext(3.f); } break;
	case 71: if (WalkTo(Here(Window), 50.0, 20.f)) { AutoNext(1.f); } break;
	case 72:
		if (AutoPlace >= 12 || Numbers.Num() <= TagsOnTheWay) { AutoNext(0.3f); break; }
		AutoLook(Who, Tag(TagsOnTheWay + 1 + (AutoPlace * (Numbers.Num() - TagsOnTheWay)) / 12));
		if (AutoPlace == 2 || AutoPlace == 7) { AutoShot(TEXT("the wall over the river")); }
		++AutoPlace;
		AutoWait = 1.1f;
		break;
	case 73: UE_LOG(LogTemp, Display, TEXT("[TD m27] auto: %d dots have lit up"), Dots->GetLit()); AutoShot(TEXT("one person did all this")); AutoNext(1.f); break;
	case 74: if (Until(LastStep >= EStep::Done, 90.f)) { AutoNext(1.f); } break;
	case 75: UE_LOG(LogTemp, Display, TEXT("[TD m27] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A27::StepName(LastStep)), AutoShots); AutoNext(5.f); break;
	case 76:
		if (bQuits) { if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ConsoleCommand(TEXT("quit")); } }
		bAuto = false;
		break;
	default: bAuto = false; break;
	}
}
