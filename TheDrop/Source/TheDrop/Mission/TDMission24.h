// THE DROP - mission 2.4 "Old Low Bank", as plain logic (no engine types), so it can be tested. The street under the street has a ginnel, the ginnel has steps, and at their
// foot lies a pit yard. The printed story says: a disused mine, no loss of life. The inspector's book, the tally board and a rail in the chapel say something else, if one
// gets the light right. Then Camp 2, and three notes on a harmonium. The mission actor tells it what has happened so far and acts on the cues.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

#include "TDEvidence.h"
#include "TDRelief.h"

namespace TD::Mission::LowBank
{
enum class Step
{
	Air,         // the Row is filled in at both ends, but the air goes somewhere
	Down,        // the ginnel and the steps
	Yard,        // the pit, and what is printed about it
	Papers,      // the office and the lamp room, in any order
	Chapel,      // the names
	Camp,        // bags, stove, lantern; then the harmonium
	Done
};

constexpr int Boards = 3;        // nailed over the ginnel's mouth
constexpr int Empty = 19;        // hooks without a tally, and names on the rail
constexpr int CampParts = 3;
constexpr int Notes = 4;         // three that sound, and one that does not
constexpr int Knocks = 3;

struct Packs
{
	bool bRelay = true;          // without it nobody upstairs hears them, and they hear nobody
	bool bCamera = true;         // without it she writes it all out by hand
};

enum class CueKind
{
	Radio,       // say this line from the radio table (Text). Not without the relay
	Say,         // the same, aloud
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Knock,       // under the floor, the Number-th
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
	double Number = 0.0;
};

enum class Room { Outside, Office, Lamps, Chapel };

struct Input
{
	double Along = 0.0;          // m along the Row that he has come from where he landed
	int Off = 0;                 // boards that are off the ginnel's mouth
	bool bOnSteps = false;
	bool bInYard = false;        // he has come out at the bottom
	Room Where = Room::Outside;
	bool bDoor = false;          // the office's is open
	bool bTurned = false;        // the report is open at its last page
	const Evidence::Set* Has = nullptr;
	int Shots = 0;               // pictures he has taken, or that she has written out
	Relief::Why Last = Relief::Why::Fine;                     // how the last of them came out
	Evidence::Item Of = Evidence::Item::Pages;                // and what it was of
	bool bHeadLamp = true;       // is on
	bool bLantern = false;       // stands beside what he wants to read
	int Strokes = 0;             // of chalk on the wall
	int Counts = 0;              // how often he has said: that is all of them
	int Parts = 0;               // of the camp that stand
	int Keys = 0;                // of the harmonium that he has pressed
	bool bBusy = false;          // talking, hands full: help texts wait
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text
	double RemindEvery = 45.0;   // s without getting on: the help text once more
	double Silence = 3.4;        // s after the key that says nothing
	double Between = 1.15;       // s between two knocks
	double Look = 5.0;           // s at the end that nobody needs to say anything
};

class Mission
{
public:
	explicit Mission(const Packs& InPacks = Packs(), Tuning InTuning = Tuning()) : Have(InPacks), T(InTuning) {}

	// One frame; returns what to do now, in order.
	std::vector<Cue> Tick(double Dt, const Input& In);

	Step GetStep() const { return Now; }
	bool IsCounted() const { return bCounted; }              // the tally board is done with, however he counted
	bool MayPlay() const { return Now == Step::Camp && bAsked; }
	// A picture that came out, or a page that she has written out, is worth this much.
	Evidence::Worth Gives() const { return Have.bCamera ? Evidence::Worth::Photographed : Evidence::Worth::Copied; }
	double Takes() const { return Have.bCamera ? 1.3 : 4.0; }                      // s that he has to hold still
	// For the console and for trying things out: goes there at once; what lies before it is taken as done and told.
	std::vector<Cue> GoTo(Step Next);

private:
	struct Beat
	{
		double Wait = 0.0;       // s after the one before it is over
		CueKind Kind = CueKind::Say;
		std::string Text;
		Step Until = Step::Done;
	};

	bool Has(const Input& In, Evidence::Item I) const { return In.Has != nullptr && In.Has->Is(I); }
	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Listen(const Input& In);
	void Pictures(const Input& In);
	void Counted(const Input& In);
	void Knocking(double Dt, const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Which);
	Cue Help(const Input& In) const;

	Packs Have;
	Tuning T;
	Step Now = Step::Air;
	std::vector<Beat> Beats;     // what is still to be said, in order
	double Quiet = 0.0;          // s since the last one was over
	double Clock = 0.0;          // s in this step
	double HelpIn = 0.0;
	std::string HelpFor;
	int ShotsWas = 0, CountsWas = 0, Flats = 0;
	double KnockIn = -1.0;
	int Knocked = 0;
	unsigned long long Told = 0;           // a bit for each thing that is said once
	bool bCounted = false, bAsked = false;
	bool bStarted = false;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);      // "yard", "chapel"; Done if there is no such step
}  // namespace TD::Mission::LowBank
