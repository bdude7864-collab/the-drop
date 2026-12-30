// THE DROP - tap it before you trust it, see the header.
#include "TDSounding.h"

#include <algorithm>

namespace TD::Rope
{
namespace
{
struct Kind
{
	Tap Says;
	Dust Falls;
	double Holds;                // kN at BoltDeep
	double Speed;                // cm/s
};

const Kind& Of31(Stuff S)
{
	static const Kind All[] = {
		{{Tone::Rings, 1.00, 0.55, false}, {0.86, 0.80, 0.67, 0.05}, 21.0, 0.95},
		{{Tone::Rattles, 0.72, 0.16, true}, {0.52, 0.51, 0.48, 0.90}, 1.2, 1.9},
		{{Tone::Hollow, 0.48, 0.34, false}, {0.55, 0.42, 0.33, 0.45}, 1.5, 1.2},
		{{Tone::Dull, 0.80, 0.10, true}, {0.60, 0.25, 0.16, 0.30}, 0.7, 3.4},
		{{Tone::Thud, 0.40, 0.05, true}, {0.16, 0.11, 0.08, 0.75}, 0.4, 7.0},
		{{Tone::Rattles, 1.45, 0.22, true}, {0.42, 0.20, 0.10, 0.60}, 0.9, 0.4},
	};
	return All[static_cast<int>(S)];
}
}  // namespace

Tap TapOn(Stuff Of) { return Of31(Of).Says; }
Dust DustOf(Stuff Of) { return Of31(Of).Falls; }

double Bears(Stuff Of, double Deep)
{
	// half as deep holds a quarter: the cone of rock that has to come with it is so much smaller
	const double Share = std::clamp(Deep / BoltDeep, 0.0, 1.0);
	return Of31(Of).Holds * Share * Share;
}

const char* StuffName(Stuff S)
{
	static const char* const Names[] = {"rock", "shaken rock", "a loose slab", "brick", "oak", "iron"};
	return Names[static_cast<int>(S)];
}

void Drilling::Begin(Stuff In)
{
	What = In;
	Deep = 0.0;
	bTurns = false;
}

void Drilling::Tick(double Dt, bool bPressed)
{
	bTurns = bPressed && !IsEmpty() && !IsDeepEnough();
	if (!bTurns || Dt <= 0.0) { return; }
	const double Way = std::min(Of31(What).Speed * Dt, BoltDeep - Deep);
	Deep += Way;
	Battery = std::max(0.0, Battery - Way * Of31(Stuff::Rock).Speed / Of31(What).Speed);
}
}  // namespace TD::Rope
