// THE DROP - a roof full of small lights that are hungry: they go out where a lamp touches them, and come back one by one when it is dark again. And eyes that take a quarter of a minute until
// they see them. Mission 4.3; no engine in here: unreal/RopeTests/test_stars.cpp. Metres; the roof is a flat grid over the lake, each cell stands for the lights in it.
#pragma once

#include "Rope/TDRopeSolver.h"

#include <vector>

namespace TD { namespace Stars {

using TD::Rope::Vec3;

class Sky
{
public:
	Sky(double InLong, double InWide, double InHigh, int InAcross, int InDeep, unsigned Seed);

	void Tick(double Dt, bool bLamp, const Vec3& Eye, const Vec3& Looks);
	double Lit(int X, int Y) const { return Is[Where(X, Y)]; }                 // 0 to 1
	double Share() const;                                                      // how many burn, 0 to 1
	Vec3 Cell(int X, int Y) const;                                             // its middle; x along, y across, the middle of the lake is 0
	int Across() const { return Nx; }
	int Deep() const { return Ny; }

	static constexpr double Core = 0.82, Rim = 0.45;                           // cosines: in there they go out, up to there they shrink
	static constexpr double GoesOut = 0.9, Returns = 3.5;                      // s
	static constexpr double Soonest = 9.0, Latest = 40.0;                      // s that they wait in the dark

private:
	std::size_t Where(int X, int Y) const { return static_cast<std::size_t>(Y * Nx + X); }

	double Long, Wide, High;
	int Nx, Ny;
	std::vector<double> Is, Waits, Each;                                       // how bright, how long it still waits, and how long each of them waits every time
};

// How much of the dark his eyes make use of: 0 right after his lamp, a third after three seconds, nearly all of it after eighteen.
class Eyes
{
public:
	void Tick(double Dt, bool bLamp);
	double Dark() const { return Used; }

private:
	double Used = 0.0, Since = 0.0;
};

// A column seen against the lights: how wide it looks, in degrees, and whether somebody at Eye who looks there can make it out at all.
double Looks(const Vec3& Eye, double AtX, double AtY, double Thick);
bool CanTell(const Vec3& Eye, double AtX, double AtY, double Thick, double Dark, double Share);

} }
