// THE DROP - mission 2.3 "Under the Pavement", as plain logic (no engine types), so it can be tested. The morning after the first night on Dalton Street: the crack in the
// road breathes. Eli drops a stone and counts, ties a rope to two things that hold, opens the road, and goes down through what a city puts on top of itself, past a beam
// with a year cut into it, onto a pavement. The mission actor tells it what has happened so far and acts on the cues.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

#include "TDBoards.h"
#include "TDFall.h"
#include "TDKnock.h"

namespace TD::Mission::Under
{
enum class Step
{
	Morning,     // the crack breathes
	Stone,       // how deep, and which rope
	Anchor,      // knock, tie, pull: two that hold
	Open,        // four slabs
	Down,        // through the fill, past the beam, into the open
	Below,       // boards: where the nails are
	Signs,       // whose street it was
	Done
};

constexpr double Drop = 18.0;                     // m from the road to the boards
constexpr double BeamAt = 4.1;                    // m under the road
constexpr double WallsEnd = 4.8;                  // m: below that there is nothing round him
constexpr double Ropes[] = {20.0, 30.0, 50.0};    // m
constexpr int RopeCount = 3;
constexpr int Slabs = 4;

enum class Sign { Shop, Row, Notice };
constexpr int Signs = 3;

// Three things within reach: the lamp post, the black beam's end, the parked car's towing eye.
enum class Tie { Post, Beam, Car };
std::vector<Knock::Thing> Things();

struct Packs
{
	bool bRelay = true;          // without it nobody upstairs hears them
	bool bMoss = false;          // he came along; then Joyce has the radio
	double CutTo = 0.0;          // m that are left of the 30 m rope where it had its bad place; 0: it is whole
};

enum class CueKind
{
	Radio,       // say this line from the radio table (Text). Not without the relay
	Say,         // the same, aloud
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Touch,       // the stone ticks on something on its way
	Land,        // something lands on wood, far below: Number 0 the stone, 1 to 4 the slab
	Come,        // she comes down on his rope
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
	double Number = 0.0;
};

struct Input
{
	bool bAtCrack = false;       // he stands at the crack in the road
	int Stones = 0;              // that he has let go of so far
	int Rope = -1;               // the one he has taken; -1: none
	const Knock::Set* Anchors = nullptr;
	bool bBeamHit = false;       // he has knocked on it
	bool bBeamGone = false;      // it came away in his hands
	bool bCarRolled = false;
	int Open = 0;                // slabs that are down
	bool bClipped = false;       // to the rope
	bool bOnRope = false;        // and his weight is on it
	double Depth = 0.0;          // m that his feet are under the road
	bool bWiped = false;         // the beam
	bool bFeet = false;          // he stands on the boards
	bool bOff = false;           // and has let go of the rope
	int Through = 0;             // how often a foot has gone through
	double Walked = 0.0;         // m along the boards, as far as he has got
	bool bHerDown = false;
	bool bLamp = false;          // their lantern hangs on the old street lamp
	bool bRead[Signs] = {false, false, false};
	bool bBusy = false;          // talking, hands full: help texts wait
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text
	double RemindEvery = 45.0;   // s without getting on: the help text once more
	double Look = 5.0;           // s at the end that nobody needs to say anything
	double Nails = 4.0;          // m along the boards until he knows how to walk on them
};

class Mission
{
public:
	explicit Mission(const Packs& InPacks = Packs(), Tuning InTuning = Tuning()) : Have(InPacks), T(InTuning) {}

	// One frame; returns what to do now, in order.
	std::vector<Cue> Tick(double Dt, const Input& In);

	Step GetStep() const { return Now; }
	double RopeLength(int Rope) const;                      // m, as it hangs on the rack today
	bool Reaches(int Rope) const { return Fall::Reach(RopeLength(Rope)) >= Drop; }
	bool AtKnot(const Input& In) const;                     // he hangs at the end of a rope that is too short
	bool MayOpen(const Input& In) const;                    // the first slab from firm road, the next ones only clipped in
	int GetLanded() const { return Landed; }                // stones he has heard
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
	struct Falling
	{
		double For = 0.0;
		int What = 0;
		bool bTouched = false;
	};

	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Drops(double Dt, const Input& In, std::vector<Cue>& Out);
	void Listen(const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Which);
	Cue Help(const Input& In) const;

	Packs Have;
	Tuning T;
	Step Now = Step::Morning;
	std::vector<Beat> Beats;     // what is still to be said, in order
	std::vector<Falling> Air;    // what is on its way down
	double Quiet = 0.0;          // s since the last one was over
	double Clock = 0.0;          // s in this step
	double HelpIn = 0.0;
	std::string HelpFor;
	int StonesWas = 0, OpenWas = 0, Landed = 0, SlabsLanded = 0;
	unsigned Told = 0;           // a bit for each thing that is said once
	bool bCalled = false;        // he has called her down
	bool bStarted = false;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);      // "stone", "down"; Done if there is no such step
}  // namespace TD::Mission::Under
