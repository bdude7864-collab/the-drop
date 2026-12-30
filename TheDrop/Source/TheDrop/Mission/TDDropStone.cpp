// THE DROP - how deep is it, see the header.
#include "TDDropStone.h"

#include <cmath>

namespace TD::Mission
{
double StoneFalls(double Depth) { return Depth > 0.0 ? std::sqrt(2.0 * Depth / 9.81) : 0.0; }

double HeardAfter(double Depth) { return Depth > 0.0 ? StoneFalls(Depth) + Depth / SoundIn : 0.0; }

double DepthFrom(double Heard)
{
	if (Heard <= 0.0) { return 0.0; }
	// Heard = sqrt(2 h / g) + h / c is a square equation in the root of h
	const double A = 1.0 / SoundIn, B = std::sqrt(2.0 / 9.81);
	const double Root = (-B + std::sqrt(B * B + 4.0 * A * Heard)) / (2.0 * A);
	return Root * Root;
}

bool GoodCount(double Counted, double Depth, double Within) { return std::fabs(Counted - HeardAfter(Depth)) <= Within; }

int RopeFor(double Depth, const double* Lengths, int Count, double Spare)
{
	int Best = -1;
	for (int I = 0; I < Count; ++I)
	{
		if (Lengths[I] >= Depth + Spare && (Best < 0 || Lengths[I] < Lengths[Best])) { Best = I; }
	}
	return Best;
}
}  // namespace TD::Mission
