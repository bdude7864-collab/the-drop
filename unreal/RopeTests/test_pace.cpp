// THE DROP - tests for what decides when something small happens (World/TDPace).
#include "../Source/TheDrop/World/TDPace.h"

#include <cmath>
#include <cstdio>
#include <initializer_list>
#include <limits>
#include <vector>

using namespace TD::World;

namespace
{
int Passed = 0, Failed = 0;
void Check(bool bOk, const char* What, double Got = 0.0) { bOk ? ++Passed : ++Failed; std::printf("[%s] %s  %.7f\n", bOk ? "PASS" : "FAIL", What, Got); }
bool Near(double A, double B, double By = 1e-6) { return std::fabs(A - B) <= By; }
struct Dice { unsigned long long S; double Draw() { S = S * 48271ull % 2147483647ull; return static_cast<double>(S) / 2147483647.0; } };
PaceKind Kind(double Gap, double Weight, double Calm = 0.0, int Most = 0) { PaceKind K; K.LeastGap = Gap; K.Weight = Weight; K.LeastCalm = Calm; K.Most = Most; return K; }
PacePlan Even() { PacePlan P; P.Spread = 0.0; return P; }      // 20 s, then 12 to 45
int Wait(Pace& P, double Seconds, double Fright = 0.0, bool bBusy = false, double Step = 0.5) { for (double T = 0; T < Seconds - 1e-9; T += Step) { const int K = P.Tick(Step, Fright, bBusy); if (K >= 0) { return K; } } return -1; }
}

int main()
{
	const double NaN = std::numeric_limits<double>::quiet_NaN(), Inf = std::numeric_limits<double>::infinity();
	{	// one kind, all alike
		Pace P; P.Begin(Even(), {Kind(0, 1)}); Check(Near(P.GetToNext(), 20) && P.GetCalm() == 1 && P.GetCount(0) == 0 && P.GetSince(0) == -1, "nothing yet", P.GetToNext());
		Check(Wait(P, 19.5) == -1 && Near(P.GetToNext(), 0.5), "still nothing after 19.5 s", P.GetToNext()); Check(P.Tick(0.5, 0, false) == 0, "after 20 s it happens"); Check(P.GetCount(0) == 1 && P.GetSince(0) == 0 && Near(P.GetToNext(), 12), "the next one in 12 s", P.GetToNext());
		Check(Wait(P, 11.5) == -1 && Near(P.GetSince(0), 11.5), "counted since then", P.GetSince(0)); Check(P.Tick(1.0, 0, false) == 0 && Near(P.GetToNext(), 12), "time that is left over is lost", P.GetToNext());
	}
	{	// frightened: less often, and calm comes back slowly
		Pace P; P.Begin(Even(), {Kind(0, 1)}); P.Tick(0.5, 0.6, false); Check(Near(P.GetCalm(), 0.4), "fright takes the calm at once", P.GetCalm()); P.Tick(1.0, 0, false); Check(Near(P.GetCalm(), 0.45), "it comes back by a twentieth a second", P.GetCalm()); for (int I = 0; I < 11; ++I) { P.Tick(1.0, 0, false); } Check(Near(P.GetCalm(), 1), "until it is all there", P.GetCalm());
		P.Tick(1.0, 0.3, false); P.Tick(1.0, 0.3, false); Check(Near(P.GetCalm(), 0.7), "not beyond what the fright leaves", P.GetCalm());
		Pace Q; Q.Begin(Even(), {Kind(0, 1)}); Check(Wait(Q, 20, 1.0) == 0 && Near(Q.GetToNext(), 45), "as frightened as can be: 45 s", Q.GetToNext()); Pace R; R.Begin(Even(), {Kind(0, 1)}); Wait(R, 20, 0.5); Check(Near(R.GetToNext(), 28.5), "half: between the two", R.GetToNext());
		Pace S; S.Begin(Even(), {Kind(0, 1)}); S.Tick(0.1, 7, false); Check(S.GetCalm() == 0, "more fright than there is"); S.Tick(1, NaN, false); Check(Near(S.GetCalm(), 0.05), "fright that is not a number is none", S.GetCalm()); S.Tick(1, -4, false); Check(Near(S.GetCalm(), 0.1), "less than none is none", S.GetCalm());
	}
	{	// busy
		Pace P; P.Begin(Even(), {Kind(0, 1)}); Check(Wait(P, 60, 0, true) == -1 && Near(P.GetToNext(), 3), "nothing while he is busy", P.GetToNext()); Check(Wait(P, 2.5) == -1 && P.Tick(0.5, 0, false) == 0, "three seconds after it");
		Wait(P, 11, 0, false); Check(Near(P.GetToNext(), 1), "one second left", P.GetToNext()); P.Tick(0.25, 0, true); Check(Near(P.GetToNext(), 3), "busy again: three at least", P.GetToNext()); Pace Q; Q.Begin(Even(), {Kind(0, 1)}); Wait(Q, 5, 0, true); Check(Near(Q.GetToNext(), 15), "far from it the clock goes on", Q.GetToNext());
	}
	{	// the gap of a kind, and nothing to choose from
		Pace P; P.Begin(Even(), {Kind(40, 1)}); Wait(P, 20); Check(Wait(P, 39.5) == -1, "not before its own gap is over", P.GetSince(0)); Check(P.Tick(0.5, 0, false) == 0 && P.GetCount(0) == 2, "but then", P.GetCount(0));
		Pace Q; Q.Begin(Even(), {}); Check(Wait(Q, 100) == -1, "no kinds at all"); Pace R; R.Begin(Even(), {Kind(0, 0)}); Check(Wait(R, 100) == -1 && R.GetToNext() <= 1, "a weight of nothing", R.GetToNext());
		Pace S; S.Begin(Even(), {Kind(0, 1, 0, 2)}); int N = 0; for (int I = 0; I < 400; ++I) { N += S.Tick(1, 0, false) == 0; } Check(N == 2 && S.GetCount(0) == 2, "two at most", N);
		Pace T; T.Begin(Even(), {Kind(0, 1, 0.8)}); Check(Wait(T, 60, 0.5) == -1, "a thing for quiet moments"); const double Calm = T.GetCalm(); double Took = 0; while (T.Tick(0.5, 0, false) < 0 && Took < 60) { Took += 0.5; } Check(Took + 0.5 >= (0.8 - Calm) / 0.05 - 1e-6 && Took <= 8, "comes when he has calmed down", Took);
	}
	{	// chance, in the order that is written down
		const std::vector<PaceKind> Kinds = {Kind(0, 3), Kind(0, 1), Kind(0, 0), Kind(0, 2)}; const double W[4] = {3, 1, 0, 2}; bool bAll = true; int Total = 0;
		for (unsigned Seed : {1u, 9u, 2147483647u, 0u, 4000000000u})
		{
			PacePlan Plan; Plan.Spread = 0.8; Plan.Seed = Seed; Pace P; P.Begin(Plan, Kinds); Dice D{Seed % 2147483647u == 0 ? 1ull : Seed}; double Clock = 20; int Last = -1;
			for (int K = 0; K < 200; ++K)
			{
				int Got = -1; int Ticks = 0; while (Got < 0 && Ticks < 1000) { Got = P.Tick(0.25, 0, false); ++Ticks; }
				double Sum = 0; for (int I = 0; I < 4; ++I) { Sum += W[I] * (I == Last ? 0.5 : 1); } const double U = D.Draw() * Sum; double Up = 0; int Want = -1; for (int I = 0; I < 4 && Want < 0; ++I) { Up += W[I] * (I == Last ? 0.5 : 1); if (W[I] > 0 && Up > U) { Want = I; } }
				bAll = bAll && Got == Want && Ticks == static_cast<int>(std::ceil((Clock - 1e-9) / 0.25)); Clock = std::fmax(12 * (1 + 0.8 * (2 * D.Draw() - 1)), 0.5); bAll = bAll && Near(P.GetToNext(), Clock); Last = Want; ++Total;
			}
		}
		Check(bAll, "a thousand things as the dice say", Total);
	}
	{	// one candidate costs a draw too, no candidate none
		PacePlan Plan; Plan.Spread = 1; Plan.Seed = 5; Pace P; P.Begin(Plan, {Kind(30, 1)}); Dice D{5}; Wait(P, 20); D.Draw(); double Clock = std::fmax(24 * D.Draw(), 0.5); Check(Near(P.GetToNext(), Clock), "two draws for one", P.GetToNext()); while (P.GetCount(0) < 2) { P.Tick(0.5, 0, false); } D.Draw(); Clock = std::fmax(24 * D.Draw(), 0.5); Check(Near(P.GetToNext(), Clock), "none while it had to wait", P.GetToNext());
	}
	{	// the same twice in a row
		PacePlan Plan = Even(); Plan.FirstAfter = 0; Plan.ShortGap = 0.5; Plan.LongGap = 0.5; Pace P; P.Begin(Plan, {Kind(0, 1), Kind(0, 1)}); int Same = 0, All = 0, Last = -1; for (int I = 0; I < 40000; ++I) { const int K = P.Tick(0.5, 0, false); if (K >= 0) { ++All; Same += K == Last; Last = K; } } Check(All == 40000 && Near(static_cast<double>(Same) / All, 1.0 / 3.0, 0.01), "a third of the time instead of half", static_cast<double>(Same) / All);
	}
	{	// things that happen without us
		Pace P; P.Begin(Even(), {Kind(10, 1), Kind(10, 1)}); Wait(P, 18); P.Happened(1); Check(P.GetCount(1) == 1 && P.GetSince(1) == 0 && Near(P.GetToNext(), 12), "the clock starts again", P.GetToNext()); P.Tick(1, 0, false); P.Happened(7); Check(Near(P.GetToNext(), 11) && P.GetCount(7) == 0 && P.GetSince(7) == -1, "a kind that does not exist", P.GetToNext());
		Pace Q; Q.Begin(Even(), {Kind(10, 1)}); Q.Tick(1, 0, false); Q.Happened(0); Check(Near(Q.GetToNext(), 19), "a longer wait stays", Q.GetToNext()); Pace R; R.Begin(Even(), {Kind(0, 1, 0, 1)}); R.Happened(0); Check(Wait(R, 60) == -1, "it counts for the most there may be", R.GetCount(0));
		int Ones = 0; for (unsigned S = 1; S <= 3000; ++S) { PacePlan Plan = Even(); Plan.Seed = S * 7919u; Pace T; T.Begin(Plan, {Kind(0, 1), Kind(0, 1)}); T.Happened(1); Ones += Wait(T, 60) == 1; } Check(Near(Ones / 3000.0, 1.0 / 3.0, 0.04), "it was the last one", Ones / 3000.0);
	}
	{	// strange numbers
		Pace P; P.Begin(Even(), {Kind(0, 1)}); for (double T : {0.0, -1.0, NaN, Inf}) { P.Tick(T, 1, true); } Check(Near(P.GetToNext(), 20) && P.GetCalm() == 1, "a tick without a time changes nothing", P.GetToNext()); P.Tick(500, 0, false); Check(Near(P.GetToNext(), 19), "a second at most", P.GetToNext());
		PacePlan S; S.FirstAfter = NaN; S.ShortGap = Inf; S.LongGap = NaN; S.Spread = NaN; S.Seed = 3; PacePlan D; D.Seed = 3; Pace A, B; A.Begin(S, {Kind(NaN, NaN, NaN)}); B.Begin(D, {PaceKind{}}); bool bSame = true; for (int I = 0; I < 2000; ++I) { bSame = bSame && A.Tick(0.5, 0.2, false) == B.Tick(0.5, 0.2, false) && Near(A.GetToNext(), B.GetToNext()); } Check(bSame && A.GetCount(0) > 5, "what is not a number becomes the default", A.GetCount(0));
		PacePlan L; L.FirstAfter = -3; L.ShortGap = -1; L.LongGap = -9; L.Spread = 0; Pace C; C.Begin(L, {Kind(-5, 1, -2, -4)}); Check(C.GetToNext() == 0 && C.Tick(0.01, 1, false) == 0 && Near(C.GetToNext(), 0.5), "limits: half a second at least", C.GetToNext()); PacePlan M; M.Spread = 50; M.Seed = 8; Dice E{8}; Pace F; F.Begin(M, {Kind(0, 1)}); Wait(F, 20); E.Draw(); Check(Near(F.GetToNext(), std::fmax(24 * E.Draw(), 0.5)), "a spread of 1 at most", F.GetToNext()); Pace G; G.Begin(Even(), {Kind(0, 1, 44)}); Check(Wait(G, 20) == 0, "a calm of 1 at most"); G.Begin(Even(), {Kind(0, 1), Kind(0, 1)}); Check(Near(G.GetToNext(), 20) && G.GetCount(0) == 0 && G.GetSince(0) == -1, "a new beginning forgets everything", G.GetToNext());
	}
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed ? 1 : 0;
}
