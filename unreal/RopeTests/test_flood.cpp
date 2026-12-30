// THE DROP - tests for water that comes up in pulses (World/TDFlood).
#include "../Source/TheDrop/World/TDFlood.h"

#include <cmath>
#include <cstdio>
#include <initializer_list>
#include <limits>

using namespace TD::World;

namespace
{
int Passed = 0, Failed = 0;
void Check(bool bOk, const char* What, double Got = 0.0) { bOk ? ++Passed : ++Failed; std::printf("[%s] %s  %.7f\n", bOk ? "PASS" : "FAIL", What, Got); }
bool Near(double A, double B, double By = 1e-6) { return std::fabs(A - B) <= By; }
struct Dice { unsigned long long S; double Draw() { S = S * 48271ull % 2147483647ull; return 2.0 * static_cast<double>(S) / 2147483647.0 - 1.0; } };
FloodPlan Even() { FloodPlan P; P.Spread = 0.0; P.QuietMinutes = 2.0; return P; }      // 120 s of quiet, 40 up, 25, 240 down
}

int main()
{
	{	// one pulse, all alike
		Flood F; F.Begin(Even());
		Check(Near(F.GetToNext(), 120) && F.GetLevel() == 20 && F.GetSpeed() == 0 && F.GetSign() == FloodSign::None && F.GetPulses() == 0, "quiet at first", F.GetToNext());
		F.Tick(29.9); Check(F.GetSign() == FloodSign::None, "90.1 left: nothing yet"); F.Tick(0.1); Check(F.GetSign() == FloodSign::Hush, "90 left: the trickling stops", F.GetToNext());
		F.Tick(54.9); Check(F.GetSign() == FloodSign::Hush, "35.1 left"); F.Tick(0.1 + 1e-9); Check(F.GetSign() == FloodSign::Breath, "35 left: the air moves", F.GetToNext());
		F.Tick(27); Check(F.GetSign() == FloodSign::Roar && Near(F.GetToNext(), 8), "8 left: it roars", F.GetToNext());
		F.Tick(8); Check(F.GetPulses() == 1 && F.GetToNext() == 0 && F.GetLevel() == 20 && F.GetSign() == FloodSign::Roar && F.TakeStart() && !F.TakeStart(), "it begins", F.GetLevel());
		F.Tick(10); Check(Near(F.GetLevel(), 20 + 160 * 0.15625), "a quarter of the rise", F.GetLevel()); Check(Near(F.GetSpeed(), 160 * 6 * 0.25 * 0.75 / 40), "its speed", F.GetSpeed());
		F.Tick(10); Check(Near(F.GetLevel(), 100) && Near(F.GetSpeed(), 6), "half way, at its fastest", F.GetSpeed()); Check(!F.TakeCrest(), "not up yet");
		F.Tick(20); Check(Near(F.GetLevel(), 180) && Near(F.GetSpeed(), 0) && F.TakeCrest() && !F.TakeCrest() && F.GetSign() == FloodSign::None, "it is up", F.GetLevel());
		F.Tick(24.5); Check(Near(F.GetLevel(), 180), "and stands"); F.Tick(0.5); Check(Near(F.GetLevel(), 180) && Near(F.GetSpeed(), -320.0 / 240), "then it falls", F.GetSpeed());
		F.Tick(120); Check(Near(F.GetLevel(), 60) && Near(F.GetSpeed(), -160.0 / 240), "half of the fall", F.GetLevel()); Check(!F.TakeEnd(), "not over yet");
		F.Tick(120); Check(F.GetLevel() == 20 && F.TakeEnd() && !F.TakeEnd() && Near(F.GetToNext(), 120) && F.GetSpeed() == 0, "over, and quiet again", F.GetToNext());
	}
	{	// one long tick and many short ones end at the same place
		FloodPlan P; P.Seed = 77; P.Spread = 0.6; P.QuietMinutes = 3; Flood A, B, C; A.Begin(P); B.Begin(P); C.Begin(P); bool bSame = true; double Most = 0;
		for (int K = 0; K < 12; ++K) { A.Tick(1000); for (int I = 0; I < 1000; ++I) { B.Tick(1); } for (int I = 0; I < 64000; ++I) { C.Tick(1.0 / 64.0); } Most = std::fmax(Most, std::fmax(std::fabs(A.GetLevel() - B.GetLevel()), std::fabs(A.GetLevel() - C.GetLevel()))); bSame = bSame && A.GetPulses() == B.GetPulses() && A.GetPulses() == C.GetPulses() && Near(A.GetToNext(), B.GetToNext(), 1e-5); }
		Check(bSame, "the same number of pulses", A.GetPulses()); Check(Most < 1e-5, "and the same level", Most); int N = 0; while (A.TakeStart()) { ++N; } Check(N == A.GetPulses(), "every beginning is told", N);
		int M = 0; while (A.TakeEnd()) { ++M; } Check(M == N || M == N - 1, "every end too", M);
	}
	{	// sixty ticks a second add up
		Flood F; F.Begin(Even()); int N = 0; while (F.GetPulses() == 0 && N < 10000) { F.Tick(1.0 / 60.0); ++N; } Check(N >= 7200 && N <= 7201, "120 s are 7200 ticks", N);
	}
	{	// chance, drawn in the order it is written down
		for (unsigned Seed : {1u, 5u, 123456789u, 2147483647u, 0u, 4000000000u})
		{
			FloodPlan P; P.Seed = Seed; P.Spread = 0.5; Dice D{Seed % 2147483647u == 0 ? 1ull : Seed}; Flood F; F.Begin(P); bool bOk = true;
			for (int K = 0; K < 4; ++K)
			{
				const double Q = D.Draw(), H = D.Draw(), Long = 1080 * (1 + 0.5 * Q), Top = 20 + 160 * (1 + 0.25 * H); bOk = bOk && Near(F.GetToNext(), Long, 1e-5);
				F.Tick(F.GetToNext()); F.Tick(41); bOk = bOk && Near(F.GetLevel(), Top, 1e-5); F.Tick(24); F.Tick(240);
			}
			Check(bOk, "four pulses as the dice say", Seed);
		}
	}
	{	// at least six seconds, and strange plans
		FloodPlan P; P.QuietMinutes = 0.1; P.Spread = 1; P.Seed = 3; Flood F; F.Begin(P); double Least = 1e9; for (int K = 0; K < 40; ++K) { Least = std::fmin(Least, F.GetToNext()); F.Tick(F.GetToNext() + 305); F.Tick(1e-7); } Check(Least >= 6 - 1e-6, "never less than six seconds of quiet", Least);
		const double NaN = std::numeric_limits<double>::quiet_NaN(), Inf = std::numeric_limits<double>::infinity();
		FloodPlan S; S.BaseCm = NaN; S.PeakCm = Inf; S.QuietMinutes = -Inf; S.RiseSeconds = NaN; S.CrestSeconds = NaN; S.FallSeconds = NaN; S.Spread = NaN; Flood G; G.Begin(S); FloodPlan D; Flood H; H.Begin(D); bool bOk = Near(G.GetToNext(), H.GetToNext()); G.Tick(1300); H.Tick(1300); bOk = bOk && Near(G.GetLevel(), H.GetLevel()); Check(bOk, "what is not a number becomes the default", G.GetLevel());
		FloodPlan L; L.Spread = 0; L.BaseCm = -5; L.PeakCm = -9; L.QuietMinutes = -3; L.RiseSeconds = 0; L.CrestSeconds = -1; L.FallSeconds = 0; Flood K; K.Begin(L); Check(Near(K.GetToNext(), 6) && K.GetLevel() == 0, "limits: six seconds of quiet, no level below 0", K.GetToNext()); K.Tick(6.05); Check(K.GetPulses() == 1 && K.GetLevel() == 0, "a pulse without a height"); K.Tick(0.3); Check(Near(K.GetToNext(), 5.95), "0.1 up, 0.1, 0.1 down", K.GetToNext());
		FloodPlan W; W.Spread = 9; W.Seed = 11; Flood V; V.Begin(W); W.Spread = 1; Flood U; U.Begin(W); Check(Near(U.GetToNext(), V.GetToNext()), "spread is 1 at most", V.GetToNext());
	}
	{	// ticks that are none, and very long ones
		Flood F; F.Begin(Even()); for (double T : {0.0, -5.0, std::numeric_limits<double>::quiet_NaN(), std::numeric_limits<double>::infinity()}) { F.Tick(T); } Check(Near(F.GetToNext(), 120), "a tick without a time does nothing", F.GetToNext());
		Flood A, B; A.Begin(Even()); B.Begin(Even()); A.Tick(1e7); B.Tick(3600); Check(Near(A.GetLevel(), B.GetLevel()) && A.GetPulses() == B.GetPulses() && A.GetPulses() == 9, "an hour at most", A.GetPulses());
	}
	{	// holding
		Flood F; F.Begin(Even()); F.Hold(true); F.Tick(500); Check(Near(F.GetToNext(), 120) && F.GetPulses() == 0, "held: nothing moves", F.GetToNext()); F.Hold(false); F.Tick(20); Check(Near(F.GetToNext(), 100), "let go: on it goes", F.GetToNext());
		F.Tick(10); F.Hold(true); F.Tick(5); Check(Near(F.GetToNext(), 85), "with 90 left nobody holds it any more", F.GetToNext()); F.Tick(85); F.Tick(20); Check(F.GetPulses() == 1 && Near(F.GetLevel(), 100), "a pulse that has begun does not wait", F.GetLevel());
		F.Tick(20 + 25 + 240 + 50); Check(Near(F.GetToNext(), 120) && F.TakeEnd(), "the next quiet waits from its first moment", F.GetToNext()); F.Hold(false); F.Tick(1); Check(Near(F.GetToNext(), 119), "until it is let go", F.GetToNext());
	}
	{	// bringing it
		Flood F; F.Begin(Even()); F.Bring(12); Check(Near(F.GetToNext(), 12) && F.GetSign() == FloodSign::Breath, "in twelve seconds", F.GetToNext()); F.Bring(std::numeric_limits<double>::quiet_NaN()); Check(Near(F.GetToNext(), 12), "not a number: ignored"); F.Tick(12); Check(F.GetPulses() == 1, "it comes"); F.Bring(3); F.Tick(20); Check(Near(F.GetLevel(), 100) && F.GetPulses() == 1, "one that is on cannot be brought", F.GetLevel());
		Flood G; G.Begin(Even()); G.Tick(50); G.Bring(-4); Check(G.GetToNext() == 0 && G.GetPulses() == 0 && G.GetSign() == FloodSign::Roar, "at once: with the next tick"); G.Tick(20); Check(G.GetPulses() == 1 && Near(G.GetLevel(), 100), "which is all rise", G.GetLevel());
		Flood H; H.Begin(Even()); H.Bring(400); Check(Near(H.GetToNext(), 400), "it can be put off as well", H.GetToNext()); H.Tick(100); Check(Near(H.GetToNext(), 300) && H.GetSign() == FloodSign::None, "and counts down from there", H.GetToNext());
		FloodPlan P; P.Seed = 9; P.Spread = 0.8; Flood A, B; A.Begin(P); B.Begin(P); A.Bring(1); A.Tick(1); A.Tick(41); B.Tick(B.GetToNext()); B.Tick(41); Check(Near(A.GetLevel(), B.GetLevel()), "its height stays as it was drawn", A.GetLevel());
		Flood K; K.Begin(Even()); K.Hold(true); K.Bring(30); K.Tick(30); Check(K.GetPulses() == 1, "brought while held: under 90 it comes");
	}
	{	// the speed is the slope of the level
		FloodPlan P; P.Seed = 21; P.Spread = 0.4; Flood F; F.Begin(P); F.Tick(F.GetToNext()); double Most = 0; for (int I = 0; I < 3040; ++I) { Flood A = F, B = F; A.Tick(0.05); B.Tick(0.0501); Most = std::fmax(Most, I > 395 && I < 655 ? 0 : std::fabs((B.GetLevel() - A.GetLevel()) / 0.0001 - A.GetSpeed())); F.Tick(0.1); } Check(Most < 2e-3, "speed against the level itself", Most);
		F.Begin(P); Check(F.GetPulses() == 0 && !F.TakeStart() && !F.TakeCrest() && F.GetLevel() == 20, "a new beginning forgets everything");
	}
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed ? 1 : 0;
}
