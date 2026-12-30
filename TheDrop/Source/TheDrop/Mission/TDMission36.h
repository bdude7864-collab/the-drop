// THE DROP - mission 3.6 "Theo's Line" as plain logic (no engine types), so it can be tested. A teacher who has himself checked by his pupil, a hand on a rope, one good leg, and a hundred and
// forty metres of hauling with five to one.
#pragma once

#include "TDFeel.h"
#include "TDYoyo.h"

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::Line36
{
enum class Step
{
	Meet,        // crutches in the passage
	Check,       // legs, waist, chest, helmet, and the ring
	Over,        // a hand on the rope
	Knot,        // it is dead
	Floor,       // he lies there, and has the room shown to him
	Bolt,        // the rope out of the rebelay
	Rig,         // bag, clamp, pulleys
	Slack,       // I'm still sat here
	Haul,        // off the floor, and the rhythm
	Pass,        // the knot through the pulley
	Half,        // what he says
	Sill,        // three metres
	Sat,
	Done
};

constexpr int Checks = 5;                 // legs, waist, chest, helmet, ring
constexpr int PassSteps = 4;              // second clamp, down on to it, pulley round the knot, first clamp off
constexpr double HaulFor = 3.0;           // m off the floor until the screen goes dark
constexpr double HalfFor = 2.0;           // m in the middle
constexpr double SillFor = 3.0;           // m at the end

enum class CueKind
{
	Say, Radio, There, Prompt,        // There: somebody who stands beside him
	Sits,        // Theo comes and sits down
	Goes,        // and goes over the sill
	Room,        // everything the drone has left
	Later,       // dark, and light again further on: Knot, Half, Sill
	In,          // over the sill with him
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
};

struct Input
{
	bool bSits = false;                       // Theo has sat down
	bool bSeen[Checks] = {};                  // what of the five he has had his hands on, in that order
	bool bHand = false;                       // his hand is on the rope
	bool bFelt = false;                       // and has been for a while since the last word
	TD::Feel::Does Does = TD::Feel::Does::Waits;
	double Down = 0.0;                        // m under the sill
	double Still = 0.0;                       // s that nothing has moved
	bool bAtKnot = false, bPastKnot = false, bOnFloor = false;
	bool bCalled = false;                     // he has called down since the rope went dead
	bool bLit = false;                        // the lights have gone out again
	bool bOut = false;                        // the rope is out of the rebelay
	bool bBack = false;                       // and he is in the window again, off the rope
	bool bBag = false, bClamp = false, bPulleys = false;
	int Wrong = 0;                            // how often he wanted the pulleys before the clamp
	double Taken = 0.0;                       // m of rope that have come in
	bool bOff = false;                        // Theo is off the floor
	TD::Yoyo::Feels Feels = TD::Yoyo::Feels::Calm;
	int Passed = 0;                           // of the four at the knot
	double Hauled = 0.0;                      // m since this part began
	bool bIn = false;                         // he lies in the window
	bool bBusy = false;
	bool bSpoken = false;
};

struct Tuning
{
	double StartDelay = 1.5;
	double RemindEvery = 35.0;
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}
	std::vector<Cue> Tick(double Dt, const Input& In);
	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	std::vector<Cue> GoTo(Step Next);

private:
	struct Beat
	{
		double Wait = 0.0;
		CueKind Kind = CueKind::Say;
		std::string Text;
		Step Until = Step::Done;
	};

	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Listen(const Input& In);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	Cue Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Meet;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false;
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0;
	double BounceIn = 0.0;                    // s until he says it again
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
}  // namespace TD::Mission::Line36
