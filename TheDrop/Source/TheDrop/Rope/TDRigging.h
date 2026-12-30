// THE DROP - engine-agnostic SRT rigging procedures: rigging a rebelay or a deviation on the way down,
// done the way a caver does it, one deliberate step at a time. Plain C++17, SI units (m, s), no Unreal headers.
//
// Rebelay (re-anchoring the rope partway down a pitch, to keep it off a rub point):
//   1 clip the short cowstail into the hanger          you are now tied to the bolt as well as the rope
//   2 tie a figure-8 on a bight in the rope below you  leaving a loop of slack above it
//   3 clip the knot into the hanger with a maillon     and screw the gate shut
//   4 sit onto the cowstail and move the descender     from the slack loop to the rope below the knot   <- no return
//                                                      (sitting on the cowstail swings you in under the bolt)
//   5 weight back on the descender, unclip cowstail    rigged: carry on down
// Deviation (a sling on a side bolt that pulls the rope away from a rub point, no knot):
//   1 clip a sling and karabiner to the hanger
//   2 clip the rope above your descender into it        the rope now runs through the deviation
// On the way back up (ascending on a hand jammer and chest croll):
//   rebelay:   cowstail into the hanger, hand jammer above the knot, stand in the footloop and move the croll above
//              the knot (you are on the pitch above now: the loop's slack lets you down a little), cowstail off
//   deviation: unclip the rope from its karabiner (the rope runs straight again), clip it back in below you
//
// A knot that joins two ropes, in the middle of nowhere (a drop longer than one rope):
//   down: stop a hand's breadth above it; both ascenders onto the rope over the descender, stand up and sit back on
//         them, descender off and on again under the knot, down onto it, ascenders off
//   up:   the hand jammer over the knot, then the croll
//
// Default timings are a competent caver's while hanging on the rope. The descender stays locked and the hands are
// busy for the whole procedure, so the wrapper must block feed, ascending and pushing off while IsActive().
#pragma once

#include "TDRopeSolver.h"

#include <cstdint>
#include <vector>

namespace TD::Rig
{
using TD::Rope::Vec3;

enum class Task : std::uint8_t
{
	None,
	Rebelay,
	Deviation,
	RebelayUp,
	DeviationUp,
	ChangeToUp,     // changeover on the rope: off the descender onto the ascenders
	ChangeToDown,   // and back: off the ascenders onto the descender
	LipUp,          // over an edge the rope bends round, onto the ledge above, still on the rope
	KnotDown,       // past the knot that joins two ropes
	KnotUp
};

enum class Step : std::uint8_t
{
	None,
	ClipCowstail,
	TieKnot,
	ClipKnot,
	TransferDescender,
	UnclipCowstail,
	ClipSling,
	ClipRope,
	MoveJammerAbove,
	MoveCrollAbove,
	UnclipFromDeviation,
	ReclipBelow,
	FitCroll,
	FitJammer,
	RemoveDescender,
	FitDescender,
	SitOnDescender,
	RemoveJammer,
	FeetOnLip,
	JammerOverLip,
	StandOverLip,
	AscendersAbove,   // hand jammer and croll on the rope over the descender
	WeightOnCroll,    // stand up in the footloop, sit back: the descender hangs loose
	DescenderUnder,   // off, and on again under the knot
	DownOntoIt,       // croll off, and down until the descender holds
	AscendersOff,
	JammerOverKnot,
	CrollOverKnot
};

enum class Refusal : std::uint8_t
{
	None,
	NotOnRope,
	Busy,           // another procedure is under way
	NotRigging,     // nothing to advance or cancel
	Moving,         // hang still (descender locked) before starting
	OutOfReach,
	BoltBelow,      // descend until the bolt is at chest height
	BoltAbove,      // the bolt is above your reach
	AlreadyRigged,  // the rope already anchors at / runs through this bolt
	StepRunning,    // the current step isn't finished
	PastNoReturn,   // the descender is already being moved: finish the rebelay
	PulledAway,     // aborted: the body drifted out of reach before the point of no return
	OffRope,        // aborted: no longer on the rope
	NoKnotAbove,    // going up: no rebelay knot just above the chest ascender
	NoDeviationAbove, // going up: no deviation in reach above
	AlreadyAscending, // the ascenders are already on the rope
	AlreadyDescending, // the descender is already on the rope
	NeedDescender,    // going down past a bolt takes the descender: change over first
	NeedAscenders,    // going up past a knot or deviation takes the ascenders: change over first
	NoLipAbove,       // going up: the rope doesn't bend round an edge just above
	NoJointBelow,     // no knot between two ropes within reach below
	NoJointAbove,     // nor above
	JointJammed       // the knot is up against the descender: no room to work, up a little first
};

struct Timings // seconds
{
	double ClipCowstail = 2.0;
	double TieKnot = 10.0;
	double ClipKnot = 4.0;
	double TransferDescender = 8.0;
	double UnclipCowstail = 2.0;
	double ClipSling = 3.0;
	double ClipRope = 3.0;
	double MoveJammerAbove = 4.0;
	double MoveCrollAbove = 8.0;
	double UnclipFromDeviation = 3.0;
	double ReclipBelow = 3.0;
	// changeovers: about 14 s each way, the pace of a practised caver hanging in space
	double FitCroll = 5.0;
	double FitJammer = 3.0;
	double RemoveDescender = 6.0;
	double FitDescender = 6.0;
	double SitOnDescender = 5.0;
	double RemoveJammer = 3.0;
	// over a lip: feet up on the wall under it, the hand ascender over the edge, then stand up over it
	double FeetOnLip = 3.0;
	double JammerOverLip = 4.0;
	double StandOverLip = 6.0;
	// past a joining knot: half a minute for somebody who has done it before
	double AscendersAbove = 6.0;
	double WeightOnCroll = 4.0;
	double DescenderUnder = 8.0;
	double DownOntoIt = 6.0;
	double AscendersOff = 4.0;
	double JammerOverKnot = 3.0;
	double CrollOverKnot = 5.0;
};

struct Limits
{
	double ReachM = 1.10;                // harness (body centre) to bolt: an arm's length plus a lean
	double MaxBoltBelowHarnessM = 0.30;  // lower than this: descend a little first
	double MinRebelayBoltAboveHarnessM = 0.10;  // a rebelay bolt must be above your waist: rigged from lower, sitting
	                                     // onto the new loop is a factor-1.5 fall (4.8 kN in the game)
	double MaxBoltAboveHarnessM = 1.00;  // higher than this: out of reach overhead
	double MaxStartSpeedMps = 0.30;      // hang still before starting (descender locked, no swing)
	double SameBoltM = 0.15;             // an anchor this close to the bolt means it is already rigged there
	double LeaveReachMarginM = 0.40;     // drifting this far past reach before the point of no return aborts
	double SlingLengthM = 0.60;          // deviation sling plus karabiner
	double KnotDropM = 0.08;             // the knot hangs this far below the hanger in its maillon
	double KnotPassReachM = 0.90;        // going up: harness to knot, with the croll up against the knot
	double LipReachM = 1.60;             // going up: harness to the edge the rope bends round (a 1 m deck's top edge,
	                                     // with your head against its underside, standing in the footloop)
	double JointNearM = 0.60;            // going down: the joining knot this far below the descender, or nearer
	double JointTooNearM = 0.08;         // and not as near as this
	double JointUpReachM = 0.80;         // going up: rope between the croll and the knot
	double JointBelowM = 0.30;           // how far under the knot he sits afterwards
};

// What the procedure needs to know about the climber each frame (solver units).
struct Situation
{
	bool bOnRope = false;
	Vec3 Harness;
	Vec3 Velocity;
	const std::vector<TD::Rope::RopePoint>* Points = nullptr; // active anchor first, then deviations and wraps
	int PitchesAbove = 0;                                     // > 0: the active anchor is a rebelay knot
	double JointBelow = 1e9, JointAbove = 1e9;                // m of rope to the nearest knot that joins two ropes

	static Situation FromSolver(const TD::Rope::RopeSolver& Solver);
};

enum class EffectKind : std::uint8_t
{
	None,
	AddRebelay,      // re-anchor the rope at Position (the knot in its maillon)
	PassDeviation,   // the rope now runs through a karabiner at Position
	PassRebelayUp,   // change onto the pitch above the rebelay knot
	RemoveDeviation, // the rope no longer runs through the deviation at Position
	SwitchToAscent,  // the descender is off: the climber is on the ascenders
	SwitchToDescent, // the ascenders are off: the climber is on the descender
	PassLipUp,       // the climber is over the edge at Position, on the ledge above
	PassJointDown,   // sits down under the joining knot, JointBelowM lower
	PassJointUp      // stands up with both ascenders over it
};

struct Effect
{
	EffectKind Kind = EffectKind::None;
	Vec3 Position;
};

class Procedure
{
public:
	Timings Time;
	Limits Limit;

	// Starts the first step at once. Refusal::None on success. For the way up, Bolt is ignored: the knot or deviation
	// comes from the rope itself (BeginUp picks whichever is in reach).
	Refusal Begin(Task InTask, const Vec3& Bolt, const Situation& S);
	// Going up: the rebelay knot (Rebelay) or a deviation (Deviation) just above, whichever the climber asked for.
	Refusal BeginUp(Task Kind, const Situation& S);
	// Starts the next step once the current one has finished.
	Refusal Advance();
	// Backs out (unclips whatever was clipped). Refused once the descender is being moved.
	Refusal Cancel();
	// Runs the current step. When a step starts or completes that changes the rope, returns that change for the caller
	// to apply (sitting onto the cowstail re-anchors the climber at the rebelay as the transfer starts; the deviation
	// takes the rope when the karabiner is clipped).
	Effect Tick(double Dt, const Situation& S);

	bool IsActive() const { return CurrentTask != Task::None; }
	bool IsStepRunning() const { return bRunning; }
	bool CanCancel() const;
	Task GetTask() const { return CurrentTask; }
	Step GetStep() const { return CurrentStep; }
	Step GetNextStep() const;           // what Advance() would start; None when the current step is the last
	int GetStepNumber() const;          // 1-based position of the current step in its task, 0 when idle
	int GetStepCount() const;           // steps in the current task
	double GetStepElapsed() const { return Elapsed; }
	double GetStepDuration() const;
	const Vec3& GetBolt() const { return BoltPosition; }
	Refusal GetLastAbort() const { return LastAbort; }   // why the last task stopped early (None if it didn't)
	Task GetLastCompleted() const { return LastCompleted; }

private:
	void Finish();
	void Abort(Refusal Why);
	Effect StartEffectOf(Step Started) const;
	Effect EndEffectOf(Step Done, const Situation& S) const;

	Task CurrentTask = Task::None;
	Step CurrentStep = Step::None;
	bool bRunning = false;
	bool bStartPending = false;   // the step was started since the last Tick: its start effect is still due
	double Elapsed = 0.0;
	Vec3 BoltPosition;
	Refusal LastAbort = Refusal::None;
	Task LastCompleted = Task::None;
};

double StepSeconds(const Timings& T, Step S);
const char* StepLabel(Step S);
const char* RefusalLabel(Refusal R);
const char* TaskLabel(Task T);

// Where a deviation karabiner settles once the climber lets go and hangs below it: the sling lines up with the
// resultant of the two rope pulls on the karabiner (up towards the rope above, straight down to the climber).
// Hangs straight down if those cancel (the rope already runs through the bolt).
Vec3 DeviationKarabiner(const Vec3& Bolt, const Vec3& RopeAbove, double SlingLength);
} // namespace TD::Rig
