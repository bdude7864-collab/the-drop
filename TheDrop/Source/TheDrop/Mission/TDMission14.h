// THE DROP - mission 1.4 "Bus 41", as plain logic (no engine types), so it can be tested.
// The night bus lies on a shelf 57 m down with its lights on and three people in it. Eli goes down past the layers that drop stones, gets in
// at the back window, looks the three over and decides who goes first, rigs a haul, and brings them out one by one while the bus gives way
// under him; when it is empty it goes. ATDMissionBus (Mission/TDMissionBus) tells it what has happened so far and acts on the cues. A step whose
// condition is already true is passed at once, so doing things early, late or half does not stop it.
#pragma once

#include <string>
#include <vector>

namespace TD::Mission::Bus41
{
enum class Step
{
	Word,      // Ruiz: three warm shapes in it, and whoever goes down decides
	Over,      // clip in at the master point that is rigged, and over the edge
	Down,      // 57 m of wall
	Shelf,     // off the rope, to the back window
	Look,      // three people, three bands
	Rig,       // the gear has come down: pulley, clamp, line
	Free,      // Gareth: his seat, the stretcher, the straps
	Haul1,     // out with him, and up
	Joyce,     // the same with her
	Callum,    // he can climb
	Bell,      // nobody is in there
	Up,        // clip in and call it
	Done
};

enum class CueKind
{
	Radio,     // say this line from the radio table (Text)
	Prompt,    // show this help text (Text for keys, PadText for a pad; empty: the same)
	Talk,      // this row begins now, with whoever says it (Text)
	Rocks,     // Text "wall" or "shelf": stones may come there from now on (Number 1) or not (0)
	Fall,      // Text "wall" or "shelf": one comes down now, whatever the dice say
	Shift,     // the bus gives (Number: how hard, 0 to 1)
	Gear,      // the crew lets the stretcher and the pulleys down
	Bell,      // the bus's own bell
	Go,        // the slab lets go
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
	double Number = 0.0;
};

enum Who : int { Callum = 0, Joyce = 1, Gareth = 2 };

struct Input
{
	bool bGoSaid = false;         // her last word (the talk's outcome M14_Go)
	bool bOnRope = false;
	bool bWeighted = false;       // the rope pulls at him, so it cannot come off
	double BelowLip = 0.0;        // m he is under the edge
	bool bOnShelf = false;        // he stands on the shelf or in the bus
	double ToBus = 100.0;         // m from the back window
	bool bInBus = false;
	double PastMiddle = -100.0;   // m he is in front of the middle of the bus
	bool bPaneOut = false;
	int Bands[3] = {0, 0, 0};     // 1 red, 2 yellow, 3 green, 0 none
	bool bBleeds = true;          // Gareth: the tourniquet is not on
	bool bRigged = false;
	bool bSeatFree = false;
	bool bStretcherIn = false;    // it lies empty in the bus
	bool bGarethIn = false;       // strapped in
	double Moved = 0.0;           // m the stretcher has come with whoever is in it
	bool bArrived = false;        // it is at the wall
	bool bGarethUp = false;       // the crew has him
	bool bJoyceTalked = false;    // "is he up? good"
	bool bJoyceIn = false;
	bool bJoyceUp = false;
	bool bCallumUp = false;
	bool bBusGone = false;
	bool bCalled = false;         // he has clipped in to go up
	bool bBusy = false;           // talking, hands full or another line still up: help texts wait their turn
	bool bRadio = false;          // somebody is on the radio
	bool bDark = false;           // his lamp is off
};

struct Tuning
{
	double StartDelay = 2.0;      // s before the first help text
	double RemindEvery = 45.0;    // s without getting on: the help text once more
	double RocksFrom = 14.0;      // m of wall that drops stones
	double RocksTo = 46.0;
	double Falls[3] = {24.0, 32.5, 40.5};      // m: there one comes for certain (the ledges to get under are at 23 and 39 m)
	double NearBus = 4.0;         // m
	double ShiftAt = 5.0;         // m of the first haul at which the bus gives
	double FallAt = 7.2;          // and at which a stone comes on the shelf
	double Quiet = 3.0;           // s he stands alone before the bell
	double AfterBell = 2.4;       // s until he says it
	double AfterWords = 4.2;      // s until it goes
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}

	// One frame; returns what to do now, in order.
	std::vector<Cue> Tick(double Dt, const Input& In);

	Step GetStep() const { return Now; }
	// For the console and for trying things out: goes there at once; what lies before it is taken as told.
	std::vector<Cue> GoTo(Step Next);

private:
	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void OnTheWay(double Dt, const Input& In, std::vector<Cue>& Out);
	static int HelpVariant(Step Now, const Input& In);
	static Cue Help(Step Now, int Variant);
	bool Once(bool& bFlag) { const bool bFirst = !bFlag; bFlag = true; return bFirst; }

	Tuning T;
	Step Now = Step::Word;
	double Clock = 0.0;      // s in this step
	double HelpIn = 0.0;
	int HelpFor = -1;
	double Alone = 0.0;      // s with nobody left in the bus and him out of it
	bool bStarted = false;
	bool bLayers = false, bRocksOn = false, bRocksOff = false, bBelow = false, bLights = false;
	int Fell = 0;            // how many of the certain ones have come
	bool bTail = false, bNear = false, bHello = false, bMiddle = false, bWrong = false;
	bool bLever = false, bSeat = false, bHaulShift = false, bHaulFall = false, bOneUp = false;
	bool bRang = false, bSpoke = false, bWent = false, bGone = false;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);      // "haul1", "bell"; Done if there is no such step
}  // namespace TD::Mission::Bus41
