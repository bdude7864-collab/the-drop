// THE DROP - loads in a shaft at the signals of one who can see them, without the engine.
#include "Mission/TDWinding.h"

#include <cmath>
#include <cstdio>
#include <vector>

using namespace TD::Winding;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }

	struct Ran { int Struck = 0, Tipped = 0, Passed = 0, Scraped = 0; bool bDown = false, bInside = false; double Took = 0.0, Landed = 0.0; };

	bool Inside(const Rope& R)
	{
		const Shaft& S = R.GetShaft();
		for (const Beam& B : S.Beams)
		{
			if (R.Foot() > B.Z - 0.5 * S.BeamHigh + 0.02 && R.Top() < B.Z + 0.5 * S.BeamHigh - 0.02 && std::fabs(R.GetX() - B.X) < S.BeamHalf + R.GetLoad().Half - 0.02) { return true; }
		}
		return false;
	}

	Ran Goes(Rope R, bool bCareful, double Draught, double Longest = 400.0)
	{
		Ran Out;
		Onsetter Who;
		if (!bCareful) { R.Ring(); R.Ring(); }
		const double Dt = 1.0 / 60.0;
		while (!Out.bDown && Out.Took < Longest)
		{
			Out.Took += Dt;
			if (bCareful) { Who.Tick(Dt, R); }
			for (const Event& E : R.Tick(Dt, Draught))
			{
				Out.Struck += E.Is == What::Struck ? 1 : 0;
				Out.Tipped += E.Is == What::Tipped ? 1 : 0;
				Out.Passed += E.Is == What::Passed ? 1 : 0;
				Out.Scraped += E.Is == What::Scraped ? 1 : 0;
				if (E.Is == What::Landed) { Out.bDown = true; Out.Landed = E.Hard; }
			}
			Out.bInside = Out.bInside || (Inside(R) && !(R.Slack() > 0.0));
		}
		return Out;
	}

	std::vector<What> After(Rope& R, double Seconds, double Draught = 0.0)
	{
		std::vector<What> Out;
		for (double T = 0.0; T < Seconds; T += 0.02) { for (const Event& E : R.Tick(0.02, Draught)) { Out.push_back(E.Is); } }
		return Out;
	}
	bool Has(const std::vector<What>& In, What W) { for (const What A : In) { if (A == W) { return true; } } return false; }
}

int main()
{
	const Shaft S = Brendan();
	Load Bag;
	Bag.High = 1.12;
	Load Steel;
	Steel.Kg = 72.0; Steel.Half = 0.20; Steel.High = 1.25; Steel.Area = 0.30;

	{
		Rope R(S, Bag, 88.0, 0.0, 0.0);
		R.Ring(); R.Ring();
		After(R, 3.0);
		const double Runs = R.Runs(), At = R.Foot();
		Check("w_two_is_down", Runs > 0.8 && At > 88.5, "two rings let it down");
		R.Ring();
		const std::vector<What> E = After(R, 2.0);
		std::printf("   stops after %.2f m\n", R.Foot() - At);
		Check("w_one_is_stop", R.IsStill() && R.Foot() - At < 0.75 && Has(E, What::Rang), "one stops it within three quarters of a metre");
		const double Still = R.Foot();
		R.Ring();
		After(R, 3.0);
		Check("w_one_is_up", R.Runs() < -0.3 && R.Foot() < Still - 0.3, "and one more, when it hangs still, brings it up");
		R.Ring();
		After(R, 2.0);
		const double Three = R.Foot();
		R.Ring(); R.Ring(); R.Ring();
		int Count = 0;
		for (double T = 0.0; T < 2.0; T += 0.02) { for (const Event& Ev : R.Tick(0.02)) { if (Ev.Is == What::Rang) { Count = Ev.Index; } } }
		Check("w_three_is_men", Count == 3 && R.IsStill() && std::fabs(R.Foot() - Three) < 0.05, "three is men, and nothing moves for it");
	}
	{
		const Ran A = Goes(Rope(S, Bag, 88.0, 0.0, 0.0), false, 0.0);
		std::printf("   straight down without a swing: %d struck, %d passed, %.0f s, lands at %.2f m/s\n", A.Struck, A.Passed, A.Took, A.Landed);
		Check("w_plumb", A.Struck == 0 && A.Passed == 4 && A.bDown, "a load that does not swing goes past all four");
	}
	int Blind = 0, BlindHits = 0, Careful = 0, Inside = 0, Late = 0, SteelHits = 0;
	double Took = 0.0, Longest = 0.0;
	const int N = 60;
	for (int I = 0; I < N; ++I)
	{
		const double Phase = 6.2831853 * I / N;
		const Ran A = Goes(Rope(S, Bag, 88.0, 0.5, Phase), false, 0.0), B = Goes(Rope(S, Bag, 88.0, 0.5, Phase), true, 0.0), C = Goes(Rope(S, Steel, 88.0, 0.45, Phase), true, 0.0);
		Blind += A.Struck > 0 ? 1 : 0;
		BlindHits += A.Struck;
		Careful += B.Struck;
		SteelHits += C.Struck;
		Inside += (A.bInside ? 1 : 0) + (B.bInside ? 1 : 0) + (C.bInside ? 1 : 0);
		Late += B.bDown && C.bDown ? 0 : 1;
		Took += B.Took / N;
		Longest = B.Took > Longest ? B.Took : Longest;
	}
	std::printf("   sent without looking: %d of %d hit something, %d times in all; with somebody who looks: %d and %d, %.0f s on the average, %.0f at the longest\n", Blind, N, BlindHits, Careful, SteelHits, Took, Longest);
	Check("w_blind", Blind > N / 2, "sent without looking, more than half of them hit a timber");
	Check("w_seen", Careful == 0 && SteelHits == 0, "with somebody who looks and rings, none does");
	Check("w_time", Late == 0 && Took < 75.0 && Longest < 130.0, "and it takes about a minute");
	Check("w_solid", Inside == 0, "nothing ever hangs inside a timber");
	{
		// straight over the first timber
		Shaft One = S;
		One.RopeX = S.Beams[0].X - 0.05;
		Rope R(One, Bag, 90.5, 0.0, 0.0);
		R.Ring(); R.Ring();
		std::vector<What> E = After(R, 2.9);
		const bool bSat = R.SitsOn() == 0 && Has(E, What::Struck);
		R.Ring();
		E = After(R, 1.5);
		Check("w_sits", bSat && R.SitsOn() == 0 && R.Slack() > 0.0 && !Has(E, What::Tipped), "it comes to stand on a timber, and stays there if one stops in time");
		R.Ring();
		E = After(R, 6.0);
		Check("w_lifts", Has(E, What::Lifted) && R.SitsOn() < 0 && R.Foot() < 91.9, "one ring takes it off again");
		Rope Q(One, Bag, 90.5, 0.0, 0.0);
		Q.Ring(); Q.Ring();
		double Fell = 0.0;
		for (double T = 0.0; T < 8.0 && Fell == 0.0; T += 0.02) { for (const Event& Ev : Q.Tick(0.02)) { if (Ev.Is == What::Tipped) { Fell = Ev.Hard; } } }
		std::printf("   it tips and falls %.2f m\n", Fell);
		Check("w_tips", Fell > 1.5 && Fell < 2.6 && Q.SitsOn() < 0, "if nobody stops them it goes over and falls as far as there was rope");
	}
	{
		Load Thin = Bag;
		Shaft Free = S;
		Free.Beams.clear();
		Free.Half = 50.0; Free.HalfY = 50.0; Free.Lean = 0.0; Free.Foot = 1.0e4;
		Tuning T;
		T.Damps = 0.0; T.LowerMs = 0.3;
		Rope R(Free, Thin, 40.0, 0.5, 0.0, T);
		double Early = 0.0, Late2 = 0.0, Cross = 0.0, Period = 0.0, Was = R.GetX();
		for (double At = 0.0; At < 13.0; At += 0.01) { R.Tick(0.01); Early = std::fmax(Early, std::fabs(R.GetX() - Free.RopeX)); }
		R.Ring(); R.Ring();
		while (R.Foot() < 118.0) { R.Tick(0.02); }
		R.Ring();
		After(R, 2.0);
		for (double At = 0.0; At < 60.0; At += 0.01)
		{
			R.Tick(0.01);
			Late2 = std::fmax(Late2, std::fabs(R.GetX() - Free.RopeX));
			if (Was < Free.RopeX && R.GetX() >= Free.RopeX) { Period = Cross > 0.0 ? At - Cross : 0.0; Cross = At; }
			Was = R.GetX();
		}
		const double Grew = Late2 / Early, Should = std::pow(118.0 / 40.0, 0.25), Long = 6.2831853 * std::sqrt((R.Foot() - 0.45) / 9.81);
		std::printf("   the swing grows %.2f times (%.2f), once there and back takes %.1f s (%.1f)\n", Grew, Should, Period, Long);
		Check("w_grows", std::fabs(Grew - Should) < 0.06, "the longer the rope, the wider it swings");
		Check("w_period", std::fabs(Period - Long) < 0.2, "and the slower");
	}
	{
		Rope R(S, Steel, 88.0, 0.0, 0.0);
		double Far = 0.0;
		for (double At = 0.0; At < 30.0; At += 0.02) { R.Tick(0.02, -9.0); Far = std::fmax(Far, std::fabs(R.GetX() - S.RopeX)); }
		std::printf("   nine metres a second down the shaft: it swings %.2f m\n", Far);
		Check("w_draught", Far > 0.25 && Far < 1.0, "when the mine drinks, even the steel swings");
	}
	{
		int Stopped = 0, Hits = 0, Ways = 0;
		double First = -1.0;
		for (int I = 0; I < 12; ++I)
		{
			Rope R = Sent(S, Bag, 64.0, 88.5, 0.5, I);
			double At = 0.0;
			while (!(R.IsStill() && At > 1.0) && At < 60.0) { R.Tick(0.02); At += 0.02; }
			Stopped += std::fabs(R.Foot() - 88.5) < 0.15 ? 1 : 0;
			Ways += std::fabs(R.GetX() - First) > 0.02 ? 1 : 0;
			First = R.GetX();
			const Ran A = Goes(R, true, 0.0);
			Hits += A.Struck + (A.bDown ? 0 : 1);
		}
		Check("w_sent", Stopped == 12 && Hits == 0 && Ways > 6, "it comes past the two that are done by feel, stops at the tape over the first that counts, and never the same way twice");
	}
	std::printf("winding: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
