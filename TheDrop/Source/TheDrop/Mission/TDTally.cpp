// THE DROP - chalk strokes in fives, see the header.
#include "TDTally.h"

namespace TD::Mission::Tally
{
Stroke Chalk::Place(int Index)
{
	constexpr double Apart = 2.1, Group = 12.5;
	const int Five = Index / 5, In = Index % 5;
	// a hand does not draw the same line twice
	const int Wobble = (Index * 7 + 3) % 5 - 2;
	Stroke S;
	S.X = (Five % 6) * Group + (In < 4 ? In * Apart : 1.5 * Apart) + Wobble * 0.12;
	S.Z = -(Five / 6) * 13.0 + Wobble * 0.3;
	S.Lean = In < 4 ? Wobble * 2.0 : 62.0 + Wobble;
	S.Long = In < 4 ? 9.0 + Wobble * 0.5 : 11.0;
	return S;
}
}  // namespace TD::Mission::Tally
