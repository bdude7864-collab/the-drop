// THE DROP - mission 3.6 in its level. See TDMissionTheo.h.
#include "Mission/TDMissionTheo.h"

#include "Animation/AnimSequence.h"
#include "Body/TDColdComponent.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDHeadMotionComponent.h"
#include "Cast/TDHumanComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Engine/Light.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Mission/TDCallOutComponent.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Rope/TDRiggingComponent.h"
#include "Rope/TDRopeRay.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Rope/TDRopeVisual.h"
#include "TDCharacter.h"

namespace
{
	namespace A36 = TD::Mission::Line36;

	FAutoConsoleCommandWithWorldAndArgs CommandM36(TEXT("TD_M36"), TEXT("Mission 3.6: TD_M36 step | goto <step> | auto [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionTheo> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m36] no mission 3.6 in this level"));
		}));

	constexpr float LitEV36 = -1.2f, LotS36 = 10.f, WeighsKg36 = 104.f;
	constexpr double HangsUnder36 = 0.55, TravelM36 = 3.0;      // m from the rope at his harness up to his eyes; m the runner can go
	constexpr double ClampOn36 = 0.61, RunnerOn36 = 1.23;                 // m from the sill, on the line of the haul
}

ATDMissionTheo::ATDMissionTheo()
{
	Number = TEXT("3.6");
	Short = TEXT("m36");
	Id = TEXT("M36");
	Sounds = TEXT("Line36");
}

void ATDMissionTheo::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

void ATDMissionTheo::BeginPlay()
{
	Super::BeginPlay();
	TArray<ATDMissionSpot*> Mine = {FeelSpot.Get(), BoltSpot.Get(), BagSpot.Get(), ClampSpot.Get(), PulleySpot.Get(), PullSpot.Get()};
	for (const TArray<TObjectPtr<ATDMissionSpot>>* Some : {&SeeSpots, &PassSpots}) { for (ATDMissionSpot* S : *Some) { Mine.Add(S); } }
	OwnSpots(Mine);
	for (ATDMissionSpot* S : {FeelSpot.Get(), PullSpot.Get()}) { if (S != nullptr) { S->bHoldsOn = true; S->HoldSeconds = FMath::Max(S->HoldSeconds, 1.f); } }
	Shown(Theo, false);
	for (const TObjectPtr<AActor>* A : {&Crutches, &Bag, &Clamp, &SecondClamp, &Block, &Runner, &Knot}) { Shown(A->Get(), false); }
	for (ALight* L : Lot) { if (L != nullptr) { L->GetLightComponent()->SetVisibility(false); } }
	Line = TDRopeVisual::Make(this, TEXT("Line36"));
	Tackle = TDRopeVisual::Make(this, TEXT("Tackle36"));
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.6: Theo %s, Ruiz %s, his lamp %s, %d to check, %d at the knot, %d lights"), *GetNameSafe(Theo), *GetNameSafe(Ruiz), *GetNameSafe(HisLamp), SeeSpots.Num(), PassSpots.Num(), Lot.Num());
}

void ATDMissionTheo::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UTDCallOutComponent* Call = BoundCall.Get()) { Call->OnCalled.RemoveAll(this); }
	Super::EndPlay(Reason);
}

void ATDMissionTheo::Bound(ATDCharacter* Who)
{
	Logic = A36::Mission();
	if (UTDCallOutComponent* Call = BoundCall.Get()) { Call->OnCalled.RemoveAll(this); }
	BoundCall = Who->CallOut;
	if (Who->CallOut != nullptr) { Who->CallOut->OnCalled.AddUObject(this, &ATDMissionTheo::HandleCalled); }
	if (Who->HeadLamp != nullptr)
	{
		Who->HeadLamp->SetMode(TD::Gear::LampMode::White);
		Who->HeadLamp->SetDarkestExposure(LitEV36);
	}
	if (Who->Cold != nullptr) { Who->Cold->AirC = 10.8f; Who->Cold->WindKmh = 0.f; }
	if (Who->Rope != nullptr) { Who->Rope->RopeLengthCm = 3000.f; }
}

void ATDMissionTheo::HandleCalled(FVector /*At*/)
{
	if (LastStep == EStep::Knot) { bCalled = true; }
}

bool ATDMissionTheo::HoldsOn(const ATDCharacter* Who, const ATDMissionSpot* Spot) const
{
	return Spot != nullptr && Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract() && Who->Interaction->GetFocus() == Spot;
}

// ------------------------------------------------------------------ what he uses
void ATDMissionTheo::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	const FVector At = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.6 used: %s"), *Spot->SpotId.ToString());
	if (const int32 I = SeeSpots.IndexOfByKey(Spot); I != INDEX_NONE && I < A36::Checks)
	{
		bSeen[I] = true;
		UsedUp(Spot);
		Sound(TEXT("Strap"), At, I == 4 ? 0.35f : 0.7f);
	}
	else if (const int32 P = PassSpots.IndexOfByKey(Spot); P != INDEX_NONE)
	{
		if (P != Passed) { return; }
		++Passed;
		UsedUp(Spot);
		Shown(SecondClamp, true);
		if (P == 1) { DownBy = 0.12f; }
		if (P == 2 && Knot != nullptr) { Knot->SetActorLocation(Here(FVector(-1.9, 1.27, 0.66))); }
		if (P == 3) { Shown(Clamp, false); }
		Sound(P == 1 ? TEXT("Groan") : TEXT("Cathedral/Clip"), At, 0.8f);
	}
	else if (Spot == BoltSpot)
	{
		bOut = true;
		SwingFor = 0.f;
		UsedUp(Spot);
		Sound(TEXT("Cathedral/Clip"), At, 0.8f);
	}
	else if (Spot == BagSpot) { bBag = true; UsedUp(Spot); Shown(Bag, true); Sound(TEXT("Strap"), At, 0.9f); }
	else if (Spot == ClampSpot) { bClamp = true; UsedUp(Spot); Shown(Clamp, true); Sound(TEXT("Cathedral/Clip"), At, 0.9f); }
	else if (Spot == PulleySpot)
	{
		// what holds him comes first
		if (!bClamp) { ++Wrong; return; }
		bPulleys = true;
		UsedUp(Spot);
		Shown(Block, true);
		Shown(Runner, true);
		Sound(TEXT("Cathedral/Clip"), At, 1.f, 0.85f);
	}
}

void ATDMissionTheo::OpenSpots(const ATDCharacter* Who)
{
	const bool bOn = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	for (int32 I = 0; I < SeeSpots.Num() && I < A36::Checks; ++I) { Open(SeeSpots[I], LastStep == EStep::Check && !bSeen[I] && !IsSpoken(Who)); }
	Open(FeelSpot, (LastStep == EStep::Over || LastStep == EStep::Knot) && Is == EIs::OnRope);
	Open(BoltSpot, LastStep == EStep::Bolt && !bOut && bOn && Him.Z < -11.0 && Him.Z > -17.0);
	Open(BagSpot, LastStep == EStep::Rig && !bBag && !IsSpoken(Who));
	Open(ClampSpot, LastStep == EStep::Rig && bBag && !bClamp);
	Open(PulleySpot, LastStep == EStep::Rig && bBag && !bPulleys && !IsSpoken(Who));
	Open(PullSpot, Is == EIs::Hauled && DarkIn < 0.f && (LastStep == EStep::Slack || LastStep == EStep::Haul || LastStep == EStep::Half || LastStep == EStep::Sill) && Haul.GetState() != TD::Rope::HaulState::Arrived);
	for (int32 I = 0; I < PassSpots.Num(); ++I) { Open(PassSpots[I], LastStep == EStep::Pass && Passed == I && !IsSpoken(Who)); }
}

// ------------------------------------------------------------------ where he is
FVector ATDMissionTheo::TheoAt() const
{
	const FVector Under(Edge.X + 0.22, Edge.Y, 0.0);
	switch (Is)
	{
	case EIs::Sits: return SitsAt;
	case EIs::In: return InAt;
	case EIs::OnRope: return FVector(Rebelay.X, Rebelay.Y, -FMath::Max(1.6, Way.GetDown()));
	case EIs::Lies: return FVector(Under.X + 0.5, Under.Y, FloorZ);
	case EIs::Hauled:
	{
		const double Swing = 0.35 * FMath::Sin(2.0 * PI * GetWorld()->GetTimeSeconds() / 11.0) * FMath::Clamp((HangsM - Load.GetUp()) / 60.0, 0.05, 1.0);
		return FVector(Under.X + Swing, Under.Y + 0.6 * Swing, FMath::Min(-1.75, -HangsM + Load.GetUp()));
	}
	default: return FVector(-14.0, 0.0, 0.0);
	}
}

void ATDMissionTheo::Poses(const TSoftObjectPtr<UAnimSequence>& Which, bool bSits)
{
	UAnimSequence* Loop36 = Which.LoadSynchronous();
	if (Theo != nullptr && Loop36 != nullptr) { Theo->Change(Loop36, bSits, 0.f); }
}

// The kit has the steel ring twice, open and shut, and shows one of them.
void ATDMissionTheo::ShowRing(bool bShut)
{
	UTDHumanComponent* Wears = Theo != nullptr ? Theo->GetHuman() : nullptr;
	if (Wears == nullptr) { return; }
	const auto Paint36 = [](const TCHAR* Name) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Characters/Theo/Kit/%s.%s"), Name, Name), nullptr, LOAD_Quiet | LOAD_NoWarn); };
	UMaterialInterface* Metal = Paint36(TEXT("MI_Theo_Metal"));
	UMaterialInterface* Nothing = Paint36(TEXT("M_Theo_Nothing"));
	const bool bOpen = Wears->Paint(TEXT("M_Theo_RingOpen"), bShut ? Nothing : Metal), bClosed = Wears->Paint(TEXT("M_Theo_RingShut"), bShut ? Metal : Nothing);
	bRingSet = bOpen && bClosed;
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.6: his ring is %s%s"), bShut ? TEXT("shut") : TEXT("open"), bRingSet ? TEXT("") : TEXT(", but there is none to see"));
	bRingSet = true;
}

void ATDMissionTheo::TickTheo(float DeltaSeconds, ATDCharacter* Who)
{
	if (!bRingSet && Is == EIs::Sits) { ShowRing(LastStep > EStep::Check); }
	if (Theo == nullptr) { return; }
	if (LastStep == EStep::Meet && Is == EIs::Away)
	{
		// before there is anything to see of him there is a clank, and a light on the walls
		Comes = FMath::Min(-3.4f, Comes + 0.62f * DeltaSeconds);
		StepIn -= DeltaSeconds;
		if (StepIn <= 0.f)
		{
			StepIn = 1.25f;
			Sound(FMath::RandBool() ? TEXT("Crutch_1") : TEXT("Crutch_2"), Here(FVector(Comes, 0.2, 0.1)), FMath::GetMappedRangeValueClamped(FVector2D(-14.0, -4.0), FVector2D(0.35, 0.9), Comes));
		}
	}
	const FVector At = TheoAt();
	const bool bThere = Is != EIs::Away;
	const double Turns = Is == EIs::Lies ? 40.0 : 24.0 * FMath::Sin(0.11 * GetWorld()->GetTimeSeconds()) + 170.0;
	const FVector Before(FMath::Cos(FMath::DegreesToRadians(Turns)), FMath::Sin(FMath::DegreesToRadians(Turns)), 0.0);
	if (Theo->IsHidden() == bThere) { Shown(Theo, bThere); }
	if (Is == EIs::OnRope || Is == EIs::Hauled || Is == EIs::Lies)
	{
		// the rope goes up from the ring at his waist: 26 cm before him and 108 over the floor he does not touch
		Theo->SetActorLocationAndRotation(Here(At - Before * (Is == EIs::Lies ? 0.0 : 0.26) + FVector(0.0, 0.0, Is == EIs::Lies ? 0.90 : 0.90 - 1.08)), FRotator(0.0, GetActorRotation().Yaw + Turns, 0.0));
	}
	if (HisLamp != nullptr)
	{
		HisLamp->GetLightComponent()->SetVisibility(true);
		const FVector Eyes = Is == EIs::Away ? FVector(Comes, 0.25, 1.55) : Is == EIs::Sits ? SitsAt + FVector(0.0, 0.09, 0.90) : Is == EIs::Lies ? At - Before * 0.80 + FVector(0.0, 0.0, 0.24) : Is == EIs::In ? InAt + FVector(0.0, 0.09, 0.90) : At - Before * 0.13 + FVector(0.0, 0.0, HangsUnder36);
		const FRotator Looks = Is == EIs::Lies ? FRotator(82.0, 30.0, 0.0) : Is == EIs::Hauled ? FRotator(38.0 + 14.0 * FMath::Sin(0.17 * GetWorld()->GetTimeSeconds()), Turns, 0.0) : Is == EIs::OnRope ? FRotator(-20.0, Turns, 0.0) :
			FRotator(-6.0 + 2.0 * FMath::Sin(4.2 * GetWorld()->GetTimeSeconds()), Is == EIs::Away ? 0.0 : SitsYaw, 0.0);
		HisLamp->SetActorLocationAndRotation(Here(Eyes), GetActorRotation() + Looks);
		if (HisCandela <= 0.f) { HisCandela = HisLamp->GetBrightness(); }
		HisShare = FMath::FInterpTo(HisShare, ATDPerson::SparesRock(Theo, Here(Eyes), HisLamp->GetActorForwardVector(), 430.0), DeltaSeconds, 3.5f);
		HisLamp->SetBrightness(HisCandela * HisShare);
	}
	// what a hand on the rope feels of him
	if (Is == EIs::OnRope)
	{
		Way.Tick(DeltaSeconds);
		bHand = HoldsOn(Who, FeelSpot);
		FeltFor = bHand ? FeltFor + DeltaSeconds : 0.f;
		const float Felt = bHand ? 1.f : 0.12f;
		Loop(TEXT("RopeHum"), Here(Edge), static_cast<float>(Way.GetHum()) * 0.8f * Felt, static_cast<float>(0.8 + 0.3 * Way.GetSpeed()));
		const bool bNow = Way.GetNod() > 0.4;
		if (bNow && !bNodding) { Sound(TEXT("Nod"), Here(Edge), 0.25f + 0.65f * Felt); }
		bNodding = bNow;
		if (Way.IsDown()) { Is = EIs::Lies; Poses(LieAnim, true); Sound(TEXT("Nod"), Here(Edge), 0.6f, 0.7f); }
	}
	else { Loop(TEXT("RopeHum"), Here(Edge), 0.f); bHand = false; }
}

// ------------------------------------------------------------------ the haul
void ATDMissionTheo::BeginHaul(double RopeM, double ForM)
{
	Is = EIs::Hauled;
	Poses(HangAnim, true);
	HangsM = RopeM;
	TD::Yoyo::Setup S;
	S.Kg = WeighsKg36;
	S.Rope = RopeM;
	Load.Begin(S);
	if (LastStep != EStep::Slack)
	{
		// he has left the floor long ago: the rope is as long as it gets under him, and he is quiet
		Load.TakeIn(Load.GetToLift() + 0.02);
		for (int32 I = 0; I < 240; ++I) { Load.Tick(0.25); }
		HangsM = RopeM + Load.GetUp();
	}
	TD::Rope::HaulSetup H;
	H.LoadKg = WeighsKg36;
	H.SlopeDegrees = 90.0;
	H.Strands = 5;
	H.Travel = TravelM36;
	H.Length = ForM;
	Haul.Begin(H);
	WasMoved = Hauled = 0.0;
}

void ATDMissionTheo::TickHaul(float DeltaSeconds, ATDCharacter* Who)
{
	using S = TD::Rope::HaulState;
	const bool bPulls = Is == EIs::Hauled && HoldsOn(Who, PullSpot);
	if (Is == EIs::Hauled)
	{
		TD::Rope::HaulInput In;
		In.bPull = bPulls && Haul.GetState() != S::AtTheAnchor && Haul.GetState() != S::SettingBack;
		In.bSetBack = Haul.GetState() == S::AtTheAnchor;       // they do that without being told
		In.Helpers = 1;
		Haul.Tick(DeltaSeconds, In);
		const double Moved = Haul.GetMoved();
		if (Moved > WasMoved) { Load.TakeIn(Moved - WasMoved); }
		WasMoved = Moved;
		if (DownBy > 0.f) { const float Part = FMath::Min(DownBy, 0.10f * DeltaSeconds); Load.TakeIn(-Part); DownBy -= Part; }
		Load.Tick(DeltaSeconds);
		// from the moment he is off the floor
		Hauled = LastStep == EStep::Slack ? 0.0 : LastStep == EStep::Haul ? Load.GetUp() : Moved;
		TD::Rope::HaulNews News;
		while (Haul.TakeNews(News))
		{
			if (News == TD::Rope::HaulNews::ClampHolds) { Sound(TEXT("ClampHolds"), Here(OnLine(ClampOn36)), 0.45f, FMath::FRandRange(0.94f, 1.06f)); }
			if (News == TD::Rope::HaulNews::SetBack) { Sound(TEXT("Cathedral/Clip"), Here(OnLine(RunnerOn36)), 0.7f); }
		}
		// the sill groans when he is heavy, and it is quiet when he is light
		const double Weight = WeighsKg36 * 9.81, More = Load.IsOff() ? FMath::Clamp((Load.GetPull() - Weight) / (0.35 * Weight), 0.0, 1.0) : 0.0;
		Loop(TEXT("Groaning"), Here(Edge), static_cast<float>(0.75 * FMath::Sqrt(More)), static_cast<float>(0.85 + 0.25 * More));
	}
	else { Loop(TEXT("Groaning"), Here(Edge), 0.f); }
	if (Runner != nullptr && bPulleys)
	{
		const double Along = Is == EIs::Hauled ? Haul.GetUsed() : 0.0;
		Runner->SetActorLocation(Here(FMath::Lerp(OnLine(RunnerOn36), BlockAt, FMath::Clamp(Along / 5.4, 0.0, 0.9)) + FVector(0.0, 0.0, 0.01 * FMath::Sin(9.0 * GetWorld()->GetTimeSeconds()) * (bPulls ? 1.0 : 0.0))));
	}
	if (Who->Hands != nullptr)
	{
		Who->Hands->bHauling = bPulls;
		Who->Hands->HaulFrom = Here(BlockAt);
		Who->Hands->HaulPull = bPulls ? static_cast<float>(Haul.GetStroke()) : 0.f;
		Who->Hands->HaulWork = bPulls ? 0.8f : 0.f;
	}
}

// He is on the hand line: whoever stands at the edge and looks down leans out over it. From behind the sill nobody would ever see the one on the rope.
void ATDMissionTheo::TickLean(const ATDCharacter* Who) const
{
	if (Who == nullptr || Who->HeadMotion == nullptr) { return; }
	FVector Out = FVector::ZeroVector;
	const FVector Stands36 = Local(Who->GetActorLocation());
	const bool bOwnRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	if (LastStep >= EStep::Over && LastStep <= EStep::Rig && DarkIn < 0.f && !bOwnRope && Stands36.X > -1.0 && Stands36.X < 0.6)
	{
		const double Looks = FMath::Clamp((-Who->GetControlRotation().GetNormalized().Pitch - 35.0) / 25.0, 0.0, 1.0);
		const FVector To = FVector(Edge.X + 0.42 - Stands36.X, Edge.Y - 0.22 - Stands36.Y, 0.0).GetClampedToMaxSize(0.95) - FVector(0.0, 0.0, 0.28);
		Out = Here(To * Looks) - Here(FVector::ZeroVector);
	}
	Who->HeadMotion->SetLeanOut(Out);
}

// ------------------------------------------------------------------ what is drawn
// A loaded rope from From over the sill to Next (in the mission's metres): where it touches the rock, and nothing in between. It bent over a point that somebody
// had measured, a hand's breadth out in the air. The rock is felt along the rope's own line from above; what a taut string leaves of it is where the rope lies.
TArray<FVector> ATDMissionTheo::OverRock(const FVector& From, const FVector& Next)
{
	const FVector Way36 = FVector(Edge.X - From.X, Edge.Y - From.Y, 0.0).GetSafeNormal();
	if (SillWay.IsZero() || (Way36 | SillWay) < 0.9999)
	{
		SillWay = Way36;
		Sill.Reset();
		FCollisionQueryParams Q(SCENE_QUERY_STAT(TDSill36), true, this);
		if (const ATDCharacter* Who = BoundTo.Get()) { Q.AddIgnoredActor(Who); }
		for (TActorIterator<ATDPerson> One(GetWorld()); One; ++One) { Q.AddIgnoredActor(*One); }
		for (double S = -0.80; S <= 0.40; S += 0.02)
		{
			const FVector At(Edge.X + Way36.X * S, Edge.Y + Way36.Y * S, 0.0);
			FHitResult Hit;
			if (TDRopeRay::Meets(GetWorld(), Hit, Here(At + FVector(0.0, 0.0, 0.75)), Here(At - FVector(0.0, 0.0, 0.80)), Q) && !Hit.bStartPenetrating) { Sill.Add(FVector2D(S, Local(Hit.ImpactPoint).Z + 0.007)); }
		}
	}
	const auto Along = [this](const FVector& P) { return (P.X - Edge.X) * SillWay.X + (P.Y - Edge.Y) * SillWay.Y; };
	const FVector2D A(Along(From), From.Z);
	TArray<FVector2D> Taut = {A};
	const auto Pulls = [&Taut](const FVector2D& P)                         // whatever lies under the straight line to P is not touched
	{
		while (Taut.Num() > 1)
		{
			const FVector2D U = Taut.Last() - Taut[Taut.Num() - 2], V = P - Taut.Last();
			if (U.X * V.Y - U.Y * V.X < 0.0) { break; }
			Taut.Pop();
		}
		Taut.Add(P);
	};
	TArray<FVector2D> Under = Sill;
	if (bBag && Bag != nullptr)
	{
		// The red pad has no collision, so no ray feels it. The groove in its middle as it was modelled (blender/line36/td_line36_gear.py), in metres of its own: out and up,
		// and half a rope away from the cloth.
		static const FVector2D Groove[] = {{-0.110, 0.036}, {0.040, 0.031}, {0.075, 0.028}, {0.104, 0.023}, {0.135, 0.007}, {0.166, -0.021}, {0.197, -0.077}, {0.208, -0.140}, {0.2125, -0.167}};
		for (const FVector2D& G : Groove)
		{
			const FVector On = Local(Bag->GetActorTransform().TransformPosition(FVector(G.X, 0.026, G.Y) * 100.0));
			Under.Add(FVector2D(Along(On), On.Z));
		}
		Under.Sort([](const FVector2D& P, const FVector2D& O) { return P.X < O.X; });
	}
	double Lip = A.X;
	for (const FVector2D& P : Under) { if (P.X > A.X + 0.01) { Pulls(P); Lip = P.X; } }
	Pulls(FVector2D(FMath::Max(Along(Next), Lip + 0.01), Next.Z));
	TArray<FVector> Touches;
	for (int32 I = 1; I + 1 < Taut.Num(); ++I) { Touches.Add(FVector(Edge.X + SillWay.X * Taut[I].X, Edge.Y + SillWay.Y * Taut[I].X, Taut[I].Y)); }
	if (Touches.Num() == 0) { Touches.Add(Edge); }
	return Touches;
}

void ATDMissionTheo::TickRopes(const ATDCharacter* Who)
{
	TArray<FTransform> Pieces, Strands;
	const double T = GetWorld()->GetTimeSeconds();
	const FVector Hum(0.0, 0.004 * Way.GetHum() * FMath::Sin(61.0 * T), 0.003 * Way.GetHum() * FMath::Sin(47.0 * T));
	const FVector Him36 = TheoAt() + FVector(0.0, 0.0, Is == EIs::Lies ? 0.25 : 0.0);
	const bool bRigged = bPulleys;
	const FVector Runs = Runner != nullptr ? Local(Runner->GetActorLocation()) : OnLine(RunnerOn36), Top = bRigged ? Runs + FVector(0.06, 0.0, 0.0) : RopeBolt;
	// from what holds it straight to the sill; the clamp, once it is on, pulls it down to itself
	const auto OverTheSill = [this, &Top, &Hum](std::initializer_list<FVector> Rest)
	{
		TArray<FVector> Points;
		Points.Add(Here(Top));
		if (bClamp) { Points.Add(Here(OnLine(ClampOn36) + Hum)); }
		for (const FVector& P : OverRock(bClamp ? OnLine(ClampOn36) : Top, Local(*Rest.begin()))) { Points.Add(Here(P + Hum)); }
		for (const FVector& P : Rest) { Points.Add(P); }
		return Points;
	};
	if (Is == EIs::OnRope && Way.GetDown() > 14.6) { TDRopeVisual::AddRope(OverTheSill({Here(Rebelay + FVector(0.05, 0.10, 0.0)), Here(Rebelay + FVector(0.10, 0.0, 0.0)), Here(Him36 + Hum)}), 1.0, Pieces); }
	else if (Is == EIs::OnRope || Is == EIs::Hauled) { TDRopeVisual::AddRope(OverTheSill({Here(Him36)}), 1.0, Pieces); }
	else if (!bOut) { TDRopeVisual::AddRope(OverTheSill({Here(Rebelay + FVector(0.05, 0.10, 0.35)), Here(Rebelay + FVector(0.12, 0.0, -0.45)), Here(Rebelay + FVector(0.10, 0.0, 0.0)), Here(FVector(Rebelay.X + 0.1, Rebelay.Y, FloorZ))}), 1.0, Pieces); }
	else
	{
		// it swings out into the dark and takes its time to come back
		const double Out = SwingFor >= 0.f ? 0.9 * FMath::Exp(-SwingFor / 40.0) * FMath::Sin(2.0 * PI * SwingFor / 22.5) : 0.0;
		TDRopeVisual::AddRope(OverTheSill({Here(FVector(Edge.X + 0.2 + 0.25 * Out, Edge.Y, -34.0)), Here(FVector(Edge.X + 0.2 + Out, Edge.Y, FloorZ))}), 1.0, Pieces);
	}
	if (bRigged)
	{
		const FVector Along36 = (Edge - BlockAt).GetSafeNormal() * 0.14, B = BlockAt + Along36, R = Runs - Along36;
		TDRopeVisual::AddRope({Here(HaulBolt), Here(BlockAt - Along36 * 0.5)}, 1.2, Strands);
		for (int32 I = 0; I < 4; ++I)
		{
			const FVector Off(0.0, I < 2 ? -0.019 : 0.019, I % 2 == 0 ? -0.017 : 0.017);      // the grooves of the four wheels
			TDRopeVisual::AddRope({Here(B + Off), Here(R + Off)}, 0.9, Strands);
		}
		const FVector Hand = PullSpot != nullptr ? Local(PullSpot->GetActorLocation()) : PullsAt + FVector(0.4, 0.0, 1.0), Falls(Hand.X - 0.5, Hand.Y - 0.4, 0.03);
		if (Who->Hands != nullptr && Who->Hands->bHauling) { TDRopeVisual::AddRope({Here(B), Here(Hand), Here(Hand + FVector(-0.2, -0.25, -0.75)), Here(Falls)}, 0.9, Strands); }
		else
		{
			// nobody holds it: it hangs down from the pulleys and lies on the floor
			TArray<FVector> Slack36;
			for (int32 I = 0; I <= 12; ++I)
			{
				const double K = I / 12.0;
				Slack36.Add(Here(FVector(FMath::Lerp(B.X, Falls.X, K), FMath::Lerp(B.Y, Falls.Y, K) + 0.10 * FMath::Sin(PI * K), Falls.Z + (B.Z - Falls.Z) * FMath::Pow(1.0 - K, 3.0))));
			}
			TDRopeVisual::AddRope(Slack36, 0.9, Strands);
		}
	}
	TDRopeVisual::Show(Line, Pieces);
	TDRopeVisual::Show(Tackle, Strands);
}

void ATDMissionTheo::TickLot(float DeltaSeconds)
{
	if (LotFor < 0.f) { return; }
	LotFor += DeltaSeconds;
	const float In = FMath::SmoothStep(0.f, 0.5f, LotFor) * (1.f - FMath::SmoothStep(LotS36 - 1.6f, LotS36, LotFor));
	for (int32 I = 0; I < Lot.Num(); ++I)
	{
		if (Lot[I] == nullptr) { continue; }
		Lot[I]->GetLightComponent()->SetVisibility(LotFor < LotS36);
		Lot[I]->GetLightComponent()->SetIntensity(In * (LotCandela.IsValidIndex(I) ? LotCandela[I] : 100000.f));
	}
	if (LotFor >= LotS36) { LotFor = -1.f; bLit = true; }
}

// ------------------------------------------------------------------ every frame
void ATDMissionTheo::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	const bool bOn = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	if (SwingFor >= 0.f) { SwingFor += DeltaSeconds; }
	if (DarkIn >= 0.f)
	{
		// a second and a half of nothing, and it is later
		DarkIn += DeltaSeconds;
		if (DarkIn > 0.8f && Dark == 1)
		{
			Dark = 2;
			if (bComesIn) { bComesIn = false; Is = EIs::In; Stands(Theo, InAt, SitsYaw); Poses(SitAnim, true); }
			else if (LastStep == EStep::Meet || LastStep == EStep::Check) { Is = EIs::Sits; Stands(Theo, SitsAt, SitsYaw); Poses(SitAnim, true); Shown(Crutches, true); }
			else if (LastStep == EStep::Over) { Is = EIs::OnRope; Way.Begin(); Poses(HangAnim, true); }
			else if (LastStep == EStep::Bolt)
			{
				if (Who->Rope != nullptr) { Who->Rope->ClipOut(); }
				Goes(Who, WaitsAt + FVector(-0.6, 0.0, 0.0), Edge);
				bBack = true;
			}
			else if (LastStep == EStep::Pass) { BeginHaul(56.0, 6.0); Shown(Knot, true); }
			else if (LastStep == EStep::Half) { Shown(Knot, false); Shown(SecondClamp, false); Shown(Clamp, true); BeginHaul(30.0, 8.0); }
			else if (LastStep == EStep::Sill) { BeginHaul(A36::SillFor + 1.7, A36::SillFor); }
			Fade(1.f, 0.f, 0.9f, false);
		}
		if (DarkIn > 1.7f) { DarkIn = -1.f; Dark = 0; }
	}
	TickTheo(DeltaSeconds, Who);
	TickHaul(DeltaSeconds, Who);
	TickLot(DeltaSeconds);
	TickRopes(Who);
	TickLean(Who);
	OpenSpots(Who);
	Loop(TEXT("Cathedral/Void"), Here(FVector(3.0, 0.0, -2.0)), 0.42f);
	// up again the way he came, or by a cut once he has seen it swing
	if (LastStep == EStep::Bolt && bOut && !bBack)
	{
		if (!bOn && Him.Z > -0.6) { bBack = true; }
		else if (SwingFor > 9.f && DarkIn < 0.f) { DarkIn = 0.f; Dark = 1; Fade(0.f, 1.f, 0.7f, true); }
	}

	A36::Input In;
	In.bSits = Is == EIs::Sits && DarkIn < 0.f;
	for (int32 I = 0; I < A36::Checks; ++I) { In.bSeen[I] = bSeen[I]; }
	In.bHand = bHand;
	In.bFelt = FeltFor > 2.5f;
	In.Does = Way.GetDoes();
	In.Down = Way.GetDown();
	In.Still = Way.GetStill();
	In.bAtKnot = Way.IsAtKnot();
	In.bPastKnot = Way.IsPastKnot();
	In.bOnFloor = Way.IsDown();
	In.bCalled = bCalled;
	In.bLit = bLit;
	In.bOut = bOut;
	In.bBack = bBack && DarkIn < 0.f;
	In.bBag = bBag;
	In.bClamp = bClamp;
	In.bPulleys = bPulleys;
	In.Wrong = Wrong;
	In.Taken = Load.GetTaken();
	In.bOff = Load.IsOff();
	// right under the sill a hand's breadth is too much already
	const double Bounce = Load.GetBounce();
	In.Feels = Is != EIs::Hauled || DarkIn >= 0.f ? TD::Yoyo::Feels::Calm : LastStep != EStep::Sill ? Load.GetFeels() : Bounce > 0.30 ? TD::Yoyo::Feels::Shaken : Bounce > 0.17 ? TD::Yoyo::Feels::Bounced : TD::Yoyo::Feels::Calm;
	In.Passed = Passed;
	In.Hauled = Hauled;
	In.bIn = Is == EIs::In && DarkIn < 0.f;
	In.bBusy = IsBusy(Who) || DarkIn >= 0.f;
	In.bSpoken = IsSpoken(Who);
	for (const A36::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		if (LastStep == EStep::Slack) { BeginHaul(-FloorZ, 12.0); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.6 step: %s; %s"), UTF8_TO_TCHAR(A36::StepName(LastStep)), *Tells());
	}
}

void ATDMissionTheo::Act(const A36::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	const auto Later = [this]() { DarkIn = 0.f; Dark = 1; Fade(0.f, 1.f, 0.7f, true); };
	switch (Cue.Kind)
	{
	case A36::CueKind::Say:
	case A36::CueKind::There:
		Says(Who, Text, false);
		if (Cue.Text == "M36_Theo_Gate2") { ShowRing(true); Sound(TEXT("Ring"), Here(SitsAt + FVector(0.0, 0.15, 0.28)), 0.9f); }
		break;
	case A36::CueKind::Radio: Says(Who, Text, true); break;
	case A36::CueKind::Prompt: Prompts(Who, Text, UTF8_TO_TCHAR(Cue.PadText.c_str())); break;
	case A36::CueKind::Sits:
	case A36::CueKind::Goes:
	case A36::CueKind::Later:
	case A36::CueKind::In:
		bComesIn = Cue.Kind == A36::CueKind::In;
		Later();
		Sound(Cue.Kind == A36::CueKind::Sits ? TEXT("SitsDown") : TEXT("Strap"), Here(SitsAt), 0.8f);
		break;
	case A36::CueKind::Room: LotFor = 0.f; Sound(TEXT("Cathedral/Lights"), Here(FVector(20.0, 0.0, -30.0)), 0.8f); break;
	case A36::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.6 done"));
		Ends(Who, TEXT("THEO'S LINE\nSEVEN HUNDRED METRES OF ROPE. TWO PAIRS OF HANDS"));
		break;
	}
}

// ------------------------------------------------------------------ TD_M36
FString ATDMissionTheo::Tells() const
{
	return FString::Printf(TEXT("step %s, he at %s, Theo %d at %s, down %.1f, taken %.2f, up %.2f, bounce %.2f, hauled %.2f, bag %d clamp %d pulleys %d, passed %d, out %d back %d"), UTF8_TO_TCHAR(A36::StepName(Logic.GetStep())), *Him.ToCompactString(),
		static_cast<int32>(Is), *TheoAt().ToCompactString(), Way.GetDown(), Load.GetTaken(), Load.GetUp(), Load.GetBounce(), Hauled, bBag, bClamp, bPulleys, Passed, bOut, bBack);
}

bool ATDMissionTheo::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep To = A36::StepFromName(TCHAR_TO_UTF8(*Name));
	if (To == EStep::Done) { return false; }
	if (To > EStep::Check) { for (bool& B : bSeen) { B = true; } Shown(Crutches, true); }
	if (To > EStep::Over) { Is = EIs::OnRope; Way.Begin(); Way.SkipTo(TD::Feel::KnotAt - 0.6); Poses(HangAnim, true); }
	if (To > EStep::Knot) { Way.SkipTo(TD::Feel::FloorAt); for (int32 I = 0; I < 40 && !Way.IsDown(); ++I) { Way.Tick(1.0); } Is = EIs::Lies; Poses(LieAnim, true); bCalled = true; }
	if (To > EStep::Floor) { bLit = true; }
	if (To > EStep::Bolt) { bOut = bBack = true; SwingFor = 60.f; }
	if (To > EStep::Rig) { bBag = bClamp = bPulleys = true; for (const TObjectPtr<AActor>* A : {&Bag, &Clamp, &Block, &Runner}) { Shown(A->Get(), true); } }
	if (To == EStep::Check) { Is = EIs::Sits; Stands(Theo, SitsAt, SitsYaw); Poses(SitAnim, true); Shown(Crutches, true); }
	Goes(Who, To <= EStep::Bolt ? WaitsAt : PullsAt, To == EStep::Check ? SitsAt + FVector(0.0, 0.0, 0.7) : Edge + FVector(0.0, 0.0, 0.6));
	for (const A36::Cue& C : Logic.GoTo(To)) { if (C.Kind != A36::CueKind::Sits) { Act(C, Who); } }
	LastStep = Logic.GetStep();
	if (LastStep == EStep::Slack) { BeginHaul(-FloorZ, 12.0); }
	if (LastStep == EStep::Haul) { BeginHaul(-FloorZ, 12.0); }
	return true;
}

int32 ATDMissionTheo::AutoFrom(const TArray<FString>& Words)
{
	(void)Words;
	static const int32 From36[] = {0, 10, 20, 26, 34, 40, 48, 54, 58, 62, 70, 74, 80, 99};
	return From36[static_cast<int32>(Logic.GetStep())];
}

void ATDMissionTheo::TickAuto(float /*DeltaSeconds*/, ATDCharacter* Who)
{
	if (AutoWait > 0.f) { return; }
	ATDRopeTestHarness* H = Harness();
	const auto Script = [H](const TCHAR* Mode, float Seconds) { if (H != nullptr) { H->ScriptRope(Mode, Seconds); } };
	const auto Holds = [this, Who](ATDMissionSpot* Spot, const TCHAR* What)
	{
		// a hand on it, and kept there
		if (Spot == nullptr || Who->Interaction->IsHoldingInteract()) { AutoWait = 0.1f; return; }
		AutoLook(Who, Spot->GetActorLocation());
		if (AutoPlace++ % 2 == 0) { AutoWait = 0.4f; return; }
		AutoUse(Who, Spot, What);
		AutoWait = 0.3f;
	};
	const auto LetsGo = [Who]() { if (Who->Interaction->IsHoldingInteract()) { Who->Interaction->StopHold(true); } };
	// pulls while it is quiet, as Ruiz says
	const auto Pulls = [this, Who, &Holds, &LetsGo](EStep Until)
	{
		if (LastStep >= Until || AutoClock > 200.f) { if (LastStep < Until) { UE_LOG(LogTemp, Display, TEXT("[TD m36] auto: NOT hauled, %s"), *Tells()); } LetsGo(); return true; }
		const bool bHeavy = Load.IsOff() && Load.GetBounce() > (LastStep == EStep::Sill ? 0.12 : 0.25) && Load.GetPull() > WeighsKg36 * 9.81;
		if (bHeavy) { LetsGo(); AutoWait = 0.05f; } else { Holds(PullSpot, TEXT("the rope")); }
		return false;
	};
	switch (AutoStage)
	{
	case 0: AutoLook(Who, Here(FVector(-9.0, 0.3, 1.2))); AutoNext(4.f); break;
	case 1: AutoShot(TEXT("he was in the van before I was")); AutoNext(1.f); break;
	case 2: if (AutoUntil(Is == EIs::Sits && DarkIn < 0.f, 40.f)) { AutoLook(Who, Here(SitsAt + FVector(0.0, 0.0, 0.8))); AutoNext(2.f); } break;
	case 3: AutoShot(TEXT("I've had worse Saturdays")); AutoNext(1.f); break;
	case 4: if (AutoUntil(LastStep >= EStep::Check, 90.f)) { AutoStage = 10; AutoClock = 0.f; } break;
	case 10: if (AutoWalk(Who, FVector(SitsAt.X + 0.85, SitsAt.Y + 0.55, 0.0), 26.0, 20.f)) { AutoNext(1.f); } break;
	case 11: case 12: case 13: case 14: case 15:
	{
		static const int32 Order36[] = {0, 1, 2, 3, 4};
		const int32 I = Order36[AutoStage - 11];
		AutoDo(Who, SeeSpots.IsValidIndex(I) ? SeeSpots[I].Get() : nullptr, bSeen[I], TEXT("checks him"), 2.5f);
		break;
	}
	case 16: AutoShot(TEXT("your ring's open")); AutoNext(1.f); break;
	case 17: if (AutoUntil(LastStep >= EStep::Over, 60.f)) { AutoStage = 20; AutoClock = 0.f; AutoWait = 3.f; } break;
	case 20: if (AutoWalk(Who, FVector(-0.45, 0.80, 0.0), 24.0, 20.f)) { AutoLook(Who, Here(TheoAt())); AutoNext(2.f); } break;
	case 21: AutoShot(TEXT("over the sill")); AutoNext(0.5f); break;
	case 22: Holds(FeelSpot, TEXT("a hand on the rope")); if (Way.GetDown() > 40.0) { AutoLook(Who, Here(TheoAt())); AutoNext(1.5f); } break;
	case 23: AutoShot(TEXT("a star, going down")); AutoNext(1.f); break;
	case 24: Holds(FeelSpot, TEXT("a hand on the rope")); if (LastStep >= EStep::Knot) { LetsGo(); AutoStage = 26; AutoClock = 0.f; } break;
	case 26: if (Who->CallOut != nullptr) { (void)Who->CallOut->CallOut(true); } AutoNext(2.f); break;
	case 27: Holds(FeelSpot, TEXT("a hand on the rope")); if (AutoUntil(LastStep >= EStep::Floor, 160.f)) { LetsGo(); AutoStage = 34; AutoClock = 0.f; } break;
	case 34: AutoLook(Who, Here(FVector(9.0, 1.0, -60.0))); if (AutoUntil(LotFor > 2.5f, 60.f)) { AutoNext(0.2f); } break;
	case 35: AutoShot(TEXT("would you look at that")); AutoNext(2.f); break;
	case 36: AutoLook(Who, Here(TheoAt())); AutoNext(1.8f); break;
	case 37: AutoShot(TEXT("as big as a match")); AutoNext(1.f); break;
	case 38: if (AutoUntil(LastStep >= EStep::Bolt, 90.f)) { AutoStage = 40; AutoClock = 0.f; } break;
	case 40: if (AutoWalk(Who, FVector(-0.95, 0.85, 0.0), 24.0, 20.f)) { Script(TEXT("clip"), 0.f); AutoNext(1.5f); } break;
	case 41:
		if (Him.Z < -13.4 || AutoClock > 90.f) { if (Him.Z >= -13.4) { UE_LOG(LogTemp, Display, TEXT("[TD m36] auto: NOT down at the rebelay, %s"), *Tells()); } AutoNext(1.f); break; }
		if (Him.Z > -1.0) { AutoWalk(Who, FVector(1.6, 0.9, 0.0), 10.0, 14.f); }
		Script(TEXT("down"), 0.4f);
		break;
	case 42: AutoDo(Who, BoltSpot, bOut, TEXT("the rope out of the rebelay"), 1.5f); break;
	case 43: AutoLook(Who, Here(FVector(3.0, 1.1, -30.0))); AutoNext(1.f); break;
	case 44: AutoShot(TEXT("look at it go")); AutoNext(1.f); break;
	case 45: if (AutoUntil(LastStep >= EStep::Rig, 60.f)) { AutoStage = 48; AutoClock = 0.f; } break;
	case 48: if (AutoWalk(Who, FVector(-1.0, 0.7, 0.0), 24.0, 20.f)) { AutoDo(Who, BagSpot, bBag, TEXT("the bag"), 1.5f); } break;
	case 49: AutoDo(Who, PulleySpot, Wrong > 0, TEXT("the pulleys, too early"), 6.f); break;
	case 50: AutoDo(Who, ClampSpot, bClamp, TEXT("the clamp"), 1.5f); break;
	case 51: AutoDo(Who, PulleySpot, bPulleys, TEXT("the pulleys"), 1.5f); break;
	case 52: AutoShot(TEXT("five to one")); if (AutoUntil(LastStep >= EStep::Slack, 30.f)) { AutoStage = 54; AutoClock = 0.f; } break;
	case 54:                                                 // round the place where the wall comes out
		if (Him.X > -2.6 && AutoClock < 15.f) { AutoWalk(Who, FVector(-2.9, -0.1, 0.0), 10.0, 14.f); }
		else if (AutoWalk(Who, PullsAt, 24.0, 20.f)) { AutoNext(0.5f); }
		break;
	case 55: if (Pulls(EStep::Haul)) { AutoStage = 58; AutoClock = 0.f; } break;
	case 58: AutoShot(TEXT("oh, hello")); AutoNext(0.2f); break;
	case 59: if (Pulls(EStep::Pass)) { AutoStage = 62; AutoClock = 0.f; } break;
	case 62: if (AutoWalk(Who, FVector(-1.5, 0.45, 0.0), 24.0, 20.f)) { AutoNext(3.f); } break;
	case 63: case 64: case 65: case 66: AutoDo(Who, PassSpots.IsValidIndex(AutoStage - 63) ? PassSpots[AutoStage - 63].Get() : nullptr, Passed > AutoStage - 63, TEXT("the knot"), 2.f); break;
	case 67: AutoShot(TEXT("knot's through")); AutoNext(0.5f); break;
	case 68: if (AutoUntil(LastStep >= EStep::Half, 40.f)) { AutoStage = 70; AutoClock = 0.f; } break;
	case 70:                                                 // round the place where the wall comes out
		if (Him.X > -2.6 && AutoClock < 15.f) { AutoWalk(Who, FVector(-2.9, -0.1, 0.0), 10.0, 14.f); }
		else if (AutoWalk(Who, PullsAt, 24.0, 20.f)) { AutoNext(0.5f); }
		break;
	case 71: if (Pulls(EStep::Sill)) { AutoStage = 74; AutoClock = 0.f; } break;
	case 74: AutoShot(TEXT("I can see his lamp")); AutoNext(0.2f); break;
	case 75: if (Pulls(EStep::Sat)) { AutoStage = 80; AutoClock = 0.f; AutoWait = 3.f; } break;
	case 80: AutoLook(Who, Here(InAt + FVector(0.0, 0.0, 0.8))); AutoNext(2.f); break;
	case 81: AutoShot(TEXT("that was dignified")); AutoNext(1.f); break;
	case 82: if (AutoUntil(HomeIn > 0.f, 60.f)) { AutoNext(8.f); } break;
	default: if (AutoStage < 99) { AutoStage = 99; AutoPlace = 0; } AutoEnds(Who, UTF8_TO_TCHAR(A36::StepName(LastStep))); break;
	}
}
