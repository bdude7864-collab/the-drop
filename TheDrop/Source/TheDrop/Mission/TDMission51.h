// THE DROP - mission 5.1 "First Official Line" as plain logic (no engine types), so it can be tested. A pupil on the rope, somebody below who holds it, six moves, and one lamp too many.
#pragma once

#include "TDPupil.h"

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::First51
{
enum class Step
{
	Meet,        // the form, and the whole book
	Check,       // five places, and one of them is wrong
	Over,        // Eli goes first
	Hold,        // his hands on the other rope, and one try
	Come,        // fifty-seven metres
	Shelf,       // where the back seat was
	Change,      // from the descender to the ascenders
	Up,          // both of them
	Lamp,        // who is that?
	Lip,         // it says two here
	Done
};

constexpr int Checks = 5;                 // legs, waist, chest, helmet, descender
constexpr int WordsKnown = 4;             // what one can say to somebody who is frozen, one after another
constexpr double LampsAt = 22.0;          // m above the shelf: it is too dark now
constexpr double SeenAt = 27.0;           // and here he looks down

enum class CueKind
{
	Say, Radio, There, Prompt,       // There: somebody who is with him, or calls
	Goes,        // Callum leans back over the lip
	Again,       // dark, and he hangs twenty metres above the shelf
	Moves,       // he begins with his six moves
	Climbs,      // both of them, he first
	Light,       // it comes over the edge of the shelf
	Back,        // dark, and from the ledge again; it is further down
	Tugs,        // three, on a rope with nobody on it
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
	bool bSeen[Checks] = {};                  // which of the five he has had his hands on
	int Fault = 1;                            // which of them is wrong: any but the chest
	bool bRight = false;                      // and it has been put right
	bool bReady = false;                      // he has said that they can go, in this moment
	double Down = 0.0;                        // m that he is under the lip
	bool bOnShelf = false;                    // he stands there, off the rope
	bool bHands = false;                      // both hands on Callum's rope
	TD::Pupil::Does Does = TD::Pupil::Does::Waits;
	int Runs = 0;
	bool bHelps = false;                      // his lamp lies beside him, or he has said something
	int Words = 0;                            // how often he has said something while he was frozen
	bool bWith = false;                       // he stands with him on the shelf
	TD::Pupil::News News = TD::Pupil::News::None;      // in this moment
	TD::Pupil::Act Act;                       // what he is at, or was
	double Up = 0.0;                          // m that Callum is above the shelf
	double Apart = 0.0;                       // m that Eli is under him; less than nothing: over him
	bool bWhite = false;                      // a white lamp is on, his or Callum's
	bool bRed = false;                        // his own is red
	bool bClimbing = false, bClose = false, bLost = false, bTouched = false;      // the light
	bool bOver = false;                       // both are over the lip
	bool bBusy = false;
	bool bSpoken = false;
};

struct Tuning
{
	double StartDelay = 1.5;
	double RemindEvery = 35.0;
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
	void Listen(double Dt, const Input& In, std::vector<Cue>& Out);
	void Checks51(const Input& In);
	void Comes51(double Dt, const Input& In, std::vector<Cue>& Out);
	void Moves51(const Input& In);
	void Light51(double Dt, const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	void First(std::initializer_list<Beat> More);      // before everything that still waits to be said
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	Cue Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Meet;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false;
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0;
	double FourIn = 0.0;                      // s until Theo says it again
	double FrozenFor = 0.0, WhiteFor = 0.0, Dark = 0.0;
	int Words = 0, Asked = 0, Nothing = 0, Touches = 0;
	TD::Pupil::Does Was = TD::Pupil::Does::Waits;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
}  // namespace TD::Mission::First51
