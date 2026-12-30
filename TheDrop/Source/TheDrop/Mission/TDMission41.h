// THE DROP - mission 4.1 "Last Supplies" as plain logic (no engine types), so it can be tested. An empty table, what two people need who swim through a rock and come out again, three loads
// down a shaft at the signals of a bell that nobody knew was there, and nine people who are at home in bed.
#pragma once

#include "TDDive.h"

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::Supplies41
{
enum class Step
{
	Empty,       // four days, and a table with nothing on it
	Lay,         // what goes down, laid together on a sheet; she says how it kills them
	Send,        // three loads, a hundred and eighteen metres
	Blind,       // by word of mouth: too late
	Bell,        // a wire, a handle, and something rings
	Three,       // the first load: he learns the code
	Four,        // the second: something in it that nobody packed
	Look,        // up the shaft
	Five,        // the third: the steel, and the mine draws breath
	Count,       // what has arrived
	Men,         // three rings
	Done
};

enum class CueKind
{
	Say, There, Radio, Prompt,     // himself; somebody beside him; somebody a hundred and eighteen metres above him
	Cup,         // she draws it on the table with a wet finger
	Kit,         // the things on the floor can be laid on the sheet
	Down,        // black, and he stands at the foot of the shaft
	Lets,        // they let it down without waiting for him
	Handle,      // the handle on the wall can be pulled
	Rope,        // the next load hangs over the timbers: Text says which
	Tin,         // it lies on top of what comes out of the bag
	Lamps,       // one after another, round the mouth of the shaft
	Clears,      // the rope goes up without him
	Air,         // it stops, and turns
	Answer,      // three blows on the iron plate
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
};

struct Input
{
	bool bAsked = false;                 // he has asked her since the last tick
	Dive::Plan Laid;                     // what lies on the sheet
	bool bAtFoot = false;                // of the shaft
	bool bNearWire = false;
	bool bPulled = false;                // the handle, since the last tick
	int Rang = 0;                        // a whole signal since the last tick
	bool bStruck = false, bTipped = false, bLifted = false, bPassed = false, bLanded = false;      // the load, since the last tick
	bool bFree = false;                  // it hangs, and nothing moves
	bool bStands = false;                // on a timber
	bool bUnder = false;                 // he stands under it
	bool bLoose = false;                 // the load is off the hook
	bool bUp = false;                    // and the hook is up again
	bool bRead = false;                  // what it says on the lid
	bool bLooksUp = false;
	bool bLit = false;                   // all the lamps round the mouth
	double Depth = 0.0;                  // of the load
	Dive::Plan Comes;                    // what has arrived in one piece
	bool bBusy = false;
	bool bSpoken = false;
};

struct Tuning
{
	double StartDelay = 1.5;
	double RemindEvery = 30.0;
};

// The draught in the shaft, so many seconds after the pumps have been switched on; m/s, up is more than nothing. Before that and long after it the mine breathes out.
double Draught(double Since);
constexpr double StillFor = 5.0, DrinksFor = 26.0, SpentFor = 4.0;

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}
	std::vector<Cue> Tick(double Dt, const Input& In);
	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	std::vector<Cue> GoTo(Step Next);
	int GetWrong() const { return Wrong; }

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
	void Judge(const Input& In);
	void Mishap(const Input& In);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	std::string Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Empty;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false;
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0, Aired = -1.0;
	int Wrong = 0, Hits = 0, Falls = 0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
}  // namespace TD::Mission::Supplies41
