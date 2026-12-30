// THE DROP - the clock on the way back up, and water in a street, without the engine.
#include "Mission/TDWayUp.h"

#include <cmath>
#include <cstdio>
#include <string>

using namespace TD::WayUp;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }

	Clock All(const Bag& B, Bolt How)
	{
		Clock C(B);
		C.Goes(Leg::ToFloor);
		C.Goes(Leg::Pitch);
		C.Mends(How);
		C.Stops();
		C.Goes(Leg::ToStreet);
		C.Hurt();
		C.Goes(Leg::ToRope);
		C.Goes(Leg::Rope);
		return C;
	}
}

int main()
{
	Bag None, Every, Clever;
	for (const char* N : {"Core", "Drill", "Bag", "Food", "Stove", "Aid", "Batteries", "Rope", "Slate"}) { Takes(Every, N); }
	for (const char* N : {"Core", "Drill", "Food", "Aid", "Batteries"}) { Takes(Clever, N); }
	Check("b_names", std::fabs(Every.Kg() - 20.2) < 1.0e-9 && !Takes(None, "Kettle") && None.Kg() == 0.0, "the names are those of 4.4");
	const Clock A = All(None, Bolt::Risk), B = All(Every, Bolt::New), C = All(Clever, Bolt::New);
	std::printf("   with nothing they are out at %s, with all of it at %s, with %.1f kg that make sense at %s\n", A.Time().c_str(), B.Time().c_str(), Clever.Kg(), C.Time().c_str());
	Check("c_out", A.Depth() == 0.0 && B.Minutes() > C.Minutes() && B.Minutes() - A.Minutes() < 90.0 && A.Minutes() > 290.0, "every way comes out, and what one carries costs time");
	Check("c_dawn", A.Minutes() + Clock::Starts > 6.0 * 60.0 && B.Minutes() + Clock::Starts < 8.2 * 60.0, "at dawn, whatever they do");
	{
		Clock D(Clever);
		const bool bStart = D.Card() == "650 M\n01:40";
		D.Goes(Leg::ToFloor);
		D.Goes(Leg::Pitch);
		std::printf("   at the sill: %s\n", D.Card().c_str());
		Check("c_card", bStart && D.Card().substr(0, 5) == "426 M", "the cards say how deep and how late");
	}
	{
		Clock D(Every), E(Every);
		D.Goes(Leg::ToStreet);
		E.Stops();
		const double Stopped = E.Minutes();
		E.Goes(Leg::ToStreet);
		Check("c_stop", E.Minutes() - Stopped < 0.80 * D.Minutes(), "whoever has eaten and slept is quicker");
	}
	bool bFalls = true;
	for (double X = 0.0; X < 1.4; X += 0.02) { bFalls = bFalls && Pace(X + 0.02) <= Pace(X) + 1.0e-12; }
	Check("w_pace", bFalls && Pace(0.0) == 1.0 && Pace(0.45) < 0.6 && Pace(1.2) >= 0.22, "the deeper the slower");
	{
		Wader W, V, H;
		double Off = -1.0;
		for (double T = 0.0; T < 10.0; T += 0.02) { W.Tick(0.02, 1.20, 0.6, false); if (Off < 0.0 && W.IsOff()) { Off = T; } V.Tick(0.02, 0.9, 0.6, false); H.Tick(0.02, 1.20, 0.6, true); }
		std::printf("   to the chest it has him after %.1f s\n", Off);
		Check("w_off", Off > 0.8 && Off < 2.5 && !V.IsOff() && !H.IsOff(), "to the chest it takes him, to the waist it does not, and whoever holds on stays");
		W.Back();
		Check("w_push", !W.IsOff() && W.Tick(0.02, 0.2, 0.6, false) == 0.0 && W.Tick(0.02, 0.8, -0.6, false) < -0.2, "it pushes where it stands high enough");
	}
	Check("w_street", Street(0.0) > 0.25 && Street(0.0) < 0.4 && Street(180.0) > 0.80 && Street(7200.0) < 0.90, "three minutes, and the road is lost; and it does not rise for ever");
	{
		// by the houses he always gets on, however late he is, and it never has him there; out on the road it does in the end
		double Slowest = 9.0, Longest = 0.0;
		bool bOff = false, bOut = false;
		for (double From = 0.0; From < 1200.0; From += 60.0)
		{
			Wader In, Out;
			double Way = 0.0, T = 0.0;
			while (Way < 25.0 && T < 900.0)
			{
				const double Phase = std::fmod(T, 9.5), Surge = Phase < 1.7 ? 0.0 : Phase < 4.1 ? std::min(1.0, 2.0 * (Phase - 1.7)) : std::max(0.0, 1.0 - (Phase - 4.1) / 0.9);
				const double Deep = Street(From + T) + 0.10 * Surge;
				const double Net = 1.5 * Pace(Deep) - In.Tick(0.05, Deep, Current(true, Surge), false);
				(void)Out.Tick(0.05, Deep + 0.33, Current(false, Surge), false);
				bOff = bOff || In.IsOff();
				bOut = bOut || (From > 0.0 && Out.IsOff());
				Slowest = std::min(Slowest, Net);
				Way += 0.05 * Net;
				T += 0.05;
			}
			Longest = std::max(Longest, T);
		}
		std::printf("   along the houses: at the worst %.2f m/s, 25 m in %.0f s at most\n", Slowest, Longest);
		Check("w_along", !bOff && bOut && Slowest > -0.15 && Longest < 110.0, "nobody is too late for the rope");
	}
	std::printf("wayup: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
