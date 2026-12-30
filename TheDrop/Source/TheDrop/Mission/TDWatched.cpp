// THE DROP - can they see him, see the header.
#include "TDWatched.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission
{
namespace
{
constexpr double Pi32 = 3.14159265358979323846;
constexpr double Cloth = 0.5 * 0.08 / Pi32;            // cd for every lux: half a square metre of wet dark cloth
constexpr double Hat = 0.05 * 0.80 / Pi32;             // a white helmet
constexpr double Tape = 330.0 * 0.020;                 // two hundred square centimetres of reflecting tape send it straight back: five hundred times as much as the cloth
constexpr double Notice = 1.6e-5;                      // lx at the eye of somebody who has been looking into lamps all night
}  // namespace

double GivesBack(const Sight& S)
{
	// cloth on rock hardly shows; before something bright all of it does
	const double Shows = S.bAgainstLight ? 1.0 : 0.45;
	return S.Lux * (Cloth * Shows + Hat * std::clamp(S.WhiteHat, 0.0, 1.0) + Tape * std::clamp(S.Strips, 0.0, 1.0)) + std::max(0.0, S.OwnCandela);
}

double Plain(const Sight& S, const Looker& L)
{
	if (L.Off > L.Wide || S.Covered >= 1.0) { return 0.0; }
	const double Edge = 1.0 - 0.6 * std::pow(std::max(0.0, L.Off) / std::max(L.Wide, 1.0), 2.0);
	const double Goes = std::min(std::max(0.0, S.Moves), 2.0);
	const double D = std::max(L.Away, 1.0);
	if (L.bMachine)
	{
		// how bright a thing is it does not care about, as long as there is light: only what is not as it was
		const double Light = std::clamp((S.Lux + 40.0 * S.OwnCandela / (D * D)) / 8.0, 0.0, 1.0);
		const double Change = 2.4 * std::min(Goes / 0.5, 1.6) + 5.0 * std::clamp(S.Strips, 0.0, 1.0) + 2.0 * std::clamp(S.WhiteHat - 0.3, 0.0, 0.7) + (S.OwnCandela > 0.5 ? 6.0 : 0.0) + 0.15;
		return Edge * Light * Change * (1.0 - std::clamp(S.Covered, 0.0, 1.0));
	}
	const double AtEye = GivesBack(S) / (D * D) * std::exp(-2.0 * L.Haze * D);
	return Edge * AtEye / Notice * (1.0 + 2.2 * Goes) * (1.0 - std::clamp(S.Covered, 0.0, 1.0));
}

void Suspicion::Tick(double Dt, double HowPlain)
{
	if (bSeen || Dt <= 0.0) { return; }
	// under a half nobody turns his head
	Now += HowPlain >= 0.5 ? Dt * std::min(HowPlain, 6.0) / Takes : -Dt / Fades;
	Now = std::clamp(Now, 0.0, 1.0);
	bSeen = Now >= 1.0;
}
}  // namespace TD::Mission
