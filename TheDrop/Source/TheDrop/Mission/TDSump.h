// THE DROP - a flooded passage, a line of three millimetres that runs through it, and somebody who follows it with one hand, with sight or without. Mission 4.2; no engine in here:
// unreal/RopeTests/test_sump.cpp. Metres and seconds in the mission's frame: the water's edge at Camp 5 is the origin, x goes in, y to the right, z up, the water stands at 0.
#pragma once

#include "Rope/TDRopeSolver.h"

#include <vector>

namespace TD { namespace Sump {

using TD::Rope::Vec3;

struct Station
{
	double X = 0.0, Y = 0.0, Z = 0.0;    // the middle of the passage
	double W = 1.0, H = 1.0;             // half as wide, half as high as it is
};

// A rock that stands in the middle and leaves a way round it on one side only.
struct Pillar
{
	double S = 0.0, U = 0.0;             // how far in, how far to the right of the middle
	double Long = 1.5, Wide = 0.3;       // from its middle
};

class Tube
{
public:
	explicit Tube(const std::vector<Station>& Stations);

	std::vector<Pillar> Pillars;

	double Length() const { return Step * static_cast<double>(Points.size() - 1); }
	Vec3 At(double S) const;             // its middle
	Vec3 Along(double S) const;
	Vec3 Right(double S) const;          // level
	Vec3 Up(double S) const;
	double Wide(double S) const;
	double High(double S) const;
	Vec3 Place(double S, double U, double V) const { return At(S) + Right(S) * U + Up(S) * V; }

	// How far in P is; Guess: where it was before.
	double Near(const Vec3& P, double Guess) const;
	// Where somebody who is R thick can be who wants to be at P. Touched: how far the rock has pushed him back.
	Vec3 Keep(const Vec3& P, double R, double& S, double* Touched = nullptr) const;
	bool Inside(const Vec3& P, double Guess, double Spare = 0.0) const;

private:
	void Where(double S, int& I, double& F) const;

	double Step = 0.25;
	std::vector<Vec3> Points, Ways;
	std::vector<double> Wides, Highs;
};

struct Tie { double S = 0.0, U = 0.0, V = 0.0; };

class Guideline
{
public:
	Guideline(const Tube& T, const std::vector<Tie>& Ties);

	double Length() const { return Along_.back(); }
	int Ties() const { return static_cast<int>(Corners.size()); }
	double TieAt(int I) const { return Along_[static_cast<std::size_t>(I)]; }
	Vec3 Corner(int I) const { return Corners[static_cast<std::size_t>(I)]; }
	int Section(double L) const;                             // it lies between this tie-off and the next
	Vec3 At(double L) const;
	Vec3 Direction(double L) const;
	double Nearest(const Vec3& P, double From, double To) const;
	static constexpr double KnotEvery = 5.0;

	// Rock has come down on it: between the two there is none any more.
	void Break(double From, double To) { GapFrom = From; GapTo = To; }
	void Mend() { GapFrom = GapTo = -1.0; }
	bool IsBroken() const { return GapTo > GapFrom; }
	bool Has(double L) const { return !IsBroken() || L <= GapFrom || L >= GapTo; }
	double BrokenFrom() const { return GapFrom; }
	double BrokenTo() const { return GapTo; }
	double NearestThere(const Vec3& P) const;                // of what is left of it

private:
	std::vector<Vec3> Corners;
	std::vector<double> Along_;
	double GapFrom = -1.0, GapTo = -1.0;
};

Tube ThePassage();
std::vector<Tie> HerLine();                                  // what Lena lays

// How far one can see, m, so far in. Since: s since the mud got up, below 0 as long as it lies on the ground. It never gets as clear again as it was, but behind the last bend it settles.
double Sight(double In, double Since);
// How fast the water goes, m/s, in is more than nothing: so many s after the pumps have started, and after they have stopped and the water falls back out of the pipe; below 0: not yet.
double Current(double SinceOn, double SinceBack);
constexpr double PumpsFor = 24.0, BackFor = 15.0;

struct Wants
{
	double Ahead = 0.0, Aside = 0.0, Rise = 0.0;             // -1 to 1
	Vec3 Looks = Vec3(1.0, 0.0, 0.0);
	bool bHand = false;                                      // pressed: takes the line, or lets go of it
	bool bPast = false;                                      // pressed: the other hand past the tie-off
	bool bClip = false;                                      // pressed: the short sling on the line, or off it
	bool bSweeps = false;                                    // held: the arm goes round and feels for it
};

enum class Feels { Takes, LetsGo, Stops, Past, Knot, Bumps, Finds, Clips, Unclips, Nothing };
struct Felt { Feels What = Feels::Nothing; double Hard = 0.0; };

class Swimmer
{
public:
	Swimmer(const Tube& InTube, const Guideline& InLine, double S, double U, double V);

	// Sight: how far one can see, m. Flow: how fast the water moves, m/s, in is more than nothing.
	std::vector<Felt> Tick(double Dt, const Wants& W, double Sight, double Flow);

	const Vec3& Body() const { return P; }                   // his shoulders
	const Vec3& Moves() const { return V; }
	double In() const { return S; }
	bool Holds() const { return bHolds; }
	bool IsClipped() const { return bClipped; }
	double Hand() const { return HandAt; }                   // along the line
	Vec3 HandIs() const;                                     // where his hand is, whatever it does
	bool AtTie() const;                                      // it has come up against one, in the way he is going
	bool IsPassing() const { return PassesFor > 0.0; }
	double Sweep() const { return Turn; }                    // -1 to 1
	bool IsRightOfIt() const { return Beside > 0.0; }        // so it is his left hand that holds it
	void Put(double InS, double U, double InV, bool bOnLine);
	void Loses() { bHolds = bClipped = bStopped = false; PassesFor = 0.0; }
	// The small reel: tied to where he is, and he can go as far from there as it lets him.
	void TieReel() { bReel = true; Anchor = P; }
	void TakeReel() { bReel = false; }
	bool HasReel() const { return bReel; }
	const Vec3& ReelAt() const { return Anchor; }
	bool IsTaut() const { return bReel && TD::Rope::Length(P - Anchor) > ReelLong - 0.05; }

	static constexpr double ReelLong = 9.0;
	static constexpr double Thick = 0.34, Reach = 1.02, Sling = 0.90, Finger = 0.13;
	static constexpr double Lead = 0.62, Off = 0.28;                      // his hand is so far ahead of his shoulders, and the line so far beside them
	static constexpr double Clear = 0.55, Blind = 0.32, Side = 0.24;      // m/s

private:
	void Tether(const Vec3& To, double Long, double& Pulls);

	const Tube& T;
	const Guideline& G;
	Vec3 P, V, Anchor;
	double S = 0.0, HandAt = 0.0, ClipAt = 0.0, PassesFor = 0.0, Turn = 0.0, SweepsFor = 0.0, Way = 1.0, Face = 1.0, Beside = 1.0;
	int From = 0, ClipFrom = 0;                              // the tie-off behind his hand, and behind the sling
	bool bHolds = false, bClipped = false, bStopped = false, bTouched = false, bReel = false;
};

// What one breathes over and over. Whoever works hard makes more of the bad than the lime takes out.
class Loop
{
public:
	void Tick(double Dt, double Effort, double Fear);        // both 0 to 1
	void Put(double Bad) { Co2 = Bad; bSpent = false; }
	double Bad() const { return Co2; }                       // 0 to 1: 0.5 amber, 0.8 red, at 1 he cannot go on
	double Breaths() const { return Rate; }                  // a minute
	bool IsSpent() const { return bSpent; }                  // until he has calmed down

private:
	double Co2 = 0.0, Rate = 9.0;
	bool bSpent = false;
};

} }
