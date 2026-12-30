// THE DROP - see TDFall.h.
#include "TDFall.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission::Fall
{
double Seconds(double Metres)
{
	return std::sqrt(2.0 * (std::max)(Metres, 0.0) / Gravity);
}

double Heard(double Metres)
{
	return Seconds(Metres) + (std::max)(Metres, 0.0) / Sound;
}

double Metres(double HeardAfter)
{
	// h / Sound + sqrt(h) * K = t, solved for sqrt(h)
	const double K = std::sqrt(2.0 / Gravity);
	const double Root = 0.5 * Sound * (std::sqrt(K * K + 4.0 * (std::max)(HeardAfter, 0.0) / Sound) - K);
	return Root * Root;
}

double RopeFor(double Drop)
{
	return Drop + ForAnchors + ForKnot;
}

double Reach(double Rope)
{
	return (std::max)(0.0, Rope - ForAnchors - ForKnot);
}
}  // namespace TD::Mission::Fall
