// THE DROP - see TDBoards.h.
#include "TDBoards.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission::Boards
{
int Walk::BoardAt(double Along) const
{
	return static_cast<int>(std::floor(Along / F.Board));
}

bool Walk::IsRotten(int Board) const
{
	unsigned H = static_cast<unsigned>(Board) * 2654435761u ^ F.Seed * 40503u;      // the same boards every time
	H ^= H >> 15;
	H *= 2246822519u;
	H ^= H >> 13;
	return (H % 1000u) < static_cast<unsigned>(F.Rotten * 1000.0);
}

double Walk::NearestNails(double Across) const
{
	const double Most = std::floor((0.5 * F.Wide) / F.Bearers);
	return (std::max)(-Most, (std::min)(Most, std::round(Across / F.Bearers))) * F.Bearers;
}

bool Walk::OnNails(double Across) const
{
	return std::abs(Across - NearestNails(Across)) <= F.Nail;
}

bool Walk::IsHole(double Along, double Across) const
{
	const int B = BoardAt(Along);
	return std::any_of(Holes.begin(), Holes.end(), [B, Across](const Hole& H) { return H.Board == B && std::abs(H.Across - Across) < 0.3; });
}

bool Walk::Carries(double Along, double Across) const
{
	if (std::abs(Across) > 0.5 * F.Wide) { return false; }
	return OnNails(Across) || (!IsRotten(BoardAt(Along)) && !IsHole(Along, Across));
}

bool Walk::Step(double Along, double Across)
{
	const int B = BoardAt(Along);
	if (Carries(Along, Across) || std::any_of(Holes.begin(), Holes.end(), [B](const Hole& H) { return H.Board == B; })) { return false; }
	Holes.push_back({B, Across});
	return true;
}
}  // namespace TD::Mission::Boards
