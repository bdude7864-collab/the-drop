// THE DROP - head lamp tests: run times, the brown-out, red for hiding, fresh cells.
#include "../Source/TheDrop/Gear/TDLamp.h"

#include <cstdio>

using namespace TD::Gear;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

double RunUntilDead(Lamp& L, double Step)
{
	double T = 0.0;
	while (!L.IsDead() && T < 20000.0)
	{
		L.Tick(Step);
		T += Step;
	}
	return T;
}

void TestRunTimes()
{
	Lamp White, Red, Off;
	White.SetMode(LampMode::White);
	Red.SetMode(LampMode::Red);
	const double W = RunUntilDead(White, 0.5);
	const double R = RunUntilDead(Red, 0.5);
	Off.Tick(3600.0);
	char B[160];
	std::snprintf(B, sizeof B, "white %.1f min, red %.1f min, off for an hour: %.0f %% left", W / 60.0, R / 60.0, Off.GetCharge() * 100.0);
	Report("l1 a cell: 15 min on white, 2 h on red, nothing used when off", W > 899.0 && W < 901.0 && R > 7199.0 && R < 7201.0
		&& Off.GetCharge() == 1.0, B);
}

void TestBrownOut()
{
	Lamp L;
	L.SetMode(LampMode::White);
	const double Full = L.Lumens(0.0);
	L.Tick(0.80 * 900.0);   // 20 % left
	const double At20 = L.Strength();
	L.Tick(0.10 * 900.0);   // 10 % left
	const double At10 = L.Strength();
	int Dips = 0;
	for (int I = 0; I < 1000; ++I)
	{
		Dips += L.Lumens(I * 0.01) < 0.5 * L.Spec.WhiteLumens * At10 ? 1 : 0;
	}
	L.Tick(0.099 * 900.0);  // almost empty
	const double Last = L.Strength();
	L.Tick(10.0);
	char B[200];
	std::snprintf(B, sizeof B, "full %.0f lm; strength at 20 %% %.2f, 10 %% %.2f (dips %d/1000), at the end %.2f; dead %d, %.0f lm",
		Full, At20, At10, Dips, Last, L.IsDead(), L.Lumens(5.0));
	Report("l2 below 15 % it browns out and stutters, then dies", Full == 450.0 && At20 == 1.0 && At10 < 0.8 && At10 > 0.6
		&& Dips > 20 && Dips < 600 && Last < 0.3 && L.IsDead() && L.Lumens(5.0) == 0.0, B);
}

void TestModes()
{
	Lamp L;
	const LampMode A = L.Cycle(), Bm = L.Cycle(), C = L.Cycle();
	L.SetMode(LampMode::White);
	const bool bWhiteSeen = L.IsVisibleToGlims();
	L.SetMode(LampMode::Red);
	const bool bRedSeen = L.IsVisibleToGlims();
	const double RedLm = L.Lumens(0.0);
	char B[160];
	std::snprintf(B, sizeof B, "cycle %d %d %d; Glims see white %d, red %d; red %.0f lm", static_cast<int>(A), static_cast<int>(Bm),
		static_cast<int>(C), bWhiteSeen, bRedSeen, RedLm);
	Report("l3 off, white, red, off: only white is seen by Glims", A == LampMode::White && Bm == LampMode::Red && C == LampMode::Off
		&& bWhiteSeen && !bRedSeen && RedLm > 10.0 && RedLm < 50.0, B);
}

void TestFreshCell()
{
	Lamp L;
	L.SetMode(LampMode::White);
	L.Tick(1000.0);
	const bool bDead = L.IsDead();
	L.Tick(-5.0);
	L.Recharge();
	char B[120];
	std::snprintf(B, sizeof B, "dead %d, after a fresh cell %.0f %%, %.0f s left", bDead, L.GetCharge() * 100.0, L.SecondsLeft());
	Report("l4 a fresh cell brings it back", bDead && L.GetCharge() == 1.0 && L.SecondsLeft() == 900.0 && L.Lumens(0.0) == 450.0, B);
}
} // namespace

int main()
{
	TestRunTimes();
	TestBrownOut();
	TestModes();
	TestFreshCell();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
