// THE DROP - see TDStars.h.
#include "Mission/TDStars.h"

#include <algorithm>
#include <cmath>

namespace TD { namespace Stars {

namespace
{
	double ClampStars(double X, double A, double B) { return X < A ? A : X > B ? B : X; }
}

Sky::Sky(double InLong, double InWide, double InHigh, int InAcross, int InDeep, unsigned Seed) : Long(InLong), Wide(InWide), High(InHigh), Nx(InAcross), Ny(InDeep)
{
	const std::size_t N = static_cast<std::size_t>(Nx * Ny);
	Is.assign(N, 1.0);
	Waits.assign(N, 0.0);
	unsigned S = Seed * 2654435761u + 1u;
	for (std::size_t I = 0; I < N; ++I)
	{
		S ^= S << 13; S ^= S >> 17; S ^= S << 5;
		const double R = static_cast<double>(S % 10007u) / 10007.0;
		Each.push_back(Soonest + (Latest - Soonest) * R * R);                  // most of them come back soon, a few let one wait
	}
}

Vec3 Sky::Cell(int X, int Y) const { return Vec3((static_cast<double>(X) + 0.5) / Nx * Long - 0.5 * Long, (static_cast<double>(Y) + 0.5) / Ny * Wide - 0.5 * Wide, High); }

double Sky::Share() const
{
	double Sum = 0.0;
	for (const double A : Is) { Sum += A; }
	return Is.empty() ? 0.0 : Sum / static_cast<double>(Is.size());
}

void Sky::Tick(double Dt, bool bLamp, const Vec3& Eye, const Vec3& InLooks)
{
	const Vec3 L = TD::Rope::SafeNormal(InLooks, Vec3(1.0, 0.0, 0.0));
	for (int Y = 0; Y < Ny; ++Y)
	{
		for (int X = 0; X < Nx; ++X)
		{
			const std::size_t I = Where(X, Y);
			double Hit = 0.0;
			if (bLamp)
			{
				const Vec3 D = Cell(X, Y) - Eye;
				const double Far = std::max(TD::Rope::Length(D), 0.1);
				Hit = ClampStars((TD::Rope::Dot(D / Far, L) - Rim) / (Core - Rim), 0.0, 1.0) * ClampStars(26.0 / Far, 0.0, 1.0);
			}
			if (Hit > 0.05)
			{
				Is[I] = std::max(Is[I] - Dt / GoesOut * Hit, 1.0 - std::min(1.0, 1.4 * Hit) > Is[I] ? Is[I] : 1.0 - std::min(1.0, 1.4 * Hit));
				Waits[I] = std::max(Waits[I], Each[I] * std::min(1.0, 2.0 * Hit));      // the harder it was hit, the longer it stays away
			}
			else if (Waits[I] > 0.0) { Waits[I] -= Dt; }
			else { Is[I] = std::min(1.0, Is[I] + Dt / Returns); }
		}
	}
}

void Eyes::Tick(double Dt, bool bLamp)
{
	if (bLamp) { Since = 0.0; Used = std::max(0.0, Used - Dt / 0.25); return; }
	Since += Dt;
	const double Goal = 0.34 * (1.0 - std::exp(-Since / 1.4)) + 0.66 * (1.0 - std::exp(-Since / 7.0));
	Used += (Goal - Used) * std::min(1.0, 4.0 * Dt);
}

double Looks(const Vec3& Eye, double AtX, double AtY, double Thick)
{
	const double Far = std::max(std::hypot(AtX - Eye.X, AtY - Eye.Y), 0.1);
	return 2.0 * std::atan(0.5 * Thick / Far) * 57.29578;
}

bool CanTell(const Vec3& Eye, double AtX, double AtY, double Thick, double Dark, double Share)
{
	// a third of a degree against a bright roof, more than that when there is little behind it
	return Dark > 0.5 && Share > 0.25 && Looks(Eye, AtX, AtY, Thick) > 0.30 / std::max(Dark * Share, 0.05);
}

} }
