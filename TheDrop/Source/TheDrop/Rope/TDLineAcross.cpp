// THE DROP - a rope from one bank to the other, see the header.
#include "TDLineAcross.h"

#include <algorithm>
#include <cmath>

namespace TD::Rope
{
namespace
{
struct Legs
{
	double Near = 0.0, Far = 0.0;  // m
	double Tension = 0.0;          // kN
	double Up = 0.0;               // kN that hold him up
};

// A pulley hangs Below metres under the near anchor: how long are the two sides then, and what do they pull?
Legs LegsAt(const LineAcross& L, double Along, double Below)
{
	Legs Out;
	const double Far = Below + L.Rise;
	Out.Near = std::hypot(Along, Below);
	Out.Far = std::hypot(L.Span - Along, Far);
	Out.Tension = std::max(0.0, L.Stiffness * ((Out.Near + Out.Far) / L.Length - 1.0));
	Out.Up = Out.Tension * (Below / Out.Near + Far / Out.Far);
	return Out;
}

LineAcross Safe(LineAcross L)
{
	L.Span = std::max(0.5, L.Span);
	L.Length = std::max(0.5 * StraightOf(L), L.Length);
	L.Stiffness = std::max(1.0, L.Stiffness);
	return L;
}
}  // namespace

double StraightOf(const LineAcross& L) { return std::hypot(L.Span, L.Rise); }

double PullOf(const LineAcross& L)
{
	const LineAcross S = Safe(L);
	return std::max(0.0, S.Stiffness * (StraightOf(S) / S.Length - 1.0));
}

double LengthForPull(const LineAcross& L, double Pull)
{
	const LineAcross S = Safe(L);
	return StraightOf(S) / (1.0 + std::max(0.0, Pull) / S.Stiffness);
}

Hang HangAt(const LineAcross& Line, double Along, double Load, double Sideways)
{
	const LineAcross L = Safe(Line);
	const double At = std::clamp(Along, 0.02 * L.Span, 0.98 * L.Span);
	const double Chord = -L.Rise * At / L.Span;      // the straight line, there
	const double Weight = std::max(0.0, Load);
	// the lower he hangs, the more the two sides pull and the steeper they do it: there is one height at which it is enough
	double High = Chord, Low = Chord + L.Length + L.Span;
	for (int I = 0; I < 60; ++I)
	{
		const double Mid = 0.5 * (High + Low);
		(LegsAt(L, At, Mid).Up < Weight ? High : Low) = Mid;
	}
	const Legs Legs27 = LegsAt(L, At, Low);
	Hang Out;
	Out.Below = Low;
	Out.Sag = Low - Chord;
	// what pushes from the side lies across the rope, and is carried by the same two ends of it
	Out.Tension = Weight > 0.0 ? Legs27.Tension * std::hypot(Weight, Sideways) / Weight : Legs27.Tension;
	Out.Towards = Legs27.Tension * ((L.Span - At) / Legs27.Far - At / Legs27.Near);
	return Out;
}

double RestsAt(const LineAcross& Line, double Load)
{
	const LineAcross L = Safe(Line);
	double Near = 0.02 * L.Span, Far = 0.98 * L.Span;
	for (int I = 0; I < 40; ++I)
	{
		const double Mid = 0.5 * (Near + Far);
		(HangAt(L, Mid, Load).Towards > 0.0 ? Near : Far) = Mid;
	}
	return 0.5 * (Near + Far);
}

Hang Worst(const LineAcross& Line, double Load)
{
	Hang Out;
	for (int I = 1; I < 50; ++I)
	{
		const Hang H = HangAt(Line, 0.02 * I * Line.Span, Load);
		if (H.Tension > Out.Tension) { Out = H; }
	}
	return Out;
}

double WaterPull(double Deep, double Speed)
{
	// half the density, the breadth of two legs and then of a man, and the square of how fast it goes
	const double D = std::clamp(Deep, 0.0, 1.8);
	const double Broad = 0.26 + 0.16 * std::min(1.0, D / 0.9);
	return 0.5 * 1.1 * Broad * D * Speed * Speed;
}
}  // namespace TD::Rope
