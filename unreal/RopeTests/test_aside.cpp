// THE DROP - tests for TDAside: whoever goes along steps out of his way.
#include "../Source/TheDrop/Mission/TDAside.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

using namespace TD::Mission;

static int Passed = 0, Failed = 0;
static void Check(bool bOk, const char* What)
{
	std::printf("%s %s\n", bOk ? "[PASS]" : "[FAIL]", What);
	(bOk ? Passed : Failed)++;
}

struct Walked { double Closest = 1.0e9, Fastest = 0.0, Farthest = 0.0, Last = 0.0, SideY = 0.0; };

// he walks along x from -300 past her at the origin; Shift: how far beside her his way goes; walls at y = Up and y = -Down (room for her middle)
static Walked Walk(double Speed, double Shift, double Up, double Down, double StopsAt = 1.0e9, double Rest = 2.5)
{
	Aside A;
	A.Begin(AsidePlan());
	const double Dt = 1.0 / 60.0;
	Walked W;
	double X = -300.0;
	const auto Room = [&](double, double DirY, double Far) { return std::fabs(DirY) < 0.5 ? Far : (std::min)(Far, DirY > 0.0 ? Up : Down); };
	double After = 0.0;
	while (After < Rest)
	{
		const bool bGoes = X < (std::min)(StopsAt, 300.0);
		if (bGoes) { X += Speed * Dt; } else { After += Dt; }
		const double WasX = A.GetX(), WasY = A.GetY();
		A.Tick(Dt, {0.0, 0.0, X, Shift, bGoes ? Speed : 0.0, 0.0}, Room);
		W.Fastest = (std::max)(W.Fastest, std::hypot(A.GetX() - WasX, A.GetY() - WasY) / Dt);
		W.Closest = (std::min)(W.Closest, std::hypot(A.GetX() - X, A.GetY() - Shift));
		if (std::fabs(A.GetY()) > std::fabs(W.SideY)) { W.SideY = A.GetY(); }
		W.Farthest = (std::max)(W.Farthest, std::hypot(A.GetX(), A.GetY()));
	}
	W.Last = std::hypot(A.GetX(), A.GetY());
	return W;
}

int main()
{
	const double Free = 1000.0;
	{
		Aside A;
		A.Begin(AsidePlan());
		for (int I = 0; I < 120; ++I) { A.Tick(1.0 / 60.0, {0.0, 0.0, 90.0, 0.0, 0.0, 0.0}, nullptr); }
		Check(A.GetX() == 0.0 && A.GetY() == 0.0 && !A.IsAside(), "he stands beside them: they stay where they are");
		A.Tick(0.0, {0.0, 0.0, -90.0, 0.0, 300.0, 0.0}, nullptr);
		Check(!A.IsAside(), "no time, nothing happens");
	}
	const Walked Slow = Walk(150.0, 0.0, Free, Free), Fast = Walk(320.0, 0.0, Free, Free), Runs = Walk(560.0, 0.0, Free, Free);
	Check(Slow.Closest > 62.0, "a slow walk straight at them: he gets past without touching");
	Check(Fast.Closest > 58.0, "a brisk walk: past them");
	Check(Runs.Closest > 50.0, "at a run: they jump aside");
	Check(Slow.Last < 0.5 && Fast.Last < 0.5 && Runs.Last < 0.5, "and are back in their place afterwards");
	Check(Runs.Fastest < 211.0, "nobody is thrown across the street");
	Check(Walk(320.0, 90.0, Free, Free).Farthest == 0.0, "his way goes past them anyway: no step");
	Check(Walk(320.0, 25.0, Free, Free).SideY < -20.0, "his way goes to one side of them: they go to the other");
	Check(Walk(320.0, -25.0, Free, Free).SideY > 20.0, "and the other way round");
	Check(Walk(320.0, 25.0, Free, 8.0).SideY > 60.0, "a wall behind them: over to the other side");
	{
		const Walked Tight = Walk(320.0, 0.0, 13.0, 13.0);
		Check(Tight.Farthest < 13.01, "in a doorway they press against the frame and no further");
		Check(Tight.Last < 0.5, "and come away from it again");
	}
	{
		const Walked Stops = Walk(320.0, 0.0, Free, Free, 0.0, 4.0);
		Check(Stops.Last > 60.0, "he stops where they stood: they do not come back into him");
	}
	{
		Aside A;
		A.Begin(AsidePlan());
		double Angle = 0.0;
		int Turns = 0, Was = 0;
		for (int I = 0; I < 90; ++I)
		{
			Angle = 0.25 * std::sin(I * 0.7);
			A.Tick(1.0 / 60.0, {0.0, 0.0, -150.0 + I * 1.5, 0.0, 200.0 * std::cos(Angle), 200.0 * std::sin(Angle)}, nullptr);
			const int Side = A.GetY() > 1.0 ? 1 : A.GetY() < -1.0 ? -1 : 0;
			if (Side != 0 && Was != 0 && Side != Was) { ++Turns; }
			if (Side != 0) { Was = Side; }
		}
		Check(Turns == 0, "he sways: they do not dance to and fro");
	}
	{
		Aside A;
		A.Begin(AsidePlan());
		for (int I = 0; I < 60; ++I) { A.Tick(1.0 / 60.0, {0.0, 0.0, 60.0 + I * 5.0, 0.0, 300.0, 0.0}, nullptr); }
		Check(A.GetX() == 0.0 && A.GetY() == 0.0, "he walks away from them: no step");
	}
	{
		// aside, and then he goes on past a desk: the place beside the trail is not free any more
		Aside A;
		A.Begin(AsidePlan());
		double Way = 1000.0;
		const auto Room = [&](double, double, double Far) { return (std::min)(Far, Way); };
		for (int I = 0; I < 30; ++I) { A.Tick(1.0 / 60.0, {0.0, 0.0, -120.0 + I * 5.0, 0.0, 300.0, 0.0}, Room); }
		const double Was = std::hypot(A.GetX(), A.GetY());
		Way = 5.0;
		A.Tick(1.0 / 60.0, {0.0, 0.0, 30.0, 0.0, 0.0, 0.0}, Room);
		Check(Was > 50.0 && std::hypot(A.GetX(), A.GetY()) < 5.01, "there is a desk now where they would step: they do not stand on it");
	}
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
