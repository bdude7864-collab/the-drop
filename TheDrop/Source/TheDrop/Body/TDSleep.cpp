// THE DROP - sleeping at a camp and worn-out eyes. See TDSleep.h.
#include "TDSleep.h"

#include <algorithm>
#include <cmath>

namespace TD::Body
{
namespace
{
	double ClampRange(double V, double Lo, double Hi)
	{
		if (!std::isfinite(V))
		{
			return Lo;
		}
		return V < Lo ? Lo : (V > Hi ? Hi : V);
	}

	double Smooth01(double T)
	{
		const double C = ClampRange(T, 0.0, 1.0);
		return C * C * (3.0 - 2.0 * C);
	}
} // namespace

bool MaySleep(const SleepSituation& In, SleepRefusal* OutWhy)
{
	const auto Set = [OutWhy](SleepRefusal R)
	{
		if (OutWhy != nullptr)
		{
			*OutWhy = R;
		}
		return R == SleepRefusal::None;
	};

	if (!In.bSafeOnFeet)
	{
		return Set(SleepRefusal::Unsafe);
	}
	if (!In.bMissionAllows)
	{
		return Set(SleepRefusal::MissionWaiting);
	}
	const double Awake = std::isfinite(In.AwakeHours) ? In.AwakeHours : 0.0;
	const double Sleepy = std::isfinite(In.Sleepiness) ? In.Sleepiness : 0.0;
	if (Awake < 6.0 && Sleepy < 0.3)
	{
		return Set(SleepRefusal::NotTired);
	}
	const double Fear = std::isfinite(In.Fear) ? In.Fear : 1.0;
	if (Fear >= 0.2)
	{
		return Set(SleepRefusal::Frightened);
	}
	const double GlimDist = std::isfinite(In.NearestAwakeGlimMetres) ? In.NearestAwakeGlimMetres : 1e9;
	if (GlimDist <= 40.0)
	{
		return Set(SleepRefusal::GlimNear);
	}
	return Set(SleepRefusal::None);
}

const char* SleepRefusalText(SleepRefusal Why)
{
	switch (Why)
	{
	case SleepRefusal::None: return "ok";
	case SleepRefusal::Unsafe: return "not on safe ground";
	case SleepRefusal::MissionWaiting: return "people are waiting for him";
	case SleepRefusal::NotTired: return "not tired enough yet";
	case SleepRefusal::Frightened: return "too frightened to sleep";
	case SleepRefusal::GlimNear: return "an awake Glim is within 40 m";
	default: return "cannot sleep";
	}
}

double SleepHoursFor(double AwakeHours, double Sleepiness)
{
	const double Awake = ClampRange(AwakeHours, 0.0, 72.0);
	const double Sleepy = ClampRange(Sleepiness, 0.0, 1.0);
	// In TD::Body::Tired::Pass(Hours, true), AwakeHours drops by 2 * Hours and Sleepiness is (AwakeHours - 14) / 10.
	// Repaying AwakeHours * 0.5 (and at least 5 * Sleepiness) brings Sleepiness to 0 and clears fatigue, capped at 8 h.
	const double Needed = (std::max)(Awake * 0.5, Sleepy * 5.0);
	return ClampRange(Needed, 1.0, 8.0);
}

std::string FormatSleepHoursLine(double Hours)
{
	int Whole = static_cast<int>(std::lround(ClampRange(Hours, 1.0, 8.0)));
	if (Whole < 1) { Whole = 1; }
	if (Whole > 8) { Whole = 8; }
	switch (Whole)
	{
	case 1: return "One hour.";
	case 2: return "Two hours.";
	case 3: return "Three hours.";
	case 4: return "Four hours.";
	case 5: return "Five hours.";
	case 6: return "Six hours.";
	case 7: return "Seven hours.";
	default: return "Eight hours.";
	}
}

double BlinkIntervalSeconds(double ScaledBlur)
{
	const double B = ClampRange(ScaledBlur, 0.0, 1.0);
	const double T = ClampRange((B - 0.1) / 0.9, 0.0, 1.0);
	return 12.0 - 8.0 * T;
}

double BlinkDurationSeconds(double ScaledBlur)
{
	const double B = ClampRange(ScaledBlur, 0.0, 1.0);
	const double T = ClampRange((B - 0.1) / 0.9, 0.0, 1.0);
	return 0.35 + 0.55 * T;
}

double SleepLidClosureAt(double ElapsedSeconds)
{
	if (!std::isfinite(ElapsedSeconds) || ElapsedSeconds <= 0.0)
	{
		return 0.0;
	}
	if (ElapsedSeconds < SleepCloseSeconds)
	{
		// A heavy, drowsy close: an initial droop that settles shut at 1.5 s.
		const double U = ElapsedSeconds / SleepCloseSeconds;
		const double S = Smooth01(U);
		return ClampRange(S + 0.08 * std::sin(3.14159265358979323846 * U) * (1.0 - U), 0.0, 1.0);
	}
	if (ElapsedSeconds < SleepCloseSeconds + SleepBlackSeconds)
	{
		return 1.0;
	}
	if (ElapsedSeconds < SleepTotalSeconds)
	{
		const double U = (ElapsedSeconds - (SleepCloseSeconds + SleepBlackSeconds)) / SleepOpenSeconds;
		return 1.0 - Smooth01(U);
	}
	return 0.0;
}

double SleepCaptionOpacityAt(double ElapsedSeconds)
{
	const double BlackStart = SleepCloseSeconds;
	const double BlackEnd = SleepCloseSeconds + SleepBlackSeconds;
	if (!std::isfinite(ElapsedSeconds) || ElapsedSeconds <= BlackStart + 0.15 || ElapsedSeconds >= BlackEnd - 0.10)
	{
		return 0.0;
	}
	const double In = Smooth01((ElapsedSeconds - (BlackStart + 0.15)) / 0.45);
	const double Out = 1.0 - Smooth01((ElapsedSeconds - (BlackEnd - 0.60)) / 0.50);
	return ClampRange((std::min)(In, Out), 0.0, 1.0);
}

double SleepMuffleAt(double ElapsedSeconds)
{
	if (!std::isfinite(ElapsedSeconds) || ElapsedSeconds <= 0.0 || ElapsedSeconds >= SleepTotalSeconds)
	{
		return 0.0;
	}
	if (ElapsedSeconds < SleepCloseSeconds)
	{
		return Smooth01(ElapsedSeconds / SleepCloseSeconds);
	}
	if (ElapsedSeconds < SleepCloseSeconds + SleepBlackSeconds)
	{
		return 1.0;
	}
	return 1.0 - Smooth01((ElapsedSeconds - (SleepCloseSeconds + SleepBlackSeconds)) / SleepOpenSeconds);
}

void TiredEyes::Reset()
{
	bBlinking = false;
	bArmed = false;
	NextBlinkIn = 0.0;
	BlinkElapsed = 0.0;
	ActiveDuration = 0.5;
}

void TiredEyes::TriggerBlinkNow(double ScaledBlur)
{
	const double B = ClampRange(ScaledBlur, 0.05, 1.0);
	bBlinking = true;
	bArmed = true;
	BlinkElapsed = 0.0;
	ActiveDuration = BlinkDurationSeconds(B);
	NextBlinkIn = BlinkIntervalSeconds(B);
}

EyeOutput TiredEyes::Tick(double Dt, const EyeInput& In)
{
	EyeOutput Out;
	const double Scale = ClampRange(In.MotionScale, 0.0, 1.0);
	const double Raw = ClampRange(In.RawBlur, 0.0, 1.0);
	const double Blur = ClampRange(Raw * Scale, 0.0, 1.0);
	Out.EffectiveBlur = Blur;

	if (Blur <= 0.005)
	{
		Reset();
		return Out;
	}

	const bool bSuppressed = In.bFalling || In.bClimbingEdge || In.bAiming;
	if (bSuppressed)
	{
		bBlinking = false;
		BlinkElapsed = 0.0;
		if (!bArmed)
		{
			bArmed = true;
			NextBlinkIn = BlinkIntervalSeconds(Blur);
		}
		else if (NextBlinkIn < 0.6)
		{
			NextBlinkIn = 0.6;
		}
		Out.LidClosure = 0.0;
		Out.bBlinking = false;
		return Out;
	}

	const double SafeDt = (std::isfinite(Dt) && Dt > 0.0) ? (std::min)(Dt, 60.0) : 0.0;
	const double Interval = BlinkIntervalSeconds(Blur);
	if (!bArmed)
	{
		bArmed = true;
		NextBlinkIn = Interval;
	}
	else if (!bBlinking && NextBlinkIn > Interval)
	{
		NextBlinkIn = Interval;
	}

	if (bBlinking)
	{
		BlinkElapsed += SafeDt;
		if (BlinkElapsed >= ActiveDuration)
		{
			bBlinking = false;
			BlinkElapsed = 0.0;
			NextBlinkIn = Interval;
		}
	}
	else
	{
		NextBlinkIn -= SafeDt;
		if (NextBlinkIn <= 0.0)
		{
			ActiveDuration = BlinkDurationSeconds(Blur);
			const double Overshoot = -NextBlinkIn;
			if (Overshoot < ActiveDuration)
			{
				bBlinking = true;
				BlinkElapsed = Overshoot;
			}
			else
			{
				NextBlinkIn = Interval;
			}
		}
	}

	const double RestDroop = 0.05 * Blur;
	if (!bBlinking)
	{
		Out.LidClosure = RestDroop;
		Out.bBlinking = false;
		return Out;
	}

	const double U = ClampRange(BlinkElapsed / (std::max)(ActiveDuration, 0.05), 0.0, 1.0);
	const double Peak = 0.68 + 0.30 * Blur;
	double Wave = 0.0;
	if (U < 0.42)
	{
		Wave = Smooth01(U / 0.42);
	}
	else if (U < 0.54)
	{
		Wave = 1.0;
	}
	else
	{
		Wave = 1.0 - Smooth01((U - 0.54) / 0.46);
	}
	Out.LidClosure = ClampRange(RestDroop + (Peak - RestDroop) * Wave, 0.0, 1.0);
	Out.bBlinking = true;
	return Out;
}
} // namespace TD::Body
