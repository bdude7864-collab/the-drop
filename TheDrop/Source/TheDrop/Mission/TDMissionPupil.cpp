// THE DROP - mission 5.1 in its level. See TDMissionPupil.h.
#include "Mission/TDMissionPupil.h"

#include "Animation/AnimSequence.h"
#include "Body/TDColdComponent.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDHeadMotionComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Cast/TDHumanComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Light.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Interaction/TDInteractionComponent.h"
#include "Materials/MaterialInterface.h"
#include "Mission/TDCallOutComponent.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeRay.h"
#include "Rope/TDRopeTestHarness.h"
#include "Rope/TDRopeVisual.h"
#include "TDCharacter.h"

namespace
{
	namespace A51 = TD::Mission::First51;
	namespace P51 = TD::Pupil;

	FAutoConsoleCommandWithWorldAndArgs CommandM51(TEXT("TD_M51"), TEXT("Mission 5.1: TD_M51 step | goto <step> | auto [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionPupil> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m51] no mission 5.1 in this level"));
		}));

	constexpr double SitsUp51 = 0.62;                    // m from the floor of a loop up to the actor, as long as he is said to sit (ATDPerson::SitsAt)
	constexpr double ClimbsAt51 = 0.42;                  // m/s
	constexpr double LetsGoAt51 = 1.7;                   // m from the place where he took hold of the rope
	constexpr float HoursPerS51 = 0.012f;
	constexpr float ShineCd51 = 26.f;

	// Where the clipboard and the ascender sit on a body at rest, so that the hand of the loop carries them (blender/m51/td_m51_loops.py says it when it writes the loop).
	const FTransform FormIn51(FQuat(0.8284, -0.0579, -0.5548, 0.0504), FVector(48.92, 23.86, 89.45));
	const FTransform GripIn51(FQuat(-0.5050, -0.0544, -0.2361, 0.8284), FVector(-46.74, 32.46, 93.62), FVector(1.0, -1.0, 1.0));      // the left hand's ascender, turned over for the right one

	const FName Bad51[] = {TEXT("M_Callum_LegBad"), TEXT("M_Callum_WaistBad"), NAME_None, NAME_None, TEXT("M_Callum_GateOpen")};
	const FName Good51[] = {TEXT("M_Callum_LegGood"), TEXT("M_Callum_WaistGood"), NAME_None, NAME_None, TEXT("M_Callum_GateShut")};
}

ATDMissionPupil::ATDMissionPupil()
{
	Number = TEXT("5.1");
	Short = TEXT("m51");
	Id = TEXT("M51");
	Sounds = TEXT("First51");
	Shine = CreateDefaultSubobject<UPointLightComponent>(TEXT("Shine"));
	Shine->SetupAttachment(GetRootComponent());
	Shine->SetIntensityUnits(ELightUnits::Candelas);
	Shine->SetIntensity(0.f);
	Shine->SetLightColor(FLinearColor(0.62f, 1.f, 0.90f));
	Shine->SetAttenuationRadius(1400.f);
	Shine->SetSourceRadius(1.5f);
	Shine->SetCastShadows(true);
	Shine->SetVisibility(false);
	Shine->SetMobility(EComponentMobility::Movable);
}

void ATDMissionPupil::BeginPlay()
{
	Super::BeginPlay();
	TArray<ATDMissionSpot*> All = {RopeSpot.Get(), TightSpot.Get(), StopSpot.Get(), DoItSpot.Get(), LineSpot.Get()};
	for (ATDMissionSpot* S : SeeSpots) { All.Add(S); }
	OwnSpots(All);
	if (TightSpot != nullptr) { TightSpot->bHoldsOn = true; TightSpot->HoldSeconds = FMath::Max(TightSpot->HoldSeconds, 1.f); }
	for (const TObjectPtr<AActor>* A : {&Descender, &ChestAscender, &HandAscender, &TailHook, &Star, &Body}) { Shown(A->Get(), false); }
	Line = TDRopeVisual::Make(this, TEXT("Line51"));
	Mine = TDRopeVisual::Make(this, TEXT("Mine51"));
	Tails = TDRopeVisual::Make(this, TEXT("Tails51"));
	if (HisLamp != nullptr) { HisLamp->GetLightComponent()->SetVisibility(false); }
	Shown(FormLater, false);
	if (const APostProcessVolume* V = Cast<APostProcessVolume>(Eye)) { DayBias = V->Settings.AutoExposureBias; }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 5.1: Callum %s, Theo %s, Lena %s, %d to check, %d hours of the day, sun %s, sky %s, air %s, star %s"), *GetNameSafe(Callum), *GetNameSafe(Theo), *GetNameSafe(Lena), SeeSpots.Num(), Evening.Num(),
		*GetNameSafe(Sun), *GetNameSafe(SkyLamp), *GetNameSafe(Air), *GetNameSafe(Star));
}

void ATDMissionPupil::EndPlay(const EEndPlayReason::Type Reason)
{
	if (ATDCharacter* Who = BoundTo.Get(); Who != nullptr && Who->Injury != nullptr) { Who->Injury->ComeTo = nullptr; }
	Super::EndPlay(Reason);
}

void ATDMissionPupil::Bound(ATDCharacter* Who)
{
	Logic = A51::Mission();
	In = A51::Input();
	const unsigned Seed = static_cast<unsigned>(FMath::RandRange(1, 9999));
	Way = P51::Belay(Seed);
	Moves = P51::Watch(Seed + 7u);
	static const int32 Faults[] = {0, 1, 3, 4};
	In.Fault = Faults[FMath::RandRange(0, 3)];
	ShowFault(true);
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); }
	if (Who->Cold != nullptr) { Who->Cold->AirC = 16.f; Who->Cold->WindKmh = 0.f; }
	if (Who->CallOut != nullptr) { Who->CallOut->SetCallEnabled(false); }              // what he calls here is not whether anybody can hear him
	if (Who->Rope != nullptr) { Who->Rope->RopeLengthCm = 8000.f; }
	if (Who->Injury != nullptr)
	{
		const TWeakObjectPtr<ATDMissionPupil> Self = this;
		const TWeakObjectPtr<ATDCharacter> His = Who;
		Who->Injury->ComeTo = [Self, His]()
		{
			if (!Self.IsValid() || !His.IsValid()) { return false; }
			Self->FallsFor = 0.f;
			if (His->Rope != nullptr && His->Rope->IsClippedIn()) { His->Rope->ClipOut(); }
			const bool bBelow = Self->bEverDown && Self->LastStep < EStep::Lip;
			Self->Goes(His.Get(), bBelow ? Self->MyFoot + FVector(0.4, 0.3, 0.0) : Self->StartsAt, bBelow ? Self->MyFoot + FVector(4.0, 0.0, 1.2) : FVector(4.0, 0.0, 1.2));
			return true;
		};
	}
	TickEvening(0.f, Who, true);
}

bool ATDMissionPupil::HoldsOn(const ATDCharacter* Who, const ATDMissionSpot* Spot) const
{
	return Spot != nullptr && Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract() && Who->Interaction->GetFocus() == Spot;
}

FVector ATDMissionPupil::MyKnot() const
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(TEXT("TD_Anchor"))) { return It->GetActorLocation(); }
	}
	return Here(FVector(-1.6, 0.0, 0.2));
}

// ------------------------------------------------------------------ what he uses
void ATDMissionPupil::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	const FVector At = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 5.1 used: %s"), *Spot->SpotId.ToString());
	if (const int32 I = SeeSpots.IndexOfByKey(Spot); I != INDEX_NONE && I < A51::Checks)
	{
		In.bSeen[I] = true;
		UsedUp(Spot);
		Sound(I == 4 ? TEXT("Line36/Ring") : TEXT("Line36/Strap"), At, I == 4 ? 0.5f : 0.7f);
	}
	else if (Spot == RopeSpot)
	{
		bHands = true;
		HoldsFrom = Him;
		Sound(TEXT("Line36/Strap"), At, 0.5f);
	}
	else if (Spot == StopSpot && Stopped == P51::News::None)
	{
		StoppedAt = Moves.GetAct();
		Stopped = Moves.Stop();
		StopIn = 0.8f;
	}
	else if (Spot == DoItSpot)
	{
		Moves.Done();
		Stopped = P51::News::Through;
		bTail = bDescender = false;
		bChest = bHand = bSafety = true;
		Sound(TEXT("Cathedral/Clip"), At, 0.9f);
	}
	else if (Spot == LineSpot && Who->Rope != nullptr && bParked && !Who->Rope->IsClippedIn())
	{
		// the same rope, over the same edge: only he has come back to it
		Who->Rope->ClipIn(MyKnot(), 100.f);
		Who->Rope->GetSolver() = Parked;
		Who->Rope->SetFeed(0.f);
		Who->Rope->SlackenFromHere(12.f);
	}
}

void ATDMissionPupil::OpenSpots(ATDCharacter* Who)
{
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn(), bQuiet = !IsSpoken(Who);
	for (int32 I = 0; I < SeeSpots.Num() && I < A51::Checks; ++I) { Open(SeeSpots[I], LastStep == EStep::Check && !In.bSeen[I] && bQuiet && RightIn < 0.f); }
	Open(RopeSpot, (LastStep == EStep::Hold || LastStep == EStep::Come) && !bHands && !bRope && Is != EIs::Walks && In.Does != P51::Does::Stands);
	Open(TightSpot, bHands && DarkIn < 0.f);
	StopIn -= GetWorld()->GetDeltaSeconds();
	Open(StopSpot, LastStep == EStep::Change && bMoves && !Moves.IsThrough() && !Moves.IsYours() && In.bWith && StopIn <= 0.f);
	Open(DoItSpot, LastStep == EStep::Change && Moves.IsYours() && bQuiet);
	Open(LineSpot, bParked && !bRope && (LastStep == EStep::Up || LastStep == EStep::Lamp) && Him.Z < Foot.Z + 6.0);
	// the rope's own keys: only at the edge, and while he hangs on it. Down there nothing is tied that he could clip in to
	if (ATDRopeTestHarness* Rig = Harness()) { Rig->SetActorTickEnabled(bRope || Placed == 1 || (LastStep == EStep::Over && Him.Z > -2.5)); }
}

// ------------------------------------------------------------------ Callum
void ATDMissionPupil::Is_(EIs Now)
{
	Is = Now;
	if (Callum == nullptr) { return; }
	switch (Is)
	{
	case EIs::Edge: Stands(Callum, WaitsAt, WaitsYaw); Poses(StandLoop, false); break;
	case EIs::OnRope: Callum->Stay(); Poses(RopeLoop, true); break;
	case EIs::Walks: Poses(StandLoop, false, 0.5f); Glides(Foot + FVector(RingOut + 0.12, 0.0, 0.0), 0.0, 1.1f); break;
	case EIs::Sits: Callum->Stay(); Poses(SitLoop.IsNull() ? StandLoop : SitLoop, !SitLoop.IsNull(), 1.6f); break;
	case EIs::Returns: Poses(StandLoop, false, 1.4f); GetsUpIn = 1.6f; HearsFor = 0.f; break;
	case EIs::Works: Callum->Stay(); Poses(WorkLoop.IsNull() ? StandLoop : WorkLoop, false, 0.7f); Glides(Foot + FVector(0.12 + RingOut, 0.0, 0.0), 180.0, 0.9f); break;
	case EIs::Climbs: Callum->Stay(); Poses(ClimbLoop.IsNull() ? RopeLoop : ClimbLoop, true); break;
	case EIs::Up: Stands(Callum, RestsAt, RestsYaw); Poses(StandLoop, false); break;
	}
	Shown(Callum, true);
}

void ATDMissionPupil::Poses(const TSoftObjectPtr<UAnimSequence>& Which, bool bSits, float Seconds)
{
	UAnimSequence* Next = Which.LoadSynchronous();
	if (Callum != nullptr && Next != nullptr && Posed.Get() != Next) { Callum->Change(Next, bSits, Seconds); Posed = Next; }
}

void ATDMissionPupil::Glides(const FVector& Metres, double Yaw, float Seconds)
{
	if (Callum == nullptr) { return; }
	const FVector On = Grounded(Metres, 1.0, 1.5);
	GlideFrom = Callum->GetActorLocation();
	GlideTo = Here(On) + FVector(0.0, 0.0, 91.0);
	GlideYaw0 = Callum->GetActorRotation().Yaw;
	GlideYaw1 = GlideYaw0 + FMath::FindDeltaAngleDegrees(GlideYaw0, GetActorRotation().Yaw + Yaw);
	GlideIn = GlideFor = FMath::Max(Seconds, 0.05f);
}

// What is wrong with him is drawn on him: each of the four is there twice, and one of the two is not to be seen.
void ATDMissionPupil::ShowFault(bool bWrong)
{
	UTDHumanComponent* Human = Callum != nullptr ? Callum->GetHuman() : nullptr;
	if (Human == nullptr || !Human->IsDressed()) { return; }
	bFaultSet = true;
	const auto Paint51 = [](const TCHAR* Name) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Characters/Callum/Rope/%s.%s"), Name, Name), nullptr, LOAD_Quiet | LOAD_NoWarn); };
	UMaterialInterface* Web = Paint51(TEXT("MI_Callum_Webbing"));
	UMaterialInterface* Metal = Paint51(TEXT("MI_Callum_Metal"));
	UMaterialInterface* Nothing = Paint51(TEXT("M_Callum_Nothing"));
	if (Nothing == nullptr) { return; }
	bool bAll = true;
	for (int32 I = 0; I < A51::Checks; ++I)
	{
		if (Bad51[I].IsNone()) { continue; }
		const bool bBad = bWrong && I == In.Fault;
		UMaterialInterface* Own = I == 4 ? Metal : Web;
		bAll &= Human->Paint(Bad51[I], bBad ? Own : Nothing);
		bAll &= Human->Paint(Good51[I], bBad ? Nothing : Own);
	}
	if (UStaticMeshComponent* Hat = Human->GetHeadgear(); Hat != nullptr)
	{
		const TCHAR* Which = bWrong && In.Fault == 3 ? TEXT("SM_Callum_Helmet_Open") : TEXT("SM_Callum_Helmet");
		if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Characters/Callum/Rope/%s.%s"), Which, Which), nullptr, LOAD_Quiet | LOAD_NoWarn)) { Hat->SetStaticMesh(Mesh); }
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 5.1: fault %d %s%s"), In.Fault, bWrong ? TEXT("on him") : TEXT("put right"), bAll ? TEXT("") : TEXT("; not every part of it is there"));
}

FVector ATDMissionPupil::RingAt() const
{
	const double Low = Foot.Z + RingUp, High = OverAt.Z - 0.85;
	const double Above = Is == EIs::OnRope ? Way.GetAbove() : Is == EIs::Climbs ? Up : 0.0;
	const double Z = FMath::Lerp(Low, High, FMath::Clamp(Above / P51::Wall, 0.0, 1.0));
	return FVector(OutAt(Z), Foot.Y, Z);
}

// The wall is not a plumb line: twenty metres down it comes out as far as the rope, and there his legs hold him off it.
void ATDMissionPupil::FeelWall()
{
	if (Wall.Num() > 0) { return; }
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDWall51), true, this);
	if (const ATDCharacter* Who = BoundTo.Get()) { Q.AddIgnoredActor(Who); }
	for (TActorIterator<ATDPerson> One(GetWorld()); One; ++One) { Q.AddIgnoredActor(*One); }
	TArray<double> Keeps;
	for (double Z = OverAt.Z - 0.35; Z > Foot.Z + 0.6; Z -= 0.5)
	{
		double Most = -9.0, Mid = -9.0;
		for (const double Y : {-0.35, 0.0, 0.35})
		{
			FHitResult Hit;
			if (!TDRopeRay::Meets(GetWorld(), Hit, Here(FVector(Foot.X + 3.2, Foot.Y + Y, Z)), Here(FVector(Foot.X - 3.0, Foot.Y + Y, Z)), Q) || Hit.bStartPenetrating) { continue; }
			const double X = Local(Hit.ImpactPoint).X;
			Most = FMath::Max(Most, X);
			if (Y == 0.0) { Mid = X; }
		}
		Wall.Add(FVector(Z, Most, Mid));
		Keeps.Add(FMath::Max(Foot.X, Most + 0.52));
	}
	// he does not jump out and in: the most within a metre, and that evened out over three
	TArray<double> Most51;
	for (int32 I = 0; I < Keeps.Num(); ++I) { double M = Keeps[I]; for (int32 K = FMath::Max(0, I - 2); K <= FMath::Min(Keeps.Num() - 1, I + 2); ++K) { M = FMath::Max(M, Keeps[K]); } Most51.Add(M); }
	Outs.Reset();
	double Far = 0.0;
	for (int32 I = 0; I < Keeps.Num(); ++I)
	{
		double Sum = 0.0, N = 0.0;
		for (int32 K = FMath::Max(0, I - 3); K <= FMath::Min(Keeps.Num() - 1, I + 3); ++K) { Sum += Most51[K]; N += 1.0; }
		Outs.Add(Sum / N);
		Far = FMath::Max(Far, Outs.Last() - Foot.X);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 5.1: the wall along his rope at %d heights; it keeps him %.2f m off the plumb line at the most"), Wall.Num(), Far);
}

double ATDMissionPupil::OutAt(double Z) const
{
	if (Outs.Num() < 2) { return Foot.X; }
	const double At = FMath::Clamp((Wall[0].X - Z) / 0.5, 0.0, Outs.Num() - 1.001);
	const int32 I = static_cast<int32>(At);
	return FMath::Lerp(Outs[I], Outs[I + 1], At - I);
}

// What a taut string between two places leaves of the rock behind it.
void ATDMissionPupil::Taut(const FVector& From, const FVector& To, TArray<FVector>& Out) const
{
	TArray<FVector2D> Chain = {FVector2D(-From.Z, From.X)};
	const auto Pulls = [&Chain](const FVector2D& P)
	{
		while (Chain.Num() > 1)
		{
			const FVector2D U = Chain.Last() - Chain[Chain.Num() - 2], V = P - Chain.Last();
			if (U.X * V.Y - U.Y * V.X < 0.0) { break; }
			Chain.Pop();
		}
		Chain.Add(P);
	};
	for (const FVector& W : Wall) { if (W.X < From.Z - 0.05 && W.X > To.Z + 0.05 && W.Z > -8.0) { Pulls(FVector2D(-W.X, W.Z + 0.012)); } }
	Pulls(FVector2D(-To.Z, To.X));
	for (int32 I = 1; I + 1 < Chain.Num(); ++I)
	{
		const double K = (From.Z + Chain[I].X) / FMath::Max(0.01, From.Z - To.Z);
		Out.Add(FVector(Chain[I].Y, FMath::Lerp(From.Y, To.Y, FMath::Clamp(K, 0.0, 1.0)), -Chain[I].X));
	}
}

// One slot of what he has on, there or not.
void ATDMissionPupil::Wears(FName Slot, bool bThere, const TCHAR* Own)
{
	UTDHumanComponent* Human = Callum != nullptr ? Callum->GetHuman() : nullptr;
	UMaterialInterface* With = LoadObject<UMaterialInterface>(nullptr, bThere ? Own : TEXT("/Game/TheDrop/Characters/Callum/Rope/M_Callum_Nothing.M_Callum_Nothing"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	if (Human != nullptr && With != nullptr) { Human->Paint(Slot, With); }
}

void ATDMissionPupil::Dress()
{
	const auto Holds = [](ATDPerson* Whose, UStaticMesh* What, const TCHAR* Name, FName Bone, const FTransform& In) -> UStaticMeshComponent*
	{
		if (Whose == nullptr || What == nullptr || Whose->GetHuman() == nullptr || !Whose->GetHuman()->IsDressed()) { return nullptr; }
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Whose, Name, RF_Transient);
		C->SetStaticMesh(What);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetupAttachment(Whose->GetRootComponent());
		C->RegisterComponent();
		Whose->GetHuman()->Fix(C, Bone, In);
		return C;
	};
	if (HeldForm == nullptr && Clipboard != nullptr) { HeldForm = Holds(Lena, Clipboard, TEXT("Form51"), TEXT("hand_l"), FormIn51); }
	if (HeldGrip == nullptr && HeldAscender != nullptr) { HeldGrip = Holds(Callum, HeldAscender, TEXT("Grip51"), TEXT("hand_r"), GripIn51); if (HeldGrip != nullptr) { HeldGrip->SetVisibility(false); } }
}

double ATDMissionPupil::HisTurn() const
{
	const double T = GetWorld()->GetTimeSeconds();
	const double Swings = Is == EIs::Climbs ? 9.0 : In.Does == P51::Does::Frozen ? 5.0 : 26.0;
	return 180.0 + Swings * FMath::Sin(0.17 * T) + 0.4 * Swings * FMath::Sin(0.071 * T + 1.3);
}

FVector ATDMissionPupil::HeadAt() const
{
	if (Callum == nullptr) { return RingAt() + FVector(0.0, 0.0, 0.5); }
	return Local(Callum->GetActorLocation()) + FVector(0.0, 0.0, Is == EIs::OnRope || Is == EIs::Climbs ? 1.62 - SitsUp51 : 0.72);
}

void ATDMissionPupil::TickCallum(float DeltaSeconds, ATDCharacter* Who)
{
	if (Callum == nullptr) { return; }
	const double T = GetWorld()->GetTimeSeconds();
	Dress();
	if (!bFaultSet) { ShowFault(LastStep <= EStep::Check && !In.bRight); }
	// the descender hangs at his belt until it is on the rope, and the ascender until it is in his hand
	const bool bOwnD = Is == EIs::Edge || Is == EIs::Walks || Is == EIs::Returns || Is == EIs::Up, bOwnA = Is != EIs::Climbs && Is != EIs::Sits && !(Is == EIs::Works && bHand);
	if (bOwnD != bOwnDescender) { bOwnDescender = bOwnD; Wears(TEXT("M_Gear_Descender"), bOwnD, TEXT("/Game/TheDrop/Gear/Materials/MI_Gear_Descender.MI_Gear_Descender")); }
	if (bOwnA != bOwnAscender) { bOwnAscender = bOwnA; Wears(TEXT("M_Gear_HandAscender"), bOwnA, TEXT("/Game/TheDrop/Gear/Materials/MI_Gear_HandAscender.MI_Gear_HandAscender")); }
	if (HeldGrip != nullptr && HeldGrip->IsVisible() != (Is == EIs::Climbs)) { HeldGrip->SetVisibility(Is == EIs::Climbs); }
	switch (Is)
	{
	case EIs::Edge:
		// while Eli goes down the two of them see to his rope; when he looks up again there is somebody at the edge
		if (LastStep >= EStep::Over && Him.Z < -26.0) { FeelWall(); Is_(EIs::OnRope); }
		break;
	case EIs::OnRope:
		if (LastStep >= EStep::Come) { Poses(In.Does == P51::Does::Frozen && !FrozenLoop.IsNull() ? FrozenLoop : RopeLoop, true, 0.7f); }
		break;
	case EIs::Walks:
		// off the rope, round, and over to where a seat was; he sits down where he has got to
		if (GlideIn <= 0.f && GetsUpIn < 0.f) { GetsUpIn = 0.f; Callum->GoTo(Here(SeatAt)); }
		if (GetsUpIn == 0.f && (FVector::Dist2D(Callum->GetActorLocation(), Here(SeatAt)) < 45.0 || (HearsFor += DeltaSeconds) > 16.f)) { Is_(EIs::Sits); }
		break;
	case EIs::Returns:
	{
		const FVector Back = Here(Foot + FVector(0.75, -0.25, 0.0));
		if (GetsUpIn > 0.f && (GetsUpIn -= DeltaSeconds) <= 0.f) { Callum->GoTo(Back); }
		if (GetsUpIn <= 0.f && (FVector::Dist2D(Callum->GetActorLocation(), Back) < 45.0 || (HearsFor += DeltaSeconds) > 16.f)) { Is_(EIs::Works); }
		break;
	}
	case EIs::Climbs:
	{
		const bool bAlone = In.Apart > 9.0;                                                          // he waits for him
		const bool bStuck = Light.IsThere() && In.bClose && (In.bWhite || NoWhiteFor < 3.f);        // and with that under him nothing goes any more
		ClimbAt = FMath::FInterpTo(ClimbAt, bAlone || bStuck || DarkIn >= 0.f ? 0.0 : ClimbsAt51 * (1.0 + 0.55 * FMath::Sin(2.0 * PI * T / 1.55)), DeltaSeconds, 6.f);
		Up = FMath::Min(P51::Wall, Up + ClimbAt * DeltaSeconds);
		if (Up >= P51::Wall - 0.02) { Is_(EIs::Up); }
		break;
	}
	default: break;
	}
	if (GlideIn > 0.f)
	{
		GlideIn -= DeltaSeconds;
		const double K = FMath::SmoothStep(0.0, 1.0, 1.0 - static_cast<double>(FMath::Max(GlideIn, 0.f) / GlideFor));
		Callum->SetActorLocationAndRotation(FMath::Lerp(GlideFrom, GlideTo, K), FRotator(0.0, FMath::Lerp(GlideYaw0, GlideYaw1, K), 0.0), false, nullptr, ETeleportType::TeleportPhysics);
	}
	if (Is == EIs::OnRope || Is == EIs::Climbs)
	{
		GlideIn = 0.f;
		const double Faces = HisTurn();
		const FVector Before(FMath::Cos(FMath::DegreesToRadians(Faces)), FMath::Sin(FMath::DegreesToRadians(Faces)), 0.0);
		const double Falls = In.Does == P51::Does::Runs ? 0.02 * FMath::Sin(23.0 * T) : 0.0;
		Callum->SetActorLocationAndRotation(Here(RingAt() - Before * RingOut + FVector(Falls, 0.0, SitsUp51 - RingUp)), FRotator(0.0, GetActorRotation().Yaw + Faces, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
	}
	if (LastStep == EStep::Meet || LastStep == EStep::Check) { if (Lena != nullptr) { Lena->TurnTo(Who->GetActorLocation(), 1.f); } }
	if (RightIn >= 0.f)
	{
		// whoever does not look has not seen that it is right
		const bool bLooks = (Who->GetControlRotation().Vector() | (Here(HeadAt() - FVector(0.0, 0.0, 0.5)) - Who->GetPawnViewLocation()).GetSafeNormal()) > 0.8;
		if (bLooks) { RightIn -= DeltaSeconds; }
		if (RightIn < 0.f)
		{
			In.bRight = true;
			ShowFault(false);
			Poses(StandLoop, false, 0.6f);
			Sound(In.Fault == 4 ? TEXT("Line36/Ring") : TEXT("Line36/Strap"), Callum->GetActorLocation() + FVector(0.0, 0.0, 20.0), 0.9f);
		}
	}
	LampOfHis(DeltaSeconds);
}

// The lamp on his helmet: he does with it what Eli does with his own, a moment later.
void ATDMissionPupil::LampOfHis(float DeltaSeconds)
{
	const ATDCharacter* Who = BoundTo.Get();
	const TD::Gear::LampMode Eli51 = Who != nullptr && Who->HeadLamp != nullptr ? Who->HeadLamp->GetLamp().GetMode() : TD::Gear::LampMode::Off;
	if (LastStep >= EStep::Lamp && bHisLamp)
	{
		RedIn = Eli51 == TD::Gear::LampMode::White || bHisRed ? 0.f : RedIn + DeltaSeconds;
		// out when his is out, red when his is red; and once he has seen what it does he leaves it red
		if (RedIn > 1.1f) { bHisRed = true; }
	}
	if (HisLamp == nullptr) { return; }
	ULightComponent* L = HisLamp->GetLightComponent();
	const bool bLit = bHisLamp && !(bHisRed && Eli51 == TD::Gear::LampMode::Off);
	if (L->IsVisible() != bLit) { L->SetVisibility(bLit); }
	if (!bLit || Callum == nullptr) { return; }
	const double T = GetWorld()->GetTimeSeconds();
	const double Faces = Callum->GetActorRotation().Yaw;
	const FRotator Looks(Is == EIs::Climbs ? -34.0 + 26.0 * FMath::Sin(0.41 * T) : -12.0, Faces + 16.0 * FMath::Sin(0.27 * T), 0.0);
	const FVector From = Here(HeadAt()) + FRotator(0.0, Faces, 0.0).RotateVector(FVector(13.0, 0.0, 12.0));
	HisLamp->SetActorLocationAndRotation(From, Looks);
	L->SetLightColor(bHisRed ? FLinearColor(1.f, 0.035f, 0.015f) : FLinearColor(1.f, 0.94f, 0.86f));
	L->SetIntensity((bHisRed ? 90.f : 900.f) * ATDPerson::SparesRock(Callum, From, Looks.Vector(), 430.0));
}

// ------------------------------------------------------------------ his rope in both hands
void ATDMissionPupil::TickHold(float DeltaSeconds, ATDCharacter* Who)
{
	const bool bMay = (LastStep == EStep::Hold || LastStep == EStep::Come) && Way.GetDoes() != P51::Does::Stands;
	if (bHands && (!bMay || FVector::Dist2D(Him, HoldsFrom) > LetsGoAt51))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 5.1: his hands are off the rope"));
		bHands = false;
	}
	const FVector Eyes = Who->GetPawnViewLocation();
	const FVector Looks = Who->GetControlRotation().Vector();
	if (TightSpot != nullptr && bHands) { TightSpot->SetActorLocation(Eyes + Looks * 70.0); }
	bTight = bHands && HoldsOn(Who, TightSpot);

	// where his lamp lies: on the rock beside him, or in his face
	const FVector To = Here(HeadAt()) - Eyes;
	const double Far = FMath::Max(1.0, To.Size() / 100.0), Off = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Looks | To.GetSafeNormal(), -1.0, 1.0)));
	const bool bLit = Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() == TD::Gear::LampMode::White;
	bInFace = bLit && Off < FMath::RadiansToDegrees(FMath::Atan(0.40 / Far)) + 1.6;
	bBeside = bLit && !bInFace && Off < FMath::RadiansToDegrees(FMath::Atan(3.4 / Far)) + 4.0;

	// something ordinary, said by the key that calls elsewhere
	const APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (PC != nullptr && Way.GetDoes() == P51::Does::Frozen && !IsSpoken(Who) && (PC->WasInputKeyJustPressed(EKeys::H) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left))) { bWord = true; }
	if (bWord && Way.GetDoes() == P51::Does::Frozen) { ++In.Words; }

	if (DarkIn < 0.f)
	{
		P51::Hold H;
		H.bTight = bTight;
		H.bBeside = bBeside && Way.GetDoes() == P51::Does::Frozen;
		H.bInFace = bInFace && Way.GetDoes() == P51::Does::Frozen;
		H.bWord = bWord;
		const P51::Does Was = Way.GetDoes();
		Way.Tick(DeltaSeconds, H);
		if (Way.GetDoes() == P51::Does::Held && Was != P51::Does::Held) { Sound(TEXT("Line36/Nod"), Here(RingAt()), 0.5f); Sound(TEXT("Line36/Groan"), Here(Foot + FVector(0.0, 0.0, 1.2)), 0.25f); }
		if (Way.GetDoes() == P51::Does::Sat && Was != P51::Does::Sat) { Sound(TEXT("Line36/SitsDown"), Here(Foot), 1.f, 0.85f); }
	}
	bWord = false;

	// what the hands hear of him
	HumNow = FMath::FInterpTo(HumNow, static_cast<float>(Way.GetHum()), DeltaSeconds, 8.f);
	Loop(TEXT("Line36/RopeHum"), Here(Foot + FVector(0.0, 0.0, 1.2)), bHands ? 0.12f + 0.95f * HumNow : 0.35f * HumNow, 0.72f + 0.9f * static_cast<float>(Way.GetSpeed()) / 3.5f);

	PullNow = FMath::FInterpTo(PullNow, bTight ? 1.f : 0.f, DeltaSeconds, 9.f);
	if (Who->Hands == nullptr || LastStep < EStep::Hold || LastStep > EStep::Come) { return; }
	UTDHandsComponent::FTask Two[2];
	if (bHands)
	{
		// one fist over the other before his chest; to hold him he hangs his weight into it
		const FVector Ahead = (Here(Foot) - Eyes).GetSafeNormal2D(), Right(-Ahead.Y, Ahead.X, 0.0);
		const double Trembles = 0.35 * HumNow * FMath::Sin(71.0 * GetWorld()->GetTimeSeconds());
		Two[0].At = Eyes + Ahead * 34.0 - Right * 2.0 - FVector(0.0, 0.0, 24.0 + 13.0 * PullNow - Trembles);
		Two[1].At = Eyes + Ahead * 31.0 + Right * 2.0 - FVector(0.0, 0.0, 47.0 + 17.0 * PullNow - Trembles);
		for (UTDHandsComponent::FTask& H : Two)
		{
			H.bOn = H.bBelow = true;
			H.Along = (Here(RingAt()) - Two[0].At).GetSafeNormal() * 10.0;
			H.Loose = 0.18f * (1.f - PullNow);
		}
	}
	Who->Hands->Tasks[0] = Two[0];
	Who->Hands->Tasks[1] = Two[1];
}

// ------------------------------------------------------------------ what climbs after them
void ATDMissionPupil::TickLight(float DeltaSeconds, ATDCharacter* Who)
{
	const bool bMineWhite = Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() == TD::Gear::LampMode::White, bMineRed = Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() == TD::Gear::LampMode::Red;
	In.bWhite = bMineWhite || (bHisLamp && !bHisRed);
	In.bRed = bMineRed;
	NoWhiteFor = In.bWhite ? 0.f : NoWhiteFor + DeltaSeconds;
	const bool bThere = Light.IsThere() && LastStep <= EStep::Lamp;
	if (Star != nullptr && Star->IsHidden() == bThere) { Shown(Star, bThere); }
	if (Shine->IsVisible() != bThere) { Shine->SetVisibility(bThere); }
	if (!bThere) { In.bClimbing = In.bClose = In.bLost = In.bTouched = false; Shown(Body, false); return; }
	const double Was = Light.GetBelow();
	if (DarkIn < 0.f) { Light.Tick(DeltaSeconds, In.bWhite, Is == EIs::Climbs ? ClimbAt * DeltaSeconds : 0.0); }
	// up the rope; before that it comes over the shelf, and before that over the shelf's edge
	const double Below = Light.GetBelow(), OnRope = Up - Below, Out = FMath::Clamp(-OnRope, 0.0, ShelfOut);
	const double Under = FMath::Max(0.0, -OnRope - ShelfOut);
	StarBob += DeltaSeconds;
	const bool bGoes = Below < Was - 0.0001, bLooksRound = In.bWhite == false && NoWhiteFor > 1.0f;
	const double Sways = bLooksRound ? 0.11 : 0.03;
	const FVector Aside(Sways * FMath::Sin(1.9 * StarBob), Sways * FMath::Sin(1.3 * StarBob + 0.8), (bGoes ? 0.05 * FMath::Sin(8.4 * StarBob) : 0.0) + (bLooksRound ? 0.05 * FMath::Sin(0.9 * StarBob) : 0.0));
	FVector At = OnRope > 0.0 ? FVector(Foot.X + 0.10, Foot.Y, Foot.Z + 0.55 + OnRope) : FVector(Foot.X + 0.10 + Out, Foot.Y - 0.12 * Out, Foot.Z + 0.45 - Under);
	if (OnRope <= 0.0) { At.Z += Grounded(FVector(At.X, At.Y, Foot.Z), 2.5, 4.0).Z - Foot.Z; }
	At += Aside;
	GlareNow = FMath::FInterpTo(GlareNow, In.bWhite ? 1.f : 0.55f, DeltaSeconds, 2.f);
	Shine->SetWorldLocation(Here(At + FVector(0.10, 0.0, 0.04)));
	Shine->SetIntensity(ShineCd51 * GlareNow * (0.9f + 0.1f * FMath::Sin(5.3f * StarBob)));
	if (Star != nullptr)
	{
		// as a lamp is seen: it does not become a point, however far away it is
		const double Far = FVector::Dist(Who->GetPawnViewLocation(), Here(At));
		Star->SetActorLocation(Here(At));
		Star->SetActorScale3D(FVector(FMath::Max(0.035, 0.0000085 * Far * (0.8 + 0.4 * GlareNow))));
	}
	if (Body != nullptr) { Shown(Body, OnRope > 0.0); Body->SetActorLocation(Here(At - FVector(0.04, 0.0, 0.10))); }
	if (bGoes && OnRope > -ShelfOut && (SkitterIn -= DeltaSeconds) <= 0.f)
	{
		SkitterIn = FMath::FRandRange(1.1f, 2.3f);
		Sound(TEXT("Creature/Glim_Skitter"), Here(At), 0.22f, FMath::FRandRange(0.85f, 1.05f));
	}
	// it goes black before it has reached whichever of the two is lower
	const double Lower = FMath::Max(0.0, In.Apart);
	In.bClimbing = Light.IsClimbing() && OnRope > 0.4;
	In.bClose = Below < Lower + P51::Close;
	In.bTouched = Below < Lower + 2.6 && DarkIn < 0.f;
	In.bLost = Light.IsLost();
}

// ------------------------------------------------------------------ ropes
void ATDMissionPupil::TickRopes(float DeltaSeconds, ATDCharacter* Who)
{
	(void)DeltaSeconds;
	TArray<FTransform> Pieces;
	const double T = GetWorld()->GetTimeSeconds();
	const FVector Hum(0.004 * HumNow * FMath::Sin(61.0 * T), 0.005 * HumNow * FMath::Sin(47.0 * T), 0.0);
	// three tugs, with nobody on it
	double Tug = 0.0;
	if (TugsFor >= 0.f)
	{
		const double Phase = FMath::Fmod(static_cast<double>(TugsFor), 0.95);
		Tug = TugsFor < 2.85f && Phase < 0.30 ? FMath::Sin(PI * Phase / 0.30) : 0.0;
	}
	const FVector Top = TiedAt + FVector(0.0, 0.0, 0.03), Lip = OverAt + FVector(0.0, 0.0, 0.012);
	const FVector Slack = (Top + Lip) * 0.5 - FVector(0.0, 0.0, 0.05 * (Is == EIs::OnRope || Is == EIs::Climbs ? 0.0 : 1.0 - Tug));
	const FVector Below51(Foot.X - 0.02, Foot.Y, OverAt.Z - 0.12);
	TArray<FVector> Points = {Here(Top), Here(Slack), Here(Lip - FVector(0.10, 0.0, 0.0)), Here(Lip), Here(Below51)};
	const auto Over = [this, &Points](const FVector& From, const FVector& To, const FVector& Shake)
	{
		TArray<FVector> Rock;
		Taut(From, To, Rock);
		for (const FVector& P : Rock) { Points.Add(Here(P + Shake * 0.2)); }
	};
	const FVector Fist = bHands && Who->Hands != nullptr && Who->Hands->Tasks[0].bOn ? Local(Who->Hands->Tasks[0].At) : FVector::ZeroVector;
	const FVector Low = bHands && Who->Hands != nullptr && Who->Hands->Tasks[1].bOn ? Local(Who->Hands->Tasks[1].At) : FVector::ZeroVector;
	const auto Coil = [&Points, this](const FVector& From)
	{
		// what is left of it lies on the ground
		const FVector G = Grounded(FVector(From.X + 0.12, From.Y + 0.10, Foot.Z), 1.2, 1.5) + FVector(0.0, 0.0, 0.012);
		Points.Add(Here(FVector(G.X, G.Y, G.Z + 0.14)));
		for (int32 I = 0; I <= 40; ++I)
		{
			const double A = 0.62 * I, R = 0.19 + 0.05 * FMath::Sin(1.7 * I) + 0.0012 * I;
			Points.Add(Here(FVector(G.X + R * FMath::Cos(A), G.Y + 0.8 * R * FMath::Sin(A), G.Z + 0.0009 * I)));
		}
	};
	if (Is == EIs::OnRope || Is == EIs::Climbs)
	{
		const FVector Ring = RingAt();
		Over(Below51, Ring, Hum);
		Points.Add(Here(Ring + FVector(0.0, 0.0, 0.10) + Hum));
		Points.Add(Here(Ring - FVector(0.0, 0.0, 0.12)));
		if (bHands && !Fist.IsZero())
		{
			// slack hangs in a belly beside him, a tight one is a line
			const double Long = Ring.Z - Fist.Z, Belly = (1.0 - PullNow) * FMath::Clamp(0.012 * Long, 0.05, 0.35);
			TArray<FVector> Rock;
			Taut(Ring, Fist, Rock);
			for (const FVector& P : Rock) { Points.Add(Here(P)); }
			for (int32 I = 1; I < 12 && Rock.Num() == 0; ++I)
			{
				const double K = I / 12.0;
				Points.Add(Here(FMath::Lerp(Ring - FVector(0.0, 0.0, 0.12), Fist, K) + FVector(Belly * FMath::Sin(PI * K), -0.6 * Belly * FMath::Sin(PI * K), 0.0) + Hum * (1.0 - K)));
			}
			Points.Add(Here(Fist));
			Points.Add(Here(Low));
			Coil(Low);
		}
		else
		{
			const double Shakes = Light.IsThere() && In.bClimbing ? 0.02 : 0.0;
			Over(Ring, FVector(Foot.X, Foot.Y, Foot.Z + 0.25), FVector(5.0 * Shakes * FMath::Sin(8.4 * StarBob), 5.0 * Shakes * FMath::Sin(6.1 * StarBob), 0.0));
			Points.Add(Here(FVector(Foot.X, Foot.Y, Foot.Z + 0.25)));
			Coil(Foot);
		}
	}
	else if (bHands && !Fist.IsZero())
	{
		Points.Add(Here(Fist));
		Points.Add(Here(Low));
		Coil(Low);
	}
	else
	{
		Over(Below51, FVector(Foot.X, Foot.Y, Foot.Z + 0.25), FVector::ZeroVector);
		Points.Add(Here(FVector(Foot.X, Foot.Y, Foot.Z + 0.25)));
		Coil(Foot);
	}
	TDRopeVisual::AddRope(Points, 1.0, Pieces);
	TDRopeVisual::Show(Line, Pieces);
	TickGear(Who);
}

// What he has at the rope, move by move. Each piece comes from his belt to its place while he says what he does.
void ATDMissionPupil::TickGear(ATDCharacter* Who)
{
	(void)Who;
	const bool bShow = Is == EIs::Works;
	TArray<FTransform> Pieces;
	if (Is == EIs::OnRope || Is == EIs::Climbs)
	{
		// on the rope before his belly: going down the one, going up the other
		const double Turn51 = FMath::DegreesToRadians(HisTurn());
		const FVector Him51(-FMath::Cos(Turn51), -FMath::Sin(Turn51), 0.0), Ring51 = RingAt();
		const FQuat Lies = GetActorRotation().Quaternion() * FRotationMatrix::MakeFromZX(FVector(0.0, 0.0, 1.0), Him51).ToQuat();
		const bool bDown = Is == EIs::OnRope;
		for (AActor* A : {Descender.Get(), ChestAscender.Get()}) { if (A != nullptr && A->IsHidden() == ((A == Descender) == bDown)) { Shown(A, (A == Descender) == bDown); A->SetActorEnableCollision(false); } }
		for (AActor* A : {HandAscender.Get(), TailHook.Get()}) { if (A != nullptr && !A->IsHidden()) { Shown(A, false); } }
		if (AActor* On = bDown ? Descender.Get() : ChestAscender.Get()) { On->SetActorLocationAndRotation(Here(Ring51 + Him51 * 0.02 + FVector(0.0, 0.0, bDown ? 0.17 : 0.12)), Lies); }
		if (!bDown && HeldGrip != nullptr)
		{
			// from the ascender in his hand one cord goes to his belt, the other to the loop that he stands in
			const FVector Asc = Local(HeldGrip->GetComponentLocation()) - FVector(0.0, 0.0, 0.16), Knot = Asc - FVector(0.0, 0.0, 0.98), Side(-Him51.Y, Him51.X, 0.0);
			TDRopeVisual::AddRope({Here(Ring51), Here(FMath::Lerp(Ring51, Asc, 0.5) + Him51 * 0.10 - FVector(0.0, 0.0, 0.05)), Here(Asc)}, 0.8, Pieces);
			TDRopeVisual::AddRope({Here(Asc), Here(Knot), Here(Knot + Side * 0.085 - FVector(0.0, 0.0, 0.15)), Here(Knot + Side * 0.05 - FVector(0.0, 0.0, 0.21)), Here(Knot - Side * 0.05 - FVector(0.0, 0.0, 0.21)), Here(Knot - Side * 0.085 - FVector(0.0, 0.0, 0.15)), Here(Knot)}, 0.55, Pieces);
		}
		TDRopeVisual::Show(Tails, Pieces);
		return;
	}
	const P51::Act Now = Moves.GetAct();
	const double Share = bShow && Moves.IsMoving() ? FMath::SmoothStep(0.08, 0.80, Moves.GetShare()) : 0.0;
	const FVector Rope51 = Foot + FVector(0.0, 0.0, 0.0), Belt = Foot + FVector(0.12 + RingOut - 0.18, 0.0, 0.98), Ring = Foot + FVector(0.12 + 0.02, 0.0, 1.05);
	const auto Place = [this, bShow](AActor* What, bool bThere, const FVector& At, const FVector& Along, const FVector& Front)
	{
		if (What == nullptr) { return; }
		if (What->IsHidden() == (bShow && bThere)) { Shown(What, bShow && bThere); What->SetActorEnableCollision(false); }
		if (bShow && bThere) { What->SetActorLocationAndRotation(Here(At), GetActorRotation().Quaternion() * FRotationMatrix::MakeFromZX(Along, Front).ToQuat()); }
	};
	const auto Comes = [Share, &Belt](bool bDone, bool bNow, const FVector& To) { return bDone ? To : bNow ? FMath::Lerp(Belt, To, Share) : Belt; };
	const FVector Up51(0.0, 0.0, 1.0), Front(1.0, 0.0, 0.0);
	// off the rope again it goes the other way
	const bool bOffNow = Now.What == P51::Move::Off && Moves.IsMoving();
	const FVector DescAt = Rope51 + FVector(0.02, 0.0, 1.16);
	Place(Descender, bDescender || bOffNow, bOffNow ? FMath::Lerp(DescAt, Belt, Share) : DescAt, Up51, Front);
	const bool bChestNow = Now.What == P51::Move::Chest && Moves.IsMoving();
	const FVector ChestAt = Rope51 + FVector(0.02, 0.0, 1.27);
	Place(ChestAscender, bChest || bChestNow, Comes(bChest, bChestNow, ChestAt), Up51, Front);
	const bool bHandNow = Now.What == P51::Move::Hand && Moves.IsMoving();
	const FVector HandAt = Rope51 + FVector(0.02, 0.0, bHandNow && Now.Wrong == P51::Slip::Under ? 1.02 : 1.62);
	Place(HandAscender, bHand || bHandNow, Comes(bHand, bHandNow, HandAt), Up51, Front);
	const bool bTailNow = Now.What == P51::Move::Tail && Moves.IsMoving(), bTailOff = Now.What == P51::Move::TailOut && Moves.IsMoving();
	const FVector HookAt = BoltAt + BoltOut * 0.06 - FVector(0.0, 0.0, 0.05), TailAt = bTailOff ? FMath::Lerp(HookAt, Belt, Share) : Comes(bTail, bTailNow, HookAt);
	Place(TailHook, bTail || bTailNow, TailAt, (TailAt - Ring).GetSafeNormal(), BoltOut);
	if (bShow)
	{
		const auto Cord = [this, &Pieces](const FVector& A, const FVector& B, double Sag, double Cm)
		{
			TArray<FVector> Points;
			for (int32 I = 0; I <= 10; ++I) { const double K = I / 10.0; Points.Add(Here(FMath::Lerp(A, B, K) - FVector(0.0, 0.0, Sag * 4.0 * K * (1.0 - K)))); }
			TDRopeVisual::AddRope(Points, Cm, Pieces);
		};
		if (bTail || bTailNow) { Cord(Ring, TailAt, 0.05, 1.05); }
		const bool bSafeNow = Now.What == P51::Move::Safety && Moves.IsMoving();
		if (bSafety || bSafeNow) { Cord(Ring, Comes(bSafety, bSafeNow, HandAt - FVector(0.0, 0.0, 0.10)), 0.09, 0.8); }
		if (bHand) { Cord(HandAt - FVector(0.0, 0.0, 0.10), Foot + FVector(0.30, 0.14, 0.24), 0.0, 0.55); }
	}
	TDRopeVisual::Show(Tails, Pieces);
}

// While he has it, how it lies is kept; once he lets go of it on the shelf it hangs there, and he can take it up again.
void ATDMissionPupil::TickMine(float DeltaSeconds, ATDCharacter* Who)
{
	if (Who->Rope == nullptr) { return; }
	const bool bRope = Who->Rope->IsClippedIn();
	if (bRope && Him.Z < Foot.Z + 5.0 && (ParkIn -= DeltaSeconds) <= 0.f)
	{
		ParkIn = 0.25f;
		Parked = Who->Rope->GetSolver();
		TArray<FVector> Points;
		Who->Rope->GetRopePoints(Points, 1);
		if (Points.Num() > 1)
		{
			bParked = true;
			Points.Last() = Points.Last() - FVector(0.0, 0.0, 78.0);
			TArray<FTransform> Pieces;
			TDRopeVisual::AddRope(Points, 1.05, Pieces);
			TDRopeVisual::Show(Mine, Pieces);
			if (LineSpot != nullptr) { LineSpot->SetActorLocation(Points.Last() + FVector(0.0, 0.0, 20.0)); }
		}
	}
	const bool bShow = bParked && !bRope;
	if (Mine != nullptr && Mine->IsVisible() != bShow) { Mine->SetVisibility(bShow); }
	bEverDown |= Him.Z < Foot.Z + 4.0;
}

// ------------------------------------------------------------------ the evening
void ATDMissionPupil::TickEvening(float DeltaSeconds, const ATDCharacter* Who, bool bAtOnce)
{
	const double Down = FMath::Clamp(In.Down / P51::Wall, 0.0, 1.0), Hung = 1.0 - FMath::Clamp(Way.GetAbove() / P51::Wall, 0.0, 1.0);
	switch (LastStep)
	{
	case EStep::Meet: WantsHour = 16.5f; break;
	case EStep::Check: WantsHour = 16.7f; break;
	case EStep::Over: WantsHour = static_cast<float>(16.8 + 0.9 * Down); break;
	case EStep::Hold: WantsHour = 17.9f; break;
	case EStep::Come: WantsHour = static_cast<float>(18.0 + 0.7 * Hung); break;
	case EStep::Shelf: WantsHour = 18.8f; break;
	case EStep::Change: WantsHour = 19.0f; break;
	case EStep::Up: WantsHour = static_cast<float>(19.2 + 1.0 * FMath::Clamp(Up / A51::SeenAt, 0.0, 1.0)); break;
	case EStep::Lamp: WantsHour = 20.7f; break;
	default: WantsHour = 21.2f; break;
	}
	Hour = bAtOnce ? WantsHour : FMath::FInterpConstantTo(Hour, WantsHour, DeltaSeconds, HoursPerS51);
	// a sun that moves costs its shadows anew: it moves twice a second, by less than anybody sees
	SunIn -= DeltaSeconds;
	if (Evening.Num() < 2 || (!bAtOnce && SunIn > 0.f)) { return; }
	SunIn = 0.5f;
	int32 K = 0;
	while (K + 2 < Evening.Num() && Evening[K + 1].Hour <= Hour) { ++K; }
	const FTDEvening& A = Evening[K];
	const FTDEvening& B = Evening[K + 1];
	const float S = FMath::Clamp((Hour - A.Hour) / FMath::Max(0.01f, B.Hour - A.Hour), 0.f, 1.f);
	const auto Between = [S](float X, float Y) { return FMath::Lerp(X, Y, S); };
	const double Deep = Who != nullptr ? FMath::SmoothStep(8.0, 45.0, -Local(Who->GetPawnViewLocation()).Z) : 0.0;
	if (ULightComponent* L = Sun != nullptr ? Sun->FindComponentByClass<ULightComponent>() : nullptr)
	{
		const float Lux = Between(A.Lux, B.Lux);
		L->SetWorldRotation(FRotator(-Between(A.SunUp, B.SunUp), Between(A.SunAt, B.SunAt) + 180.f, 0.f));
		L->SetIntensity(Lux);
		L->SetTemperature(Between(A.Kelvin, B.Kelvin));
		if (L->IsVisible() != (Lux > 0.01f)) { L->SetVisibility(Lux > 0.01f); }
	}
	if (USkyLightComponent* L = SkyLamp != nullptr ? SkyLamp->FindComponentByClass<USkyLightComponent>() : nullptr)
	{
		L->SetIntensity(Between(A.Sky, B.Sky));
		// nothing shades it in the mist: on the way down it is taken away, or the hole would glow from inside
		L->SetVolumetricScatteringIntensity(FMath::Max(0.003f, 0.3f * static_cast<float>(FMath::Square(1.0 - Deep))));
	}
	if (UExponentialHeightFogComponent* F = Air != nullptr ? Air->FindComponentByClass<UExponentialHeightFogComponent>() : nullptr)
	{
		F->SetFogInscatteringColor(FMath::Lerp(A.Mist, B.Mist, S));
		F->SetDirectionalInscatteringColor(FMath::Lerp(A.Glow, B.Glow, S));
	}
	if (ULightComponent* L = Moon != nullptr ? Moon->FindComponentByClass<ULightComponent>() : nullptr)
	{
		const float Lux = Between(A.Moon, B.Moon);
		L->SetIntensity(Lux);
		if (L->IsVisible() != (Lux > 0.001f)) { L->SetVisibility(Lux > 0.001f); }
	}
	if (APostProcessVolume* V = Cast<APostProcessVolume>(Eye))
	{
		V->Settings.AutoExposureBias = DayBias + Between(A.Bias, B.Bias);
		// a level's own limit wins over the one that comes with his lamp, so it has to follow the hours as well
		const bool bByLamp = Who != nullptr && Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() == TD::Gear::LampMode::White;
		V->Settings.bOverride_AutoExposureMinBrightness = true;
		V->Settings.AutoExposureMinBrightness = bByLamp ? Between(A.EyeByLamp, B.EyeByLamp) : Between(A.Eye, B.Eye);
	}
	if (const float Opens = Between(A.Eye, B.Eye); Who != nullptr && Who->HeadLamp != nullptr && (bAtOnce || FMath::Abs(Opens - EyeNow) > 0.02f))
	{
		EyeNow = Opens;
		Who->HeadLamp->WhiteLampExposureEV = Between(A.EyeByLamp, B.EyeByLamp);
		Who->HeadLamp->SetDarkestExposure(Opens);
	}
	const float Lamps = Between(A.Lamps, B.Lamps);
	for (int32 I = 0; I < EdgeLamps.Num(); ++I)
	{
		if (EdgeLamps[I] == nullptr) { continue; }
		ULightComponent* L = EdgeLamps[I]->GetLightComponent();
		L->SetIntensity(Lamps * (EdgeCandela.IsValidIndex(I) ? EdgeCandela[I] : 40.f));
		if (L->IsVisible() != (Lamps > 0.02f)) { L->SetVisibility(Lamps > 0.02f); }
	}
	if (Hour > 19.2f && !bLeft)
	{
		bLeft = true;
		for (AActor* X : Gone) { Shown(X, false); }
		Shown(FormLater, true);
	}
}

// ------------------------------------------------------------------ what is heard
void ATDMissionPupil::TickSounds(float DeltaSeconds, const ATDCharacter* Who)
{
	(void)DeltaSeconds;
	const FVector Ear = Who->GetPawnViewLocation();
	const float Deep = static_cast<float>(FMath::SmoothStep(3.0, 30.0, -Local(Ear).Z)), Late = FMath::Clamp((Hour - 19.3f) / 0.9f, 0.f, 1.f);
	Loop(TEXT("Day46/Spring"), Ear, 0.50f * (1.f - Deep) * (1.f - Late));
	Loop(TEXT("Day46/People"), Here(FVector(-7.0, 1.0, 1.4)), 0.16f * (1.f - Late));
	Loop(TEXT("Day46/Hole"), Here(FVector(8.0, 0.0, Foot.Z * 0.5)), 0.22f + 0.30f * Deep + 0.12f * Late);
}

// ------------------------------------------------------------------ falling
void ATDMissionPupil::TickSafety(float DeltaSeconds, ATDCharacter* Who)
{
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn(), bDead = Who->Injury != nullptr && Who->Injury->IsDead();
	// over the edge of the shelf there is nothing for a long way; Injury brings him back from everything else
	FallsFor = !bRope && !bDead && Him.Z < Foot.Z - 7.0 ? FallsFor + DeltaSeconds : 0.f;
	if (FallsFor > 0.f && FallsFor - DeltaSeconds <= 0.f) { Fade(0.f, 1.f, 0.9f, true); }
	if (FallsFor > 1.6f)
	{
		FallsFor = 0.f;
		Goes(Who, MyFoot + FVector(0.4, 0.3, 0.0), MyFoot + FVector(-3.0, 0.0, 1.2));
		Fade(1.f, 0.f, 1.6f, false);
		if (Who->Injury != nullptr) { Who->Injury->Heal(); }
	}
}

// ------------------------------------------------------------------ black
void ATDMissionPupil::Black()
{
	if (DarkIn >= 0.f) { return; }
	DarkIn = 0.f;
	Dark = 1;
	Fade(0.f, 1.f, 0.7f, true);
}

void ATDMissionPupil::Turned(ATDCharacter* Who)
{
	(void)Who;
	if (Turn == ETurn::Again)
	{
		Way.Again();
		Is_(EIs::OnRope);
	}
	if (Turn == ETurn::Back)
	{
		Light.Begin(FMath::Min(Up + ShelfOut - 1.0, 26.0 + FMath::Max(0.0, In.Apart)));
		In.bTouched = false;
	}
	Turn = ETurn::None;
}

// ------------------------------------------------------------------ every frame
void ATDMissionPupil::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	if (PlaceIn > 0.f && (PlaceIn -= DeltaSeconds) <= 0.f)
	{
		// for a script: he is let down in two steps, over the lip and to the shelf, and the rope lies where it would lie
		if (Placed == 1 && bRope)
		{
			Placed = 2;
			PlaceIn = 0.25f;
			Who->SetActorLocation(Here(FVector(MyFoot.X, MyFoot.Y, -2.2)), false, nullptr, ETeleportType::TeleportPhysics);
			Who->Rope->SlackenFromHere(6.f);
		}
		else if (Placed == 2 && bRope)
		{
			Placed = 3;
			PlaceIn = 0.6f;
			Who->SetActorLocation(Here(MyFoot + FVector(0.0, 0.0, 1.1)), false, nullptr, ETeleportType::TeleportPhysics);
			Who->Rope->SlackenFromHere(12.f);
		}
		else if (Placed == 3 && bRope)
		{
			Placed = 0;
			Who->Rope->ClipOut();
		}
		else { UE_LOG(LogTemp, Display, TEXT("[TD m51] he is not on his rope, and cannot be put down there")); Placed = 0; }
	}
	if (DarkIn >= 0.f)
	{
		DarkIn += DeltaSeconds;
		if (DarkIn > 0.9f && Dark == 1) { Dark = 2; Turned(Who); Fade(1.f, 0.f, 0.9f, false); }
		if (DarkIn > 1.8f) { DarkIn = -1.f; Dark = 0; }
	}
	In.Down = FMath::Max(0.0, -Him.Z);
	In.bOnShelf = !bRope && Him.Z < Foot.Z + 3.0 && Who->GetCharacterMovement()->IsMovingOnGround();
	In.Up = Up;
	In.Apart = Is == EIs::Climbs || Is == EIs::Up ? Up - (Him.Z - MyFoot.Z) : 0.0;
	In.bWith = Callum != nullptr && FVector::Dist2D(Who->GetActorLocation(), Callum->GetActorLocation()) < 330.0 && FMath::Abs(Who->GetActorLocation().Z - Callum->GetActorLocation().Z) < 260.0 && Is != EIs::Walks && Is != EIs::Returns;

	TickHold(DeltaSeconds, Who);
	In.bHands = bHands;
	In.Does = Way.GetDoes();
	In.Runs = Way.GetRuns();
	In.bHelps = bBeside || bInFace;
	TickCallum(DeltaSeconds, Who);
	TickLight(DeltaSeconds, Who);
	TickRopes(DeltaSeconds, Who);
	TickMine(DeltaSeconds, Who);
	TickEvening(DeltaSeconds, Who);
	TickSounds(DeltaSeconds, Who);
	TickSafety(DeltaSeconds, Who);

	// his six moves go on only while somebody watches
	In.News = P51::News::None;
	if (Stopped != P51::News::None) { In.News = Stopped; In.Act = StoppedAt; Stopped = P51::News::None; }
	else if (bMoves && In.bWith && Is == EIs::Works && !(Moves.IsThrough()))
	{
		const P51::Act Was = Moves.GetAct();
		In.News = Moves.Tick(DeltaSeconds);
		In.Act = In.News == P51::News::Begins ? Moves.GetAct() : Was;
		if (In.News == P51::News::Done)
		{
			switch (Was.What)
			{
			case P51::Move::Tail: bTail = true; break;
			case P51::Move::Off: bDescender = false; break;
			case P51::Move::Chest: bChest = true; break;
			case P51::Move::Hand: bHand = true; break;
			case P51::Move::Safety: bSafety = true; break;
			case P51::Move::TailOut: bTail = false; break;
			}
		}
		if (In.News == P51::News::Done || In.News == P51::News::Missed) { Sound(TEXT("Cathedral/Clip"), Here(Foot + FVector(0.05, 0.0, 1.3)), 0.7f, FMath::FRandRange(0.94f, 1.05f)); }
	}

	// whoever wants to go over the edge before he is through with him hears about it
	const APlayerController* PC = Cast<APlayerController>(Who->GetController());
	In.bReady |= LastStep == EStep::Check && PC != nullptr && PC->WasInputKeyJustPressed(EKeys::R);
	In.bOver = Is == EIs::Up && !bRope && Him.Z > -0.7 && LastStep >= EStep::Lamp;
	In.bBusy = IsBusy(Who) || DarkIn >= 0.f || RightIn >= 0.f;
	In.bSpoken = IsSpoken(Who);
	for (const A51::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	In.bReady = false;

	if (TugsFor >= 0.f)
	{
		TugsFor += DeltaSeconds;
		if (Tugged < 3 && TugsFor > 0.95f * Tugged + 0.02f) { ++Tugged; Sound(TEXT("Cordon/Tug"), Here(OverAt), 1.f, FMath::FRandRange(0.96f, 1.03f)); }
	}
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		if (LastStep == EStep::Come && Is != EIs::OnRope) { Is_(EIs::OnRope); }
		if (LastStep == EStep::Shelf) { HearsFor = 0.f; GetsUpIn = -1.f; Is_(EIs::Walks); }
		if (LastStep == EStep::Change && Is != EIs::Works) { Is_(EIs::Returns); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 5.1 step: %s; %s"), UTF8_TO_TCHAR(A51::StepName(LastStep)), *Tells());
	}
	OpenSpots(Who);
}

void ATDMissionPupil::Act(const A51::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A51::CueKind::Say:
		Says(Who, Text, false);
		if (Cue.Text == "M51_Eli_Again") { RightIn = 4.5f; Poses(WorkLoop.IsNull() ? StandLoop : WorkLoop, false, 0.5f); }
		if (Cue.Text == "M51_Eli_Lamps") { bHisLamp = true; }
		break;
	case A51::CueKind::There:
		Says(Who, Text, false);
		if (Cue.Text == "M51_Theo_Sit" && Is == EIs::Up && !SitLoop.IsNull()) { Poses(SitLoop, true, 1.8f); }      // and he does, before he notices
		break;
	case A51::CueKind::Radio: Says(Who, Text, true); break;
	case A51::CueKind::Prompt: Prompts(Who, Text, UTF8_TO_TCHAR(Cue.PadText.c_str())); break;
	case A51::CueKind::Goes: Way.Begin(); if (Is != EIs::OnRope) { Is_(EIs::OnRope); } break;
	case A51::CueKind::Again: Turn = ETurn::Again; Black(); break;
	case A51::CueKind::Moves: bMoves = true; break;
	case A51::CueKind::Climbs: bMoves = false; Up = FMath::Max(Up, 0.05); Is_(EIs::Climbs); break;
	case A51::CueKind::Light: bHisLamp = true; Light.Begin(Up + ShelfOut + 0.4); break;
	case A51::CueKind::Back: Turn = ETurn::Back; Black(); break;
	case A51::CueKind::Tugs: TugsFor = 0.f; Tugged = 0; break;
	case A51::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 5.1 done"));
		Ends(Who, TEXT("ACT FIVE\nIF KNOWN"));
		break;
	}
}

// ------------------------------------------------------------------ TD_M51
FString ATDMissionPupil::Tells() const
{
	return FString::Printf(TEXT("step %s, he at %s, %.2f o'clock; Callum %d, does %d, %.1f m over the shelf at %.2f m/s, nerve %.2f, run %d, sat %d; hands %d tight %d beside %d; move %d caught %d missed %d for nothing %d; up %.1f, apart %.1f; light %d, %.1f m under him"),
		UTF8_TO_TCHAR(A51::StepName(Logic.GetStep())), *Him.ToCompactString(), Hour, static_cast<int32>(Is), static_cast<int32>(Way.GetDoes()), Way.GetAbove(), Way.GetSpeed(), Way.GetNerve(), Way.GetRuns(), Way.GetSat(), bHands, bTight, bBeside,
		Moves.GetAt(), Moves.GetCaught(), Moves.GetMissed(), Moves.GetForNothing(), Up, In.Apart, Light.IsThere(), Light.GetBelow());
}

bool ATDMissionPupil::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep To = A51::StepFromName(TCHAR_TO_UTF8(*Name));
	if (To == EStep::Done) { return false; }
	bMoves = false;
	Up = 0.0;
	if (To > EStep::Check) { for (bool& B : In.bSeen) { B = true; } In.bRight = true; ShowFault(false); }
	if (To > EStep::Over && To < EStep::Lip) { FeelWall(); }
	if (To == EStep::Hold) { Is_(EIs::OnRope); }
	if (To == EStep::Come) { Way.Begin(); Way.SkipTo(P51::TryAt - 1.0); Is_(EIs::OnRope); }
	if (To > EStep::Come) { Way.Begin(); Way.SkipTo(0.05); for (int32 I = 0; I < 200 && Way.GetDoes() != P51::Does::Stands; ++I) { Way.Tick(0.1, P51::Hold()); } }
	if (To > EStep::Change) { Moves.Done(); bTail = bDescender = false; bChest = bHand = bSafety = true; }
	if (To == EStep::Shelf) { Stands(Callum, SeatAt, SeatYaw); Is_(EIs::Sits); }
	if (To == EStep::Change) { Stands(Callum, Foot + FVector(0.6, 0.0, 0.0), 180.0); Is_(EIs::Works); }
	if (To >= EStep::Lamp) { Up = A51::SeenAt; bHisLamp = true; }
	if (To == EStep::Lip) { Up = P51::Wall; Is_(EIs::Up); }
	if (To <= EStep::Check) { Goes(Who, StartsAt, WaitsAt + FVector(0.0, 0.0, 1.4)); }
	else if (To == EStep::Over || To == EStep::Lip) { Goes(Who, FVector(-2.6, 0.5, 0.0), FVector(3.0, 0.0, 0.6)); }
	else
	{
		// over the edge and down: his own rope has to hang there
		Goes(Who, FVector(-1.1, 0.35, 0.0), FVector(2.0, 0.0, 0.5));
		bEverDown = true;
		Placed = 1;
		PlaceIn = 1.2f;
		if (ATDRopeTestHarness* H = Harness()) { H->SetActorTickEnabled(true); H->ScriptRope(TEXT("clip"), 0.f); }
	}
	LastStep = To;
	for (const A51::Cue& C : Logic.GoTo(To)) { Act(C, Who); }
	LastStep = Logic.GetStep();
	TickEvening(0.f, Who, true);
	return true;
}

int32 ATDMissionPupil::AutoFrom(const TArray<FString>& Words)
{
	if (const int32 F = Words.Find(TEXT("fault")); F != INDEX_NONE && Words.IsValidIndex(F + 1)) { In.Fault = FCString::Atoi(*Words[F + 1]); if (LastStep <= EStep::Check) { ShowFault(true); } }
	static const int32 From51[] = {0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 99};
	return From51[static_cast<int32>(Logic.GetStep())];
}

void ATDMissionPupil::TickAuto(float /*DeltaSeconds*/, ATDCharacter* Who)
{
	if (AutoWait > 0.f) { return; }
	ATDRopeTestHarness* H = Harness();
	const auto Script = [H](const TCHAR* Mode, float Seconds) { if (H != nullptr) { H->ScriptRope(Mode, Seconds); } };
	const auto Lamp = [Who](TD::Gear::LampMode M) { if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(M); } };
	const auto LetsGo = [Who]() { if (Who->Interaction->IsHoldingInteract()) { Who->Interaction->StopHold(true); } };
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	// looks up at him, or beside him on the rock, and pulls when the rope sings
	const auto Minds = [this, Who, &LetsGo](bool bPull)
	{
		const FVector Beside = In.Does == P51::Does::Frozen ? FVector(0.0, 2.2, 0.3) : FVector::ZeroVector;
		AutoLook(Who, Here(HeadAt() + Beside));
		if (bPull && !Who->Interaction->IsHoldingInteract()) { AutoUse(Who, TightSpot, TEXT("holds him")); }
		if (!bPull) { LetsGo(); }
	};
	switch (AutoStage)
	{
	case 0: if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 55.0)); } AutoNext(3.f); break;
	case 1: AutoShot(TEXT("two names, and yours goes on top")); AutoNext(2.f); break;
	case 2: if (Theo != nullptr) { AutoLook(Who, Theo->GetActorLocation() + FVector(0.0, 0.0, 30.0)); } AutoNext(2.f); break;
	case 3: AutoShot(TEXT("a chair with a view")); AutoNext(1.f); break;
	case 4: if (AutoUntil(LastStep >= EStep::Check, 90.f)) { AutoStage = 10; AutoClock = 0.f; } break;
	case 10:
	{
		const double A = FMath::DegreesToRadians(WaitsYaw);
		if (AutoWalk(Who, WaitsAt + FVector(FMath::Cos(A), FMath::Sin(A), 0.0) * 1.05, 24.0, 20.f)) { AutoNext(1.f); }
		break;
	}
	case 11: AutoLook(Who, Here(HeadAt())); AutoNext(1.2f); break;
	case 12: AutoShot(TEXT("fifty-seven metres with his eyes shut")); AutoNext(0.6f); break;
	case 13: case 14: case 15: case 16:
	{
		static const int32 Order51[] = {0, 1, 2, 4};
		const int32 I = Order51[AutoStage - 13];
		AutoDo(Who, SeeSpots.IsValidIndex(I) ? SeeSpots[I].Get() : nullptr, In.bSeen[I], TEXT("checks him"), 2.2f);
		break;
	}
	case 17: In.bReady = true; AutoNext(4.f); break;                       // four, and he wants to go
	case 18: AutoDo(Who, SeeSpots.IsValidIndex(3) ? SeeSpots[3].Get() : nullptr, In.bSeen[3], TEXT("checks his helmet"), 1.f); break;
	case 19: AutoLook(Who, Here(HeadAt() - FVector(0.0, 0.0, 0.4))); if (AutoUntil(LastStep >= EStep::Over, 60.f)) { AutoStage = 20; AutoClock = 0.f; AutoWait = 1.f; } break;
	case 20: if (AutoWalk(Who, FVector(-0.95, 0.30, 0.0), 22.0, 25.f)) { AutoNext(0.5f); } break;
	case 21: Script(TEXT("clip"), 0.f); AutoNext(1.5f); break;
	case 22: AutoLook(Who, Here(FVector(22.0, 2.0, -16.0))); AutoNext(1.f); break;
	case 23: AutoShot(TEXT("the other side, in the sun")); AutoNext(0.5f); break;
	case 24:
		if (Him.Z > -1.0) { AutoWalk(Who, FVector(1.6, 0.1, 0.0), 10.0, 14.f); }
		Script(TEXT("down"), 0.4f);
		if (Him.Z < -7.0 || AutoClock > 60.f) { AutoLook(Who, Here(FVector(20.0, 6.0, -9.0))); AutoNext(1.2f); }
		break;
	case 25: AutoShot(TEXT("it's got colours")); AutoNext(0.3f); break;
	case 26: Script(TEXT("down"), 0.4f); if (Him.Z < -26.0 || AutoClock > 60.f) { AutoLook(Who, Here(FVector(-2.0, -1.0, Him.Z - 0.5))); AutoNext(1.f); } break;
	case 27: AutoShot(TEXT("the wall")); AutoLook(Who, Here(FVector(3.0, -2.0, Foot.Z))); AutoNext(0.8f); break;
	case 28: AutoShot(TEXT("where bus 41 was")); AutoNext(0.3f); break;
	case 29:
		if (In.bOnShelf || LastStep >= EStep::Hold) { AutoStage = 30; AutoClock = 0.f; AutoWait = 1.f; break; }
		if (Him.Z < Foot.Z + 1.2 && AutoClock > 3.f && FMath::Fmod(AutoClock, 2.f) < 0.1f) { Script(TEXT("out"), 0.f); } else { Script(TEXT("down"), 0.4f); }
		if (AutoClock > 90.f) { UE_LOG(LogTemp, Display, TEXT("[TD m51] auto: NOT down, %s"), *Tells()); AutoStage = 30; AutoClock = 0.f; }
		break;
	case 30: if (Placed == 0 && AutoWalk(Who, Foot + FVector(0.75, 0.25, 0.0), 18.0, 15.f)) { AutoNext(0.5f); } break;
	case 31: AutoDo(Who, RopeSpot, bHands, TEXT("his rope"), 1.f); break;
	case 32: Lamp(TD::Gear::LampMode::White); AutoLook(Who, Here(HeadAt())); AutoNext(1.f); break;
	case 33: AutoShot(TEXT("somebody at the edge")); AutoNext(0.5f); break;
	case 34: Minds(false); if (AutoUntil(In.Does == P51::Does::Tries, 40.f)) { AutoNext(2.f); } break;
	case 35: Minds(true); if (AutoClock > 1.2f) { LetsGo(); AutoNext(1.f); } break;
	case 36: Minds(false); if (AutoUntil(LastStep >= EStep::Come, 30.f)) { AutoStage = 41; AutoClock = 0.f; } break;
	case 40: if (Placed == 0 && AutoWalk(Who, Foot + FVector(0.75, 0.25, 0.0), 18.0, 15.f)) { AutoNext(0.5f); } break;
	case 41: Lamp(TD::Gear::LampMode::White); AutoDo(Who, RopeSpot, bHands, TEXT("his rope"), 0.5f); break;
	case 42:
		Minds(Way.GetSpeed() > 1.75 || (Who->Interaction->IsHoldingInteract() && Way.GetSpeed() > 0.02));
		if (AutoPlace == 0 && Way.GetAbove() < 40.0) { AutoPlace = 1; AutoShot(TEXT("forty metres of him")); }
		if (AutoPlace == 1 && In.Does == P51::Does::Frozen) { AutoPlace = 2; AutoClock = 0.f; }
		if (AutoPlace == 2 && AutoClock > 3.5f) { AutoPlace = 3; AutoShot(TEXT("what can he see down there")); }
		if (AutoPlace == 3 && Way.GetAbove() < 6.0) { AutoPlace = 4; AutoShot(TEXT("boots")); }
		if (LastStep >= EStep::Shelf) { LetsGo(); AutoStage = 50; AutoClock = 0.f; AutoWait = 3.f; }
		else if (AutoClock > 200.f) { UE_LOG(LogTemp, Display, TEXT("[TD m51] auto: NOT down with him, %s"), *Tells()); AutoClock = 0.f; }
		break;
	case 50: Lamp(TD::Gear::LampMode::Off); if (Placed == 0 && AutoUntil(Is == EIs::Sits, 25.f)) { AutoNext(0.5f); } break;
	case 51: if (AutoWalk(Who, SeatAt + FVector(1.5, 0.9, 0.0), 30.0, 20.f)) { AutoLook(Who, Here(SeatAt + FVector(0.0, 0.0, 0.7))); AutoNext(2.5f); } break;
	case 52: AutoShot(TEXT("you were the one who kept still")); AutoNext(6.f); break;
	case 53: AutoLook(Who, Here(FVector(24.0, 0.0, -8.0))); AutoNext(2.f); break;
	case 54: AutoShot(TEXT("the last of the sun")); AutoNext(1.f); break;
	case 55: if (AutoUntil(LastStep >= EStep::Change, 60.f)) { AutoStage = 60; AutoClock = 0.f; } break;
	case 60: if (Placed == 0 && AutoWalk(Who, Foot + FVector(-0.60, 1.05, 0.0), 24.0, 20.f)) { AutoLook(Who, Here(Foot + FVector(0.2, 0.0, 1.25))); AutoNext(0.5f); } break;
	case 61:
		AutoLook(Who, Here(Foot + FVector(0.25, 0.0, 1.25)));
		if (Moves.IsMoving() && Moves.GetAct().Wrong != P51::Slip::None && Moves.GetShare() > 0.55f && StopSpot != nullptr && StopSpot->bEnabled) { AutoShot(TEXT("what's holding you?")); AutoUse(Who, StopSpot, TEXT("says stop")); AutoWait = 0.6f; }
		if (AutoPlace == 0 && bChest && bHand) { AutoPlace = 1; AutoShot(TEXT("two ascenders and a cowstail")); }
		if (LastStep >= EStep::Up) { AutoStage = 70; AutoClock = 0.f; AutoWait = 1.f; }
		else if (AutoClock > 160.f) { UE_LOG(LogTemp, Display, TEXT("[TD m51] auto: NOT changed over, %s"), *Tells()); AutoClock = 0.f; }
		break;
	case 70: if (Placed == 0 && AutoWalk(Who, MyFoot + FVector(0.35, 0.1, 0.0), 22.0, 20.f)) { AutoNext(0.5f); } break;
	case 71: AutoDo(Who, LineSpot, bRope, TEXT("his own rope"), 1.f); break;
	case 72: AutoLook(Who, Here(HeadAt())); AutoNext(1.f); break;
	case 73: AutoShot(TEXT("the sky is a coin")); AutoNext(0.5f); break;
	case 74:
		// up behind him, and never past him
		AutoLook(Who, Here(FVector(Foot.X - 0.3, Foot.Y, Him.Z + 2.6)));
		if (In.Apart > 2.4 && FMath::Fmod(AutoClock, 1.f) < 0.1f) { Script(TEXT("up"), 1.1f); }
		if (AutoPlace == 0 && Up > 14.0) { AutoPlace = 1; AutoShot(TEXT("something always does")); }
		if (LastStep >= EStep::Lamp) { AutoStage = 81; AutoClock = 0.f; }
		else if (AutoClock > 220.f) { UE_LOG(LogTemp, Display, TEXT("[TD m51] auto: NOT up, %s"), *Tells()); AutoClock = 0.f; }
		break;
	case 80: if (Placed == 0) { AutoNext(0.5f); } break;
	case 81: Lamp(TD::Gear::LampMode::White); AutoLook(Who, Here(FVector(Foot.X + 5.0, Foot.Y, Foot.Z))); if (AutoUntil(Light.IsThere(), 30.f)) { AutoNext(3.f); } break;
	case 82: AutoShot(TEXT("then who's that?")); AutoNext(1.f); break;
	case 83:
		AutoLook(Who, Here(FVector(Foot.X + 0.3, Foot.Y, Foot.Z)));
		if (In.Apart > 2.4 && FMath::Fmod(AutoClock, 1.f) < 0.1f) { Script(TEXT("up"), 1.1f); }
		if (AutoUntil(Light.GetBelow() < 17.0, 90.f)) { AutoNext(0.2f); }
		break;
	case 84: AutoShot(TEXT("it's on our rope")); Lamp(TD::Gear::LampMode::Off); AutoNext(4.f); break;
	case 85: AutoShot(TEXT("lamps out, and it stops")); Lamp(TD::Gear::LampMode::Red); AutoNext(3.f); break;
	case 86: AutoShot(TEXT("go red")); AutoNext(0.5f); break;
	case 87:
		AutoLook(Who, Here(FVector(-1.0, Foot.Y * 0.5, Him.Z + 2.2)));
		if (LastStep >= EStep::Lip) { AutoStage = 90; AutoClock = 0.f; AutoWait = 1.f; break; }
		if (In.Apart > 2.4 && Him.Z < -1.6 && FMath::Fmod(AutoClock, 1.f) < 0.1f) { Script(TEXT("up"), 1.1f); }
		if (Him.Z >= -1.6 && bRope && FMath::Fmod(AutoClock, 1.f) < 0.1f) { Script(Him.Z > -0.4 ? TEXT("out") : TEXT("lip"), 1.1f); }
		if (AutoClock > 260.f) { UE_LOG(LogTemp, Display, TEXT("[TD m51] auto: NOT over the edge, %s"), *Tells()); AutoClock = 0.f; }
		break;
	case 90: if (AutoWalk(Who, FVector(-2.9, 0.4, 0.0), 30.0, 15.f)) { AutoLook(Who, Theo != nullptr ? Theo->GetActorLocation() + FVector(0.0, 0.0, 30.0) : Here(RestsAt)); AutoNext(2.f); } break;
	case 91: AutoShot(TEXT("three lots of chips")); AutoNext(1.f); break;
	case 92: AutoLook(Who, Here(OverAt)); if (AutoUntil(TugsFor > 0.1f, 60.f)) { AutoNext(0.2f); } break;
	case 93: AutoShot(TEXT("it says two here")); AutoNext(1.f); break;
	case 94: if (AutoUntil(HomeIn > 0.f, 60.f)) { AutoNext(8.f); } break;
	default: if (AutoStage < 99) { AutoStage = 99; AutoPlace = 0; } AutoEnds(Who, UTF8_TO_TCHAR(A51::StepName(LastStep))); break;
	}
}
