// THE DROP - mission 2.7 "The River", as plain logic (no engine types), so it can be tested. Behind the mine lies what nobody has dug. Somebody has been here before them and has
// numbered the way: from every tag one can see the next. It leads to a pitch, and the pitch into a noise in which nobody hears a word. Down there a river has to be crossed on a
// line, and a line has to hang. On the other side, where it is dry, he turns his lamp on the wall. The mission actor tells it what has happened so far and acts on the cues.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::River
{
enum class Step
{
	Gap,         // through the hole that the water has made
	Tags,        // one, two, three: somebody has counted here
	Signals,     // at the head of the pitch: a language for the noise
	Pitch,       // down into it, and a bolt on the way that takes the rope off the water
	Bank,        // she comes down. This bank is no place to stay
	Line,        // a loop over the spike on the other side; how tight, a bag tells
	Over,        // he goes
	Fix,         // two anchors that hold; then the bags, then she
	Camp,        // round the corner, where one can hear oneself again
	Lights,      // the wall over the river
	Done
};

constexpr int CampParts = 4;     // ground sheet, stove, washing line, lantern
constexpr int BagsOver = 2;
constexpr int Enough = 12;       // dots that have lit up, and nobody goes on counting

enum class CueKind
{
	Say,         // this line of the radio table (Text), aloud
	Shout,       // the same, against the river: three words at a time
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Asks,        // she wants to hear this signal from him (Number)
	Answers,     // she blows it herself
	SheComes,    // down the rope
	SheHauls,    // him, back to the bank, on the other rope
	SheSends,    // the Number-th bag
	SheCrosses,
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
	bool bInGap = false, bThrough = false;       // in the narrow bit; on its far side
	int Tag = 0;                 // the highest number he has stood at
	int Seen = 0;                // the highest number his lamp has found
	bool bHead = false;          // at the head of the pitch
	int Signal = 0;              // what he has just blown (once), 0: nothing
	double Down = 0.0;           // m under the lip, on the rope
	bool bBolt = false;          // the rope runs through the bolt on the rib
	bool bRiver = false;         // his boots have been in it
	bool bOffRope = false;       // stands on the bank, off it
	bool bSheIsDown = false;
	bool bTwigs = false;         // he has looked up at what the water has left there
	bool bGauge = false;         // the staff stands in its crack
	int Missed = 0;              // throws
	bool bHooked = false;        // the loop lies behind the spike
	int Tried = 0;               // times that the bag has been to the middle and back
	double Clear = 0.0;          // m between his boots and the water in the middle, with the line as it is
	double Share = 0.0;          // of what the spike bears, there
	bool bOnLine = false;        // he has clipped on
	double NowClear = 1.0, NowShare = 0.0;       // while he goes: where he is
	bool bBroken = false;        // the spike has gone
	bool bStuck = false;         // he hangs in the water and gets no farther
	bool bBackOnBank = false;    // she has got him out
	bool bOver = false;
	bool bTurned = false, bThread = false;       // the bolt that turns, the hole through the rock: tried
	int Good = 0;                // anchors that he has tried and that hold
	bool bMoved = false;         // the line hangs on two of them
	int Bags = 0;
	bool bSheIsOver = false;
	bool bQuiet = false;         // round the corner
	int Camp = 0;
	bool bRead = false;          // the staff, from over there
	int Shone = 0;               // dots that have lit up on the wall
	bool bBusy = false;          // hands full: help texts wait
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text
	double RemindEvery = 35.0;
	double Look = 9.0;           // s at the end that nobody needs to say anything
};

enum class Verdict { Slack, Right, Tight };
Verdict Judge(double Clear, double Share);        // what she thinks of the line when she has seen the bag on it

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}

	std::vector<Cue> Tick(double Dt, const Input& In);           // one frame; what to do now, in order

	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	int GetAsked() const { return Asked; }        // the signal she waits for, 0: none
	int GetTumbles() const { return Tumbles; }    // times that she has had to pull him out
	// For the console: goes there at once; what lies before it is taken as done and told.
	std::vector<Cue> GoTo(Step Next);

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
	void Hear(int Signal, const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	Cue Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Gap;
	std::vector<Beat> Beats;     // what is still to be said, in order
	unsigned long long Told = 0;
	bool bStarted = false;
	bool bFour = false;          // he has told her that the rope is free, or the line good
	int Asked = 0;
	int Misses = 0, Tries = 0;   // as far as they have been spoken about
	int Tumbles = 0;
	double Clock = 0.0;          // s in this step
	double Quiet = 0.0;          // s since the last line was over
	double HelpIn = 0.0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);       // Done if there is no such step
}  // namespace TD::Mission::River
