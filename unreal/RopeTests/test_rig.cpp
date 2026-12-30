// THE DROP - rigging procedure tests (rebelay, deviation), driven against the real rope solver the way the
// UE wrapper drives them: tick the procedure, apply its effect to the solver, step the solver.
#include "../Source/TheDrop/Rope/TDRigging.h"

#include <cmath>
#include <cstdio>
#include <vector>

using namespace TD::Rope;
using namespace TD::Rig;

namespace
{
constexpr double TopZ = 50.0;
constexpr double RebelayZ = 33.8;
constexpr double DeviationZ = 28.0;
constexpr double Dt = 1.0 / 60.0;

int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

void Hang(RopeSolver& S, double Rope, double Settle)
{
	S.ClipIn(Vec3(0, 0, TopZ), Rope);
	S.SetClimberState(Vec3(0, 0, TopZ - Rope), Vec3());
	S.SetFeed(0.0);
	const int Frames = static_cast<int>(std::lround(Settle / Dt));
	for (int I = 0; I < Frames; ++I) { S.Step(Dt); }
}

struct DriveResult
{
	double Seconds = 0.0;
	int Rebelays = 0;
	int Deviations = 0;
	int Advances = 0;
	double TensionBeforeEffect = 0.0;  // the frame before the first rope change
	double TensionAfterEffect = 0.0;   // one frame after it
	double EffectAt = -1.0;            // s into the procedure
};

// Wrapper stand-in: the descender stays locked while rigging; Advance() is pressed as soon as a step finishes.
DriveResult Drive(RopeSolver& S, Procedure& P, double MaxSeconds)
{
	DriveResult R;
	while (P.IsActive() && R.Seconds < MaxSeconds)
	{
		const double TBefore = S.GetTension();
		const Effect E = P.Tick(Dt, Situation::FromSolver(S));
		if (E.Kind == EffectKind::AddRebelay) { S.AddRebelay(E.Position); ++R.Rebelays; }
		if (E.Kind == EffectKind::PassDeviation) { S.PassDeviation(E.Position); ++R.Deviations; }
		if (E.Kind == EffectKind::PassRebelayUp && S.PassRebelayUp()) { ++R.Rebelays; }
		if (E.Kind == EffectKind::RemoveDeviation && S.RemoveDeviation(E.Position, 0.05)) { ++R.Deviations; }
		if (P.IsActive() && !P.IsStepRunning() && P.Advance() == Refusal::None) { ++R.Advances; }
		S.SetFeed(0.0);
		S.Step(Dt);
		R.Seconds += Dt;
		if (E.Kind != EffectKind::None && R.EffectAt < 0.0)
		{
			R.EffectAt = R.Seconds;
			R.TensionBeforeEffect = TBefore;
			R.TensionAfterEffect = S.GetTension();
		}
	}
	return R;
}

Situation Still(const Vec3& Harness, const std::vector<RopePoint>* Points)
{
	Situation S;
	S.bOnRope = true;
	S.Harness = Harness;
	S.Points = Points;
	return S;
}

void TestRefusals()
{
	std::vector<RopePoint> Pts(1);
	Pts[0].Position = Vec3(0, 0, TopZ);
	const Vec3 H(0, 0, 30.0);
	Procedure P;
	Situation Off = Still(H, &Pts);
	Off.bOnRope = false;
	Situation Moving = Still(H, &Pts);
	Moving.Velocity = Vec3(0.5, 0, 0);

	std::vector<RopePoint> Anchored(1);
	Anchored[0].Position = Vec3(0.4, 0, 30.5 - 0.08);
	std::vector<RopePoint> Deviated(2);
	Deviated[0].Position = Vec3(0, 0, TopZ);
	Deviated[1].Position = Vec3(0.1, 0, 30.4);
	Deviated[1].Kind = PointKind::Deviation;

	const bool bOk =
		P.Begin(Task::Rebelay, Vec3(0.4, 0, 30.5), Off) == Refusal::NotOnRope &&
		P.Begin(Task::Rebelay, Vec3(0.4, 0, 30.5), Moving) == Refusal::Moving &&
		P.Begin(Task::Rebelay, Vec3(0.4, 0, 29.5), Still(H, &Pts)) == Refusal::BoltBelow &&
		P.Begin(Task::Rebelay, H + Vec3(0.4, 0, 0.05), Still(H, &Pts)) == Refusal::BoltBelow &&   // at the waist: no
		P.Begin(Task::Rebelay, Vec3(0.2, 0, 31.2), Still(H, &Pts)) == Refusal::BoltAbove &&
		P.Begin(Task::Rebelay, Vec3(1.5, 0, 30.2), Still(H, &Pts)) == Refusal::OutOfReach &&
		P.Begin(Task::Rebelay, Vec3(0.4, 0, 30.5), Still(H, &Anchored)) == Refusal::AlreadyRigged &&
		P.Begin(Task::Deviation, Vec3(0.6, 0, 30.4), Still(H, &Deviated)) == Refusal::AlreadyRigged &&
		P.Advance() == Refusal::NotRigging && P.Cancel() == Refusal::NotRigging && !P.IsActive() &&
		P.Begin(Task::Rebelay, Vec3(0.4, 0, 30.5), Still(H, &Pts)) == Refusal::None &&
		P.Begin(Task::Deviation, Vec3(0.4, 0, 30.5), Still(H, &Pts)) == Refusal::Busy;
	Report("r1 refusals (off rope, moving, below, above, reach, already rigged, busy)", bOk, "");
}

void TestRebelay()
{
	RopeSolver S;
	Hang(S, TopZ - RebelayZ + 0.3, 30.0);
	const Vec3 H0 = S.GetPosition();
	const Vec3 Bolt = H0 + Vec3(0.5, 0, 0.6);
	const double T0 = S.GetTension();

	Procedure P;
	const Refusal Start = P.Begin(Task::Rebelay, Bolt, Situation::FromSolver(S));
	const bool bFirstStep = P.GetStep() == Step::ClipCowstail && P.IsStepRunning() && P.GetStepNumber() == 1 && P.GetStepCount() == 5;
	const DriveResult R = Drive(S, P, 120.0);
	const Timings& T = P.Time;
	const double Expected = T.ClipCowstail + T.TieKnot + T.ClipKnot + T.TransferDescender + T.UnclipCowstail;
	const Vec3 Anchor = S.GetPoints().front().Position;
	const double AnchorErr = Length(Anchor - (Bolt + Vec3(0, 0, -P.Limit.KnotDropM)));
	const double ZRigged = S.GetPosition().Z;
	const double UnderBolt = std::hypot(S.GetPosition().X - Anchor.X, S.GetPosition().Y - Anchor.Y);
	const double ReanchorAt = T.ClipCowstail + T.TieKnot + T.ClipKnot;

	// Carry on down from the rebelay.
	S.SetFeed(0.9);
	for (int I = 0; I < 180; ++I) { S.Step(Dt); }
	S.SetFeed(0.0);
	const double Dropped = ZRigged - S.GetPosition().Z;

	char B[360];
	std::snprintf(B, sizeof B, "%.1f s (expected %.1f), %d advances, re-anchored once at %.1f s (expected %.1f), anchor err %.3f m, "
		"tension %.0f -> %.0f -> %.0f N, swinging %.2f m off plumb (started 0.50, no wall to damp it), then %.2f m down from it",
		R.Seconds, Expected, R.Advances, R.EffectAt, ReanchorAt, AnchorErr, T0, R.TensionBeforeEffect, R.TensionAfterEffect, UnderBolt, Dropped);
	const bool bOk = Start == Refusal::None && bFirstStep && R.Rebelays == 1 && R.Advances == 4 && !P.IsActive() &&
		P.GetLastCompleted() == Task::Rebelay && std::fabs(R.Seconds - Expected) < 0.1 && std::fabs(R.EffectAt - ReanchorAt) < 0.1 &&
		AnchorErr < 1e-6 && std::fabs(R.TensionAfterEffect - R.TensionBeforeEffect) < 0.1 * T0 && UnderBolt < 0.55 && Dropped > 1.5 &&
		S.GetContactCount() == 0;
	Report("r2 rebelay: five steps, ~26 s, weight onto the bolt as the transfer starts, descend on", bOk, B);
}

void TestCancelAndNoReturn()
{
	RopeSolver S;
	Hang(S, TopZ - RebelayZ + 0.3, 30.0);
	const Vec3 Bolt = S.GetPosition() + Vec3(0.5, 0, 0.6);
	Procedure P;
	P.Begin(Task::Rebelay, Bolt, Situation::FromSolver(S));
	const bool bRunningRefused = P.Advance() == Refusal::StepRunning;
	const bool bEarlyCancel = P.Cancel() == Refusal::None && !P.IsActive();

	// Again, up to the descender transfer.
	P.Begin(Task::Rebelay, Bolt, Situation::FromSolver(S));
	int Guard = 0;
	while (P.GetStep() != Step::TransferDescender && Guard++ < 5000)
	{
		P.Tick(Dt, Situation::FromSolver(S));
		if (!P.IsStepRunning()) { P.Advance(); }
	}
	const bool bLateCancel = P.Cancel() == Refusal::PastNoReturn && P.IsActive() && !P.CanCancel();
	const Vec3 AnchorBefore = S.GetPoints().front().Position;
	char B[160];
	std::snprintf(B, sizeof B, "running advance refused %d, early cancel %d, cancel during transfer refused %d, rope untouched %d",
		bRunningRefused, bEarlyCancel, bLateCancel, Length(AnchorBefore - Vec3(0, 0, TopZ)) < 1e-9);
	Report("r3 cancel before the transfer only", bRunningRefused && bEarlyCancel && bLateCancel && Length(AnchorBefore - Vec3(0, 0, TopZ)) < 1e-9, B);
}

void TestPulledAway()
{
	std::vector<RopePoint> Pts(1);
	Pts[0].Position = Vec3(0, 0, TopZ);
	Procedure P;
	P.Begin(Task::Rebelay, Vec3(0.5, 0, 30.6), Still(Vec3(0, 0, 30.0), &Pts));
	P.Tick(1.0, Still(Vec3(0.2, 0, 30.0), &Pts));                 // a small shift is fine
	const bool bStill = P.IsActive();
	P.Tick(Dt, Still(Vec3(-1.6, 0, 29.5), &Pts));                 // swung 2+ m off the bolt
	const bool bAborted = !P.IsActive() && P.GetLastAbort() == Refusal::PulledAway;
	Situation Off = Still(Vec3(0, 0, 30.0), &Pts);
	P.Begin(Task::Deviation, Vec3(0.5, 0, 30.6), Still(Vec3(0, 0, 30.0), &Pts));
	Off.bOnRope = false;
	P.Tick(Dt, Off);
	const bool bOff = !P.IsActive() && P.GetLastAbort() == Refusal::OffRope;
	Report("r4 aborts: pulled out of reach, off the rope", bStill && bAborted && bOff, "");
}

void TestDeviation()
{
	RopeSolver S;
	Hang(S, TopZ - DeviationZ, 30.0);
	const Vec3 Bolt = S.GetPosition() + Vec3(0.9, 0, 0.3);
	Procedure P;
	const Refusal Start = P.Begin(Task::Deviation, Bolt, Situation::FromSolver(S));
	const DriveResult R = Drive(S, P, 30.0);
	// Let the climber swing in under the karabiner and settle.
	for (int I = 0; I < 60 * 40; ++I) { S.Step(Dt); }
	const std::vector<RopePoint>& Pts = S.GetPoints();
	const bool bHasDev = Pts.size() == 2 && Pts[1].Kind == PointKind::Deviation;
	const Vec3 Krab = bHasDev ? Pts[1].Position : Vec3();
	const double Sling = Length(Krab - Bolt);
	const double UnderKrab = std::hypot(S.GetPosition().X - Krab.X, S.GetPosition().Y - Krab.Y);
	char B[320];
	std::snprintf(B, sizeof B, "%.1f s, karabiner (%.2f, %.2f) sling %.2f m, climber %.2f m off the plumb line, climber %.0f N, anchor %.0f N",
		R.Seconds, Krab.X, Krab.Z, Sling, UnderKrab, S.GetTension(), S.GetAnchorLoad());
	const bool bOk = Start == Refusal::None && R.Deviations == 1 && bHasDev && std::fabs(R.Seconds - 6.0) < 0.1 &&
		std::fabs(Sling - P.Limit.SlingLengthM) < 1e-6 && Krab.X < Bolt.X && UnderKrab < 0.25 && S.GetAnchorLoad() < S.GetTension() * 1.01;
	Report("r5 deviation: two steps, ~6 s, karabiner on the sling, climber hangs under it", bOk, B);
}

void TestKarabinerGeometry()
{
	const Vec3 Bolt(1.0, 0, 10.0);
	const Vec3 Straight = DeviationKarabiner(Bolt, Vec3(1.0, 0, 20.0), 0.6);
	const Vec3 Side = DeviationKarabiner(Bolt, Vec3(0.0, 0, 20.0), 0.6);
	const bool bStraight = Length(Straight - Vec3(1.0, 0, 9.4)) < 1e-9;
	const bool bSide = std::fabs(Length(Side - Bolt) - 0.6) < 1e-9 && Side.X < Bolt.X - 0.4 && std::fabs(Side.Z - Bolt.Z) < 0.2;
	char B[200];
	std::snprintf(B, sizeof B, "in line: (%.2f, %.2f), rope 1 m to the side: (%.2f, %.2f)", Straight.X, Straight.Z, Side.X, Side.Z);
	Report("r6 deviation karabiner hangs along the rope pull", bStraight && bSide, B);
}
// Climb like a player holding F: a stroke every 0.35 s, until strokes stop going in (at the anchor) or Seconds pass.
double ClimbUp(RopeSolver& S, double Seconds)
{
	double T = 0.0;
	double Cooldown = 0.0;
	int Refused = 0;
	while (T < Seconds && Refused < 6)
	{
		Cooldown -= Dt;
		if (Cooldown <= 0.0)
		{
			Refused = S.AscendStep(0.4) ? 0 : Refused + 1;
			Cooldown = 0.35;
		}
		S.SetFeed(0.0);
		S.Step(Dt);
		T += Dt;
	}
	for (int I = 0; I < 240; ++I) { S.Step(Dt); }   // settle
	return T;
}

void TestRebelayRoundTrip()
{
	RopeSolver S;
	Hang(S, TopZ - RebelayZ + 0.3, 30.0);
	const Vec3 Bolt = S.GetPosition() + Vec3(0.3, 0, 0.6);
	Procedure P;
	P.Begin(Task::Rebelay, Bolt, Situation::FromSolver(S));
	Drive(S, P, 60.0);
	const bool bRigged = S.GetPitchesAbove() == 1;
	// Down 3 m, then back up to the knot.
	S.SetFeed(0.9);
	for (int I = 0; I < 90; ++I) { S.Step(Dt); }
	S.SetFeed(0.0);
	for (int I = 0; I < 600; ++I) { S.Step(Dt); }
	const double ZLow = S.GetPosition().Z;
	ClimbUp(S, 60.0);
	const double ZAtKnot = S.GetPosition().Z;
	const double ToKnot = Length(S.GetPoints().front().Position - S.GetPosition());

	const Refusal Start = P.BeginUp(Task::Rebelay, Situation::FromSolver(S));
	const double TBefore = S.GetTension();
	const DriveResult R = Drive(S, P, 60.0);
	for (int I = 0; I < 600; ++I) { S.Step(Dt); }
	const double ZChanged = S.GetPosition().Z;
	const bool bOnTop = S.GetPitchesAbove() == 0 && Length(S.GetPoints().front().Position - Vec3(0, 0, TopZ)) < 1e-9;
	const double ZBeforeClimb = S.GetPosition().Z;
	ClimbUp(S, 3.0);
	const double Climbed = S.GetPosition().Z - ZBeforeClimb;
	char B[400];
	std::snprintf(B, sizeof B, "rigged %d, down to %.2f, back up to %.2f (%.2f m from knot), pass: %s %.1f s, %d change, tension %.0f N before, "
		"on the top pitch %d, settled %.2f m lower (loop slack), then climbed %.2f m on it",
		bRigged, ZLow, ZAtKnot, ToKnot, RefusalLabel(Start), R.Seconds, R.Rebelays, TBefore, bOnTop, ZAtKnot - ZChanged, Climbed);
	const Timings& T = P.Time;
	const double Expected = T.ClipCowstail + T.MoveJammerAbove + T.MoveCrollAbove + T.UnclipCowstail;
	const bool bOk = bRigged && Start == Refusal::None && R.Rebelays == 1 && std::fabs(R.Seconds - Expected) < 0.1 && bOnTop &&
		ZAtKnot - ZChanged > 0.05 && ZAtKnot - ZChanged < 0.8 && Climbed > 1.0;
	Report("r7 rebelay on the way up: four steps, ~16 s, onto the pitch above, drop of a loop, climb on", bOk, B);
}

void TestDeviationRoundTrip()
{
	RopeSolver S;
	Hang(S, TopZ - DeviationZ, 30.0);
	const Vec3 Bolt = S.GetPosition() + Vec3(0.9, 0, 0.3);
	Procedure P;
	P.Begin(Task::Deviation, Bolt, Situation::FromSolver(S));
	Drive(S, P, 30.0);
	for (int I = 0; I < 60 * 20; ++I) { S.Step(Dt); }
	const int Before = S.GetContactCount();
	const Vec3 Krab = S.GetPoints().back().Position;
	// Climb up under the karabiner until it is in reach.
	double Climbed = 0.0;
	while (Length(Krab - S.GetPosition()) > P.Limit.ReachM - 0.1 && Climbed < 10.0)
	{
		if (!S.AscendStep(0.4)) { break; }
		for (int I = 0; I < 21; ++I) { S.SetFeed(0.0); S.Step(Dt); }
		Climbed += 0.4;
	}
	for (int I = 0; I < 240; ++I) { S.Step(Dt); }
	const double ToKrab = Length(Krab - S.GetPosition());
	const Refusal Start = P.BeginUp(Task::Deviation, Situation::FromSolver(S));
	const DriveResult R = Drive(S, P, 30.0);
	for (int I = 0; I < 600; ++I) { S.Step(Dt); }
	char B[300];
	std::snprintf(B, sizeof B, "contacts %d -> %d, %.2f m from the karabiner, pass: %s %.1f s, removed %d, tension %.0f N, |v| %.3f",
		Before, S.GetContactCount(), ToKrab, RefusalLabel(Start), R.Seconds, R.Deviations, S.GetTension(), Length(S.GetVelocity()));
	const bool bOk = Before == 1 && Start == Refusal::None && R.Deviations == 1 && S.GetContactCount() == 0 &&
		std::fabs(R.Seconds - 6.0) < 0.1 && std::isfinite(S.GetTension());
	Report("r8 deviation on the way up: unclip, reclip below, the rope runs straight", bOk, B);
}

void TestUpRefusals()
{
	RopeSolver S;
	Hang(S, 10.0, 20.0);
	Procedure P;
	const Refusal NoKnot = P.BeginUp(Task::Rebelay, Situation::FromSolver(S));      // anchor 10 m up, no pitch above
	const Refusal NoDev = P.BeginUp(Task::Deviation, Situation::FromSolver(S));
	S.AddRebelay(S.GetPosition() + Vec3(0, 0, 2.0));                                  // knot 2 m above: too far
	for (int I = 0; I < 600; ++I) { S.Step(Dt); }
	const Refusal Far = P.BeginUp(Task::Rebelay, Situation::FromSolver(S));
	const bool bOk = NoKnot == Refusal::NoKnotAbove && NoDev == Refusal::NoDeviationAbove && Far == Refusal::NoKnotAbove && !P.IsActive();
	char B[160];
	std::snprintf(B, sizeof B, "%s / %s / %s", RefusalLabel(NoKnot), RefusalLabel(NoDev), RefusalLabel(Far));
	Report("r9 going up: refused with no knot, no deviation, or the knot out of reach", bOk, B);
}
} // namespace

// Changeovers: three timed steps each way, refused while swinging, cancellable until the last device comes off.
double RunChangeover(RopeSolver& S, Procedure& P, Task Kind, int& Switches, bool& bLastStepLocked)
{
	double T = 0.0;
	while (P.IsActive() && T < 60.0)
	{
		const Effect E = P.Tick(Dt, Situation::FromSolver(S));
		if (E.Kind == (Kind == Task::ChangeToUp ? EffectKind::SwitchToAscent : EffectKind::SwitchToDescent)) { ++Switches; }
		const Step Last = Kind == Task::ChangeToUp ? Step::RemoveDescender : Step::RemoveJammer;
		const Step NoReturn = Kind == Task::ChangeToUp ? Step::RemoveDescender : Step::SitOnDescender;
		if (P.IsActive() && (P.GetStep() == Last || P.GetStep() == NoReturn) && P.CanCancel()) { bLastStepLocked = false; }
		if (P.IsActive() && !P.IsStepRunning()) { P.Advance(); }
		S.SetFeed(0.0);
		S.Step(Dt);
		T += Dt;
	}
	return T;
}

void TestChangeover()
{
	char B[256];
	RopeSolver S;
	Hang(S, 10.0, 10.0);
	Procedure P;
	Situation Swinging = Situation::FromSolver(S);
	Swinging.Velocity = Vec3(0.6, 0.0, 0.0);
	const bool bRefused = P.Begin(Task::ChangeToUp, Vec3(), Swinging) == Refusal::Moving;
	const bool bStarted = P.Begin(Task::ChangeToUp, Vec3(), Situation::FromSolver(S)) == Refusal::None;
	const bool bCancelEarly = P.CanCancel() && P.GetStepCount() == 3;
	int Up = 0;
	bool bUpLocked = true;
	const double TUp = RunChangeover(S, P, Task::ChangeToUp, Up, bUpLocked);
	const bool bDownStart = P.Begin(Task::ChangeToDown, Vec3(), Situation::FromSolver(S)) == Refusal::None;
	int Down = 0;
	bool bDownLocked = true;
	const double TDown = RunChangeover(S, P, Task::ChangeToDown, Down, bDownLocked);
	std::snprintf(B, sizeof B, "up %.1f s (%d switch), down %.1f s (%d switch)", TUp, Up, TDown, Down);
	const bool bOk = bRefused && bStarted && bCancelEarly && bDownStart && Up == 1 && Down == 1 && bUpLocked && bDownLocked &&
		std::fabs(TUp - 14.0) < 0.2 && std::fabs(TDown - 14.0) < 0.2 && P.GetLastCompleted() == Task::ChangeToDown;
	Report("r10 changeover down-to-up and back: three steps each, ~14 s, no backing out once a device comes off", bOk, B);
}

// Over a lip on the way up: needs the edge just above, three steps, the climber put over it at the end.
void TestLipUp()
{
	char B[200];
	std::vector<RopePoint> Pts(2);
	Pts[0].Position = Vec3(0.0, 0.0, 10.0);
	Pts[0].Kind = PointKind::Anchor;
	Pts[1].Position = Vec3(0.5, 0.0, 8.0);
	Pts[1].Kind = PointKind::Wrap;
	Procedure P;
	const bool bFar = P.BeginUp(Task::LipUp, Still(Vec3(0.6, 0.0, 6.0), &Pts)) == Refusal::NoLipAbove;
	const Situation Near = Still(Vec3(0.6, 0.0, 7.4), &Pts);
	const bool bStart = P.BeginUp(Task::LipUp, Near) == Refusal::None && P.GetStepCount() == 3 && P.CanCancel();
	int Over = 0;
	bool bLocked = true;
	double T = 0.0;
	while (P.IsActive() && T < 40.0)
	{
		const Effect E = P.Tick(Dt, Near);
		if (E.Kind == EffectKind::PassLipUp && Length(E.Position - Pts[1].Position) < 1e-9) { ++Over; }
		if (P.IsActive() && P.GetStep() == Step::StandOverLip && P.CanCancel()) { bLocked = false; }
		if (P.IsActive() && !P.IsStepRunning()) { P.Advance(); }
		T += Dt;
	}
	std::snprintf(B, sizeof B, "%.1f s, over the edge %d time(s)", T, Over);
	Report("r11 over the lip going up: edge in reach, three steps, ~13 s, no backing out while standing over", bFar && bStart && Over == 1 && bLocked && std::fabs(T - 13.0) < 0.2, B);
}

int main()
{
	TestRefusals();
	TestRebelay();
	TestCancelAndNoReturn();
	TestPulledAway();
	TestDeviation();
	TestKarabinerGeometry();
	TestRebelayRoundTrip();
	TestDeviationRoundTrip();
	TestUpRefusals();
	TestChangeover();
	TestLipUp();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
