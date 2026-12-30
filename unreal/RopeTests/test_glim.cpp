// THE DROP - Glim tests: what it sees, stalking and charging a lit person, losing you in the dark, lures.
#include "../Source/TheDrop/Creature/TDGlimBrain.h"

#include <algorithm>
#include <cstdio>

using namespace TD::Creature;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

// Moves P toward the brain's goal at its speed for Dt.
void Step(Vec& P, const GlimMove& M, double Dt)
{
	const double D = Distance(P, M.Goal);
	if (D < 1e-6 || M.Speed <= 0.0)
	{
		return;
	}
	const double S = (std::min)(D, M.Speed * Dt) / D;
	P.X += (M.Goal.X - P.X) * S;
	P.Y += (M.Goal.Y - P.Y) * S;
	P.Z += (M.Goal.Z - P.Z) * S;
}

void TestSight()
{
	GlimBrain B;
	B.Reset({0, 0, 0});
	const Vec G{0, 0, 0};
	const GlimLight At50{{50, 0, 0}, 450, true, true, true}, At80{{80, 0, 0}, 450, true, true, true};
	const GlimLight Red{{5, 0, 0}, 22, false, true, true}, Hidden{{20, 0, 0}, 450, true, true, false};
	char Bf[200];
	std::snprintf(Bf, sizeof Bf, "white lamp at 50 m %.4f lx, at 80 m %.4f, red at 5 m %.3f, behind rock at 20 m %.3f",
		B.Seen(G, At50), B.Seen(G, At80), B.Seen(G, Red), B.Seen(G, Hidden));
	Report("g1 sees a white lamp across a cavern, never red, never through rock", B.Seen(G, At50) > 0.0 && B.Seen(G, At80) == 0.0
		&& B.Seen(G, Red) == 0.0 && B.Seen(G, Hidden) == 0.0, Bf);
}

void TestHunt()
{
	GlimBrain B;
	B.Reset({0, 0, 0});
	Vec G{0, 0, 0};
	GlimLight Lamp{{30, 0, 0}, 450, true, true, true};
	double T = 0.0, ChargeAt = -1.0, StrikeAt = -1.0, ChargeDist = 0.0;
	for (int I = 0; I < 3000 && StrikeAt < 0.0; ++I, T += 0.02)
	{
		const GlimMove M = B.Tick(0.02, G, &Lamp, 1);
		if (M.State == GlimState::Hunt && ChargeAt < 0.0)
		{
			ChargeAt = T;
			ChargeDist = Distance(G, Lamp.Pos);
		}
		if (M.bStrike)
		{
			StrikeAt = T;
		}
		Step(G, M, 0.02);
	}
	char Bf[200];
	std::snprintf(Bf, sizeof Bf, "stalked 30 m, charged at %.1f m (%.1f s), struck at %.1f s, %.1f m away", ChargeDist, ChargeAt, StrikeAt,
		Distance(G, Lamp.Pos));
	Report("g2 stalks a lit person, charges inside 12 m, strikes at arm's length", ChargeAt > 10.0 && ChargeDist <= 12.0
		&& ChargeDist > 10.0 && StrikeAt > ChargeAt && StrikeAt < ChargeAt + 4.0 && Distance(G, Lamp.Pos) <= 1.2, Bf);
}

void TestDouse()
{
	GlimBrain B;
	B.Reset({0, 0, 0});
	Vec G{0, 0, 0};
	GlimLight Lamp{{8, 0, 0}, 450, true, true, true};
	for (int I = 0; I < 25; ++I)   // half a second: it has seen you and is coming
	{
		Step(G, B.Tick(0.02, G, &Lamp, 1), 0.02);
	}
	const GlimState Seeing = B.GetState();
	Lamp.bWhite = false;           // switched to red, and you step aside 3 m
	const Vec Was = Lamp.Pos;
	Lamp.Pos = {8, 3, 0};
	bool bStruck = false;
	double Searched = 0.0;
	GlimState Last = Seeing;
	for (int I = 0; I < 1500; ++I)
	{
		const GlimMove M = B.Tick(0.02, G, &Lamp, 1);
		bStruck = bStruck || M.bStrike;
		Searched += M.State == GlimState::Search ? 0.02 : 0.0;
		Last = M.State;
		Step(G, M, 0.02);
	}
	char Bf[220];
	std::snprintf(Bf, sizeof Bf, "seeing: %s; after dousing: struck %d, searched %.1f s near where you were (%.1f m off), then %s",
		GlimStateName(Seeing), bStruck, Searched, Distance(G, Was), GlimStateName(Last));
	Report("g3 douse your light and it loses you: searches where it saw you, then drifts off", Seeing == GlimState::Drawn
		&& !bStruck && Searched > 7.0 && Last == GlimState::Roam, Bf);
}

void TestLure()
{
	GlimBrain B;
	B.Reset({0, 0, 0});
	Vec G{0, 0, 0};
	GlimLight Lights[2] = {{{25, 0, 0}, 450, true, true, true}, {{-6, 4, 0}, 650, true, false, true}};
	int Target = -2;
	for (int I = 0; I < 1000; ++I)
	{
		const GlimMove M = B.Tick(0.02, G, Lights, 2);
		Target = M.Target;
		Step(G, M, 0.02);
	}
	const double AtLure = Distance(G, Lights[1].Pos);
	char Bf[200];
	std::snprintf(Bf, sizeof Bf, "after 20 s: after light %d, %.1f m from the lure, %.1f m from your lamp, %s", Target, AtLure,
		Distance(G, Lights[0].Pos), GlimStateName(B.GetState()));
	Report("g4 a lure nearby outshines a lamp further off and holds it", Target == 1 && AtLure <= 1.0
		&& B.GetState() == GlimState::Drawn, Bf);
}

void TestRedFlare()
{
	GlimBrain B;
	B.Reset({0, 0, 0});
	Vec G{0, 0, 0};
	const GlimLight Flare{{3, 0, 0}, 1800, false, false, true};
	GlimMove M;
	for (int I = 0; I < 500; ++I)
	{
		M = B.Tick(0.02, G, &Flare, 1);
		Step(G, M, 0.02);
	}
	char Bf[120];
	std::snprintf(Bf, sizeof Bf, "after 10 s by a burning red flare: %s, target %d", GlimStateName(M.State), M.Target);
	Report("g5 a red flare 3 m away: it never notices", M.State == GlimState::Roam && M.Target == -1, Bf);
}

void TestWithdraw()
{
	// after a catch it goes off to its own ground, blind to the lamp, then settles and can be drawn again
	GlimBrain B;
	B.Reset({0, 0, 0});
	Vec G{0, 0, 0};
	const GlimLight Lamp{{8, 0, 0}, 450, true, true, true};
	double T = 0.0, StrikeAt = -1.0, Furthest = 0.0, DrawnAgainAt = -1.0;
	int Strikes = 0;
	bool bIgnoredLamp = true;
	for (int I = 0; I < 4000 && DrawnAgainAt < 0.0; ++I, T += 0.02)
	{
		const GlimMove M = B.Tick(0.02, G, &Lamp, 1);
		if (M.bStrike)
		{
			++Strikes;
			StrikeAt = T;
		}
		else if (StrikeAt >= 0.0)
		{
			if (B.GetState() == GlimState::Withdraw)
			{
				bIgnoredLamp = bIgnoredLamp && M.Target == -1;
				Furthest = (std::max)(Furthest, Distance(G, Lamp.Pos));
			}
			else if (M.State == GlimState::Drawn)
			{
				DrawnAgainAt = T;
			}
		}
		Step(G, M, 0.02);
	}
	char Bf[200];
	std::snprintf(Bf, sizeof Bf, "struck at %.1f s, went %.1f m off, drawn again %.1f s later, %d strike(s)", StrikeAt, Furthest,
		DrawnAgainAt - StrikeAt, Strikes);
	Report("g6 after a catch it withdraws to its ground, ignores the lamp 30 s, then can come again", Strikes == 1 && bIgnoredLamp
		&& Furthest >= 7.0 && DrawnAgainAt - StrikeAt >= 29.9 && DrawnAgainAt - StrikeAt < 31.0, Bf);
}

void TestSearchBlocked()
{
	// on red it comes right up to you and can't get closer than your body: it still gives up and drifts off
	GlimBrain B;
	B.Reset({0, 0, 0});
	Vec G{0, 0, 0};
	GlimLight Lamp{{10, 0, 0}, 450, true, true, true};
	double T = 0.0, DousedAt = -1.0, RoamAt = -1.0, Closest = 100.0;
	bool bStruck = false;
	for (int I = 0; I < 3000 && RoamAt < 0.0; ++I, T += 0.02)
	{
		if (DousedAt < 0.0 && T >= 1.0)
		{
			Lamp.bWhite = false;   // switched to red
			DousedAt = T;
		}
		const GlimMove M = B.Tick(0.02, G, &Lamp, 1);
		bStruck = bStruck || M.bStrike;
		if (DousedAt >= 0.0 && M.State == GlimState::Roam)
		{
			RoamAt = T;
		}
		const Vec Before = G;
		Step(G, M, 0.02);
		if (Distance(G, Lamp.Pos) < 1.1)
		{
			G = Before;   // your body is in the way
		}
		Closest = (std::min)(Closest, Distance(G, Lamp.Pos));
	}
	char Bf[200];
	std::snprintf(Bf, sizeof Bf, "came to %.2f m of your face, gave up %.1f s after you went red, struck %d", Closest, RoamAt - DousedAt,
		bStruck ? 1 : 0);
	Report("g7 blocked by your body while searching: it still gives up", !bStruck && Closest < 1.2 && RoamAt > DousedAt
		&& RoamAt - DousedAt < 20.0, Bf);
}

void TestLunge()
{
	// charging, it fetches up against something 1.5 m short of you: it lunges the rest; 3 m short, it doesn't
	auto Run = [](double Blocked, double& StrikeAt)
	{
		GlimBrain B;
		B.Reset({0, 0, 0});
		Vec G{0, 0, 0};
		const GlimLight Lamp{{10, 0, 0}, 450, true, true, true};
		StrikeAt = -1.0;
		for (int I = 0; I < 1000 && StrikeAt < 0.0; ++I)
		{
			const GlimMove M = B.Tick(0.02, G, &Lamp, 1);
			if (M.bStrike)
			{
				StrikeAt = I * 0.02;
			}
			Step(G, M, 0.02);
			G.X = (std::min)(G.X, 10.0 - Blocked);
		}
	};
	double Near = 0.0, Far = 0.0;
	Run(1.5, Near);
	Run(3.0, Far);
	char Bf[160];
	std::snprintf(Bf, sizeof Bf, "blocked 1.5 m short: struck at %.1f s; blocked 3 m short: struck at %.1f s (-1 = never)", Near, Far);
	Report("g8 blocked within lunging distance it lunges; further off it doesn't", Near > 0.0 && Far < 0.0, Bf);
}

void TestRescueFlare()
{
	// you stand by a burning mine-rescue flare with your lamp on white: the flare draws it in, then drives it off for a
	// few seconds; it comes back, and the second time the flare doesn't stop it
	GlimBrain B;
	B.Reset({0, 0, 0});
	Vec G{0, 0, 0};
	const GlimLight Lights[2] = {{{30, 0, 0}, 450, true, true, true}, {{30.5, 0, 0}, 3000, true, false, true, true}};
	double T = 0.0, RecoilAt = -1.0, RecoilEnd = -1.0, StrikeAt = -1.0, ClosestInRecoil = 100.0, Furthest = 0.0;
	int Recoils = 0;
	GlimState Last = GlimState::Roam;
	for (int I = 0; I < 6000 && StrikeAt < 0.0; ++I, T += 0.02)
	{
		const GlimMove M = B.Tick(0.02, G, Lights, 2);
		if (M.State == GlimState::Recoil && Last != GlimState::Recoil)
		{
			++Recoils;
			RecoilAt = T;
		}
		if (M.State != GlimState::Recoil && Last == GlimState::Recoil)
		{
			RecoilEnd = T;
		}
		if (M.State == GlimState::Recoil)
		{
			ClosestInRecoil = (std::min)(ClosestInRecoil, Distance(G, Lights[0].Pos));
			Furthest = (std::max)(Furthest, 30.0 - G.X);
		}
		if (M.bStrike)
		{
			StrikeAt = T;
		}
		Last = M.State;
		Step(G, M, 0.02);
	}
	char Bf[220];
	std::snprintf(Bf, sizeof Bf, "driven off %d time(s) at %.1f s for %.1f s, backed off to %.1f m from you, struck at %.1f s", Recoils, RecoilAt,
		RecoilEnd - RecoilAt, Furthest, StrikeAt);
	Report("g9 a rescue flare drives it off for a few seconds, once; it never kills one", Recoils == 1 && RecoilEnd - RecoilAt >= 3.9
		&& RecoilEnd - RecoilAt < 4.2 && Furthest > 10.0 && StrikeAt > RecoilEnd && ClosestInRecoil > 1.2, Bf);
}

void TestShot()
{
	// a charging Glim is shot at 6 m: it bolts for its ground and no light draws it for 20 s, then it comes again;
	// shot ten times over, it is still there (the pistol never kills one)
	GlimBrain B;
	B.Reset({0, 0, 0});
	Vec G{0, 0, 0};
	const GlimLight Lamp{{25, 0, 0}, 450, true, true, true};
	double T = 0.0, ShotAt = -1.0, StrikeAt = -1.0, Back = 0.0;
	int Shots = 0;
	bool bStruckWhileHurt = false;
	for (int I = 0; I < 20000 && Shots < 10; ++I, T += 0.02)
	{
		const GlimMove M = B.Tick(0.02, G, &Lamp, 1);
		if (M.bStrike)
		{
			bStruckWhileHurt = bStruckWhileHurt || (ShotAt >= 0.0 && T - ShotAt < 20.0);
			StrikeAt = T;
			break;
		}
		if (B.GetState() == GlimState::Hunt && Distance(G, Lamp.Pos) < 6.0)
		{
			if (Shots == 0)
			{
				Back = T;
			}
			B.Hurt();
			++Shots;
			ShotAt = T;
		}
		Step(G, M, 0.02);
	}
	const GlimMove After = B.Tick(0.02, G, &Lamp, 1);
	char Bf[200];
	std::snprintf(Bf, sizeof Bf, "first shot at %.1f s; shot %d times, each as it charged again; still %s, %.1f m from you; struck %.1f",
		Back, Shots, GlimStateName(After.State), Distance(G, Lamp.Pos), StrikeAt);
	Report("g10 a shot sends it bolting for 20 s; it comes again; it never dies", Shots == 10 && !bStruckWhileHurt && StrikeAt < 0.0
		&& After.State == GlimState::Withdraw, Bf);
}
} // namespace

void TestLooter()
{
	// a looter's head torch is a lit person: stalked, charged inside 12 m after the wind-up, and struck at arm's length
	GlimBrain B;
	B.Reset({0, 0, 0});
	Vec P{0, 0, 0};
	GlimLight Torch{{8, 0, 0}, 350, true, false, true};
	Torch.bLooter = true;
	bool bHunted = false, bStruck = false;
	int Target = -2;
	double T = 0.0;
	for (; T < 10.0 && !bStruck; T += 0.05)
	{
		const GlimMove M = B.Tick(0.05, P, &Torch, 1);
		bHunted = bHunted || M.State == GlimState::Hunt;
		bStruck = M.bStrike;
		Target = M.Target;
		Step(P, M, 0.05);
	}
	char Buf[160];
	std::snprintf(Buf, sizeof Buf, "hunted %d, struck %d at %.2f s, target %d, then %s", bHunted, bStruck, T, Target, GlimStateName(B.GetState()));
	Report("g_looter_taken", bHunted && bStruck && Target == 0 && T < 4.0 && B.GetState() == GlimState::Withdraw, Buf);

	// the same torch on a man already taken (no longer a person) is only a light: it goes to it and stays by it
	GlimBrain C;
	C.Reset({0, 0, 0});
	Vec Q{0, 0, 0};
	GlimLight Fallen{{8, 0, 0}, 350, true, false, true};
	bool bAny = false;
	for (double U = 0.0; U < 12.0; U += 0.05)
	{
		const GlimMove M = C.Tick(0.05, Q, &Fallen, 1);
		bAny = bAny || M.bStrike || M.State == GlimState::Hunt;
		Step(Q, M, 0.05);
	}
	std::snprintf(Buf, sizeof Buf, "struck or charged %d, ends %.2f m from it, %s", bAny, Distance(Q, Fallen.Pos), GlimStateName(C.GetState()));
	Report("g_looter_torch_only", !bAny && Distance(Q, Fallen.Pos) <= 1.05 && C.GetState() == GlimState::Drawn, Buf);

	// you (lit, 11 m off) and a looter (6 m off): it goes for the nearer, whichever order they're given in
	GlimLight You{{-11, 0, 0}, 450, true, true, true};
	GlimLight Man{{6, 0, 0}, 350, true, false, true};
	Man.bLooter = true;
	const GlimLight AB[2] = {You, Man}, BA[2] = {Man, You};
	GlimBrain D, E;
	D.Reset({0, 0, 0});
	E.Reset({0, 0, 0});
	const GlimMove MD = D.Tick(0.05, {0, 0, 0}, AB, 2), ME = E.Tick(0.05, {0, 0, 0}, BA, 2);
	std::snprintf(Buf, sizeof Buf, "targets %d and %d", MD.Target, ME.Target);
	Report("g_looter_nearer", MD.Target == 1 && ME.Target == 0, Buf);
}

int main()
{
	TestSight();
	TestHunt();
	TestDouse();
	TestLure();
	TestRedFlare();
	TestWithdraw();
	TestSearchBlocked();
	TestLunge();
	TestRescueFlare();
	TestShot();
	TestLooter();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
