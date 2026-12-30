// THE DROP - mission 2.5 "Bad Air", as plain logic (no engine types), so it can be tested. Something knocks in the yard: a door in a wall, because the glass is falling and the
// old mine breathes out. Behind it a drift goes down into a dip, and in the dip lies air without oxygen. Dr Shah kneels down to read what somebody has written there. He gets her out,
// they blow the dip clear, and behind it lie somebody else's rope and somebody else's initials. The mission actor tells it what has happened so far and acts on the cues.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::BadAir
{
enum class Step
{
	Knock,       // out of the chapel, after the noise
	Door,        // meter first, then the wedge
	Drift,       // two bolts that are not from 1894, and she goes ahead to the third
	Down,        // she is on the floor of the dip
	Fresh,       // up on the slope again
	Air,         // fan, duct, a second door, candles
	Cache,       // L.W.
	Back,        // both doors shut, the wedge in
	Done
};

constexpr int Bolts = 3;
constexpr int Readings = 2;      // high and low
constexpr int Candles = 4;       // stubs on lumps of clay, the last one stands lowest
constexpr int Knocks = 3;

struct Packs
{
	bool bRelay = true;          // without it nobody upstairs hears them, and they hear nobody
	bool bMeter = true;          // without it: a candle, like the men did it
};

enum class CueKind
{
	Radio,       // say this line from the radio table (Text). Not without the relay
	Say,         // the same, aloud
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	SheGoes,     // on to the Number-th bolt
	SheFalls,    // in the dip
	SheWakes,
	Knock,       // at the end, the Number-th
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
	bool bAtDoor = false;        // he stands at the wall in the yard
	int Read = 0;                // how often he has held the meter, or the candle, into it
	bool bDoor = false;          // open
	double Along = -10.0;        // m into the drift, below 0: still in the yard
	int Looked = 0;              // bolts he has looked at, in order
	bool bSheReads = false;      // she has come to the third
	bool bSheIsUp = false;       // she lies where the air is good
	bool bPulls = false;
	int Breaths = 0;             // how often he has stood up for one
	bool bFan = false;           // stands in the good air, with its duct on
	bool bDuct = false;          // its end lies in the dip
	bool bWayOut = false;        // the second door is open
	bool bRuns = false;          // the fan
	double AtFace = 0.0;         // of the air at his mouth that is dead, 0 to 1
	double AtChest = 0.0;        // and at the meter
	int Burn = 0;                // stubs that burn
	bool bOneWentOut = false;
	bool bLowest = false;        // the lowest of them burns
	bool bLine = false;          // he has read what is written by the third bolt
	bool bBox = false;           // the box is open
	bool bWinze = false;         // he has looked into the shaft
	bool bOut = false;           // both of them are back in the yard
	bool bShut = false;          // the door in the wall, with the wedge in
	bool bBusy = false;          // talking, hands full: help texts wait
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text
	double RemindEvery = 40.0;   // s without getting on: the help text once more
	double Reads = 2.6;          // s from the third bolt until she falls
	double Silence = 7.0;        // s after the wedge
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
	bool MayRead() const { return Now >= Step::Cache; }      // what is written down there
	// For the console, for trying things out and after somebody has gone down for good: goes there at once; what lies before it is taken as done and told.
	std::vector<Cue> GoTo(Step Next);

private:
	struct Beat
	{
		double Wait = 0.0;       // s after the one before it is over
		CueKind Kind = CueKind::Say;
		std::string Text;
		Step Until = Step::Done;
		double Number = 0.0;
	};

	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Listen(const Input& In);
	void Falls(double Dt, const Input& In, std::vector<Cue>& Out);
	void Knocking(double Dt, const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Which);
	Cue Help(const Input& In) const;

	Packs Have;
	Tuning T;
	Step Now = Step::Knock;
	std::vector<Beat> Beats;     // what is still to be said, in order
	unsigned long long Told = 0;
	bool bStarted = false;
	bool bFell = false;
	double Clock = 0.0;          // s in this step
	double Quiet = 0.0;          // s since the last line was over
	double HelpIn = 0.0;
	double Reading = 0.0;        // s that she has been reading
	double KnockIn = -1.0;
	int Knocked = 0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);       // Done if there is no such step
}  // namespace TD::Mission::BadAir
