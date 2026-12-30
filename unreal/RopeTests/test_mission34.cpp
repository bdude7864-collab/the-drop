// THE DROP - tests of mission 3.4 "The Cathedral" as plain logic. No engine.
#include "../Source/TheDrop/Mission/TDMission34.h"

#include <cstdio>
#include <map>
#include <set>

using namespace TD::Mission::Cathedral;

static int Passed = 0, Failed = 0;
static void Report(const char* Id, bool bOk, const char* What)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What);
	++(bOk ? Passed : Failed);
}

struct Play
{
	Mission M;
	Input In;
	double Talks = 0.0;
	std::vector<std::string> Said, Helps;
	std::map<CueKind, int> Got;

	void Take(const std::vector<Cue>& Cues)
	{
		for (const Cue& C : Cues)
		{
			++Got[C.Kind];
			if (C.Kind == CueKind::Prompt) { Helps.push_back(C.Text); }
			else if (!C.Text.empty()) { Said.push_back(C.Text); Talks = 2.2; }
		}
	}
	void For(double S)
	{
		for (double T = 0.0; T < S; T += 0.05)
		{
			Talks -= 0.05;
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
	bool Before(const char* A, const char* B) const
	{
		size_t IA = Said.size(), IB = Said.size();
		for (size_t I = Said.size(); I-- > 0;) { if (Said[I] == A) { IA = I; } if (Said[I] == B) { IB = I; } }
		return IA < IB && IB < Said.size();
	}
};

int main()
{
	Play P;
	P.For(8.0);
	P.In.bCandle = true;
	P.For(8.0);
	P.In.bTag = true;
	P.For(9.0);
	Report("m_camp", P.M.GetStep() == Step::Camp && P.Heard("M34_Lena_Candle") && P.Heard("M34_Lena_Tag"), "a candle, and seventy-four");
	P.In.bOut = true;
	P.For(40.0);
	Report("m_nothing", P.M.GetStep() == Step::Window && P.Before("M34_Eli_Nothing", "M34_Priya_Shout") && P.Heard("M34_Priya_Any"), "there is nothing for the lamp to be on");
	P.In.Shouts = 1;
	P.In.bMissed = true;
	P.For(6.0);
	Report("m_missed", P.Heard("M34_Eli_Again") && P.M.GetStep() == Step::Window, "he has counted the column: again");
	P.In.Shouts = 2;
	P.In.bMissed = false;
	P.In.bCounted = true;
	Report("m_echo", P.Until(Step::Light, 40.0) && P.Before("M34_Eli_Seconds", "M34_Priya_Weather"), "one and three quarters: that's weather");
	P.For(6.0);
	P.In.Sent = 0;
	P.In.bDroneBack = false;
	P.For(16.0);
	Report("m_up", P.Got[CueKind::DroneUp] == 1 && P.Before("M34_Moss_Up", "M34_Moss_Ninety"), "up: nothing, which is great");
	P.In.bDroneBack = true;
	P.In.Sent = 1;
	P.For(8.0);
	const bool bNotYet = P.M.GetStep() == Step::Light;
	P.In.Sent = 2;
	Report("m_down", bNotYet && P.Until(Step::Ropes, 40.0) && P.Got[CueKind::DroneAcross] == 1 && P.Got[CueKind::DroneDown] == 1 && P.Heard("M34_Moss_Line"), "across, and down: white, and a line all the way round");
	P.For(6.0);
	P.In.bTied = true;
	P.For(26.0);
	Report("m_knot", P.Before("M34_Eli_Hm", "M34_Lena_Good") && P.Heard("M34_Lena_Bolts") && P.M.GetStep() == Step::Ropes, "it's a good knot; and her two bolts");
	P.In.Knocked = 1;
	P.For(8.0);
	P.In.Knocked = 3;
	P.In.bAnchor = true;
	Report("m_bolt", P.Until(Step::Sill, 20.0) && P.Heard("M34_Lena_Other"), "one turns; the other one, then");
	P.In.bOnRope = true;
	P.For(12.0);
	P.In.Depth = 15.0;
	P.In.bRebelay = true;
	P.For(1.0);
	const bool bStays = P.M.GetStep() == Step::Sill;
	P.In.Depth = 17.0;
	P.For(0.1);
	Report("m_sill", bStays && P.M.GetStep() == Step::Void && P.Heard("M34_Theo_Last"), "past the last bit of rock");
	for (double D = 17.0; D < 75.0; D += 0.5) { P.In.Depth = D; P.For(0.5); }
	Report("m_void", P.M.GetStep() == Step::Void && P.Before("M34_Eli_Way", "M34_Eli_Drop") && P.Before("M34_Eli_Landed", "M34_Moss_See"), "nothing to turn past; a drop; a star");
	P.In.Depth = 83.0;
	P.For(3.0);
	P.In.bNearKnot = true;
	P.For(12.0);
	Report("m_near", P.M.GetStep() == Step::Knot && P.Heard("M34_Theo_Above") && P.Helps.back() == "Past the knot: [B]", "a hand above it");
	P.In.bDescenderOff = true;
	P.For(10.0);
	P.In.bDescenderOff = false;
	P.In.bPast = true;
	Report("m_past", P.Until(Step::Floor, 20.0) && P.Before("M34_Theo_Dont", "M34_Eli_Look") && P.Heard("M34_Theo_Breathe"), "it's off; there's no down; past it");
	P.In.Depth = 125.0;
	P.For(4.0);
	P.In.Depth = 140.0;
	P.In.bFeet = true;
	P.For(20.0);
	const bool bWaits = P.M.GetStep() == Step::Floor;
	P.In.bFree = true;
	Report("m_floor", bWaits && P.Until(Step::Camp4, 20.0) && P.Heard("M34_Lena_Steps") && P.Before("M34_Priya_Come", "M34_Eli_RopeFree") && P.Got[CueKind::OthersCome] == 1, "it crunches; footprints; mind the knot");
	P.In.Lamps = 1;
	P.For(8.0);
	P.In.Lamps = 3;
	Report("m_lamps", P.Until(Step::Room, 20.0) && P.Heard("M34_Eli_Three"), "that's us, and about ten metres");
	P.For(50.0);
	Report("m_room", P.Got[CueKind::Lights] == 1 && P.Before("M34_Priya_Oh", "M34_Eli_Ceiling") && P.Before("M34_Eli_Tell", "M34_Theo_Name") && P.M.GetStep() == Step::Room && !P.Heard("M34_Moss_Out"), "the lot; and it has a name");
	P.In.bShown = true;
	Report("m_done", P.Until(Step::Done, 40.0) && P.Got[CueKind::Dark] == 1 && P.Said.back() == "M34_Priya_Know", "dark again");
	Report("m_once", P.Got[CueKind::Done] == 1, "over once");
	std::set<std::string> Seen;
	bool bTwice = false;
	for (const std::string& X : P.Said) { bTwice = bTwice || !Seen.insert(X).second; }
	Report("m_twice", !bTwice, "nothing is said twice");

	Play Q;
	Q.Take(Q.M.GoTo(Step::Ropes));
	Q.In.bTied = true;
	Q.In.bAnchor = true;
	Q.In.Knocked = 2;
	Report("n_lucky", Q.Until(Step::Sill, 60.0) && !Q.Heard("M34_Eli_Turns"), "whoever knocks on the good one first goes on");
	bool bNames = StepFromName("nonsense") == Step::Done;
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Report("n_names", bNames, "names there and back");
	bool bGo = true;
	for (int I = 0; I < static_cast<int>(Step::Done); ++I)
	{
		Play G;
		G.Take(G.M.GoTo(static_cast<Step>(I)));
		G.In.Depth = I >= 7 ? 100.0 : I == 6 ? 80.0 : I == 5 ? 20.0 : 0.0;
		G.For(0.5);
		bGo = bGo && G.M.GetStep() == static_cast<Step>(I);
	}
	Report("n_goto", bGo, "every step can be begun from the console, and stays");

	std::printf("mission 3.4: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
