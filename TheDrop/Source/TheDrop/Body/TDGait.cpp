// THE DROP - how a body on foot moves the head. See TDGait.h.
#include "TDGait.h"

#include <algorithm>
#include <cmath>

namespace TD::Body::Gait
{
namespace
{
constexpr double GaitTwoPi = 6.283185307179586;
constexpr double GaitEuler = 2.718281828459045;

// First-order ease of A toward Target: quicker on the way down than on the way up.
void EaseToward(double& A, double Target, double Dt, double RiseSeconds, double FallSeconds)
{
	const double Tau = std::max(Target > A ? RiseSeconds : FallSeconds, 1e-3);
	A += (Target - A) * (1.0 - std::exp(-Dt / Tau));
}
} // namespace

double Cadence(double SpeedMps, Mode Gait)
{
	const double V = std::clamp(SpeedMps, 0.0, 6.0);
	const double Walk = (64.8 + 31.2 * std::min(V, 2.5)) / 60.0;   // 96 steps/min at 1 m/s, 112 at 1.5 m/s
	switch (Gait)
	{
	case Mode::Jog:
		return (140.0 + 6.0 * V) / 60.0;   // 160 steps/min at 3.3 m/s
	case Mode::Crouch:
		return 1.1 * Walk;                 // bent knees: shorter, quicker steps
	case Mode::Walk:
	default:
		return Walk;
	}
}

void SpringStep(double& X, double& V, double Target, double Omega, double Dt)
{
	if (!(Dt > 0.0) || !(Omega > 0.0))
	{
		return;
	}
	// x(t) = Target + (D + (V + Omega D) t) e^(-Omega t), with D the distance from Target at the start.
	const double D = X - Target;
	const double K = V + Omega * D;
	const double Decay = std::exp(-Omega * Dt);
	X = Target + (D + K * Dt) * Decay;
	V = (V - Omega * K * Dt) * Decay;
}

int HeadMotion::Step(double Dt, double SpeedMps, Mode Gait, bool bOnGround)
{
	if (!(Dt > 0.0))
	{
		return 0;
	}
	Dt = std::min(Dt, 0.25);   // a hitch doesn't skip through steps
	const double V = std::max(0.0, SpeedMps);
	const bool bStepping = bOnGround && V >= T.MinSpeed;

	// How far the real head travels at this speed and in this gait.
	double TargetUp = 0.0;
	double TargetSway = 0.0;
	double TargetRoll = 0.0;
	if (bStepping)
	{
		const double SwayShare = std::min(1.0, V / std::max(T.SwayFullSpeed, 1e-3));
		switch (Gait)
		{
		case Mode::Jog:
			TargetUp = T.JogBounce * std::clamp(V / 2.5, 0.4, 1.0);
			TargetSway = T.SwayJog;
			TargetRoll = T.RollJog;
			break;
		case Mode::Crouch:
			TargetUp = T.CrouchShare * T.WalkDropPerMps * V;
			TargetSway = T.SwayWalk * SwayShare;
			TargetRoll = T.RollWalk * SwayShare;
			break;
		case Mode::Walk:
		default:
			TargetUp = T.WalkDropPerMps * V;
			TargetSway = T.SwayWalk * SwayShare;
			TargetRoll = T.RollWalk * SwayShare;
			break;
		}
	}
	EaseToward(AmpUp, TargetUp, Dt, T.RiseSeconds, T.FallSeconds);
	EaseToward(AmpSway, TargetSway, Dt, T.RiseSeconds, T.FallSeconds);
	EaseToward(AmpRoll, TargetRoll, Dt, T.RiseSeconds, T.FallSeconds);

	// The feet keep stepping while the motion settles; in the air they don't. Standing still, the next walk
	// starts from mid-stance.
	int Strikes = 0;
	const bool bSettled = AmpUp < 0.01 && AmpSway < 0.01 && AmpRoll < 0.001;
	if (bOnGround && (bStepping || !bSettled))
	{
		StepPhase += Cadence(V, Gait) * Dt;
		while (StepPhase >= 1.0)
		{
			StepPhase -= 1.0;
			++Steps;
			if (bStepping)
			{
				++Strikes;
			}
		}
	}
	else if (bOnGround)
	{
		StepPhase = 0.5;
	}

	// Lowest at the strike and back to standing height over the stance leg; swaying over the stance foot, a full
	// side-to-side cycle every two steps (left foot first).
	const double Stride = 0.5 * (static_cast<double>(Steps % 2) + StepPhase);
	GaitUpCm = -0.5 * AmpUp * (1.0 + std::cos(GaitTwoPi * StepPhase)) * T.Scale;
	SwayRightCm = -0.5 * AmpSway * std::sin(GaitTwoPi * Stride) * T.Scale;
	RollDeg = -AmpRoll * std::sin(GaitTwoPi * Stride);

	SpringStep(LandX, LandV, 0.0, T.LandOmega, Dt);
	SpringStep(NodX, NodV, 0.0, T.LandOmega, Dt);
	SpringStep(CrouchX, CrouchV, CrouchTarget, T.CrouchOmega, Dt);
	return Strikes;
}

void HeadMotion::Land(double ImpactSpeedMps)
{
	const double V = std::max(0.0, ImpactSpeedMps);
	const double Dip = std::min(T.LandDipMax, std::max(0.0, V - T.LandMinSpeed) * T.LandDipPerMps);
	const double Nod = std::min(T.LandNodMax, std::max(0.0, V - T.LandNodMinSpeed) * T.LandNodPerMps);
	// A critically damped spring kicked from rest bottoms out at Kick / (Omega e), 1/Omega seconds later.
	LandV -= Dip * T.LandOmega * GaitEuler;
	NodV -= Nod * T.LandOmega * GaitEuler;
}
} // namespace TD::Body::Gait
