// THE DROP - see TDCold.h. Drafted by Qwen on the second laptop, checked against unreal/RopeTests/test_cold.cpp and mended by Claude (Dec 22, 2026).
// UTDColdComponent feeds it.
#include "TDCold.h"

#include <algorithm>
#include <cmath>

namespace TD::Body
{
void Cold::Tick(double Dt, const ColdPlace& Place)
{
	if (!std::isfinite(Dt) || Dt <= 0.0)
	{
		return;
	}

	double Time = (std::min)(3600.0, Dt);
	RestSecs += Time;

	while (RestSecs + 1e-9 >= 0.25)
	{
		StepOnce(Place);
		RestSecs -= 0.25;
		if (RestSecs < 0.0 && RestSecs > -1e-9)
		{
			RestSecs = 0.0;
		}
	}
}

double Cold::GetCore() const
{
	return ClampDouble(CoreC, 33.0, 37.0);
}

double Cold::GetWet() const
{
	return ClampDouble(Wet, 0.0, 1.0);
}

ColdStage Cold::GetStage() const
{
	return Stage;
}

double Cold::GetShiver() const
{
	return ClampDouble(Shiver, 0.0, 1.0);
}

double Cold::GetShake() const
{
	const double Pi = 3.14159265358979323846;
	uint64_t PhaseSteps = StepCount % 28;
	double PhaseSecs = static_cast<double>(PhaseSteps) * 0.25;
	double Wave = 0.7 + 0.3 * std::sin(2.0 * Pi * PhaseSecs / 7.0);
	return ClampDouble(GetShiver() * Wave, 0.0, 1.0);
}

double Cold::GetHandTime() const
{
	double D = CoreC + 0.08 * Tolerance;
	double X1 = ClampDouble((36.0 - D) / 2.0, 0.0, 1.0);
	double X2 = ClampDouble((36.4 - D) / 0.4, 0.0, 1.0);
	double Result = 1.0 + 1.5 * X1 + 0.25 * Wet * X2;
	return ClampDouble(Result, 1.0, 2.75);
}

double Cold::GetRopeSpeed() const
{
	double D = CoreC + 0.08 * Tolerance;
	double X = ClampDouble((35.6 - D) / 1.6, 0.0, 1.0);
	return ClampDouble(1.0 - 0.45 * X, 0.55, 1.0);
}

void Cold::SetTolerance(int Level)
{
	if (Level < 0)
	{
		Tolerance = 0;
	}
	else if (Level > 5)
	{
		Tolerance = 5;
	}
	else
	{
		Tolerance = Level;
	}
}

int Cold::GetTolerance() const
{
	return Tolerance;
}

bool Cold::TakeNews(ColdStage& Out)
{
	if (!bHasNews)
	{
		return false;
	}

	const std::size_t Which = static_cast<std::size_t>(NewsStage);
	const bool bToldLast = bHasLastGiven && NewsStage == LastGivenStage;
	if (bToldLast || (bGiven[Which] && StepCount - GivenAt[Which] < 480))
	{
		bHasNews = false;
		return false;
	}

	Out = NewsStage;
	bHasNews = false;
	bHasLastGiven = true;
	LastGivenStage = NewsStage;
	GivenAt[Which] = StepCount;
	bGiven[Which] = true;
	return true;
}

ColdSave Cold::Save() const
{
	ColdSave S;
	S.CoreC = ClampDouble(CoreC, 33.0, 37.0);
	S.Wet = ClampDouble(Wet, 0.0, 1.0);
	return S;
}

void Cold::Load(const ColdSave& From)
{
	double C = SanitizeFinite(From.CoreC, 37.0);
	C = ClampDouble(C, 33.0, 37.0);
	double W = SanitizeFinite(From.Wet, 0.0);
	W = ClampDouble(W, 0.0, 1.0);
	CoreC = C;
	Wet = W;
	RestSecs = 0.0;
	StepCount = 0;
	Shiver = AimShiver(C + 0.08 * Tolerance);
	Stage = StageFromCore(C);
	bHasNews = false;
	bHasLastGiven = false;
	for (bool& bTold : bGiven)
	{
		bTold = false;
	}
}

void Cold::Reset()
{
	CoreC = 37.0;
	Wet = 0.0;
	RestSecs = 0.0;
	StepCount = 0;
	Shiver = AimShiver(37.0 + 0.08 * Tolerance);
	Stage = StageFromCore(37.0);
	bHasNews = false;
	bHasLastGiven = false;
	for (bool& bTold : bGiven)
	{
		bTold = false;
	}
}

double Cold::ClampDouble(double Value, double Min, double Max) const
{
	if (!std::isfinite(Value))
	{
		if (Value > 0.0)
		{
			return Max;
		}
		if (Value < 0.0)
		{
			return Min;
		}
		return Min;
	}
	return (std::max)(Min, (std::min)(Max, Value));
}

double Cold::SanitizeFinite(double Value, double Default) const
{
	if (std::isfinite(Value))
	{
		return Value;
	}
	return Default;
}

double Cold::AimShiver(double D) const
{
	if (D >= 36.6)
	{
		return 0.0;
	}
	if (D >= 35.4)
	{
		return (36.6 - D) / 1.2;
	}
	if (D >= 34.8)
	{
		return 1.0;
	}
	if (D >= 33.5)
	{
		return 1.0 - (34.8 - D) * (0.7 / 1.3);
	}
	return 0.3;
}

ColdStage Cold::StageFromCore(double C) const
{
	double B = 0.08 * Tolerance;
	if (C < 34.6 - B)
	{
		return ColdStage::Failing;
	}
	if (C < 35.6 - B)
	{
		return ColdStage::Clumsy;
	}
	if (C < 36.4 - B)
	{
		return ColdStage::Shivering;
	}
	return ColdStage::Fine;
}

double Cold::BorderForStage(ColdStage S) const
{
	double B = 0.08 * Tolerance;
	switch (S)
	{
	case ColdStage::Shivering:
		return 36.4 - B;
	case ColdStage::Clumsy:
		return 35.6 - B;
	case ColdStage::Failing:
		return 34.6 - B;
	default:
		return 100.0;
	}
}

void Cold::NoteStageChange(ColdStage NewStage)
{
	bHasNews = true;
	NewsStage = NewStage;
}

void Cold::StepOnce(const ColdPlace& Place)
{
	double AirC = SanitizeFinite(Place.AirC, 9.0);
	AirC = ClampDouble(AirC, -20.0, 40.0);
	double WindKmh = SanitizeFinite(Place.WindKmh, 0.0);
	WindKmh = ClampDouble(WindKmh, 0.0, 120.0);
	double WaterCm = SanitizeFinite(Place.WaterCm, 0.0);
	double Effort = SanitizeFinite(Place.Effort, 0.0);
	Effort = ClampDouble(Effort, 0.0, 1.0);
	bool bRain = Place.bRain;
	bool bStove = Place.bStove;
	double S = ClampDouble(WaterCm / 150.0, 0.0, 1.0);

	if (S > 0.0)
	{
		if (Wet < S)
		{
			Wet = (std::min)(S, Wet + 0.25 / 20.0);
		}
	}
	else if (bRain)
	{
		if (Wet < 0.8)
		{
			Wet = (std::min)(0.8, Wet + 0.25 / 600.0);
		}
	}
	else
	{
		double DryRate = bStove ? (0.25 / 900.0) : (0.25 / 3600.0);
		Wet = (std::max)(0.0, Wet - DryRate);
	}
	Wet = ClampDouble(Wet, 0.0, 1.0);

	double A = ClampDouble((20.0 - AirC) / 11.0, 0.0, 2.0);
	double LossWater = S * 2.0 / 600.0;
	double LossAir = (1.0 - S) * Wet * A * (1.0 + WindKmh / 30.0) * 2.0 / 2400.0;
	double Loss = LossWater + LossAir;

	double Gain = Effort * 2.0 / 2400.0;
	if (bStove && S == 0.0)
	{
		Gain += 2.0 / 300.0;
	}
	Gain += 2.0 / 6000.0;

	double NewCore = CoreC + (Gain - Loss) * 0.25;
	NewCore = ClampDouble(NewCore, 33.0, 37.0);
	CoreC = NewCore;

	ColdStage OldStage = Stage;
	ColdStage Desired = StageFromCore(CoreC);
	if (static_cast<int>(Desired) > static_cast<int>(Stage))
	{
		Stage = Desired;
	}
	else if (static_cast<int>(Desired) < static_cast<int>(Stage))
	{
		double Border = BorderForStage(Stage);
		if (CoreC >= Border + 0.2)
		{
			Stage = static_cast<ColdStage>(static_cast<int>(Stage) - 1);
		}
	}

	++StepCount;

	if (Stage != OldStage)
	{
		NoteStageChange(Stage);
	}

	double D = CoreC + 0.08 * Tolerance;
	double Aim = AimShiver(D);
	double MaxStep = 0.025;
	if (Shiver < Aim)
	{
		Shiver = (std::min)(Aim, Shiver + MaxStep);
	}
	else if (Shiver > Aim)
	{
		Shiver = (std::max)(Aim, Shiver - MaxStep);
	}
	Shiver = ClampDouble(Shiver, 0.0, 1.0);
}
} // namespace TD::Body
