// THE DROP - over the river on a pulley, see the header.
#include "TDCrossing.h"

#include <algorithm>
#include <cmath>

namespace TD::Rope
{
void Crossing::Begin(const LineAcross& InLine, const Crosser& InWho, bool bFromFar)
{
	Line = InLine;
	Who = InWho;
	X = bFromFar ? Line.Span - Who.From : Who.From;
	V = 0.0;
	State = CrossState::On;
	Settle();
}

void Crossing::Settle()
{
	H = HangAt(Line, X, Who.Load);
	Clear = Who.NearHigh - H.Below - Who.Reach;
	if (Clear < 0.0) { H = HangAt(Line, X, Who.Load, WaterPull(-Clear, Who.River)); }
	Share = Who.Holds > 0.0 ? H.Tension / Who.Holds : 0.0;
}

CrossState Crossing::Tick(double Dt, double Pull, bool bBrake, double Warm)
{
	if (State != CrossState::On || Dt <= 0.0) { return State; }
	const double Mass = Who.Load / 9.81 * 1000.0;                         // kg
	const double Rub = 2.0 * H.Tension * Who.Drag;                        // kN, the pulley
	const double InWater = Clear < 0.0 ? WaterPull(-Clear, Who.River) : 0.0;
	// legs in the river: half of what he has goes into staying where he is
	const double Wish = std::clamp(Pull, -1.0, 1.0);
	const double Reaches = std::clamp(1.0 - (Wish * V > 0.0 ? std::fabs(V) : 0.0) / Who.HandSpeed, 0.0, 1.0);
	const double Hands = Who.Hand * std::clamp(Warm, 0.35, 1.0) * std::clamp(1.0 - InWater, 0.0, 1.0) * Reaches;
	const double Drive = H.Towards + Hands * Wish;
	const double Stops = Rub + (bBrake ? 0.45 : 0.0) + 0.3 * InWater + 0.9 * std::max(0.0, std::fabs(V) - Who.Glove);
	double A = 0.0;
	if (std::fabs(V) < 0.01 && std::fabs(Drive) <= Stops) { V = 0.0; }
	else
	{
		const double Way = std::fabs(V) >= 0.01 ? (V > 0.0 ? 1.0 : -1.0) : (Drive > 0.0 ? 1.0 : -1.0);
		A = (Drive - Way * Stops) * 1000.0 / Mass - 0.25 * V;
		const double Next = V + A * Dt;
		// friction brings things to a stand, it does not send them back
		V = (V * Next < 0.0 && std::fabs(Drive) <= Stops) ? 0.0 : Next;
	}
	X += V * Dt;
	if (X >= Line.Span - Who.From) { X = Line.Span - Who.From; V = 0.0; State = CrossState::Over; }
	if (X <= Who.From && V < 0.0) { X = Who.From; V = 0.0; State = CrossState::Back; }
	Settle();
	if (State == CrossState::On && Share >= 1.0) { V = 0.0; State = CrossState::Broken; }
	return State;
}
}  // namespace TD::Rope
