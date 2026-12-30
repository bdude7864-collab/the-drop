// THE DROP - mission 3.5 in its level. See TDMissionRing.h.
#include "Mission/TDMissionRing.h"

#include "Body/TDColdComponent.h"
#include "Body/TDHandsComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Light.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Mission/TDCallOutComponent.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Rope/TDRiggingComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Rope/TDRopeRay.h"
#include "Rope/TDRopeVisual.h"
#include "TDCharacter.h"

namespace
{
	namespace A35 = TD::Mission::Ring35;

	FAutoConsoleCommandWithWorldAndArgs CommandM35(TEXT("TD_M35"), TEXT("Mission 3.5: TD_M35 step | goto <step> | auto [quit] [flake] [ledge]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionRing> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m35] no mission 3.5 in this level"));
		}));

	constexpr float LitEV35 = -1.2f, FliesS35 = 9.f, HisKn35 = 0.92f;
	const FVector Hovers35(-3.6, 1.5, 2.3), Hand35(-2.55, 0.0, 1.15);
	constexpr double FlakeLies35 = -1.35;                            // x of it on the floor
}

ATDMissionRing::ATDMissionRing()
{
	Number = TEXT("3.5");
	Short = TEXT("m35");
	Id = TEXT("M35");
	Sounds = TEXT("Cathedral");
}

void ATDMissionRing::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

void ATDMissionRing::BeginPlay()
{
	Super::BeginPlay();
	TArray<ATDMissionSpot*> Mine = {PullSpot.Get(), PhotoSpot.Get(), DrillSpot.Get(), BoxSpot.Get()};
	for (const TArray<TObjectPtr<ATDMissionSpot>>* Some : {&SendSpots, &LineSpots}) { for (ATDMissionSpot* S : *Some) { Mine.Add(S); } }
	OwnSpots(Mine);
	if (PullSpot != nullptr) { PullSpot->bHoldsOn = true; PullSpot->HoldSeconds = FMath::Max(PullSpot->HoldSeconds, 1.f); }     // without a time it would be over at once
	Shown(CoreHole, false);
	if (CoreRod != nullptr) { CoreHome = CoreRod->GetActorTransform(); }
	Shown(CoreRod, false);
	Cord = TDRopeVisual::Make(this, TEXT("Cord35"));
	Rope = TDRopeVisual::Make(this, TEXT("Rope35"));
	if (Flake != nullptr) { FlakeHome = Flake->GetActorTransform(); }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.5: Priya %s, Lena %s, drone %s, flake %s, eye %s, %d ways for the cord, %d lines, %d holds"), *GetNameSafe(Priya), *GetNameSafe(Lena), *GetNameSafe(Drone), *GetNameSafe(Flake), *GetNameSafe(Eye), SendSpots.Num(),
		LineSpots.Num(), HoldAt.Num());
}

void ATDMissionRing::Bound(ATDCharacter* Who)
{
	Logic = A35::Mission();
	if (Who->HeadLamp != nullptr)
	{
		Who->HeadLamp->SetMode(TD::Gear::LampMode::White);
		Who->HeadLamp->SetDarkestExposure(LitEV35);
	}
	if (Who->Cold != nullptr) { Who->Cold->AirC = 10.8f; Who->Cold->WindKmh = 0.f; }
	if (Who->Rope != nullptr) { Who->Rope->RopeLengthCm = 5200.f; }
	Underfoot(Who, 6);
	LeavesPrints(Who, 0.0);
	// last night's: from the rope to the camp, and round it
	const FVector Foot35(-80.3, 5.1, 0.0);
	for (const FVector2D& To : {FVector2D(-75.6, 2.2), FVector2D(-73.0, -1.8), FVector2D(-72.0, 1.9)}) { Walked(Foot35 + FVector(FMath::FRandRange(-0.4, 0.4), FMath::FRandRange(-0.4, 0.4), 0.0), FVector(To.X, To.Y, 0.0)); }
	Walked(FVector(-75.6, 2.2, 0.0), FVector(-71.4, -2.0, 0.0));
}

void ATDMissionRing::Toast(const FString& Text, float Seconds)
{
	const ATDCharacter* Who = BoundTo.Get();
	if (Who != nullptr && Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(Text), Seconds); }
}

// ------------------------------------------------------------------ what he uses
void ATDMissionRing::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	const FVector Where = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.5 used: %s"), *Spot->SpotId.ToString());
	if (const int32 I = SendSpots.IndexOfByKey(Spot); I != INDEX_NONE)
	{
		if (Pilot.Send(static_cast<TD::Cord::Hold>(I + 1), FliesS35)) { Target = I; FlyFor = 0.f; }
	}
	else if (const int32 L = LineSpots.IndexOfByKey(Spot); L != INDEX_NONE) { ReadsLine(L, Who); }
	else if (Spot == PhotoSpot) { bPhoto = true; UsedUp(Spot); Sound(TEXT("LowBank/Shutter"), Who->GetPawnViewLocation(), 0.8f); }
	else if (Spot == DrillSpot)
	{
		bCore = true;
		UsedUp(Spot);
		Shown(CoreHole, true);
		Sound(TEXT("Shaft/BoltIn"), Where, 0.6f);
		Toast(TEXT("A core, 110 millimetres"), 4.f);
		CoreFor = 0.f;
		CoreZ = Him.Z;
	}
	else if (Spot == BoxSpot) { bBoxed = true; CoreFor = -1.f; UsedUp(Spot); PutsCore(Who); Shown(CoreRod, true); Sound(TEXT("Clip"), Where, 0.7f); }
}

// He draws it out of the tube and holds it before his lamp, for as long as he speaks of it: eleven centimetres, striped all the way through.
void ATDMissionRing::TickCore(float DeltaSeconds, ATDCharacter* Who)
{
	constexpr float Comes = 0.45f, Shows = 9.0f, Moves = 0.7f;
	if (CoreFor < 0.f || CoreRod == nullptr || Who->Hands == nullptr) { return; }
	CoreFor += DeltaSeconds;
	if (CoreFor < Comes) { return; }
	const bool bRigs = Who->Rigging != nullptr && Who->Rigging->IsRigging();
	if (CoreFor < Shows && (bRigs || FMath::Abs(Him.Z - CoreZ) > 0.5)) { CoreFor = Shows; }               // he needs that hand
	if (CoreFor > Shows + Moves)
	{
		CoreFor = -1.f;
		PutsCore(Who);
		Shown(CoreRod, false);
		return;
	}
	const double Up = FMath::SmoothStep(0.f, 1.f, (CoreFor - Comes) / Moves) * (1.f - FMath::SmoothStep(0.f, 1.f, (CoreFor - Shows) / Moves));
	const FQuat Lies = FQuat(FVector::ForwardVector, FMath::DegreesToRadians(24.0)) * FQuat(FVector::RightVector, FMath::DegreesToRadians(-90.0 - 8.0));      // its length upright, leaning a little to the right
	const FVector Out = Lies.GetAxisX(), Fist = FMath::Lerp(FVector(27.0, -12.0, -44.0), FVector(35.0, -6.5, -10.5), Up);
	UTDHandsComponent::FTask& Mine = Who->Hands->Tasks[0];
	Mine = UTDHandsComponent::FTask();
	Mine.bOn = Mine.bInView = Mine.bThick = true;
	Mine.At = Fist;
	Mine.Along = Out;
	Shown(CoreRod, true);
	Who->Hands->Takes(CoreRod);
	FVector Has = Fist;
	Who->Hands->GetPinch(true, Has);
	const UStaticMeshComponent* Body = CoreRod->FindComponentByClass<UStaticMeshComponent>();
	const FVector Middle = Body != nullptr && Body->GetStaticMesh() != nullptr ? Body->GetStaticMesh()->GetBoundingBox().GetCenter() : FVector::ZeroVector;
	const FQuat Turns = Lies * FQuat(FVector::UpVector, UE_DOUBLE_PI) * FQuat(FVector::ForwardVector, 0.55 * FMath::Sin(0.9 * CoreFor));      // the end that broke off in the rock is up: that is the striped one
	CoreRod->GetRootComponent()->SetRelativeLocationAndRotation(Has + Out * 2.8 - Turns.RotateVector(Middle), Turns);
}

// Out of his hand, to where it lies in the box in the end.
void ATDMissionRing::PutsCore(ATDCharacter* Who)
{
	if (CoreRod == nullptr) { return; }
	if (Who != nullptr && Who->Hands != nullptr) { Who->Hands->LetsGo(CoreRod); Who->Hands->Tasks[0] = UTDHandsComponent::FTask(); }
	CoreRod->SetActorTransform(CoreHome, false, nullptr, ETeleportType::TeleportPhysics);
}

// The tape: hooked on one line, read at the next, and the hook comes along.
void ATDMissionRing::ReadsLine(int32 Line, const ATDCharacter* Who)
{
	const double At = LineAt.IsValidIndex(Line) ? LineAt[Line] + FMath::FRandRange(-0.006f, 0.006f) : 0.0;
	if (!Tape.IsHooked())
	{
		Tape.Hook(At);
		Toast(TEXT("The tape hangs on this line"), 3.f);
		BringsTape(At, false, Who);
		Sound(TEXT("Clip"), Here(FVector(-0.1, 0.1, At)), 0.6f);
		return;
	}
	const double Before = Tape.Mean();
	const TD::Rings::TapeSays Answer = Tape.Read(At);
	if (Answer == TD::Rings::TapeSays::TooShort) { Toast(TEXT("That is the same line"), 3.f); return; }
	++Reads;
	Toast(FString::Printf(TEXT("%.2f metres"), Tape.Last()), 4.f);
	Sound(TEXT("Clip"), Here(FVector(-0.1, 0.1, At)), 0.5f);
	bLoose = Tape.Last() > 4.0 || (Before > 0.0 && FMath::Abs(Tape.Last() - Before) > 0.3);
	if (bLoose)
	{
		// what does not fit is not kept; from this line he goes on
		TD::Rings::Tape Fresh;
		Fresh.Hook(At);
		Tape = Fresh;
	}
	bGood = Tape.Judge(A35::ReadsWanted) == TD::Rings::Series::Good;
	BringsTape(At, bGood, Who);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.5: %.2f m from line to line, %d that count, their mean %.2f%s: %.0f hours"), bLoose ? 0.0 : Tape.Last(), Tape.Count(), Tape.Mean(), bLoose ? TEXT(", one does not fit") : TEXT(""), TD::Rings::HoursBetween(Tape.Mean(), 1.2));
}

namespace Tape35
{
	constexpr float Up = 0.45f, Reads = 1.9f, Runs = 0.35f, Down = 0.55f;       // s: his hand goes up with it, he reads, the hook comes along, his hand goes down
	constexpr double Shows = 4.6, Half = 3.1, High = 2.7, Long = 315.0;                       // cm: how far the case stands out of his fist by the thumb, where he reads; from its mouth to its middle, along the blade and out from it; what there is of the blade

	UStaticMeshComponent* Piece(AActor* Owner, const TCHAR* Name)
	{
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Props/Crypt31/%s.%s"), Name, Name), nullptr, LOAD_NoWarn);
		if (Mesh == nullptr) { return nullptr; }
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner);
		C->SetStaticMesh(Mesh);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetupAttachment(Owner->GetRootComponent());
		C->RegisterComponent();
		return C;
	}
}

// The tape comes to a line. There it is read, then its hook comes along to this line; the last time it runs in altogether.
void ATDMissionRing::BringsTape(double At, bool bLast, const ATDCharacter* Who)
{
	if (TapeBlade == nullptr || TapeCase == nullptr)
	{
		TapeBlade = Tape35::Piece(this, TEXT("SM_Crypt31_TapeBlade"));
		TapeCase = Tape35::Piece(this, TEXT("SM_Crypt31_TapeCase"));
	}
	FHitResult Hit;
	const FVector Wall = Here(FVector(-0.1, 0.12, At)), Off = (Here(FVector(-1.0, 0.0, 0.0)) - Here(FVector::ZeroVector)).GetSafeNormal();
	const bool bRock = TDRopeRay::Meets(GetWorld(), Hit, Here(FVector(-1.4, 0.12, At)), Here(FVector(0.8, 0.12, At)), FCollisionQueryParams(SCENE_QUERY_STAT(TDTape), true, Who));
	TapeNext = (bRock ? Hit.ImpactPoint : Wall) + Off * 0.9;
	if (!bTapeOut)
	{
		TapeHook = TapeNext;
		TapeTurn = FRotationMatrix::MakeFromXZ(FVector::UpVector, Off).ToQuat();
	}
	bTapeOut = true;
	bTapeLast = bLast;
	TapeFor = 0.f;
	TapeZ = Him.Z;
}

void ATDMissionRing::TickTape(float DeltaSeconds, ATDCharacter* Who)
{
	namespace T = Tape35;
	if (TapeBlade == nullptr || TapeCase == nullptr || Who->Hands == nullptr) { return; }
	if (LastStep != EStep::Up && TapeFor < 0.f) { bTapeOut = false; }
	TapeBlade->SetVisibility(bTapeOut);
	TapeCase->SetVisibility(bTapeOut);
	if (!bTapeOut) { return; }
	const FVector Off = (Here(FVector(-1.0, 0.0, 0.0)) - Here(FVector::ZeroVector)).GetSafeNormal(), Eyes = Who->GetPawnViewLocation();
	const FRotator Faces(0.0, Who->GetControlRotation().Yaw, 0.0);
	UTDHandsComponent::FTask& Mine = Who->Hands->Tasks[1];
	FVector Middle = Eyes + Faces.RotateVector(FVector(20.0, 21.0, -66.0)), Hook = TapeHook;              // at his belt
	if (TapeFor >= 0.f)
	{
		TapeFor += DeltaSeconds;
		const bool bRigs = Who->Rigging != nullptr && Who->Rigging->IsRigging();
		if (TapeFor < T::Up + T::Reads && (bRigs || FMath::Abs(Him.Z - TapeZ) > 0.3)) { TapeFor = T::Up + T::Reads; }            // he climbs on, or changes over, and needs that hand
		const double Lifted = FMath::SmoothStep(0.f, T::Up, TapeFor) * (1.f - FMath::SmoothStep(T::Up + T::Reads + T::Runs, T::Up + T::Reads + T::Runs + T::Down, TapeFor));
		const FVector Goal = TapeNext + FVector::UpVector * T::Half + Off * T::High;
		Middle = FMath::Lerp(Eyes + Faces.RotateVector(FVector(24.0, 22.0, -54.0)), Goal, Lifted);
		Mine = UTDHandsComponent::FTask();
		Mine.bOn = Mine.bThick = true;
		const FVector Grip = Faces.RotateVector(FVector(0.0, T::Shows, 0.8));
		Mine.At = Middle + Grip;
		Mine.Along = Faces.RotateVector(FVector(0.0, -1.0, 0.0));
		FVector Fist = Mine.At;
		Who->Hands->GetFist(false, Fist);
		Middle = Fist - Grip;
		const double Along = FMath::SmoothStep(T::Up + T::Reads, T::Up + T::Reads + T::Runs, TapeFor);
		const FVector Mouth = Middle - TapeTurn.GetAxisX() * T::Half - TapeTurn.GetAxisZ() * T::High;
		Hook = FMath::Lerp(TapeHook, bTapeLast ? Mouth - TapeTurn.GetAxisX() * 1.2 : TapeNext, Along);
		if (TapeFor > T::Up + T::Reads + T::Runs + T::Down)
		{
			TapeFor = -1.f;
			TapeHook = TapeNext;
			Mine = UTDHandsComponent::FTask();
			if (bTapeLast) { bTapeOut = false; }
		}
	}
	const FVector Mouth = Middle - TapeTurn.GetAxisX() * T::Half - TapeTurn.GetAxisZ() * T::High;
	const double Out = FVector::Distance(Hook, Mouth);
	const FVector Way = Out > 3.0 ? (Mouth - Hook) / Out : TapeTurn.GetAxisX();
	const FQuat Wants = FRotationMatrix::MakeFromXZ(Way, Off).ToQuat();
	TapeTurn = FMath::QInterpConstantTo(TapeTurn, Wants, DeltaSeconds, 9.f);
	TapeCase->SetWorldLocationAndRotation(Middle - TapeTurn.GetAxisX() * T::Half - TapeTurn.GetAxisZ() * T::High, TapeTurn);
	TapeBlade->SetWorldTransform(FTransform(Wants, Hook, FVector(FMath::Max(1.0, Out / T::Long), 1.0, 1.0)));
	TapeBlade->SetCustomPrimitiveDataFloat(0, static_cast<float>(FMath::Min(Out, T::Long) * 0.01));
}

void ATDMissionRing::OpenSpots(const ATDCharacter* Who)
{
	using C = TD::Cord::CordState;
	const bool bOn = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const bool bMaySend = LastStep == EStep::Line && !bRope && !IsSpoken(Who) && (Pilot.GetState() == C::Bag || Pilot.GetState() == C::Slid || Pilot.GetState() == C::Lies);
	for (int32 I = 0; I < SendSpots.Num(); ++I) { Open(SendSpots[I], bMaySend && !Pilot.IsGone(static_cast<TD::Cord::Hold>(I + 1)) && !(Pilot.GetState() == C::Lies && Target == I)); }
	Open(PullSpot, LastStep == EStep::Line && !bRope && (Pilot.GetState() == C::Lies || Pilot.GetState() == C::Creaks));
	LineNear = -1;
	for (int32 I = 0; I < LineSpots.Num(); ++I)
	{
		const bool bThere = LineAt.IsValidIndex(I) && FMath::Abs(EyeZ - 0.15 - LineAt[I]) < 0.55 && FMath::Abs(Him.Y) < 1.6 && Him.X > -2.2;
		if (bThere) { LineNear = I; }
		Open(LineSpots[I], LastStep == EStep::Up && !bGood && bThere && bOn);
	}
	const bool bAtRing = bOn && EyeZ > A35::RingLow - 0.4 && EyeZ < A35::RingHigh + 0.6;
	Open(PhotoSpot, LastStep == EStep::Ring && bAtRing && !bPhoto && !IsSpoken(Who));
	Open(DrillSpot, LastStep == EStep::Ring && bAtRing && bPhoto && !bCore && !IsSpoken(Who));
	Open(BoxSpot, LastStep == EStep::Down && bCore && !bBoxed && !bOn && Him.Z < 0.6);
}

// ------------------------------------------------------------------ the drone and its cord
void ATDMissionRing::TickDrone(float DeltaSeconds)
{
	if (Drone == nullptr || DroneLamp == nullptr) { return; }
	const double T = GetWorld()->GetTimeSeconds();
	const bool bThere = LastStep == EStep::Line && !bRope;
	if (Drone->IsHidden() == bThere) { Shown(Drone, bThere); }
	DroneLamp->GetLightComponent()->SetVisibility(bThere);
	Loop(TEXT("Hum"), Drone->GetActorLocation(), bThere ? 0.55f : 0.f);
	if (!bThere) { return; }
	FVector At = Hovers35;
	if (Pilot.GetState() == TD::Cord::CordState::Flies && HoldAt.IsValidIndex(Target))
	{
		FlyFor += DeltaSeconds;
		// up in front of the rib, over it from behind, and down again with the end of the cord
		const double K = FMath::Clamp(FlyFor / FliesS35, 0.f, 1.f);
		const FVector Top = HoldAt[Target] + FVector(-0.7, 0.0, 0.8), Past = HoldAt[Target] + FVector(-0.15, 0.55, 0.45);
		At = K < 0.55 ? FMath::Lerp(Hovers35, Top, FMath::SmoothStep(0.0, 0.55, K)) : K < 0.72 ? FMath::Lerp(Top, Past, FMath::SmoothStep(0.55, 0.72, K)) : FMath::Lerp(Past, Hovers35, FMath::SmoothStep(0.72, 1.0, K));
	}
	const FVector Hover(0.05 * FMath::Sin(1.1 * T), 0.06 * FMath::Sin(0.8 * T + 1.0), 0.04 * FMath::Sin(1.7 * T));
	const FVector Looks = (Target >= 0 && HoldAt.IsValidIndex(Target) ? HoldAt[Target] : FVector(0.0, 0.0, 21.0)) - At;
	Drone->SetActorLocationAndRotation(Here(At + Hover), FRotator(3.0 * FMath::Sin(0.9 * T), GetActorRotation().Yaw + 6.0 * FMath::Sin(0.4 * T), 3.0 * FMath::Sin(1.3 * T)));
	TArray<AActor*> Rotors;
	Drone->GetAttachedActors(Rotors);
	for (int32 I = 0; I < Rotors.Num(); ++I) { Rotors[I]->AddActorLocalRotation(FRotator(0.0, (I % 2 == 0 ? 1.0 : -1.0) * (7900.0 + 170.0 * I) * DeltaSeconds, 0.0)); }
	DroneLamp->SetActorLocationAndRotation(Here(At + Hover + Looks.GetSafeNormal() * 0.3), GetActorTransform().TransformVectorNoScale(Looks.GetSafeNormal()).Rotation());
}

void ATDMissionRing::TickCord(float DeltaSeconds, ATDCharacter* Who)
{
	using C = TD::Cord::CordState;
	const bool bHolds = PullSpot != nullptr && Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract() && Who->Interaction->GetFocus() == PullSpot;
	Held = FMath::FInterpTo(Held, bHolds ? HisKn35 : 0.f, DeltaSeconds, 3.5f);
	Pilot.Tick(DeltaSeconds, Held > 0.8f * HisKn35 ? HisKn35 : Held);
	const C Now = Pilot.GetState();
	if (Now != LastCord)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.5: the cord: %s, over %d, %d wrong"), Now == C::Flies ? TEXT("flies") : Now == C::Lies ? TEXT("lies there") : Now == C::Creaks ? TEXT("something moves") : Now == C::Falls ? TEXT("it comes down") :
			Now == C::Slid ? TEXT("off again") : Now == C::Holds ? TEXT("holds him") : TEXT("in the bag"), Target, Pilot.GetWrong());
		if (Now == C::Creaks) { Sound(TEXT("Shaft/StoneGo"), HoldAt.IsValidIndex(Target) ? Here(HoldAt[Target]) : GetActorLocation(), 0.8f); }
		if (Now == C::Lies && LastCord == C::Flies) { Sound(TEXT("Knot"), Here(Hand35), 0.4f); }
		if (Now == C::Slid && Pilot.GetOver() == TD::Cord::Hold::Ledge) { Sound(TEXT("Knot"), Here(Hand35), 0.8f); }
		LastCord = Now;
	}
	// the flake: two seconds, and then it lies where it lies
	if (Flake != nullptr && Pilot.IsGone(TD::Cord::Hold::Flake))
	{
		const double S = Now == C::Falls ? Pilot.GetFallen() : 9.0;
		const FVector From = Local(FlakeHome.GetLocation());
		const double Z = FMath::Max(0.22, From.Z - 4.905 * S * S);
		const bool bLies = Z <= 0.23;
		const double K = FMath::Clamp(S / 2.05, 0.0, 1.0);
		const FVector At(FMath::Lerp(From.X, FlakeLies35, K), From.Y - 0.35 * K, Z);
		const FQuat Turn = bLies ? FRotator(86.0, 24.0, 8.0).Quaternion() : FRotator(150.0 * K, 24.0 * K, 60.0 * K).Quaternion() * FlakeHome.GetRotation();
		if (bLies && Shakes <= 0.f && Now == C::Falls) { Shakes = 1.f; Sound(TEXT("Shaft/BeamLands"), Here(At), 1.f, 0.8f); Sound(TEXT("Shaft/Stone"), Here(At), 1.f, 0.7f); }
		Flake->SetActorLocationAndRotation(Here(At), bLies ? GetActorQuat() * Turn : Turn);
	}
	if (Shakes > 0.f)
	{
		Shakes = FMath::Max(0.f, Shakes - DeltaSeconds / 1.3f);
		if (AController* Mine = Who->GetController())
		{
			const double T = GetWorld()->GetTimeSeconds();
			Mine->SetControlRotation(Mine->GetControlRotation() + FRotator(0.9 * Shakes * Shakes * FMath::Sin(47.0 * T), 0.6 * Shakes * Shakes * FMath::Sin(39.0 * T), 0.0));
		}
	}
	// the cord itself: from the drone, or from its hold, down to his hand
	TArray<FTransform> Pieces;
	const bool bCord = LastStep == EStep::Line && !bRope;
	if (bCord && Now == C::Flies && Drone != nullptr) { TDRopeVisual::AddRope({Drone->GetActorLocation() - FVector(0.0, 0.0, 6.0), Here(Hand35 + FVector(0.0, 0.0, -0.75))}, 0.35, Pieces); }
	else if (bCord && (Now == C::Lies || Now == C::Creaks || Now == C::Holds) && HoldAt.IsValidIndex(Target))
	{
		const FVector Top = HoldAt[Target], Pull = Hand35 + FVector(-0.22 * Held, 0.0, -0.12 * Held);
		TDRopeVisual::AddRope({Here(FVector(Top.X - 0.35, Top.Y + 0.22, 0.05)), Here(Top + FVector(0.0, 0.10, 0.0)), Here(Top + FVector(0.0, -0.10, 0.0)), Here(Pull)}, 0.35, Pieces);
	}
	else if (bCord && (Now == C::Slid || Now == C::Falls))
	{
		// it lies in loops at the foot, close on whatever ground there is
		FCollisionQueryParams Not(SCENE_QUERY_STAT(TDCord35), true, Who);
		for (int32 I = Loops.Num(); I < 460; ++I)
		{
			// no two loops alike: each falls a little beside the one before, some are drawn long
			const double A = 0.13 * I, Wide = 0.21 + 0.075 * FMath::Sin(0.37 * A + 1.0) + 0.045 * FMath::Sin(1.7 * A), Long = 0.19 + 0.09 * FMath::Sin(0.23 * A) + 0.04 * FMath::Sin(2.3 * A + 2.0);
			FVector At = Here(FVector(-1.95 + 0.17 * FMath::Sin(0.19 * A) + Wide * FMath::Cos(A), -0.25 + 0.15 * FMath::Sin(0.13 * A + 0.7) + Long * FMath::Sin(A), 0.02));
			FHitResult Ground;
			if (TDRopeRay::Meets(GetWorld(), Ground, At + FVector(0.0, 0.0, 40.0), At - FVector(0.0, 0.0, 60.0), Not)) { At.Z = Ground.ImpactPoint.Z; }
			Loops.Add(At + FVector(0.0, 0.0, 0.45 + 0.30 * FMath::Sin(0.9 * A)));
		}
		TDRopeVisual::AddRope(Loops, 0.35, Pieces);
	}
	else { Loops.Reset(); }
	TDRopeVisual::Show(Cord, Pieces);
}

void ATDMissionRing::HangRope(bool bShows)
{
	TArray<FTransform> Pieces;
	if (bShows && Eye != nullptr)
	{
		const FVector Top = Local(Eye->GetActorLocation());
		TDRopeVisual::AddRope({Here(Top), Here(FVector(Top.X, Top.Y, 0.30)), Here(FVector(Top.X - 0.12, Top.Y + 0.25, 0.03)), Here(FVector(Top.X - 0.45, Top.Y + 0.10, 0.03)), Here(FVector(Top.X - 0.30, Top.Y - 0.35, 0.03))}, 1.0, Pieces);
	}
	TDRopeVisual::Show(Rope, Pieces);
}

// ------------------------------------------------------------------ every frame
void ATDMissionRing::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	EyeZ = static_cast<float>(Local(Who->GetPawnViewLocation()).Z);
	const bool bOn = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	TickDrone(DeltaSeconds);
	TickCord(DeltaSeconds, Who);
	OpenSpots(Who);
	if (bRope && bOn != bWasOnRope) { HangRope(!bOn); }
	if (!bOn && bWasOnRope && Him.Z < 1.0) { bFree = true; }
	if (bOn && !bWasOnRope) { bFree = false; }
	bWasOnRope = bOn;
	Loop(TEXT("Void"), Who->GetPawnViewLocation(), 0.42f);
	const bool bDrills = DrillSpot != nullptr && Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract() && Who->Interaction->GetFocus() == DrillSpot;
	if (DrillSpot != nullptr) { Loop(TEXT("Shaft/Drill"), DrillSpot->GetActorLocation(), bDrills ? 0.7f : 0.f, 1.12f); }
	DrillFor = bDrills ? DrillFor + DeltaSeconds : 0.f;
	if (bDrills && Who->Hands != nullptr) { Who->Hands->Drills(DrillSpot->GetActorLocation(), FVector::ZeroVector, FMath::Min(1.6f * DrillFor, 11.f), DrillSpot, true); }
	TickCore(DeltaSeconds, Who);
	TickTape(DeltaSeconds, Who);

	A35::Input In;
	In.Away = Him.Size2D();
	In.Over = Pilot.GetOver();
	In.Cord = Pilot.GetState();
	In.Wrong = Pilot.GetWrong();
	In.bOnRope = bOn;
	In.High = EyeZ;
	In.bAtLine = LineNear >= 0 && bOn && !(Tape.IsHooked() && LineAt.IsValidIndex(LineNear) && FMath::Abs(Tape.GetFrom() - LineAt[LineNear]) < 0.5);
	In.bHooked = Tape.IsHooked();
	In.Reads = Reads;
	In.bLoose = bLoose;
	In.bGood = bGood;
	In.bPhoto = bPhoto;
	In.bCore = bCore;
	In.bFree = bFree && !bOn;
	In.bBoxed = bBoxed;
	In.bBusy = IsBusy(Who) || bDrills;
	In.bSpoken = IsSpoken(Who);
	for (const A35::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.5 step: %s; %s"), UTF8_TO_TCHAR(A35::StepName(LastStep)), *Tells());
	}
	// they have come across behind him
	if (!bGathered && LastStep >= EStep::Walk && In.Away < 40.0)
	{
		bGathered = true;
		Stands(Priya, FVector(-7.2, -2.6, 0.0), 12.0);
		Stands(Lena, FVector(-6.4, 3.1, 0.0), -20.0);
		Walked(FVector(-72.0, -1.4, 0.0), FVector(-7.2, -2.6, 0.0));
		Walked(FVector(-72.0, 2.2, 0.0), FVector(-6.4, 3.1, 0.0));
	}
}

void ATDMissionRing::Act(const A35::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A35::CueKind::Say:
	case A35::CueKind::Hers: Says(Who, Text, false); break;
	case A35::CueKind::Radio: Says(Who, Text, true); break;
	case A35::CueKind::Prompt: Prompts(Who, Text, UTF8_TO_TCHAR(Cue.PadText.c_str())); break;
	case A35::CueKind::RopeUp:
		bRope = true;
		if (Eye != nullptr) { Eye->Tags.AddUnique(TEXT("TD_Anchor")); }
		Sound(TEXT("Knot"), Here(Hand35), 0.8f);
		HangRope(!bWasOnRope);
		break;
	case A35::CueKind::Echo:
		// what he shouted out of the window: the same voice, from the same wall, and nobody has opened his mouth
		Sound(TEXT("Echo"), Here(FarWall), 0.8f, 0.97f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.5: somebody calls"));
		break;
	case A35::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.5 done"));
		Ends(Who, TEXT("BATHTUB RING\nELEVEN HUNDRED YEARS AT ONE HEIGHT. THEN A LINE EVERY FOUR HUNDRED HOURS"));
		break;
	}
}

// ------------------------------------------------------------------ TD_M35
FString ATDMissionRing::Tells() const
{
	return FString::Printf(TEXT("step %s, he at %s, eyes at %.2f, cord %d over %d (%d wrong, proof %.2f), line %d, %d reads, mean %.2f, picture %d, core %d, box %d, rope %d, free %d"), UTF8_TO_TCHAR(A35::StepName(Logic.GetStep())), *Him.ToCompactString(), EyeZ,
		static_cast<int32>(Pilot.GetState()), Target, Pilot.GetWrong(), Pilot.GetProof(), LineNear, Reads, Tape.Mean(), bPhoto, bCore, bBoxed, bRope, bFree);
}

bool ATDMissionRing::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep To = A35::StepFromName(TCHAR_TO_UTF8(*Name));
	if (To == EStep::Done) { return false; }
	if (To > EStep::Up) { bGood = true; Reads = 3; Tape.Hook(9.84); }
	if (To > EStep::Ring) { bPhoto = bCore = true; Shown(CoreHole, true); }
	Goes(Who, To <= EStep::Walk ? CampAt : FVector(-3.0, 0.4, 0.0), FVector(0.0, 0.0, To <= EStep::Walk ? 6.0 : 3.0));
	for (const A35::Cue& C : Logic.GoTo(To)) { Act(C, Who); }
	if ((To == EStep::Ring || To == EStep::Call || To == EStep::Down) && Who->Rope != nullptr && Eye != nullptr)
	{
		const FVector Top = Local(Eye->GetActorLocation());
		const double Down = Top.Z - 17.6;
		Goes(Who, FVector(Top.X - 0.15, Top.Y, 17.6), FVector(3.0, Top.Y, 19.0));
		Who->Rope->ClipIn(Eye->GetActorLocation(), static_cast<float>(100.0 * (Down - 1.0)));
		Who->Rope->SetOnAscenders(true);
	}
	LastStep = Logic.GetStep();
	return true;
}

int32 ATDMissionRing::AutoFrom(const TArray<FString>& Words)
{
	(void)Words;
	static const int32 From35[] = {0, 4, 10, 30, 50, 60, 66, 99};
	return From35[static_cast<int32>(Logic.GetStep())];
}

void ATDMissionRing::TickAuto(float /*DeltaSeconds*/, ATDCharacter* Who)
{
	if (AutoWait > 0.f) { return; }
	using C = TD::Cord::CordState;
	ATDRopeTestHarness* H = Harness();
	const auto Script = [H](const TCHAR* Mode, float Seconds) { if (H != nullptr) { H->ScriptRope(Mode, Seconds); } };
	const auto Up = [this, &Script](double Eyes, float Longest)
	{
		if (EyeZ >= Eyes || AutoClock > Longest) { if (EyeZ < Eyes) { UE_LOG(LogTemp, Display, TEXT("[TD m35] auto: NOT up to %.1f m, %s"), Eyes, *Tells()); } return true; }
		Script(TEXT("up"), Eyes - EyeZ > 0.8 ? 0.9f : 0.25f);
		AutoWait = Eyes - EyeZ > 0.8 ? 0.7f : 0.45f;
		return false;
	};
	// over the flake first, then the ledge, then the hole: everything there is to go wrong
	const auto Sends = [this, Who](int32 I, const TCHAR* What) { AutoDo(Who, SendSpots.IsValidIndex(I) ? SendSpots[I].Get() : nullptr, Target == I && Pilot.GetState() != C::Bag, What, 4.5f); };
	const auto Pulls = [this, Who](const TCHAR* What)
	{
		if (PullSpot == nullptr || AutoClock > 60.f) { UE_LOG(LogTemp, Display, TEXT("[TD m35] auto: NOT pulled: %s, %s"), What, *Tells()); return true; }
		if (Pilot.GetState() == C::Slid || Pilot.GetState() == C::Falls || Pilot.GetState() == C::Holds) { return true; }
		if (Who->Interaction->IsHoldingInteract()) { AutoWait = 0.1f; return false; }
		AutoLook(Who, PullSpot->GetActorLocation());
		if (AutoPlace++ % 2 == 0) { AutoWait = 0.5f; return false; }
		AutoUse(Who, PullSpot, What);
		AutoWait = 0.3f;
		return false;
	};
	switch (AutoStage)
	{
	case 0: AutoLook(Who, Here(CampAt + FVector(8.0, 0.0, 1.0))); AutoNext(3.f); break;
	case 1: AutoShot(TEXT("eleven hours")); AutoNext(1.f); break;
	case 2: if (AutoUntil(LastStep >= EStep::Walk, 90.f)) { AutoStage = 4; AutoClock = 0.f; } break;
	case 4: if (AutoWalk(Who, FVector(-44.0, 0.0, 0.0), 160.0, 90.f)) { AutoLook(Who, Here(CampAt)); AutoNext(1.f); } break;
	case 5: AutoShot(TEXT("only our own prints")); AutoNext(0.5f); break;
	case 6: if (AutoWalk(Who, FVector(-6.4, 0.2, 0.0), 80.0, 90.f)) { AutoLook(Who, Here(FVector(0.0, 0.0, 14.0))); AutoNext(1.f); } break;
	case 7: AutoShot(TEXT("the size of a gasometer")); AutoNext(1.f); break;
	case 8: if (AutoUntil(LastStep >= EStep::Line, 60.f)) { AutoStage = 10; AutoClock = 0.f; } break;
	case 10: if (AutoUntil(!IsSpoken(Who) && AutoClock > 3.f, 60.f) && AutoWalk(Who, FVector(-3.3, 0.0, 0.0), 40.0, 60.f)) { AutoNext(0.5f); } break;
	case 11: Sends(0, TEXT("over the flake")); break;
	case 12: AutoLook(Who, HoldAt.IsValidIndex(0) ? Here(HoldAt[0]) : GetActorLocation()); AutoNext(0.8f); break;
	case 13: AutoShot(TEXT("threading a needle with a helicopter")); AutoNext(1.f); break;
	case 14: if (AutoUntil(Pilot.GetState() == C::Lies && !IsSpoken(Who), 40.f)) { AutoNext(6.f); } break;
	case 15: if (Pulls(TEXT("the cord, over the flake"))) { AutoLook(Who, Here(FVector(-0.6, -1.7, 9.0))); AutoNext(0.9f); } break;
	case 16: AutoShot(TEXT("it's moving")); AutoNext(1.8f); break;
	case 17: AutoLook(Who, Flake != nullptr ? Flake->GetActorLocation() : GetActorLocation()); AutoNext(1.f); break;
	case 18: AutoShot(TEXT("the size of a fridge")); AutoNext(2.f); break;
	case 19: if (AutoUntil(!IsSpoken(Who) && AutoClock > 12.f, 60.f)) { Sends(1, TEXT("onto the ledge")); } break;
	case 20: if (AutoUntil(Pilot.GetState() == C::Lies && AutoClock > 8.f, 40.f)) { AutoNext(2.f); } break;
	case 21: if (Pulls(TEXT("the cord, off the ledge"))) { AutoNext(1.f); } break;
	case 22: AutoShot(TEXT("having a lie-down")); AutoNext(10.f); break;
	case 23: if (AutoUntil(!IsSpoken(Who), 40.f)) { Sends(2, TEXT("through the hole")); } break;
	case 24: if (AutoUntil(Pilot.GetState() == C::Lies && AutoClock > 8.f, 40.f)) { AutoLook(Who, HoldAt.IsValidIndex(2) ? Here(HoldAt[2]) : GetActorLocation()); AutoNext(1.f); } break;
	case 25: AutoShot(TEXT("on my gravestone")); AutoNext(1.f); break;
	case 26: if (Pulls(TEXT("the cord, through the hole"))) { AutoNext(2.f); } break;
	case 27: if (AutoUntil(LastStep >= EStep::Up, 60.f)) { AutoStage = 30; AutoClock = 0.f; } break;
	case 30: if (AutoWalk(Who, FVector(-1.05, 0.0, 0.0), 26.0, 20.f)) { AutoLook(Who, Here(FVector(1.0, 0.1, 1.6))); Script(TEXT("clip"), 0.f); AutoNext(1.5f); } break;
	case 31: if (Who->Rope == nullptr || !Who->Rope->IsClippedIn()) { UE_LOG(LogTemp, Display, TEXT("[TD m35] auto: NOT on the rope, %s"), *Tells()); } AutoNext(1.f); break;
	case 32: case 34: case 36: case 38:
	{
		const int32 L = (AutoStage - 32) / 2;
		if (Up(LineAt.IsValidIndex(L) ? LineAt[L] + 0.2 : 2.0, 60.f)) { if (LineSpots.IsValidIndex(L)) { AutoLook(Who, LineSpots[L]->GetActorLocation()); } AutoNext(L == 0 ? 14.f : 1.2f); }
		break;
	}
	case 33: case 35: case 37: case 39:
	{
		const int32 L = (AutoStage - 33) / 2;
		if (AutoPlace == 0 && AutoClock < 0.4f && L < 3) { AutoShot(L == 0 ? TEXT("as thick as my finger") : TEXT("there's another")); }
		AutoDo(Who, LineSpots.IsValidIndex(L) ? LineSpots[L].Get() : nullptr, L == 0 ? Tape.IsHooked() : Reads >= L, L == 0 ? TEXT("hooks the tape") : TEXT("reads the tape"), 2.f);
		break;
	}
	case 40: if (Up(18.9, 90.f)) { AutoLook(Who, PhotoSpot != nullptr ? PhotoSpot->GetActorLocation() : Here(FVector(0.0, 0.3, 19.0))); AutoNext(1.f); } break;
	case 41: AutoShot(TEXT("it's like icing")); AutoNext(1.f); break;
	case 42: if (AutoUntil(LastStep >= EStep::Ring, 60.f)) { AutoStage = 50; AutoClock = 0.f; } break;
	case 50: if (AutoUntil(!IsSpoken(Who) && AutoClock > 6.f, 40.f)) { AutoDo(Who, PhotoSpot, bPhoto, TEXT("a picture"), 5.f); } break;
	case 51: if (AutoUntil(!IsSpoken(Who) && AutoClock > 2.f, 40.f)) { AutoDo(Who, DrillSpot, bCore, TEXT("a core"), 1.f); } break;
	case 52: AutoShot(TEXT("stripes all the way through")); AutoNext(1.f); break;
	case 53: if (AutoUntil(LastStep >= EStep::Call, 90.f)) { AutoLook(Who, Here(FarWall)); AutoStage = 60; AutoClock = 0.f; } break;
	case 60: if (AutoUntil(AutoClock > 10.f, 20.f)) { AutoNext(0.2f); } break;
	case 61: AutoShot(TEXT("who called")); AutoNext(1.f); break;
	case 62: if (AutoUntil(LastStep >= EStep::Down, 90.f)) { AutoStage = 66; AutoClock = 0.f; } break;
	case 66:
		if (Him.Z < 0.25 || AutoClock > 120.f) { if (Him.Z >= 0.25) { UE_LOG(LogTemp, Display, TEXT("[TD m35] auto: NOT down, %s"), *Tells()); } AutoNext(1.f); break; }
		if (Who->Rigging != nullptr && Who->Rope != nullptr && Who->Rope->IsOnAscenders() && !Who->Rigging->IsRigging()) { (void)Who->Rigging->BeginChangeover(false); AutoWait = 0.5f; break; }
		if (Who->Rigging != nullptr && Who->Rigging->IsRigging()) { if (!Who->Rigging->IsStepRunning()) { (void)Who->Rigging->AdvanceStep(); } AutoWait = 0.4f; break; }
		Script(TEXT("down"), 0.6f);
		AutoWait = 0.45f;
		break;
	case 67:
		if (bFree || AutoClock > 40.f) { if (!bFree) { UE_LOG(LogTemp, Display, TEXT("[TD m35] auto: NOT off the rope, %s"), *Tells()); } AutoNext(0.5f); break; }
		if (Who->Rope != nullptr && Who->Rope->IsWeighted()) { Script(TEXT("down"), 0.4f); AutoWait = 0.3f; break; }
		Script(TEXT("out"), 0.f);
		AutoWait = 1.f;
		break;
	case 68: if (BoxSpot == nullptr || AutoWalk(Who, Local(BoxSpot->GetActorLocation()) * FVector(1.0, 1.0, 0.0) + FVector(0.9, 0.0, 0.0), 40.0, 20.f)) { AutoDo(Who, BoxSpot, bBoxed, TEXT("into the box"), 2.f); } break;
	case 69: AutoShot(TEXT("a piece of when it wasn't")); AutoNext(1.f); break;
	case 70: if (AutoUntil(HomeIn > 0.f, 60.f)) { AutoNext(8.f); } break;
	default: if (AutoStage < 99) { AutoStage = 99; AutoPlace = 0; } AutoEnds(Who, UTF8_TO_TCHAR(A35::StepName(LastStep))); break;
	}
}
