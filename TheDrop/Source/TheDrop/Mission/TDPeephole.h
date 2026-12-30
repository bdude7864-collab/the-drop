// THE DROP - somebody a hundred and sixty metres further up lets a camera down a pipe as thick as an arm to see how much water there is left. It comes out over the lake, stops, and looks round.
// It sees by its own ring of small lamps, which reaches a few metres, and by any lamp that looks back at it. And what comes down when a pipe shakes that has not been shaken for eighteen months.
// Mission 4.3; no engine in here: unreal/RopeTests/test_peephole.cpp. Metres; the pipe stands at x 0, y 0, the water at z 0; degrees.
#pragma once

#include "Rope/TDRopeSolver.h"

#include <vector>

namespace TD { namespace Peephole {

using TD::Rope::Vec3;

enum class Does { Waits, Comes, Looks, Stares, Goes, Gone };

class Camera
{
public:
	void Begin();
	// Him: his eyes; Thick: the pipe beside it, that he can be behind; Lamp: his own is on; Shows: he holds something up to it.
	void Tick(double Dt, const Vec3& Him, double Thick, bool bLamp, bool bShows);

	Does GetDoes() const { return Now; }
	Vec3 At() const { return Vec3(OffX, OffY, Z); }
	double Yaw() const { return Turn; }                   // which way it looks
	double Tilt() const { return Down; }                  // below level
	bool Sees() const { return bSees; }                   // now
	double Seen() const { return SeenFor; }               // s in a row
	bool HasSeen() const { return bHasSeen; }
	bool WasShown() const { return bWasShown; }

	static constexpr double OffX = 0.55, OffY = 0.0;      // its own pipe stands beside the big one
	static constexpr double Stops = 0.62, Reaches = 6.5, Half = 27.0, Knows = 2.2, OneRound = 34.0, StaresFor = 11.0;

private:
	bool CanSee(const Vec3& Him, double Thick, bool bLamp) const;

	Does Now = Does::Waits;
	double Z = 16.0, Turn = 200.0, Down = 25.0, Clock = 0.0, SeenFor = 0.0, Round = 0.0;
	bool bSees = false, bHasSeen = false, bWasShown = false;
};

struct Rim { double In = 0.0, X = 0.0, Y = 0.0, Big = 0.2; bool bDown = false, bFalls = false; };     // s until it hits the water, where, and how big, m

// Half a minute of lime.
class Rims
{
public:
	void Begin(unsigned Seed);
	// What has hit the water since the last tick; bHit: it has hit him. He is safe within an arm of the pipe.
	std::vector<Rim> Tick(double Dt, double X, double Y, bool& bHit);
	std::vector<Rim> Falls(double Before);                // which of them have come off by now, if they need so many seconds to come down: each of them once
	double Shakes() const;                                // 0 to 1
	bool IsOver() const { return Clock > Lasts + 2.0; }

	static constexpr double Lasts = 28.0, Safe = 0.62;

private:
	std::vector<Rim> All;
	double Clock = 1.0e9;
};

} }
