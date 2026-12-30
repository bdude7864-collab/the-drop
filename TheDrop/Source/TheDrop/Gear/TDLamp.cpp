// THE DROP - head lamp model. See TDLamp.h.
#include "TDLamp.h"

#include <algorithm>
#include <cmath>

namespace TD::Gear
{
LampMode Lamp::Cycle()
{
	Mode = Mode == LampMode::Off ? LampMode::White : Mode == LampMode::White ? LampMode::Red : LampMode::Off;
	return Mode;
}

void Lamp::Tick(double Dt)
{
	if (Mode == LampMode::Off || !(Dt > 0.0))
	{
		return;
	}
	const double Life = Mode == LampMode::White ? Spec.CellSecondsWhite : Spec.CellSecondsRed;
	Charge = (std::max)(0.0, Charge - Dt / (std::max)(Life, 1.0));
}

double Lamp::Strength() const
{
	if (Mode == LampMode::Off || IsDead())
	{
		return 0.0;
	}
	if (Charge >= Spec.LowFraction)
	{
		return 1.0;
	}
	const double T = Charge / (std::max)(Spec.LowFraction, 1e-6);   // 1 at the start of the brown-out, 0 at empty
	return Spec.LowestOutput + (1.0 - Spec.LowestOutput) * T;
}

double Lamp::Lumens(double Time) const
{
	const double S = Strength();
	if (S <= 0.0)
	{
		return 0.0;
	}
	double Out = (Mode == LampMode::White ? Spec.WhiteLumens : Spec.RedLumens) * S;
	if (IsLow())
	{
		// a dying cell stutters: short dips, more of them the emptier it gets
		const double Depth = 1.0 - Charge / (std::max)(Spec.LowFraction, 1e-6);
		const double Wobble = std::sin(Time * 23.0) * std::sin(Time * 7.3 + 1.1) * std::sin(Time * 2.9 + 0.4);
		if (Wobble > 0.55 - 0.45 * Depth)
		{
			Out *= 0.35;
		}
	}
	return Out;
}

double Lamp::SecondsLeft() const
{
	const double Life = Mode == LampMode::Red ? Spec.CellSecondsRed : Spec.CellSecondsWhite;
	return Charge * Life;
}
} // namespace TD::Gear
