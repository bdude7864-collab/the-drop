// THE DROP - mission 2.8 "Lena's Notes", the end of Act 2, as plain logic (no engine types), so it can be tested. It has three places, each a level of its own: the river, where her
// numbers end at a pool and something yellow sticks in a crack; Camp 1 under the street, where the haul line comes down on them; and the edge, where people wait who open every bag.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::Notes
{
enum class Step
{
	Follow,      // along the numbers, to where the river falls
	Wall,        // from bolt to bolt, on two slings
	Crack,       // the last number, and what lies beside it
	Pages,       // three pages, and a picture of each that one can read
	Line,        // (Camp 1) the samples go up first
	Falls,       // it comes down instead
	Cut,         // the end of it, and a voice
	Hide,        // (five metres under the edge) where to put the notebook
	Rim,         // a paper, and a very polite man
	Closed,      // the lights go out
	Done
};

constexpr int PageCount = 3;
constexpr int LampCount = 8;     // round the hole

enum class CueKind
{
	Say,         // this line of the radio table (Text), aloud
	Shout,
	Whisper,
	Radio,       // the same, out of a radio
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Leave,       // this place is done; the next one is Number (2 or 3)
	CutsIt,      // up there, now: the line comes down
	GoesDead,    // the radio
	Talks,       // the man with the paper begins
	LampOut,     // the Number-th one
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
	int Number = 0;
};

struct Input
{
	int Place = 1;               // which of the three levels this is
	bool bStaff = false;         // read
	bool bAtWall = false;        // where the ledge ends
	bool bOnWall = false;        // both slings on the first bolt
	double Along = 0.0;          // 0 to 1
	int Held = 0;                // times that a sling has held him
	bool bBothOff = false;       // he has had both off, and nothing has happened
	bool bFell = false;          // something has
	bool bBackAtStart = false;   // she has got him out
	bool bAcross = false;
	bool bLast = false;          // stands before the last number
	bool bSeenYellow = false;    // his lamp has found it
	bool bBook = false;          // it is out of the crack
	int Page = 0;                // pages that he has turned to (1 to 3)
	int Glare = 0;               // pictures of a lamp
	int Shots = 0;               // pages with a picture that can be read
	bool bAtLine = false;        // at the foot of the haul line
	bool bHung = false;          // the box hangs on it
	int Pulls = 0;               // three mean: up
	bool bLanded = false;        // it is down
	bool bStruck = false;        // on him
	bool bEnd = false;           // he has looked at the end of it
	bool bUnderEdge = false;     // at the last rebelay
	int Hidden = 0;              // TDHiding: 0 not yet; 1 helmet, 2 sock, 3 case, 4 crack
	bool bUp = false;            // over the edge
	bool bTalkOver = false;
	bool bTaken = false;         // they have it
	bool bGate = false;          // stands with the others, outside
	bool bBusy = false;          // hands full: help texts wait
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text
	double RemindEvery = 35.0;
	double LampEvery = 1.9;      // s from one lamp to the next
	double Look = 6.0;           // s in the dark at the end
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}

	std::vector<Cue> Tick(double Dt, const Input& In);           // one frame; what to do now, in order

	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	int GetLampsOut() const { return Lamps; }
	int GetFalls() const { return Falls; }
	// For the console and for the second and third level: goes there at once; what lies before it is taken as done and told.
	std::vector<Cue> GoTo(Step Next);
	void Again();                                 // it has hit him: back to the foot of the line, before the three pulls; nothing is told twice
	static Step FirstOf(int Place) { return Place >= 3 ? Step::Hide : Place == 2 ? Step::Line : Step::Follow; }

private:
	struct Beat
	{
		double Wait = 0.0;       // s after the one before it is over
		CueKind Kind = CueKind::Say;
		std::string Text;
		Step Until = Step::Done;
		int Number = 0;
	};

	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Listen(const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	Cue Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Follow;
	std::vector<Beat> Beats;     // what is still to be said, in order
	unsigned long long Told = 0;
	bool bStarted = false;
	int Slips = 0, Blinds = 0;   // as far as they have been spoken about
	int Lamps = 0, Falls = 0;
	double LampIn = 0.0;
	double Clock = 0.0;          // s in this step
	double Quiet = 0.0;          // s since the last line was over
	double HelpIn = 0.0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);       // Done if there is no such step
}  // namespace TD::Mission::Notes
