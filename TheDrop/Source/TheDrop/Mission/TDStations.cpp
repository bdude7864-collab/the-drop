// THE DROP - dots that shine back, see the header.
#include "TDStations.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission
{
namespace
{
constexpr double Degree27 = 57.29577951308232;
}

double DotReturns(double ObservationDegrees, double EntranceDegrees)
{
	// white sheeting of the better kind, by the angle between lamp, dot and eye
	static const double At[] = {0.1, 0.2, 0.33, 0.5, 1.0, 1.5, 2.0, 3.0, 6.0};
	static const double Gives[] = {300.0, 250.0, 180.0, 95.0, 20.0, 8.0, 5.0, 2.5, 1.0};
	constexpr int N = 9;
	const double O = std::fabs(ObservationDegrees);
	double Back = Gives[N - 1];
	if (O <= At[0]) { Back = Gives[0]; }
	else
	{
		for (int I = 1; I < N; ++I)
		{
			if (O > At[I]) { continue; }
			const double T = (O - At[I - 1]) / (At[I] - At[I - 1]);
			Back = std::exp(std::log(Gives[I - 1]) * (1.0 - T) + std::log(Gives[I]) * T);
			break;
		}
	}
	// looked at from the side it does less, and beyond 60 degrees nothing
	const double E = std::fabs(EntranceDegrees);
	const double Side = E <= 5.0 ? 1.0 : std::clamp(1.0 - (E - 5.0) / 55.0, 0.0, 1.0);
	return Back * Side;
}

double DotShine(double Metres, double LampOverEye, double Candela, double EntranceDegrees)
{
	const double D = std::max(0.1, Metres);
	const double Observation = std::atan2(std::fabs(LampOverEye), D) * Degree27;
	return DotReturns(Observation, EntranceDegrees) * std::max(0.0, Candela) / (D * D);
}

double RockShine(double Metres, double Candela, double Albedo)
{
	const double D = std::max(0.1, Metres);
	return std::clamp(Albedo, 0.01, 0.95) / 3.14159265358979 * std::max(0.0, Candela) / (D * D);
}

bool StationFinder::Tick(double Dt, double Ratio, double Off)
{
	if (bFound) { return false; }
	const bool bShines = Ratio > 12.0 && Off < 16.0;
	Seen = std::max(0.0, Seen + (bShines ? Dt : -2.0 * Dt));
	bFound = Seen > 0.45;
	return bFound;
}
}  // namespace TD::Mission
