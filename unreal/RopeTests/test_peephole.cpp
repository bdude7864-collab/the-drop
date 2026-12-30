// THE DROP - a camera on a cable, and what falls off a pipe that shakes, without the engine.
#include "Mission/TDPeephole.h"

#include <cmath>
#include <cstdio>

using namespace TD::Peephole;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }

	struct Seen { bool bSeen = false, bShown = false; double Took = 0.0; };
	// Hides: he keeps the pipe between himself and it
	Seen Runs(double X, double Y, bool bLamp, bool bHides, bool bShows)
	{
		Camera C;
		C.Begin();
		Seen Out;
		for (; Out.Took < 120.0 && C.GetDoes() != Does::Gone; Out.Took += 0.02)
		{
			Vec3 Him(X, Y, 0.2);
			if (bHides) { Him = Vec3(-0.48, 0.0, 0.2); }
			C.Tick(0.02, Him, 0.40, bLamp, bShows);
		}
		Out.bSeen = C.HasSeen();
		Out.bShown = C.WasShown();
		return Out;
	}
}

int main()
{
	const Seen Open = Runs(1.6, 1.4, false, false, false), Behind = Runs(0.0, 0.0, false, true, false), Far = Runs(3.0, 9.0, false, false, false), Lamp = Runs(3.0, 9.0, true, false, false), Shown = Runs(1.6, 1.4, false, false, true);
	std::printf("   it takes %.0f s when it finds nobody, %.0f s when it does\n", Behind.Took, Open.Took);
	Check("c_open", Open.bSeen && !Open.bShown, "whoever floats beside it is seen");
	const Seen Holds = Runs(0.32, 0.60, false, false, false), Side = Runs(0.05, 0.70, false, false, false);
	Check("c_holds", Holds.bSeen && Side.bSeen, "whoever holds on to the pipe beside it is seen as well, although it hangs right over him");
	Check("c_behind", !Behind.bSeen, "behind the pipe nobody is");
	Check("c_far", !Far.bSeen && Lamp.bSeen, "far away only whoever has his lamp on");
	Check("c_shows", Shown.bSeen && Shown.bShown && Shown.Took > Open.Took, "and what is held up to it it looks at for longer");
	Check("c_time", Behind.Took > 45.0 && Behind.Took < 80.0 && Open.Took > 20.0 && Open.Took < 70.0, "it does not take for ever");
	int Hits = 0, Near = 0, Pieces = 0;
	for (unsigned S = 1; S <= 30; ++S)
	{
		Rims R, Q;
		R.Begin(S);
		Q.Begin(S);
		bool bHit = false, bNear = false;
		for (double T = 0.0; T < 32.0; T += 0.02) { Pieces += static_cast<int>(R.Tick(0.02, 1.1, 0.4, bHit).size()); Q.Tick(0.02, 0.45, 0.1, bNear); }
		Hits += bHit ? 1 : 0;
		Near += bNear ? 1 : 0;
	}
	std::printf("   %d pieces each time; an arm and a half from the pipe %d of 30 are hit, close to it %d\n", Pieces / 30, Hits, Near);
	Check("r_safe", Near == 0 && Hits > 15 && Pieces / 30 > 20, "the only safe place is against the pipe");
	Rims T;
	T.Begin(3);
	bool bAny = false;
	T.Tick(5.0, 0.4, 0.0, bAny);
	const double Mid = T.Shakes();
	T.Tick(26.0, 0.4, 0.0, bAny);
	Check("r_over", Mid > 0.9 && T.Shakes() < 0.01 && T.IsOver(), "after half a minute it is over");
	{
		// each of them comes off before it hits, and only once
		Rims F;
		F.Begin(5);
		int Off = 0, Down = 0;
		bool bEarly = true, bNo = false;
		for (double T2 = 0.0; T2 < 32.0; T2 += 0.02)
		{
			Off += static_cast<int>(F.Falls(1.5).size());
			Down += static_cast<int>(F.Tick(0.02, 0.4, 0.0, bNo).size());
			bEarly = bEarly && Down <= Off;
		}
		Check("r_falls", Off == Down && Off > 20 && bEarly, "what hits the water has been seen to come");
	}
	std::printf("peephole: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
