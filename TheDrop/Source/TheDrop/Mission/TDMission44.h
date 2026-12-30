// THE DROP - mission 4.4 "Storm" as plain logic (no engine types), so it can be tested. The way back through the sump against a river that rises, a lamp that somebody has left on, a telephone,
// and nine things of which one cannot have them all. How he pulls himself along is TDHaul44.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::Storm44
{
enum class Step
{
	Lake,        // same way back, only now it is uphill
	Pull,        // hand over hand
	Smudge,      // the last sixty metres, and what he has left there
	Bank,        // no stone, and a telephone
	Phone,       // six hours
	Leave,       // what stays
	Lamp,        // who for
	Done
};

// What lies on the last dry gravel.
enum class Thing { Core = 0, Drill, Bag, Food, Stove, Aid, Batteries, Rope, Slate, Count };
constexpr int Things = static_cast<int>(Thing::Count);
const char* ThingName(Thing T);
double ThingKg(Thing T);

class Load
{
public:
	static constexpr double Bare = 290.0, PerKg = 5.0, Has = 360.0;       // minutes: with nothing; for every kilo; and until it is there
	bool Turn(Thing T);                                                   // takes it, or puts it back; whether he has it now
	bool Is(Thing T) const { return bIs[static_cast<int>(T)]; }
	double Kg() const;
	double Minutes() const { return Bare + PerKg * Kg(); }
	bool IsLate() const { return Minutes() > Has; }
	std::string Says() const;                                             // "5 h 20"

private:
	bool bIs[Things] = {};
};

enum class CueKind
{
	Say, There, Radio, Prompt,
	Under,       // she nods, and he can go under
	Cut,         // black, and then they are further on; Count: metres that are left
	Rings,       // the telephone
	Spread,      // the nine things can be picked up
	Tells,       // Text: how long it takes now
	Rope,        // he can clip on
	Out,         // the lamp goes out
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	int Count = 0;
};

struct Input
{
	bool bUnder = false;                 // he is in it, with his hand on the line
	double Left = 222.0;                 // m of string
	bool bPulled = false;                // since the last tick
	bool bSwept = false;                 // since the last tick
	bool bHeld = false;                  // he has held on through one of them, since the last tick
	double Tired = 0.0;
	bool bUp = false;                    // his head is out
	bool bPhone = false;                 // he has answered it
	int Turned = -1;                     // the thing he has just picked up or put back
	Load Pack;
	bool bClips = false;                 // he hangs on the rope
	bool bLooksBack = false;             // at the lamp
	bool bSpoken = false, bBusy = false;
};

struct Tuning
{
	double StartDelay = 1.2;
	double RemindEvery = 24.0;
};

constexpr double StartsAt = 222.0, CutAt = 184.0, GoesOnAt = 60.0, SeesAt = 32.0;      // m

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}
	std::vector<Cue> Tick(double Dt, const Input& In);
	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	std::vector<Cue> GoTo(Step Next);
	double GetFear() const;                                  // 0 to 1
	double Rising(double Left) const;                        // of the river, 0 to 1

private:
	struct Beat
	{
		double Wait = 0.0;
		CueKind Kind = CueKind::Say;
		std::string Text;
		Step Until = Step::Done;
		int Count = 0;
	};

	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Listen(double Dt, const Input& In);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	std::string Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Lake;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false;
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0;
	int Pulls = 0, Holds = 0, Sweeps = 0, Commented = 0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
}  // namespace TD::Mission::Storm44
