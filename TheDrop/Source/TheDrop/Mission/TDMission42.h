// THE DROP - mission 4.2 "The Sump" as plain logic (no engine types), so it can be tested. A wall with a puddle, seven things and where each of them is, two hundred and forty metres of string
// under water, and somebody at the far end of it who does not move. The passage and the string are TDSump.
#pragma once

#include "TDDive.h"

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::Sump42
{
enum class Step
{
	Bank,        // that's a wall
	Lamp,        // one lamp at the water's edge, for whoever comes back
	Check,       // seven things, and he puts his hand on them; then with his eyes shut
	Breath,      // his face in the water, and nothing else
	Line,        // one hand on it, as far as she has been
	End,         // of the line that she laid alone in autumn
	Brown,       // the pumps, the mud, and a lamp that makes it worse
	Slot,        // the line goes where he cannot
	Fin,         // somebody who does not move
	Share,       // left side, under the arm
	Lost,        // right hip: tie it to where you are, and then go and look
	Up,          // it gets quiet
	Air,         // there is no wall
	Done
};

// What he wears, and where his hand finds it.
enum class Thing { None = 0, Loop, Light, Mask, Bottle, Reel, Lamp, Lime };
const char* ThingName(Thing T);

enum class CueKind
{
	Say, There, Radio, Prompt,
	Stone,       // the lamp can be put down
	Suit,        // black, and then he has it on
	Ask,         // his hand can go to what hangs on him; Text: what she has asked for
	Knocks,      // on the thing on his back that he cannot reach
	Shut,        // his eyes
	Opens,
	Edge,        // he can kneel down at the water
	Lifts,       // his face comes out of it again
	Squeeze,     // Count times, on his arm
	Goes,        // she slides under
	Water,       // he can go in
	Slate,       // Text: which
	Hum,         // the pumps start
	Back,        // they stop, and the water comes back out of the pipe
	Tug,         // Count times, on the line
	Hose,        // he has the mouthpiece in his hand
	Breathes,    // she has it in her mouth
	Falls,       // what her bubbles have loosened; the line goes slack
	Ties,        // the reel is tied to where he is
	Pulls,       // she pulls at his leg, towards where the other end is
	Again,       // too long without the line: he comes to with his hand on it, where he had it last
	Head,        // his head comes out
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	int Count = 0;
};

struct Input
{
	bool bPlaced = false;                // the lamp stands on the stone
	Thing Hand = Thing::None;            // what his hand has gone to since the last tick
	bool bKneels = false;                // his face is in the water
	double Calm = 0.0;                   // s that it has been green there
	bool bWet = false;                   // he is in it
	double In = 0.0;                     // m
	double Sight = 9.0;
	bool bHolds = false, bClipped = false, bLamp = true;
	bool bAtTie = false, bStuck = false; // the hand has come up against a tie-off; he himself against the rock
	int Signal = 0;                      // how often he has pulled on the line, or squeezed, since the last tick: a whole signal
	bool bMeets = false;                 // he has run into her
	bool bGives = false;                 // his hand has gone to her with the mouthpiece in it, since the last tick
	bool bFound = false;                 // the other end of the line is in his hand
	bool bOldEnd = false;                // it is the end of the piece he came along
	bool bUp = false;                    // his head is out
	Dive::Plan Plan;
	bool bBusy = false;
	bool bSpoken = false;
};

struct Tuning
{
	double StartDelay = 1.2;
	double RemindEvery = 26.0;
};

// What she asks for, in this order; the lime he cannot reach.
constexpr Thing Asked[] = {Thing::Loop, Thing::Light, Thing::Mask, Thing::Bottle, Thing::Reel, Thing::Lamp, Thing::Lime};
constexpr Thing AskedBlind[] = {Thing::Bottle, Thing::Reel};
constexpr double EndsAt = 86.5, BrownFrom = 92.0, BackFrom = 136.0, SlotFrom = 164.5, SlotTo = 173.0, MeetsAt = 186.6, HeadAt = 222.0;      // m into it

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}
	std::vector<Cue> Tick(double Dt, const Input& In);
	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	std::vector<Cue> GoTo(Step Next);

	Thing GetAsked() const;                                  // None: she waits for nothing
	bool AreEyesShut() const { return bShut; }
	double GetFear() const;                                  // 0 to 1
	double GetAstray() const { return Astray; }              // s without the line in the mud
	int GetWrong() const { return Wrong; }

	static constexpr double TooLong = 32.0;                  // s without it

private:
	struct Beat
	{
		double Wait = 0.0;
		CueKind Kind = CueKind::Say;
		std::string Text;
		Step Until = Step::Done;
		int Count = 0;
	};

	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Listen(double Dt, const Input& In);
	void Touches(const Input& In);
	void AskNext();
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	std::string Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Bank;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false, bShut = false, bAsks = false, bWasTie = false;
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0, Astray = 0.0, StuckFor = 0.0, Since = 0.0, NextPull = 0.0;
	int At = 0, AtBlind = 0, Wrong = 0, Pulled = 0, Passed = 0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
}  // namespace TD::Mission::Sump42
