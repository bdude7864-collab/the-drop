// THE DROP - see TDHaul44.h.
#include "Mission/TDHaul44.h"

#include <algorithm>
#include <cmath>

namespace TD { namespace Haul44 {

River::River(unsigned Seed) : S(Seed * 2654435761u + 11u) {}

double River::Next(double From, double To)
{
	S ^= S << 13;
	S ^= S >> 17;
	S ^= S << 5;
	return From + (To - From) * static_cast<double>(S % 100003u) / 100003.0;
}

double River::Hums() const { return In > Warns || In <= -Lasts ? 0.0 : In > 0.0 ? 1.0 - In / Warns : 1.0; }

void River::Tick(double Dt, double Rising)
{
	Base = 0.06 + 0.14 * std::min(1.0, std::max(0.0, Rising));
	In -= Dt;
	if (In < -Lasts)
	{
		In = Next(5.6, 9.0) - 1.6 * std::min(1.0, std::max(0.0, Rising));
		Lasts = Next(1.8, 3.2);
	}
	// up within half a second, and slowly off again
	const double Into = -In;
	const double Gulp = Into <= 0.0 ? 0.0 : std::min(1.0, Into / 0.45) * std::min(1.0, std::max(0.0, Lasts - Into) / 0.8);
	Now = Base + (0.62 + 0.30 * Rising) * Gulp;
}

void Hauler::Put(double InLeft, double InLast)
{
	*this = Hauler();
	At = InLeft;
	Behind = std::max(InLeft, InLast);
}

double Hauler::Reaches() const { return Phase >= 1.0 ? 0.0 : std::sin(std::min(1.0, Phase) * 3.14159265); }

Did Hauler::Tick(double Dt, const Hands& H, const River& R, double Tie)
{
	Did Out = Did::Nothing;
	Behind = std::max(At, Tie);
	bHeld = H.bHold && Phase >= 1.0;
	Sliding = 0.0;
	if (Phase < 1.0)
	{
		// one hand has let go, and the other one does all the work
		const double Was = Phase;
		Phase += Dt / PullTakes;
		At = std::max(0.0, At - OnePull * (std::min(1.0, Phase) - std::min(1.0, Was)));
		if (Phase >= 1.0) { bLeft = !bLeft; ++Count; Out = Did::Pulled; }
	}
	else if (H.bPull && !H.bHold && Arms < 0.97) { Phase = 0.0; }
	const double Push = R.Push(), Can = bHeld ? 9.0 : Phase < 1.0 ? Bears : Bears + 0.16;
	if (Push > Can)
	{
		Sliding = 1.6 * (Push - Can) + 0.5;
		At += Sliding * Dt;
		Phase = std::max(Phase, 1.0);
		Out = bWasSwept ? Did::Burnt : Did::Swept;
		bWasSwept = true;
		if (At >= Behind) { At = Behind; Sliding = 0.0; Out = Did::Caught; bWasSwept = false; }
	}
	else if (bWasSwept) { bWasSwept = false; Out = Did::Caught; }
	Arms += Dt * ((Phase < 1.0 ? 0.030 : -0.075) + (Sliding > 0.0 ? 0.20 : 0.0) + (bHeld && Push > 0.4 ? 0.045 : 0.0));
	Arms = std::min(1.0, std::max(0.0, Arms));
	return Out;
}

} }
