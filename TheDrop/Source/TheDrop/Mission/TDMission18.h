// THE DROP - mission 1.8 "Cordon", as plain logic (no engine types), so it can be tested. The last mission of Act 1.
// Three mornings later. Everybody on Ruiz's board is accounted for, and from noon the hole belongs to Carrick Development. Eli goes down once more, by
// daylight, to take the night's rigging out, and beside his lowest anchor he finds a bolt that is not his: a Carrick tag, years of limescale on it, and worn on
// the side that shows somebody came up. Below it the line of bolts goes on into the dark. On the way up somebody pulls on his rope.
// The mission actor tells it what has happened so far and acts on the cues. A step whose condition is already true is passed at once.
#pragma once

#include <string>
#include <vector>

namespace TD::Mission::Cordon
{
enum class Step
{
	List,        // at the board: nobody is missing any more
	Paper,       // the man from the council: everything has to be out by noon
	Clip,        // on to the line
	Descend,     // by daylight past the Court and the shelf, and where the daylight ends
	Lowest,      // the lowest anchor comes out
	Mud,         // beside it there is another bolt, under dried mud
	Tag,         // whose it is, and which side of it is worn
	Below,       // it is not the only one; then three knocks
	First,       // up, and the next anchor out
	Second,      // half out, when somebody pulls on the rope
	Hold,        // back in with the karabiner before it runs
	Third,       // now it can come out
	Last,
	Edge,        // over the edge
	Carrick,     // the man who never gets dirty
	Gate,        // out through it, and it shuts
	Night,       // the van, the telephone
	Done
};

enum class CueKind
{
	Radio,       // say this line from the radio table (Text)
	Say,         // the same, aloud: who stands near hears it
	Phone,       // the same, out of a telephone
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Knocks,      // three knocks from below (Number: how many)
	Early,       // Carrick's people drive up, two hours early
	Pull,        // somebody pulls on the rope: Number is how hard, 0 to 1; 0 is the end of it
	Slip,        // he was too slow: the rope runs by Number cm and catches him
	Shut,        // the gate goes to behind him
	Evening,     // black, and then the van at night
	Ring,        // the telephone rings Number times
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
	double Number = 0.0;
};

constexpr int Anchors = 4;       // of his own that are still in the wall: 0 is the lowest
constexpr int MudPieces = 3;

enum class Choice { None, Shown, Hidden };

struct Input
{
	double ToBoard = 100.0;      // m
	bool bListed = false;        // the talk's outcome M18_List
	bool bPaper = false;         // the talk's outcome M18_Paper
	bool bOnRope = false;
	double Below = 0.0;          // m below the edge
	double ToLowest = 100.0;     // m to the lowest anchor
	int Out = 0;                 // how many anchors are out of the wall
	bool bHalfOut = false;       // the nut of the next one is half undone
	bool bClippedBack = false;   // the karabiner is in that anchor again
	int MudOff = 0;
	bool bTagRead = false;       // he has held his eyes on the tag long enough
	bool bSawSecond = false, bSawThird = false;      // the lamp has rested on them
	bool bUp = false;            // over the edge, on his feet
	Choice Chosen = Choice::None;                    // the talk's outcome M18_Shown or M18_Hidden
	bool bOutside = false;       // past the gate
	bool bPicked = false;        // he has picked up the telephone
	bool bStick = false;         // he has the light stick in his hand
	bool bBusy = false;          // talking, hands full or another line still up: help texts wait their turn
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text, once everything has been said
	double RemindEvery = 40.0;   // s without getting on: the help text once more
	double AtLowest = 1.7;       // m
	double Dusk = 44.0;          // m below the edge: the daylight ends about here
	double Clock = 1.0;          // speed of the time he has to clip back in; 0: as long as he likes (an accessibility setting)
	double PullFor = 9.0;        // s from the first tug until the rope runs
	double SlipCm = 90.0;        // how far it runs then
	double PullAgain = 7.0;      // s after a slip until it runs once more, a little less far
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}

	// One frame; returns what to do now, in order.
	std::vector<Cue> Tick(double Dt, const Input& In);

	Step GetStep() const { return Now; }
	bool HasMoreToSay() const { return !Beats.empty(); }
	int GetSlips() const { return Slips; }
	// 1 when the tugging begins, 0 when the rope runs.
	double GetHoldLeft() const { return T.PullFor > 0.0 ? HoldLeft / T.PullFor : 0.0; }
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
	void Listen(double Dt, const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	static Cue Help(Step S, const Input& In);
	static std::vector<Beat> Opening(Step S);

	Tuning T;
	Step Now = Step::List;
	std::vector<Beat> Beats;     // what is still to be said or done, in order
	double Quiet = 0.0;          // s since the last one was over
	double Clock = 0.0;          // s in this step
	double HelpIn = 0.0;
	std::string HelpFor;
	int Marks = 0;               // which of the places on the way down he has remarked on
	double HoldLeft = 0.0;
	int Slips = 0;
	bool bSecondTold = false, bThirdTold = false, bStickTold = false;
	bool bStarted = false;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);      // "mud", "hold"; Done if there is no such step

// The light stick that he let fall in 1.5 and somebody has tied to an old bolt. Its chemistry is all but spent: it is out, and now and then it is not.
// How bright it is at a time, 0 to 1. The dark between two flickers lasts 13 to 29 s, a flicker between half a second and a second and a half.
double StickGlow(double Seconds);
}  // namespace TD::Mission::Cordon
