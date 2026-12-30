// THE DROP - the geometry of a two-point anchor, as plain logic (no engine types), so it can be tested. Metres, degrees.
// Two legs run from two anchors to the master point the rope hangs on. The wider the angle between them, the more of the
// load each one carries: half each when they hang side by side, all of it each at 120 degrees. A rope team keeps it under
// 90, stands clear of the edge while it ties, and puts the point where the load will pull straight away from both.
#pragma once

namespace TD::Mission
{
struct Point3
{
	double X = 0.0;
	double Y = 0.0;
	double Z = 0.0;
};

// The share of the load each of two equal legs carries: 0.5 at 0 degrees, 0.71 at 90, 1.0 at 120, more beyond.
double LegFactor(double AngleDeg);

enum class Reason
{
	None,            // it's good
	LegTooLong,      // the rope doesn't reach that far from one of the anchors
	TooWide,         // the angle
	TooFar,          // too far back: the rope would have to go over the edge somewhere else
	TooClose,        // too near the edge to kneel and tie
	NotTowardsEdge   // the edge is not on the far side from the anchors: the load would pull on one leg only
};

struct MasterLimits
{
	double MaxAngleDeg = 90.0;
	double MinToEdge = 1.5;      // m from the lip
	double MaxToEdge = 4.5;
	double MaxLeg = 14.0;        // m of rope in each leg
	double MaxOffLineDeg = 30.0; // the pull towards the lip against the middle line of the two legs
};

struct MasterCheck
{
	double AngleDeg = 0.0;       // between the legs, at the point
	double Factor = 0.5;         // LegFactor of it
	double ToEdge = 0.0;         // m over the ground to the nearest of the lip
	double LongestLeg = 0.0;     // m
	double OffLineDeg = 0.0;     // how far the pull is off the middle line
	bool bOk = false;
	Reason Why = Reason::None;   // the first thing to put right
};

// A and B: where the legs start (the karabiners on the two anchors). At: where the point would be tied. The lip is the
// clean stretch of edge the rope goes over.
MasterCheck CheckMaster(const Point3& A, const Point3& B, const Point3& At, const Point3& LipFrom, const Point3& LipTo,
	const MasterLimits& Limits = MasterLimits());

const char* ReasonName(Reason R);
}  // namespace TD::Mission
