// THE DROP - the flooded passage of 4.2, its line, and somebody who follows it, without the engine.
#include "Mission/TDSump.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

using namespace TD::Sump;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }
	bool Has(const std::vector<Felt>& In, Feels W) { for (const Felt& F : In) { if (F.What == W) { return true; } } return false; }

	struct Ran { double Took = 0.0, Farthest = 0.0, Gone = 0.0; int Passed = 0, Knots = 0, Stops = 0, Bumps = 0; bool bThere = false, bOutside = false, bLost = false; };

	// Follows the line by feel: straight along it, past every tie-off, and to the side where the rock is in the way.
	Ran Follows(const Tube& T, const Guideline& G, double From, double To, double Sight, bool bPasses, bool bGoesRound, double Longest)
	{
		Swimmer Who(T, G, From, 0.0, 0.0);
		Who.Put(From, -0.2, 0.0, true);
		Ran Out;
		const double Dt = 1.0 / 60.0;
		double Best = From, StuckFor = 0.0, Round = 0.0;
		Vec3 Last = Who.Body();
		while (Out.Took < Longest && Who.In() < To)
		{
			Wants W;
			W.Ahead = 1.0;
			W.Looks = T.Along(Who.In());
			if (Round > 0.0) { Round -= Dt; W.Ahead = Round > 11.0 ? 0.2 : 1.0; W.Aside = Round > 11.0 ? 1.0 : 0.2; }
			W.bPast = bPasses && Who.AtTie() && !Who.IsPassing();
			for (const Felt& F : Who.Tick(Dt, W, Sight, 0.0))
			{
				Out.Passed += F.What == Feels::Past ? 1 : 0;
				Out.Knots += F.What == Feels::Knot ? 1 : 0;
				Out.Stops += F.What == Feels::Stops ? 1 : 0;
				Out.Bumps += F.What == Feels::Bumps ? 1 : 0;
			}
			Out.Took += Dt;
			Out.Gone += TD::Rope::Length(Who.Body() - Last);
			Last = Who.Body();
			Out.bOutside = Out.bOutside || !T.Inside(Who.Body(), Who.In(), 0.2);
			Out.bLost = Out.bLost || !Who.Holds();
			Out.Farthest = std::max(Out.Farthest, Who.In());
			if (Who.In() > Best + 0.05) { Best = Who.In(); StuckFor = 0.0; } else if (!Who.IsPassing() && Round <= 0.0) { StuckFor += Dt; }
			if (bGoesRound && StuckFor > 2.5) { Round = 16.0; StuckFor = 0.0; }
		}
		Out.bThere = Who.In() >= To;
		return Out;
	}
}

int main()
{
	const Tube T = ThePassage();
	const Guideline G(T, HerLine());
	std::printf("   the passage is %.0f m long, the line %.0f m with %d tie-offs\n", T.Length(), G.Length(), G.Ties());
	double Low = 0.0, Narrow = 9.0, Steep = 0.0, Sharp = 1.0, Step = 0.0;
	for (double S = 0.0; S <= T.Length(); S += 0.5)
	{
		Low = std::min(Low, T.At(S).Z);
		Narrow = std::min(Narrow, T.High(S));
		Steep = std::max(Steep, std::fabs(T.Along(S).Z));
		if (S > 2.0) { Sharp = std::min(Sharp, TD::Rope::Dot(T.Along(S), T.Along(S - 2.0))); Step = std::max(Step, std::fabs(TD::Rope::Length(T.At(S) - T.At(S - 0.5)) - 0.5)); }
	}
	Check("p_long", T.Length() > 210.0 && T.Length() < 250.0 && Low > -14.6 && Low < -13.4, "some two hundred and forty metres, fourteen down at the worst");
	Check("p_smooth", Sharp > 0.85 && Steep < 0.75 && Step < 0.03 && Narrow > 0.55, "no corner one could not swim round, and nowhere lower than a person needs");
	bool bBack = true, bKept = true;
	double Guess = 0.0;
	for (double S = 1.0; S < T.Length() - 1.0; S += 1.7)
	{
		const double U = 0.6 * std::sin(S) * T.Wide(S), V = 0.5 * std::cos(1.3 * S) * T.High(S);
		Guess = T.Near(T.Place(S, U, V), Guess);
		bBack = bBack && std::fabs(Guess - S) < 0.12;
		double At = S;
		const Vec3 Q = T.Keep(T.Place(S, 9.0, 4.0), Swimmer::Thick, At);
		bKept = bKept && T.Inside(Q, At, 0.2);
	}
	Check("p_near", bBack, "wherever he is, one knows how far in");
	Check("p_keep", bKept, "and the rock keeps him inside");

	double Least = 9.0;
	bool bIn = true;
	int Pinched = 0;
	for (double L = 0.0; L < G.Length(); L += 0.25)
	{
		const Vec3 P = G.At(L);
		double S = 0.0, Far = 1.0e9;
		for (double A = 0.0; A < T.Length(); A += 1.0) { const double D = TD::Rope::Length(T.At(A) - P); if (D < Far) { Far = D; S = A; } }
		S = T.Near(P, S);
		const Vec3 D = P - T.At(S);
		const double U = TD::Rope::Dot(D, T.Right(S)), V = TD::Rope::Dot(D, T.Up(S));
		const double Room = std::min(T.Wide(S) - std::fabs(U), T.High(S) - std::fabs(V));
		if (Room < Least) { Least = Room; }
		if (Room < 0.10) { bIn = false; std::printf("   the line leaves the passage at %.1f m (%.1f in): %.2f\n", L, S, Room); }
		for (const Pillar& Pi : T.Pillars) { if (std::fabs(S - Pi.S) < Pi.Long && std::fabs(U - Pi.U) < Pi.Wide) { ++Pinched; } }
	}
	std::printf("   where it is nearest to the rock it has %.2f m\n", Least);
	Check("g_inside", bIn && Pinched == 0, "the line runs free from one tie-off to the next");

	const Ran Seen = Follows(T, G, 2.0, 90.0, 9.0, true, true, 400.0);
	std::printf("   with sight to 90 m: %.0f s, %d tie-offs, %d knots, %d bumps\n", Seen.Took, Seen.Passed, Seen.Knots, Seen.Bumps);
	Check("s_seen", Seen.bThere && !Seen.bOutside && !Seen.bLost && Seen.Passed >= 7 && Seen.Took < 260.0, "along the line to the first bend while one can see");
	const Ran Dark = Follows(T, G, 90.0, 215.0, 0.3, true, true, 1200.0);
	std::printf("   without sight from 90 to 215 m: %.0f s, %d tie-offs, %d knots, %d stops, %d bumps\n", Dark.Took, Dark.Passed, Dark.Knots, Dark.Stops, Dark.Bumps);
	Check("s_dark", Dark.bThere && !Dark.bOutside && !Dark.bLost && Dark.Passed >= 12 && Dark.Took < 800.0, "and without sight to the end of it, one hand on the line all the way");
	Check("s_knots", std::abs(Dark.Knots - 26) <= 3, "a knot every five metres tells him how far");
	const Ran Shut = Follows(T, G, 2.0, 90.0, 0.3, false, true, 90.0);
	Check("s_tie", !Shut.bThere && Shut.Farthest < 13.0 && Shut.Stops >= 1, "whoever does not put the other hand past a tie-off gets no further than there");
	const Ran Slot = Follows(T, G, 161.0, 178.0, 0.3, true, false, 120.0);
	std::printf("   straight on at the pillar: he gets to %.1f m\n", Slot.Farthest);
	Check("s_slot", !Slot.bThere && Slot.Farthest > 166.0 && Slot.Farthest < 170.0, "at the pillar the line goes through where he cannot");
	const Ran Round = Follows(T, G, 161.0, 178.0, 0.3, true, true, 200.0);
	Check("s_round", Round.bThere && !Round.bLost, "feeling to the right he gets round it, and the hand stays on the line");

	{
		// the water moves, and he has let go
		Swimmer Loose(T, G, 120.0, 0.0, 0.0), Held(T, G, 120.0, 0.0, 0.0), Clipped(T, G, 120.0, 0.0, 0.0);
		Loose.Put(120.0, 0.0, 0.0, true); Held.Put(120.0, 0.0, 0.0, true); Clipped.Put(120.0, 0.0, 0.0, true);
		Wants Let, Still, Clip;
		Let.bHand = true;
		Clip.bClip = true;
		Loose.Tick(0.02, Let, 0.3, 0.0);
		const bool bClips = Has(Clipped.Tick(0.02, Clip, 0.3, 0.0), Feels::Clips);
		Clipped.Tick(0.02, Let, 0.3, 0.0);
		for (double A = 0.0; A < 20.0; A += 0.02) { Loose.Tick(0.02, Still, 0.3, 0.35); Held.Tick(0.02, Still, 0.3, 0.35); Clipped.Tick(0.02, Still, 0.3, 0.35); }
		std::printf("   twenty seconds of current carry him %.1f m, with a hand on the line %.1f m, clipped to it %.1f m\n", Loose.In() - 120.0, Held.In() - 120.0, Clipped.In() - 120.0);
		Check("s_flow", Loose.In() > 125.5 && Held.In() < 122.5, "the current takes him along unless he holds on");
		for (double A = 0.0; A < 40.0; A += 0.02) { Loose.Tick(0.02, Still, 0.3, 0.35); Clipped.Tick(0.02, Still, 0.3, 0.35); }
		std::printf("   and after a minute %.1f m, clipped %.1f m\n", Loose.In() - 120.0, Clipped.In() - 120.0);
		Check("s_clip", bClips && !Clipped.Holds() && Clipped.IsClipped() && Clipped.In() < 132.0 && Loose.In() > 138.0 && TD::Rope::Length(Clipped.Body() - G.At(G.Nearest(Clipped.Body(), 0.0, G.Length()))) < 1.0,
			"clipped to it he has both hands free, and the sling holds him at the next tie-off");
	}
	{
		// he has lost it: the arm finds it again if he feels where it is, and not where it is not
		Swimmer Who(T, G, 130.0, -0.2, -0.1);
		Wants W;
		W.bHand = true;
		const bool bBlind = !Has(Who.Tick(0.02, W, 0.3, 0.0), Feels::Takes);
		Wants Sw;
		Sw.bSweeps = true;
		const Vec3 To = G.At(G.Nearest(Who.Body(), 0.0, G.Length())) - Who.Body();
		Sw.Looks = Vec3(To.X * 0.55 - To.Y * 0.83, To.Y * 0.55 + To.X * 0.83, 0.0);
		double Took = 0.0;
		bool bFound = false;
		for (; Took < 20.0 && !bFound; Took += 0.02) { bFound = Has(Who.Tick(0.02, Sw, 0.3, 0.0), Feels::Finds); }
		std::printf("   he finds the line again after %.1f s\n", Took);
		Check("s_finds", bBlind && bFound && Took < 6.0, "without sight he cannot just take it, but sweeping his arm he finds it");
		Swimmer Far(T, G, 130.0, 1.6, -0.1);
		bool bNo = true;
		for (double A = 0.0; A < 10.0; A += 0.02) { bNo = bNo && !Has(Far.Tick(0.02, Sw, 0.3, 0.0), Feels::Finds); }
		Check("s_far", bNo, "two metres off he finds nothing");
		Swimmer Clear(T, G, 30.0, -0.8, 0.1);
		Check("s_takes", Has(Clear.Tick(0.02, W, 9.0, 0.0), Feels::Takes) && Clear.Holds(), "what he sees he can take");
	}
	{
		// a slab has come down on the line: the small reel is tied to where he is, and then he goes and looks
		Guideline Cut(T, HerLine());
		const double A = Cut.Nearest(T.Place(185.5, -0.9, 0.1), 0.0, Cut.Length()), B = Cut.Nearest(T.Place(193.3, -1.0, 0.2), 0.0, Cut.Length());
		Cut.Break(A, B);
		Swimmer Who(T, Cut, 186.5, -0.2, 0.0);
		Who.TieReel();
		Wants W;
		W.Ahead = 0.6;
		W.bSweeps = true;
		double Took = 0.0, Far = 0.0;
		bool bFound = false, bInGap = false;
		for (; Took < 60.0 && !bFound; Took += 0.02)
		{
			W.Looks = T.Along(Who.In()) - T.Right(Who.In()) * 0.12;
			bFound = Has(Who.Tick(0.02, W, 0.3, 0.05), Feels::Finds);
			bInGap = bInGap || (Who.Holds() && !Cut.Has(Who.Hand()));
			Far = std::max(Far, TD::Rope::Length(Who.Body() - Who.ReelAt()));
		}
		std::printf("   from the end of the broken line he finds the other one after %.0f s, %.1f m away\n", Took, Far);
		Check("s_lost", bFound && !bInGap && Who.Hand() >= B && Took > 8.0, "tied to where he was he finds the other end of a line that has been cut");
		// and a player who looks level, and only roughly the right way
		int Finds_ = 0, Tries = 0;
		double Longest = 0.0;
		for (double Off : {-24.0, -8.0, 0.0, 10.0})
		{
			for (double U : {-0.7, 0.0, 0.6})
			{
				Swimmer Player(T, Cut, 185.7, U, 0.0);
				Player.TieReel();
				Wants X;
				X.Ahead = 0.7;
				X.bSweeps = true;
				bool bHas = false;
				double For = 0.0;
				for (; For < 75.0 && !bHas; For += 0.02)
				{
					const Vec3 R = T.Along(Player.In());
					const double Yaw = std::atan2(R.Y, R.X) + Off / 57.3;
					X.Looks = Vec3(std::cos(Yaw), std::sin(Yaw), 0.0);
					bHas = Has(Player.Tick(0.02, X, 0.3, 0.05), Feels::Finds) && Player.Hand() >= B;
					if (Player.Holds() && !bHas) { Player.Loses(); }
				}
				++Tries;
				Finds_ += bHas ? 1 : 0;
				Longest = std::max(Longest, bHas ? For : 0.0);
				if (!bHas) { std::printf("   not found by one who starts at %.1f and looks %.0f degrees off\n", U, Off); }
			}
		}
		std::printf("   %d of %d find it who look level and roughly ahead, after %.0f s at the latest\n", Finds_, Tries, Longest);
		Check("s_level", Finds_ >= 8, "whoever looks level and roughly ahead finds it too");
		Swimmer Goes(T, Cut, 186.5, 0.6, 0.0);
		Goes.TieReel();
		W.bSweeps = false;
		W.Ahead = 1.0;
		for (double X = 0.0; X < 90.0; X += 0.02) { W.Looks = T.Along(Goes.In()); Goes.Tick(0.02, W, 0.3, 0.05); }
		Check("s_reel", Goes.IsTaut() && TD::Rope::Length(Goes.Body() - Goes.ReelAt()) < Swimmer::ReelLong + 0.01, "and no further than the reel lets him");
		Swimmer End(T, Cut, 184.0, -0.7, 0.0);
		End.Put(184.0, -0.7, 0.0, true);
		W.Ahead = 1.0;
		for (double X = 0.0; X < 20.0; X += 0.02) { W.Looks = T.Along(End.In()); End.Tick(0.02, W, 0.3, 0.0); }
		Check("s_end", End.Holds() && End.Hand() <= A + 1.0e-6 && End.In() < 187.5, "whoever holds the old piece gets to its end and no further");
		Cut.Mend();
		Check("g_mend", Cut.Has(0.5 * (A + B)), "whole again");
	}
	{
		double Least_ = 99.0, Last = 0.0;
		bool bFalls = true;
		for (double A = 0.0; A < 20.0; A += 0.1) { const double X = Sight(120.0, A); bFalls = bFalls && X <= (A > 0.0 ? Last : 99.0) + 1.0e-9; Last = X; Least_ = std::min(Least_, X); }
		Check("w_mud", Sight(120.0, -1.0) > 8.0 && bFalls && Least_ < 0.31 && Sight(196.0, 60.0) < 0.31 && Sight(216.0, 60.0) > 4.0 && Sight(205.0, 60.0) < 2.5, "the mud gets up within ten seconds, and settles only behind the last bend");
		double In = 0.0, Back = 0.0;
		for (double A = 0.0; A < 40.0; A += 0.1) { In = std::max(In, Current(A, -1.0)); Back = std::min(Back, Current(99.0, A)); }
		Check("w_flow", In > 0.30 && In < 0.40 && Back < -0.35 && Current(-1.0, -1.0) < 0.06 && Current(99.0, 99.0) < 0.06, "the pumps draw him in, and when they stop it comes back against him faster than he can swim");
	}
	{
		Loop Calm, Works, Afraid;
		for (double A = 0.0; A < 600.0; A += 0.1) { Calm.Tick(0.1, 0.5, 0.2); }
		double WorkedFor = 0.0, FearedFor = 0.0;
		while (WorkedFor < 600.0 && !Works.IsSpent()) { Works.Tick(0.1, 1.0, 0.6); WorkedFor += 0.1; }
		while (FearedFor < 600.0 && !Afraid.IsSpent()) { Afraid.Tick(0.1, 0.6, 1.0); FearedFor += 0.1; }
		double Rest = 0.0;
		while (Rest < 600.0 && Works.IsSpent()) { Works.Tick(0.1, 0.0, 0.3); Rest += 0.1; }
		std::printf("   calm for ten minutes: %.2f; hard work until it is too much: %.0f s; half an hour's fear: %.0f s; then he rests for %.0f s\n", Calm.Bad(), WorkedFor, FearedFor, Rest);
		Check("l_calm", Calm.Bad() < 0.2 && Calm.Breaths() < 16.0, "whoever goes slowly can go on for ever");
		Check("l_works", WorkedFor > 25.0 && WorkedFor < 90.0, "whoever fights has a minute");
		Check("l_rests", Rest > 6.0 && Rest < 40.0 && !Works.IsSpent(), "and has to lie still before he can go on");
	}
	std::printf("sump: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
