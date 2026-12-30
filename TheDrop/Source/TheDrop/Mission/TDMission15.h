// THE DROP - mission 1.5 "Dead Air", as plain logic (no engine types), so it can be tested.
// Past forty metres nobody hears Eli. Moss gives him a box that hears the top and says it again: it wants a place from which it hears the mast
// and can be heard on the shelf where the bus lay. Before it has found the mast he is alone on the channel, and something works a key: three
// times, and it is not Moss. On the shelf he lets a light fall over the edge the bus went over: it lands, lies there, and then goes sideways.
// The mission actor tells it what has happened so far and acts on the cues. A step whose condition is already true is passed at once.
#pragma once

#include <string>
#include <vector>

namespace TD::Mission::DeadAir
{
enum class Step
{
	Case,      // Moss: the box and what it wants
	Over,      // clip in and over the edge
	Listen,    // down, his voice getting thinner, until there is none
	Set,       // a place for the box
	Below,     // on to the shelf: there he is again
	Lip,       // across it, to where the bus went over
	Light,     // let a light fall
	Count,     // it falls, it lies there, it moves
	Up,        // clip in and call it
	Done
};

enum class CueKind
{
	Radio,       // say this line from the radio table (Text); it waits by itself while nothing gets through
	Say,         // Eli, aloud, to nobody (Text: the row in the radio table)
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Clicks,      // somebody presses a key on the channel (Number: how often)
	LightLands,
	LightMoves,  // sideways, for Number seconds
	LightOut,
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
	double Number = 0.0;
};

struct Input
{
	bool bTold = false;          // Moss has said it all (the talk's outcome M15_Go)
	bool bOnRope = false;
	bool bWeighted = false;      // the rope pulls at him, so it cannot come off
	double BelowLip = 0.0;       // m he is under the edge
	double Signal = 1.0;         // 0 to 1: what gets through to him here and now
	int Boxes = 0;               // how many he has set down
	double BoxHears = 0.0;       // the best of them: what reaches it from the top
	double ShelfHears = 0.0;     // and what the shelf gets through it
	bool bOnShelf = false;
	double ToLip = 100.0;        // m from where the bus went over
	bool bDropped = false;       // the light has left his hand
	bool bLanded = false;        // and lies at the bottom
	bool bCalled = false;        // he has clipped in to go up
	bool bBusy = false;          // talking, hands full or another line still up: help texts wait their turn
	bool bRadio = false;         // somebody is on the radio
	bool bDark = false;          // his lamp is off
};

struct Tuning
{
	double StartDelay = 2.0;             // s before the first help text
	double RemindEvery = 45.0;           // s without getting on: the help text once more
	double Checks[3] = {8.0, 20.0, 34.0};  // m down: Moss calls him
	double Ledge = 33.5;                 // m down: from here the low ledge is in his lamp
	double Lost = 0.25;                  // under this nothing gets through (Radio/TDRadioComponent)
	double Clear = 0.5;                  // from here on it will do
	double AloneFor = 5.0;               // s without him before Eli calls
	double Answer = 4.5;                 // s after that until something does
	double Finding = 3.5;                // s the box looks for the mast; nobody has worked a key yet: then it does now
	double LongestFall = 14.0;           // s: by then it is down, whatever it hit
	double Lie = 4.5;                    // s it lies there
	double Move = 3.3;                   // s it goes sideways before it is out
	double NearLip = 1.8;                // m
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}

	// One frame; returns what to do now, in order.
	std::vector<Cue> Tick(double Dt, const Input& In);

	Step GetStep() const { return Now; }
	// For the console and for trying things out: goes there at once; what lies before it is taken as told.
	std::vector<Cue> GoTo(Step Next);

private:
	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void OnTheWay(double Dt, const Input& In, std::vector<Cue>& Out);
	void CountDown(double Dt, const Input& In, std::vector<Cue>& Out);
	int HelpVariant(const Input& In) const;
	static Cue Help(Step Now, int Variant);
	bool Once(bool& bFlag) { const bool bFirst = !bFlag; bFlag = true; return bFirst; }

	Tuning T;
	Step Now = Step::Case;
	double Clock = 0.0;      // s in this step
	double HelpIn = 0.0;
	int HelpFor = -1;
	double Silent = 0.0;     // s in a row with nothing getting through, on the wall
	int Called = 0;          // how many of Moss's checks have come
	bool bStarted = false;
	bool bAsked = false, bAnswered = false, bWho = false, bBack = false, bDeaf = false, bHidden = false, bFound = false;
	bool bEmpty = false;
	int Phase = 0;           // of the light: falls, lands, lies, moves, is seen to, goes out, the key, the words; 8 is over
	double Since = 0.0;      // s in it
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);      // "set", "light"; Done if there is no such step
}  // namespace TD::Mission::DeadAir
