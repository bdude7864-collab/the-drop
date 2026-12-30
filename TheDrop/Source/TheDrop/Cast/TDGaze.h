// THE DROP - where a person looks: the eyes first, then the head, and blinking. Plain C++17, no Unreal headers (tested
// offline).
//
// Somebody who stands still and stares straight ahead looks dead. A person who notices you moves their eyes first, the
// head follows and takes most of the turn, and they blink. All angles are degrees in the person's own space: yaw 0 is
// straight ahead and positive to the right, pitch is positive up. The eyes are measured relative to the head, so the
// line of sight is head + eyes.
#pragma once

#include <cstdint>

namespace TD::Cast
{
struct GazeSpec
{
	double NoticeCm = 600.0;          // looks at someone who comes closer than this
	double LoseCm = 750.0;            // and only lets go when they are farther away than this
	double LoseYaw = 110.0;           // lets go of someone who walks behind them, on either side
	double HeadMaxYaw = 65.0;
	double HeadMaxPitch = 35.0;
	double EyeMaxYaw = 32.0;
	double EyeMaxPitch = 22.0;
	double EyesOnly = 10.0;           // a target this close to where the head is going leaves the head alone
	double HeadShare = 0.75;          // how much of the turn the head takes; the eyes hold the rest
	double HeadSmoothSeconds = 0.35;  // time constant of the head's critically damped follow
	double HeadMaxSpeed = 200.0;      // degrees a second
	double EyeMaxSpeed = 480.0;       // degrees a second
	double BlinkMinSeconds = 1.5;     // from the end of one blink to the start of the next: random in this range
	double BlinkMaxSeconds = 7.0;
	double BlinkSeconds = 0.16;       // one whole blink
	double BlinkOnTurn = 25.0;        // a gaze shift larger than this brings a blink with it
};

struct GazeInput
{
	bool bHasTarget = false;
	double TargetYaw = 0.0;           // direction to the target's eyes, in the person's space
	double TargetPitch = 0.0;
	double TargetCm = 0.0;            // distance to them
};

struct GazePose
{
	double HeadYaw = 0.0;
	double HeadPitch = 0.0;
	double EyeYaw = 0.0;              // relative to the head
	double EyePitch = 0.0;
	double Lid = 0.0;                 // 0 open, 1 closed
};

class Gaze
{
public:
	GazeSpec Spec;

	explicit Gaze(std::uint32_t Seed = 1);

	void Tick(double Dt, const GazeInput& In);
	const GazePose& Get() const { return Pose; }
	// True while somebody holds this person's attention.
	bool IsLooking() const { return bLooking; }
	// A blink that comes with something else, a look away for instance. Nothing happens in the middle of one.
	void BlinkNow() { BlinkClock = BlinkClock < 0.0 ? 0.0 : BlinkClock; }

private:
	struct Spring
	{
		double At = 0.0;
		double Speed = 0.0;
		double Goal = 0.0;
		void Step(double Dt, double Seconds, double MaxSpeed, double Limit);
	};

	double Random();   // 0 up to 1
	double NextBlinkIn();
	void Blink(double Dt);

	GazePose Pose;
	bool bLooking = false;
	Spring Yaw;
	Spring Pitch;
	double LastAimYaw = 0.0;
	double LastAimPitch = 0.0;
	double BlinkClock = -1.0;   // seconds into a blink, below 0 between two blinks
	double UntilBlink = -1.0;   // drawn on the first tick, when Spec has its final values
	std::uint32_t State;
};
} // namespace TD::Cast
