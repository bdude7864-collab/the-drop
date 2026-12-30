// A man on a long rope: TD::Yoyo.
#include "Mission/TDYoyo.h"

#include <cmath>
#include <cstdio>
#include <initializer_list>
#include <limits>

using namespace TD::Yoyo;

static int Passed = 0, Failed = 0;
static void Check(const char* Name, bool bGood, const char* What)
{
	std::printf("[%s] %s  %s\n", bGood ? "PASS" : "FAIL", Name, What);
	(bGood ? Passed : Failed)++;
}

static void Run(Load& L, double S) { for (double T = 0.0; T < S; T += 1.0 / 60.0) { L.Tick(1.0 / 60.0); } }

// so many strokes of so much, one every so many seconds
static double Strokes(Load& L, int N, double Each, double Every)
{
	double Most = 0.0;
	for (int I = 0; I < N; ++I)
	{
		L.TakeIn(Each);
		for (double T = 0.0; T < Every; T += 1.0 / 120.0) { L.Tick(1.0 / 120.0); Most = std::fmax(Most, L.GetBounce()); }
	}
	return Most;
}

int main()
{
	{
		Load L;
		L.Begin(Setup());
		Check("y_floor", L.GetUp() == 0.0 && !L.IsOff() && L.GetPull() == 0.0, "he stands on the floor and nothing pulls");
		Check("y_to_lift", std::fabs(L.GetToLift() - 5.49) < 0.05, "five and a half metres have to come in first");
		for (int I = 0; I < 20; ++I) { L.TakeIn(0.25); Run(L, 1.5); }
		Check("y_still_sat", !L.IsOff() && std::fabs(L.GetTaken() - 5.0) < 1e-6 && L.GetPull() > 0.8 * 104.0 * 9.81, "after five metres he is still sat there, and the rope is like a bar");
		for (int I = 0; I < 4; ++I) { L.TakeIn(0.25); Run(L, 1.5); }
		Check("y_off", L.IsOff() && L.GetTaken() < 6.01, "before six he is off");
		Run(L, 60.0);
		Check("y_rest", L.GetBounce() < 0.02 && std::fabs(L.GetPull() - 104.0 * 9.81) < 12.0, "left alone he comes to rest, and the rope carries his weight");
		Check("y_period_deep", std::fabs(L.GetPeriod() - 4.6) < 0.12, "down there one bounce takes four and a half seconds");
		Check("y_stretch", std::fabs(L.GetStretch() - 5.26) < 0.06, "the rope is five metres and a quarter longer than it is");
	}
	{
		Load L;
		Setup S;
		S.Rope = 56.0;
		L.Begin(S);
		L.TakeIn(3.0);
		Run(L, 60.0);
		Check("y_period_half", std::fabs(L.GetPeriod() - 2.9) < 0.1, "halfway it is three seconds");
		S.Rope = 14.0;
		L.Begin(S);
		L.TakeIn(1.0);
		Run(L, 60.0);
		Check("y_period_top", std::fabs(L.GetPeriod() - 1.43) < 0.06, "near the top one and a half");
	}
	{
		// the same strokes, in time with him and out of time
		Setup S;
		S.Rope = 60.0;
		Load In, Out;
		In.Begin(S); Out.Begin(S);
		for (Load* L : {&In, &Out}) { L->TakeIn(4.0); Run(*L, 90.0); }
		const double P = In.GetPeriod(), A = Strokes(In, 12, 0.22, P), B = Strokes(Out, 12, 0.22, 1.5 * P);
		Check("y_in_time", A > 0.55 && In.GetTaken() > 6.0, "always at the same place of his bounce: it grows");
		Check("y_out_of_time", B < 0.30, "at every other place it takes away what the last one gave");
		Check("y_feels", In.GetFeels() != Feels::Calm && Out.GetFeels() == Feels::Calm, "he says so in the one case and not in the other");
		const double Was = In.GetBounce();
		Run(In, 4.0 * P);
		Check("y_dies_away", In.GetBounce() < 0.35 * Was, "four bounces with nobody pulling, and two thirds of it are gone");
	}
	{
		Load L;
		Setup S;
		S.Rope = 30.0;
		L.Begin(S);
		L.TakeIn(10.0);
		Run(L, 80.0);
		const double Up = L.GetUp();
		L.TakeIn(-2.0);
		Run(L, 40.0);
		Check("y_let_down", std::fabs(Up - L.GetUp() - 2.08) < 0.08, "two metres out: two metres down, and a hand more because the rope is longer");
		L.TakeIn(-50.0);
		Run(L, 60.0);
		Check("y_back_on_the_floor", !L.IsOff() && L.GetTaken() == 0.0 && L.GetPull() == 0.0, "all of it out: he stands again");
		L.TakeIn(500.0);
		Run(L, 60.0);
		Check("y_ends_at_the_pulley", L.GetRope() == 1.0 && L.GetTaken() <= 29.0 + 1e-9, "it ends at the pulley");
	}
	{
		Load L;
		Setup S;
		S.Kg = -5.0; S.Rope = 0.0; S.EA = 1.0; S.Damping = 9.0;
		L.Begin(S);
		L.TakeIn(std::numeric_limits<double>::quiet_NaN());
		L.Tick(std::numeric_limits<double>::infinity());
		L.TakeIn(1.0);
		Run(L, 10.0);
		Check("y_rubbish", std::isfinite(L.GetUp()) && std::isfinite(L.GetPull()) && L.GetUp() >= 0.0, "senseless numbers do not break it");
		Load A, B;
		A.Begin(Setup()); B.Begin(Setup());
		A.TakeIn(7.0); B.TakeIn(7.0);
		for (int I = 0; I < 600; ++I) { A.Tick(1.0 / 30.0); }
		for (int I = 0; I < 2400; ++I) { B.Tick(1.0 / 120.0); }
		Check("y_same_at_any_rate", std::fabs(A.GetUp() - B.GetUp()) < 0.01, "thirty or a hundred and twenty pictures a second: the same");
	}
	std::printf("yoyo: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
