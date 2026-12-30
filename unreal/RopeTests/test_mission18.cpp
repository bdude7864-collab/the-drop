// Offline tests of mission 1.8: who says what when, what follows what, the tug on the rope, and the light that is out and now and then is not.
#include "../Source/TheDrop/Mission/TDMission18.h"

#include <algorithm>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::Cordon;

namespace
{
int Passed = 0, Failed = 0;

void Report(const char* What, bool bOk, const std::string& Note = "")
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", What, Note.c_str());
	(bOk ? Passed : Failed)++;
}

constexpr double Dt = 1.0 / 60.0;

// The world: every spoken line takes 2 s, each ring of the telephone 3 s.
struct Run
{
	Mission M;
	Input In;
	std::vector<Cue> All;
	double Speaks = 0.0;

	Run() = default;
	explicit Run(const Tuning& T) : M(T) {}

	void For(double Seconds)
	{
		for (double S = 0.0; S < Seconds; S += Dt)
		{
			In.bSpoken = Speaks > 0.0;
			Speaks -= Dt;
			for (const Cue& C : M.Tick(Dt, In))
			{
				All.push_back(C);
				if (C.Kind == CueKind::Radio || C.Kind == CueKind::Say || C.Kind == CueKind::Phone) { Speaks = 2.0; }
				if (C.Kind == CueKind::Ring) { Speaks = 3.0 * C.Number; }
			}
		}
	}
	int Count(CueKind K, const char* Text = nullptr) const
	{
		return static_cast<int>(std::count_if(All.begin(), All.end(), [K, Text](const Cue& C) { return C.Kind == K && (Text == nullptr || C.Text == Text); }));
	}
	int Find(const char* Text) const
	{
		for (size_t I = 0; I < All.size(); ++I) { if (All[I].Text == Text) { return static_cast<int>(I); } }
		return -1;
	}
	int Find(CueKind K) const
	{
		for (size_t I = 0; I < All.size(); ++I) { if (All[I].Kind == K) { return static_cast<int>(I); } }
		return -1;
	}
	bool Is(Step S) const { return M.GetStep() == S; }
	std::string Name() const { return StepName(M.GetStep()); }
};

void ToTheBolt(Run& R)
{
	R.For(14.0);
	R.In.bListed = true;
	R.For(1.0);
	R.In.bPaper = true;
	R.For(6.0);
	R.In.bOnRope = true;
	for (double D = 0.0; D < 60.0; D += 0.5)
	{
		R.In.Below = D;
		R.In.ToLowest = 60.0 - D;
		R.For(0.8);
	}
	R.For(12.0);
}

void TestWhole()
{
	Run R;
	R.For(12.0);
	Report("list: Moss has a word on the way in", R.Is(Step::List) && R.Count(CueKind::Say, "M18_Moss_Morning") == 1 && R.Count(CueKind::Say, "M18_Moss_Ruiz") == 1);
	Report("list: then the help text", R.Find("Ruiz is at the board, by the fire engine") > R.Find("M18_Moss_Ruiz"));
	R.In.bListed = true;
	R.For(4.0);
	Report("paper: the man from the council", R.Is(Step::Paper));
	R.In.bPaper = true;
	R.For(8.0);
	Report("clip: nothing of theirs stays", R.Is(Step::Clip) && R.Count(CueKind::Say, "M18_Ruiz_Rope") == 1 && R.Find("Clip on to your rope at the edge") >= 0);
	R.In.bOnRope = true;
	for (double D = 0.0; D < 60.0; D += 0.5)
	{
		R.In.Below = D;
		R.In.ToLowest = 60.0 - D;
		R.For(0.8);
	}
	const int Across = R.Find("M18_Eli_Across"), Kettle = R.Find("M18_Eli_Kettle"), Dusk = R.Find("M18_Eli_Dusk");
	Report("descend: three places by daylight, in order", Across >= 0 && Across < Kettle && Kettle < Dusk);
	R.For(12.0);
	Report("lowest: he is at his own anchor", R.Is(Step::Lowest) && R.Count(CueKind::Radio, "M18_Eli_Last") == 1, R.Name());
	R.In.Out = 1;
	R.For(12.0);
	Report("mud: there is another one beside it", R.Is(Step::Mud) && R.Find("M18_Eli_Other") > R.Find("M18_Eli_Last"));
	R.In.MudOff = 2;
	R.For(3.0);
	Report("mud: two pieces are not enough", R.Is(Step::Mud));
	R.In.MudOff = 3;
	R.For(1.0);
	R.In.bTagRead = true;
	R.For(6.0);
	Report("tag: nobody is hurried past what Theo has to say", R.Is(Step::Tag));
	R.For(24.0);
	Report("tag: worn on top, so somebody came up", R.Count(CueKind::Radio, "M18_Theo_Up") == 1 && R.Find("M18_Theo_Which") < R.Find("M18_Eli_Which") && R.Find("M18_Eli_Which") < R.Find("M18_Theo_Up"));
	Report("below: it is not the only one", R.Is(Step::Below), R.Name());
	R.In.bSawSecond = true;
	R.For(4.0);
	Report("below: the second is told, the third is not seen yet", R.Count(CueKind::Radio, "M18_Eli_Second") == 1 && R.Find("M18_Eli_Third") < 0 && R.Is(Step::Below));
	R.In.bSawThird = true;
	R.For(12.0);
	Report("below: they go on into the dark", R.Count(CueKind::Radio, "M18_Eli_Third") == 1 && R.Is(Step::First), R.Name());
	R.For(16.0);
	const int Knock = R.Find(CueKind::Knocks);
	Report("knocks: three, after everybody has fallen silent", R.Count(CueKind::Knocks) == 1 && Knock > R.Find("M18_Eli_Far") && R.All[static_cast<size_t>(Knock)].Number == 3.0);
	Report("knocks: nobody claims them, and Theo wants him up", R.Find("M18_Eli_Knock") > Knock && R.Find("M18_Theo_Come") > R.Find("M18_Eli_Knock"));
	R.In.Below = 46.0;
	R.In.Out = 2;
	R.For(10.0);
	Report("second: they come two hours early", R.Is(Step::Second) && R.Count(CueKind::Early) == 1 && R.Find("M18_Ruiz_Early") > R.Find(CueKind::Early));
	Report("second: nobody has touched the rope yet", R.Count(CueKind::Pull) == 0);
	R.In.bHalfOut = true;
	R.For(0.1);
	Report("hold: the first tug comes at once, and the help with it", R.Is(Step::Hold) && R.Count(CueKind::Pull) == 1 && R.Count(CueKind::Prompt, "Clip back in: hold E") == 1);
	R.For(3.0);
	R.In.bClippedBack = true;
	R.For(0.1);
	Report("hold: in time, nothing slips", R.Is(Step::Third) && R.M.GetSlips() == 0 && R.Count(CueKind::Slip) == 0 && R.All.back().Kind == CueKind::Pull && R.All.back().Number == 0.0);
	R.For(12.0);
	Report("third: Ruiz has their names", R.Count(CueKind::Radio, "M18_Ruiz_Names") == 1 && R.Find("M18_Eli_Clipped") < R.Find("M18_Ruiz_Names"));
	R.In.bHalfOut = false;
	R.In.Out = 3;
	R.In.Below = 14.0;
	R.For(5.0);
	Report("last: one more", R.Is(Step::Last));
	R.In.Out = 4;
	R.For(6.0);
	Report("edge: that is all of them", R.Is(Step::Edge) && R.Count(CueKind::Radio, "M18_Eli_All") == 1);
	R.In.bUp = true;
	R.In.bOnRope = false;
	R.In.Below = 0.0;
	R.For(3.0);
	Report("carrick: he waits until one talks to him", R.Is(Step::Carrick) && R.Find("Somebody is waiting to talk to you") >= 0);
	R.In.Chosen = Choice::Hidden;
	R.For(10.0);
	Report("gate: out, past the table with the milk", R.Is(Step::Gate) && R.Count(CueKind::Say, "M18_Joyce_Hands") == 1 && R.Count(CueKind::Say, "M18_Okafor_Milk") == 1);
	Report("gate: it is still open", R.Count(CueKind::Shut) == 0);
	R.In.bOutside = true;
	R.For(9.0);
	Report("night: the gate shuts, then it is evening, then it rings", R.Find(CueKind::Shut) >= 0 && R.Find(CueKind::Shut) < R.Find(CueKind::Evening) && R.Find(CueKind::Evening) < R.Find(CueKind::Ring));
	R.For(60.0);
	Report("night: he has to pick up himself", R.Is(Step::Night) && R.Find("M18_Priya_Name") < 0 && R.Count(CueKind::Prompt, "Pick up: E") >= 1);
	R.In.bPicked = true;
	R.For(25.0);
	Report("done: Priya has said what she wants, and that is Act 1", R.Is(Step::Done) && R.Count(CueKind::Done) == 1 && R.Find("M18_Priya_Name") < R.Find("M18_Priya_Rope") && R.Find("M18_Priya_Rope") < R.Find(CueKind::Done));
	Report("done: no line is said twice", [&R] {
		std::vector<std::string> Seen;
		for (const Cue& C : R.All)
		{
			if (C.Kind != CueKind::Radio && C.Kind != CueKind::Say && C.Kind != CueKind::Phone) { continue; }
			if (std::find(Seen.begin(), Seen.end(), C.Text) != Seen.end()) { return false; }
			Seen.push_back(C.Text);
		}
		return Seen.size() >= 38;
	}());
}

void TestSlow()
{
	Run R;
	R.M.GoTo(Step::Second);
	R.In.bOnRope = true;
	R.In.Out = 2;
	R.In.Below = 33.0;
	R.For(6.0);
	R.In.bHalfOut = true;
	R.For(4.0);
	Report("slow: the pull is gentle at first", R.Count(CueKind::Pull) == 1 && R.Count(CueKind::Slip) == 0);
	R.For(1.0);
	Report("slow: then it is not", R.Count(CueKind::Pull) == 2 && R.All.back().Number >= 0.0);
	R.For(4.5);
	Report("slow: the rope runs, and it is a fright and no death", R.Count(CueKind::Slip) == 1 && R.M.GetSlips() == 1 && R.Is(Step::Hold));
	const int S = R.Find(CueKind::Slip);
	Report("slow: by less than a metre", R.All[static_cast<size_t>(S)].Number > 50.0 && R.All[static_cast<size_t>(S)].Number < 100.0);
	R.For(8.0);
	Report("slow: and once more, half as far", R.Count(CueKind::Slip) == 2 && R.All[static_cast<size_t>(S)].Number > 1.5 * [&R] {
		double N = 0.0;
		for (const Cue& C : R.All) { if (C.Kind == CueKind::Slip) { N = C.Number; } }
		return N;
	}());
	Report("slow: he says so only once", R.Count(CueKind::Radio, "M18_Eli_Slip") == 1);
	R.In.bClippedBack = true;
	R.For(1.0);
	Report("slow: clipping in ends it all the same", R.Is(Step::Third));

	Tuning Calm;
	Calm.Clock = 0.0;
	Run C(Calm);
	C.M.GoTo(Step::Hold);
	C.In.bOnRope = C.In.bHalfOut = true;
	C.In.Out = 2;
	C.In.Below = 33.0;
	C.For(90.0);
	Report("calm: with the clock off he has as long as he likes", C.Is(Step::Hold) && C.Count(CueKind::Slip) == 0);
}

void TestOwnWays()
{
	Run A;
	A.For(1.0);
	A.In.bOnRope = true;
	A.In.Below = 5.0;
	A.For(8.0);
	Report("own way: straight on to the rope, without the board or the man", A.Is(Step::Descend) && A.Find("M18_Moss_Ruiz") < 0, A.Name());

	Run B;
	ToTheBolt(B);
	B.In.Out = 1;
	B.In.MudOff = 3;
	B.In.bTagRead = true;
	B.For(40.0);
	Report("own way: he is at the line of bolts", B.Is(Step::Below), B.Name());
	B.In.Below = 38.0;
	B.For(5.0);
	Report("own way: whoever climbs away has seen enough, and it still knocks", B.Is(Step::First) && B.Count(CueKind::Knocks) == 1, B.Name());

	Run C;
	C.M.GoTo(Step::Below);
	C.In.bOnRope = true;
	C.In.Out = 1;
	C.In.Below = 71.0;
	C.For(30.0);
	Report("stick: nobody mentions it", C.Find("M18_Eli_Stick") < 0);
	C.In.bStick = true;
	C.For(5.0);
	Report("stick: whoever has it in his hand has one line for it, and not for the radio", C.Count(CueKind::Say, "M18_Eli_Stick") == 1 && C.Is(Step::Below));
	C.For(60.0);
	Report("stick: only one", C.Count(CueKind::Say, "M18_Eli_Stick") == 1);

	Run D;
	D.M.GoTo(Step::Lowest);
	D.In.bOnRope = true;
	D.In.Below = 60.0;
	D.In.Out = 4;
	D.In.MudOff = 3;
	D.In.bTagRead = true;
	D.In.bSawSecond = D.In.bSawThird = true;
	D.For(80.0);
	Report("own way: steps that are already true are passed", D.Is(Step::Edge), D.Name());
	Report("own way: without a tug on a rope that hangs in nothing any more", D.Count(CueKind::Slip) == 0);

	for (int I = 0; I < static_cast<int>(Step::Done); ++I)
	{
		if (StepFromName(StepName(static_cast<Step>(I))) != static_cast<Step>(I)) { Report("names: there and back", false, StepName(static_cast<Step>(I))); }
	}
	Report("names: a step that does not exist is the end", StepFromName("nonsense") == Step::Done);
}

void TestStick()
{
	double Dark = 0.0, LongestDark = 0.0, ShortestDark = 1e9, Lit = 0.0, LongestLit = 0.0, Brightest = 0.0, Sum = 0.0;
	int Flickers = 0;
	const double Step_ = 0.01, Whole = 1500.0;
	for (double S = 0.0; S < Whole; S += Step_)
	{
		const double G = StickGlow(S);
		Brightest = (std::max)(Brightest, G);
		Sum += G;
		if (G < 0.0 || G > 1.0) { Report("stick: between nothing and full", false, std::to_string(G)); return; }
		if (G > 0.004)
		{
			if (Dark > 5.0)
			{
				++Flickers;
				ShortestDark = (std::min)(ShortestDark, Dark);
				Lit = 0.0;
			}
			Lit += Step_ + (Dark < 5.0 ? Dark : 0.0);
			LongestLit = (std::max)(LongestLit, Lit);
			Dark = 0.0;
		}
		else
		{
			Dark += Step_;
			LongestDark = (std::max)(LongestDark, Dark);
		}
	}
	Report("stick: out for 13 to 30 seconds at a time", ShortestDark > 12.5 && LongestDark < 30.5, std::to_string(ShortestDark) + " to " + std::to_string(LongestDark));
	Report("stick: about three flickers a minute", Flickers > 55 && Flickers < 85, std::to_string(Flickers) + " in 25 minutes");
	Report("stick: each of them shorter than two seconds", LongestLit < 1.7, std::to_string(LongestLit));
	Report("stick: nearly full at its best, and dark on the whole", Brightest > 0.85 && Sum * Step_ / Whole < 0.03, std::to_string(Brightest));
	Report("stick: the same at the same time", StickGlow(123.4) == StickGlow(123.4) && StickGlow(-1.0) == 0.0);
}
}  // namespace

// From above the lamp may find the third bolt before the second.
void TestThirdFirst()
{
	Run R;
	R.In.bListed = R.In.bPaper = R.In.bTagRead = true;
	R.In.Out = 1;
	R.In.MudOff = 3;
	R.In.Below = 57.0;
	R.M.GoTo(Step::Below);
	R.In.bSawThird = true;
	R.For(6.0);
	Report("below: the lamp finds the third first, and he says nothing yet", R.Find("M18_Eli_Third") < 0 && R.Is(Step::Below), R.Name());
	R.In.bSawSecond = true;
	R.For(14.0);
	Report("below: he counts in order all the same", R.Find("M18_Eli_Second") >= 0 && R.Find("M18_Eli_Second") < R.Find("M18_Eli_Third") && R.Is(Step::First), R.Name());
}

int main()
{
	TestWhole();
	TestSlow();
	TestOwnWays();
	TestStick();
	TestThirdFirst();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
