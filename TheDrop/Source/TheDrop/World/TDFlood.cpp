// THE DROP - see TDFlood.h. Written by Qwen 3.8 27b to our header and rules on Dec 23, 2026, corrected and shortened by us; tests: unreal/RopeTests/test_flood.cpp.
#include "TDFlood.h"

#include <algorithm>
#include <cmath>

namespace TD::World
{
namespace
{
constexpr double FloodLeastQuiet = 6.0;           // s
constexpr double FloodHolds = 90.0;               // s left of the quiet: from here on nobody holds it any more
constexpr double FloodLongestTick = 3600.0;       // s
constexpr std::uint64_t FloodModulo = 2147483647ULL;

double FloodSafe(double value, double usual, double least)
{
	return std::max(std::isfinite(value) ? value : usual, least);
}

bool FloodTake(int& pending)
{
	if (pending > 0)
	{
		--pending;
		return true;
	}
	return false;
}
} // namespace

double Flood::Draw()
{
	rngState = rngState * 48271ULL % FloodModulo;
	return 2.0 * static_cast<double>(rngState) / static_cast<double>(FloodModulo) - 1.0;
}

void Flood::Begin(const FloodPlan& Plan)
{
	const FloodPlan usual;
	*this = Flood();
	plan.BaseCm = FloodSafe(Plan.BaseCm, usual.BaseCm, 0.0);
	plan.PeakCm = FloodSafe(Plan.PeakCm, usual.PeakCm, plan.BaseCm);
	plan.QuietMinutes = FloodSafe(Plan.QuietMinutes, usual.QuietMinutes, 0.1);
	plan.RiseSeconds = FloodSafe(Plan.RiseSeconds, usual.RiseSeconds, 0.1);
	plan.CrestSeconds = FloodSafe(Plan.CrestSeconds, usual.CrestSeconds, 0.1);
	plan.FallSeconds = FloodSafe(Plan.FallSeconds, usual.FallSeconds, 0.1);
	plan.Spread = std::min(FloodSafe(Plan.Spread, usual.Spread, 0.0), 1.0);
	plan.Seed = Plan.Seed;
	rngState = Plan.Seed % FloodModulo == 0 ? 1 : Plan.Seed;
	EnterQuiet();
}

void Flood::EnterQuiet()
{
	const double q = Draw();
	const double h = Draw();
	phase = Phase::Quiet;
	phaseDuration = std::max(plan.QuietMinutes * 60.0 * (1.0 + plan.Spread * q), FloodLeastQuiet);
	topCm = plan.BaseCm + (plan.PeakCm - plan.BaseCm) * (1.0 + 0.5 * plan.Spread * h);
}

void Flood::Advance()
{
	phaseElapsed = 0.0;
	switch (phase)
	{
	case Phase::Quiet:
		phase = Phase::Rise;
		phaseDuration = plan.RiseSeconds;
		++pulses;
		++pendingStart;
		break;
	case Phase::Rise:
		phase = Phase::Crest;
		phaseDuration = plan.CrestSeconds;
		++pendingCrest;
		break;
	case Phase::Crest:
		phase = Phase::Fall;
		phaseDuration = plan.FallSeconds;
		break;
	case Phase::Fall:
		++pendingEnd;
		EnterQuiet();
		break;
	}
}

void Flood::Tick(double Dt)
{
	if (!std::isfinite(Dt) || Dt <= 0.0)
	{
		return;
	}
	double time = std::min(Dt, FloodLongestTick);
	while (time > 0.0)
	{
		if (phase == Phase::Quiet && held && phaseDuration - phaseElapsed > FloodHolds)
		{
			return;
		}
		phaseElapsed += time;
		if (phaseElapsed < phaseDuration)
		{
			return;
		}
		time = phaseElapsed - phaseDuration;
		Advance();
	}
}

void Flood::Hold(bool bHold)
{
	held = bHold;
}

void Flood::Bring(double InSeconds)
{
	if (phase == Phase::Quiet && std::isfinite(InSeconds))
	{
		phaseDuration = std::max(InSeconds, 0.0);
		phaseElapsed = 0.0;
	}
}

double Flood::GetLevel() const
{
	switch (phase)
	{
	case Phase::Quiet:
		return plan.BaseCm;

	case Phase::Rise:
	{
		double x = phaseElapsed / phaseDuration;
		double s = x * x * (3.0 - 2.0 * x);
		return plan.BaseCm + (topCm - plan.BaseCm) * s;
	}

	case Phase::Crest:
		return topCm;

	case Phase::Fall:
	{
		double x = phaseElapsed / phaseDuration;
		double oneMinusX = 1.0 - x;
		return plan.BaseCm + (topCm - plan.BaseCm) * oneMinusX * oneMinusX;
	}
	}

	return plan.BaseCm;
}

double Flood::GetSpeed() const
{
	switch (phase)
	{
	case Phase::Quiet:
	case Phase::Crest:
		return 0.0;

	case Phase::Rise:
	{
		double D = topCm - plan.BaseCm;
		double x = phaseElapsed / phaseDuration;
		return D * 6.0 * x * (1.0 - x) / phaseDuration;
	}

	case Phase::Fall:
	{
		double D = topCm - plan.BaseCm;
		double x = phaseElapsed / phaseDuration;
		return -2.0 * D * (1.0 - x) / phaseDuration;
	}
	}

	return 0.0;
}

FloodSign Flood::GetSign() const
{
	if (phase == Phase::Rise)
	{
		return FloodSign::Roar;
	}

	if (phase == Phase::Crest || phase == Phase::Fall)
	{
		return FloodSign::None;
	}

	const double remaining = std::max(phaseDuration - phaseElapsed, 0.0);
	if (remaining <= 8.0)
	{
		return FloodSign::Roar;
	}
	if (remaining <= 35.0)
	{
		return FloodSign::Breath;
	}
	if (remaining <= 90.0)
	{
		return FloodSign::Hush;
	}
	return FloodSign::None;
}

double Flood::GetToNext() const
{
	return phase == Phase::Quiet ? std::max(phaseDuration - phaseElapsed, 0.0) : 0.0;
}

int Flood::GetPulses() const
{
	return pulses;
}

bool Flood::TakeStart()
{
	return FloodTake(pendingStart);
}

bool Flood::TakeCrest()
{
	return FloodTake(pendingCrest);
}

bool Flood::TakeEnd()
{
	return FloodTake(pendingEnd);
}
} // namespace TD::World
