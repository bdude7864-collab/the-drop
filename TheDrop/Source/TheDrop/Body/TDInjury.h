// THE DROP - injuries from falls, swings into rock and rope catches. Plain C++17, SI units, no Unreal headers.
//
// Four ways a body gets hurt here, each with its own measure:
//   landing       feet-first impact speed (m/s) on the ground, scaled by how hard the surface is
//   swing-in      speed into rock while hanging on the rope (m/s): side-on, so it hurts at lower speeds
//   rope catch    peak force on the harness when the rope stops a fall (N)
//   glass         speed into a window pane that breaks (m/s): the cuts, not the blow
// Thresholds follow fall-injury and fall-arrest practice for a healthy adult: a drop of about 2 m (6 m/s) starts
// spraining ankles, 3-6 m (8-11 m/s) breaks legs, 10 m (14 m/s) and up is usually fatal; harness forces of
// 6 kN are where fall-arrest standards say injury starts, 12 kN is the most a dynamic rope may ever deliver.
// Injuries add up: what you can still do (walk, climb, rig) depends on the worst one and how many you have.
// A med kit treats one injury once (cleans and dresses a cut, straps a sprain, splints a fracture), which takes it one
// step down: a treated minor injury stops slowing you, a splinted fracture still does, a little.
#pragma once

#include <cstdint>
#include <vector>

namespace TD::Body
{
enum class Severity : std::uint8_t
{
	None,      // nothing
	Jolt,      // winded for a moment, no lasting harm
	Minor,     // sprain, bruised ribs: slower
	Serious,   // fracture: much slower, climbing hurts
	Critical,  // can barely move
	Fatal
};

enum class Cause : std::uint8_t
{
	Landing,
	SwingIntoRock,
	RopeCatch,
	GlassCut,
	Glim,
	Shock,
	Rock
};

struct Thresholds
{
	// Landing, feet first, m/s at a surface hardness of 1 (rock, concrete, asphalt).
	double LandJolt = 4.0, LandMinor = 6.0, LandSerious = 8.0, LandCritical = 11.0, LandFatal = 14.0;
	// Swinging into rock on the rope, m/s into the surface.
	// 3.5 m/s: below that you take a swing into the rock on your feet and hands (2.5 winded testers at every wall)
	double SwingJolt = 3.5, SwingMinor = 4.0, SwingSerious = 6.0, SwingCritical = 8.5, SwingFatal = 11.0;
	// Peak harness force on a rope catch, N.
	double CatchJolt = 3000.0, CatchMinor = 6000.0, CatchSerious = 9000.0, CatchCritical = 12000.0, CatchFatal = 16000.0;
	// Going through window glass, m/s into the pane: a stumble that breaks it scratches your hands, a jog through it
	// cuts hands and forearms (stitches), a run or a fall into it cuts deep, and the worst cut arteries.
	double GlassJolt = 1.0, GlassMinor = 2.0, GlassSerious = 4.0, GlassCritical = 7.0, GlassFatal = 11.0;
};

struct Effects
{
	double MoveSpeed = 1.0;      // x walking speed
	double ClimbRate = 1.0;      // x ascending stroke rate
	double RigTime = 1.0;        // x time to do a rigging step
	double WindedSeconds = 0.0;  // hands useless right after the hit (no rigging, climbing or braking changes)
	bool bDead = false;
};

// One lasting injury (minor and up) and whether a med kit has been on it.
struct Injury
{
	Severity Taken = Severity::Minor;
	Cause From = Cause::Landing;
	bool bTreated = false;

	// What it does to you now: a treated injury counts one step lighter.
	Severity Now() const;
};

struct Treatment
{
	bool bDone = false;               // false: nothing left to treat
	Severity Was = Severity::None;
	Severity Now = Severity::None;
	Cause From = Cause::Landing;
};

class Condition
{
public:
	Thresholds Limits;

	// Each returns the severity of this hit and adds it to the condition.
	Severity Land(double ImpactSpeedMps, double SurfaceHardness = 1.0);
	Severity SwingInto(double SpeedIntoRockMps);
	Severity Catch(double PeakForceN);
	Severity CutBy(double SpeedIntoGlassMps);
	Severity Add(Severity S, Cause From = Cause::Landing);

	// A med kit on the worst untreated injury (the latest of equals). Nothing to treat, or dead: bDone is false.
	Treatment Treat();
	bool CanTreat() const { return NextToTreat() != nullptr; }
	// The injury the next med kit would go on, or nullptr.
	const Injury* NextToTreat() const;
	const std::vector<Injury>& GetInjuries() const { return Injuries; }

	Severity GetWorst() const { return Worst; }
	int GetInjuryCount() const { return Count; }
	bool IsDead() const { return Worst == Severity::Fatal; }
	// What the body can do now (winded time is for the hit just taken).
	Effects GetEffects() const;
	double GetLastWindedSeconds() const { return LastWinded; }
	void Reset();

private:
	void Recount();

	std::vector<Injury> Injuries;
	bool bWinded = false;   // a hit that only knocked the wind out of you (shows as the worst until something worse)
	Severity Worst = Severity::None;
	int Count = 0;          // injuries that still hurt (Minor and up, after treatment)
	double LastWinded = 0.0;
};

Severity Classify(double Value, double Jolt, double Minor, double Serious, double Critical, double Fatal);
double WindedSecondsFor(Severity S);
const char* SeverityLabel(Severity S);
const char* CauseLabel(Cause C);
// What the injury is, for the readout and the med kit: "sprained ankle", "cut hands", "cracked ribs".
const char* InjuryLabel(Severity S, Cause C);
} // namespace TD::Body
