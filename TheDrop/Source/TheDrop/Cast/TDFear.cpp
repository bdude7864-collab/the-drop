// THE DROP - how frightened somebody is. See TDFear.h.
#include "TDFear.h"

#include <algorithm>
#include <cmath>

namespace TD::Cast
{
namespace
{
constexpr double FearTenth = 2.302585;       // e to the minus this is a tenth

double FearClamp(double V) { return std::isfinite(V) ? (std::min)((std::max)(V, 0.0), 1.0) : 0.0; }

// 0 at Far and beyond, 1 at Near and closer, with soft ends.
double FearNear(double Metres, double Near, double Far)
{
	const double U = FearClamp((Far - Metres) / (std::max)(Far - Near, 1e-3));
	return U * U * (3.0 - 2.0 * U);
}

double FearFades(double SecondsAgo, double Seconds)
{
	return std::isfinite(SecondsAgo) ? std::exp(-FearTenth * (std::max)(SecondsAgo, 0.0) / (std::max)(Seconds, 1e-3)) : 0.0;
}

// How much it frightens somebody who only hears it.
double FearHeard(const FearInput& In, const FearSpec& Spec)
{
	if (!std::isfinite(In.GlimMetres) || In.GlimMetres < 0.0)
	{
		return 0.0;
	}
	const double Near = FearNear(In.GlimMetres, Spec.NearMetres, Spec.HeardMetres * (In.bGlimCharges ? Spec.RunsHeard : 1.0));
	return Spec.HeardMost * Near * (In.bGlimCharges ? Spec.RunsHeard : In.bGlimHunts ? 1.3 : 1.0);
}
} // namespace

bool HearsGlim(const FearInput& In, const FearSpec& Spec)
{
	return FearHeard(In, Spec) > 0.08;
}

bool SeesGlim(const FearInput& In, const FearSpec& Spec)
{
	if (!In.bGlimInSight || !std::isfinite(In.GlimMetres) || In.GlimMetres < 0.0 || In.GlimMetres >= Spec.SeenMetres)
	{
		return false;
	}
	return !(std::fabs(In.GlimDegrees) > Spec.SideDegrees) || In.GlimMetres < Spec.FeltMetres || In.GlimHeardSeconds >= Spec.RoundSeconds * (In.bGlimCharges ? 0.5 : 1.0);
}

double FearOf(const FearInput& In, const FearSpec& Spec)
{
	double Glim = 0.0;
	if (std::isfinite(In.GlimMetres) && In.GlimMetres >= 0.0)
	{
		if (SeesGlim(In, Spec))
		{
			// seen at all it is a shock, however far away it stands
			Glim = 0.30 + 0.62 * FearNear(In.GlimMetres, Spec.NearMetres, Spec.SeenMetres);
			Glim += In.bGlimHunts ? 0.12 : 0.0;
			Glim = In.bGlimCharges ? (std::max)(Glim, Spec.ChargeLeast) : Glim;
		}
		else
		{
			Glim = FearHeard(In, Spec);
		}
	}
	double Shot = 0.0;
	if (std::isfinite(In.ShotMetres) && In.ShotMetres >= 0.0)
	{
		Shot = Spec.ShotMost * (0.35 + 0.65 * FearNear(In.ShotMetres, 6.0, Spec.ShotMetres)) * FearFades(In.ShotSecondsAgo, Spec.LoudSeconds);
		Shot = In.ShotMetres < Spec.ShotMetres ? Shot : 0.0;
	}
	const double Loud = FearClamp(In.Loud) * FearFades(In.LoudSecondsAgo, Spec.LoudSeconds);
	// more than one thing at once is worse than the worst of them, and never more than all there is
	return 1.0 - (1.0 - FearClamp(Glim)) * (1.0 - FearClamp(Shot)) * (1.0 - FearClamp(Loud));
}

void Fear::Tick(double Dt, double Threat)
{
	if (!(Dt > 0.0) || !std::isfinite(Dt))
	{
		return;
	}
	Threat = FearClamp(Threat);
	Since += Dt;
	const double More = Threat - Level;
	if (More > Spec.StartleAt && Since > Spec.StartleAgainSeconds)
	{
		Started = (std::min)(1.0, 0.35 + More);
		Since = 0.0;
	}
	const double Seconds = More > 0.0 ? Spec.RiseSeconds : Spec.CalmSeconds;
	Level += More * (1.0 - std::exp(-FearTenth * Dt / (std::max)(Seconds, 1e-3)));
}

void Fear::Hold(double At)
{
	Level = FearClamp(At);
}

double Fear::TakeStartle()
{
	const double Out = Started;
	Started = 0.0;
	return Out;
}
} // namespace TD::Cast
