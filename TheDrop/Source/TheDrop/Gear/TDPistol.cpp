// THE DROP - the pistol. See TDPistol.h.
#include "TDPistol.h"

#include <algorithm>
#include <cmath>

namespace TD::Gear
{
void Pistol::Draw()
{
	if (State == PistolState::Holstered)
	{
		State = PistolState::Drawing;
		Timer = Spec.DrawSeconds;
	}
}

void Pistol::Holster()
{
	State = PistolState::Holstered;
	Pending = 0;
	Timer = 0.0;
	Kick = 0.0;
}

FireResult Pistol::Fire()
{
	if (State != PistolState::Ready)
	{
		return FireResult::NotReady;
	}
	if (Cycle > 0.0)
	{
		return FireResult::TooSoon;
	}
	if (Magazine <= 0)
	{
		return FireResult::Empty;
	}
	--Magazine;
	Cycle = Spec.FireInterval;
	Kick += Spec.KickDegrees;
	return FireResult::Fired;
}

int Pistol::StartReload(int SpareRounds)
{
	if (State != PistolState::Ready || SpareRounds <= 0 || Magazine >= Spec.MagazineSize)
	{
		return 0;
	}
	Pending = (std::min)(SpareRounds, Spec.MagazineSize - Magazine);
	State = PistolState::Reloading;
	Timer = Spec.ReloadSeconds;
	return Pending;
}

int Pistol::Tick(double Dt)
{
	Dt = (std::max)(0.0, Dt);
	Cycle = (std::max)(0.0, Cycle - Dt);
	Kick = (std::max)(0.0, Kick - Spec.SettlePerSecond * Dt);
	if (State != PistolState::Drawing && State != PistolState::Reloading)
	{
		return 0;
	}
	Timer -= Dt;
	if (Timer > 0.0)
	{
		return 0;
	}
	int Loaded = 0;
	if (State == PistolState::Reloading)
	{
		Loaded = Pending;
		Magazine += Pending;
		Pending = 0;
	}
	State = PistolState::Ready;
	Timer = 0.0;
	return Loaded;
}

void Pistol::SetMagazine(int Rounds)
{
	Magazine = std::clamp(Rounds, 0, Spec.MagazineSize);
}

double Pistol::ReloadProgress() const
{
	return State == PistolState::Reloading && Spec.ReloadSeconds > 0.0 ? std::clamp(1.0 - Timer / Spec.ReloadSeconds, 0.0, 1.0) : 0.0;
}

double Pistol::DrawProgress() const
{
	if (State != PistolState::Drawing)
	{
		return State == PistolState::Holstered ? 0.0 : 1.0;
	}
	return Spec.DrawSeconds > 0.0 ? std::clamp(1.0 - Timer / Spec.DrawSeconds, 0.0, 1.0) : 1.0;
}

double Pistol::Spread(bool bCanSeeSights, bool bWinded) const
{
	double Sway = Spec.SwayDegrees;
	if (!bCanSeeSights && !Spec.bGlowSights)
	{
		Sway *= Spec.DarkSway;
	}
	if (bWinded)
	{
		Sway *= Spec.WindedSway;
	}
	return Sway + Kick;
}

bool ShotHitsBody(const double O[3], const double D[3], const double A[3], const double B[3], double Radius, double MaxDist,
	double& OutDist)
{
	// closest approach of the shot (a segment O .. O + D * MaxDist) and the body's axis (the segment A .. B)
	const double U[3] = {D[0] * MaxDist, D[1] * MaxDist, D[2] * MaxDist};
	const double V[3] = {B[0] - A[0], B[1] - A[1], B[2] - A[2]};
	const double W[3] = {O[0] - A[0], O[1] - A[1], O[2] - A[2]};
	auto Dot = [](const double* P, const double* Q) { return P[0] * Q[0] + P[1] * Q[1] + P[2] * Q[2]; };
	const double a = Dot(U, U), b = Dot(U, V), c = Dot(V, V), d = Dot(U, W), e = Dot(V, W);
	const double Den = a * c - b * b;
	double s = Den > 1e-12 ? std::clamp((b * e - c * d) / Den, 0.0, 1.0) : 0.0;
	double t = c > 1e-12 ? std::clamp((b * s + e) / c, 0.0, 1.0) : 0.0;
	s = a > 1e-12 ? std::clamp((b * t - d) / a, 0.0, 1.0) : 0.0;   // the shot's nearest point to that point of the axis
	const double P[3] = {W[0] + U[0] * s - V[0] * t, W[1] + U[1] * s - V[1] * t, W[2] + U[2] * s - V[2] * t};
	if (Dot(P, P) > Radius * Radius)
	{
		return false;
	}
	OutDist = s * MaxDist;
	return true;
}
}
