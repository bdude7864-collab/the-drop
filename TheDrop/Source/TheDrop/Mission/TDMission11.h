// THE DROP - mission 1.1 "2:14 a.m.", the bridge job, as plain logic (no engine types), so it can be tested.
// The tutorial on the Graybridge bridge: Eli starts on rope under the deck, goes down to the bottom chord to check the
// gusset bolts, changes over and climbs. A metre or two up, Low Bank goes dark across the river; he climbs out over
// the edge. ATDMissionBridge (Mission/TDMissionBridge) feeds it the player's rope state and acts on the cues.
#pragma once

#include <string>
#include <vector>

namespace TD::Mission
{
enum class Step11
{
	Start,       // hanging under the deck, the radio not yet on
	Down,        // going down to the chord
	ChangeOver,  // bolts counted: change over and climb
	Collapse,    // Low Bank has just gone; the radio comes in a few seconds later
	Out,         // climb out over the edge
	Done
};

enum class CueKind
{
	Radio,      // say this line from the radio table (Id)
	Prompt,     // show this help text (Text)
	Collapse,   // the rumble, the cables humming and Low Bank's lights going out
	Done
};

struct Cue
{
	CueKind Kind;
	std::string Text;      // a radio line's row name, or the help text for keys
	std::string PadText;   // the help text for a pad (prompts only)
};

struct Input11
{
	bool bOnRope = false;
	bool bOnAscenders = false;
	double HarnessZ = 0.0;   // metres, the player's position (capsule centre)
};

struct Tuning11
{
	double DeckZ = 30.0;          // the walkway, m
	double ChordBelowDeck = 4.6;  // harness this far under the deck = at the bottom chord
	double ChordHold = 2.0;       // s at the chord before the bolts are counted
	double StartDelay = 2.0;      // s before Moss comes on
	double ClimbBeforeCollapse = 1.5;  // m climbed on the ascenders from the lowest point
	double RadioAfterCollapse = 4.0;   // s
	double OutAboveDeck = 0.6;    // harness this far over the walkway = out on the deck
	double RemindEvery = 25.0;    // s without getting on: the help text once more (this is where the game is learnt)
	double VanAfter = 5.0;        // s off the rope before the text about the van
	double GettingOn = 0.5;      // m moved on the rope the right way = he knows how, so no reminder yet
};

class Bridge11
{
public:
	explicit Bridge11(Tuning11 InTuning = Tuning11()) : T(InTuning) {}

	// One frame; returns what to do now, in order.
	std::vector<Cue> Tick(double Dt, const Input11& In);

	Step11 GetStep() const { return Step; }
	double GetLowestZ() const { return LowestZ; }

private:
	// Shows a help text and keeps it for Remind.
	void Help(std::vector<Cue>& Out, const char* Keys, const char* Pad);
	// The same text again after RemindEvery seconds in which nothing moved the way it should.
	void Remind(std::vector<Cue>& Out, double Dt, const Input11& In);

	Cue LastHelp{CueKind::Prompt, "", ""};
	double HelpIn = 0.0;     // s until the text comes again
	double HelpZ = 0.0;      // where the harness was when he last got on
	Tuning11 T;
	Step11 Step = Step11::Start;
	double Clock = 0.0;      // s in this step
	double AtChord = 0.0;    // s held at the chord
	double LowestZ = 1e9;
	bool bOffRope = false;   // done and unclipped: the reminders speak of the van
};

const char* StepName(Step11 S);
}  // namespace TD::Mission
