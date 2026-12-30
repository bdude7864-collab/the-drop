// THE DROP - mission 3.4 "The Cathedral" as plain logic (no engine types), so it can be tested. The end of Lena's map, a room that is measured with a shout, two ropes tied to each other, and
// a hundred and forty metres of nothing.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::Cathedral
{
enum class Step
{
	Camp,        // her candle, tag 74
	Window,      // his head out of it; a shout, and a count
	Light,       // Moss's drone: up, across, down
	Ropes,       // eighty-five and seventy-five; her two bolts
	Sill,        // over it, and the last bit of rock
	Void,        // no wall
	Knot,        // the way past it
	Floor,       // white
	Camp4,       // three lamps
	Room,        // twelve seconds
	Done
};

constexpr int LampCount = 3;
constexpr double KnotStarts = 76.0, FloorAt = 140.0;        // m under the sill

enum class CueKind
{
	Say, Radio, Hers, Prompt,
	DroneUp, DroneAcross, DroneDown,
	OthersCome,  // Dr Shah and Lena stand on the floor
	Lights,      // the drone in the middle, with everything it has
	Dark,
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
};

struct Input
{
	bool bCandle = false, bTag = false;       // looked at
	bool bOut = false;                        // his head is out of the window
	int Shouts = 0;
	bool bCounted = false;                    // the last count was right (or near enough)
	bool bMissed = false;                     // he has counted something else
	int Sent = -1;                            // where the drone is to go: 0 up, 1 across, 2 down
	bool bDroneBack = true;                   // it is here, and can be sent
	bool bTied = false;                       // the two ropes
	int Knocked = 0;                          // her bolts: 1 the one that turns, 2 the good one
	bool bAnchor = false;                     // the rope is on
	bool bOnRope = false;
	bool bRebelay = false;                    // at the pillar
	double Depth = 0.0;                       // m under the sill
	bool bNearKnot = false;                   // it is within reach
	bool bJammed = false;                     // he has run into it
	bool bDescenderOff = false;               // for a moment only two cams hold him
	bool bPast = false;
	bool bFeet = false;                       // on the floor
	bool bFree = false;                       // off the rope
	int Lamps = 0;
	bool bShown = false;                      // the twelve seconds are over
	bool bBusy = false;
	bool bSpoken = false;
};

struct Tuning
{
	double StartDelay = 1.5;
	double RemindEvery = 35.0;
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}
	std::vector<Cue> Tick(double Dt, const Input& In);
	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	std::vector<Cue> GoTo(Step Next);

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
	void Listen(const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	Cue Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Camp;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false;
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
}  // namespace TD::Mission::Cathedral
