// THE DROP - see TDDive.h.
#include "Mission/TDDive.h"

#include <algorithm>
#include <cmath>

namespace TD { namespace Dive {

namespace
{
	struct RowDive { const char* Is; double Weight; };
	const RowDive RowsDive[] = {{"a small cylinder", 9.4}, {"a large cylinder", 15.6}, {"oxygen", 3.1}, {"lime", 2.7}, {"a reel", 1.2}, {"a lamp", 0.6}, {"a mask", 0.3}};
	int UpDive(double X) { return static_cast<int>(std::ceil(X - 1.0e-9)); }
}

const char* Name(Item I) { return I == Item::Count ? "nothing" : RowsDive[static_cast<int>(I)].Is; }
double Kg(Item I) { return I == Item::Count ? 0.0 : RowsDive[static_cast<int>(I)].Weight; }

double Plan::Weighs() const
{
	double Sum = 0.0;
	for (int I = 0; I < static_cast<int>(Item::Count); ++I) { Sum += Has[I] * RowsDive[I].Weight; }
	return Sum;
}

double Bar(double DepthM) { return 1.0 + (std::max)(DepthM, 0.0) / 10.0; }
double Minutes(const Passage& P, bool bBlind) { return P.LengthM / (bBlind ? BlindMpm : SwimMpm); }
double BailoutL(const Passage& P) { return Minutes(P, true) * Afraid * Bar(P.DepthM); }
double LimeMin(const Passage& P) { return (Minutes(P, false) + Minutes(P, true)) * 4.0 / 3.0; }
double OxygenNeedL(const Passage& P) { return LimeMin(P) * 1.6; }
double LineNeedM(const Passage& P) { return P.LengthM * 1.15; }

Verdict Judge(const Passage& P, const Plan& Has)
{
	Verdict V;
	// two people share nothing but the line, and nobody can cut a cylinder in half: what the worse off of the two has
	double Each = 0.0;
	for (int L = 0; L <= Has[Item::Large]; ++L)
	{
		for (int S = 0; S <= Has[Item::Small]; ++S)
		{
			const double His = L * LargeL + S * SmallL, Hers = (Has[Item::Large] - L) * LargeL + (Has[Item::Small] - S) * SmallL;
			Each = (std::max)(Each, (std::min)(His, Hers));
		}
	}
	V.Out = (std::min)(P.LengthM, Each / (Afraid * Bar(P.DepthM)) * BlindMpm);
	if (Has[Item::Reel] * LineM < LineNeedM(P)) { V.Lacks = "M41_Lacks_Line"; }
	else if (Each < BailoutL(P)) { V.Lacks = "M41_Lacks_Gas"; }
	else if (Has[Item::Scrubber] < 2 || Has[Item::Scrubber] * 0.5 * ScrubberMin < LimeMin(P)) { V.Lacks = "M41_Lacks_Lime"; }
	else if (Has[Item::Oxygen] < 2 || Has[Item::Oxygen] * 0.5 * OxygenL < OxygenNeedL(P)) { V.Lacks = "M41_Lacks_Oxygen"; }
	else if (Has[Item::Lamp] < 6) { V.Lacks = "M41_Lacks_Lamps"; }          // three each: one breaks, one goes out
	else if (Has[Item::Mask] < 3) { V.Lacks = "M41_Lacks_Mask"; }           // one between them, for whoever loses his
	V.bOk = V.Lacks.empty();
	return V;
}

Plan Least(const Passage& P)
{
	Plan Best;
	double Lightest = 1.0e9;
	// the same for both, of whatever size is the lighter
	for (int Large = 0; Large <= 4; ++Large)
	{
		for (int Small = 0; Small <= 6; ++Small)
		{
			if (Large + Small == 0 || Large * LargeL + Small * SmallL < BailoutL(P)) { continue; }
			const double W = Large * Kg(Item::Large) + Small * Kg(Item::Small);
			if (W < Lightest) { Lightest = W; Best[Item::Large] = 2 * Large; Best[Item::Small] = 2 * Small; }
		}
	}
	Best[Item::Reel] = UpDive(LineNeedM(P) / LineM);
	Best[Item::Scrubber] = 2 * UpDive(LimeMin(P) / ScrubberMin);
	Best[Item::Oxygen] = 2 * UpDive(OxygenNeedL(P) / OxygenL);
	Best[Item::Lamp] = 6;
	Best[Item::Mask] = 3;
	return Best;
}

std::string Write(const Plan& P)
{
	std::string Out;
	for (const int N : P.Has) { Out += (Out.empty() ? "" : "-") + std::to_string(N); }
	return Out;
}

bool Read(const std::string& Line, Plan& Out)
{
	Plan P;
	int At = 0, Digits = 0;
	for (const char C : Line)
	{
		if (C == '-') { if (Digits == 0) { return false; } ++At; Digits = 0; continue; }
		if (C < '0' || C > '9' || At >= static_cast<int>(Item::Count) || ++Digits > 2) { return false; }
		P.Has[At] = 10 * P.Has[At] + (C - '0');
	}
	if (At != static_cast<int>(Item::Count) - 1 || Digits == 0) { return false; }
	Out = P;
	return true;
}

} }
