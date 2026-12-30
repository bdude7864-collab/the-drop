// THE DROP - the mine breathes, see the header.
#include "TDShaftBreath.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission
{
namespace
{
double Smooth31(double A, double B, double X)
{
	const double T = std::clamp((X - A) / (B - A), 0.0, 1.0);
	return T * T * (3.0 - 2.0 * T);
}
}  // namespace

ShaftBreath::ShaftBreath(std::vector<Beam> InBeams, double InBottom) : Beams(std::move(InBeams)), Bottom(InBottom) {}

void ShaftBreath::Turn()
{
	if (Now != Phase::Out) { return; }
	Now = Phase::Still;
	Clock = 0.0;
}

void ShaftBreath::Again()
{
	Now = Phase::Still;
	Clock = Step = 0.0;
}

void ShaftBreath::Tick(double Dt)
{
	Step = std::max(0.0, Dt);
	Clock += Step;
	All += Step;
	if (Now == Phase::Still && Clock >= StillFor) { Clock -= StillFor; Now = Phase::In; }
	if (Now == Phase::In && Clock >= InFor) { Clock -= InFor; Now = Phase::Spent; }
}

double ShaftBreath::GetWind() const
{
	const double Gust = 0.6 * std::sin(1.7 * All) + 0.4 * std::sin(3.9 * All + 1.0);
	switch (Now)
	{
	case Phase::Out: return 2.4 + 0.4 * std::sin(0.31 * All) + 0.15 * Gust;
	case Phase::Still: return 2.4 * (1.0 - Smooth31(0.0, 4.5, Clock));
	case Phase::In:
	{
		const double Hard = Smooth31(0.0, 12.0, Clock) * (1.0 - 0.75 * Smooth31(InFor - 9.0, InFor, Clock));
		return -Hard * (13.0 + 3.0 * Gust);
	}
	case Phase::Spent: return -3.25 * (1.0 - 0.75 * Smooth31(0.0, 14.0, Clock));
	}
	return 0.0;
}

double ShaftBreath::GetLean() const
{
	// it weighs next to nothing: one metre a second holds it up
	const double W = GetWind();
	return std::clamp((W - 0.55) / 0.55, -1.0, 1.0);
}

double ShaftBreath::GetPush() const
{
	const double W = GetWind();
	return 0.5 * 1.22 * 0.85 * W * std::fabs(W);
}

double ShaftBreath::GetNote() const { return Now == Phase::In ? Smooth31(2.0, 8.0, -GetWind()) : 0.0; }

double ShaftBreath::FallenFor(int I) const
{
	const double After = Beams[static_cast<size_t>(I)].After;
	if (Now == Phase::In) { return Clock - After; }
	return Now == Phase::Spent ? InFor + Clock - After : -1.0;
}

double ShaftBreath::GetBeamDepth(int I) const
{
	const double T = FallenFor(I), D = Beams[static_cast<size_t>(I)].Depth;
	return T <= 0.0 ? D : std::min(Bottom, D + 0.5 * 9.0 * T * T);       // a little less than free: it turns over and knocks
}

bool ShaftBreath::IsLoose(int I) const { return FallenFor(I) > 0.0; }
bool ShaftBreath::IsDown(int I) const { return IsLoose(I) && GetBeamDepth(I) >= Bottom; }

bool ShaftBreath::CameThrough(double From, double To) const
{
	for (int I = 0; I < GetCount(); ++I)
	{
		const double T = FallenFor(I), D = Beams[static_cast<size_t>(I)].Depth;
		if (T <= 0.0) { continue; }
		const double Was = D + 4.5 * std::pow(std::max(0.0, T - Step), 2.0), Is = D + 4.5 * T * T;
		if (Is >= From && Was <= To && Was < Bottom) { return true; }
	}
	return false;
}
}  // namespace TD::Mission
