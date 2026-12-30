// THE DROP - SRT rigging procedures (rebelay, deviation). See TDRigging.h.
#include "TDRigging.h"

namespace TD::Rig
{
namespace
{
constexpr Step RebelaySteps[] = {Step::ClipCowstail, Step::TieKnot, Step::ClipKnot, Step::TransferDescender, Step::UnclipCowstail};
constexpr Step DeviationSteps[] = {Step::ClipSling, Step::ClipRope};
constexpr Step RebelayUpSteps[] = {Step::ClipCowstail, Step::MoveJammerAbove, Step::MoveCrollAbove, Step::UnclipCowstail};
constexpr Step DeviationUpSteps[] = {Step::UnclipFromDeviation, Step::ReclipBelow};
constexpr Step ChangeToUpSteps[] = {Step::FitCroll, Step::FitJammer, Step::RemoveDescender};
constexpr Step ChangeToDownSteps[] = {Step::FitDescender, Step::SitOnDescender, Step::RemoveJammer};
constexpr Step LipUpSteps[] = {Step::FeetOnLip, Step::JammerOverLip, Step::StandOverLip};
constexpr Step KnotDownSteps[] = {Step::AscendersAbove, Step::WeightOnCroll, Step::DescenderUnder, Step::DownOntoIt, Step::AscendersOff};
constexpr Step KnotUpSteps[] = {Step::JammerOverKnot, Step::CrollOverKnot};

struct StepList
{
	const Step* Steps = nullptr;
	int Count = 0;
};

StepList StepsOf(Task T)
{
	switch (T)
	{
	case Task::Rebelay: return {RebelaySteps, static_cast<int>(sizeof(RebelaySteps) / sizeof(RebelaySteps[0]))};
	case Task::Deviation: return {DeviationSteps, static_cast<int>(sizeof(DeviationSteps) / sizeof(DeviationSteps[0]))};
	case Task::RebelayUp: return {RebelayUpSteps, static_cast<int>(sizeof(RebelayUpSteps) / sizeof(RebelayUpSteps[0]))};
	case Task::DeviationUp: return {DeviationUpSteps, static_cast<int>(sizeof(DeviationUpSteps) / sizeof(DeviationUpSteps[0]))};
	case Task::ChangeToUp: return {ChangeToUpSteps, static_cast<int>(sizeof(ChangeToUpSteps) / sizeof(ChangeToUpSteps[0]))};
	case Task::ChangeToDown: return {ChangeToDownSteps, static_cast<int>(sizeof(ChangeToDownSteps) / sizeof(ChangeToDownSteps[0]))};
	case Task::LipUp: return {LipUpSteps, static_cast<int>(sizeof(LipUpSteps) / sizeof(LipUpSteps[0]))};
	case Task::KnotDown: return {KnotDownSteps, static_cast<int>(sizeof(KnotDownSteps) / sizeof(KnotDownSteps[0]))};
	case Task::KnotUp: return {KnotUpSteps, static_cast<int>(sizeof(KnotUpSteps) / sizeof(KnotUpSteps[0]))};
	default: return {};
	}
}

int IndexOf(Task T, Step S)
{
	const StepList L = StepsOf(T);
	for (int I = 0; I < L.Count; ++I)
	{
		if (L.Steps[I] == S) { return I; }
	}
	return -1;
}
} // namespace

Situation Situation::FromSolver(const TD::Rope::RopeSolver& Solver)
{
	Situation S;
	S.bOnRope = Solver.IsClippedIn();
	S.Harness = Solver.GetPosition();
	S.Velocity = Solver.GetVelocity();
	S.Points = &Solver.GetPoints();
	S.PitchesAbove = Solver.GetPitchesAbove();
	S.JointBelow = Solver.GetJointBelow();
	S.JointAbove = Solver.GetJointAbove();
	return S;
}

Refusal Procedure::BeginUp(Task Kind, const Situation& S)
{
	if (IsActive()) { return Refusal::Busy; }
	if (!S.bOnRope) { return Refusal::NotOnRope; }
	if (TD::Rope::Length(S.Velocity) > Limit.MaxStartSpeedMps) { return Refusal::Moving; }
	if (S.Points == nullptr || S.Points->empty()) { return Refusal::NotOnRope; }

	Vec3 Target;
	Task Up = Task::None;
	if (Kind == Task::LipUp)
	{
		const TD::Rope::RopePoint& Edge = S.Points->back();
		if (S.Points->size() < 2 || Edge.Kind != TD::Rope::PointKind::Wrap || Edge.Position.Z < S.Harness.Z ||
			TD::Rope::Length(Edge.Position - S.Harness) > Limit.LipReachM)
		{
			return Refusal::NoLipAbove;
		}
		Target = Edge.Position;
		Up = Task::LipUp;
	}
	else if (Kind == Task::Rebelay)
	{
		const Vec3& Knot = S.Points->front().Position;
		if (S.PitchesAbove <= 0 || Knot.Z < S.Harness.Z || TD::Rope::Length(Knot - S.Harness) > Limit.KnotPassReachM)
		{
			return Refusal::NoKnotAbove;
		}
		Target = Knot;
		Up = Task::RebelayUp;
	}
	else if (Kind == Task::Deviation)
	{
		double Best = Limit.ReachM;
		for (size_t I = 1; I < S.Points->size(); ++I)
		{
			const TD::Rope::RopePoint& P = (*S.Points)[I];
			const double D = TD::Rope::Length(P.Position - S.Harness);
			if (P.Kind == TD::Rope::PointKind::Deviation && P.Position.Z > S.Harness.Z - Limit.MaxBoltBelowHarnessM && D <= Best)
			{
				Best = D;
				Target = P.Position;
				Up = Task::DeviationUp;
			}
		}
		if (Up == Task::None) { return Refusal::NoDeviationAbove; }
	}
	else
	{
		return Refusal::NotRigging;
	}

	CurrentTask = Up;
	CurrentStep = StepsOf(Up).Steps[0];
	bRunning = true;
	bStartPending = true;
	Elapsed = 0.0;
	BoltPosition = Target;
	LastAbort = Refusal::None;
	LastCompleted = Task::None;
	return Refusal::None;
}

Refusal Procedure::Begin(Task InTask, const Vec3& Bolt, const Situation& S)
{
	if (InTask == Task::None) { return Refusal::NotRigging; }
	if (InTask == Task::RebelayUp) { return BeginUp(Task::Rebelay, S); }
	if (InTask == Task::DeviationUp) { return BeginUp(Task::Deviation, S); }
	if (IsActive()) { return Refusal::Busy; }
	if (!S.bOnRope) { return Refusal::NotOnRope; }
	if (TD::Rope::Length(S.Velocity) > Limit.MaxStartSpeedMps) { return Refusal::Moving; }
	if (InTask == Task::KnotDown)
	{
		if (S.JointBelow > Limit.JointNearM) { return Refusal::NoJointBelow; }
		if (S.JointBelow < Limit.JointTooNearM) { return Refusal::JointJammed; }
	}
	if (InTask == Task::KnotUp && S.JointAbove > Limit.JointUpReachM) { return Refusal::NoJointAbove; }
	const bool bInSpace = InTask == Task::ChangeToUp || InTask == Task::ChangeToDown || InTask == Task::KnotDown || InTask == Task::KnotUp;
	if (bInSpace)
	{
		// no bolt: the devices go on and off the rope where the climber hangs
		CurrentTask = InTask;
		CurrentStep = StepsOf(InTask).Steps[0];
		bRunning = true;
		bStartPending = true;
		Elapsed = 0.0;
		BoltPosition = S.Harness;
		LastAbort = Refusal::None;
		LastCompleted = Task::None;
		return Refusal::None;
	}

	const Vec3 ToBolt = Bolt - S.Harness;
	if (ToBolt.Z < -Limit.MaxBoltBelowHarnessM) { return Refusal::BoltBelow; }
	if (InTask == Task::Rebelay && ToBolt.Z < Limit.MinRebelayBoltAboveHarnessM) { return Refusal::BoltBelow; }
	if (ToBolt.Z > Limit.MaxBoltAboveHarnessM) { return Refusal::BoltAbove; }
	if (TD::Rope::Length(ToBolt) > Limit.ReachM) { return Refusal::OutOfReach; }

	if (S.Points != nullptr)
	{
		for (size_t I = 0; I < S.Points->size(); ++I)
		{
			const TD::Rope::RopePoint& P = (*S.Points)[I];
			const double D = TD::Rope::Length(P.Position - Bolt);
			const bool bAnchoredHere = I == 0 && D <= Limit.SameBoltM + Limit.KnotDropM;
			const bool bDeviatedHere = P.Kind == TD::Rope::PointKind::Deviation && D <= Limit.SlingLengthM + Limit.SameBoltM;
			if (bAnchoredHere || bDeviatedHere) { return Refusal::AlreadyRigged; }
		}
	}

	CurrentTask = InTask;
	CurrentStep = StepsOf(InTask).Steps[0];
	bRunning = true;
	bStartPending = true;
	Elapsed = 0.0;
	BoltPosition = Bolt;
	LastAbort = Refusal::None;
	LastCompleted = Task::None;
	return Refusal::None;
}

Refusal Procedure::Advance()
{
	if (!IsActive()) { return Refusal::NotRigging; }
	if (bRunning) { return Refusal::StepRunning; }
	const Step Next = GetNextStep();
	if (Next == Step::None) { return Refusal::NotRigging; }
	CurrentStep = Next;
	bRunning = true;
	bStartPending = true;
	Elapsed = 0.0;
	return Refusal::None;
}

bool Procedure::CanCancel() const
{
	if (!IsActive()) { return false; }
	if (CurrentTask == Task::Rebelay)
	{
		return IndexOf(Task::Rebelay, CurrentStep) < IndexOf(Task::Rebelay, Step::TransferDescender);
	}
	if (CurrentTask == Task::RebelayUp)
	{
		return IndexOf(Task::RebelayUp, CurrentStep) < IndexOf(Task::RebelayUp, Step::MoveCrollAbove);
	}
	if (CurrentTask == Task::ChangeToUp)
	{
		return IndexOf(Task::ChangeToUp, CurrentStep) < IndexOf(Task::ChangeToUp, Step::RemoveDescender);
	}
	if (CurrentTask == Task::LipUp)
	{
		return IndexOf(Task::LipUp, CurrentStep) < IndexOf(Task::LipUp, Step::StandOverLip);
	}
	if (CurrentTask == Task::ChangeToDown)
	{
		return IndexOf(Task::ChangeToDown, CurrentStep) < IndexOf(Task::ChangeToDown, Step::SitOnDescender);
	}
	if (CurrentTask == Task::KnotDown)
	{
		return IndexOf(Task::KnotDown, CurrentStep) < IndexOf(Task::KnotDown, Step::DescenderUnder);
	}
	if (CurrentTask == Task::KnotUp) { return CurrentStep == Step::JammerOverKnot; }
	if (CurrentTask == Task::DeviationUp)
	{
		return CurrentStep == Step::UnclipFromDeviation && bRunning;   // once unclipped, clip it back below and go on
	}
	return true;
}

Refusal Procedure::Cancel()
{
	if (!IsActive()) { return Refusal::NotRigging; }
	if (!CanCancel()) { return Refusal::PastNoReturn; }
	LastCompleted = Task::None;
	CurrentTask = Task::None;
	CurrentStep = Step::None;
	bRunning = false;
	bStartPending = false;
	Elapsed = 0.0;
	LastAbort = Refusal::None;
	return Refusal::None;
}

Effect Procedure::Tick(double Dt, const Situation& S)
{
	if (!IsActive()) { return Effect(); }
	if (!S.bOnRope)
	{
		Abort(Refusal::OffRope);
		return Effect();
	}
	// Before the point of no return nothing holds you at the bolt but your arm.
	const bool bAtBolt = CurrentTask != Task::ChangeToUp && CurrentTask != Task::ChangeToDown && CurrentTask != Task::KnotDown && CurrentTask != Task::KnotUp;
	if (bAtBolt && CanCancel() && TD::Rope::Length(S.Harness - BoltPosition) > Limit.ReachM + Limit.LeaveReachMarginM)
	{
		Abort(Refusal::PulledAway);
		return Effect();
	}
	if (!bRunning) { return Effect(); }

	Elapsed += Dt > 0.0 ? Dt : 0.0;
	if (bStartPending)
	{
		bStartPending = false;
		const Effect Started = StartEffectOf(CurrentStep);
		if (Started.Kind != EffectKind::None) { return Started; }
	}
	const double Duration = GetStepDuration();
	if (Elapsed < Duration) { return Effect(); }

	Elapsed = Duration;
	bRunning = false;
	const Effect Done = EndEffectOf(CurrentStep, S);
	if (GetNextStep() == Step::None)
	{
		Finish();
	}
	return Done;
}

Effect Procedure::StartEffectOf(Step Started) const
{
	Effect E;
	if (Started == Step::DownOntoIt || Started == Step::CrollOverKnot)
	{
		E.Kind = Started == Step::DownOntoIt ? EffectKind::PassJointDown : EffectKind::PassJointUp;
		E.Position = BoltPosition;
	}
	else if (Started == Step::MoveCrollAbove)
	{
		// Standing up in the footloop puts the weight on the hand jammer, already on the rope above the knot.
		E.Kind = EffectKind::PassRebelayUp;
		E.Position = BoltPosition;
	}
	else if (Started == Step::TransferDescender)
	{
		// Sitting onto the cowstail puts the weight on the bolt: from here the climber hangs from the rebelay
		// (cowstail now, the rope below the knot once the descender is moved; both about this long).
		E.Kind = EffectKind::AddRebelay;
		E.Position = BoltPosition + Vec3(0.0, 0.0, -Limit.KnotDropM);
	}
	return E;
}

Effect Procedure::EndEffectOf(Step Done, const Situation& S) const
{
	Effect E;
	if (Done == Step::StandOverLip)
	{
		E.Kind = EffectKind::PassLipUp;
		E.Position = BoltPosition;
		return E;
	}
	if (Done == Step::RemoveDescender || Done == Step::RemoveJammer)
	{
		E.Kind = Done == Step::RemoveDescender ? EffectKind::SwitchToAscent : EffectKind::SwitchToDescent;
		E.Position = S.Harness;
		return E;
	}
	if (Done == Step::UnclipFromDeviation)
	{
		E.Kind = EffectKind::RemoveDeviation;
		E.Position = BoltPosition;
		return E;
	}
	if (Done == Step::ClipRope)
	{
		// The rope above the climber: the last pass point (deviation or wrap), else the anchor.
		Vec3 Above = BoltPosition + Vec3(0.0, 0.0, 1.0);
		if (S.Points != nullptr && !S.Points->empty())
		{
			Above = S.Points->back().Position;
		}
		E.Kind = EffectKind::PassDeviation;
		E.Position = DeviationKarabiner(BoltPosition, Above, Limit.SlingLengthM);
	}
	return E;
}

Step Procedure::GetNextStep() const
{
	if (!IsActive()) { return Step::None; }
	const StepList L = StepsOf(CurrentTask);
	const int I = IndexOf(CurrentTask, CurrentStep);
	return (I >= 0 && I + 1 < L.Count) ? L.Steps[I + 1] : Step::None;
}

int Procedure::GetStepNumber() const { return IsActive() ? IndexOf(CurrentTask, CurrentStep) + 1 : 0; }

int Procedure::GetStepCount() const { return StepsOf(CurrentTask).Count; }

double Procedure::GetStepDuration() const { return StepSeconds(Time, CurrentStep); }

void Procedure::Finish()
{
	LastCompleted = CurrentTask;
	LastAbort = Refusal::None;
	CurrentTask = Task::None;
	CurrentStep = Step::None;
	bRunning = false;
	bStartPending = false;
	Elapsed = 0.0;
}

void Procedure::Abort(Refusal Why)
{
	LastAbort = Why;
	CurrentTask = Task::None;
	CurrentStep = Step::None;
	bRunning = false;
	bStartPending = false;
	Elapsed = 0.0;
}

double StepSeconds(const Timings& T, Step S)
{
	switch (S)
	{
	case Step::ClipCowstail: return T.ClipCowstail;
	case Step::TieKnot: return T.TieKnot;
	case Step::ClipKnot: return T.ClipKnot;
	case Step::TransferDescender: return T.TransferDescender;
	case Step::UnclipCowstail: return T.UnclipCowstail;
	case Step::ClipSling: return T.ClipSling;
	case Step::ClipRope: return T.ClipRope;
	case Step::MoveJammerAbove: return T.MoveJammerAbove;
	case Step::MoveCrollAbove: return T.MoveCrollAbove;
	case Step::UnclipFromDeviation: return T.UnclipFromDeviation;
	case Step::ReclipBelow: return T.ReclipBelow;
	case Step::FitCroll: return T.FitCroll;
	case Step::FitJammer: return T.FitJammer;
	case Step::RemoveDescender: return T.RemoveDescender;
	case Step::FitDescender: return T.FitDescender;
	case Step::SitOnDescender: return T.SitOnDescender;
	case Step::RemoveJammer: return T.RemoveJammer;
	case Step::FeetOnLip: return T.FeetOnLip;
	case Step::JammerOverLip: return T.JammerOverLip;
	case Step::StandOverLip: return T.StandOverLip;
	case Step::AscendersAbove: return T.AscendersAbove;
	case Step::WeightOnCroll: return T.WeightOnCroll;
	case Step::DescenderUnder: return T.DescenderUnder;
	case Step::DownOntoIt: return T.DownOntoIt;
	case Step::AscendersOff: return T.AscendersOff;
	case Step::JammerOverKnot: return T.JammerOverKnot;
	case Step::CrollOverKnot: return T.CrollOverKnot;
	default: return 0.0;
	}
}

const char* StepLabel(Step S)
{
	switch (S)
	{
	case Step::ClipCowstail: return "Clip your cowstail into the hanger";
	case Step::TieKnot: return "Tie a figure-8 on a bight below you";
	case Step::ClipKnot: return "Clip the knot into the hanger with a maillon";
	case Step::TransferDescender: return "Sit on the cowstail, move the descender below the knot";
	case Step::UnclipCowstail: return "Weight back onto the rope, unclip the cowstail";   // the descender going down, the ascenders going up
	case Step::ClipSling: return "Clip a sling to the deviation hanger";
	case Step::ClipRope: return "Clip the rope above you into the deviation";
	case Step::MoveJammerAbove: return "Move your hand ascender above the knot";
	case Step::MoveCrollAbove: return "Stand in the footloop, move your chest ascender above the knot";
	case Step::UnclipFromDeviation: return "Unclip the rope from the deviation";
	case Step::ReclipBelow: return "Clip the rope back into the deviation below you";
	case Step::FitCroll: return "Clip your chest ascender onto the rope above the descender";
	case Step::FitJammer: return "Clip the hand ascender above it, a foot in the footloop";
	case Step::RemoveDescender: return "Stand up, unload the descender and take it off the rope";
	case Step::FitDescender: return "Thread the descender onto the rope below you and lock it";
	case Step::SitOnDescender: return "Stand in the footloop, open the chest ascender, sit back onto the descender";
	case Step::RemoveJammer: return "Take the hand ascender off the rope";
	case Step::FeetOnLip: return "Get your feet up on the wall under the lip";
	case Step::JammerOverLip: return "Pull the rope off the edge, push the hand ascender over it";
	case Step::StandOverLip: return "Stand in the footloop and get your chest over the lip";
	case Step::AscendersAbove: return "Hand and chest ascender onto the rope above the descender";
	case Step::WeightOnCroll: return "Stand up, sit back: the ascenders have your weight now";
	case Step::DescenderUnder: return "Descender off, and on again under the knot; lock it";
	case Step::DownOntoIt: return "Chest ascender off, step down until the descender holds";
	case Step::AscendersOff: return "Take the hand ascender off the rope";
	case Step::JammerOverKnot: return "Hand ascender off, and on again above the knot";
	case Step::CrollOverKnot: return "Stand in the footloop, chest ascender over the knot";
	default: return "";
	}
}

const char* RefusalLabel(Refusal R)
{
	switch (R)
	{
	case Refusal::NotOnRope: return "You're not on a rope";
	case Refusal::Busy: return "Finish what you're rigging first";
	case Refusal::NotRigging: return "Nothing to rig here";
	case Refusal::Moving: return "Hang still first";
	case Refusal::OutOfReach: return "The bolt is out of reach";
	case Refusal::BoltBelow: return "The bolt is below you: descend a little";
	case Refusal::BoltAbove: return "The bolt is above your reach";
	case Refusal::AlreadyRigged: return "The rope is already rigged there";
	case Refusal::StepRunning: return "Still on this step";
	case Refusal::PastNoReturn: return "Too late to back out: finish the rebelay";
	case Refusal::PulledAway: return "Pulled out of reach: rigging abandoned";
	case Refusal::OffRope: return "Off the rope: rigging abandoned";
	case Refusal::NoKnotAbove: return "No rebelay knot just above you: climb up to it";
	case Refusal::NoDeviationAbove: return "No deviation within reach above you";
	case Refusal::AlreadyAscending: return "Your ascenders are already on the rope";
	case Refusal::AlreadyDescending: return "Your descender is already on the rope";
	case Refusal::NeedDescender: return "You're on your ascenders: change over to the descender first";
	case Refusal::NeedAscenders: return "You're on your descender: change over to the ascenders first";
	case Refusal::NoLipAbove: return "No lip just above you: climb up to it";
	case Refusal::NoJointBelow: return "The knot is further down: a hand's breadth above it is right";
	case Refusal::NoJointAbove: return "The knot is further up: climb until your chest ascender is under it";
	case Refusal::JointJammed: return "The knot is jammed in your descender: change over, climb a little, change back";
	default: return "";
	}
}

const char* TaskLabel(Task T)
{
	switch (T)
	{
	case Task::Rebelay: return "rebelay";
	case Task::Deviation: return "deviation";
	case Task::RebelayUp: return "rebelay, going up";
	case Task::DeviationUp: return "deviation, going up";
	case Task::ChangeToUp: return "changeover to climbing";
	case Task::ChangeToDown: return "changeover to descending";
	case Task::LipUp: return "over the lip";
	case Task::KnotDown: return "past the knot";
	case Task::KnotUp: return "past the knot, going up";
	default: return "";
	}
}

Vec3 DeviationKarabiner(const Vec3& Bolt, const Vec3& RopeAbove, double SlingLength)
{
	const Vec3 Down(0.0, 0.0, -1.0);
	Vec3 Krab = Bolt + Down * SlingLength;
	for (int I = 0; I < 8; ++I)
	{
		const Vec3 Pull = TD::Rope::SafeNormal(RopeAbove - Krab, Vec3(0.0, 0.0, 1.0)) + Down;
		if (TD::Rope::Length(Pull) < 1e-6)
		{
			return Bolt + Down * SlingLength;
		}
		Krab = Bolt + TD::Rope::SafeNormal(Pull) * SlingLength;
	}
	return Krab;
}
} // namespace TD::Rig
