// THE DROP - tests of mission 3.3 "Finding Lena" as plain logic. No engine.
#include "../Source/TheDrop/Mission/TDMission33.h"

#include <cstdio>
#include <map>
#include <set>

using namespace TD::Mission::Lena;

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
	double Talks = 0.0, Chats = 0.0;
	std::vector<std::string> Said, Helps, Begun;
	std::map<CueKind, int> Got;

	void Take(const std::vector<Cue>& Cues)
	{
		for (const Cue& C : Cues)
		{
			++Got[C.Kind];
			if (C.Kind == CueKind::Prompt) { Helps.push_back(C.Text); }
			else if (C.Kind == CueKind::Talk) { Begun.push_back(C.Text); Chats = 5.0; }
			else if (!C.Text.empty()) { Said.push_back(C.Text); Talks = 2.2; }
		}
	}
	void For(double S)
	{
		for (double T = 0.0; T < S; T += 0.05)
		{
			Talks -= 0.05;
			const bool bWas = Chats > 0.0;
			Chats -= 0.05;
			In.bTalking = Chats > 0.0;
			In.bSpoken = Talks > 0.0;
			if (bWas && !In.bTalking) { Over(); }
			Take(M.Tick(0.05, In));
		}
	}
	// a talk has come to its end
	void Over()
	{
		const std::string& B = Begun.back();
		if (B == "M33_T_H_TGN") { In.Next = "GN"; }
		else if (B == "M33_T_H_GN") { In.Next = ""; }
		else if (B == "M33_T_M1") { In.bCounted = true; }
		else if (B == "M33_T_Y1" || B == "M33_T_X1") { In.bAsked = true; }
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
	P.In.Next = "TGN";
	P.For(45.0);
	Report("m_van", P.M.GetStep() == Step::Van && P.Heard("M33_Moss_Stay") && !P.Helps.empty(), "a jam label, and he stays in the van");
	P.In.bOut = true;
	P.For(8.0);
	Report("m_path", P.M.GetStep() == Step::Path && P.Heard("M33_Moss_Say"), "start with the washing");
	P.In.Path = 0.4;
	P.For(12.0);
	P.In.Path = 0.8;
	P.For(8.0);
	Report("m_birds", P.Before("M33_Moss_Birds", "M33_Eli_Oh") && P.Before("M33_Eli_Oh", "M33_Eli_Jumper"), "birds; a jumper that stands");
	P.In.Path = 1.0;
	P.For(3.0);
	Report("m_knock", P.M.GetStep() == Step::Cabin && P.Helps.back() == "Knock", "he knocks first");
	P.In.bKnocked = true;
	P.For(4.0);
	Report("m_wait", !P.Heard("M33_Eli_Water"), "the water is not heard before he has looked at something");
	P.In.bMug = true;
	P.For(12.0);
	Report("m_mug", P.Before("M33_Moss_In", "M33_Eli_Water"), "a hot mug: she is only not in; and there is water somewhere");
	P.In.bDoorTried = true;
	P.For(8.0);
	Report("m_door", P.Heard("M33_Moss_Open") && !P.Heard("M33_Eli_Nosy"), "not locked is not the same as open");
	P.In.bJars = true;
	P.In.bFourteen = true;
	P.For(8.0);
	P.In.bDitch = true;
	P.For(5.0);
	Report("m_ditch", P.M.GetStep() == Step::Ditch && P.Heard("M33_Eli_Steam"), "it steams");
	P.In.bPlate = true;
	P.For(8.0);
	P.In.bSlate = true;
	Report("m_slate", P.Until(Step::Float, 40.0) && P.Before("M33_Eli_Today", "M33_Moss_Hands"), "today's line is empty, and he has two hands");
	P.For(5.0);
	P.In.Good = 1;
	P.For(3.0);
	P.In.Hung = 1;
	P.For(3.0);
	P.In.Good = 2;
	P.For(3.0);
	P.In.Odd = 1;
	P.For(3.0);
	Report("m_runs", P.Heard("M33_Eli_One") && P.Heard("M33_Eli_Stuck") && P.Heard("M33_Eli_Two") && P.Heard("M33_Eli_Odd") && !P.Heard("M33_Eli_Three"), "one, one that hangs, two, one that is off");
	P.In.Good = 3;
	P.For(4.0);
	P.In.bStaff = true;
	P.For(4.0);
	P.In.bLine = true;
	P.For(12.0);
	P.In.bCarries = true;
	P.For(20.0);
	Report("m_busy", P.M.GetStep() == Step::Float, "she lets him put the floats away");
	P.In.bCarries = false;
	P.In.bFloatsBack = true;
	P.In.Timing = 1;
	Report("m_lena", P.Until(Step::Lena, 40.0) && P.Heard("M33_Eli_Bucket") && P.Got[CueKind::LenaComes] == 1, "the line is written, the floats are back, and she is there");
	Report("m_knows", P.Until(Step::Talk, 60.0) && P.Heard("M33_Lena_Floats") && P.Heard("M33_Lena_Good") && P.Heard("M33_Lena_Shut") && !P.Heard("M33_Lena_Live") && !P.Heard("M33_Lena_Door"), "she has seen all of it");
	Report("m_talks", P.Until(Step::Second, 60.0) && P.Begun.size() == 3 && P.Begun[0] == "M33_T_A1" && P.Begun[1] == "M33_T_H_TGN" && P.Begun[2] == "M33_T_H_GN", "three talks, each one once, in order");
	P.For(16.0);
	Report("m_pump", P.Got[CueKind::PumpTwo] == 1 && P.Heard("M33_Lena_Look") && !P.Heard("M33_Eli_Rises"), "sh");
	P.In.Deep = 0.14;
	P.For(9.0);
	Report("m_rises", P.Before("M33_Eli_Rises", "M33_Lena_Throw") && P.Helps.back() == "Throw a float in, and shout at the first post", "it comes up; the two of them time it");
	P.In.bTimedAgain = true;
	Report("m_sum", P.Until(Step::Map, 80.0) && P.Before("M33_Lena_August", "M33_Lena_February") && P.Before("M33_Eli_January", "M33_Lena_Come") && P.Got[CueKind::GoIn] == 1, "August, February, January");
	P.For(3.0);
	const bool bNot = !P.Heard("M33_Lena_Sit");
	P.In.bAtTable = true;
	P.In.bComes = true;
	P.For(1.0);
	Report("m_table", bNot && P.Until(Step::Done, 120.0) && P.Before("M33_Eli_Stone", "M33_Lena_Like") && P.Begun[3] == "M33_T_M1" && P.Begun[4] == "M33_T_Y1" && P.Said.back() == "M33_Eli_Boot" && P.Got[CueKind::Boots] == 1, "white paper, a stone, and her other boot");
	Report("m_once", P.Got[CueKind::Done] == 1 && P.Begun.size() == 5, "over once");
	std::set<std::string> Seen;
	bool bTwice = false;
	for (const std::string& X : P.Said) { bTwice = bTwice || !Seen.insert(X).second; }
	Report("m_twice", !bTwice, "nothing is said twice");

	Play Q;
	Q.In.Next = "";
	Q.In.bInside = true;
	Q.In.Timing = -1;
	Q.Take(Q.M.GoTo(Step::Lena));
	Report("n_seen", Q.Until(Step::Talk, 60.0), "from the console: she comes at once");
	Play R;
	R.In.bInside = true;
	R.In.Timing = -1;
	R.In.Good = 3;
	R.In.bStaff = R.In.bLine = R.In.bOut = R.In.bKnocked = R.In.bDitch = R.In.bSlate = true;
	R.In.Path = 1.0;
	Report("n_rude", R.Until(Step::Talk, 300.0) && R.Heard("M33_Lena_Live") && R.Heard("M33_Lena_Guess") && R.Heard("M33_Lena_Door") && !R.Heard("M33_Lena_Shut"), "she has seen that as well");
	Report("n_enough", R.Until(Step::Second, 60.0) && R.Begun.size() == 1, "nothing to show: she gets on with it, and the water comes up all the same");
	R.In.Deep = 0.15;
	R.For(8.0);
	R.In.bTimedAgain = true;
	R.In.bAtTable = true;
	Report("n_stays", R.Until(Step::Done, 260.0) && R.Begun.back() == "M33_T_X1" && R.Said.back() == "M33_Eli_Map" && R.Got[CueKind::Boots] == 0, "she stays, and he has her map");
	bool bNames = StepFromName("nonsense") == Step::Done;
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Report("n_names", bNames, "names there and back");
	bool bGo = true;
	for (int I = 0; I < static_cast<int>(Step::Done); ++I)
	{
		Play G;
		G.In.Next = "TGN";
		G.Take(G.M.GoTo(static_cast<Step>(I)));
		G.For(0.5);
		bGo = bGo && G.M.GetStep() == static_cast<Step>(I);
	}
	Report("n_goto", bGo, "every step can be begun from the console, and stays");

	std::printf("mission 3.3: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
