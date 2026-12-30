#include "TDRadioSignal.h"

#include <algorithm>
#include <cmath>
#include <vector>

namespace TD::Radio
{
namespace
{
double Distance(const Point& A, const Point& B)
{
	const double DX = A.X - B.X, DY = A.Y - B.Y, DZ = A.Z - B.Z;
	return std::sqrt(DX * DX + DY * DY + DZ * DZ);
}

double Ramp(double Value, double Full, double Fade)
{
	// 1 up to Full, falling to 0 over Fade more
	if (Value <= Full)
	{
		return 1.0;
	}
	return Fade > 0.0 ? std::clamp(1.0 - (Value - Full) / Fade, 0.0, 1.0) : 0.0;
}
}

double FromBase(const Spec& S, const Point& Base, const Point& At)
{
	const double Depth = std::max(0.0, Base.Z - At.Z);
	return Ramp(Depth, S.DirectDepth, S.FadeDepth);
}

double Strength(const Spec& S, const Point& Base, const Point& Listener, const Relay* Relays, int NumRelays, const bool* RelaySees)
{
	double Best = FromBase(S, Base, Listener);
	if (Relays == nullptr || NumRelays <= 0)
	{
		return Best;
	}
	// what each relay receives: from the base, then improved through the others until nothing changes
	std::vector<double> Got(static_cast<size_t>(NumRelays));
	for (int I = 0; I < NumRelays; ++I)
	{
		Got[I] = FromBase(S, Base, Relays[I].Where);
	}
	for (int Pass = 0; Pass < NumRelays; ++Pass)
	{
		bool bChanged = false;
		for (int I = 0; I < NumRelays; ++I)
		{
			for (int J = 0; J < NumRelays; ++J)
			{
				if (I == J || (RelaySees != nullptr && !RelaySees[I * NumRelays + J]))
				{
					continue;
				}
				const double Via = Got[J] * Ramp(Distance(Relays[I].Where, Relays[J].Where), S.RelayRange - S.RelayFade, S.RelayFade);
				if (Via > Got[I] + 1e-9)
				{
					Got[I] = Via;
					bChanged = true;
				}
			}
		}
		if (!bChanged)
		{
			break;
		}
	}
	for (int I = 0; I < NumRelays; ++I)
	{
		if (Relays[I].bSeesListener)
		{
			Best = std::max(Best, Got[I] * Ramp(Distance(Relays[I].Where, Listener), S.RelayRange - S.RelayFade, S.RelayFade));
		}
	}
	return Best;
}
}
