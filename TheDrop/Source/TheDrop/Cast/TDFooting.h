// THE DROP - feet that stay where they stand. Plain C++17, no Unreal headers (tested offline: unreal/RopeTests/test_footing.cpp).
//
// Recorded loops are faded into each other, and people are turned where they stand. Either way their feet would slide over the ground.
// So a foot stays where it was put down. When the body wants it too far from there it is lifted and put down where it belongs, first
// one and then the other: whoever turns round takes steps.
#pragma once

namespace TD::Cast
{
struct FootingSpec
{
	double StepCm = 7.0;            // this far from where the body wants it a foot is lifted and put down anew ...
	double StepDegrees = 20.0;      // ... or turned this far away from there
	double SecondsCalm = 0.38;      // one step of somebody who has time ...
	double SecondsScared = 0.18;    // ... and of somebody who whirls round
	double LiftCm = 5.5;
	double ToesHang = 14.0;         // degrees, while the foot is in the air
	double LeadSeconds = 0.10;      // while they turn a foot comes down where the body will be a moment later ...
	double LeadCm = 14.0;           // ... but not farther ahead than this
	double LeadDegrees = 35.0;
	double OtherAt = 0.62;          // this much of a step done, and the other foot may leave the ground if it is in a hurry
	double SnapCm = 90.0;           // they were put somewhere else: no step gets there
};

struct Foot
{
	double X = 0.0;                 // the ankle in the world, cm
	double Y = 0.0;
	double Z = 0.0;
	double Yaw = 0.0;               // where the toes point, degrees
	double Toes = 0.0;              // degrees they hang down
};

class Footing
{
public:
	FootingSpec Spec;

	// From here on they stand wherever the next Tick wants the feet.
	void Reset() { bStands = false; }
	// Want: where the body has the left and the right foot now. Haste: 0 at their ease, 1 in terror.
	void Tick(double Dt, const Foot (&Want)[2], double Haste);
	const Foot& Get(int Side) const { return At[Side]; }
	// 0 while a foot stands, up to 1 in the middle of its step.
	double GetAir(int Side) const { return Air[Side]; }
	int GetSteps() const { return Steps; }

private:
	bool bStands = false;
	int Steps = 0;
	Foot At[2];
	Foot From[2];
	Foot Last[2];
	Foot Speed[2];                  // of what the body wants, a second
	double Way[2] = {-1.0, -1.0};   // of a step, 0 to 1; below 0 the foot stands
	double Air[2] = {0.0, 0.0};
};

struct LegPoint
{
	double X = 0.0;
	double Y = 0.0;
	double Z = 0.0;
};

struct Leg
{
	LegPoint Hip;
	LegPoint Knee;
	LegPoint Ankle;
};

// The same leg with its ankle at Ankle: the knee bends to where it bent before (to Forward if the leg was straight). An ankle out of
// reach comes as near as the leg allows. OutBend is the direction the knee points to, at right angles to the leg.
Leg BendLeg(const Leg& Was, const LegPoint& Ankle, const LegPoint& Forward, LegPoint& OutBend);
} // namespace TD::Cast
