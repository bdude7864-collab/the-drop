// THE DROP - tests for what notices that he gets nowhere (Mission/TDNudge).
#include "../Source/TheDrop/Mission/TDNudge.h"

#include <cmath>
#include <cstdio>
#include <initializer_list>
#include <limits>

using namespace TD::Mission;

namespace
{
int Passed = 0, Failed = 0;
void Check(bool bOk, const char* What, double Got = 0.0) { bOk ? ++Passed : ++Failed; std::printf("[%s] %s  %.7f\n", bOk ? "PASS" : "FAIL", What, Got); }
bool Near(double A, double B, double By = 1e-6) { return std::fabs(A - B) <= By; }
struct Said { int Level; double After; };
Said Wait(Nudge& N, double Most, double Goal = -1.0, double Speed = 0.0, bool bBusy = false, double Step = 0.5) { for (double T = Step; T <= Most + 1e-9; T += Step) { const int L = N.Tick(Step, Goal, Speed, bBusy); if (L != 0) { return {L, T}; } } return {0, Most}; }
}

int main()
{
	const double NaN = std::numeric_limits<double>::quiet_NaN(), Inf = std::numeric_limits<double>::infinity();
	{	// standing about
		Nudge N; N.Begin(NudgePlan()); Check(N.GetWaiting() == 0 && N.GetLevel() == 0 && N.GetNearest() == -1, "nothing yet"); N.Step(4); Said S = Wait(N, 200); Check(S.Level == 1 && Near(S.After, 75), "the first word after 75 s", S.After); Check(N.GetLevel() == 1 && N.GetWaiting() == 0, "and it starts again", N.GetWaiting());
		S = Wait(N, 200); Check(S.Level == 2 && Near(S.After, 60), "a clearer one after 60 more", S.After); S = Wait(N, 200); Check(S.Level == 3 && Near(S.After, 60), "the clearest", S.After); S = Wait(N, 500); Check(S.Level == 0 && N.GetLevel() == 3 && Near(N.GetWaiting(), 500, 1e-5), "then no more", N.GetWaiting());
	}
	{	// steps
		Nudge N; N.Begin(NudgePlan()); N.Step(1); Wait(N, 75, 900); Wait(N, 30, 900); N.Step(1); Check(N.GetLevel() == 1 && Near(N.GetWaiting(), 30) && N.GetNearest() == 900, "the same step again changes nothing", N.GetWaiting()); N.Step(2); Check(N.GetLevel() == 0 && N.GetWaiting() == 0 && N.GetNearest() == -1, "a new one forgets the old one"); const Said S = Wait(N, 200); Check(S.Level == 1 && Near(S.After, 75), "and has its own words", S.After); N.Step(1); Check(N.GetLevel() == 0, "back again: from the beginning");
		Nudge M; M.Begin(NudgePlan()); Wait(M, 20, 500); M.Step(0); Check(M.GetWaiting() == 0 && M.GetNearest() == -1, "the first step there is, also with number 0", M.GetWaiting()); Nudge K; K.Begin(NudgePlan()); Check(Wait(K, 100).Level == 1, "without any step it works too"); K.Step(-1); Check(K.GetLevel() == 0, "a number below 0 is a step");
	}
	{	// getting somewhere
		Nudge N; N.Begin(NudgePlan()); N.Step(1); N.Tick(0.5, 1000, 0, false); Check(N.GetNearest() == 1000 && Near(N.GetWaiting(), 0.5), "the first distance is no progress", N.GetWaiting()); Wait(N, 40, 1000); N.Tick(0.5, 851, 0, false); Check(N.GetNearest() == 1000 && Near(N.GetWaiting(), 41), "149 cm nearer is not enough", N.GetWaiting()); N.Tick(0.5, 850, 0, false); Check(N.GetNearest() == 850 && Near(N.GetWaiting(), 0.5), "150 are", N.GetWaiting());
		Wait(N, 30, 2000); Check(N.GetNearest() == 850 && Near(N.GetWaiting(), 30.5), "going away is nothing", N.GetWaiting()); N.Tick(0.5, 800, 0, false); N.Tick(0.5, 750, 0, false); N.Tick(0.5, 700, 0, false); Check(N.GetNearest() == 700 && Near(N.GetWaiting(), 0.5), "small steps add up", N.GetNearest()); Wait(N, 10, NaN); Wait(N, 10, -5); Wait(N, 10, Inf); Check(N.GetNearest() == 700 && Near(N.GetWaiting(), 30.5), "without a goal only the time counts", N.GetWaiting()); N.Tick(0.5, 0, 0, false); Check(N.GetNearest() == 0 && Near(N.GetWaiting(), 0.5), "there", N.GetNearest());
		Wait(N, 50); N.Did(); Check(N.GetWaiting() == 0 && N.GetNearest() == 0, "he has done something", N.GetWaiting()); Nudge M; M.Begin(NudgePlan()); Wait(M, 75); Wait(M, 50); M.Did(); const Said S = Wait(M, 200); Check(S.Level == 2 && Near(S.After, 60), "the words go on where they were", S.After);
		Nudge K; K.Begin(NudgePlan()); K.Tick(0.5, 1000, 0, false); Wait(K, 74, 1000); Check(K.Tick(0.5, 700, 0, false) == 0 && Near(K.GetWaiting(), 0.5), "nearer in the last moment: no word", K.GetWaiting());
	}
	{	// walking and busy
		Nudge N; N.Begin(NudgePlan()); Said S = Wait(N, 400, -1, 120); Check(S.Level == 1 && Near(S.After, 150), "while he walks half of it counts", S.After); S = Wait(N, 400, -1, -120); Check(S.Level == 2 && Near(S.After, 120), "backwards too", S.After); S = Wait(N, 400, -1, 50); Check(S.Level == 3 && Near(S.After, 60), "50 is not walking yet", S.After);
		Nudge M; M.Begin(NudgePlan()); Wait(M, 40, 1000); Check(Wait(M, 500, 100, 0, true).Level == 0 && Near(M.GetWaiting(), 40) && M.GetNearest() == 1000, "busy: nothing moves", M.GetWaiting()); Check(M.Tick(1, 100, NaN, false) == 0 && Near(M.GetWaiting(), 1) && M.GetNearest() == 100, "a speed that is not a number is none", M.GetWaiting());
	}
	{	// strange numbers
		Nudge N; N.Begin(NudgePlan()); for (double T : {0.0, -1.0, NaN, Inf}) { N.Tick(T, 100, 0, false); } Check(N.GetWaiting() == 0 && N.GetNearest() == -1, "a tick without a time changes nothing"); N.Tick(90, 100, 0, false); Check(Near(N.GetWaiting(), 1), "a second at most", N.GetWaiting());
		NudgePlan S; S.First = NaN; S.Again = Inf; S.NearerCm = NaN; S.Walking = NaN; Nudge A; A.Begin(S); Said X = Wait(A, 400, -1, 100); Check(X.Level == 1 && Near(X.After, 150), "what is not a number becomes the default", X.After); X = Wait(A, 400); Check(X.Level == 2 && Near(X.After, 60), "this one too", X.After);
		NudgePlan L; L.First = -3; L.Again = 0; L.NearerCm = -9; L.Walking = 7; L.Levels = 0; Nudge B; B.Begin(L); X = Wait(B, 9, -1, 100, false, 0.25); Check(X.Level == 1 && Near(X.After, 1), "limits: a second at least, all of it at most", X.After); Check(Wait(B, 50).Level == 0 && B.GetLevel() == 1, "one word at least"); B.Tick(0.25, 10, 0, false); B.Tick(0.25, 9.5, 0, false); Check(B.GetNearest() == 10, "a centimetre at least", B.GetNearest()); L.Levels = 99; L.Walking = -1; B.Begin(L); int Most = 0; for (int I = 0; I < 400; ++I) { const int G = B.Tick(0.25, -1, 0, false); Most = G > Most ? G : Most; } Check(Most == 5 && B.GetLevel() == 5, "five at most", Most); B.Begin(L); Check(Wait(B, 60, -1, 100).Level == 0 && B.GetWaiting() == 0, "nothing of it at least", B.GetWaiting()); B.Begin(NudgePlan()); Check(B.GetLevel() == 0 && B.GetNearest() == -1, "a new beginning forgets everything");
	}
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed ? 1 : 0;
}
