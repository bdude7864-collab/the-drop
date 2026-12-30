// THE DROP - mission 2.1 "Permit", as plain logic (no engine types), so it can be tested. The first mission of Act 2, and the first in which nobody hangs on a rope.
// Six in the evening, rain. Dr Priya Shah has eleven weeks and a deck of the half-collapsed car park beside the hole. They make a base of it: light, ropes on pegs, a
// mast for the weather, a shelf for lost property, in whatever order Eli likes. Then he plans the way down to the street that dropped whole (Mission/TDPlan): when,
// with whom, with what, and on how much rope. The mission actor tells it what has happened so far and acts on the cues.
#pragma once

#include <string>
#include <vector>

namespace TD::Mission::Permit
{
enum class Step
{
	Meet,        // not the front gate: Priya waits under the ramp
	Ramp,        // up to deck C, and she talks
	Brink,       // the torn edge
	Set,         // four things before the light goes
	Table,       // the plan
	Proof,       // the tag, and what the numbers on the wall say
	Evening,     // the kettle; nobody has to say anything
	Go,          // clip in at the torn edge
	Done
};

enum class CueKind
{
	Radio,       // say this line from the radio table (Text)
	Say,         // the same, aloud
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Bay,         // the strip lights that hang on the plug he put in as number Number (0 to 3) come on
	Bulbs,       // the string of warm bulbs over the table
	Forecast,    // the numbers stand still: the first forecast is on the table
	Kettle,      // it begins to sing
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
	double Number = 0.0;
};

constexpr int Plugs = 4;
constexpr int RopeCount = 5;       // that hang on the pegs in the end: his own is one of them

// What she knows of the tag that he found in 1.8.
enum class Tag { Unknown, OnTheWall, KeptQuiet };

struct Input
{
	bool bMet = false;           // the talk's outcome M21_Met
	bool bUp = false;            // he stands on deck C
	double ToBrink = 100.0;      // m to the line of cones
	int Plugged = 0;             // how many of the four plugs are in
	int Checked = 0;             // ropes that he has run through his hands
	bool bFlawFound = false;     // one of them was the bad one
	bool bCut = false;           // and he has cut it
	int Hung = 0;                // ropes on their pegs
	bool bMast = false;          // the mast is clamped to the parapet
	double MastOff = 90.0;       // degrees by which it looks past the wind
	bool bBox = false;           // the box of lost property stands on its shelf
	bool bAsked = false;         // he has put the plan to them, this very frame
	int Faults = 1;              // how much is wrong with it
	Tag Shown = Tag::Unknown;    // the talk's outcome M21_Wall or M21_Quiet
	bool bSat = false;           // he has sat down at the kettle
	bool bOnRope = false;        // clipped in at the torn edge
	bool bBusy = false;          // talking, hands full, at the table: help texts wait
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text
	double RemindEvery = 45.0;   // s without getting on: the help text once more
	double AtBrink = 3.0;        // m
	double Awe = 6.0;            // s that nobody says a word at the edge
	double Still = 2.5;          // s the mast has to look into the wind until the numbers stand
	double MastWithin = 9.0;     // degrees
	double Sit = 14.0;           // s at the kettle, at the least, before it is time
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}

	// One frame; returns what to do now, in order.
	std::vector<Cue> Tick(double Dt, const Input& In);

	Step GetStep() const { return Now; }
	bool HasMoreToSay() const { return !Beats.empty(); }
	bool HasPower() const { return bPower; }
	bool HasForecast() const { return bForecast; }
	bool HasRopes() const { return bRopes; }
	bool HasLost() const { return bLost; }
	int HowManySet() const { return (bPower ? 1 : 0) + (bForecast ? 1 : 0) + (bRopes ? 1 : 0) + (bLost ? 1 : 0); }
	// For the console and for trying things out: goes there at once; what lies before it is taken as done and told.
	std::vector<Cue> GoTo(Step Next);

private:
	struct Beat
	{
		double Wait = 0.0;       // s after the one before it is over
		CueKind Kind = CueKind::Say;
		std::string Text;
		double Number = 0.0;
		Step Until = Step::Done;
	};

	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Listen(double Dt, const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More) { Beats.insert(Beats.end(), More.begin(), More.end()); }
	Cue Help(const Input& In) const;
	static std::vector<Beat> Opening(Step S);

	Tuning T;
	Step Now = Step::Meet;
	std::vector<Beat> Beats;     // what is still to be said or done, in order
	double Quiet = 0.0;          // s since the last one was over
	double Clock = 0.0;          // s in this step
	double HelpIn = 0.0;
	std::string HelpFor;
	int Lit = 0;                 // plugs that have been answered with light
	double StillFor = 0.0;
	int Refused = 0;             // how often they have sent him back to the table
	bool bPower = false, bForecast = false, bRopes = false, bLost = false;
	bool bFlawTold = false, bCutTold = false, bAccepted = false, bTagTold = false, bKettle = false;
	bool bStarted = false;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);      // "ramp", "table"; Done if there is no such step
}  // namespace TD::Mission::Permit
