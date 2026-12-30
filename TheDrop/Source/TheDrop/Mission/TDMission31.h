// THE DROP - mission 3.1 "The Back Door", the beginning of Act 3, as plain logic (no engine types), so it can be tested. The crypt of St. Brendan's, a shaft that was the chimney of
// the mine, and a man on a rope who has to knock on everything before he trusts it. Half way down the mine breathes in.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::BackDoor
{
enum class Step
{
	Crypt,       // down the stair, to the strip of paper that stands up
	Plate,       // iron, two halves
	Stone,       // how deep is it?
	Anchors,     // knock on five things, tie to two
	Lip,         // carpet over the edge, a check, over it
	Brick,       // to the first rock under the lining
	Bolt,        // which place, what dust, and the rope across
	Timbers,     // past the beams, down to where the air stops
	Breath,      // it turns; into the hole in the wall
	Refuge,      // while it blows: a second bolt
	Bottom,
	Done
};

// What he can tie to in the crypt, as bits.
enum Anchor : int { Beam = 1, WallRing = 2, Cracked = 4, Pillar = 8, Tomb = 16 };
constexpr int GoodAnchors = Pillar | Tomb;

// Where he can drill under the lining, as bits. The good one rings.
enum Place : int { Hollow = 1, Shaken = 2, Sound = 4 };

constexpr double PaperDrops = 64.0;      // m: here the air stops
constexpr double RefugeAt = 72.0;
constexpr double BottomAt = 118.0;

enum class CueKind
{
	Say,         // this line of the radio table (Text), aloud
	Shout,
	Radio,       // the same, out of a radio
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Checks,      // Ruiz goes over his harness
	Turns,       // the breath, now
	Finds,       // the soot falls off the tag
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
	bool bAtPaper = false;       // stands with them round the plate
	bool bPlate = false;         // it is open
	int Counts = 0;              // stones let go and counted
	bool bCount = false;         // the last count was near enough
	int Knocked = 0;             // Anchor bits
	int Tied = 0;                // Anchor bits: with a sling round them
	int Refused = 0;             // times that he wanted a bad one
	bool bPoint = false;         // the two are one point
	bool bPad = false;           // the carpet lies over the edge
	bool bChecked = false;
	bool bOnRope = false;        // under the edge
	double Depth = 0.0;          // m
	int Tapped = 0;              // Place bits
	bool bDust = false;          // the drill has gone in: one sees the dust
	bool bGoodDust = false;
	int Pulled = 0;              // bolts that have come out with him on them
	bool bAcross = false;        // the rope runs over the new bolt
	int Leaned = 0;              // beams that he has touched and that have gone
	bool bStruck = false;        // one of them has come down on him
	bool bInRefuge = false;
	int Passed = 0;              // beams that went by
	bool bBreathOver = false;
	int Tapped2 = 0;             // in the refuge: Shaken | Sound
	bool bSecond = false;        // the rope runs over the second bolt
	bool bBottom = false;
	bool bBoard = false;         // read
	bool bFree = false;          // off the rope, down there
	bool bBusy = false;          // hands full: help texts wait
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text
	double RemindEvery = 35.0;
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}

	std::vector<Cue> Tick(double Dt, const Input& In);           // one frame; what to do now, in order

	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	bool HasNought() const;                        // the tag has been found
	bool IsBreathing() const { return Now == Step::Breath || Now == Step::Refuge; }
	std::vector<Cue> GoTo(Step Next);              // for the console: at once; what lies before it is taken as done and told
	void Again();                                  // a beam has hit him: back to where the paper drops; nothing is told twice

private:
	struct Beat
	{
		double Wait = 0.0;       // s after the one before it is over
		CueKind Kind = CueKind::Say;
		std::string Text;
		Step Until = Step::Done;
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
	Step Now = Step::Crypt;
	std::vector<Beat> Beats;     // what is still to be said, in order
	unsigned long long Told = 0;
	bool bStarted = false;
	int Counts = 0, Refused = 0, Pulled = 0;       // as far as they have been spoken about
	double Clock = 0.0;          // s in this step
	double Quiet = 0.0;          // s since the last line was over
	double HelpIn = 0.0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);       // Done if there is no such step
}  // namespace TD::Mission::BackDoor
