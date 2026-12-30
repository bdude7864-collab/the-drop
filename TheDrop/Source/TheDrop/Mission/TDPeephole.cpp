// THE DROP - see TDPeephole.h.
#include "Mission/TDPeephole.h"

#include <algorithm>
#include <cmath>

namespace TD { namespace Peephole {

namespace
{
	double ClampPeep(double X, double A, double B) { return X < A ? A : X > B ? B : X; }
	double AnglePeep(double A) { A = std::fmod(A + 180.0, 360.0); return (A < 0.0 ? A + 360.0 : A) - 180.0; }
	constexpr double DegPeep = 57.29577951;
}

void Camera::Begin()
{
	*this = Camera();
	Now = Does::Comes;
}

bool Camera::CanSee(const Vec3& Him, double Thick, bool bLamp) const
{
	const Vec3 D = Him - At();
	const double Flat = std::hypot(D.X, D.Y), Far = std::hypot(Flat, D.Z);
	if (Far < 0.15) { return true; }
	if (std::fabs(AnglePeep(std::atan2(D.Y, D.X) * DegPeep - Turn)) > Half || std::fabs(std::atan2(-D.Z, Flat) * DegPeep - Down) > 0.95 * Half) { return false; }
	if (!bLamp && Far > Reaches) { return false; }
	// the pipe between them: how near to its middle the line passes
	const double T = ClampPeep(-(OffX * D.X + OffY * D.Y) / std::max(Flat * Flat, 1.0e-6), 0.0, 1.0);
	return std::hypot(OffX + D.X * T, OffY + D.Y * T) > 0.5 * Thick + 0.12;
}

void Camera::Tick(double Dt, const Vec3& Him, double Thick, bool bLamp, bool bShows)
{
	Clock += Dt;
	switch (Now)
	{
	case Does::Comes:
		Z = std::max(Stops, Z - 1.25 * Dt);
		if (Z <= Stops) { Now = Does::Looks; Clock = 0.0; }
		break;
	case Does::Looks:
	{
		// a bit, and a stop, and a bit
		const double Step = 0.5 * (1.0 - std::cos(std::min(1.0, std::fmod(Clock, 4.25) / 2.6) * 3.14159265));
		const double Goal = 200.0 + 45.0 * (std::floor(Clock / 4.25) + Step);
		Round += std::max(0.0, Goal - Turn);
		Turn = Goal;
		Down = 24.0 - 12.0 * std::cos(6.2831853 * Clock / 4.25);                 // it looks at the water, and at whoever hangs on the pipe right under it
		if (bHasSeen) { Now = Does::Stares; Clock = 0.0; }
		else if (Clock > OneRound) { Now = Does::Goes; Clock = 0.0; }
		break;
	}
	case Does::Stares:
	{
		const Vec3 D = Him - At();
		const double Want = std::atan2(D.Y, D.X) * DegPeep, Low = std::atan2(-D.Z, std::hypot(D.X, D.Y)) * DegPeep;
		Turn += ClampPeep(AnglePeep(Want - Turn), -30.0 * Dt, 30.0 * Dt);
		Down += ClampPeep(Low - Down, -18.0 * Dt, 18.0 * Dt);
		if (bShows && CanSee(Him, Thick, bLamp)) { bWasShown = true; }
		if (Clock > StaresFor + (bWasShown ? 4.0 : 0.0)) { Now = Does::Goes; Clock = 0.0; }
		break;
	}
	case Does::Goes:
		Z += (bHasSeen ? 2.6 : 1.25) * Dt;               // faster than it came
		if (Z > 18.0) { Now = Does::Gone; }
		break;
	default: break;
	}
	bSees = (Now == Does::Looks || Now == Does::Stares) && CanSee(Him, Thick, bLamp);
	SeenFor = bSees ? SeenFor + Dt : 0.0;
	if (SeenFor > Knows) { bHasSeen = true; }
}

// ------------------------------------------------------------------ lime
void Rims::Begin(unsigned Seed)
{
	All.clear();
	Clock = 0.0;
	unsigned S = Seed * 2654435761u + 7u;
	const auto Next = [&S]() { S ^= S << 13; S ^= S >> 17; S ^= S << 5; return static_cast<double>(S % 100003u) / 100003.0; };
	double At = 1.4;
	while (At < Lasts)
	{
		Rim R;
		R.In = At;
		const double Far = 0.75 + 2.6 * Next() * Next(), Way = 6.2831853 * Next();
		R.X = Far * std::cos(Way);
		R.Y = Far * std::sin(Way);
		R.Big = 0.10 + 0.32 * Next() * Next();
		All.push_back(R);
		At += 0.25 + 1.1 * Next();
	}
}

double Rims::Shakes() const { return Clock > Lasts ? 0.0 : ClampPeep(Clock / 0.6, 0.0, 1.0) * ClampPeep((Lasts - Clock) / 3.0, 0.0, 1.0); }

std::vector<Rim> Rims::Falls(double Before)
{
	std::vector<Rim> Out;
	for (Rim& R : All)
	{
		if (R.bFalls || R.bDown || R.In - Before > Clock) { continue; }
		R.bFalls = true;
		Out.push_back(R);
	}
	return Out;
}

std::vector<Rim> Rims::Tick(double Dt, double X, double Y, bool& bHit)
{
	std::vector<Rim> Out;
	Clock += Dt;
	for (Rim& R : All)
	{
		if (R.bDown || R.In > Clock) { continue; }
		R.bDown = true;
		Out.push_back(R);
		if (std::hypot(X, Y) > Safe && std::hypot(R.X - X, R.Y - Y) < 0.28 + 0.5 * R.Big) { bHit = true; }
	}
	return Out;
}

} }
