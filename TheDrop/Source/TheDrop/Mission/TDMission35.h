// THE DROP - mission 3.5 "Bathtub Ring" as plain logic (no engine types), so it can be tested. A cord over a hole in a rock, a tape from line to line, a core out of a ring that took eleven
// hundred years, and a call that nobody made.
#pragma once

#include "TDPilot.h"

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::Ring35
{
using TD::Cord::CordState;
using TD::Cord::Hold;

enum class Step
{
	Camp,        // who wants what in a box
	Walk,        // eighty metres of floor
	Line,        // flake, ledge, hole
	Up,          // both cams, and the tape
	Ring,        // a picture and a core
	Call,        // hey-oh
	Down,
	Done
};

constexpr double ColumnNear = 14.0;                         // m from the foot of the rib
constexpr double RingLow = 18.4, RingHigh = 19.6;           // m over the floor
constexpr int ReadsWanted = 3;

enum class CueKind
{
	Say, Radio, Hers, Prompt,
	RopeUp,      // the rope hangs through the hole
	Echo,        // from the far wall, and nobody has called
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
	double Away = 80.0;                       // m to the foot of the rib
	Hold Over = Hold::None;                   // where the cord lies
	CordState Cord = CordState::Bag;
	int Wrong = 0;                            // how often a hold was none
	bool bOnRope = false;
	double High = 0.0;                        // m over the floor
	bool bAtLine = false;                     // his nose is at one of the thin lines
	bool bHooked = false;
	int Reads = 0;
	bool bLoose = false;                      // the last reading does not fit the others
	bool bGood = false;                       // three that agree
	bool bPhoto = false;
	bool bCore = false;
	bool bFree = false;                       // down, and off the rope
	bool bBoxed = false;
	bool bBusy = false;
	bool bSpoken = false;
};

struct Tuning
{
	double StartDelay = 1.5;
	double RemindEvery = 35.0;
	double Stillness = 7.0;                   // s after the last word at the ring, until it calls
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}
	std::vector<Cue> Tick(double Dt, const Input& In);
	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	std::vector<Cue> GoTo(Step Next);

private:
	struct Beat
	{
		double Wait = 0.0;
		CueKind Kind = CueKind::Say;
		std::string Text;
		Step Until = Step::Done;
	};

	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Listen(const Input& In);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	Cue Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Camp;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false;
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
}  // namespace TD::Mission::Ring35
