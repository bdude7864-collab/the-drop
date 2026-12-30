#include "Mission/TDFeel.h"

#include <algorithm>
#include <cmath>

namespace TD::Feel
{
namespace
{
	constexpr double FastestHum = 2.0;               // m/s: more than that sounds no different
}

// The rebelay by the book. The knot with everything he has left. And the rest of it too fast.
std::vector<Beat> TheosWay()
{
	using D = Does;
	return {
		{D::Hangs, 3.0, 0.8}, {D::Slides, 16.0, 13.6}, {D::Hangs, 2.5, 13.6}, {D::Stands, 1.8, 13.6}, {D::Hangs, 3.5, 13.8}, {D::Stands, 1.6, 13.8}, {D::Hangs, 4.0, 14.6},
		{D::Slides, 66.0, 83.4}, {D::Hangs, 2.0, 83.4}, {D::Stands, 1.8, 83.4}, {D::Hangs, 7.0, 83.4}, {D::Stands, 1.2, 83.4}, {D::Hangs, 26.0, 83.4}, {D::Stands, 0.9, 83.4}, {D::Hangs, 5.0, 83.5},
		{D::Stands, 2.6, 84.2}, {D::Hangs, 6.0, 84.8}, {D::Slides, 27.0, FloorAt}};
}

void WayDown::Begin() { Begin(TheosWay()); }

void WayDown::Begin(const std::vector<Beat>& Other)
{
	Way = Other;
	At = 0;
	In = From = Down = Speed = Still = 0.0;
	bGone = true;
}

Does WayDown::GetDoes() const
{
	if (!bGone) { return Does::Waits; }
	return At < Way.size() ? Way[At].What : Does::Off;
}

void WayDown::Tick(double Dt)
{
	if (!bGone || !std::isfinite(Dt) || Dt <= 0.0) { Speed = 0.0; return; }
	const double Was = Down;
	double Left = Dt;
	while (Left > 0.0 && At < Way.size())
	{
		const Beat& B = Way[At];
		const double Long = std::max(0.05, B.Seconds), S = std::min(Left, Long - In);
		In += S;
		Left -= S;
		// he lets himself go and catches himself again: slow at both ends
		const double K = std::clamp(In / Long, 0.0, 1.0), Soft = std::min(0.45, 1.6 / Long);
		const double Top = 1.0 / (1.0 - Soft);
		const double Part = K < Soft ? 0.5 * Top * K * K / Soft : K > 1.0 - Soft ? 1.0 - 0.5 * Top * (1.0 - K) * (1.0 - K) / Soft : Top * (K - 0.5 * Soft);
		Down = From + (B.To - From) * Part;
		if (In >= Long - 1e-9) { Down = From = B.To; In = 0.0; ++At; }
	}
	Speed = (Down - Was) / Dt;
	const bool bMoves = GetDoes() == Does::Slides || GetDoes() == Does::Stands;
	Still = bMoves ? 0.0 : Still + Dt;
}

void WayDown::SkipTo(double To)
{
	if (!bGone) { Begin(); }
	for (int I = 0; I < 200000 && !IsDown() && Down < To - 1e-6; ++I) { Tick(0.05); }
	Speed = 0.0;
}

double WayDown::GetHum() const { return GetDoes() == Does::Slides ? std::sqrt(std::clamp(Speed / FastestHum, 0.0, 1.0)) : 0.0; }

double WayDown::GetNod() const
{
	if (GetDoes() != Does::Stands) { return 0.0; }
	const double S = std::sin(3.14159265358979323846 * std::clamp(In / std::max(0.05, Way[At].Seconds), 0.0, 1.0));
	return S * S;
}
}  // namespace TD::Feel
