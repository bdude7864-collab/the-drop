// THE DROP - mission 4.6 "Daylight" as plain logic (no engine types), so it can be tested. A table in a cellar, on which he puts what he has brought up, one thing after the other; and the edge, in
// March, where it either becomes official, or is done all the same, or she goes down alone. Which of the three it is: TDDaylight.
#pragma once

#include "TDDaylight.h"

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::Day46
{
enum class Step
{
	Comes,       // it isn't a court
	Things,      // one at a time
	Stairs,      // what the record says, and where it stops saying it
	Asks,        // what happened nine days before the street
	Finding,
	March,       // the second level: the edge
	Edge,        // to it
	Bolt,        // the first official one, or one that nobody has asked for; without that: she is clipped in already
	Clip,
	Lamp,        // "leave it"
	Night,
	Done
};
bool IsEdge(Step S);

enum class CueKind
{
	Say, There, Radio, Far, Prompt,
	Card,
	Looks,       // Text: who everybody looks at
	Shows,       // the place of a thing that is not there; Text: page, ring, plate
	Rings,       // Carrick stands up and goes
	Next,
	Bolt,        // may be drilled
	Rope,        // may be clipped in to
	Goes,        // she, down
	Dusk,
	Wall,        // the lights
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
};

struct Input
{
	int Put = -1;                        // the thing he has just put down, Daylight::Proof
	bool bAtEdge = false, bNearLena = false;
	bool bBolt = false, bClip = false;
	bool bLamp = false;                  // he has had his hand on it, or has gone by
	double WallFor = 0.0;                // s of the last picture
	bool bSpoken = false, bBusy = false;
};

struct Tuning
{
	double StartDelay = 1.4;
	double RemindEvery = 26.0;
};

class Mission
{
public:
	explicit Mission(const Daylight::Brought& Has = Daylight::Brought(), Tuning InTuning = Tuning()) : T(InTuning), Pack(Has) {}
	std::vector<Cue> Tick(double Dt, const Input& In);
	std::vector<Cue> GoTo(Step Next);
	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	const Daylight::Brought& Has() const { return Pack; }
	Daylight::Ending Which() const { return Pack.Which(); }
	bool MayPut(Daylight::Proof P) const;                       // it is there, and its turn has come: the record is the last
	bool IsDown(Daylight::Proof P) const { return (Down & (1 << static_cast<int>(P))) != 0; }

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
	void Listen(double Dt, const Input& In);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	void Puts(Daylight::Proof P);
	void Misses(Daylight::Proof P);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	std::string Help(const Input& In) const;

	Tuning T;
	Daylight::Brought Pack;
	Step Now = Step::Comes;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false;
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0;
	int Down = 0, Missed = 0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
}  // namespace TD::Mission::Day46
