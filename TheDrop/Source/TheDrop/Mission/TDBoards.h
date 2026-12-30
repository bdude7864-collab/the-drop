// THE DROP - an old boardwalk: boards laid across bearers that run the way one walks. Where the nails are it carries; between them some boards are rotten through, and
// one sees that they are wet and dark, but not which. Plain C++, tested offline (test_mission23.cpp).
#pragma once

#include <vector>

namespace TD::Mission::Boards
{
struct Floor
{
	double Wide = 2.4;           // m across
	double Bearers = 0.90;       // m between two of them, the middle one in the middle
	double Nail = 0.14;          // m to either side of a line of nails that carry
	double Board = 0.18;         // m that one board is wide, along the way
	double Rotten = 0.4;         // of the boards
	unsigned Seed = 1891;
};

class Walk
{
public:
	explicit Walk(const Floor& InFloor = Floor()) : F(InFloor) {}

	int BoardAt(double Along) const;
	bool IsRotten(int Board) const;
	bool OnNails(double Across) const;
	double NearestNails(double Across) const;               // m: where the next line of nails is
	bool Carries(double Along, double Across) const;        // a foot there stays where it is
	// He puts his weight on it. True: it goes through, and from now on there is a hole. A board breaks once.
	bool Step(double Along, double Across);
	bool IsHole(double Along, double Across) const;
	int GetBroken() const { return static_cast<int>(Holes.size()); }

private:
	struct Hole { int Board; double Across; };
	Floor F;
	std::vector<Hole> Holes;
};
}  // namespace TD::Mission::Boards
