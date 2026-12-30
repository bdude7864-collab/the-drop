// THE DROP - where a person looks, and blinking. See TDGaze.h.
#include "TDGaze.h"

#include <algorithm>
#include <cmath>

namespace TD::Cast
{
namespace
{
double Clamp(double V, double Limit) { return (std::max)(-Limit, (std::min)(Limit, V)); }

double Towards(double From, double To, double Step) { return From + Clamp(To - From, Step); }
} // namespace

Gaze::Gaze(std::uint32_t Seed)
	: State(Seed * 2654435761u + 0x9E3779B9u)
{
	State = State != 0u ? State : 1u;
	for (int I = 0; I < 4; ++I)
	{
		Random();
	}
}

double Gaze::Random()
{
	State ^= State << 13;
	State ^= State >> 17;
	State ^= State << 5;
	return State / 4294967296.0;
}

double Gaze::NextBlinkIn() { return Spec.BlinkMinSeconds + (Spec.BlinkMaxSeconds - Spec.BlinkMinSeconds) * Random(); }

// The exact solution of a critically damped spring, so the size of the step does not matter; the speed limit works like a goal that
// is never far ahead.
void Gaze::Spring::Step(double Dt, double Seconds, double MaxSpeed, double Limit)
{
	const double Omega = 2.0 / (std::max)(Seconds, 1e-3);
	const double Ahead = Clamp(Goal - At, MaxSpeed * Seconds * 0.5);
	const double Target = At + Ahead;
	const double X = At - Target;
	const double Temp = (Speed + Omega * X) * Dt;
	const double Decay = std::exp(-Omega * Dt);
	const double Next = Target + (X + Temp) * Decay;
	Speed = (Speed - Omega * Temp) * Decay;
	const double Moved = Clamp(Next - At, MaxSpeed * Dt);
	const double New = Clamp(At + Moved, Limit);
	if (New != Next)
	{
		Speed = Clamp(Speed, MaxSpeed);
	}
	At = New;
}

void Gaze::Blink(double Dt)
{
	if (BlinkClock >= 0.0)
	{
		BlinkClock += Dt;
		if (BlinkClock >= Spec.BlinkSeconds)
		{
			BlinkClock = -1.0;
			UntilBlink = NextBlinkIn();
		}
	}
	else
	{
		UntilBlink -= Dt;
		if (UntilBlink <= 0.0)
		{
			BlinkClock = 0.0;
		}
	}
	const double Shut = Spec.BlinkSeconds / 3.0;
	Pose.Lid = BlinkClock < 0.0 ? 0.0 : BlinkClock < Shut ? BlinkClock / Shut : (std::max)(0.0, 1.0 - (BlinkClock - Shut) / (Spec.BlinkSeconds - Shut));
}

void Gaze::Tick(double Dt, const GazeInput& In)
{
	if (!(Dt > 0.0) || !std::isfinite(Dt))
	{
		return;
	}
	Dt = (std::min)(Dt, 0.1);
	if (UntilBlink < 0.0 && BlinkClock < 0.0)
	{
		UntilBlink = NextBlinkIn();
	}

	const bool bThere = In.bHasTarget && std::isfinite(In.TargetYaw) && std::isfinite(In.TargetPitch) && std::isfinite(In.TargetCm) && std::fabs(In.TargetYaw) <= Spec.LoseYaw;
	bLooking = bThere && In.TargetCm < Spec.NoticeCm ? true : bLooking && bThere && In.TargetCm <= Spec.LoseCm;
	const double AimYaw = bLooking ? In.TargetYaw : 0.0;
	const double AimPitch = bLooking ? In.TargetPitch : 0.0;

	if (std::hypot(AimYaw - LastAimYaw, AimPitch - LastAimPitch) > Spec.BlinkOnTurn && BlinkClock < 0.0)
	{
		BlinkClock = 0.0;
	}
	LastAimYaw = AimYaw;
	LastAimPitch = AimPitch;
	Blink(Dt);

	if (!bLooking)
	{
		Yaw.Goal = 0.0;
		Pitch.Goal = 0.0;
	}
	else if (std::hypot(AimYaw - Yaw.Goal, AimPitch - Pitch.Goal) > Spec.EyesOnly)
	{
		Yaw.Goal = Clamp(Spec.HeadShare * AimYaw, Spec.HeadMaxYaw);
		Pitch.Goal = Clamp(Spec.HeadShare * AimPitch, Spec.HeadMaxPitch);
	}

	// small steps, so that eyes and head agree at every frame rate
	const int Steps = static_cast<int>(std::ceil(Dt / 0.005));
	const double Step = Dt / Steps;
	for (int I = 0; I < Steps; ++I)
	{
		Yaw.Step(Step, Spec.HeadSmoothSeconds, Spec.HeadMaxSpeed, Spec.HeadMaxYaw);
		Pitch.Step(Step, Spec.HeadSmoothSeconds, Spec.HeadMaxSpeed, Spec.HeadMaxPitch);
		Pose.EyeYaw = Towards(Pose.EyeYaw, Clamp(AimYaw - Yaw.At, Spec.EyeMaxYaw), Spec.EyeMaxSpeed * Step);
		Pose.EyePitch = Towards(Pose.EyePitch, Clamp(AimPitch - Pitch.At, Spec.EyeMaxPitch), Spec.EyeMaxSpeed * Step);
	}
	Pose.HeadYaw = Yaw.At;
	Pose.HeadPitch = Pitch.At;
}
} // namespace TD::Cast
