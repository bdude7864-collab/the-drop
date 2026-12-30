// THE DROP - mission 4.3 "DW-3" as plain logic (no engine types), so it can be tested. Two people in a lake with no walls, a lamp that hides everything, somebody else's pipe, and a lunch box
// that has written down how high the water stands every ten minutes for eighteen months. The lights are TDStars, the box is TDRecord, what comes down the pipe is TDPeephole.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::Well43
{
enum class Step
{
	Float,       // "I can't see anything." "No. You've got your lamp on."
	Stars,       // his eyes, and what there is to see
	Dark,        // swim to where there are none
	Pipe,        // steel, and a number on it
	Box,         // it hangs on the far side
	Read,        // five hundred and forty days, and the place where it stops having steps
	Kick,        // he tries it for half a minute
	Eye,         // somebody wants to see how much there is left
	Point,       // it writes every ten minutes
	Done
};

enum class CueKind
{
	Say, There, Prompt,
	Box,         // the lunch box can be taken
	Reader,      // she puts it into his hands
	Takes,       // she takes it back, and the card out of it
	Pump,        // it starts
	Still,       // it has stopped again
	Struck,      // a rim has hit him: under, and up again
	Camera,      // it comes down the thin pipe
	Shows,       // he may hold the box up to it
	Beeps,       // it has written another one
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
	bool bLamp = true;
	double Dark = 0.0, Share = 1.0;      // his eyes; how many of them burn
	bool bLooksUp = false;
	double Far = 40.0;                   // m to the pipe
	bool bTouches = false;               // his hand is on it
	bool bBox = false;                   // he has taken hold of the box
	bool bTurned = false;                // he has gone back in it
	bool bSteps = false;                 // he can see them: close enough
	bool bFound = false;                 // he has put his mark where they stop
	int Tried = 0;                       // and how often somewhere else
	bool bHolds = false;                 // both arms round it
	bool bHit = false;                   // since the last tick
	bool bShakes = false;                // it still comes down
	bool bSees = false, bSeen = false, bShown = false, bGone = false;      // the camera: now; for long enough; the box; up the pipe again
	bool bSpoken = false, bBusy = false;
};

struct Tuning
{
	double StartDelay = 1.2;
	double RemindEvery = 24.0;
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}
	std::vector<Cue> Tick(double Dt, const Input& In);
	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	std::vector<Cue> GoTo(Step Next);

	int GetHits() const { return Hits; }
	bool WasSeen() const { return bWasSeen; }
	bool WasShown() const { return bWasShown; }
	double GetFear() const;                                  // 0 to 1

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
	Step Now = Step::Float;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false, bWasLamp = true, bWasSeen = false, bWasShown = false;
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0, Unlit = 0.0;
	int Hits = 0, Blinded = 0, Misses = 0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
}  // namespace TD::Mission::Well43
