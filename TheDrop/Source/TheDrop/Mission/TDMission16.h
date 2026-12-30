// THE DROP - mission 1.6 "Aftershock", as plain logic (no engine types), so it can be tested.
// Theo Mercer is inside Halloran Court with one more steel prop when the ground moves once more: the balconies come down over the door and the
// stair comes down on him. He has a key and presses it: once for yes. Asked who is in there with him, somebody presses it three times.
// Eli calls and listens, goes in under a balcony, winds a prop until it has creaked twice, splints a shin and has Theo pulled out on a line.
// The mission actor tells it what has happened so far and acts on the cues. A step whose condition is already true is passed at once.
#pragma once

#include <string>
#include <vector>

namespace TD::Mission::Aftershock
{
enum class Step
{
	Front,     // round to the front of the Court
	Shake,     // the ground moves, the front comes down; then silence, and a key
	Listen,    // call him and listen
	Gap,       // in under the balcony
	Reach,     // to him
	Word,      // what he wants done
	Prop,      // stand it under the slab
	Wind,      // two creaks, not three
	Clear,     // pull him from under it
	Splint,
	Strap,     // on to the stretcher that came in on a line
	Pull,      // they pull, he is with him; it catches, and the ground moves again
	Out,       // through the gap after him
	Last,      // what Theo has to say
	Done
};

enum class CueKind
{
	Radio,       // say this line from the radio table (Text)
	Say,         // the same table, but aloud: who stands near hears it
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Clicks,      // somebody presses a key on the channel (Number: how often)
	Knocks,      // somebody knocks under the floor (Number: how often)
	Tremble,     // the ground, Number 0 to 1: heard and felt, nothing falls
	Blow,        // the front comes down
	Slab,        // in there, behind them: the slab comes down the rest of the way
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
	double Number = 0.0;
};

// A steel prop with a collar: wound up until it touches, then it takes the load. It creaks once, it creaks twice, and that is where one stops.
class SteelProp
{
public:
	struct Tuning
	{
		double Speed = 0.8;       // turns a second, by hand
		double Slack = 1.6;       // turns until it touches
		double Give = 2.4;        // turns from there until it kicks out
		double First = 0.40;      // share of the load at which it creaks
		double Second = 0.72;
		double Rest = 0.7;        // s left alone after the second creak: it holds
		double Kicked = 1.2;      // s after it has kicked out before his hands are back on it
	};

	void Tick(double Dt, bool bWinds);
	double GetTurns() const { return Turns; }
	double GetLoad() const;                  // 0 to 1
	int TakeCreak() { const int C = Creak; Creak = 0; return C; }       // 1 or 2, once each; 0: none
	bool TakeKick() { const bool b = bKick; bKick = false; return b; }
	bool Holds() const { return bHolds; }
	bool IsKicked() const { return KickedFor > 0.0; }

private:
	Tuning T;
	double Turns = 0.0, Still = 0.0, KickedFor = 0.0;
	int Heard = 0, Creak = 0;
	bool bKick = false, bHolds = false;
};

// A stretcher on a floor, drawn along by people outside who have the end of a line: hand over hand, so it comes in pulls. They pull as long as
// Eli says so and is with him. In one place it catches and has to be lifted over.
class Drag
{
public:
	struct Tuning
	{
		double Pull = 52.0;       // cm each
		double PullFor = 1.2;     // s
		double GripFor = 0.7;     // s until they have taken hold again
		double With = 260.0;      // cm: further away he is not with him
	};

	void Begin(double WayCm, double CatchesAtCm);
	void Tick(double Dt, bool bCalls, double AwayCm);
	void Free() { bFreed = true; }
	double GetAt() const { return At; }
	double GetSpeed() const { return Speed; }                // cm/s
	double GetShare() const { return Way > 0.0 ? At / Way : 0.0; }
	bool IsCaught() const { return !bFreed && Way > 0.0 && At >= Catches - 0.01; }
	bool IsThere() const { return Way > 0.0 && At >= Way - 0.5; }
	bool TakePull() { const bool b = bPull; bPull = false; return b; }

private:
	Tuning T;
	double Way = 0.0, Catches = 0.0, At = 0.0, Speed = 0.0, Clock = 0.0;
	bool bFreed = false, bPull = false;
};

struct Input
{
	double ToFront = 100.0;      // m from the door of the Court
	bool bHeard = false;         // he has called, and it was answered
	bool bInside = false;        // in there
	double ToTheo = 100.0;       // m
	bool bAsked = false;         // the talk's outcome M16_Go
	bool bStood = false;         // the prop is up
	int Creaks = 0;              // how many it has given since it last kicked
	int Kicks = 0;               // how often it has kicked out
	bool bHolds = false;
	bool bClear = false;
	bool bSplinted = false;
	bool bStrapped = false;
	double Share = 0.0;          // 0 to 1 of the way out
	bool bCaught = false;
	bool bThere = false;         // the stretcher is at the gap
	bool bOut = false;           // and he is outside again
	bool bEnded = false;         // the talk's outcome M16_End
	bool bBusy = false;          // talking, hands full or another line still up: help texts wait their turn
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text, once everything has been said
	double RemindEvery = 40.0;   // s without getting on: the help text once more
	double Near = 8.0;           // m from the door: then it comes
	double Longest = 45.0;       // s: it comes anyway
	double ReachM = 2.6;         // m
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}

	// One frame; returns what to do now, in order.
	std::vector<Cue> Tick(double Dt, const Input& In);

	Step GetStep() const { return Now; }
	bool HasMoreToSay() const { return !Beats.empty(); }
	// For the console and for trying things out: goes there at once; what lies before it is taken as told.
	std::vector<Cue> GoTo(Step Next);

private:
	struct Beat
	{
		double Wait = 0.0;       // s after the one before it is over
		CueKind Kind = CueKind::Radio;
		std::string Text;
		double Number = 0.0;
	};

	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Listen(const Input& In);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	static Cue Help(Step S, const Input& In);
	static std::vector<Beat> Opening(Step S);

	Tuning T;
	Step Now = Step::Front;
	std::vector<Beat> Beats;     // what is still to be said or done, in order
	double Quiet = 0.0;          // s since the last one was over
	double Clock = 0.0;          // s in this step
	double HelpIn = 0.0;
	std::string HelpFor;
	int CreaksTold = 0, KicksTold = 0;
	bool bStarted = false, bCaughtTold = false, bFreedTold = false, bPropTold = false;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);      // "wind", "pull"; Done if there is no such step
}  // namespace TD::Mission::Aftershock
