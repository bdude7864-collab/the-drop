// Mission 3.6 "Theo's Line": TD::Mission::Line36.
#include "Mission/TDMission36.h"

#include <cstdio>
#include <functional>
#include <initializer_list>
#include <string>
#include <vector>

using namespace TD::Mission::Line36;
using TD::Feel::Does;
using TD::Yoyo::Feels;

static int Passed = 0, Failed = 0;
static void Check(const char* Name, bool bGood, const char* What)
{
	std::printf("[%s] %s  %s\n", bGood ? "PASS" : "FAIL", Name, What);
	(bGood ? Passed : Failed)++;
}

struct Play
{
	Mission M;
	Input In;
	double SpokenFor = 0.0, T = 0.0;
	std::vector<std::string> Said;
	std::vector<CueKind> Did;

	void Take(const std::vector<Cue>& Cues)
	{
		for (const Cue& C : Cues)
		{
			Did.push_back(C.Kind);
			if (!C.Text.empty()) { Said.push_back(C.Text); }
			if (C.Kind == CueKind::Say || C.Kind == CueKind::Radio || C.Kind == CueKind::There) { SpokenFor = 1.6; }
			if (C.Kind == CueKind::Sits) { In.bSits = true; }
			if (C.Kind == CueKind::In) { In.bIn = true; }
			if (C.Kind == CueKind::Later) { In.Hauled = 0.0; }
		}
	}
	void Tick(double Dt)
	{
		In.bSpoken = SpokenFor > 0.0;
		SpokenFor -= Dt;
		T += Dt;
		Take(M.Tick(Dt, In));
	}
	bool Until(const std::function<bool()>& Yes, double AtMost)
	{
		for (double S = 0.0; S < AtMost; S += 0.05) { if (Yes()) { return true; } Tick(0.05); }
		return Yes();
	}
	void For(double S) { for (double K = 0.0; K < S; K += 0.05) { Tick(0.05); } }
	bool Has(const char* Text) const { for (const std::string& S : Said) { if (S == Text) { return true; } } return false; }
	int Count(const char* Text) const { int N = 0; for (const std::string& S : Said) { N += S == Text ? 1 : 0; } return N; }
	bool Did_(CueKind K) const { for (const CueKind D : Did) { if (D == K) { return true; } } return false; }
	int Where(const char* Text) const { for (std::size_t I = 0; I < Said.size(); ++I) { if (Said[I] == Text) { return static_cast<int>(I); } } return -1; }
};

// his way down, with a hand on the rope or without one
static void GoesDown(Play& P, bool bHand, bool bCalls)
{
	TD::Feel::WayDown W;
	W.Begin();
	for (double S = 0.0; S < 400.0 && P.M.GetStep() < Step::Floor; S += 0.05)
	{
		W.Tick(0.05);
		P.In.Does = W.GetDoes();
		P.In.Down = W.GetDown();
		P.In.Still = W.GetStill();
		P.In.bAtKnot = W.IsAtKnot();
		P.In.bPastKnot = W.IsPastKnot();
		P.In.bOnFloor = W.IsDown();
		P.In.bHand = bHand;
		P.In.bFelt = bHand && S > 7.0;
		if (P.M.GetStep() == Step::Knot && bCalls) { P.In.bCalled = true; }
		P.Tick(0.05);
	}
}

int main()
{
	Play P;
	Check("g_names", StepFromName("pass") == Step::Pass && std::string(StepName(Step::Half)) == "half" && StepFromName("nonsense") == Step::Done, "steps have names");
	P.For(8.0);
	Check("g_crutches", P.Has("M36_Eli_Who") && P.Has("M36_Ruiz_Van") && P.Did_(CueKind::Sits), "somebody comes on crutches and sits down");
	Check("g_meet", P.Until([&] { return P.M.GetStep() == Step::Check; }, 90.0) && P.Has("M36_Theo_Named") && P.Has("M36_Theo_Up"), "why he is here, and then: check me");
	P.For(6.0);
	Check("g_told_what", P.Has("M36_Ruiz_Check") && P.Has("Check him: legs, waist, chest, helmet, and the ring at his waist"), "the order he taught");
	P.In.bSeen[4] = true;
	P.For(16.0);
	Check("g_ring_first", P.Where("M36_Eli_Gate") >= 0 && P.Where("M36_Theo_Gate2") > P.Where("M36_Eli_Gate2") && P.M.GetStep() == Step::Check, "the ring first: he is told, and the rest still has to be looked at");
	for (int I = 0; I < 4; ++I) { P.In.bSeen[I] = true; P.For(5.0); }
	Check("g_all_five", P.Has("M36_Theo_Chest") && P.Has("M36_Eli_Helmet") && P.Has("M36_Eli_Ready"), "all five, and an offer he does not take");
	Check("g_goes", P.Until([&] { return P.M.GetStep() == Step::Over; }, 20.0) && P.Did_(CueKind::Goes), "on rope");
	GoesDown(P, true, true);
	Check("g_hums", P.Has("M36_Eli_Hums") && P.Has("M36_Theo_Rebelay") && P.Has("M36_Theo_Free") && P.Has("M36_Theo_Mum"), "it hums; the bolt; nothing; her");
	Check("g_dead", P.Has("M36_Eli_Stopped") && P.Where("M36_Theo_Look") > P.Where("M36_Eli_Stopped") && P.Has("M36_Eli_Minutes"), "it is dead, and he is having a look round");
	Check("g_too_fast", P.M.GetStep() == Step::Floor && P.Where("M36_Ruiz_Fast") > P.Where("M36_Theo_Past"), "past it, and too fast");
	Check("g_room", P.Until([&] { return P.Did_(CueKind::Room); }, 40.0) && P.Has("M36_Lena_Leg"), "same place; and then the room");
	P.For(10.0);
	Check("g_room_waits", P.Has("M36_Theo_Room") && !P.Has("M36_Theo_Do"), "while it is light nobody does sums");
	P.In.bLit = true;
	Check("g_sums", P.Until([&] { return P.M.GetStep() == Step::Bolt; }, 60.0) && P.Has("M36_Priya_Weigh") && P.Has("M36_Eli_Sum"), "that'll do, and what he weighs");
	P.For(5.0);
	Check("g_bolt", P.Has("Onto the rope: [R]. Down to the rebelay: hold [E]"), "down to the rebelay");
	P.In.bOut = true;
	P.For(8.0);
	Check("g_bolt_and_back", P.Has("M36_Eli_Swing") && P.M.GetStep() == Step::Bolt, "it is out, and he has to come back up");
	P.In.bBack = true;
	Check("g_rig", P.Until([&] { return P.M.GetStep() == Step::Rig; }, 10.0), "back in the window");
	P.In.bBag = true;
	P.In.Wrong = 1;
	P.For(8.0);
	Check("g_wrong_order", P.Count("M36_Ruiz_Wrong") == 1 && P.Has("M36_Eli_Clamp"), "the pulleys first: one question");
	P.In.bClamp = P.In.bPulleys = true;
	Check("g_slack", P.Until([&] { return P.M.GetStep() == Step::Slack; }, 10.0), "five to one");
	TD::Yoyo::Load L;
	L.Begin(TD::Yoyo::Setup());
	double Pulled = 0.0;
	for (int I = 0; I < 80 && P.M.GetStep() == Step::Slack; ++I)
	{
		L.TakeIn(0.12);
		Pulled += 0.12;
		for (int K = 0; K < 30; ++K) { L.Tick(0.05); P.In.Taken = L.GetTaken(); P.In.bOff = L.IsOff(); P.Tick(0.05); }
	}
	Check("g_still_sat", P.Has("M36_Theo_Sat") && P.Has("M36_Theo_Sat2") && P.Where("M36_Ruiz_Stretch") > P.Where("M36_Theo_Sat2") && P.Where("M36_Theo_Hello") > P.Where("M36_Ruiz_Stretch"), "still sat here, still sat here, oh, hello");
	Check("g_off_after_six", P.M.GetStep() == Step::Haul && Pulled > 5.4 && Pulled < 7.5, "after about six metres of rope");
	P.In.Feels = Feels::Bounced;
	P.For(20.0);
	Check("g_bounced", P.Count("M36_Theo_Bounce") == 2 && P.Count("M36_Ruiz_Bounce") == 1, "he says so now and then, and Ruiz explains it once");
	P.In.Feels = Feels::Shaken;
	P.For(14.0);
	Check("g_shaken", P.Has("M36_Theo_Shake"), "and louder when it hurts");
	P.In.Feels = Feels::Calm;
	P.In.Hauled = HaulFor;
	Check("g_later", P.Until([&] { return P.M.GetStep() == Step::Pass; }, 10.0) && P.Did_(CueKind::Later) && P.In.Hauled == 0.0, "dark, and the knot is at the pulley");
	for (int I = 1; I <= PassSteps; ++I) { P.For(9.0); P.In.Passed = I; }
	Check("g_pass", P.Until([&] { return P.M.GetStep() == Step::Half; }, 14.0) && P.Has("M36_Theo_KnotUp") && P.Has("M36_Eli_KnotOver"), "four steps, and it is through");
	P.For(3.0);
	P.In.Hauled = HalfFor + 1.0;
	P.For(10.0);
	Check("g_half_waits", P.M.GetStep() == Step::Half && P.Has("M36_Theo_Told"), "he may be further up than that: first he finishes what he has to say");
	Check("g_half", P.Until([&] { return P.M.GetStep() == Step::Sill; }, 90.0) && P.Has("M36_Eli_Told") && P.Has("M36_Theo_Legs"), "it did cross his mind; leg");
	P.For(6.0);
	P.In.Hauled = SillFor - 0.5;
	P.For(1.0);
	Check("g_under", P.Until([&] { return P.Has("M36_Ruiz_Under"); }, 8.0) && !P.Did_(CueKind::In), "a roof on his head");
	P.In.Hauled = SillFor;
	Check("g_in", P.Until([&] { return P.M.GetStep() == Step::Sat; }, 14.0) && P.Did_(CueKind::In), "one more, now");
	Check("g_done", P.Until([&] { return P.M.GetStep() == Step::Done; }, 60.0) && P.Has("M36_Theo_Ceiling2") && P.Has("M36_Moss_Visitor") && P.Did_(CueKind::Done), "no, good, that; and somebody from the television");
	for (const char* Once : {"M36_Eli_Who", "M36_Theo_Gate", "M36_Eli_Gate2", "M36_Theo_Look", "M36_Theo_Hello", "M36_Ruiz_Got"}) { Check("g_once", P.Count(Once) == 1, Once); }

	{
		Play Q;
		Q.Take(Q.M.GoTo(Step::Over));
		Check("g_goto_over", Q.Did_(CueKind::Goes) && !Q.Did_(CueKind::Sits), "from there on he is gone");
		GoesDown(Q, false, false);
		Check("g_no_hand", !Q.Has("M36_Eli_Hums") && Q.Has("A hand on the rope, and keep it there") && Q.Has("M36_Eli_Stopped"), "without a hand on it nothing hums; that it stands still he sees");
		Check("g_no_call", Q.Has("Call down: [H]") && Q.Has("M36_Theo_Look") && Q.M.GetStep() == Step::Floor, "who does not call hears it later");
	}
	for (int I = 0; I < static_cast<int>(Step::Done); ++I)
	{
		Play Q;
		Q.Take(Q.M.GoTo(static_cast<Step>(I)));
		Q.For(1.0);
		Check("g_goto", Q.M.GetStep() == static_cast<Step>(I), StepName(static_cast<Step>(I)));
	}
	std::printf("mission 3.6: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
