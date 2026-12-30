// Mission 4.1 "Last Supplies": TD::Mission::Supplies41, with the load on its rope.
#include "Mission/TDMission41.h"
#include "Mission/TDWinding.h"

#include <cmath>
#include <cstdio>
#include <functional>
#include <memory>
#include <string>
#include <vector>

using namespace TD::Mission::Supplies41;
using TD::Dive::Item;
using TD::Dive::Plan;
namespace W = TD::Winding;

static int Passed = 0, Failed = 0;
static void Check(const char* Name, bool bGood, const char* What)
{
	std::printf("[%s] %s  %s\n", bGood ? "PASS" : "FAIL", Name, What);
	(bGood ? Passed : Failed)++;
}

// The same things the actor does, without an engine: the load, the hook, the lamps.
struct Play
{
	Mission M;
	Input In;
	W::Shaft S = W::Brendan();
	std::unique_ptr<W::Rope> On;
	W::Onsetter Who;
	bool bRings = false;                     // somebody who knows what he does stands at the handle
	double SpokenFor = 0.0, T = 0.0, LitIn = -1.0, UpIn = -1.0, Since = -1.0;
	std::vector<std::string> Said;
	std::vector<CueKind> Did;
	int Struck = 0;

	void Take(const std::vector<Cue>& Cues)
	{
		for (const Cue& C : Cues)
		{
			Did.push_back(C.Kind);
			if (!C.Text.empty()) { Said.push_back(C.Text); }
			if (C.Kind == CueKind::Say || C.Kind == CueKind::There || C.Kind == CueKind::Radio) { SpokenFor = 2.0; }
			if (C.Kind == CueKind::Radio && C.Text == "M41_Moss_Relay" && On) { On->Let(W::Does::Rests); }
			if (C.Kind == CueKind::Down) { In.bAtFoot = true; }
			if (C.Kind == CueKind::Lets) { On.reset(new W::Rope(S, W::Load(), 90.2, 0.35, 1.5708)); On->Let(W::Does::Lowers); }
			if (C.Kind == CueKind::Rope) { In.bLoose = In.bUp = false; UpIn = -1.0; On.reset(new W::Rope(W::Sent(S, W::Load(), 64.0, 88.5, 0.4, static_cast<int>(T * 10.0)))); }
			if (C.Kind == CueKind::Lamps) { LitIn = 5.0; }
			if (C.Kind == CueKind::Clears) { UpIn = 6.0; }
			if (C.Kind == CueKind::Air) { Since = 0.0; }
		}
	}
	void Tick()
	{
		constexpr double Dt = 0.05;
		In.bSpoken = SpokenFor > 0.0;
		SpokenFor -= Dt;
		if (Since >= 0.0) { Since += Dt; }
		const bool bCode = M.GetStep() >= Step::Three;
		if (On)
		{
			if (bRings && bCode && !In.bLoose) { Who.Tick(Dt, *On); }
			for (const W::Event& E : On->Tick(Dt, Draught(Since)))
			{
				if (E.Is == W::What::Struck) { In.bStruck = true; ++Struck; }
				if (E.Is == W::What::Tipped) { In.bTipped = true; }
				if (E.Is == W::What::Lifted) { In.bLifted = true; }
				if (E.Is == W::What::Passed) { In.bPassed = true; }
				if (E.Is == W::What::Landed) { In.bLanded = true; }
				if (E.Is == W::What::Rang && bCode) { In.Rang = E.Index; }
			}
			In.bFree = On->IsStill() && On->SitsOn() < 0 && !On->IsDown();
			In.bStands = On->SitsOn() >= 0;
			In.Depth = On->Foot();
		}
		if (In.bLoose && In.Rang == 1 && UpIn < 0.0) { UpIn = 6.0; }
		if (UpIn > 0.0) { UpIn -= Dt; In.bUp = UpIn <= 0.0; }
		if (LitIn > 0.0) { LitIn -= Dt; In.bLit = LitIn <= 0.0; }
		Take(M.Tick(Dt, In));
		In.bAsked = In.bPulled = In.bStruck = In.bTipped = In.bLifted = In.bPassed = In.bLanded = false;
		In.Rang = 0;
		T += Dt;
	}
	void For(double Seconds) { for (double A = 0.0; A < Seconds; A += 0.05) { Tick(); } }
	bool Until(const std::function<bool()>& bThat, double Most) { for (double A = 0.0; A < Most; A += 0.05) { if (bThat()) { return true; } Tick(); } return bThat(); }
	bool Has(const std::string& Text) const { for (const std::string& A : Said) { if (A == Text) { return true; } } return false; }
	int Count(const std::string& Text) const { int N = 0; for (const std::string& A : Said) { N += A == Text ? 1 : 0; } return N; }
	bool Has(CueKind K) const { for (const CueKind D : Did) { if (D == K) { return true; } } return false; }
	bool Reaches(Step To, double Most) { return Until([&] { return M.GetStep() >= To; }, Most); }
	void Ask() { In.bAsked = true; Tick(); For(9.0); }
};

int main()
{
	const Plan Least = TD::Dive::Least(TD::Dive::Passage());
	Play P;
	Check("m41_empty", P.Reaches(Step::Lay, 160.0) && P.Has(CueKind::Cup) && P.Has("M41_Lena_Both"), "four days and an empty table, and she draws with a wet finger");
	std::printf("   the talk takes %.0f s with lines of two\n", P.T);
	P.For(12.0);
	Check("m41_help", P.Has(CueKind::Kit) && P.Has("Lay on the sheet what brings two people back, then ask Lena"), "what lies on the floor can be laid on the sheet");
	P.Ask();
	Check("m41_sheet", P.Has("M41_Lena_Nothing"), "nothing on it: that's a sheet");
	P.In.Laid[Item::Large] = 2;
	P.Ask();
	Check("m41_line", P.Has("M41_Lacks_Line"), "without a line they are lost first");
	P.In.Laid[Item::Reel] = 3;
	P.In.Laid[Item::Large] = 1;
	P.Ask();
	Check("m41_none", P.Has("M41_Lacks_GasNone") && !P.Has("M41_Theo_Backwards"), "one bottle for two is none");
	P.In.Laid[Item::Large] = 2;
	P.Ask();
	Check("m41_nearly", P.Has("M41_Lacks_GasNearly") && P.Has("M41_Theo_Backwards"), "with one large one each they nearly get out; after the third mistake Theo says how one packs");
	P.In.Laid = Least;
	P.In.Laid[Item::Mask] = 2;
	P.Ask();
	P.Ask();
	Check("m41_hint", P.Has("M41_Lacks_Mask") && P.Has("M41_Hint_Mask"), "after the fifth she says it straight out");
	P.In.Laid = Least;
	P.Ask();
	Check("m41_holds", P.Has("M41_Lena_Holds") && !P.Has("M41_Ruiz_Heavy") && P.M.GetWrong() == 5, "the least plan comes back, and nobody complains of its weight");
	P.In.Comes = P.In.Laid;
	Check("m41_down", P.Reaches(Step::Blind, 60.0) && P.Has(CueKind::Down) && P.Has("M41_Theo_Banksman"), "three loads, an onsetter, and down");
	Check("m41_blind", P.Reaches(Step::Bell, 60.0) && P.Struck == 1 && P.Has("M41_Eli_When") && P.Has("M41_Theo_Boy"), "by word of mouth it is too late: it strikes the first timber");
	P.For(25.0);
	Check("m41_wire", P.Has("M41_Eli_Wire") && P.M.GetStep() == Step::Bell, "he sees the wire, and nothing goes on until he pulls it");
	P.In.bPulled = true;
	P.Tick();
	Check("m41_bell", P.Reaches(Step::Three, 60.0) && P.Has("M41_Moss_Got") && P.Has("M41_Theo_Three") && P.On->SitsOn() == 0, "St. Brendan's has a bell; the load still sits where it sat");
	P.bRings = true;
	P.Until([&] { return P.On->IsDown(); }, 200.0);
	P.For(4.0);
	Check("m41_three", P.Struck == 1 && P.Has("M41_Theo_Stop") && P.Has("M41_Theo_Wait") && P.Has("M41_Eli_Past") && P.Has("M41_Eli_Down"), "up, stop, wait, down: the first load arrives");
	P.In.bLoose = true;
	P.For(6.0);
	Check("m41_soup", P.Has("M41_Lena_Soup") && P.M.GetStep() == Step::Three, "it is the food, and the rope waits for its ring");
	P.On->Ring();
	Check("m41_up", P.Reaches(Step::Four, 30.0) && P.Has("M41_Ruiz_Up") && P.Has(CueKind::Rope), "one ring, and it goes up; the next one comes");
	P.Until([&] { return P.On->IsDown(); }, 240.0);
	P.For(2.0);
	P.In.bLoose = true;
	P.For(6.0);
	Check("m41_tin", P.Has("M41_Eli_Quick") && P.Has("M41_Lena_Packed") && P.Has(CueKind::Tin) && P.M.GetStep() == Step::Four, "there is something in it that nobody packed");
	P.In.bRead = true;
	Check("m41_look", P.Reaches(Step::Look, 30.0) && P.Has("M41_Ruiz_Look"), "look up");
	P.In.bLooksUp = true;
	Check("m41_nine", P.Reaches(Step::Five, 60.0) && P.Has(CueKind::Lamps) && P.Has("M41_Cobb_Home") && P.Has(CueKind::Clears) && P.Has("M41_Theo_Sandwich"), "nine lamps, at home in bed");
	P.In.bLooksUp = false;
	P.In.bRead = false;
	P.Until([&] { return P.On->IsDown(); }, 300.0);
	P.For(3.0);
	std::printf("   %d struck in all, the third load with the draught in the shaft\n", P.Struck);
	Check("m41_five", P.Has("M41_Ruiz_Steel") && P.Has(CueKind::Air) && P.Has("M41_Priya_Turn") && P.Has("M41_Eli_Last") && P.Struck <= 3, "the steel comes down while the mine draws breath");
	P.In.bLoose = true;
	Check("m41_count", P.Reaches(Step::Men, 90.0) && P.Has("M41_Lena_All") && P.Has("M41_Priya_Pumps") && P.Has("M41_Lena_Days"), "it is all there, and it was not the rain");
	P.For(22.0);
	P.bRings = false;
	P.On->Ring();
	P.For(4.0);
	Check("m41_not_three", P.Has("M41_Theo_NotThree") && P.M.GetStep() == Step::Men, "one is not three");
	P.On->Ring(); P.On->Ring(); P.On->Ring();
	Check("m41_done", P.Reaches(Step::Done, 30.0) && P.Has(CueKind::Answer) && P.Has(CueKind::Done), "three: there's men down there, and they answer");
	std::printf("   from the empty table to the end %.0f s\n", P.T);
	bool bOnce = true;
	for (const std::string& A : P.Said) { bOnce = bOnce && (A.rfind("M41_", 0) != 0 || P.Count(A) == 1 || A.rfind("M41_Lacks", 0) == 0 || A.rfind("M41_Hint", 0) == 0 || A == "M41_Theo_Slack3"); }
	Check("m41_once", bOnce, "nobody says anything twice");

	{
		Play Q;
		Q.Take(Q.M.GoTo(Step::Four));
		Q.In.bAtFoot = true;
		Q.In.Laid = Least;
		Q.In.Comes = Least;
		Q.For(1.0);
		Q.Until([&] { return Q.On->IsStill(); }, 60.0);
		Q.In.bStruck = Q.In.bTipped = true;
		Q.Tick();
		Q.For(20.0);
		Check("m41_broke", Q.Has("M41_Ruiz_Slack") && Q.Has("M41_Ruiz_Fell") && Q.Has("M41_Lena_Broke"), "what falls off a timber breaks something");
		--Q.In.Comes[Item::Lamp];
		Q.Take(Q.M.GoTo(Step::Count));
		Q.For(25.0);
		Check("m41_short", Q.Has("M41_Lena_Short") && Q.Has("M41_Cobb_More") && !Q.Has("M41_Lena_All"), "one short, and there is another one upstairs");
		Play R;
		R.In.Laid = Least;
		++R.In.Laid[Item::Lamp];
		R.In.Comes = Least;
		R.Take(R.M.GoTo(Step::Count));
		R.For(25.0);
		Check("m41_enough", R.Has("M41_Lena_Enough") && !R.Has("M41_Cobb_More"), "whoever packed more has enough left");
	}
	{
		Play H;
		H.In.Laid = Least;
		H.In.Laid[Item::Large] = 4;
		H.In.Laid[Item::Reel] = 5;
		H.Take(H.M.GoTo(Step::Lay));
		H.For(14.0);
		H.Ask();
		H.For(12.0);
		Check("m41_heavy", H.Has("M41_Lena_Holds") && H.Has("M41_Ruiz_Heavy"), "more is never wrong, only heavier");
	}
	{
		double Down = 0.0, Up = 0.0;
		for (double A = -10.0; A < 60.0; A += 0.1) { Down = std::fmin(Down, Draught(A)); Up = std::fmax(Up, Draught(A)); }
		Check("m41_draught", Draught(-1.0) > 2.0 && std::fabs(Draught(3.0)) < 0.01 && Down < -8.0 && Down > -12.5 && Draught(60.0) > 2.0 && Up < 3.0, "it stops, turns, draws, rests, and breathes out again");
		bool bNames = true;
		for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
		Check("m41_names", bNames, "every step has a name of its own");
	}
	std::printf("mission 4.1: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
