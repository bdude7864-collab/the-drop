// THE DROP - a rope stretched from one bank to the other, with somebody hanging from it on a pulley, as plain statics (no engine types), so it can be tested.
// The skill of mission 2.7 lies in here: a line has to hang. Hauled tight it keeps him out of the water and pulls all the harder at what it is tied to; let out it spares the
// anchors and dips him in the river. Lengths in metres, forces in kilonewtons (a hundred kilos hanging still are about one).
#pragma once

namespace TD::Rope
{
struct LineAcross
{
	double Span = 12.0;        // from anchor to anchor, measured level
	double Rise = 0.0;         // the far anchor is that much higher than the near one
	double Length = 12.4;      // of rope between them, as it lies on the ground, not pulled
	double Stiffness = 33.0;   // the pull that would make it twice as long: 10.5 mm rope for climbing on, not for falling into
};

struct Hang
{
	double Below = 0.0;        // he hangs that far under the level of the near anchor (above 0: lower)
	double Sag = 0.0;          // and that far under the straight line between the two
	double Tension = 0.0;      // in the rope, the same on both sides of a pulley: what pulls at each anchor
	double Towards = 0.0;      // what draws him along: above 0 to the far bank, below 0 back. To go on he has to pull that much against it
};

double StraightOf(const LineAcross& L);                          // how far it is from anchor to anchor
double PullOf(const LineAcross& L);                              // what the empty line pulls with, 0: it is slack
double LengthForPull(const LineAcross& L, double Pull);          // how much rope lies between them when it has been hauled that tight

// Load hangs at Along metres from the near anchor. Sideways: what the river does to somebody whose legs are in it; it makes the line pull harder, and hang no higher.
Hang HangAt(const LineAcross& L, double Along, double Load, double Sideways = 0.0);

double RestsAt(const LineAcross& L, double Load);                // where a pulley comes to a stand by itself
Hang Worst(const LineAcross& L, double Load);                    // where it pulls hardest

// The river takes hold of what is in it: Deep metres of a man, in water that goes at Speed m/s.
double WaterPull(double Deep, double Speed);
}  // namespace TD::Rope
