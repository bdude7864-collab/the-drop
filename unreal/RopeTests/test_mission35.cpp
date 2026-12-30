// THE DROP - tests of mission 3.5 "Bathtub Ring" as plain logic. No engine.
#include "../Source/TheDrop/Mission/TDMission35.h"

#include <cstdio>
#include <map>
#include <set>

using namespace TD::Mission::Ring35;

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
	P.For(3.0);
	Report("m_first", P.Heard("M35_Priya_Slept") && P.M.GetStep() == Step::Camp, "it begins with a bad night");
	Report("m_walk", P.Until(Step::Walk) && P.Heard("M35_Lena_Ring") && P.Heard("M35_Eli_Column"), "Lena wants the ring, and the nearest of it is on a column");
	P.For(5.0);
	Report("m_help_walk", !P.Helps.empty() && P.Helps.back() == "Over the floor to the nearest column", "he is told where to");
	P.In.Away = 50.0;
	P.For(12.0);
	Report("m_prints", P.Heard("M35_Lena_Prints") && P.M.GetStep() == Step::Walk, "half way there are only their own prints");
	P.In.Away = 6.0;
	Report("m_line", P.Until(Step::Line), "at its foot");
	P.For(30.0);
	Report("m_three", P.Heard("M35_Eli_Three") && P.Helps.back() == "Look at where the cord is to go, and tell Moss", "a flake, a ledge, a hole");
	P.In.Over = Hold::Flake; P.In.Cord = CordState::Flies;
	P.For(4.0);
	P.In.Cord = CordState::Lies;
	P.For(12.0);
	Report("m_pull", P.Before("M35_Moss_Flake", "M35_Theo_Pull") && P.Helps.back().find("Pull on the cord") == 0, "over the flake, and now he is to pull");
	P.In.Cord = CordState::Creaks;
	P.For(0.5);
	Report("m_creaks", P.Heard("M35_Eli_Flake"), "it moves, and he says so at once");
	P.In.Cord = CordState::Falls;
	P.For(2.4);
	P.In.Cord = CordState::Slid; P.In.Wrong = 1;
	P.For(16.0);
	Report("m_flake", P.Heard("M35_Eli_All") && P.Heard("M35_Theo_Flake") && P.M.GetStep() == Step::Line, "the flake lies beside him, and it goes on");
	P.In.Over = Hold::Ledge; P.In.Cord = CordState::Lies;
	P.For(5.0);
	P.In.Cord = CordState::Slid; P.In.Wrong = 2;
	P.For(9.0);
	Report("m_ledge", P.Before("M35_Moss_Ledge", "M35_Theo_Ledge"), "the ledge was having a lie-down");
	P.In.Over = Hold::Eye; P.In.Cord = CordState::Lies;
	P.For(5.0);
	P.In.Cord = CordState::Holds;
	Report("m_up", P.Until(Step::Up) && P.Got[CueKind::RopeUp] == 1 && P.Heard("M35_Theo_Learnt") && !P.Heard("M35_Theo_Lucky"), "the hole holds him: the rope goes up");
	P.For(3.0);
	Report("m_help_rope", P.Helps.back().find("Onto the rope: [R]") == 0, "and he onto it");
	P.In.bOnRope = true; P.In.High = 1.3; P.In.bAtLine = true;
	P.For(16.0);
	Report("m_first_line", P.Before("M35_Eli_First", "M35_Lena_Hook") && P.Helps.back() == "Hook the tape on the white line", "a white line, and a tape on it");
	P.In.bHooked = true; P.In.High = 4.1;
	P.For(7.0);
	Report("m_second", P.Heard("M35_Lena_Far") && P.Helps.back() == "Read the tape", "the next one: how far?");
	P.In.Reads = 1; P.In.bAtLine = false;
	P.For(9.0);
	Report("m_read", P.Heard("M35_Eli_Read") && P.Heard("M35_Priya_Why") && !P.Heard("M35_Eli_Loose"), "two metres eighty-six");
	P.In.Reads = 2; P.In.High = 7.0;
	P.For(4.0);
	Report("m_same", P.Heard("M35_Eli_Same") && P.Helps.back() == "On to the next white line", "and the same again");
	{
		Play Q = P;
		Q.In.Reads = 3; Q.In.bLoose = true;
		Q.For(8.0);
		Report("m_loose", Q.Heard("M35_Lena_Loose") && !Q.Heard("M35_Priya_Weeks") && Q.Helps.back() == "Every line, one after the other", "who leaves a line out is sent back to look");
		Q.In.Reads = 6; Q.In.bLoose = false; Q.In.bGood = true;
		Q.For(5.0);
		Report("m_mended", Q.Heard("M35_Eli_Third"), "and may mend it");
	}
	P.In.Reads = 3; P.In.bGood = true;
	P.For(40.0);
	Report("m_plate", P.Before("M35_Lena_There", "M35_Priya_Hours") && P.Before("M35_Priya_Hours", "M35_Moss_Plate") && P.Heard("M35_Lena_Oil") && P.M.GetStep() == Step::Up, "four hundred hours, and Moss has the plate; the ring is still over him");
	P.In.High = 18.6;
	Report("m_ring", P.Until(Step::Ring), "up to it");
	P.For(9.0);
	Report("m_photo_first", P.Helps.back() == "A picture of the ring", "first the picture");
	P.In.bPhoto = true;
	P.For(8.0);
	Report("m_then_drill", P.Heard("M35_Priya_Drill") && P.Helps.back() == "A core out of the ring", "then the drill");
	P.In.bCore = true;
	Report("m_call", P.Until(Step::Call) && P.Before("M35_Eli_Sum", "M35_Priya_Sum") && P.Before("M35_Eli_Over", "M35_Lena_Then"), "eleven hundred years, and then they switched it on");
	const size_t Words = P.Said.size();
	P.For(6.0);
	Report("m_still", P.Got[CueKind::Echo] == 0 && P.Said.size() == Words, "nobody says anything for six seconds");
	P.For(3.0);
	Report("m_echo", P.Got[CueKind::Echo] == 1 && P.Said.size() == Words, "then somebody has called, and still nobody speaks");
	Report("m_down", P.Until(Step::Down) && P.Before("M35_Priya_Who", "M35_Eli_Nobody") && P.Before("M35_Priya_Takes", "M35_Eli_Know"), "it was his own voice, a day late");
	P.For(3.0);
	Report("m_help_down", P.Helps.back().find("Change over with [E]") == 0, "down again, and how: over to the descender first");
	P.In.bOnRope = false; P.In.bFree = true; P.In.High = 0.0;
	P.For(3.0);
	Report("m_help_box", P.Helps.back() == "The core into its box" && P.M.GetStep() == Step::Down, "it is not done before it is in its box");
	P.In.bBoxed = true;
	Report("m_done", P.Until(Step::Done) && P.Got[CueKind::Done] == 1 && P.Before("M35_Priya_Echo", "M35_Theo_Echo"), "Theo likes an echo");
	P.For(5.0);
	Report("m_silent", P.Got[CueKind::Done] == 1, "done once");
	Play E;
	E.Take(E.M.GoTo(Step::Line));
	E.For(26.0);
	E.In.Over = Hold::Eye; E.In.Cord = CordState::Lies;
	E.For(6.0);
	E.In.Cord = CordState::Holds;
	(void)E.Until(Step::Up);
	Report("m_lucky", E.Heard("M35_Theo_Lucky") && !E.Heard("M35_Theo_Learnt"), "whoever begins with the hole is unbearable");
	std::set<std::string> Once(P.Said.begin(), P.Said.end());
	Report("m_once", Once.size() == P.Said.size(), "nothing is said twice");
	Play G;
	G.Take(G.M.GoTo(Step::Ring));
	Report("m_goto", G.Got[CueKind::RopeUp] == 1 && G.M.GetStep() == Step::Ring, "from the console the rope is there as well");
	bool bNames = true;
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Report("m_names", bNames, "names there and back");
	std::printf("mission 3.5: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
