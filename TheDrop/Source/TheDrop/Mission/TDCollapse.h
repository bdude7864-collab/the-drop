// THE DROP - 2:14 a.m. as plain logic (no engine types), so it can be tested: what the ground going down across the
// river does to a man on a rope under the bridge, and how the power goes with the block. All of it is a function of the
// seconds since the collapse began. ATDMissionBridge hands the numbers on: the tremor to the view
// (UTDHeadMotionComponent::SetTremor), the push to the rope, the blackout to Low Bank's windows and street lamps.
#pragma once

#include <vector>

namespace TD::Mission
{
struct CollapseTuning
{
	// The tremor: low and slow, it builds with the rumble and dies away again.
	double TremorSeconds = 4.2;
	double TremorBuild = 1.6;      // s until it is at its strongest
	double TremorHold = 0.5;       // s it stays there
	double PitchDeg = 1.1;         // the most it tips the view, each way
	double YawDeg = 0.7;
	double RollDeg = 1.7;
	double RightCm = 1.6;          // and moves the eyes
	double UpCm = 2.2;
	// The bridge sways out and back once, and the man on the rope goes with it.
	double PushFrom = 0.3;         // s
	double PushOut = 1.6;          // s of push one way
	double PushBack = 1.8;         // s of push the other way
	double PushBackShare = 0.6;    // weaker than the first
	// The power goes when the shaking is at its strongest.
	double PowerFrom = 1.2;        // s
	double PowerRamp = 0.06;       // s: a lamp takes a moment to go down and to come up
	double PowerLastRamp = 0.3;    // s: the last time it dies slower
};

// The power going: seconds after PowerFrom, and the blackout from then on (0 lit .. 1 dark).
struct PowerStep
{
	double At;
	double To;
};

struct CollapseNow
{
	double Pitch = 0.0;      // degrees added to the view
	double Yaw = 0.0;
	double Roll = 0.0;
	double Right = 0.0;      // cm the eyes move
	double Up = 0.0;
	double Push = 0.0;       // -1..1 of the push on the rope
	double Blackout = 0.0;   // 0 lit .. 1 dark
};

// How it is Seconds after the collapse began (0 and before: nothing yet).
CollapseNow CollapseAt(double Seconds, const CollapseTuning& T = CollapseTuning());

// When all of it is over: nothing moves and Low Bank is dark.
double CollapseEnd(const CollapseTuning& T = CollapseTuning());

// The district's breaker trips and tries again three times, weaker each time, before it stays off. Uneven, and never
// more than three changes in any one second: quicker flashing is a risk for people with photosensitive epilepsy.
const std::vector<PowerStep>& PowerSteps();
}  // namespace TD::Mission
