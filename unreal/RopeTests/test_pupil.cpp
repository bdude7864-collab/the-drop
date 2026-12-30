// Somebody on a rope who has never done it, his six moves, and what climbs after him: TD::Pupil.
#include "Mission/TDPupil.h"

#include <cmath>
#include <cstdio>

using namespace TD::Pupil;

static int Passed = 0, Failed = 0;
static void Check(const char* Name, bool bGood, const char* What)
{
	std::printf("[%s] %s  %s\n", bGood ? "PASS" : "FAIL", Name, What);
	(bGood ? Passed : Failed)++;
}

// One below who pulls when it hums too high, after a while, and holds until nothing moves; lamp and words only when he has frozen.
struct Way
{
	double Took = 0.0, Froze = 0.0, Worst = 0.0;
	bool bBack = false, bMovedTight = false;
	Does End = Does::Waits;
	int Sat = 0, Runs = 0;
};

static Way Down(Belay& B, double Reacts, bool bHelps, double Longest = 900.0)
{
	Way W;
	double Hears = 0.0, Was = B.GetAbove();
	bool bHolds = false;
	while (B.GetDoes() != Does::Stands && B.GetDoes() != Does::Sat && W.Took < Longest)
	{
		const double Dt = 1.0 / 60.0;
		Hears = B.GetSpeed() > 1.7 || B.GetDoes() == Does::Tries ? Hears + Dt : 0.0;
		if (Hears > Reacts) { bHolds = true; }
		if (bHolds && B.GetDoes() == Does::Held && B.GetSpeed() <= 0.0) { bHolds = false; }
		Hold H;
		H.bTight = bHolds;
		H.bBeside = bHelps && B.GetDoes() == Does::Frozen;
		const bool bStill = B.GetDoes() == Does::Held && B.GetSpeed() <= 0.0 && H.bTight;
		B.Tick(Dt, H);
		W.Took += Dt;
		W.Froze += B.GetDoes() == Does::Frozen ? Dt : 0.0;
		W.Worst = std::fmax(W.Worst, B.GetSpeed());
		W.bBack |= B.GetAbove() > Was + 1e-9;
		W.bMovedTight |= bStill && B.GetAbove() < Was - 1e-9;
		Was = B.GetAbove();
	}
	W.End = B.GetDoes();
	W.Sat = B.GetSat();
	W.Runs = B.GetRuns();
	return W;
}

// How long he stays frozen with this kind of help.
static double Thaws(bool bBeside, bool bFace, bool bWords, bool bTight, double Longest)
{
	Belay B(5);
	B.SkipTo(SeesAt + 0.4);
	Hold H;
	double T = 0.0, Since = -1.0;
	for (; T < Longest; T += 1.0 / 60.0)
	{
		const bool bIs = B.GetDoes() == Does::Frozen;
		if (bIs && Since < 0.0) { Since = T; }
		if (Since >= 0.0 && !bIs) { return T - Since; }
		H.bBeside = bIs && bBeside;
		H.bInFace = bIs && bFace;
		H.bTight = bIs && bTight;
		H.bWord = bIs && bWords;
		B.Tick(1.0 / 60.0, H);
	}
	return Longest;
}

static void TheWayDown()
{
	{
		Belay B(1);
		B.Tick(1.0, Hold());
		Check("p_waits", B.GetDoes() == Does::Waits && B.GetAbove() == Wall && B.GetHum() == 0.0, "before he goes there is nothing on it");
		B.Begin();
		for (int I = 0; I < 60 * 60; ++I) { B.Tick(1.0 / 60.0, Hold()); }
		Check("p_tries", B.GetDoes() == Does::Tries && B.GetAbove() < TryAt && B.GetAbove() > TryAt - 1.0 && B.GetSpeed() == 0.0, "three metres down he waits to be stopped, as long as it takes");
	}
	{
		bool bAll = true, bBack = false, bTight = false, bTwice = true;
		double Shortest = 1e9, Longest = 0.0, Worst = 0.0, Short = 1e9, Long = 0.0;
		for (unsigned S = 1; S <= 200; ++S)
		{
			Belay B(S);
			B.Begin();
			const Way W = Down(B, 0.8, true);
			bAll &= W.End == Does::Stands && W.Sat == 0;
			bTwice &= W.Runs == 2;
			bBack |= W.bBack;
			bTight |= W.bMovedTight;
			Shortest = std::fmin(Shortest, W.Took);
			Longest = std::fmax(Longest, W.Took);
			Worst = std::fmax(Worst, W.Worst);
			Short = std::fmin(Short, W.Froze);
			Long = std::fmax(Long, W.Froze);
		}
		Check("p_good_hands", bAll && bTwice, "with somebody who listens he stands on the shelf, and it got away from him twice, two hundred times");
		Check("p_how_long", Shortest > 65.0 && Longest < 150.0, "between one and two and a half minutes");
		Check("p_never_up", !bBack && !bTight, "always down, and not a hair's breadth while the rope is tight");
		Check("p_not_too_wild", Worst > NoWayBack && Worst < HardAt, "caught in time it is fast, but not hard");
		Check("p_froze", Short > 5.0 && Long < 9.0, "with a lamp on the rock beside him his nerve is back in some seven seconds");
		std::printf("       took %.0f to %.0f s, fastest %.1f m/s, frozen %.1f to %.1f s\n", Shortest, Longest, Worst, Short, Long);
	}
	{
		bool bSlow = true;
		for (unsigned S = 1; S <= 200; ++S)
		{
			Belay B(S);
			B.Begin();
			bSlow &= Down(B, 2.6, true).End == Does::Stands;
		}
		Check("p_slow_hands", bSlow, "two and a half seconds late is still in time");
	}
	{
		// he is stopped once at the top, and then nobody listens
		Belay B(3);
		B.Begin();
		Hold H;
		while (B.GetDoes() != Does::Tries) { B.Tick(1.0 / 60.0, H); }
		H.bTight = true;
		for (int I = 0; I < 60; ++I) { B.Tick(1.0 / 60.0, H); }
		H.bTight = false;
		double T = 0.0;
		while (B.GetDoes() != Does::Sat && B.GetDoes() != Does::Stands && T < 300.0)
		{
			B.Tick(1.0 / 60.0, H);
			T += 1.0 / 60.0;
		}
		Check("p_nobody", B.GetDoes() == Does::Sat && B.GetSat() == 1 && B.GetHum() == 0.0, "nobody holds him: he sits down hard");
		B.Again();
		Check("p_again", B.GetDoes() == Does::Comes && B.GetAbove() == AgainFrom && B.GetNerve() >= 0.4, "again, from twenty metres");
		double Ran = -1.0;
		for (int I = 0; I < 60 * 12 && Ran < 0.0; ++I)
		{
			B.Tick(1.0 / 60.0, H);
			if (B.GetDoes() == Does::Runs) { Ran = B.GetAbove(); }
		}
		Check("p_the_same", Ran > SeesAt && Ran < AgainFrom, "and what nobody caught comes again");
		const Way W = Down(B, 0.8, true);
		Check("p_and_down", W.End == Does::Stands && W.Sat == 1, "caught this time");
	}
	{
		const double Alone = Thaws(false, false, false, false, 400.0), Lamp = Thaws(true, false, false, false, 400.0);
		const double Words = Thaws(false, false, true, false, 400.0), Both = Thaws(true, false, true, false, 400.0);
		Check("p_alone", Alone > 40.0 && Alone < 70.0, "left alone he takes most of a minute, but he does go on");
		Check("p_lamp", Lamp > 5.0 && Lamp < 9.0, "a lamp beside him: seven seconds");
		Check("p_words", Words > 12.0 && Words < 24.0, "words alone: a good quarter of a minute, for there is one in six seconds");
		Check("p_both", Both < Lamp && Both > 2.0, "both: quicker than either");
		Check("p_face", Thaws(false, true, false, false, 120.0) >= 120.0, "a lamp in his face does not help at all");
		Check("p_pull", Thaws(true, false, false, true, 120.0) >= 120.0, "and nobody goes on while somebody pulls at him");
		std::printf("       alone %.0f s, lamp %.1f, words %.1f, both %.1f\n", Alone, Lamp, Words, Both);
	}
	{
		Belay B(7);
		B.Begin();
		B.Tick(-1.0, Hold());
		B.Tick(std::nan(""), Hold());
		B.Tick(1e9, Hold());
		Check("p_rubbish", std::isfinite(B.GetAbove()) && B.GetAbove() > Wall - 0.2 && B.GetAbove() <= Wall, "senseless times do nothing, a long one is a short one");
	}
}

static void TheSixMoves()
{
	{
		bool bTwo = true, bRight = true, bOrder = true;
		int Each[5] = {};
		for (unsigned S = 1; S <= 400; ++S)
		{
			Watch W(S);
			int Wrong = 0;
			std::vector<Move> Clean;
			Slip Last = Slip::None;
			while (!W.IsThrough())
			{
				if (W.Tick(1.0 / 30.0) != News::Begins) { continue; }
				const Act A = W.GetAct();
				if (A.Wrong == Slip::None) { Clean.push_back(A.What); continue; }
				++Wrong;
				++Each[static_cast<int>(A.Wrong)];
				bOrder &= A.Wrong > Last;
				Last = A.Wrong;
				W.Stop();
			}
			bTwo &= Wrong == 2 && W.GetCaught() == 2 && W.GetMissed() == 0 && W.GetForNothing() == 0;
			bRight &= Clean.size() == 6;
			for (int I = 0; I < 6 && bRight; ++I) { bRight &= Clean[static_cast<unsigned>(I)] == static_cast<Move>(I); }
		}
		Check("w_two", bTwo, "two of his moves are wrong, whoever watches catches both");
		Check("w_six", bRight && bOrder, "and what is left are the six right ones, one after another");
		Check("w_each", Each[1] > 120 && Each[2] > 120 && Each[3] > 120 && Each[4] > 120, "every one of the four mistakes comes up about as often");
	}
	{
		Watch W(9);
		double T = 0.0;
		int Miss = 0;
		while (!W.IsThrough() && T < 200.0)
		{
			Miss += W.Tick(1.0 / 30.0) == News::Missed ? 1 : 0;
			T += 1.0 / 30.0;
		}
		Check("w_asleep", W.IsThrough() && Miss == 2 && W.GetMissed() == 2 && T > 40.0 && T < 65.0, "whoever says nothing gets through as well, and it is counted");
	}
	{
		Watch W(9);
		int Nothing = 0;
		bool bTwice = true, bSays = true;
		for (int I = 0; I < 30 * 200 && !W.IsYours(); ++I)
		{
			if (W.Tick(1.0 / 30.0) != News::Begins) { continue; }
			if (W.GetAct().Wrong == Slip::None)
			{
				const News M = W.Stop();
				Nothing += M == News::ForNothing ? 1 : 0;
				bSays &= M == News::ForNothing || M == News::Yours;
			}
			else
			{
				W.Stop();
				bTwice &= W.Stop() == News::None;
			}
		}
		Check("w_twice", bTwice && bSays, "while he looks for what was wrong a second stop is nothing");
		Check("w_yours", W.IsYours() && Nothing == 2 && W.Tick(1.0) == News::None && W.Stop() == News::None, "the third time he hands it over, and waits");
		W.Done();
		Check("w_done", W.IsThrough() && !W.IsYours(), "and then it is done");
	}
	{
		Watch W(4);
		while (W.Tick(1.0 / 30.0) != News::Begins) {}
		const double Before = W.GetShare();
		W.Tick(1.0 / 30.0);
		Check("w_share", Before == 0.0 && W.GetShare() > 0.0 && W.GetShare() < 0.05 && W.IsMoving(), "one sees how far he is with it");
		W.Tick(-3.0);
		W.Tick(std::nan(""));
		Check("w_rubbish", W.GetShare() < 0.05, "senseless times do nothing");
	}
}

// They climb so many metres at their pace, with white lamps for this share of the time.
static Climber Climbs(double WhiteShare, double Metres)
{
	Climber C;
	C.Begin();
	double Up = 0.0, T = 0.0;
	while (Up < Metres && !C.HasTouched())
	{
		const double Dt = 1.0 / 30.0;
		T += Dt;
		Up += 0.35 * Dt;
		C.Tick(Dt, std::fmod(T, 20.0) < 20.0 * WhiteShare, 0.35 * Dt);
	}
	return C;
}

static void WhatClimbs()
{
	Climber None;
	None.Tick(5.0, true, 0.0);
	Check("c_nothing", !None.IsThere() && !None.HasTouched() && !None.IsClimbing(), "before it is there it is not there");
	Check("c_white", Climbs(1.0, 28.0).HasTouched(), "white all the way: it is with them before the edge");
	Check("c_dark", !Climbs(0.0, 28.0).IsClose() && Climbs(0.0, 28.0).IsLost() && Climbs(0.0, 28.0).GetBelow() > FirstSeen, "without white it is lost, and further down than it was");
	Check("c_half", !Climbs(0.4, 28.0).HasTouched(), "a look now and then is allowed");
	Climber C;
	C.Begin();
	for (int I = 0; I < 60; ++I) { C.Tick(1.0 / 60.0, true, 0.0); }
	const bool bUp = C.IsClimbing();
	C.Tick(1.0 / 60.0, false, 0.0);
	const double At = C.GetBelow();
	for (int I = 0; I < 60 * 3; ++I) { C.Tick(1.0 / 60.0, false, 0.0); }
	Check("c_stops", bUp && !C.IsClimbing() && std::fabs(C.GetBelow() - At) < 0.01, "lamps out, and it stands where it is and looks");
	C.Tick(-1.0, true, 0.0);
	C.Tick(1.0 / 60.0, true, std::nan(""));
	Check("c_rubbish", std::isfinite(C.GetBelow()), "senseless times do nothing");
}

int main()
{
	TheWayDown();
	TheSixMoves();
	WhatClimbs();
	std::printf("pupil: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
