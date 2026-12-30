// Offline tests of mission 1.7: who says what when, what follows what, and what the old man shouts after somebody who walks too fast.
#include "../Source/TheDrop/Mission/TDMission17.h"

#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::CornerShop;

namespace
{
int Passed = 0, Failed = 0;

void Report(const char* What, bool bOk, const std::string& Note = "")
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", What, Note.c_str());
	(bOk ? Passed : Failed)++;
}

constexpr double Dt = 1.0 / 60.0;

// The world: every spoken line takes 2 s, ringing 3 s each time.
struct Run
{
	Mission M;
	Input In;
	std::vector<Cue> All;
	double Time = 0.0, Speaks = 0.0;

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
			Time += Dt;
		}
	}
	int Count(CueKind K, const char* Text = nullptr) const
	{
		int N = 0;
		for (const Cue& C : All) { N += C.Kind == K && (Text == nullptr || C.Text == Text); }
		return N;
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
};

// Whoever is quicker than the lines does not hear about a place that lies behind him.
void TestQuick()
{
	Run R;
	R.For(50.0);
	R.In.ToWater = -1.0;
	R.In.Depth = 60.0;
	R.For(3.0);
	R.In.ToShop = 1.0;
	R.For(1.0);
	R.In.bLifted = R.In.bInShop = true;
	R.For(12.0);
	Report("quick: nothing about the water or the cars once he is in the shop", R.Is(Step::Voice) && R.Find("M17_Okafor_Line") < 0 && R.Find(CueKind::Rings) < 0 && R.Find("M17_Eli_Moved") < 0 && R.Find("M17_Okafor_Shutter") < 0, StepName(R.M.GetStep()));
	Report("quick: the bell and his voice all the same", R.Count(CueKind::Bell) == 1 && R.Find("M17_Okafor_Bell") >= 0);
	R.In.ToFreezer = 1.0;
	R.For(0.5);
	R.In.Taken = 4;
	R.In.bShoved = R.In.bHatch = R.In.bInCellar = true;
	R.For(30.0);
	Report("quick: no prices any more down in the cellar", R.Is(Step::Okafor) && R.Find("M17_Okafor_Ice") < 0 && R.Find("M17_Okafor_Loud") < 0, StepName(R.M.GetStep()));
}

void TestWhole()
{
	Run R;
	R.For(13.0);
	Report("ring: it rings before anybody lifts", R.Find(CueKind::Ring) >= 0 && R.Find(CueKind::Lift) < 0 && R.Find("M17_Moss_Cable") < R.Find(CueKind::Ring));
	R.For(37.0);
	Report("ring: closed, and then he is asked who he is", R.Find(CueKind::Lift) < R.Find("M17_Okafor_Closed") && R.Find("M17_Okafor_Closed") < R.Find("M17_Moss_Who") && R.Find("M17_Moss_Who") >= 0);
	Report("ring: said and done, down the street", R.Is(Step::Street) && R.Count(CueKind::Radio, "M17_Moss_Go") == 1, StepName(R.M.GetStep()));
	R.For(8.0);
	Report("street: he sees the lamp, then the help text", R.Count(CueKind::Radio, "M17_Eli_Street") == 1 && R.Count(CueKind::Prompt) == 1);
	R.In.ToWater = -1.0;
	R.In.Depth = 20.0;
	R.For(40.0);
	Report("wade: rings where nobody stands, then he says so", R.Is(Step::Wade) && R.Count(CueKind::Rings) == 1 && R.Find(CueKind::Rings) < R.Find("M17_Eli_Moved"));
	R.In.ToShop = 2.0;
	R.For(6.0);
	Report("shutter", R.Is(Step::Shutter) && R.Count(CueKind::Phone, "M17_Okafor_Shutter") == 1);
	R.In.bLifted = true;
	R.For(3.0);
	Report("under it", R.Is(Step::Under));
	R.In.bInShop = true;
	R.For(12.0);
	Report("voice: the bell first, then he is still closed", R.Is(Step::Voice) && R.Find(CueKind::Bell) >= 0 && R.Find(CueKind::Bell) < R.Find("M17_Okafor_Bell"));
	R.In.ToFreezer = 1.5;
	R.For(7.0);
	Report("empty: the freezer is too heavy, of course", R.Is(Step::Empty) && R.Count(CueKind::Say, "M17_Okafor_Full") == 1);
	R.In.Taken = 1;
	R.For(3.0);
	Report("empty: a price for the peas and for nothing else", R.Count(CueKind::Say, "M17_Okafor_Peas") == 1 && R.Count(CueKind::Say, "M17_Okafor_Fish") == 0);
	R.In.Taken = 2;
	R.For(9.0);
	Report("empty: is he adding this up?", R.Find("M17_Okafor_Fish") < R.Find("M17_Eli_Adding") && R.Find("M17_Eli_Adding") < R.Find("M17_Okafor_Adding") && R.Is(Step::Empty));
	R.In.Taken = 4;
	R.For(8.0);
	Report("empty: whoever is quick gets both prices", R.Count(CueKind::Say, "M17_Okafor_Ice") == 1 && R.Count(CueKind::Say, "M17_Okafor_Lamb") == 1 && R.Is(Step::Shove));
	R.In.bShoved = true;
	R.For(4.0);
	Report("hatch: that was loud", R.Is(Step::Hatch) && R.Count(CueKind::Say, "M17_Okafor_Loud") == 1);
	R.In.bHatch = true;
	R.For(1.0);
	Report("down", R.Is(Step::Down));
	R.In.bInCellar = true;
	R.For(5.0);
	Report("he wants to be talked to", R.Is(Step::Okafor) && R.Count(CueKind::Prompt, "Talk to Mr Okafor: E") == 1);
	R.In.bAsked = true;
	R.For(3.0);
	Report("the box first", R.Is(Step::Box) && R.Count(CueKind::Lamp) == 0);
	R.In.bBox = true;
	R.For(18.0);
	Report("climb: Joyce's glove, and then he has the light", R.Is(Step::Climb) && R.Find("M17_Okafor_Joyce") > R.Find("M17_Eli_Glove") && R.Count(CueKind::Lamp) == 1 && R.Find(CueKind::Lamp) < R.Find("M17_Okafor_Light"));
	R.In.bInCellar = false;
	R.For(5.0);
	Report("out: the water has come up", R.Is(Step::Out) && R.Count(CueKind::Rise) == 1 && R.Count(CueKind::Say, "M17_Okafor_Shelf") == 1);
	R.In.bOut = true;
	R.In.bInShop = false;
	R.In.Behind = 2.5;
	R.In.ToLine = 24.0;
	R.For(26.0);
	Report("back: rings, the light goes there, and he says what he has seen", R.Is(Step::Back) && R.Count(CueKind::Rings) == 3 && R.Find(CueKind::Look) < R.Find("M17_Okafor_Cars") && R.Find("M17_Okafor_Walk") > R.Find("M17_Eli_What"));
	R.In.ToLine = 2.0;
	R.In.Behind = 9.0;
	R.For(3.0);
	Report("back: not without him", R.Is(Step::Back));
	R.In.Behind = 3.0;
	R.For(3.0);
	Report("clip him in", R.Is(Step::Clip));
	R.In.bClipped = true;
	R.For(4.0);
	Report("he has a word", R.Is(Step::Word) && R.Count(CueKind::Prompt, "He wants a word") == 1);
	R.In.bEnded = true;
	R.For(4.0);
	Report("he is not up yet, so it is not my turn", R.Is(Step::Word) && R.Count(CueKind::Prompt, "Clip yourself in") == 0);
	R.In.bUp = true;
	R.For(12.0);
	Report("self: the bell again, far away, with nobody there", R.Is(Step::Self) && R.Count(CueKind::Bell) == 2 && R.All[static_cast<size_t>(R.Find("M17_Eli_Up")) - 1].Kind == CueKind::Bell);
	R.In.bSelf = true;
	R.For(1.0);
	Report("done, once", R.Is(Step::Done) && R.Count(CueKind::Done) == 1);
	const size_t N = R.All.size();
	R.For(60.0);
	Report("and then nobody says anything more", R.All.size() == N);
	int Twice = 0;
	for (size_t A = 0; A < R.All.size(); ++A)
	{
		for (size_t B = A + 1; B < R.All.size(); ++B) { Twice += R.All[A].Kind != CueKind::Prompt && !R.All[A].Text.empty() && R.All[A].Text == R.All[B].Text; }
	}
	Report("no line is said twice", Twice == 0);
}

void TestHurry()
{
	Run R;
	R.For(4.0);
	R.In.Depth = 30.0;
	R.In.ToWater = -2.0;
	R.For(1.0);
	Report("hurry: in the water before anybody has answered", R.Is(Step::Wade));
	R.For(60.0);
	Report("hurry: everything is still said, in order", R.Find("M17_Okafor_Closed") >= 0 && R.Find("M17_Okafor_Closed") < R.Find("M17_Moss_Go") && R.Find("M17_Moss_Go") < R.Find("M17_Eli_Water"));
	Run S;
	S.M.GoTo(Step::Empty);
	S.In.bInShop = true;
	S.In.Taken = 4;
	S.For(0.5);
	Report("hurry: four at once do not end the step before they are priced", S.M.GetStep() == Step::Shove || S.M.GetStep() == Step::Empty);
	S.For(20.0);
	Report("hurry: four prices", S.Count(CueKind::Say, "M17_Okafor_Peas") + S.Count(CueKind::Say, "M17_Okafor_Fish") + S.Count(CueKind::Say, "M17_Okafor_Ice") + S.Count(CueKind::Say, "M17_Okafor_Lamb") == 4 && S.Is(Step::Shove));
}

void TestCalls()
{
	Run R;
	R.M.GoTo(Step::Back);
	R.In.bOut = true;
	R.In.ToLine = 20.0;
	R.In.Behind = 3.0;
	R.For(22.0);
	const int Before = R.Count(CueKind::Say, "M17_Okafor_Wait") + R.Count(CueKind::Say, "M17_Okafor_Wait2");
	Report("calls: nobody calls who is not left behind", Before == 0);
	R.In.Behind = 8.0;
	R.In.bCalls = true;
	R.For(1.0);
	R.In.bCalls = false;
	R.For(3.0);
	Report("calls: he does when he is", R.Count(CueKind::Say, "M17_Okafor_Wait") == 1);
	R.In.bCalls = true;
	R.For(6.0);
	Report("calls: not again at once", R.Count(CueKind::Say, "M17_Okafor_Wait") + R.Count(CueKind::Say, "M17_Okafor_Wait2") == 1);
	R.For(12.0);
	Report("calls: then in other words", R.Count(CueKind::Say, "M17_Okafor_Wait2") == 1);
	R.In.bCalls = false;
	R.For(45.0);
	Report("calls: the help text says who has the light", R.Count(CueKind::Prompt, "Wait for Mr Okafor. He has the light") >= 1);
}

void TestRest()
{
	bool bNames = true;
	for (int I = 0; I < static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Report("every step has its name", bNames && StepFromName("tea") == Step::Done);
	Run R;
	R.M.GoTo(Step::Shove);
	R.In.bInShop = true;
	R.In.bBusy = true;
	R.For(20.0);
	Report("help waits while his hands are full", R.Count(CueKind::Prompt) == 0);
	R.In.bBusy = false;
	R.For(3.0);
	Report("and comes when they are free", R.Count(CueKind::Prompt) == 1);
	R.For(30.0);
	Report("not again at once", R.Count(CueKind::Prompt) == 1);
	R.For(15.0);
	Report("but when he gets nowhere", R.Count(CueKind::Prompt) == 2);
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		Mission M;
		M.GoTo(static_cast<Step>(I));
		if (M.GetStep() != static_cast<Step>(I)) { Report("goto", false, StepName(static_cast<Step>(I))); }
	}
}
}  // namespace

int main()
{
	TestWhole();
	TestQuick();
	TestHurry();
	TestCalls();
	TestRest();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
