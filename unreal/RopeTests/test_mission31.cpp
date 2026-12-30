// THE DROP - tests of mission 3.1 "The Back Door" as plain logic. No engine.
#include "../Source/TheDrop/Mission/TDMission31.h"

#include <cstdio>
#include <functional>
#include <map>
#include <set>

using namespace TD::Mission::BackDoor;

static int Passed = 0, Failed = 0;
static void Report(const char* Id, bool bOk, const char* What)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What);
	++(bOk ? Passed : Failed);
}

// Somebody who listens: every line takes its time, and only then the next one comes.
struct Play
{
	Mission M;
	Input In;
	double Talks = 0.0, All = 0.0;
	std::vector<std::string> Said, Helps;
	std::map<CueKind, int> Got;

	void Take(const std::vector<Cue>& Cues)
	{
		for (const Cue& C : Cues)
		{
			++Got[C.Kind];
			if (C.Kind == CueKind::Prompt) { Helps.push_back(C.Text); }
			if (C.Kind == CueKind::Say || C.Kind == CueKind::Shout || C.Kind == CueKind::Radio) { Said.push_back(C.Text); Talks = 2.2; }
		}
	}
	void For(double S)
	{
		for (double T = 0.0; T < S; T += 0.05)
		{
			Talks -= 0.05;
			All += 0.05;
			In.bSpoken = Talks > 0.0;
			Take(M.Tick(0.05, In));
		}
	}
	bool Until(Step S, double Longest = 90.0)
	{
		for (double T = 0.0; T < Longest && M.GetStep() != S; T += 0.05) { For(0.05); }
		return M.GetStep() == S;
	}
	bool Heard(const char* Id) const { for (const std::string& X : Said) { if (X == Id) { return true; } } return false; }
	int Times(const char* Id) const { int N = 0; for (const std::string& X : Said) { N += X == Id ? 1 : 0; } return N; }
	bool Before(const char* A, const char* B) const
	{
		int IA = -1, IB = -1;
		for (size_t I = 0; I < Said.size(); ++I) { if (Said[I] == A && IA < 0) { IA = static_cast<int>(I); } if (Said[I] == B && IB < 0) { IB = static_cast<int>(I); } }
		return IA >= 0 && IB > IA;
	}
};

static void ToTheRope(Play& P)
{
	P.For(26.0);
	P.In.bAtPaper = true;
	P.Until(Step::Plate);
	P.For(4.0);
	P.In.bPlate = true;
	P.For(20.0);
	P.In.Counts = 1;
	P.In.bCount = true;
	P.Until(Step::Anchors);
	P.In.Knocked = Beam | WallRing | Cracked | Pillar | Tomb;
	P.For(26.0);
	P.In.Tied = GoodAnchors;
	P.In.bPoint = true;
	P.Until(Step::Lip);
	P.In.bPad = true;
	P.For(9.0);
	P.In.bChecked = true;
	P.In.bOnRope = true;
	P.Until(Step::Brick);
}

int main()
{
	Play P;
	P.For(40.0);
	Report("m_wait", P.M.GetStep() == Step::Crypt && P.Heard("M31_Priya_Paper"), "they talk, and wait for him to come to the plate");
	P.In.bAtPaper = true;
	Report("m_plate", P.Until(Step::Plate) && P.Heard("M31_Ruiz_Warm"), "the paper, the chimney, and then the plate");
	P.For(6.0);
	P.In.bPlate = true;
	Report("m_stone", P.Until(Step::Stone, 1.0), "it is open");
	P.For(24.0);
	P.In.Counts = 1;
	P.For(6.0);
	Report("m_again", P.M.GetStep() == Step::Stone && P.Heard("M31_Theo_Again"), "a bad count: once more");
	P.In.Counts = 2;
	P.In.bCount = true;
	Report("m_right", P.Until(Step::Anchors, 20.0) && P.Heard("M31_Eli_Bag"), "a good one: a hundred and eighteen, and the bag of a hundred and thirty");
	P.In.Knocked = Beam;
	P.For(8.0);
	P.In.Refused = 1;
	P.For(5.0);
	Report("m_beam", P.Heard("M31_Eli_Beam") && P.Heard("M31_Ruiz_No"), "the hammer goes into the beam; she does not let him tie to it");
	P.In.Knocked |= WallRing | Cracked | Pillar | Tomb;
	P.For(18.0);
	P.In.Tied = Pillar | Cracked;
	P.In.bPoint = true;
	P.For(5.0);
	Report("m_two", P.M.GetStep() == Step::Anchors, "one good one and the cracked one are not two");
	P.In.Tied = GoodAnchors;
	P.For(0.1);
	Report("m_lip", P.M.GetStep() == Step::Lip, "the pillar and Sir Edmund are");
	P.For(6.0);
	Report("m_nocheck", P.Got[CueKind::Checks] == 0, "she checks him when the carpet lies there, not before");
	P.In.bPad = true;
	P.For(9.0);
	Report("m_check", P.Got[CueKind::Checks] == 1 && P.Heard("M31_Ruiz_Saw"), "buckle by buckle, and she never saw him");
	P.In.bChecked = P.In.bOnRope = true;
	P.For(0.1);
	Report("m_brick", P.M.GetStep() == Step::Brick, "over the edge");
	for (double D = 0.0; D < 14.6; D += 0.05) { P.In.Depth = D; P.For(0.1); }
	P.In.Depth = 15.5;
	P.For(0.1);
	Report("m_under", P.M.GetStep() == Step::Bolt && P.Heard("M31_Theo_Lean"), "fourteen metres of brick, and why the rope has to go across");
	P.In.Tapped = Hollow;
	P.For(9.0);
	P.In.Tapped |= Shaken;
	P.For(4.0);
	P.In.bDust = true;
	P.For(4.0);
	P.In.Pulled = 1;
	P.For(14.0);
	Report("m_out", P.Heard("M31_Eli_Grey") && P.Heard("M31_Eli_Out") && P.Before("M31_Eli_Out", "M31_Theo_Colour") && P.M.GetStep() == Step::Bolt, "grey dust, and the bolt comes out: he learns to look at it");
	P.In.bDust = false;
	P.In.Tapped |= Sound;
	P.For(4.0);
	P.In.bDust = P.In.bGoodDust = true;
	P.For(4.0);
	Report("m_flour", P.Heard("M31_Eli_Good") && P.Heard("M31_Eli_Flour"), "that rings, and the dust is like flour");
	P.In.bAcross = true;
	P.For(0.1);
	Report("m_timbers", P.M.GetStep() == Step::Timbers && P.Got[CueKind::Finds] == 0, "the rope runs over the new bolt");
	P.For(24.0);
	Report("m_nought", P.Got[CueKind::Finds] == 1 && P.M.HasNought() && P.Before("M31_Eli_Soot", "M31_Ruiz_Back"), "under the soot is a nought, and somebody took her hangers");
	for (double D = 15.5; D < 63.9; D += 0.05)
	{
		P.In.Depth = D;
		P.In.Leaned = D > 33.0 ? 1 : 0;
		P.For(0.05);
	}
	Report("m_down", P.M.GetStep() == Step::Timbers && P.Heard("M31_Eli_Beams") && P.Times("M31_Eli_Leaned") == 1 && P.Heard("M31_Eli_Sixty"), "past the beams, one of which goes");
	P.In.Depth = 64.2;
	P.For(3.0);
	Report("m_drops", P.M.GetStep() == Step::Breath && P.Got[CueKind::Turns] == 0 && P.Heard("M31_Eli_Dropped"), "the paper drops; the air is still");
	P.For(24.0);
	Report("m_turns", P.Got[CueKind::Turns] == 1 && P.Before("M31_Moss_Organ", "M31_Priya_Down"), "first the organ, then it turns");
	P.In.Depth = 69.0;
	P.For(3.0);
	Report("m_hole", P.Heard("M31_Eli_Hole"), "there is a hole in the wall");
	// he is hit: back to the quiet
	P.In.bStruck = true;
	P.For(1.0);
	P.In.bStruck = false;
	P.In.Depth = 64.5;
	P.M.Again();
	P.For(6.0);
	Report("m_retry", P.M.GetStep() == Step::Breath && P.Got[CueKind::Turns] == 2 && P.Times("M31_Eli_Dropped") == 1 && P.Times("M31_Moss_Organ") == 1, "hit by a beam: the wind again, without all the talk");
	P.In.Depth = 72.0;
	P.In.bInRefuge = true;
	P.For(0.1);
	Report("m_refuge", P.M.GetStep() == Step::Refuge, "in");
	P.For(6.0);
	P.In.Passed = 1;
	P.For(3.0);
	P.In.Passed = 3;
	P.For(14.0);
	Report("m_past", P.Heard("M31_Eli_One") && P.Heard("M31_Eli_Two") && P.Heard("M31_Priya_Drinks") && P.Heard("M31_Theo_Stay"), "beams go by; it is not wind, it is the lake");
	P.In.Tapped2 = Sound;
	P.In.bSecond = true;
	P.For(6.0);
	Report("m_stay", P.M.GetStep() == Step::Refuge, "the bolt alone is not enough: it still blows");
	P.In.bBreathOver = true;
	P.For(0.1);
	Report("m_on", P.M.GetStep() == Step::Bottom, "it lets go, and he goes on");
	P.For(12.0);
	Report("m_notyet", !P.Heard("M31_Eli_Down"), "forty metres above the floor he does not say that he is down");
	P.In.Depth = 118.0;
	P.In.bBottom = true;
	P.For(4.0);
	Report("m_down", P.Heard("M31_Eli_Down"), "on the floor he does");
	P.In.bBoard = true;
	P.For(1.0);
	P.In.bFree = true;
	Report("m_done", P.Until(Step::Done, 60.0) && P.Before("M31_Priya_Forty", "M31_Eli_Free") && P.Said.back() == "M31_Ruiz_Door", "forty minutes; the rope is free; so there is a door");
	Report("m_once", P.Got[CueKind::Done] == 1, "and it is over once");

	// nothing is said twice, but what has to be
	std::set<std::string> Seen;
	bool bTwice = false;
	for (const std::string& X : P.Said) { bTwice = bTwice || (!Seen.insert(X).second && X != "M31_Priya_Down" && X != "M31_Eli_Hole" && X != "M31_Theo_Again" && X != "M31_Ruiz_No"); }
	Report("m_twice", !bTwice, "nobody repeats himself");

	Play Q;
	ToTheRope(Q);
	Report("m_first", Q.M.GetStep() == Step::Brick, "a second one gets to the rope as well");
	Play G;
	G.Take(G.M.GoTo(Step::Breath));
	G.In.Depth = 64.0;
	G.For(26.0);
	Report("m_goto", G.M.GetStep() == Step::Breath && G.Got[CueKind::Turns] == 1 && G.M.HasNought(), "from the console: at once, and what lies before it is told");
	bool bNames = true;
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Report("m_names", bNames && StepFromName("nowhere") == Step::Done, "names there and back");
	std::printf("mission 3.1: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
