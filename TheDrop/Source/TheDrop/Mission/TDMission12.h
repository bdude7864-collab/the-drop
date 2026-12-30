// THE DROP - mission 1.2 "The Edge", as plain logic (no engine types), so it can be tested.
// Watch Manager Dana Ruiz has a building hanging over a hole and nobody who can reach it. Eli finds her, takes the anchor
// kit, picks two anchors he'd trust, ties them to one master point (Mission/TDAnchorMath), leans on it, sets the edge
// roller, and goes over the edge on her word. ATDMissionEdge (Mission/TDMissionEdge) feeds it what has happened so far
// and acts on the cues. Nothing here depends on the order things happened in: a step whose condition is already true is
// passed at once, so walking off, falling or doing things early can't stop the mission.
#pragma once

#include "TDAnchorMath.h"

#include <string>
#include <vector>

namespace TD::Mission::Edge12
{
enum class Step
{
	Arrive,    // find the officer in charge
	Kit,       // take the anchor kit from her table
	Anchors,   // check what's there and sling two that hold
	Master,    // both ends in hand: find the place and tie them together
	Load,      // lean on it before anyone's life is on it
	Edge,      // the roller, where the rope goes over
	SayGo,     // nobody goes over without her word
	Over,      // clip in and go
	Done
};

enum class CueKind
{
	Radio,     // say this line from the radio table (Text)
	Prompt,    // show this help text (Text for keys, PadText for a pad; empty: the same)
	SayGo,     // she gives her word: face to face if the player is near, else over the radio
	Done
};

struct Cue
{
	CueKind Kind;
	std::string Text;
	std::string PadText;
};

struct Input
{
	bool bKitOffered = false;   // she has said where the kit is (the talk's outcome M12_Kit)
	bool bKitTaken = false;
	int AnchorsSlung = 0;       // anchors that hold and carry a sling, two eyes on one engine counted once
	bool bTied = false;
	bool bLoaded = false;       // leaned on, and it held
	bool bRollerSet = false;
	bool bGoSaid = false;       // her line has been said to the end
	bool bOnRope = false;
	double BelowLip = 0.0;      // m the harness is under the edge
	bool bBusy = false;         // talking, hands full or another line still up: help texts wait their turn
};

struct Tuning
{
	double StartDelay = 2.0;    // s before Moss comes on
	double RemindEvery = 40.0;  // s without getting on: the help text once more
	double DoneBelowLip = 3.0;  // m
	int AnchorsNeeded = 2;
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}

	// One frame; returns what to do now, in order.
	std::vector<Cue> Tick(double Dt, const Input& In);

	Step GetStep() const { return Now; }

private:
	bool IsDone(const Input& In) const;                      // this step's condition
	void Enter(Step Next, std::vector<Cue>& Out);
	Cue Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Arrive;
	double Clock = 0.0;      // s in this step
	double HelpIn = 0.0;     // s until the help text is due; it then waits while the player is busy
	int HelpFor = 0;         // which of the step's texts was shown last
	bool bStarted = false;   // Moss has been on
};

// The line at the foot of the screen while both ends are in hand: what the angle does to the load, or what is wrong
// with where you stand.
std::string MasterLine(const MasterCheck& C, bool bPad);

const char* StepName(Step S);
}  // namespace TD::Mission::Edge12
