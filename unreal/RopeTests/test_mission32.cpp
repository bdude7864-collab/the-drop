// THE DROP - tests of mission 3.2 "Night Work" as plain logic. No engine.
#include "../Source/TheDrop/Mission/TDMission32.h"

#include <cstdio>
#include <map>
#include <set>

using namespace TD::Mission::NightWork;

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
	int Times(const char* Id) const { int N = 0; for (const std::string& X : Said) { N += X == Id ? 1 : 0; } return N; }
};

int main()
{
	Play P;
	P.For(20.0);
	Report("m_tape", P.M.GetStep() == Step::Tape && P.Heard("M32_Moss_Tape"), "he glows; there is tape in the lid of the box");
	P.In.Bare = 1;
	P.For(6.0);
	const bool bLeft = P.Heard("M32_Priya_Left");
	P.In.Bare = 0;
	P.For(8.0);
	Report("m_egg", bLeft && P.Heard("M32_Eli_Egg") && P.M.GetStep() == Step::Tape, "one is left; then her helmet");
	P.In.bLevel = true;
	P.For(1.0);
	const bool bWaits = P.M.GetStep() == Step::Tape;
	P.In.bMud = true;
	P.For(0.1);
	Report("m_mud", bWaits && P.M.GetStep() == Step::Level, "without mud on it she does not come");
	P.For(26.0);
	Report("m_noise", P.Heard("M32_Eli_Puddle") && P.Got[CueKind::DrillComes] == 0, "something in the roof");
	P.In.bUnderDrill = true;
	P.For(2.0);
	Report("m_drill", P.M.GetStep() == Step::Drill && P.Got[CueKind::DrillComes] == 1 && P.Heard("M32_Priya_Back"), "it comes through");
	P.In.bDrillThrough = true;
	P.For(8.0);
	P.In.bDrillGone = true;
	Report("m_up", P.Until(Step::Window, 40.0) && P.Heard("M32_Eli_Always"), "and goes up again; a hundred and twelve; a love song");
	P.In.bWindow = true;
	P.For(40.0);
	Report("m_lamp", P.M.GetStep() == Step::Window && P.Heard("M32_Moss_Moves"), "with the lamp on it does not go on");
	P.In.bLampOff = true;
	P.For(0.1);
	Report("m_wait", P.M.GetStep() == Step::Wait, "off");
	for (double A = 0.0; A < 1.0; A += 0.01) { P.In.Adapted = A; P.For(0.4); }
	P.In.Adapted = 1.0;
	Report("m_eyes", P.Until(Step::Shelf, 30.0) && P.Heard("M32_Priya_Rod") && P.Heard("M32_Eli_See"), "he sees the shelf, and knows the times");
	P.In.Along = 4.0;
	P.In.LampIn = 4.0;
	P.For(4.0);
	P.In.LampIn = 30.0;
	P.In.Stones = 1;
	P.For(4.0);
	const bool bNobody = P.Heard("M32_Eli_Nobody") && !P.Heard("M32_Rim_Rock");
	P.In.Stones = 2;
	P.In.bHeard = true;
	P.For(5.0);
	Report("m_stones", bNobody && P.Heard("M32_Rim_Rock") && P.Heard("M32_Priya_LampComes"), "a stone in the noise, a stone in the quiet, and the lamp");
	// they see him
	P.In.bSeen = true;
	P.For(3.0);
	const bool bCalled = P.Heard("M32_Rim_You");
	P.In.bSeen = false;
	P.In.Stones = 0;
	P.In.bHeard = false;
	const Step Back = P.M.Again();
	P.In.Along = 0.0;
	P.For(5.0);
	Report("m_seen", bCalled && Back == Step::Shelf && P.M.GetStep() == Step::Shelf && P.Times("M32_Priya_Again") == 1 && P.Times("M32_Priya_Stones") == 1, "a voice from above; from the last dark place, without all the talk");
	P.In.Along = 33.0;
	P.For(0.1);
	Report("m_gap", P.M.GetStep() == Step::Gap, "no floor");
	P.For(8.0);
	P.In.Along = 38.0;
	P.For(3.0);
	Report("m_over", P.M.GetStep() == Step::Eye && P.Got[CueKind::EyeComes] == 0, "over on the rail");
	P.In.Along = 43.5;
	P.For(9.0);
	Report("m_eye", P.Got[CueKind::EyeComes] == 1 && P.Heard("M32_Priya_Talking") && P.M.GetStep() == Step::Eye, "the camera flies this strip; do not move, and do not talk");
	P.In.bEyeOver = true;
	Report("m_eye_over", P.Until(Step::Man, 20.0) && P.Heard("M32_Priya_Wall"), "a wall with a wall on it");
	P.In.Along = 55.0;
	P.For(7.0);
	Report("m_rope", P.Got[CueKind::ManComes] == 1 && P.Heard("M32_Priya_Still"), "a rope comes down");
	P.In.bManHere = true;
	P.For(34.0);
	Report("m_man", P.Heard("M32_Man_Lena") && P.Heard("M32_Man_Nothing") && P.Got[CueKind::ManGoes] == 1, "nine; Lena?; nothing down here");
	P.In.bIn = true;
	P.For(1.0);
	const bool bNotYet = P.M.GetStep() == Step::Man;
	P.In.bManGone = true;
	P.For(0.1);
	Report("m_in", bNotYet && P.M.GetStep() == Step::Heading, "they wait until he has gone up");
	P.In.bLampOff = false;
	P.For(5.0);
	P.In.bTags = true;
	P.For(3.0);
	P.In.bBox = true;
	P.For(24.0);
	P.In.bShot = true;
	Report("m_done", P.Until(Step::Done, 40.0) && P.Said.back() == "M32_Eli_One" && P.Got[CueKind::Done] == 1, "her numbers, their gauge, a picture of it");

	std::set<std::string> Seen;
	bool bTwice = false;
	for (const std::string& X : P.Said) { bTwice = bTwice || !Seen.insert(X).second; }
	Report("m_twice", !bTwice, "nobody repeats himself");

	Play G;
	G.Take(G.M.GoTo(Step::Eye));
	G.In.Along = 44.0;
	G.In.bLampOff = true;
	G.For(8.0);
	G.In.bSeen = true;
	G.For(2.0);
	Report("m_eye_seen", G.Heard("M32_Rim_Light") && G.M.Again() == Step::Eye, "seen by the camera: a light on that; again from this side of the gap");
	G.In.bSeen = false;
	G.For(4.0);
	Report("m_eye_again", G.Got[CueKind::EyeComes] == 2, "and it comes again");
	bool bNames = true;
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Report("m_names", bNames && StepFromName("nowhere") == Step::Done, "names there and back");
	std::printf("mission 3.2: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
