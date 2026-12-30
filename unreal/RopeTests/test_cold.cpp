// THE DROP - how cold Eli gets: wet clothes, water, wind, a stove, and what it does to his hands.
#include "../Source/TheDrop/Body/TDCold.h"

#include <cmath>
#include <cstdio>
#include <limits>

using namespace TD::Body;

namespace
{
int Passed = 0;
int Failed = 0;
constexpr double NaN = std::numeric_limits<double>::quiet_NaN();
constexpr double Inf = std::numeric_limits<double>::infinity();

void Report(const char* Name, bool bOk)
{
	std::printf("[%s] %s\n", bOk ? "PASS" : "FAIL", Name);
	(bOk ? Passed : Failed)++;
}
bool Near(double A, double B, double E = 1e-6) { return std::fabs(A - B) <= E; }

ColdPlace Water(double Cm) { ColdPlace P; P.WaterCm = Cm; return P; }
ColdPlace Air(double C, double Wind = 0.0, double Effort = 0.0) { ColdPlace P; P.AirC = C; P.WindKmh = Wind; P.Effort = Effort; return P; }
ColdPlace Stove() { ColdPlace P; P.bStove = true; return P; }
ColdPlace Rain() { ColdPlace P; P.bRain = true; return P; }
Cold At(double Core, double Wet, int Level = 0)
{
	Cold C;
	C.SetTolerance(Level);
	ColdSave S;
	S.CoreC = Core;
	S.Wet = Wet;
	C.Load(S);
	return C;
}

void Beginning()
{
	Cold C;
	ColdStage N = ColdStage::Failing;
	Report("dry and warm at the beginning, nothing to tell", Near(C.GetCore(), 37.0) && Near(C.GetWet(), 0.0) && C.GetStage() == ColdStage::Fine && Near(C.GetShiver(), 0.0)
		&& Near(C.GetShake(), 0.0) && Near(C.GetHandTime(), 1.0) && Near(C.GetRopeSpeed(), 1.0) && C.GetTolerance() == 0 && !C.TakeNews(N) && N == ColdStage::Failing);
	C.Tick(3600.0, Air(9.0));
	Report("dry in cold air for an hour: still fine", Near(C.GetCore(), 37.0) && C.GetStage() == ColdStage::Fine);
}

void Wetness()
{
	Cold C;
	C.Tick(5.0, Water(75.0));
	const bool bHalf = Near(C.GetWet(), 0.25);
	C.Tick(20.0, Water(75.0));
	const bool bStops = Near(C.GetWet(), 0.5);
	C.Tick(10.0, Water(30.0));
	const bool bStays = Near(C.GetWet(), 0.5);
	C.Tick(10.0, Water(400.0));
	Report("water wets what is under it, no more, and never dries it", bHalf && bStops && bStays && Near(C.GetWet(), 1.0));

	Cold R;
	R.Tick(300.0, Rain());
	const bool bRain = Near(R.GetWet(), 0.5);
	R.Tick(600.0, Rain());
	const bool bMost = Near(R.GetWet(), 0.8);
	Cold Soaked = At(37.0, 0.95);
	Soaked.Tick(60.0, Rain());
	Report("rain wets him to 0.8 and does not dry him", bRain && bMost && Near(Soaked.GetWet(), 0.95));

	Cold D = At(37.0, 1.0);
	D.Tick(900.0, Air(20.0));
	const bool bSlow = Near(D.GetWet(), 0.75);
	D.Tick(450.0, Stove());
	const bool bFast = Near(D.GetWet(), 0.25);
	ColdPlace Both = Stove();
	Both.bRain = true;
	D.Tick(30.0, Both);
	Report("he dries in the air, four times as fast by a stove, not in the rain", bSlow && bFast && Near(D.GetWet(), 0.30));
}

void Heat()
{
	Cold C = At(37.0, 1.0);
	C.Tick(300.0, Water(150.0));
	Report("up to the neck in water: 1 degree in five minutes, less what the body makes", Near(C.GetCore(), 37.0 - 300.0 * (2.0 / 600.0 - 2.0 / 6000.0)));

	// wet clothes in air of 9 degrees; W falls while he stands there, one step at a time
	Cold W = At(37.0, 1.0);
	W.Tick(400.0, Air(9.0));
	double Core = 37.0, Wet = 1.0;
	for (int I = 0; I < 1600; ++I)
	{
		Wet -= 0.25 / 3600.0;
		Core += (2.0 / 6000.0 - Wet * 2.0 / 2400.0) * 0.25;
	}
	Report("wet clothes in still air, the drying counted first", Near(W.GetCore(), Core));

	Cold Windy = At(37.0, 1.0), Still = At(37.0, 1.0), Frost = At(37.0, 1.0), Warm = At(36.0, 1.0);
	Windy.Tick(0.25, Air(9.0, 30.0));
	Still.Tick(0.25, Air(9.0));
	Frost.Tick(0.25, Air(-20.0));
	Warm.Tick(0.25, Air(25.0));
	const double Wn = 1.0 - 0.25 / 3600.0, L = Wn * 2.0 / 2400.0, G = 2.0 / 6000.0;
	Report("wind of 30 doubles the loss, frost counts at most double, warm air takes nothing", Near(Windy.GetCore(), 37.0 + (G - 2.0 * L) * 0.25, 1e-9)
		&& Near(Still.GetCore(), 37.0 + (G - L) * 0.25, 1e-9) && Near(Frost.GetCore(), 37.0 + (G - 2.0 * L) * 0.25, 1e-9) && Near(Warm.GetCore(), 36.0 + G * 0.25, 1e-9));

	Cold Moving = At(36.0, 0.0), Fire = At(35.0, 0.0), Both = At(35.0, 1.0);
	Moving.Tick(120.0, Air(9.0, 0.0, 1.0));
	Fire.Tick(100.0, Stove());
	ColdPlace InWater = Stove();
	InWater.WaterCm = 150.0;
	Both.Tick(100.0, InWater);
	Report("moving warms, a stove warms more, but not in the water", Near(Moving.GetCore(), 36.0 + 120.0 * (2.0 / 2400.0 + G)) && Near(Fire.GetCore(), 35.0 + 100.0 * (2.0 / 300.0 + G))
		&& Near(Both.GetCore(), 35.0 + 100.0 * (G - 2.0 / 600.0)));

	Cold Low = At(33.0, 1.0);
	Low.Tick(3000.0, Water(200.0));
	Cold High;
	High.Tick(3000.0, Stove());
	Report("33 to 37 degrees, never outside", Near(Low.GetCore(), 33.0) && Near(High.GetCore(), 37.0));
}

void Steps()
{
	Cold A = At(36.9, 0.4), B = At(36.9, 0.4), C = At(36.9, 0.4);
	ColdPlace P = Air(4.0, 12.0, 0.3);
	A.Tick(600.0, P);
	for (int I = 0; I < 36000; ++I)
	{
		B.Tick(1.0 / 60.0, P);
	}
	for (int I = 0; I < 6000; ++I)
	{
		C.Tick(0.1, P);
	}
	Report("the frame rate makes no difference", Near(A.GetCore(), B.GetCore(), 1e-4) && Near(A.GetCore(), C.GetCore(), 1e-4) && Near(A.GetWet(), B.GetWet(), 1e-3));

	Cold D = At(36.0, 1.0);
	D.Tick(0.2, Water(150.0));
	const bool bWaits = Near(D.GetCore(), 36.0, 1e-12);
	D.Tick(0.05, Water(150.0));
	const bool bOne = Near(D.GetCore(), 36.0 - 0.25 * (2.0 / 600.0 - 2.0 / 6000.0), 1e-9);
	const double Now = D.GetCore();
	D.Tick(0.0, Water(150.0));
	D.Tick(-5.0, Water(150.0));
	D.Tick(NaN, Water(150.0));
	D.Tick(Inf, Water(150.0));
	Report("full quarters of a second only; bad times do nothing", bWaits && bOne && D.GetCore() == Now);

	Cold E = At(37.0, 1.0), F = At(37.0, 1.0);
	E.Tick(1e9, Air(9.0));
	F.Tick(3600.0, Air(9.0));
	Report("more than an hour at once counts as an hour", Near(E.GetWet(), F.GetWet()) && Near(E.GetWet(), 0.0) && Near(E.GetCore(), F.GetCore()));

	Cold G = At(36.0, 1.0), H = At(36.0, 1.0);
	ColdPlace Bad;
	Bad.AirC = NaN;
	Bad.WindKmh = Inf;
	Bad.WaterCm = NaN;
	Bad.Effort = -Inf;
	G.Tick(50.0, Bad);
	H.Tick(50.0, ColdPlace());
	Cold I = At(36.0, 1.0), J = At(36.0, 1.0);
	I.Tick(50.0, Air(-300.0, 9000.0, 7.0));
	J.Tick(50.0, Air(-20.0, 120.0, 1.0));
	Report("bad numbers are the usual ones, wild ones are limited", Near(G.GetCore(), H.GetCore(), 1e-12) && Near(I.GetCore(), J.GetCore(), 1e-12));
}

void Stages()
{
	Report("the stage after a load", At(36.4, 0.0).GetStage() == ColdStage::Fine && At(36.39, 0.0).GetStage() == ColdStage::Shivering && At(35.59, 0.0).GetStage() == ColdStage::Clumsy
		&& At(34.59, 0.0).GetStage() == ColdStage::Failing && At(36.3, 0.0, 2).GetStage() == ColdStage::Fine && At(34.3, 0.0, 4).GetStage() == ColdStage::Clumsy);

	Cold C = At(36.41, 1.0);
	C.Tick(3.0, Water(150.0));
	const bool bStill = C.GetStage() == ColdStage::Fine;
	C.Tick(1.0, Water(150.0));
	const bool bDown = C.GetStage() == ColdStage::Shivering;
	while (C.GetCore() < 36.59)
	{
		C.Tick(0.25, Stove());
	}
	const bool bHolds = C.GetStage() == ColdStage::Shivering;
	while (C.GetCore() < 36.601)
	{
		C.Tick(0.25, Stove());
	}
	Report("worse at once, better only 0.2 above the border", bStill && bDown && bHolds && C.GetStage() == ColdStage::Fine);

	Cold T = At(36.35, 0.0);
	T.SetTolerance(5);
	const bool bNotYet = T.GetStage() == ColdStage::Shivering;
	T.Tick(0.25, Air(9.0));
	const bool bBetter = T.GetStage() == ColdStage::Fine;
	Cold U = At(34.7, 0.0, 5);
	const bool bClumsy = U.GetStage() == ColdStage::Clumsy;
	U.SetTolerance(-3);
	U.Tick(0.25, Air(9.0));
	const bool bSame = U.GetStage() == ColdStage::Clumsy && U.GetTolerance() == 0;
	Cold V = At(34.3, 0.0, 9);
	const bool bFive = V.GetTolerance() == 5 && V.GetStage() == ColdStage::Clumsy;
	V.SetTolerance(0);
	V.Tick(0.25, Air(9.0));
	Report("used to the cold: the borders move, the stage is looked at in the next step", bNotYet && bBetter && bClumsy && bSame && bFive && V.GetStage() == ColdStage::Failing);

	Cold W = At(35.05, 0.0, 0);
	W.SetTolerance(5);                       // now 0.4 warmer for him: clumsy below 35.2
	W.Tick(0.25, Air(9.0));
	const bool bStays = W.GetStage() == ColdStage::Clumsy;
	Cold X = At(34.5, 0.0, 0);
	X.SetTolerance(5);
	X.Tick(0.25, Air(9.0));
	Report("it gets better one stage at a time", bStays && X.GetStage() == ColdStage::Clumsy);
}

void Effects()
{
	Report("how much he shivers", Near(At(36.6, 0.0).GetShiver(), 0.0) && Near(At(36.0, 0.0).GetShiver(), 0.5) && Near(At(35.4, 0.0).GetShiver(), 1.0) && Near(At(34.8, 0.0).GetShiver(), 1.0)
		&& Near(At(34.15, 0.0).GetShiver(), 0.65) && Near(At(33.5, 0.0).GetShiver(), 0.3) && Near(At(33.0, 0.0).GetShiver(), 0.3) && Near(At(35.6, 0.0, 5).GetShiver(), 0.5));
	Report("his hands and the rope", Near(At(36.0, 0.0).GetHandTime(), 1.0) && Near(At(35.0, 0.0).GetHandTime(), 1.75) && Near(At(33.5, 1.0).GetHandTime(), 2.75) && Near(At(36.2, 1.0).GetHandTime(), 1.125)
		&& Near(At(35.6, 0.0).GetRopeSpeed(), 1.0) && Near(At(34.8, 0.0).GetRopeSpeed(), 0.775) && Near(At(33.0, 0.0).GetRopeSpeed(), 0.55) && Near(At(34.4, 0.0, 5).GetRopeSpeed(), 0.775));

	Cold C = At(35.0, 0.0);
	const bool bFull = Near(C.GetShake(), 0.7);
	C.Tick(1.75, Air(9.0));
	const bool bTop = Near(C.GetShake(), 1.0, 1e-3);
	C.Tick(3.5, Air(9.0));
	const bool bLow = Near(C.GetShake(), 0.4, 1e-3);
	C.Tick(1.75 + 7.0 * 200.0, Air(9.0));
	Report("the shivering comes in waves of 7 s, also after a long time", bFull && bTop && bLow && Near(C.GetShake(), 0.7 * C.GetShiver(), 1e-6));

	Cold S = At(36.6, 0.0);
	S.SetTolerance(0);
	ColdSave Freeze;
	Freeze.CoreC = 35.2;
	Cold Slow = At(35.2, 0.0, 5);            // D 35.6: aim 0.8333
	const double Before = Slow.GetShiver();
	Slow.SetTolerance(0);                    // D 35.2: aim 1
	Slow.Tick(0.5, Air(9.0));
	const bool bFollows = Near(Slow.GetShiver(), Before + 0.05);
	Slow.Tick(5.0, Air(9.0));
	Report("it follows by a tenth in a second and does not swing past", bFollows && Near(Before, 1.0 / 1.2) && Near(Slow.GetShiver(), 1.0));
}

void Telling()
{
	ColdStage N = ColdStage::Fine;
	Cold C = At(36.41, 1.0);
	const bool bNone = !C.TakeNews(N);
	C.Tick(10.0, Water(150.0));
	const bool bFirst = C.TakeNews(N) && N == ColdStage::Shivering;
	const bool bOnce = !C.TakeNews(N);
	C.Tick(40.0, Stove());                                    // warm again
	const bool bFine = C.GetStage() == ColdStage::Fine && C.TakeNews(N) && N == ColdStage::Fine;
	while (C.GetStage() == ColdStage::Fine)
	{
		C.Tick(1.0, Water(150.0));
	}
	const bool bAgain = !C.TakeNews(N);                       // shivering was told less than 120 s ago
	Report("a stage is told once, and not again within two minutes", bNone && bFirst && bOnce && bFine && bAgain);

	Cold D = At(35.62, 1.0);
	D.Tick(0.25, Water(150.0));
	const bool bQuiet = !D.TakeNews(N);
	D.Tick(600.0, Water(150.0));                              // through clumsy to failing without anybody asking
	const bool bNewest = D.TakeNews(N) && N == ColdStage::Failing && !D.TakeNews(N);
	Report("only the newest is told", bQuiet && bNewest);

	Cold E = At(36.41, 1.0);
	E.Tick(10.0, Water(150.0));
	const bool bTold = E.TakeNews(N) && N == ColdStage::Shivering;
	while (E.GetStage() != ColdStage::Fine)
	{
		E.Tick(0.25, Stove());
	}
	while (E.GetStage() == ColdStage::Fine)
	{
		E.Tick(0.25, Water(150.0));
	}
	E.Tick(130.0, Air(36.0));                                 // long enough ago, but it is what he said last
	const bool bSame = E.GetStage() == ColdStage::Shivering && !E.TakeNews(N);
	Report("back to what was told last: nothing to tell", bTold && bSame);
}

void Saving()
{
	Cold C = At(35.5, 0.7, 3);
	C.Tick(33.1, Air(2.0, 20.0));
	const ColdSave S = C.Save();
	Cold D;
	D.SetTolerance(3);
	D.Load(S);
	ColdStage N = ColdStage::Fine;
	const bool bSame = D.GetCore() == C.GetCore() && D.GetWet() == C.GetWet() && D.GetStage() == C.GetStage() && !D.TakeNews(N);
	ColdSave Bad;
	Bad.CoreC = NaN;
	Bad.Wet = Inf;
	Cold E = At(34.0, 1.0);
	E.Load(Bad);
	const bool bBad = Near(E.GetCore(), 37.0) && Near(E.GetWet(), 0.0);
	Bad.CoreC = 12.0;
	Bad.Wet = -4.0;
	E.Load(Bad);
	const bool bLimits = Near(E.GetCore(), 33.0) && Near(E.GetWet(), 0.0) && E.GetStage() == ColdStage::Failing;
	E.SetTolerance(4);
	E.Reset();
	Report("save, load, bad saves, reset keeps the tolerance", bSame && bBad && bLimits && E.GetTolerance() == 4 && Near(E.GetCore(), 37.0) && E.GetStage() == ColdStage::Fine && Near(E.GetShiver(), 0.0));

	Cold F = At(36.0, 1.0);
	F.Tick(0.2, Water(150.0));
	F.Load(F.Save());
	F.Tick(0.1, Water(150.0));
	Report("a load forgets the rest of a step", Near(F.GetCore(), 36.0, 1e-12));
}

void Wild()
{
	uint32_t R = 5;
	const auto Next = [&R]() { R = R * 1664525u + 1013904223u; return static_cast<double>(R >> 8) / 16777216.0; };
	bool bOk = true;
	double Sum[2] = {0.0, 0.0};
	for (int Run = 0; Run < 2; ++Run)
	{
		R = 5;
		Cold C;
		for (int I = 0; I < 60000 && bOk; ++I)
		{
			const int What = static_cast<int>(Next() * 20.0);
			ColdStage N = ColdStage::Fine;
			if (What < 15)
			{
				ColdPlace P;
				P.AirC = Next() * 80.0 - 30.0;
				P.WindKmh = Next() < 0.05 ? NaN : Next() * 200.0 - 20.0;
				P.WaterCm = Next() < 0.5 ? 0.0 : Next() * 300.0 - 40.0;
				P.bRain = Next() < 0.4;
				P.bStove = Next() < 0.2;
				P.Effort = Next() * 1.5 - 0.2;
				C.Tick(Next() < 0.02 ? NaN : Next() * 30.0, P);
			}
			else if (What == 15) { C.SetTolerance(static_cast<int>(Next() * 12.0) - 3); }
			else if (What == 16) { ColdSave S; S.CoreC = Next() * 60.0; S.Wet = Next() < 0.1 ? Inf : Next() * 3.0 - 1.0; C.Load(S); }
			else if (What == 17) { if (C.TakeNews(N)) { Sum[Run] += static_cast<double>(N); } }
			else if (What == 18 && Next() < 0.1) { C.Reset(); }
			bOk = C.GetCore() >= 33.0 && C.GetCore() <= 37.0 && C.GetWet() >= 0.0 && C.GetWet() <= 1.0 && C.GetShiver() >= 0.0 && C.GetShiver() <= 1.0 && C.GetShake() >= 0.0
				&& C.GetShake() <= 1.0 && C.GetHandTime() >= 1.0 && C.GetHandTime() <= 2.75 + 1e-9 && C.GetRopeSpeed() >= 0.55 - 1e-9 && C.GetRopeSpeed() <= 1.0;
			Sum[Run] += C.GetCore() + C.GetWet() + C.GetShake() + C.GetHandTime();
		}
	}
	Report("60000 wild calls: inside the limits, and the same twice", bOk && Sum[0] == Sum[1]);
}
}  // namespace

int main()
{
	Beginning();
	Wetness();
	Heat();
	Steps();
	Stages();
	Effects();
	Telling();
	Saving();
	Wild();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
