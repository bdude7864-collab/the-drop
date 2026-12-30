// THE DROP - what can be read by which light, see the header.
#include "TDRelief.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission::Relief
{
namespace
{
double Rad(double Deg) { return Deg * 3.14159265358979323846 / 180.0; }
double Lands(const Light& L) { return L.Elevation <= 0.0 ? 0.0 : L.Lux * std::sin(Rad((std::min)(L.Elevation, 90.0))); }
}  // namespace

double Falls(const std::vector<Light>& On)
{
	double Sum = 0.0;
	for (const Light& L : On) { Sum += Lands(L); }
	return Sum;
}

double Contrast(const std::vector<Light>& On, double SlopeDeg)
{
	const double Sum = Falls(On);
	if (Sum <= 0.0) { return 0.0; }
	double C = 0.0;
	for (const Light& L : On)
	{
		if (L.Elevation <= 0.0) { continue; }
		// one flank is turned to the light and the other away from it: (sin(e+a) - sin(e-a)) / (sin(e+a) + sin(e-a)); lower than the flank is steep, the far side is black
		C += Lands(L) * (L.Elevation <= SlopeDeg ? 1.0 : std::tan(Rad(SlopeDeg)) / std::tan(Rad((std::min)(L.Elevation, 89.9))));
	}
	return (std::min)(C / Sum, 1.0);
}

double Glare(const std::vector<Light>& On)
{
	const double Sum = Falls(On);
	if (Sum <= 0.0) { return 0.0; }
	double G = 0.0;
	for (const Light& L : On) { G = (std::max)(G, Lands(L) / Sum * (std::clamp)(1.0 - (L.Mirror - 14.0) / 24.0, 0.0, 1.0)); }
	return G;
}

Why Read(Kind What, const std::vector<Light>& On)
{
	if (Falls(On) < Darkest) { return Why::Dark; }
	if (What == Kind::Ink) { return Glare(On) > 0.35 ? Why::Glare : Why::Fine; }
	return Contrast(On) >= Enough ? Why::Fine : Why::Flat;
}
}  // namespace TD::Mission::Relief
