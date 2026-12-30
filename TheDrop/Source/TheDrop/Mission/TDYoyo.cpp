#include "Mission/TDYoyo.h"

#include <algorithm>
#include <cmath>

namespace TD::Yoyo
{
namespace
{
	constexpr double Gravity = 9.81, StepS = 1.0 / 480.0, InAtMost = 1.6;      // m/s at which rope can come in
	constexpr double Pi = 3.14159265358979323846;
}

void Load::Begin(const Setup& In)
{
	Has.Kg = std::clamp(In.Kg, 20.0, 300.0);
	Has.Rope = std::clamp(In.Rope, 5.0, 300.0);
	Has.EA = std::clamp(In.EA, 5000.0, 200000.0);
	Has.Damping = std::clamp(In.Damping, 0.0, 1.0);
	Taken = Up = Speed = Pull = Owed = 0.0;
}

double Load::GetRope() const { return std::max(1.0, Has.Rope - Taken); }

double Load::Stiffness() const { return Has.EA / GetRope(); }

double Load::GetStretch() const { return std::max(0.0, Taken - Up); }

double Load::GetPeriod() const { return 2.0 * Pi * std::sqrt(Has.Kg / Stiffness()); }

double Load::GetToLift() const { return IsOff() ? 0.0 : std::max(0.0, Has.Kg * Gravity / Stiffness() - Taken); }

double Load::GetBounce() const
{
	if (!IsOff()) { return 0.0; }
	const double Still = Taken - Has.Kg * Gravity / Stiffness(), W = std::sqrt(Stiffness() / Has.Kg);
	return std::hypot(Up - Still, Speed / W);
}

Feels Load::GetFeels() const
{
	const double B = GetBounce();
	return B > 0.75 ? Feels::Shaken : B > 0.38 ? Feels::Bounced : Feels::Calm;
}

void Load::TakeIn(double Metres)
{
	if (std::isfinite(Metres)) { Owed += Metres; }
}

void Load::Tick(double Dt)
{
	double Left = std::clamp(std::isfinite(Dt) ? Dt : 0.0, 0.0, 1.0);
	while (Left > 1e-9)
	{
		const double S = std::min(Left, StepS);
		Left -= S;
		double In = std::clamp(Owed, -InAtMost * S, InAtMost * S);
		In = std::clamp(In, -Taken, Has.Rope - 1.0 - Taken);
		Owed = (In == 0.0) ? 0.0 : Owed - In;
		Taken += In;
		const double K = Stiffness(), Longer = Taken - Up;
		Pull = 0.0;
		if (Longer > 0.0) { Pull = std::max(0.0, K * Longer + 2.0 * Has.Damping * std::sqrt(K * Has.Kg) * (In / S - Speed)); }
		if (Up <= 0.0 && Pull <= Has.Kg * Gravity) { Up = 0.0; Speed = 0.0; continue; }
		Speed += (Pull / Has.Kg - Gravity) * S;
		Up += Speed * S;
		if (Up < 0.0) { Up = 0.0; Speed = 0.0; }
	}
}
}  // namespace TD::Yoyo
