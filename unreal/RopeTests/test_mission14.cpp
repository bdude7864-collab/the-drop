// THE DROP - mission 1.4 tests: the steps in order and out of it, what happens on the way once each, and the end with the bell (Mission/TDMission14).
// g++ -std=c++17 -Wall -Wextra -Wpedantic -O2 test_mission14.cpp ../Source/TheDrop/Mission/TDMission14.cpp -o test_mission14
#include "../Source/TheDrop/Mission/TDMission14.h"

#include <cstdio>
#include <map>

using namespace TD::Mission::Bus41;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

// A level that remembers what it was told.
struct Play
{
	Mission M;
	Input In;
	std::vector<Cue> All;
	double Time = 0.0;

	void Run(double Seconds)
	{
		for (double T = 0.0; T < Seconds - 1e-9; T += 0.05)
		{
			Time += 0.05;
			for (const Cue& C : M.Tick(0.05, In)) { All.push_back(C); }
		}
	}
	int Count(CueKind Kind, const std::string& Text = "") const
	{
		int N = 0;
		for (const Cue& C : All) { N += C.Kind == Kind && (Text.empty() || C.Text == Text) ? 1 : 0; }
		return N;
	}
	std::string LastPrompt() const
	{
		for (size_t I = All.size(); I-- > 0;) { if (All[I].Kind == CueKind::Prompt) { return All[I].Text; } }
		return "";
	}
	bool At(Step S) const { return M.GetStep() == S; }
};

void DownTo(Play& P, double From, double To)
{
	P.In.bOnRope = true;
	for (double D = From; D <= To; D += 0.5) { P.In.BelowLip = D; P.Run(0.45); }
}

void Land(Play& P)
{
	P.In.BelowLip = 56.0;
	P.In.bOnShelf = true;
	P.In.ToBus = 6.0;
	P.Run(2.0);
	P.In.bOnRope = false;
	P.Run(1.0);
}

void Break(Play& P)
{
	P.In.ToBus = 1.0;
	P.Run(0.5);
	P.In.bPaneOut = true;
	P.Run(0.5);
	P.In.bInBus = true;
	P.In.PastMiddle = -5.0;
	P.Run(0.5);
}

void TestWay()
{
	Play P;
	P.Run(1.0);
	Report("w_quiet_first", P.All.empty() && P.At(Step::Word), "nothing in the first second");
	P.Run(2.0);
	Report("w_prompt", P.LastPrompt() == "Watch Manager Ruiz is at the edge", "then who to talk to");
	P.In.bGoSaid = true;
	P.Run(0.2);
	Report("w_over", P.At(Step::Over) && P.LastPrompt().find("master point") != std::string::npos, "her word: clip in");
	DownTo(P, 0.0, 0.5);
	Report("w_rope", P.At(Step::Over) && P.LastPrompt().find("let rope through") != std::string::npos, "on the rope: the next help");
	DownTo(P, 1.0, 15.0);
	Report("w_down", P.At(Step::Down) && P.Count(CueKind::Radio, "M14_Moss_Layers") == 1, "Moss about the layers, once");
	Report("w_rocks_on", P.Count(CueKind::Rocks, "wall") == 1 && P.All.back().Kind == CueKind::Rocks && P.All.back().Number == 1.0, "from 14 m the wall drops stones");
	DownTo(P, 15.5, 25.0);
	Report("w_fall", P.Count(CueKind::Radio, "M14_Ruiz_Below") == 1 && P.Count(CueKind::Fall, "wall") == 1, "at 24 m one comes for certain, after Ruiz has said what to do");
	DownTo(P, 25.5, 50.0);
	DownTo(P, 20.0, 50.0);      // up again and down: nothing is said twice
	Report("w_once", P.Count(CueKind::Radio) == 3 && P.Count(CueKind::Fall) == 3 && P.Count(CueKind::Rocks) == 2, "back up and down again: everything once, three stones for certain");
	Land(P);
	Report("w_shelf", P.At(Step::Shelf) && P.Count(CueKind::Radio, "M14_Ruiz_Tail") == 1 && P.LastPrompt().find("back window") != std::string::npos, "on the shelf: the back window");
	Report("w_no_shift_yet", P.Count(CueKind::Shift) == 0, "6 m from the bus it does not move");
	Break(P);
	Report("w_near", P.Count(CueKind::Shift) == 1, "it gives when he comes near, once");
	Report("w_hello", P.At(Step::Look) && P.Count(CueKind::Talk, "M14_Callum_01") == 1, "the pane is out: Callum speaks");
}

void TestInside()
{
	Play P;
	P.In.bGoSaid = true;
	DownTo(P, 0.0, 50.0);
	Land(P);
	Break(P);
	P.In.Bands[Callum] = 3;
	P.In.Bands[Joyce] = 2;
	P.In.PastMiddle = 0.5;
	P.Run(0.2);
	Report("i_middle", P.Count(CueKind::Shift) == 2 && P.Count(CueKind::Radio, "M14_Ruiz_Weight") == 1, "past the middle it gives again, and Ruiz has seen it");
	P.In.Bands[Gareth] = 1;
	P.Run(1.0);
	Report("i_bleeds", P.At(Step::Look), "three bands, but he still bleeds: not done");
	P.In.bBleeds = false;
	P.Run(0.2);
	Report("i_gear", P.At(Step::Rig) && P.Count(CueKind::Gear) == 1 && P.Count(CueKind::Radio, "M14_Osei_Gear") == 1, "now the gear comes down");
	P.Run(12.0);
	Report("i_right_band", P.Count(CueKind::Radio, "M14_Ruiz_Order") == 0, "Gareth is red: Ruiz has nothing to say about it");
	P.In.bRigged = true;
	P.Run(0.2);
	P.In.PastMiddle = 4.0;
	P.Run(0.2);
	Report("i_lever", P.At(Step::Free) && P.Count(CueKind::Talk, "M14_Gareth_02") == 1, "beside him: he tells about the lever");
	P.In.bSeatFree = true;
	P.Run(0.2);
	Report("i_seat", P.Count(CueKind::Shift) == 3 && P.LastPrompt().find("stretcher") != std::string::npos, "the seat jumps, the bus gives; bring the stretcher");
	P.In.bStretcherIn = true;
	P.Run(0.2);
	P.In.bGarethIn = true;
	P.Run(0.2);
	Report("i_haul", P.At(Step::Haul1), "strapped in: haul");
	P.In.bInBus = false;
	P.In.ToBus = 3.0;
	for (double D = 0.0; D < 14.0; D += 0.1) { P.In.Moved = D; P.Run(0.1); }
	Report("i_haul_events", P.Count(CueKind::Shift) == 4 && P.Count(CueKind::Fall, "shelf") == 1 && P.Count(CueKind::Radio, "M14_Osei_Below") == 1, "at 5 m the bus gives, at 9 m a stone, once each");
	P.In.bArrived = true;
	P.Run(0.2);
	Report("i_hook", P.LastPrompt().find("Hook him") != std::string::npos, "at the wall: hook him on");
	P.In.bGarethUp = true;
	P.Run(0.2);
	Report("i_one_up", P.At(Step::Joyce) && P.Count(CueKind::Radio, "M14_Ruiz_OneUp") == 1, "one up; Joyce is next");
	P.In.bArrived = false;
	P.In.bStretcherIn = false;
	P.In.Moved = 0.0;
	P.In.bJoyceTalked = P.In.bStretcherIn = P.In.bJoyceIn = true;
	P.Run(0.2);
	for (double D = 0.0; D < 9.5; D += 0.1) { P.In.Moved = D; P.Run(0.1); }
	Report("i_second_haul_quiet", P.Count(CueKind::Shift) == 4 && P.Count(CueKind::Fall, "shelf") == 1, "the second haul has none of the first one's events");
	P.In.bJoyceUp = true;
	P.Run(0.2);
	Report("i_callum", P.At(Step::Callum), "then Callum");
	P.In.bInBus = true;
	P.In.ToBus = 0.0;
	P.In.bCallumUp = true;
	P.Run(10.0);
	Report("i_not_with_him", P.At(Step::Bell) && P.Count(CueKind::Bell) == 0 && P.LastPrompt().find("Get off") != std::string::npos, "he is still in there: no bell, and he is told to get off");
	P.In.bInBus = false;
	P.In.ToBus = 3.0;
	P.Run(2.9);
	const bool bNotYet = P.Count(CueKind::Bell) == 0;
	P.Run(0.3);
	Report("i_bell", bNotYet && P.Count(CueKind::Bell) == 1, "3 s alone, then the bell");
	P.Run(2.6);
	Report("i_words", P.Count(CueKind::Radio, "M14_Eli_Bell") == 1 && P.Count(CueKind::Go) == 0, "he says it, low");
	P.Run(4.4);
	Report("i_go", P.Count(CueKind::Go) == 1, "and it goes");
	P.Run(5.0);
	Report("i_waits", P.At(Step::Bell) && P.Count(CueKind::Go) == 1, "until it is gone nothing more");
	P.In.bBusGone = true;
	P.Run(0.2);
	Report("i_count", P.At(Step::Up) && P.Count(CueKind::Radio, "M14_Moss_Gone") == 1 && P.Count(CueKind::Radio, "M14_Eli_Here") == 1 && P.Count(CueKind::Radio, "M14_Ruiz_Count") == 1, "Moss, Eli, Ruiz");
	P.In.bCalled = true;
	P.Run(0.2);
	Report("i_done", P.At(Step::Done) && P.Count(CueKind::Done) == 1, "done, once");
	P.Run(60.0);
	Report("i_done_once", P.Count(CueKind::Done) == 1, "and it stays done");
}

void TestOutOfOrder()
{
	Play A;
	A.In.bOnShelf = true;       // he has fallen or jumped down there without a word
	A.In.BelowLip = 56.0;
	A.Run(0.1);
	Report("o_straight_down", A.At(Step::Shelf) && A.Count(CueKind::Radio, "M14_Moss_Layers") == 0, "straight on the shelf: the way down is not told afterwards");
	A.In.bPaneOut = A.In.bRigged = true;
	A.In.Bands[0] = 3;
	A.In.Bands[1] = 2;
	A.In.Bands[2] = 3;
	A.In.bBleeds = false;
	A.Run(0.1);
	Report("o_all_at_once", A.At(Step::Free), "everything done already: passed at once");
	Play B;
	B.In.bGoSaid = true;
	DownTo(B, 0.0, 50.0);
	Land(B);
	Break(B);
	B.In.Bands[0] = 3;
	B.In.Bands[1] = 1;
	B.In.Bands[2] = 3;
	B.In.bBleeds = false;
	B.Run(7.0);
	const int Before = B.Count(CueKind::Radio, "M14_Ruiz_Order");
	B.Run(4.0);
	Report("o_wrong_band", Before == 0 && B.Count(CueKind::Radio, "M14_Ruiz_Order") == 1 && B.At(Step::Rig), "Gareth is not red: she asks once, and it goes on");
	Play C;
	C.In.bBusy = true;
	C.Run(10.0);
	Report("o_busy", C.Count(CueKind::Prompt) == 0, "help texts wait while he is busy");
	C.In.bBusy = false;
	C.Run(0.1);
	Report("o_then", C.Count(CueKind::Prompt) == 1, "and come when he is free");
	C.Run(50.0);
	Report("o_reminds", C.Count(CueKind::Prompt) == 2, "once more after a while");
}

void TestGoTo()
{
	bool bAll = true;
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bAll = bAll && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Report("g_names", bAll && StepFromName("nonsense") == Step::Done, "names there and back");
	Play P;
	P.In.bOnShelf = true;
	P.In.ToBus = 3.0;
	P.In.bPaneOut = true;
	for (const Cue& C : P.M.GoTo(Step::Bell)) { P.All.push_back(C); }
	P.Run(3.2);
	Report("g_bell", P.Count(CueKind::Bell) == 1 && P.Count(CueKind::Shift) == 0 && P.Count(CueKind::Talk) == 0, "straight to the bell: nothing of what lies before it is made up for");
}
}  // namespace

int main()
{
	TestWay();
	TestInside();
	TestOutOfOrder();
	TestGoTo();
	std::printf("mission 1.4: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
