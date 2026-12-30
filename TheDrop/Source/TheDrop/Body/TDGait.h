// THE DROP - how a body on foot moves the head: steps per second, the bob and sway of each step, the knees taking
// a landing and the drop into a crouch. Plain C++17, no Unreal headers. Speeds in m/s, offsets in cm and degrees.
//
// Measured gait of healthy adults: walking cadence is about 96 steps/min at 1 m/s and 112 at 1.5 m/s, a jog about
// 160. Walking, the head rides on the centre of mass: lowest at each foot strike (about 3 cm lower per m/s of
// speed), back up at standing height over the straight stance leg, and swaying 3-4 cm side to side over each stance
// foot. A jog bounces 7-8 cm. The eyes and neck steady the view against most of that, so the camera shows a share of
// the real travel (Tuning::Scale). Landing, the knees soak up the impact: the view dips and nods, more for harder
// landings, and is back in about 0.7 s. Every spring here is critically damped: nothing overshoots or wobbles.
#pragma once

#include <cstdint>

namespace TD::Body::Gait
{
enum class Mode : std::uint8_t
{
	Walk,
	Jog,
	Crouch
};

struct Tuning
{
	double Scale = 0.35;           // share of the real head travel the view shows (eyes and neck steady the rest)
	double WalkDropPerMps = 3.2;   // cm the head is lower at a foot strike, per m/s of walking speed (real)
	double JogBounce = 7.5;        // cm top to bottom at a jog (real)
	double CrouchShare = 0.5;      // bent knees keep the head level: share of the walking drop
	double SwayWalk = 3.5;         // cm side to side over the stance feet, walking (real)
	double SwayJog = 2.5;          // narrower steps at a jog
	double SwayFullSpeed = 0.8;    // m/s; slower shuffles sway less
	double RollWalk = 0.25;        // degrees the view tips toward the stance foot
	double RollJog = 0.4;
	double MinSpeed = 0.15;        // m/s; slower than this you are standing, not stepping
	double RiseSeconds = 0.18;     // time constant: the first steps build up to the full motion
	double FallSeconds = 0.1;      // time constant: settling when you stop or leave the ground
	double LandMinSpeed = 1.0;     // m/s; softer landings don't show
	double LandDipPerMps = 2.2;    // cm of dip per m/s above LandMinSpeed
	double LandDipMax = 14.0;      // cm
	double LandNodMinSpeed = 1.5;  // m/s
	double LandNodPerMps = 0.6;    // degrees of nod per m/s above LandNodMinSpeed
	double LandNodMax = 4.0;       // degrees
	double LandOmega = 8.0;        // 1/s: the dip bottoms out 1/8 s after touchdown and is gone in about 0.7 s
	double CrouchOmega = 13.0;     // 1/s: down into a crouch or back up in about 0.35 s
};

// Steps per second at a ground speed (m/s) in a gait.
double Cadence(double SpeedMps, Mode Gait);

// Moves X (with velocity V) toward Target as a critically damped spring of natural frequency Omega (1/s) over Dt
// seconds. Exact, so it is stable at any frame time.
void SpringStep(double& X, double& V, double Target, double Omega, double Dt);

class HeadMotion
{
public:
	HeadMotion() = default;
	explicit HeadMotion(const Tuning& InTuning) : T(InTuning) {}

	// Advances Dt seconds at a ground speed (m/s) in a gait, feet on the ground or not. Returns how many feet
	// struck the ground in that time (0 or 1 at any normal frame rate).
	int Step(double Dt, double SpeedMps, Mode Gait, bool bOnGround);

	// The feet hit the ground at this speed (m/s, downward).
	void Land(double ImpactSpeedMps);

	// How far below standing eye height the eyes should settle (cm, negative is down); 0 when standing.
	void SetCrouchDrop(double Cm) { CrouchTarget = Cm; }

	// The view's offset from standing still, in the body's frame: cm up and to the right, degrees of roll (toward
	// the stance foot) and pitch (up; a landing nods it down). Up() is the sum of the gait, landing and crouch parts.
	double GaitUp() const { return GaitUpCm; }
	double LandUp() const { return LandX; }
	double CrouchUp() const { return CrouchX; }
	double Up() const { return GaitUpCm + LandX + CrouchX; }
	double Right() const { return SwayRightCm; }
	double Roll() const { return RollDeg; }
	double Pitch() const { return NodX; }

	// Which foot struck last, how many strikes so far, and where in the step we are (0 = a foot strike).
	bool LastFootLeft() const { return (Steps % 2) == 0; }
	int StepCount() const { return Steps; }
	double Phase() const { return StepPhase; }

	const Tuning& GetTuning() const { return T; }

private:
	Tuning T;
	double StepPhase = 0.5;   // standing still counts as mid-stance: the first strike comes half a step in
	int Steps = 0;            // even counts land the left foot
	double AmpUp = 0.0;       // real head travel (cm, degrees), eased toward what this speed and gait give
	double AmpSway = 0.0;
	double AmpRoll = 0.0;
	double GaitUpCm = 0.0;
	double SwayRightCm = 0.0;
	double RollDeg = 0.0;
	double LandX = 0.0, LandV = 0.0;   // landing dip, cm
	double NodX = 0.0, NodV = 0.0;     // landing nod, degrees
	double CrouchTarget = 0.0, CrouchX = 0.0, CrouchV = 0.0;
};
} // namespace TD::Body::Gait
