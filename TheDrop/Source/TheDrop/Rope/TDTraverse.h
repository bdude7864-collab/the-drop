// THE DROP - along a wall over a drop, from bolt to bolt, on two slings (mission 2.8). One of them is always on: whoever moves the one, then the other, can slip as often as he likes.
// It is quicker to take both off at once. It is quicker every time but one. Plain C++17 (tested offline). Metres along the wall.
#pragma once

#include <vector>

namespace TD::Rope
{
struct Slick { double From = 0.0, To = 0.0; };       // where the rock is slimy

enum class Foot { Stands, Held, Gone };              // his feet are under him; he hangs in a sling; nothing holds him

class Traverse
{
public:
	Traverse() = default;
	Traverse(std::vector<double> InBolts, std::vector<Slick> InSlicks, double InEnd);

	void Begin();                                    // at the near end, both slings on the first bolt
	// He wants to walk: Pace in m/s, below 0 back. Returns what his feet say; Held and Gone once.
	Foot Tick(double Dt, double Pace);
	// The next bolt: one sling (the one that hangs farther back), or both at once. The hook is off for as long as the hand needs.
	bool Move(bool bBoth);
	bool IsMoving() const { return Hand > 0.0; }

	double GetAt() const { return X; }
	double GetReach(bool bOnward) const;             // how far the slings let him go: the end of the wall if none is on
	int GetNext() const;                             // the bolt his free hand goes to; -1: there is none left
	int GetOn() const { return (On[0] >= 0 && Hand0 <= 0.0 ? 1 : 0) + (On[1] >= 0 && Hand1 <= 0.0 ? 1 : 0); }
	int GetHook(int S) const { return (S == 0 ? Hand0 : Hand1) > 0.0 ? -1 : On[S]; }      // the bolt that sling hangs on; -1: it is in his hand
	int GetPast() const;                             // bolts that he has behind him
	bool IsOver() const { return X >= End - 0.05; }
	bool IsOnSlick() const;

	static constexpr double Sling[2] = {0.95, 0.70}; // m, the long and the short one
	static constexpr double HandTime = 0.8;          // s for one; both at once take a little longer than one
	static constexpr double Careful = 0.42;          // m/s: slower than that nobody slips
	static constexpr double Reaches = 0.95;          // m to a bolt

private:
	std::vector<double> Bolts;
	std::vector<Slick> Slicks;
	double End = 1.0, X = 0.0;
	int On[2] = {0, 0};
	double Hand = 0.0, Hand0 = 0.0, Hand1 = 0.0;     // s until the hand is done, and until each hook is on again
	int Goes[2] = {-1, -1};                          // where the hooks go when it is
	double Sliding = 0.0;                            // s that he has been too fast on something slimy
};
}  // namespace TD::Rope
