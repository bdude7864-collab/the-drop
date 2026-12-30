// THE DROP - mission 2.8's small rules: two slings along a wall, a line that comes down, a place for a notebook.
// g++ test_notes.cpp ../Source/TheDrop/Rope/TDTraverse.cpp ../Source/TheDrop/Mission/TDFallingLine.cpp ../Source/TheDrop/Mission/TDHiding.cpp
#include "../Source/TheDrop/Mission/TDFallingLine.h"
#include "../Source/TheDrop/Mission/TDHiding.h"
#include "../Source/TheDrop/Rope/TDTraverse.h"

#include <cmath>
#include <cstdio>
#include <vector>

using namespace TD::Rope;
using namespace TD::Mission;

static int Passed = 0, Failed = 0;
static void Check(bool bOk, const char* What)
{
	std::printf("[%s] %s\n", bOk ? "PASS" : "FAIL", What);
	(bOk ? Passed : Failed)++;
}

static Traverse Wall()
{
	std::vector<double> Bolts;
	for (int I = 0; I < 9; ++I) { Bolts.push_back(0.3 + 1.5 * I); }
	return Traverse(Bolts, {{3.2, 4.4}, {8.0, 9.4}}, 13.0);
}

struct Walk { bool bOver = false; double Seconds = 0.0; int Held = 0, Gone = 0, LeastOn = 2; };

static Walk Along(bool bBoth, double Pace)
{
	Traverse T = Wall();
	Walk W;
	const double Dt = 1.0 / 60.0;
	for (; W.Seconds < 300.0 && !T.IsOver(); W.Seconds += Dt)
	{
		const Foot F = T.Tick(Dt, Pace);
		W.Held += F == Foot::Held ? 1 : 0;
		W.Gone += F == Foot::Gone ? 1 : 0;
		W.LeastOn = std::min(W.LeastOn, T.GetOn());
		if (!T.IsMoving() && T.GetAt() > T.GetReach(true) - 0.02) { T.Move(bBoth); }
	}
	W.bOver = T.IsOver();
	return W;
}

int main()
{
	{
		Traverse T = Wall();
		Check(T.GetOn() == 2, "he begins with both slings on the first bolt");
		for (int I = 0; I < 600; ++I) { T.Tick(1.0 / 60.0, 1.0); }
		Check(std::fabs(T.GetAt() - 1.0) < 0.01, "and gets no farther than the short one lets him");
		Check(T.GetNext() == 1, "from there his hand reaches the next bolt");
		Check(T.Move(false) && T.GetOn() == 1 && !T.Move(false), "one at a time: the other one stays on");
		for (int I = 0; I < 60; ++I) { T.Tick(1.0 / 60.0, 1.0); }
		Check(T.GetOn() == 2 && T.GetAt() < 1.01, "the first alone does not let him on yet");
		Check(T.GetNext() == 1 && T.Move(false), "the second follows it to the same bolt");
		for (int I = 0; I < 200; ++I) { T.Tick(1.0 / 60.0, 1.0); }
		Check(T.GetAt() > 2.4 && T.GetPast() == 2, "then he goes on");
		for (int I = 0; I < 400; ++I) { T.Tick(1.0 / 60.0, -1.0); }
		Check(std::fabs(T.GetAt() - 1.1) < 0.02, "backwards they hold him just as well");
	}
	const Walk Good = Along(false, 0.7), Quick = Along(true, 0.7), Slow = Along(false, 0.4);
	std::printf("       one by one %.0f s, held %d | both at once %.0f s, gone %d | slowly %.0f s\n", Good.Seconds, Good.Held, Quick.Seconds, Quick.Gone, Slow.Seconds);
	Check(Good.bOver && Good.LeastOn == 1 && Good.Gone == 0, "one by one to the other end, never without one");
	Check(Good.Held >= 1, "he slips on the slimy places, and hangs");
	Check(Slow.bOver && Slow.Held == 0, "slowly nobody slips");
	Check(Quick.Seconds < Good.Seconds - 4.0 && Quick.LeastOn == 0, "both at once is quicker");
	{
		Traverse T = Wall();
		// with care onto the slimy place, and there both slings off at once and on with it
		bool bGone = false;
		for (int I = 0; I < 6000 && T.GetAt() < 3.88; ++I)
		{
			T.Tick(1.0 / 60.0, 0.4);
			if (!T.IsMoving() && T.GetAt() > T.GetReach(true) - 0.02) { T.Move(false); }
		}
		for (int I = 0; I < 120 && T.IsMoving(); ++I) { T.Tick(1.0 / 60.0, 0.0); }
		Check(T.GetAt() > 3.8 && T.Move(true) && T.GetOn() == 0, "both off, in the wrong place");
		for (int I = 0; I < 60 && !bGone; ++I) { bGone = T.Tick(1.0 / 60.0, 0.8) == Foot::Gone; }
		Check(bGone, "but not every time");
		T.Begin();
		Check(T.GetAt() <= 0.0 && T.GetOn() == 2 && !T.IsMoving(), "again from the beginning");
	}
	{
		Traverse T({}, {}, 5.0);
		for (int I = 0; I < 600; ++I) { T.Tick(1.0 / 60.0, 1.0); }
		Check(T.IsOver() && T.GetNext() == -1 && !T.Move(false) && !T.Move(true), "a wall without bolts: nothing to hold him, nothing to do");
	}

	// the line
	Check(std::fabs(FallenAfter(1.0) - 4.9) < 0.1, "in the first second it falls as everything does");
	const double T90 = FallTakes(90.0);
	std::printf("       ninety metres in %.2f s, %.0f km/h\n", T90, 3.6 * (FallenAfter(T90) - FallenAfter(T90 - 0.01)) / 0.01);
	Check(T90 > 4.4 && T90 < 5.2, "ninety metres take a little less than five");
	Check(std::fabs(FallenAfter(T90) - 90.0) < 0.01, "there and back the same");
	Check(FallTakes(0.0) <= 0.0 && FallenAfter(-1.0) <= 0.0, "nothing falls before it is cut");
	Check(BlowAt(0.5, false) == Blow::Struck && BlowAt(4.0, false) == Blow::Grazed && BlowAt(6.0, false) == Blow::None, "at its foot, beside it, away from it");
	Check(BlowAt(2.5, true) == Blow::None && BlowAt(1.0, true) == Blow::Struck, "a doorway is enough, but not a shelter right under it");

	// the notebook
	Check(BecomesOf(Hidden::Nowhere) == Original::Taken && BecomesOf(Hidden::Helmet) == Original::Taken && BecomesOf(Hidden::Case) == Original::Taken, "jacket, helmet, case: they look there");
	Check(BecomesOf(Hidden::Sock) == Original::Kept, "into a wet sock nobody puts his hand");
	Check(BecomesOf(Hidden::Crack) == Original::Below, "in the wall it is safe, and out of reach");

	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
