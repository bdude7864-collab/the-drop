// Offline tests of mission 2.1: four things in any order, a plan that is refused until it is right, one question that he answers or does not, and a kettle.
#include "../Source/TheDrop/Mission/TDMission21.h"

#include <algorithm>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::Permit;

namespace
{
int Passed = 0, Failed = 0;

void Report(const char* What, bool bOk, const std::string& Note = "")
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", What, Note.c_str());
	(bOk ? Passed : Failed)++;
}

constexpr double Dt = 1.0 / 60.0;

// The world: every spoken line takes 2 s.
struct Run
{
	Mission M;
	Input In;
	std::vector<Cue> All;
	double Speaks = 0.0;

	void For(double Seconds)
	{
		for (double S = 0.0; S < Seconds; S += Dt)
		{
			In.bSpoken = Speaks > 0.0;
			Speaks -= Dt;
			for (const Cue& C : M.Tick(Dt, In))
			{
				All.push_back(C);
				if (C.Kind == CueKind::Radio || C.Kind == CueKind::Say) { Speaks = 2.0; }
			}
			In.bAsked = false;       // that is one frame long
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
	bool Is(Step S) const { return M.GetStep() == S; }
	std::string Name() const { return StepName(M.GetStep()); }
	std::string LastPrompt() const
	{
		for (size_t I = All.size(); I-- > 0;) { if (All[I].Kind == CueKind::Prompt) { return All[I].Text; } }
		return "";
	}
	void Light() { for (int I = 1; I <= Plugs; ++I) { In.Plugged = I; For(1.0); } For(8.0); }
	void Ropes()
	{
		In.Checked = 3;
		In.bFlawFound = true;
		For(7.0);
		In.bCut = true;
		For(4.0);
		In.Checked = In.Hung = RopeCount;
		For(5.0);
	}
	void Mast()
	{
		In.bMast = true;
		In.MastOff = 60.0;
		For(4.0);
		In.MastOff = 3.0;
		For(12.0);
	}
	void Box()
	{
		In.bBox = true;
		For(8.0);
	}
	void ToTheDeck()
	{
		For(6.0);
		In.bMet = true;
		For(20.0);
		In.bUp = true;
		For(12.0);
		In.ToBrink = 1.0;
	}
};

void TestWhole()
{
	Run R;
	R.For(6.0);
	Report("he waits for her, and says something to himself", R.Is(Step::Meet) && R.Count(CueKind::Say, "M21_Eli_Gate") == 1, R.Name());
	R.In.bMet = true;
	R.For(20.0);
	Report("ramp: she talks, and why comes after how long", R.Is(Step::Ramp) && R.Find("M21_Priya_Weeks") < R.Find("M21_Eli_Why") && R.Find("M21_Eli_Why") < R.Find("M21_Priya_Door"), R.Name());
	R.In.bUp = true;
	R.For(12.0);
	const size_t Before = R.All.size();
	Report("brink: from the far side of the deck it does not end", R.Is(Step::Brink), R.Name());
	R.In.ToBrink = 1.0;
	R.For(5.0);
	Report("brink: nobody says a word at the edge, and no help text either", R.Is(Step::Brink) && R.All.size() == Before, std::to_string(R.All.size() - Before));
	R.For(8.0);
	Report("then four things", R.Is(Step::Set) && R.Count(CueKind::Say, "M21_Priya_Four") == 1 && R.LastPrompt().find("begin where you like") != std::string::npos, R.LastPrompt());

	R.Light();
	Report("light: four plugs, four bays", R.Count(CueKind::Bay) == 4 && R.M.HasPower() && R.M.HowManySet() == 1);
	R.In.bFlawFound = true;
	R.For(8.0);
	Report("ropes: the bad place is told once, and what to do about it", R.Count(CueKind::Say, "M21_Eli_Flat") == 1 && R.LastPrompt().find("Cut the bad place") != std::string::npos, R.LastPrompt());
	R.Ropes();
	Report("ropes: hung", R.M.HasRopes() && R.Count(CueKind::Say, "M21_Priya_Ropes") == 1 && R.Count(CueKind::Say, "M21_Eli_Flat") == 1);
	R.Mast();
	Report("weather: the numbers stand still once it looks into the wind", R.M.HasForecast() && R.Count(CueKind::Forecast) == 1 && R.Count(CueKind::Say, "M21_Priya_Six") == 1);
	Report("three of four: still the four", R.Is(Step::Set) && R.M.HowManySet() == 3, R.Name());
	R.Box();
	Report("the box makes it four, and the bulbs come on over the table", R.Is(Step::Table) && R.Count(CueKind::Bulbs) == 1, R.Name());
	R.For(8.0);
	R.In.Faults = 2;
	R.In.bAsked = true;
	R.For(3.0);
	Report("table: a bad plan stays on the table", R.Is(Step::Table), R.Name());
	R.In.Faults = 0;
	R.For(3.0);
	Report("table: a good one too, until he puts it to them", R.Is(Step::Table), R.Name());
	R.In.bAsked = true;
	R.For(3.0);
	Report("table: then it is agreed", R.Is(Step::Proof) && R.Count(CueKind::Bulbs) == 1, R.Name());
	R.For(8.0);
	Report("proof: she asks and waits", R.Is(Step::Proof) && R.Count(CueKind::Say, "M21_Priya_Tag") == 1, R.Name());
	R.In.Shown = Tag::OnTheWall;
	R.For(12.0);
	Report("proof: the numbers, and who was at the bottom", R.Is(Step::Evening) && R.Find("M21_Priya_Numbers") >= 0 && R.Find("M21_Priya_Numbers") < R.Find("M21_Priya_Bottom") && R.Count(CueKind::Say, "M21_Priya_Fine") == 0, R.Name());
	R.For(60.0);
	Report("evening: it does not end before he has sat down", R.Is(Step::Evening) && R.Count(CueKind::Kettle) == 0, R.Name());
	R.In.bSat = true;
	R.For(5.0);
	Report("evening: the kettle, and time to hear it", R.Is(Step::Evening) && R.Count(CueKind::Kettle) == 1, R.Name());
	R.For(20.0);
	Report("evening: then it is time", R.Is(Step::Go), R.Name());
	R.For(8.0);
	R.In.bOnRope = true;
	R.For(1.0);
	Report("clipped in at the torn edge: done", R.Is(Step::Done) && R.Count(CueKind::Done) == 1, R.Name());
	R.For(60.0);
	Report("done: and silent after it", R.Count(CueKind::Done) == 1);
	bool bTwice = false;
	for (const Cue& C : R.All) { bTwice = bTwice || ((C.Kind == CueKind::Say || C.Kind == CueKind::Radio) && R.Count(C.Kind, C.Text.c_str()) != 1); }
	Report("no line is said twice", !bTwice);
}

// The four things, in each of the 24 orders.
void TestOrders()
{
	int Order[4] = {0, 1, 2, 3};
	int Good = 0, All = 0;
	do
	{
		Run R;
		R.ToTheDeck();
		R.For(14.0);
		for (const int What : Order)
		{
			if (What == 0) { R.Light(); }
			if (What == 1) { R.Ropes(); }
			if (What == 2) { R.Mast(); }
			if (What == 3) { R.Box(); }
		}
		R.For(6.0);
		++All;
		Good += R.Is(Step::Table) && R.Count(CueKind::Bay) == 4 && R.Count(CueKind::Forecast) == 1 && R.Count(CueKind::Bulbs) == 1 ? 1 : 0;
	} while (std::next_permutation(Order, Order + 4));
	Report("the four things work in every order", Good == All && All == 24, std::to_string(Good) + " of " + std::to_string(All));
}

// He does not stand at the edge, he plugs the light in: nobody makes him look.
void TestOwnWays()
{
	{
		Run R;
		R.ToTheDeck();
		R.In.ToBrink = 20.0;
		R.In.Plugged = 1;
		R.For(1.0);
		Report("whoever begins with the light does not have to go to the edge first", R.Is(Step::Set) && R.Count(CueKind::Bay) == 1, R.Name());
	}
	{
		Run R;
		R.ToTheDeck();
		R.For(14.0);
		R.In.Plugged = R.In.Checked = 4;
		R.In.Hung = RopeCount;
		R.For(6.0);
		Report("ropes that hang with the bad place in them do not count", !R.M.HasRopes());
	}
	{
		Run R;
		R.ToTheDeck();
		R.For(14.0);
		R.In.bMast = true;
		bool bEarly = false;
		for (int I = 0; I < 20; ++I)
		{
			R.In.MastOff = I % 2 == 0 ? 2.0 : 40.0;
			R.For(1.0);
			bEarly = bEarly || R.M.HasForecast();
		}
		Report("a mast that swings to and fro past the wind shows nothing", !bEarly);
		Report("and the help text says what is missing", R.LastPrompt() == "Turn the mast into the wind", R.LastPrompt());
	}
	{
		Run R;
		R.M.GoTo(Step::Table);
		for (int I = 0; I < 6; ++I)
		{
			R.In.Faults = 1;
			R.In.bAsked = true;
			R.For(6.0);
		}
		Report("after the third bad plan Moss says something, and only once", R.Count(CueKind::Say, "M21_Moss_Third") == 1 && R.Is(Step::Table), R.Name());
	}
	{
		Run R;
		R.M.GoTo(Step::Proof);
		R.For(8.0);
		R.In.Shown = Tag::KeptQuiet;
		R.For(6.0);
		Report("he keeps it to himself: she lets it be, and there is nothing about numbers", R.Is(Step::Evening) && R.Count(CueKind::Say, "M21_Priya_Fine") == 1 && R.Count(CueKind::Say, "M21_Priya_Numbers") == 0, R.Name());
	}
	{
		Run R;
		R.In.bBusy = true;
		R.For(30.0);
		Report("no help text while his hands are full", R.Count(CueKind::Prompt) == 0);
	}
}

void TestConsole()
{
	bool bNames = true, bArrives = true;
	for (int I = 0; I < static_cast<int>(Step::Done); ++I)
	{
		const Step S = static_cast<Step>(I);
		bNames = bNames && StepFromName(StepName(S)) == S;
		Run R;
		R.M.GoTo(S);
		R.For(0.5);
		bArrives = bArrives && R.Is(S);
	}
	Report("every step has a name, and one gets there", bNames && bArrives && StepFromName("nonsense") == Step::Done);
	Mission M;
	const std::vector<Cue> Out = M.GoTo(Step::Evening);
	const auto Lit = std::count_if(Out.begin(), Out.end(), [](const Cue& C) { return C.Kind == CueKind::Bay; });
	Report("whoever arrives later finds the light on, the forecast up and the bulbs lit", Lit == 4 && M.HowManySet() == 4 && std::any_of(Out.begin(), Out.end(), [](const Cue& C) { return C.Kind == CueKind::Bulbs; }));
}
}  // namespace

int main()
{
	TestWhole();
	TestOrders();
	TestOwnWays();
	TestConsole();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
