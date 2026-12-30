// THE DROP - a line that comes down, see the header.
#include "TDFallingLine.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission
{
namespace
{
constexpr double Gravity28 = 9.81;
constexpr double Fastest28 = 46.0;                   // m/s: a stuffed bag with a tail of rope behind it
}

double FallenAfter(double Seconds)
{
	const double T = std::max(0.0, Seconds);
	return Fastest28 * Fastest28 / Gravity28 * std::log(std::cosh(Gravity28 * T / Fastest28));
}

double FallTakes(double Metres)
{
	return Fastest28 / Gravity28 * std::acosh(std::exp(std::max(0.0, Metres) * Gravity28 / (Fastest28 * Fastest28)));
}

Blow BlowAt(double Away, bool bUnderSomething)
{
	// the bag goes where the line hung; the rope after it lies down in loops three metres round it, and throws stones up
	if (Away < 1.6) { return Blow::Struck; }
	if (bUnderSomething) { return Blow::None; }
	return Away < 3.2 ? Blow::Struck : Away < 5.0 ? Blow::Grazed : Blow::None;
}
}  // namespace TD::Mission
