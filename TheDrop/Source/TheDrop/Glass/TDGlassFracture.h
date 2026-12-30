// THE DROP - how a window pane breaks. Plain C++17, SI units (m), no Unreal headers.
//
// Old windows are annealed (ordinary float) glass, which doesn't crumble into cubes like tempered glass: it cracks
// outward from the point of impact in long radial cracks, joined by roughly concentric cracks, so it falls apart in
// wedge-shaped daggers that get bigger away from the hit, with a little crushed glass right where it was struck.
// Fracture() lays that pattern over a pane: rays from the impact point at jittered angles, crossed by wavy rings whose
// spacing grows outward, each cell clipped to the pane. Pieces along the frame far from the hit tend to stay put, held
// by the putty, as they do in real broken windows.
#pragma once

#include <cstdint>
#include <vector>

namespace TD::Glass
{
struct Vec2
{
	double X = 0.0;
	double Y = 0.0;
};

struct FractureParams
{
	int MinRays = 9;              // radial cracks
	int MaxRays = 14;
	double RayJitter = 0.35;      // fraction of the even angular step
	double FirstRing = 0.07;      // m: the crushed zone around the hit
	double RingGrowth = 1.75;     // each ring this much further out than the last
	double RingWobble = 0.15;     // +/- fraction of the radius, per ray (cracks are not circles)
	double RingSkip = 0.4;        // chance a concentric crack doesn't run across a wedge (outer rings), making
	                              // the long daggers real windows break into
	double MinShardArea = 4e-4;   // m^2 (2 x 2 cm): smaller bits are dust, not shards
	double FrameHoldDistance = 0.45;  // shards touching the frame further than this share of the farthest shard's
	                                  // distance from the hit may stay in the frame
	double FrameHoldChance = 0.6;
};

struct Shard
{
	std::vector<Vec2> Outline;    // convex, counter-clockwise, pane coordinates (0..Width, 0..Height)
	Vec2 Centroid;
	double Area = 0.0;            // m^2
	bool bStaysInFrame = false;   // held by the frame: doesn't fall
};

// Breaks a Width x Height pane hit at Impact (pane coordinates). The same Seed gives the same pattern.
std::vector<Shard> Fracture(double Width, double Height, const Vec2& Impact, std::uint32_t Seed, const FractureParams& Params = FractureParams());

// A pane that has been through the collapse. Wear is the same 0..1 the walls use (0 at the street, 1 at the floor of
// the hole, square root of depth): the deeper the pane, the likelier it starts cracked, holed (only the pieces the
// putty holds are left in the frame) or gone. At the street about 1 in 20 panes is damaged; a quarter of the way to the
// full wear (about 40 m down) nearly half; at the bottom almost all, two in three of them empty frames.
enum class PaneStart : std::uint8_t
{
	Intact,
	Cracked,
	Holed,
	Gone
};

struct PaneStartOdds
{
	double Intact = 1.0;
	double Cracked = 0.0;
	double Holed = 0.0;
	double Gone = 0.0;
};

PaneStartOdds StartOdds(double Wear);
PaneStart StartState(double Wear, std::uint32_t Seed);   // the same Seed always gives the same state

double PolygonArea(const std::vector<Vec2>& Outline);      // signed: > 0 counter-clockwise
bool IsConvex(const std::vector<Vec2>& Outline);
} // namespace TD::Glass
