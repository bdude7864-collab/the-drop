// THE DROP - injury model tests: drops, soft ground, rope catches from the real solver, adding up, swings into rock,
// going through glass.
#include "../Source/TheDrop/Body/TDInjury.h"
#include "../Source/TheDrop/Rope/TDRopeSolver.h"

#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Body;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

double DropSpeed(double Height) { return std::sqrt(2.0 * 9.81 * Height); }

void TestDrops()
{
	const double Heights[] = {0.5, 1.0, 2.0, 4.0, 7.0, 12.0};
	const Severity Expect[] = {Severity::None, Severity::Jolt, Severity::Minor, Severity::Serious, Severity::Critical, Severity::Fatal};
	bool bOk = true;
	char B[300] = "";
	int N = 0;
	for (int I = 0; I < 6; ++I)
	{
		Condition C;
		const Severity S = C.Land(DropSpeed(Heights[I]));
		bOk = bOk && S == Expect[I];
		N += std::snprintf(B + N, sizeof B - N, "%.1f m: %s  ", Heights[I], SeverityLabel(S));
	}
	Report("i1 drops onto rock: 0.5 m fine ... 12 m fatal", bOk, B);
}

void TestSoftGround()
{
	Condition Rock, Soil;
	const Severity A = Rock.Land(DropSpeed(2.0), 1.0);
	const Severity S = Soil.Land(DropSpeed(2.0), 0.8);
	char B[120];
	std::snprintf(B, sizeof B, "2 m onto rock: %s, onto soft soil: %s", SeverityLabel(A), SeverityLabel(S));
	Report("i2 soft ground takes the edge off", A == Severity::Minor && S == Severity::Jolt, B);
}

class Catches : public TD::Rope::IRopeListener
{
public:
	std::vector<TD::Rope::CatchEvent> Events;
	void OnCatch(const TD::Rope::CatchEvent& E) override { Events.push_back(E); }
};

double FallOntoRope(double RopeLength, double FallFactor)
{
	using namespace TD::Rope;
	RopeSolver S;
	Catches L;
	S.SetListener(&L);
	S.ClipIn(Vec3(0, 0, 100.0), RopeLength);
	// Start above the anchor so the fall before the rope comes tight is FallFactor x RopeLength.
	S.SetClimberState(Vec3(0.01, 0, 100.0 + (FallFactor - 1.0) * RopeLength), Vec3());
	S.SetFeed(0.0);
	for (int I = 0; I < 60 * 6; ++I) { S.Step(1.0 / 60.0); }
	double Peak = 0.0;
	for (const CatchEvent& E : L.Events) { Peak = (std::max)(Peak, E.PeakForce); }
	return Peak;
}

void TestCatches()
{
	const double F03 = FallOntoRope(4.0, 0.3);
	const double F1 = FallOntoRope(4.0, 1.0);
	const double F2 = FallOntoRope(4.0, 2.0);
	Condition A, B1, C;
	const Severity S03 = A.Catch(F03), S1 = B1.Catch(F1), S2 = C.Catch(F2);
	char B[260];
	std::snprintf(B, sizeof B, "static rope, 4 m out: FF0.3 %.1f kN %s | FF1 %.1f kN %s | FF2 %.1f kN %s",
		F03 / 1000.0, SeverityLabel(S03), F1 / 1000.0, SeverityLabel(S1), F2 / 1000.0, SeverityLabel(S2));
	const bool bOk = F03 > 0.0 && F1 > F03 && F2 > F1 && S03 <= Severity::Jolt && S1 >= Severity::Jolt && S2 >= Severity::Minor && S2 > S1;
	Report("i3 rope catches: harder fall factor, harder hit", bOk, B);
}

void TestAddingUp()
{
	Condition C;
	C.Add(Severity::Minor);
	C.Add(Severity::Serious);
	const Effects E = C.GetEffects();
	Condition D;
	D.Add(Severity::Critical);
	const Severity Second = D.Add(Severity::Critical);
	Condition J;
	J.Add(Severity::Jolt);
	const Effects EJ = J.GetEffects();
	char B[240];
	std::snprintf(B, sizeof B, "minor+serious: worst %s, %d injuries, walk x%.2f climb x%.2f rig x%.2f | critical twice: %s | a jolt: walk x%.2f, winded %.1f s",
		SeverityLabel(C.GetWorst()), C.GetInjuryCount(), E.MoveSpeed, E.ClimbRate, E.RigTime, SeverityLabel(Second), EJ.MoveSpeed, EJ.WindedSeconds);
	const bool bOk = C.GetWorst() == Severity::Serious && C.GetInjuryCount() == 2 && std::fabs(E.MoveSpeed - 0.57) < 0.01 &&
		Second == Severity::Fatal && D.IsDead() && D.GetEffects().bDead && EJ.MoveSpeed == 1.0 && EJ.WindedSeconds == 1.5;
	Report("i4 injuries add up; a second critical one is fatal; a jolt leaves nothing lasting", bOk, B);
}

void TestSwingIntoRock()
{
	Condition A, A2, B1, C;
	const Severity S3 = A.SwingInto(3.0), S38 = A2.SwingInto(3.8), S5 = B1.SwingInto(5.0), S9 = C.SwingInto(9.0);
	char B[160];
	std::snprintf(B, sizeof B, "3 m/s %s, 3.8 m/s %s, 5 m/s %s, 9 m/s %s", SeverityLabel(S3), SeverityLabel(S38), SeverityLabel(S5), SeverityLabel(S9));
	// 3 m/s you take on your feet and hands; above 3.5 it winds you
	Report("i5 swinging into rock hurts at lower speeds than landing", S3 == Severity::None && S38 == Severity::Jolt && S5 == Severity::Minor && S9 == Severity::Critical, B);
}
void TestGlass()
{
	Condition A, B1, C;
	const Severity S2 = A.CutBy(1.7), S3 = B1.CutBy(3.3), S5 = C.CutBy(5.0);
	char B[160];
	std::snprintf(B, sizeof B, "1.7 m/s %s, 3.3 m/s %s, 5 m/s %s", SeverityLabel(S2), SeverityLabel(S3), SeverityLabel(S5));
	Report("i6 going through glass: a stumble scratches, a jog cuts, a run cuts deep", S2 == Severity::Jolt && S3 == Severity::Minor && S5 == Severity::Serious, B);
}
void TestTreatment()
{
	// a sprained ankle, then cuts through a window, then a broken leg
	Condition C;
	C.Land(DropSpeed(2.2));
	C.CutBy(3.0);
	C.Land(DropSpeed(4.0));
	const Effects Before = C.GetEffects();
	const Treatment T1 = C.Treat();   // the break first: splinted
	const Effects Splinted = C.GetEffects();
	const Treatment T2 = C.Treat();
	const Treatment T3 = C.Treat();
	const Treatment T4 = C.Treat();   // nothing left
	const Effects After = C.GetEffects();
	char B[400];
	std::snprintf(B, sizeof B, "first: %s %s -> %s, move %.2f -> %.2f; then %s, %s; 4th done %d; move %.2f, worst %s, %d still hurting",
		InjuryLabel(T1.Was, T1.From), SeverityLabel(T1.Was), SeverityLabel(T1.Now), Before.MoveSpeed, Splinted.MoveSpeed,
		InjuryLabel(T2.Was, T2.From), InjuryLabel(T3.Was, T3.From), T4.bDone, After.MoveSpeed, SeverityLabel(C.GetWorst()),
		C.GetInjuryCount());
	Report("i7 med kits: worst first, one step each, once per injury", T1.bDone && T1.Was == Severity::Serious
		&& T1.Now == Severity::Minor && T1.From == Cause::Landing && Splinted.MoveSpeed > Before.MoveSpeed && T2.bDone
		&& T3.bDone && !T4.bDone && C.GetWorst() == Severity::Minor && C.GetInjuryCount() == 1
		&& After.MoveSpeed > 0.8 && After.MoveSpeed < 0.9, B);
}

void TestTreatmentLimits()
{
	Condition Dead;
	Dead.Land(DropSpeed(14.0));
	const Treatment T = Dead.Treat();
	Condition Twice;
	Twice.Catch(13000.0);            // critical
	Twice.Treat();                   // stabilised: serious
	const Severity Second = Twice.Catch(13000.0);
	Condition Winded;
	Winded.Land(DropSpeed(1.0));
	char B[200];
	std::snprintf(B, sizeof B, "dead: treated %d; a critical after a stabilised one: %s; winded only: can treat %d, worst %s",
		T.bDone, SeverityLabel(Second), Winded.CanTreat(), SeverityLabel(Winded.GetWorst()));
	Report("i8 no treating the dead or a wind knocked out; a stabilised critical isn't a death sentence", !T.bDone
		&& Second == Severity::Critical && !Twice.IsDead() && !Winded.CanTreat() && Winded.GetWorst() == Severity::Jolt, B);
}

void TestGlimStrike()
{
	// a Glim knocks you down and drags at you: a serious shoulder injury that a med kit straps, never gore
	Condition C;
	const Severity S = C.Add(Severity::Serious, Cause::Glim);
	const Treatment T = C.Treat();
	char B[200];
	std::snprintf(B, sizeof B, "%s from %s; treated: %s -> %s", InjuryLabel(S, Cause::Glim), CauseLabel(Cause::Glim),
		SeverityLabel(T.Was), SeverityLabel(T.Now));
	Report("i9 a Glim strike: serious, a dislocated shoulder, one step better strapped", S == Severity::Serious
		&& std::string(InjuryLabel(S, Cause::Glim)) == "dislocated shoulder" && T.bDone && T.Now == Severity::Minor, B);
}
} // namespace

int main()
{
	TestDrops();
	TestSoftGround();
	TestCatches();
	TestAddingUp();
	TestSwingIntoRock();
	TestGlass();
	TestTreatment();
	TestTreatmentLimits();
	TestGlimStrike();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
