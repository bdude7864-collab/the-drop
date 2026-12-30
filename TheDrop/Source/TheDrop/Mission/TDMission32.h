// THE DROP - mission 3.2 "Night Work" as plain logic (no engine types), so it can be tested. The level at the foot of the back door, a drill that comes through its roof, and seventy
// metres of shelf in the wall of the hole, under a lamp that turns, a camera that flies, and a man on a rope.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::NightWork
{
enum class Step
{
	Tape,        // what shines on him, and her helmet
	Level,       // sixty metres, and a noise in the roof
	Drill,       // it comes through, and goes up again
	Window,      // the hole, and the people on its edge; lamp off
	Wait,        // the eyes; the times
	Shelf,       // to the tub, and on
	Gap,         // no floor, but a rail
	Eye,         // the camera flies this strip
	Man,         // on a rope
	Heading,     // her numbers, and a gauge that is not hers
	Done
};

constexpr int StripCount = 5;                // on his kit
constexpr double TubAt = 16.0, GapAt = 34.0, GapEnds = 37.5, EyeAt = 43.0, ManAt = 60.0;      // m along the shelf

enum class CueKind
{
	Say,         // this line of the radio table (Text), aloud
	Shout,
	Whisper,
	Radio,       // the same, out of a radio
	His,         // the man on the rope says it, from where he hangs
	FromAbove,   // out of a loudspeaker on the rim
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	DrillComes,
	EyeComes,    // the camera begins the strip that he is on
	ManComes,
	ManGoes,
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
	int Bare = StripCount;       // strips that still shine
	bool bMud = false;           // on her helmet
	bool bLevel = false;         // he has set out into it
	bool bUnderDrill = false;    // where it comes through
	bool bDrillThrough = false;
	bool bDrillGone = false;
	bool bWindow = false;        // at the end of the level
	bool bLampOff = false;       // his
	double Adapted = 0.0;        // 0 to 1: his eyes
	double Along = 0.0;          // m on the shelf; under nothing: not on it
	bool bCovered = false;       // behind something
	double LampIn = 99.0;        // s until the lamp is where he is
	int Stones = 0;              // that he has kicked over the edge
	bool bHeard = false;         // the last one landed in the quiet
	bool bEyeOver = false;       // the camera has flown past him, and away
	bool bManHere = false;       // hangs where he can see the shelf
	bool bManGone = false;
	bool bIn = false;            // in the second heading
	bool bTags = false;          // looked at nine and ten
	bool bBox = false;           // at the gauge
	bool bShot = false;          // a picture of it that one can read
	bool bSeen = false;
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
	std::vector<Cue> GoTo(Step Next);              // for the console: at once; what lies before it is taken as done and told
	Step Again();                                  // they have seen him: from the last dark place, and which step that is; nothing is told twice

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
	Step Now = Step::Tape;
	std::vector<Beat> Beats;     // what is still to be said, in order
	unsigned long long Told = 0;
	bool bStarted = false;
	int Stones = 0;              // as far as they have been spoken about
	double Clock = 0.0;          // s in this step
	double Quiet = 0.0;          // s since the last line was over
	double HelpIn = 0.0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);       // Done if there is no such step
}  // namespace TD::Mission::NightWork
