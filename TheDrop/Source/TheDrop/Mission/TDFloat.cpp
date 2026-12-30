// THE DROP - how much water runs in a channel, see the header.
#include "TDFloat.h"

#include <algorithm>
#include <cmath>

namespace TD::Water
{
namespace
{
constexpr double Week = 604800.0;        // s
constexpr double AtTheWall = 0.94;       // of half the channel: a float has a size
}  // namespace

double Whole(const Channel& C, double Deep)
{
	if (Deep <= 0.0) { return 0.0; }
	const double Radius = C.Wide * Deep / (C.Wide + 2.0 * Deep);
	return std::pow(Radius, 2.0 / 3.0) * std::sqrt(C.Falls) / C.Rough;
}

double Top(const Channel& C, double Deep) { return Whole(C, Deep) / Off; }

double TopAt(const Channel& C, double Deep, double Side)
{
	const double S = (std::min)(1.0, std::fabs(Side));
	return Top(C, Deep) * (1.0 - 0.6 * S * S * S * S);
}

double Flow(const Channel& C, double Deep) { return 1000.0 * Whole(C, Deep) * C.Wide * (std::max)(0.0, Deep); }

double DeepFor(const Channel& C, double Litres)
{
	double Low = 0.0, High = 3.0;
	for (int I = 0; I < 50; ++I)
	{
		const double Half = 0.5 * (Low + High);
		(Flow(C, Half) < Litres ? Low : High) = Half;
	}
	return 0.5 * (Low + High);
}

double FlowFrom(const Channel& C, double Seconds, double Deep) { return Seconds > 0.0 ? 1000.0 * Off * Between / Seconds * C.Wide * Deep : 0.0; }

void Float::Drop(double InAlong, double InSide, unsigned Seed)
{
	Along = InAlong;
	Side = (std::max)(-AtTheWall, (std::min)(AtTheWall, InSide));
	State = Seed != 0u ? Seed : 1u;
	Turn = 6.28 * Next();
	Drift = NewDrift = 0.0;
	Hung = 0.0;
	bHung = false;
}

double Float::Next()
{
	State = State * 1664525u + 1013904223u;
	return static_cast<double>(State >> 8) / 16777216.0;
}

void Float::Tick(double Dt, const Channel& C, double Deep)
{
	if (Dt <= 0.0) { return; }
	if (Hung > 0.0)
	{
		Hung -= Dt;
		if (Hung > 0.0) { return; }
		Side *= 0.86;                    // it comes off the wall again
		Drift = Side > 0.0 ? -0.06 : 0.06;
	}
	// it wanders: a push to one side or the other, a new one every second or so
	if (Next() < Dt / 1.1) { NewDrift = 0.12 * (Next() - 0.5); }
	Drift += (NewDrift - Drift) * (std::min)(1.0, 1.5 * Dt);
	Side += Drift * Dt;
	Along += TopAt(C, Deep, Side) * Dt;
	Turn += (0.35 + 3.0 * Drift) * Dt;
	if (std::fabs(Side) >= AtTheWall)
	{
		Side = Side > 0.0 ? AtTheWall : -AtTheWall;
		Hung = 0.8 + 1.6 * Next();
		bHung = true;
	}
}

void Times::Add(double Seconds, bool bHasHung)
{
	Last = Seconds;
	bOdd = false;
	bLastGood = !bHasHung && Seconds > 0.5;
	if (!bLastGood) { return; }
	Good.push_back(Seconds);
	if (Good.size() < 3) { return; }
	const double M = Mean();
	const auto Far = std::max_element(Good.begin(), Good.end(), [M](double A, double B) { return std::fabs(A - M) < std::fabs(B - M); });
	const double Lowest = *std::min_element(Good.begin(), Good.end()), Highest = *std::max_element(Good.begin(), Good.end());
	if (Highest - Lowest > 0.14 * M)
	{
		Good.erase(Far);
		bOdd = true;
	}
}

double Times::Mean() const
{
	double Sum = 0.0;
	for (const double G : Good) { Sum += G; }
	return Good.empty() ? 0.0 : Sum / static_cast<double>(Good.size());
}

void Times::Clear()
{
	Good.clear();
	Last = 0.0;
	bLastGood = bOdd = false;
}

Verdict Judge(double His, double True)
{
	const double Wrong = True > 0.0 ? std::fabs(His - True) / True : 1.0;
	return Wrong <= 0.03 ? Verdict::Good : Wrong <= 0.12 ? Verdict::Late : Verdict::Guess;
}

double FallsAWeek(const Lake& L, double Pumped) { return (Pumped - L.RunsIn) / 1000.0 * Week / L.Area; }

double WeeksLeft(const Lake& L, double Pumped)
{
	const double Falls = FallsAWeek(L, Pumped);
	return Falls > 1.0e-6 ? L.Left / Falls : -1.0;
}
}  // namespace TD::Water
