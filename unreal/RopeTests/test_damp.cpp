// THE DROP - tests for TDDamp (blackdamp in a dip) and TDLungs (breath, held and lost).
#include "../Source/TheDrop/Body/TDLungs.h"
#include "../Source/TheDrop/World/TDDamp.h"

#include <cmath>
#include <cstdio>

using namespace TD::World;
using namespace TD::Body;

static int Passed = 0, Failed = 0;
static void Check(bool bOk, const char* What)
{
	std::printf("%s %s\n", bOk ? "[PASS]" : "[FAIL]", What);
	(bOk ? Passed : Failed)++;
}

// the drift of mission 2.5, over its deepest point
static DampPlan Drift()
{
	DampPlan P;
	P.Floor = {{0.0, 2.6}, {6.0, 2.6}, {16.0, 1.5}, {24.0, 0.0}, {29.0, 0.0}, {37.0, 1.3}, {46.0, 1.6}};
	P.Level = 1.2;
	return P;
}

static double Until(Lungs& L, const LungsNow& Now, double Longest = 900.0)
{
	const double Dt = 1.0 / 60.0;
	for (double T = 0.0; T < Longest; T += Dt) { L.Tick(Dt, Now); if (L.TakeDown()) { return T; } }
	return Longest;
}

int main()
{
	Damp D;
	D.Begin(Drift());
	Check(std::fabs(D.GetLevel() - 1.2) < 1.0e-6, "it stands as high as planned");
	Check(std::fabs(D.FloorAt(20.0) - 0.75) < 1.0e-9 && D.FloorAt(-5.0) == 2.6 && D.FloorAt(99.0) == 1.6, "the floor between two places, and beyond the ends");
	Check(D.ShareAt(0.7) > 0.84, "on one's knees at the bottom: nothing but blackdamp");
	Check(D.ShareAt(1.65) < 0.02, "a man standing at the bottom breathes good air");
	const double Chest = Damp::Oxygen(D.ShareAt(1.3));
	Check(Chest > 13.0 && Chest < 19.5, "the meter on his chest cries out all the same");
	Check(Damp::Oxygen(0.012) > 20.5 && Damp::Oxygen(0.86) < 3.5, "oxygen in the drift and in the dip");
	Check(Damp::CarbonDioxide(0.86) > 11.0 && Damp::CarbonDioxide(0.0) < 0.05, "carbon dioxide");
	Check(!Damp::Burns(D.ShareAt(1.0)) && Damp::Burns(D.ShareAt(1.45)), "a candle under it goes out, one over it burns");
	const double Before = D.Volume(1.2);
	Check(Before > 15.0 && Before < 30.0, "about twenty cubic metres of it");
	Check(D.Volume(0.0) == 0.0 && D.Volume(2.0) > Before, "volume grows with the level");
	for (int I = 0; I < 60 * 60; ++I) { D.Tick(1.0 / 60.0, 0.0, false, 0.0); }
	Check(std::fabs(D.GetLevel() - 1.2) < 1.0e-3, "left alone it stays where it is");
	{
		Damp F;
		F.Begin(Drift());
		for (int I = 0; I < 30 * 60; ++I) { F.Tick(1.0 / 60.0, 0.33, false, 0.0); }
		Check(std::fabs(F.GetLevel() - 1.2) < 1.0e-3 && Damp::Oxygen(F.ShareAt(1.65)) < 18.0, "a fan without a way out: it comes up to his face");
		for (int I = 0; I < 120 * 60; ++I) { F.Tick(1.0 / 60.0, 0.0, false, 0.0); }
		Check(Damp::Oxygen(F.ShareAt(1.75)) > 20.0, "it takes two minutes to settle again");
	}
	{
		Damp F;
		F.Begin(Drift());
		double Knee = 0.0, Low = 0.0;
		const double Dt = 1.0 / 30.0;
		for (double T = 0.0; T < 600.0; T += Dt)
		{
			F.Tick(Dt, 0.33, true, 0.0);
			if (Knee == 0.0 && Damp::Burns(F.ShareAt(0.9))) { Knee = T; }
			if (Low == 0.0 && Damp::Burns(F.ShareAt(0.35))) { Low = T; }
		}
		Check(Knee > 12.0 && Knee < 70.0, "with a way out: half a minute, and the upper candle burns");
		Check(Low > 50.0 && Low < 160.0, "the lowest candle after one to two and a half minutes");
		std::printf("       upper candle after %.0f s, lowest after %.0f s, level then %.2f m\n", Knee, Low, F.GetLevel());
		F.SetLeak(0.05);
		for (double T = 0.0; T < 600.0; T += Dt) { F.Tick(Dt, 0.0, false, 0.0); }
		Check(F.GetLevel() > 1.0, "the barometer falls: ten minutes, and it is back");
		F.SetLeak(5.0);
		DampPlan P = Drift();
		P.Spill = 1.4;
		P.Leak = 5.0;
		F.Begin(P);
		for (int I = 0; I < 600; ++I) { F.Tick(0.1, 0.0, false, 0.0); }
		Check(F.GetLevel() < 1.41, "over the rim it runs off");
	}
	{
		Lungs L;
		L.Begin(LungsPlan());
		const double Knees = Until(L, {0.86, 0.0, 0.0, false});
		Check(Knees > 12.0 && Knees < 30.0, "on one's knees in it: gone in under half a minute");
		std::printf("       down after %.0f s\n", Knees);
		L.Begin(LungsPlan());
		Check(Until(L, {0.3, 0.0, 0.0, false}) > 240.0, "a third of it: minutes");
		L.Begin(LungsPlan());
		Check(Until(L, {0.012, 1.0, 1.0, false}) >= 899.0 && L.GetDose() == 0.0, "the air of the drift does nothing to him");
	}
	{
		// he drags: how long on one breath, and what if he does not let go
		Lungs L;
		L.Begin(LungsPlan());
		const double Dt = 1.0 / 60.0;
		double One = 0.0;
		while (!L.TakeGasp() && One < 100.0) { L.Tick(Dt, {0.86, 1.0, 0.6, true}); One += Dt; }
		Check(One > 12.0 && One < 17.0, "dragging somebody, one breath lasts about fifteen seconds");
		Check(L.GetDose() > 0.2 && L.GetDose() < 0.5, "a gasp of it costs him, but he is still there");
		const double Then = Until(L, {0.86, 1.0, 0.6, true});
		Check(Then < 22.0, "if he goes on he goes down");
	}
	{
		Lungs L;
		L.Begin(LungsPlan());
		const double Dt = 1.0 / 60.0;
		for (double T = 0.0; T < 11.0; T += Dt) { L.Tick(Dt, {0.86, 1.0, 0.6, true}); }
		Check(L.GetDose() == 0.0 && L.GetBreath() < 0.3 && L.GetDim() > 0.05, "he lets go in time: nothing of it in him, but the picture closes in");
		for (double T = 0.0; T < 6.5; T += Dt) { L.Tick(Dt, {0.012, 0.0, 0.6, false}); }
		Check(L.GetBreath() > 0.99, "six seconds upright and he can do it again");
		Check(!L.TakeGasp(), "without a gasp");
	}
	{
		Lungs L;
		L.Begin(LungsPlan());
		const double Dt = 1.0 / 60.0;
		for (double T = 0.0; T < 60.0; T += Dt) { L.Tick(Dt, {0.012, 0.0, 0.0, true}); }
		Check(L.GetBreath() < 1.0, "holding it for a minute in good air: he has had to breathe");
		Check(L.GetDose() == 0.0, "and that does him no harm");
		L.Give(0.8);
		L.Tick(Dt, {0.012, 0.0, 0.0, false});
		Check(L.GetPace() < 0.7 && L.GetDim() > 0.6 && L.GetRate() > 28.0, "somebody who has been in it: slow, dim, quick breath");
		for (double T = 0.0; T < 40.0; T += Dt) { L.Tick(Dt, {0.012, 0.0, 0.0, false}); }
		Check(L.GetDose() == 0.0 && L.GetPace() == 1.0, "good air, and it goes");
	}
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
