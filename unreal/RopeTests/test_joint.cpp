// Two ropes tied to each other for a drop longer than one of them: the knot in the solver, and how one gets past it (TDRopeSolver, TDRigging). No engine.
#include "../Source/TheDrop/Rope/TDRigging.h"
#include "../Source/TheDrop/Rope/TDRopeSolver.h"

#include <cmath>
#include <cstdio>
#include <string>

using namespace TD::Rope;
namespace Rig = TD::Rig;

static int Passed = 0, Failed = 0;
static void Report(const char* Id, bool bOk, const std::string& What)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What.c_str());
	++(bOk ? Passed : Failed);
}
static std::string N(double V)
{
	char B[32];
	std::snprintf(B, sizeof B, "%.2f", V);
	return B;
}

struct Ears final : IRopeListener
{
	int Down = 0, Up = 0, Ends = 0;
	void OnJoint(bool bDown) override { ++(bDown ? Down : Up); }
	void OnRopeEnd(bool) override { ++Ends; }
};

struct Hang
{
	RopeSolver S;
	Ears E;
	Rig::Procedure P;
	double Peak = 0.0;

	explicit Hang(double Out, const std::vector<double>& Joints, double Long = 160.0)
	{
		RopeParams R;
		R.RopeLength = Long;
		S.SetParams(R);
		S.SetListener(&E);
		S.ClipIn(Vec3(0.0, 0.0, 0.0), Out);
		S.SetJoints(Joints);
		S.SetClimberState(Vec3(0.0, 0.0, -Out * 1.01), Vec3(0.0, 0.0, 0.0));
		For(4.0);
	}
	void For(double Sec, double Feed = 0.0)
	{
		S.SetFeed(Feed);
		for (double T = 0.0; T < Sec; T += 1.0 / 60.0)
		{
			S.Step(1.0 / 60.0);
			Peak = std::fmax(Peak, S.GetTension());
			const Rig::Effect Ef = P.Tick(1.0 / 60.0, Rig::Situation::FromSolver(S));
			if (Ef.Kind == Rig::EffectKind::PassJointDown) { S.PassJointDown(P.Limit.JointBelowM); }
			if (Ef.Kind == Rig::EffectKind::PassJointUp) { S.PassJointUp(P.Limit.JointBelowM); }
		}
		S.SetFeed(0.0);
	}
	// slowly down until the knot is as far away as this
	void Near(double M)
	{
		for (int I = 0; I < 9000 && S.GetJointBelow() > M; ++I) { For(1.0 / 60.0, 0.9); }
		For(3.0);
	}
	void Up(double M)
	{
		for (double Done = 0.0; Done < M; Done += 0.3) { S.AscendStep(0.3); For(0.8); }
	}
	// every step, one after the other; the seconds it took
	double Through()
	{
		double T = 0.0;
		while (P.IsActive() && T < 120.0)
		{
			For(0.25);
			T += 0.25;
			if (P.IsActive() && !P.IsStepRunning()) { (void)P.Advance(); }
		}
		return T;
	}
	Rig::Refusal Begin(Rig::Task T) { return P.Begin(T, Vec3(), Rig::Situation::FromSolver(S)); }
};

int main()
{
	{
		Hang H(20.0, {30.0});
		Report("j_far", std::fabs(H.S.GetJointBelow() - 10.0) < 0.2 && H.S.GetJointAbove() > 1e8, "ten metres above it");
		H.For(40.0, 1.0);
		Report("j_jams", H.S.IsAtJoint() && H.E.Down == 1 && H.S.GetJointBelow() < 0.1 && H.S.GetPosition().Z > -31.5, "whoever does not look runs into it, and hangs there: " + N(-H.S.GetPosition().Z) + " m down");
		H.For(5.0, 1.0);
		Report("j_once", H.E.Down == 1 && H.E.Ends == 0, "said once; it is not the end of the rope");
		Report("j_stuck", H.Begin(Rig::Task::KnotDown) == Rig::Refusal::JointJammed, "and cannot work there");
		H.Up(0.6);
		Report("j_free", !H.S.IsAtJoint() && H.S.GetJointBelow() > 0.3, "a little up again, and there is room: " + N(H.S.GetJointBelow()));
	}
	{
		Hang H(20.0, {30.0});
		Report("k_early", H.Begin(Rig::Task::KnotDown) == Rig::Refusal::NoJointBelow, "ten metres above it there is nothing to pass");
		H.Near(0.25);
		const double Before = -H.S.GetPosition().Z;
		Report("k_near", H.S.GetJointBelow() > 0.08 && H.S.GetJointBelow() < 0.6, "a hand above it: " + N(H.S.GetJointBelow()));
		H.Peak = 0.0;
		const Rig::Refusal R = H.Begin(Rig::Task::KnotDown);
		const double Took = H.Through();
		H.For(3.0);
		const double After = -H.S.GetPosition().Z, Weight = H.S.GetParams().MassKg * H.S.GetParams().Gravity;
		Report("k_down", R == Rig::Refusal::None && H.S.GetJointsPassed() == 1 && H.P.GetLastCompleted() == Rig::Task::KnotDown, "five steps, " + N(Took) + " s, and it is above him");
		Report("k_lower", After - Before > 0.35 && After - Before < 1.1, "he sits " + N(After - Before) + " m lower");
		Report("k_soft", H.Peak < 1.6 * Weight, "without a jerk: at most " + N(H.Peak / Weight) + " times his weight");
		H.For(10.0, 1.0);
		Report("k_on", -H.S.GetPosition().Z > After + 3.0 && H.E.Down == 0, "and on he goes");
		// and back up
		for (int I = 0; I < 400 && H.S.GetJointAbove() > 0.05; ++I) { H.Up(0.3); }
		H.For(1.0);
		Report("k_under", H.E.Up == 1 && H.S.GetJointAbove() < 0.1, "on the way up the ascender stops under it");
		H.Up(1.2);
		Report("k_stays", H.S.GetJointAbove() < 0.1, "and does not go through");
		const Rig::Refusal RU = H.Begin(Rig::Task::KnotUp);
		(void)H.Through();
		H.For(3.0);
		Report("k_up", RU == Rig::Refusal::None && H.S.GetJointsPassed() == 0 && H.S.GetJointBelow() > 0.2 && H.S.GetJointBelow() < 0.5, "two steps, and it is under him: " + N(H.S.GetJointBelow()));
		const double Was = -H.S.GetPosition().Z;
		H.Up(1.5);
		Report("k_goes", Was + H.S.GetPosition().Z > 1.0, "he climbs on");
	}
	{
		Hang H(20.0, {30.0});
		H.Near(0.25);
		(void)H.Begin(Rig::Task::KnotDown);
		H.For(7.0);
		(void)H.P.Advance();
		const bool bCan = H.P.CanCancel() && H.P.Cancel() == Rig::Refusal::None && H.S.GetJointsPassed() == 0;
		(void)H.Begin(Rig::Task::KnotDown);
		H.For(7.0);
		(void)H.P.Advance();
		H.For(5.0);
		(void)H.P.Advance();
		Report("k_back", bCan && H.P.GetStep() == Rig::Step::DescenderUnder && !H.P.CanCancel(), "until the descender is off he can still think better of it");
	}
	{
		// a bolt just where the knot is: it goes into the loop, and nobody has to pass it
		Hang H(29.5, {30.0});
		H.S.AddRebelay(H.S.GetPosition() + Vec3(0.0, 0.0, 0.5));
		Report("b_loop", H.S.GetJointsPassed() == 1 && H.S.GetJointAbove() > 1e8 && H.S.GetJointBelow() > 1e8, "a rebelay takes the knot into its loop");
		H.For(12.0, 1.0);
		Report("b_free", H.E.Down == 0 && H.S.GetRopeLeft() > 50.0, "and the rope under it is free");
	}
	{
		Hang H(20.0, {30.0, 60.0});
		H.Near(0.25);
		(void)H.Begin(Rig::Task::KnotDown);
		(void)H.Through();
		H.For(3.0);
		Report("t_next", std::fabs(H.S.GetJointBelow() - 29.7) < 0.3 && H.S.GetJointAbove() > 0.2 && H.S.GetJointAbove() < 0.5, "three ropes: the second knot is " + N(H.S.GetJointBelow()) + " m further down");
	}
	{
		Hang H(20.0, {});
		H.For(20.0, 1.0);
		H.For(4.0);
		Report("o_none", H.S.GetJointBelow() > 1e8 && !H.S.IsAtJoint() && !H.S.PassJointDown(0.3) && !H.S.PassJointUp(0.3) && H.Begin(Rig::Task::KnotUp) == Rig::Refusal::NoJointAbove, "one rope: nothing of all that");
	}
	bool bSaid = true;
	for (const Rig::Step X : {Rig::Step::AscendersAbove, Rig::Step::WeightOnCroll, Rig::Step::DescenderUnder, Rig::Step::DownOntoIt, Rig::Step::AscendersOff, Rig::Step::JammerOverKnot, Rig::Step::CrollOverKnot})
	{
		bSaid = bSaid && std::string(Rig::StepLabel(X)).size() > 10 && Rig::StepSeconds(Rig::Timings(), X) > 1.0;
	}
	Report("s_words", bSaid && std::string(Rig::RefusalLabel(Rig::Refusal::JointJammed)).size() > 10 && std::string(Rig::TaskLabel(Rig::Task::KnotDown)) == "past the knot", "every step has its words and its time");

	std::printf("joining knot: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
