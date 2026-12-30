// THE DROP - a load on a long rope in a narrow shaft, let down by people who cannot see it, at the signals of one at the foot who can. The old code of the mines: one ring is stop, or,
// if it hangs still, up; two is down; three is men. The load swings, there are timbers across the shaft, and nobody can push it: one can only choose when it goes.
// Mission 4.1; no engine in here: unreal/RopeTests/test_winding.cpp. Metres, seconds; depths grow downwards, x goes to the east.
#pragma once

#include <vector>

namespace TD { namespace Winding {

struct Beam
{
	double Z = 0.0;                  // the depth of its middle
	double X = 0.0;                  // its middle; it goes right across in y
};

struct Shaft
{
	double Lean = 0.012;             // so far the axis goes to the east for every metre down
	double Half = 1.30, HalfY = 1.10;
	double Foot = 118.0;
	double RopeX = 0.65;             // where the rope goes over the edge
	double BeamHalf = 0.10, BeamHigh = 0.16;
	std::vector<Beam> Beams;         // from above to below

	double Axis(double Z) const { return Lean * Z; }
};
Shaft Brendan();                     // the shaft of 3.1 and the last four timbers that still stand in it

struct Load
{
	double Kg = 30.0;
	double Half = 0.21;              // half as wide as it is
	double High = 1.12;              // with the loop it hangs by
	double Area = 0.35;              // m2, for the draught
};

enum class Does { Rests, Lowers, Raises };

enum class What { Rang, Moves, Stops, Struck, FromBelow, Scraped, Tipped, Passed, Lifted, Landed };
struct Event
{
	What Is = What::Rang;
	int Index = -1;                  // which timber; how many rings
	double Hard = 0.0;               // m/s, or how many metres of slack it fell
};

struct Tuning
{
	double LowerMs = 0.85, RaiseMs = 0.45;
	double Start = 0.8, Stop = 1.5;  // m/s2
	double Hears = 0.40;             // s until hands do what the ear has heard
	double Group = 0.80;             // s: rings closer together than this are one signal
	double TipAt = 1.30;             // m of slack before it goes over
	double Damps = 0.02;             // of critical
};

class Rope
{
public:
	Rope(const Shaft& InShaft, const Load& InLoad, double Depth, double Swing, double Phase, Tuning InTuning = Tuning());

	void Ring();
	// Draught in m/s, up is more than nothing. What happened comes back in the order in which it did.
	std::vector<Event> Tick(double Dt, double Draught = 0.0);

	const Shaft& GetShaft() const { return S; }
	const Load& GetLoad() const { return L; }
	double Foot() const { return Z; }                    // the depth of its underside
	double Top() const { return Z - L.High; }
	double GetX() const { return X; }
	double GetY() const { return Y; }
	double GetVx() const { return Vx; }
	double Slack() const { return Paid > Z ? Paid - Z : 0.0; }
	double Runs() const { return Speed; }                // m/s of rope, down is more than nothing
	double Turn() const { return Spin; }                 // radians, as it hangs and turns
	Does GetDoes() const { return Order; }
	int SitsOn() const { return Sits; }                  // the timber it stands on, or -1
	bool IsDown() const { return bDown; }
	bool IsStill() const { return Order == Does::Rests && Speed == 0.0; }
	int Next() const;                                    // the first timber under it, or Beams.size()
	double Plumb() const { return S.RopeX; }

	void Let(Does Way) { Wants = Way; HearsIn = 0.0; }   // without a bell: whoever has the rope does it by himself
	// There is tape on the rope: they stop there by themselves, once, and until then they are so many times as fast.
	void Mark(double Depth, double Times) { Taped = Depth; Hurry = Times; }

	// If two rings came now: would it get past the next timber (or down to the foot)?
	bool WouldPass() const;
	// If nobody says anything: does it hit something within so many seconds?
	bool WouldStrike(double Within) const;

private:
	void Signal(int Rings, std::vector<Event>& Out);
	void Swings(double Dt, double Draught);
	void Goes(double Dt, std::vector<Event>& Out);
	bool Over(int I, double AtX) const;                  // is it so far to the side that this timber is in its way

	Shaft S;
	Load L;
	Tuning T;
	double Z = 0.0, Paid = 0.0, Speed = 0.0, Falls = 0.0, FellFrom = 0.0;
	double X = 0.0, Vx = 0.0, Y = 0.0, Vy = 0.0, Spin = 0.0;
	Does Order = Does::Rests, Wants = Does::Rests;
	double HearsIn = -1.0;
	int Rings = 0;
	double SinceRing = 1.0e6;
	bool bBegunMoving = false;
	int Sits = -1;
	bool bDown = false, bFalls = false;
	double Clock = 0.0, Taped = 0.0, Hurry = 1.0;
};

// A load on its way down from From, faster than usual, that will stop by itself over the first timber at To. The two timbers over those that count (at 80 and 86 m) they do by feel, with a push:
// it passes them on the free side, and therefore it swings. Seed: which of the ways it can come.
Rope Sent(const Shaft& S, const Load& L, double From, double To, double Swing, int Seed);

// Who stands at the foot and knows what he is doing: rings when it is time. For the automatic player and the tests; once every tick. True: it has rung.
class Onsetter
{
public:
	bool Tick(double Dt, Rope& On);

private:
	double Quiet = 0.0;
	int More = 0;
	double MoreIn = 0.0;
};

} }
