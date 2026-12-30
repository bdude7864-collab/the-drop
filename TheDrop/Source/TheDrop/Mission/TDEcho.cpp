// THE DROP - a shout into the dark, see the header.
#include "TDEcho.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission
{
namespace
{
constexpr double Part = 0.05;            // s: sooner than this it is still the shout
constexpr double Faint = 0.0004;         // of what a bare wall at ten metres gives
}  // namespace

double SoundSpeed(double Celsius) { return 331.3 + 0.606 * Celsius; }

std::vector<Return> Echoes(const std::vector<Wall>& Walls, double Celsius)
{
	std::vector<Return> Out;
	const double C = SoundSpeed(Celsius);
	for (const Wall& W : Walls)
	{
		if (W.Away <= 0.0) { continue; }
		Return R;
		R.After = 2.0 * W.Away / C;
		// a wall that is large for its distance is a mirror (once there and back, spread over 2 r); a small one spreads what it gets once more
		const double Mirror = (std::min)(1.0, W.Big / (0.6 * W.Away * W.Away));
		R.Loud = W.Hard * (10.0 / W.Away) * (10.0 / W.Away) * (0.15 + 0.85 * Mirror) * std::exp(-W.Away / 420.0);
		R.Dull = 1.0 - std::exp(-W.Away / 160.0);
		if (R.After >= Part && R.Loud >= Faint) { Out.push_back(R); }
	}
	std::sort(Out.begin(), Out.end(), [](const Return& A, const Return& B) { return A.After < B.After; });
	return Out;
}

double Count::Stop()
{
	const double S = bRuns ? Clock : 0.0;
	bRuns = false;
	return S;
}

double Metres(double Seconds, double Celsius) { return 0.5 * Seconds * SoundSpeed(Celsius); }

Ear Heard(double Counted, double True)
{
	const double Off = True > 0.0 ? std::fabs(Counted - True) / True : 1.0;
	return Off <= 0.06 ? Ear::Right : Off <= 0.20 ? Ear::Near : Ear::Wrong;
}
}  // namespace TD::Mission
