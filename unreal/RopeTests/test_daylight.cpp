// THE DROP - what it was worth, and the lights on the wall (Mission/TDDaylight), without the engine.
#include "Mission/TDDaylight.h"

#include <cstdio>
#include <string>

using namespace TD::Daylight;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }
}

int main()
{
	{
		Brought B;
		const bool bOne = B.Count() == 1 && B.Which() == Ending::Delayed && B.Has(Proof::Record) && !B.Has(Proof::Page);
		B.bRing = true;
		const bool bTwo = B.Which() == Ending::Sued;
		B.bPage = true;
		const bool bThree = B.Count() == 3 && B.Which() == Ending::Sued;
		B.bPlate = true;
		Check("d1", bOne && bTwo && bThree && B.Which() == Ending::Charged, "the box alone delays it, two or three things stop it, and all four of them charge him");
		Brought N;
		N.bNames = true;
		Check("d2", N.Which() == Ending::Delayed && N.Count() == 1, "nineteen names change nothing about it");
	}
	{
		Brought B;
		const bool bFull = Read(B, "full") && B.Which() == Ending::Charged && B.bNames;
		const bool bPart = Read(B, "partial") && B.Which() == Ending::Sued && !B.bNames;
		const bool bMin = Read(B, "minimal") && B.Which() == Ending::Delayed;
		const bool bTwo = Read(B, "auto page plate quit") && B.bPage && B.bPlate && !B.bRing;
		Check("d3", bFull && bPart && bMin && bTwo && !Read(B, "quit") && std::string(Name(Proof::Plate)) == "plate" && std::string(Name(Ending::Sued)) == "sued", "what the console says about it");
	}
	{
		Wall W(26, 60.0, 34.0, 46u);
		double One = -1.0, Two = -1.0, Three = -1.0;
		int Most = 0;
		bool bIn = true, bNever = true;
		for (int I = 0; I < 60 * 40; ++I)
		{
			const int Before = W.Lit();
			W.Tick(1.0 / 60.0);
			const int L = W.Lit();
			if (L >= 1 && One < 0.0) { One = W.Clock(); }
			if (L >= 2 && Two < 0.0) { Two = W.Clock(); }
			if (L >= 3 && Three < 0.0) { Three = W.Clock(); }
			bNever &= L >= Before;
			Most = L > Most ? L : Most;
			for (const Light& X : W.Lights()) { bIn &= X.Bright >= 0.0 && X.Bright <= 1.0 && X.Across > -31.0 && X.Across < 31.0 && X.Up > -1.0 && X.Up < 46.0; }
		}
		Check("d4", One < 0.3 && Two - One > 3.5 && Three - Two > 2.0 && Three - Two < Two - One, "one light, and for a long time nothing else; then a second one");
		Check("d5", Most == 26 && W.Lasts() > 12.0 && W.Lasts() < 24.0 && bNever, "and after a quarter of a minute it is no use counting them");
		Check("d6", bIn, "all of them on the wall");
		Wall A(5, 60.0, 34.0, 7u), B(5, 60.0, 34.0, 7u);
		double Moves = 0.0, Rests = 0.0;
		for (int I = 0; I < 600; ++I)
		{
			const double Was = A.Lights()[0].Up;
			A.Tick(1.0 / 60.0);
			B.Tick(1.0 / 60.0);
			if (A.Lights()[0].Up - Was > 1e-9) { Moves += 1.0 / 60.0; } else { Rests += 1.0 / 60.0; }
		}
		Check("d7", A.Lights()[3].Across == B.Lights()[3].Across && Moves > 1.5 && Rests > 4.0, "they climb a little and then hold still for longer; and it is the same every time");
	}
	std::printf("%d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
