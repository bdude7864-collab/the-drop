// THE DROP - rigging component (rebelays, deviations). See TDRiggingComponent.h and TDRigging.h.
#include "TDRiggingComponent.h"

#include "TDRopeComponent.h"
#include "CollisionQueryParams.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Rope/TDRopeRay.h"
#include "Rope/TDRopeVisual.h"

static_assert(static_cast<uint8>(ETDRigStep::ReclipBelow) == static_cast<uint8>(TD::Rig::Step::ReclipBelow) &&
	static_cast<uint8>(ETDRigStep::ClipRope) == static_cast<uint8>(TD::Rig::Step::ClipRope) &&
	static_cast<uint8>(ETDRigStep::TransferDescender) == static_cast<uint8>(TD::Rig::Step::TransferDescender),
	"ETDRigStep must list the steps in the same order as TD::Rig::Step");
static_assert(static_cast<uint8>(ETDRigTask::DeviationUp) == static_cast<uint8>(TD::Rig::Task::DeviationUp) &&
	static_cast<uint8>(ETDRigTask::Deviation) == static_cast<uint8>(TD::Rig::Task::Deviation),
	"ETDRigTask must match TD::Rig::Task");
static_assert(static_cast<uint8>(ETDRigTask::LipUp) == static_cast<uint8>(TD::Rig::Task::LipUp) &&
	static_cast<uint8>(ETDRigStep::StandOverLip) == static_cast<uint8>(TD::Rig::Step::StandOverLip),
	"ETDRigTask/ETDRigStep must match TD::Rig");
static_assert(static_cast<uint8>(ETDRigTask::ChangeToDown) == static_cast<uint8>(TD::Rig::Task::ChangeToDown) &&
	static_cast<uint8>(ETDRigStep::RemoveJammer) == static_cast<uint8>(TD::Rig::Step::RemoveJammer),
	"changeover enums must match TD::Rig");

static_assert(static_cast<uint8>(ETDRigTask::KnotUp) == static_cast<uint8>(TD::Rig::Task::KnotUp) &&
	static_cast<uint8>(ETDRigStep::CrollOverKnot) == static_cast<uint8>(TD::Rig::Step::CrollOverKnot),
	"the joining knot's enums must match TD::Rig");

namespace TDRigUnits
{
constexpr double MPerCm = 0.01;
constexpr double CmPerM = 100.0;

inline TD::Rope::Vec3 ToM(const FVector& Cm) { return TD::Rope::Vec3(Cm.X * MPerCm, Cm.Y * MPerCm, Cm.Z * MPerCm); }
inline FVector ToCm(const TD::Rope::Vec3& M) { return FVector(M.X * CmPerM, M.Y * CmPerM, M.Z * CmPerM); }
inline ETDRigTask ToUE(TD::Rig::Task T) { return static_cast<ETDRigTask>(T); }
inline ETDRigStep ToUE(TD::Rig::Step S) { return static_cast<ETDRigStep>(S); }
} // namespace TDRigUnits

UTDRiggingComponent::UTDRiggingComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

UTDRopeComponent* UTDRiggingComponent::FindRope() const
{
	const AActor* Owner = GetOwner();
	return Owner != nullptr ? Owner->FindComponentByClass<UTDRopeComponent>() : nullptr;
}

void UTDRiggingComponent::PushSettings()
{
	TD::Rig::Timings& T = Procedure.Time;
	const double K = FMath::Clamp(static_cast<double>(TimeScale), 0.5, 4.0);
	T.ClipCowstail = ClipCowstailSeconds * K;
	T.TieKnot = TieKnotSeconds * K;
	T.ClipKnot = ClipKnotSeconds * K;
	T.TransferDescender = TransferDescenderSeconds * K;
	T.UnclipCowstail = UnclipCowstailSeconds * K;
	T.ClipSling = ClipSlingSeconds * K;
	T.ClipRope = ClipRopeSeconds * K;
	T.MoveJammerAbove = MoveJammerAboveSeconds * K;
	T.MoveCrollAbove = MoveCrollAboveSeconds * K;
	T.UnclipFromDeviation = UnclipFromDeviationSeconds * K;
	T.ReclipBelow = ReclipBelowSeconds * K;

	TD::Rig::Limits& L = Procedure.Limit;
	L.ReachM = ReachCm * TDRigUnits::MPerCm;
	L.MaxBoltBelowHarnessM = MaxBoltBelowHarnessCm * TDRigUnits::MPerCm;
	L.MaxBoltAboveHarnessM = MaxBoltAboveHarnessCm * TDRigUnits::MPerCm;
	L.MaxStartSpeedMps = MaxStartSpeedCmPerSec * TDRigUnits::MPerCm;
	L.SlingLengthM = SlingLengthCm * TDRigUnits::MPerCm;
}

bool UTDRiggingComponent::Note(TD::Rig::Refusal Result)
{
	LastProblem = Result;
	return Result == TD::Rig::Refusal::None;
}

FVector UTDRiggingComponent::OnRockFace(const FVector& BoltWorld) const
{
	const AActor* Owner = GetOwner();
	UWorld* World = GetWorld();
	if (Owner == nullptr || World == nullptr)
	{
		return BoltWorld;
	}
	// Look from the harness at the bolt and a little past it: the first rock hit near the bolt is the face it is in.
	const FVector From = Owner->GetActorLocation();
	const FVector Dir = (BoltWorld - From).GetSafeNormal();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDRigBoltFace), false, Owner);
	FHitResult Hit;
	if (TDRopeRay::Meets(World, Hit, From, BoltWorld + Dir * 50.0, Params) && !Hit.bStartPenetrating &&
		FVector::Dist(Hit.ImpactPoint, BoltWorld) < 60.0)
	{
		return Hit.ImpactPoint + Hit.ImpactNormal * 3.0;   // hanger plate plus the eye it is clipped through
	}
	return BoltWorld;
}

bool UTDRiggingComponent::Begin(TD::Rig::Task Task, const FVector& BoltWorld)
{
	UTDRopeComponent* Rope = FindRope();
	if (Rope == nullptr)
	{
		return Note(TD::Rig::Refusal::NotOnRope);
	}
	if (Rope->IsOnAscenders())
	{
		return Note(TD::Rig::Refusal::NeedDescender);
	}
	PushSettings();
	// the hanger that one sees, if it is one of ours
	FVector Hanger, Out;
	if (!TDRopeVisual::EyeNear(GetWorld(), BoltWorld, 25.0, Hanger, Across, Out)) { Hanger = OnRockFace(BoltWorld); Across = FVector::ZeroVector; }
	Steel = Hanger;
	TD::Rig::Situation S = TD::Rig::Situation::FromSolver(Rope->GetSolver());
	TD::Rig::Refusal R = Procedure.Begin(Task, TDRigUnits::ToM(Hanger), S);
	if (R == TD::Rig::Refusal::Moving && TD::Rope::Length(TDRigUnits::ToM(Hanger) - S.Harness) <= Procedure.Limit.ReachM)
	{
		// Swinging past a bolt that is within reach (a deviation off to the side): grab it and stop there.
		Rope->StopClimber();
		S.Velocity = TD::Rope::Vec3();
		R = Procedure.Begin(Task, TDRigUnits::ToM(Hanger), S);
	}
	if (!Note(R))
	{
		return false;
	}
	return Started(Rope);
}

bool UTDRiggingComponent::BeginUp(TD::Rig::Task Kind)
{
	UTDRopeComponent* Rope = FindRope();
	if (Rope == nullptr)
	{
		return Note(TD::Rig::Refusal::NotOnRope);
	}
	if (!Rope->IsOnAscenders())
	{
		return Note(TD::Rig::Refusal::NeedAscenders);
	}
	PushSettings();
	if (!Note(Procedure.BeginUp(Kind, TD::Rig::Situation::FromSolver(Rope->GetSolver()))))
	{
		return false;
	}
	if (Kind == TD::Rig::Task::Rebelay) { Steel = Rope->GetSteelAt(TDRigUnits::ToCm(Procedure.GetBolt()), Across); }
	return Started(Rope);
}

bool UTDRiggingComponent::Started(UTDRopeComponent* Rope)
{
	Rope->SetHandsBusy(true);
	Rope->SetHeld(true);   // a hand on the hanger (or the ascenders locked) until the weight moves across
	OnStepStarted.Broadcast(TDRigUnits::ToUE(Procedure.GetTask()), TDRigUnits::ToUE(Procedure.GetStep()));
	return true;
}

bool UTDRiggingComponent::BeginChangeover(bool bToAscent)
{
	UTDRopeComponent* Rope = FindRope();
	if (Rope == nullptr || !Rope->IsClippedIn())
	{
		return Note(TD::Rig::Refusal::NotOnRope);
	}
	if (Rope->IsOnAscenders() == bToAscent)
	{
		return Note(bToAscent ? TD::Rig::Refusal::AlreadyAscending : TD::Rig::Refusal::AlreadyDescending);
	}
	PushSettings();
	const TD::Rig::Task Task = bToAscent ? TD::Rig::Task::ChangeToUp : TD::Rig::Task::ChangeToDown;
	if (!Note(Procedure.Begin(Task, TD::Rope::Vec3(), TD::Rig::Situation::FromSolver(Rope->GetSolver()))))
	{
		return false;
	}
	return Started(Rope);
}

bool UTDRiggingComponent::BeginRebelayUp() { return BeginUp(TD::Rig::Task::Rebelay); }

bool UTDRiggingComponent::BeginDeviationUp() { return BeginUp(TD::Rig::Task::Deviation); }

bool UTDRiggingComponent::BeginLipUp() { return BeginUp(TD::Rig::Task::LipUp); }

bool UTDRiggingComponent::BeginKnot()
{
	UTDRopeComponent* Rope = FindRope();
	if (Rope == nullptr || !Rope->IsClippedIn())
	{
		return Note(TD::Rig::Refusal::NotOnRope);
	}
	PushSettings();
	const TD::Rig::Task Task = Rope->IsOnAscenders() ? TD::Rig::Task::KnotUp : TD::Rig::Task::KnotDown;
	if (!Note(Procedure.Begin(Task, TD::Rope::Vec3(), TD::Rig::Situation::FromSolver(Rope->GetSolver()))))
	{
		return false;
	}
	return Started(Rope);
}

bool UTDRiggingComponent::BeginRebelay(FVector BoltWorld) { return Begin(TD::Rig::Task::Rebelay, BoltWorld); }

bool UTDRiggingComponent::BeginDeviation(FVector BoltWorld) { return Begin(TD::Rig::Task::Deviation, BoltWorld); }

bool UTDRiggingComponent::AdvanceStep()
{
	if (!Note(Procedure.Advance()))
	{
		return false;
	}
	OnStepStarted.Broadcast(TDRigUnits::ToUE(Procedure.GetTask()), TDRigUnits::ToUE(Procedure.GetStep()));
	return true;
}

bool UTDRiggingComponent::CancelRigging()
{
	if (!Note(Procedure.Cancel()))
	{
		return false;
	}
	if (UTDRopeComponent* Rope = FindRope())
	{
		Rope->SetHandsBusy(false);
		Rope->SetHeld(false);
	}
	return true;
}

void UTDRiggingComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!Procedure.IsActive())
	{
		return;
	}
	UTDRopeComponent* Rope = FindRope();
	if (Rope == nullptr)
	{
		return;
	}
	PushSettings(); // live tuning from the Details panel

	const TD::Rig::Task Task = Procedure.GetTask();
	const TD::Rig::Step Step = Procedure.GetStep();
	const bool bWasRunning = Procedure.IsStepRunning();

	const FVector Bolt = GetBoltWorld();
	const TD::Rig::Effect Effect = Procedure.Tick(static_cast<double>(DeltaTime), TD::Rig::Situation::FromSolver(Rope->GetSolver()));
	if (Effect.Kind == TD::Rig::EffectKind::AddRebelay)
	{
		Rope->AddRebelay(TDRigUnits::ToCm(Effect.Position));
		Rope->HeldBy(TDRigUnits::ToCm(Effect.Position), Bolt);
	}
	else if (Effect.Kind == TD::Rig::EffectKind::PassDeviation)
	{
		Rope->PassDeviation(TDRigUnits::ToCm(Effect.Position));
		if (Task == TD::Rig::Task::Deviation) { Rope->HeldBy(TDRigUnits::ToCm(Effect.Position), Bolt); }
	}
	else if (Effect.Kind == TD::Rig::EffectKind::PassRebelayUp)
	{
		Rope->PassRebelayUp();
	}
	else if (Effect.Kind == TD::Rig::EffectKind::PassLipUp)
	{
		if (!Rope->PassLipUp())
		{
			Note(TD::Rig::Refusal::NoLipAbove);
		}
	}
	else if (Effect.Kind == TD::Rig::EffectKind::PassJointDown || Effect.Kind == TD::Rig::EffectKind::PassJointUp)
	{
		(void)Rope->PassJoint(Effect.Kind == TD::Rig::EffectKind::PassJointDown, 100.0 * Procedure.Limit.JointBelowM);
	}
	else if (Effect.Kind == TD::Rig::EffectKind::RemoveDeviation)
	{
		Rope->RemoveDeviation(TDRigUnits::ToCm(Effect.Position), 5.f);
	}
	else if (Effect.Kind == TD::Rig::EffectKind::SwitchToAscent || Effect.Kind == TD::Rig::EffectKind::SwitchToDescent)
	{
		Rope->SetOnAscenders(Effect.Kind == TD::Rig::EffectKind::SwitchToAscent);
	}

	const bool bAborted = !Procedure.IsActive() && Procedure.GetLastAbort() != TD::Rig::Refusal::None;
	if (bWasRunning && !bAborted && (!Procedure.IsActive() || !Procedure.IsStepRunning()))
	{
		OnStepFinished.Broadcast(TDRigUnits::ToUE(Task), TDRigUnits::ToUE(Step));
	}
	// Held at the bolt until the weight goes onto it (rebelay transfer) or the rope is in the deviation.
	Rope->SetHeld(Procedure.IsActive() && Procedure.CanCancel());
	if (!Procedure.IsActive())
	{
		Rope->SetHandsBusy(false);
		if (bAborted)
		{
			LastProblem = Procedure.GetLastAbort();
		}
	}
}

// On the way up the rules mean the knot under the bolt.
bool UTDRiggingComponent::KnowsSteel() const { return FVector::DistSquared(Steel, TDRigUnits::ToCm(Procedure.GetBolt())) < 20.0 * 20.0; }

FVector UTDRiggingComponent::GetBoltWorld() const { return KnowsSteel() ? Steel : TDRigUnits::ToCm(Procedure.GetBolt()); }

FVector UTDRiggingComponent::GetBoltAcross() const { return KnowsSteel() ? Across : FVector::ZeroVector; }

ETDRigTask UTDRiggingComponent::GetTask() const { return TDRigUnits::ToUE(Procedure.GetTask()); }

ETDRigStep UTDRiggingComponent::GetStep() const { return TDRigUnits::ToUE(Procedure.GetStep()); }

ETDRigStep UTDRiggingComponent::GetNextStep() const { return TDRigUnits::ToUE(Procedure.GetNextStep()); }

ETDRigTask UTDRiggingComponent::GetLastCompletedTask() const { return TDRigUnits::ToUE(Procedure.GetLastCompleted()); }

FString UTDRiggingComponent::GetStepText(ETDRigStep Step)
{
	return FString(TD::Rig::StepLabel(static_cast<TD::Rig::Step>(Step)));
}

FString UTDRiggingComponent::GetLastProblemText() const
{
	return LastProblem == TD::Rig::Refusal::None ? FString() : FString(TD::Rig::RefusalLabel(LastProblem));
}
