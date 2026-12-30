// THE DROP - mission 1.7 "The Corner Shop", as plain logic (no engine types), so it can be tested.
// A piece of Dalton Street lies 90 m down with its shop, and the shop's telephone still works. Mr Okafor answers it: he is in his cellar, his own
// freezer stands on the hatch. Eli goes down the street, wades to the shop, empties the freezer while Mr Okafor adds up, and brings him out, a box of
// lost property over his head, the old man behind him with the light. The water is higher then, and something goes round the parked cars.
// The mission actor tells it what has happened so far and acts on the cues. A step whose condition is already true is passed at once.
#pragma once

#include <string>
#include <vector>

namespace TD::Mission::CornerShop
{
enum class Step
{
	Ring,      // at the foot of the wall: Moss rings the shop, and somebody says that they are closed
	Street,    // down to where the water begins
	Wade,      // through it to the shop
	Shutter,   // up with it, as far as it goes
	Under,     // and in beneath it
	Voice,     // where is he?
	Empty,     // four things out of the freezer
	Shove,     // it goes off the hatch
	Hatch,
	Down,      // to him
	Okafor,    // what he has to say
	Box,       // he does not go without it
	Climb,     // up again; the light goes ahead
	Out,       // under the shutter
	Back,      // up the street, not faster than he can walk
	Clip,      // on to the line with him
	Word,      // he has kept that for the end
	Self,      // then Eli
	Done
};

enum class CueKind
{
	Radio,       // say this line from the radio table (Text)
	Phone,       // the same, out of a telephone
	Say,         // the same, aloud: who stands near hears it
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Ring,        // it rings at the other end, Number times
	Lift,        // the receiver is lifted
	Bell,        // the bell over the shop's door
	Rings,       // rings on the water where nobody stands, Number metres from him
	Rise,        // the water comes up by Number cm, slowly
	Look,        // the old man turns the light to where the rings were
	Lamp,        // he has the light now, and Eli has no hand for his
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
	double Number = 0.0;
};

constexpr int InFreezer = 4;

struct Input
{
	double ToWater = 100.0;      // m along the street to where it begins; below 0: he is past that
	double Depth = 0.0;          // cm of water at his feet
	double ToShop = 100.0;       // m to the shutter
	bool bLifted = false;
	bool bInShop = false;
	double ToFreezer = 100.0;    // m
	int Taken = 0;               // how many of the things are out of the freezer
	bool bShoved = false;
	bool bHatch = false;
	bool bInCellar = false;
	bool bAsked = false;         // the talk's outcome M17_Go
	bool bBox = false;           // he has it in his hands
	bool bOut = false;           // he is out in the street again, with the box
	double Behind = 0.0;         // m from him to the old man
	double ToLine = 100.0;       // m to where the winch line hangs
	bool bClipped = false;
	bool bEnded = false;         // the talk's outcome M17_End
	bool bUp = false;            // the old man is out of sight above
	bool bSelf = false;          // Eli has clipped in
	bool bCalls = false;         // the old man calls after him, once
	bool bBusy = false;          // talking, hands full or another line still up: help texts wait their turn
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text, once everything has been said
	double RemindEvery = 40.0;   // s without getting on: the help text once more
	double AtWater = 5.0;        // cm: he is in it
	double AtShop = 2.4;         // m
	double AtFreezer = 2.2;      // m
	double AtLine = 2.6;         // m
	double Together = 4.5;       // m: the old man is with him
	double CallAgain = 14.0;     // s between two calls that one hears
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
		Step Until = Step::Done;      // the last step in which it can still begin: whoever is quicker does not hear about a place behind him
	};

	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Listen(double Dt, const Input& In);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	static Cue Help(Step S, const Input& In);
	static std::vector<Beat> Opening(Step S);

	Tuning T;
	Step Now = Step::Ring;
	std::vector<Beat> Beats;     // what is still to be said or done, in order
	double Quiet = 0.0;          // s since the last one was over
	double Clock = 0.0;          // s in this step
	double HelpIn = 0.0;
	std::string HelpFor;
	int TakenTold = 0, CallsTold = 0;
	double CalledAgo = 1000.0;   // s
	bool bStarted = false;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);      // "wade", "back"; Done if there is no such step
}  // namespace TD::Mission::CornerShop
