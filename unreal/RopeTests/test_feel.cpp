// A hand on the rope: TD::Feel.
#include "Mission/TDFeel.h"

#include <cmath>
#include <cstdio>

using namespace TD::Feel;

static int Passed = 0, Failed = 0;
static void Check(const char* Name, bool bGood, const char* What)
{
	std::printf("[%s] %s  %s\n", bGood ? "PASS" : "FAIL", Name, What);
	(bGood ? Passed : Failed)++;
}

int main()
{
	WayDown W;
	W.Tick(1.0);
	Check("f_waits", W.GetDoes() == Does::Waits && W.GetDown() == 0.0 && W.GetHum() == 0.0, "before he goes there is nothing on it");
	W.Begin();
	double T = 0.0, Fastest = 0.0, FastestLate = 0.0, StillAtKnot = 0.0, Hummed = 0.0, WorstJump = 0.0, Was = 0.0, KnotFor = 0.0;
	int NodsAtRebelay = 0, NodsAtKnot = 0;
	bool bNodding = false, bBack = false, bHumWhileStill = false;
	while (!W.IsDown() && T < 1000.0)
	{
		W.Tick(1.0 / 60.0);
		T += 1.0 / 60.0;
		const bool bNow = W.GetNod() > 0.5;
		if (bNow && !bNodding) { (W.IsAtKnot() ? NodsAtKnot : NodsAtRebelay)++; }
		bNodding = bNow;
		if (W.IsAtKnot()) { StillAtKnot = std::fmax(StillAtKnot, W.GetStill()); KnotFor += 1.0 / 60.0; }
		(W.IsPastKnot() ? FastestLate : Fastest) = std::fmax(W.IsPastKnot() ? FastestLate : Fastest, W.GetSpeed());
		Hummed += W.GetHum() > 0.2 ? 1.0 / 60.0 : 0.0;
		bHumWhileStill |= W.GetDoes() != Does::Slides && W.GetHum() > 0.0;
		WorstJump = std::fmax(WorstJump, std::fabs(W.GetDown() - Was));
		bBack |= W.GetDown() < Was - 1e-9;
		Was = W.GetDown();
	}
	Check("f_all_the_way", W.IsDown() && std::fabs(W.GetDown() - FloorAt) < 1e-6 && W.GetDoes() == Does::Off, "a hundred and forty metres, and then no weight on it");
	Check("f_how_long", T > 150.0 && T < 210.0, "about three minutes");
	Check("f_never_back", !bBack && WorstJump < 0.06, "always down, never a jump");
	Check("f_hum", Hummed > 90.0 && !bHumWhileStill, "it hums while he slides and only then");
	Check("f_rebelay", NodsAtRebelay == 2, "two nods at the rebelay: up into the loop, and up again");
	Check("f_knot", NodsAtKnot == 4 && KnotFor > 45.0, "four at the knot, and most of a minute there");
	Check("f_dead", StillAtKnot > 25.0 && StillAtKnot < 28.0, "for half of that nothing at all");
	Check("f_too_fast", FastestLate > 1.6 * Fastest && FastestLate < 2.6, "the last part nearly twice as fast as the first");
	W.Begin();
	W.SkipTo(KnotAt - 0.6);
	Check("f_skip", W.IsAtKnot() && !W.IsPastKnot() && W.GetSpeed() == 0.0, "as if he were at the knot already");
	W.Tick(-1.0); W.Tick(std::nan(""));
	Check("f_rubbish", W.IsAtKnot() && std::isfinite(W.GetDown()), "senseless times do nothing");
	std::printf("feel: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
