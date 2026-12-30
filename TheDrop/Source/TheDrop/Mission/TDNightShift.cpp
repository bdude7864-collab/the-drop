// THE DROP - the night shift, see the header.
#include "TDNightShift.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission
{
bool NightShift::IsLampHere() const { return std::fmod(Clock, T.Turn) <= T.Sweeps; }

double NightShift::GetLampAt() const
{
	const double Half = 0.5 * T.Beam, U = std::fmod(Clock, T.Turn) / T.Sweeps;
	return T.From - Half + (T.To - T.From + T.Beam) * U;             // goes on beyond the end: there it lights nothing that matters
}

double NightShift::GetLux(double X) const
{
	const double Off = std::fabs(X - GetLampAt()) / (0.5 * T.Beam);
	if (Off >= 1.6) { return 0.0; }
	return T.Lux * (Off <= 0.7 ? 1.0 : std::pow(std::cos(0.5 * 3.14159265358979 * (Off - 0.7) / 0.9), 2.0));
}

double NightShift::GetLampIn(double X) const
{
	if (GetLux(X) > 0.2) { return 0.0; }
	const double Reaches = (X - 0.8 * T.Beam - (T.From - 0.5 * T.Beam)) / (T.To - T.From + T.Beam) * T.Sweeps;      // when its edge is there, in its round
	double In = Reaches - std::fmod(Clock, T.Turn);
	while (In < 0.0) { In += T.Turn; }
	return In;
}

bool NightShift::IsLoud() const { return std::fmod(Clock, T.Drills + T.Rod) < T.Drills; }

double NightShift::GetLoudFor() const
{
	const double U = std::fmod(Clock, T.Drills + T.Rod);
	return U < T.Drills ? T.Drills - U : T.Drills + T.Rod - U;
}

bool NightShift::Covers(double In) const { return std::fmod(Clock + std::max(0.0, In), T.Drills + T.Rod) < T.Drills; }

double NightShift::GetEyeX() const
{
	const double One = (T.Up - T.Down) / T.Climbs, Side = T.Strip / T.Climbs;           // one way up or down, and then over to the next strip
	const int Strips = std::max(1, static_cast<int>(std::ceil((T.To - T.From) / T.Strip)));
	const double U = std::fmod(Eye, Strips * (One + Side));
	const int I = static_cast<int>(U / (One + Side));
	const double In = U - I * (One + Side);
	const double X = T.From + (I + 0.5) * T.Strip;
	return In <= One || I == Strips - 1 ? X : X + T.Strip * (In - One) / Side;
}

double NightShift::GetEyeZ() const
{
	const double One = (T.Up - T.Down) / T.Climbs, Side = T.Strip / T.Climbs;
	const int Strips = std::max(1, static_cast<int>(std::ceil((T.To - T.From) / T.Strip)));
	const double U = std::fmod(Eye, Strips * (One + Side));
	const int I = static_cast<int>(U / (One + Side));
	const double S = std::min(1.0, (U - I * (One + Side)) / One);
	return I % 2 == 0 ? T.Down + (T.Up - T.Down) * S : T.Up - (T.Up - T.Down) * S;
}

void NightShift::HoldEye(double Seconds) { Held = std::max(Held, Seconds); }

void NightShift::TickEye(double Dt)
{
	if (Dt <= 0.0) { return; }
	const double Waits = std::min(Held, Dt);
	Held -= Waits;
	Eye += Dt - Waits;
}
}  // namespace TD::Mission
