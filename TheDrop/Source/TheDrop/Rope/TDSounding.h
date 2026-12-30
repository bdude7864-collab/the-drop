// THE DROP - tap it before you trust it: what a hammer says about a wall, what the dust of a drill says, and what a bolt in it holds. Plain logic, tested without the engine.
// Centimetres, seconds, kilonewtons. Used in mission 3.1.
#pragma once

namespace TD::Rope
{
enum class Stuff
{
	Rock,        // sound limestone
	Shaken,      // the same after a hundred years of blasting and frost: cracked through and through
	Slab,        // a sheet of it that has come away: air behind it
	Brick,
	Oak,         // of 1893, and wet
	Iron         // rusted
};

enum class Tone { Rings, Dull, Hollow, Rattles, Thud };

struct Tap
{
	Tone What = Tone::Dull;
	double Pitch = 1.0;          // for the sound: 1 is good rock
	double Rings = 0.1;          // s until it has died away
	bool bComesOff = false;      // crumbs, flakes, a hammer that goes in
};

struct Dust
{
	double R = 0.5, G = 0.5, B = 0.5;      // as one sees it, 0 to 1
	double Grain = 0.0;                    // 0 fine as flour, 1 crumbs
};

Tap TapOn(Stuff Of);
Dust DustOf(Stuff Of);
double Bears(Stuff Of, double Deep);             // kN that a bolt holds which sits so deep in it
const char* StuffName(Stuff S);

constexpr double BoltDeep = 8.0;                 // cm: what the bolts are made for
constexpr double PersonPull = 2.0;               // kN: somebody who sits down in his harness, with the bounce of the rope

// One hole. The drill has a battery for a few of them.
class Drilling
{
public:
	explicit Drilling(double InBattery = 60.0) : Battery(InBattery) {}

	void Begin(Stuff In);                        // a new place
	void Tick(double Dt, bool bPressed);
	double GetDeep() const { return Deep; }
	bool IsDeepEnough() const { return Deep >= BoltDeep; }
	double GetBattery() const { return Battery; }        // cm of good rock that it is still good for
	bool IsEmpty() const { return Battery <= 0.0; }
	bool IsTurning() const { return bTurns; }
	double GetHolds() const { return Bears(What, Deep); }
	bool HoldsHim() const { return IsDeepEnough() && GetHolds() >= PersonPull; }

private:
	Stuff What = Stuff::Rock;
	double Deep = 0.0;
	double Battery = 60.0;
	bool bTurns = false;
};
}  // namespace TD::Rope
