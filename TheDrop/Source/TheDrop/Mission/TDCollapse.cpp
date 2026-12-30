#include "TDCollapse.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission
{
namespace
{
constexpr double CollapsePi = 3.14159265358979323846;

double CollapseEase(double From, double To, double X)
{
	const double A = std::clamp((X - From) / (std::max)(To - From, 1e-6), 0.0, 1.0);
	return A * A * (3.0 - 2.0 * A);
}

// Two unrelated slow waves and a faint shudder on top: heavy, and it never repeats while it lasts. Stays within -1..1.
double CollapseWave(double T, double Hz, double Phase)
{
	return 0.60 * std::sin(2.0 * CollapsePi * Hz * T + Phase) + 0.30 * std::sin(2.0 * CollapsePi * Hz * 1.73 * T + Phase * 2.1 + 0.7)
		+ 0.10 * std::sin(2.0 * CollapsePi * 6.3 * T + Phase * 3.7);
}
}  // namespace

const std::vector<PowerStep>& PowerSteps()
{
	static const std::vector<PowerStep> Steps = {
		{0.00, 0.45},   // the lights brown out
		{0.22, 0.08},
		{0.80, 0.90},   // off
		{1.08, 0.30},   // on again, weaker
		{1.32, 0.96},   // off for longer: is that it?
		{1.95, 0.42},   // one last try
		{2.20, 1.00},   // and gone
	};
	return Steps;
}

double CollapseEnd(const CollapseTuning& T)
{
	return (std::max)({T.TremorSeconds, T.PushFrom + T.PushOut + T.PushBack, T.PowerFrom + PowerSteps().back().At + T.PowerLastRamp});
}

CollapseNow CollapseAt(double Seconds, const CollapseTuning& T)
{
	CollapseNow Now;
	if (Seconds <= 0.0)
	{
		return Now;
	}

	const double Strength = CollapseEase(0.0, T.TremorBuild, Seconds) * (1.0 - CollapseEase(T.TremorBuild + T.TremorHold, T.TremorSeconds, Seconds));
	Now.Pitch = T.PitchDeg * Strength * CollapseWave(Seconds, 0.95, 0.4);
	Now.Yaw = T.YawDeg * Strength * CollapseWave(Seconds, 0.70, 1.9);
	Now.Roll = T.RollDeg * Strength * CollapseWave(Seconds, 0.60, 0.0);
	Now.Right = T.RightCm * Strength * CollapseWave(Seconds, 0.80, 2.6);
	Now.Up = T.UpCm * Strength * CollapseWave(Seconds, 1.20, 1.2);

	const double Out = Seconds - T.PushFrom;
	const double Back = Out - T.PushOut;
	if (Out > 0.0 && Back <= 0.0)
	{
		Now.Push = std::sin(CollapsePi * Out / T.PushOut);
	}
	else if (Back > 0.0 && Back < T.PushBack)
	{
		Now.Push = -T.PushBackShare * std::sin(CollapsePi * Back / T.PushBack);
	}

	const double Power = Seconds - T.PowerFrom;
	const std::vector<PowerStep>& Steps = PowerSteps();
	for (size_t I = 0; I < Steps.size(); ++I)
	{
		if (Power < Steps[I].At)
		{
			break;
		}
		const double Ramp = I + 1 == Steps.size() ? T.PowerLastRamp : T.PowerRamp;
		const double Before = I == 0 ? 0.0 : Steps[I - 1].To;
		Now.Blackout = Before + (Steps[I].To - Before) * std::clamp((Power - Steps[I].At) / (std::max)(Ramp, 1e-6), 0.0, 1.0);
	}
	return Now;
}
}  // namespace TD::Mission
