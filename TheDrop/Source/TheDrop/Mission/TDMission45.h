// THE DROP - mission 4.5 "The Way Back Up" as plain logic (no engine types), so it can be tested. Three places that he knows, and that have changed: a white floor that goes under while somebody else
// is on the rope; a street under the street that is a river; and the edge, with nine metres of rope too few. The clock and the water are TDWayUp.
#pragma once

#include "TDWayUp.h"

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::Up45
{
enum class Step
{
	Wait,        // somebody else is on the rope
	Falls,       // it comes over the sill
	Free,        // and nods no more
	Bolt,        // one of his
	Sill,        // the back door is shut
	Chapel,      // ten minutes; from here on it is another level
	Yard,        // to the steps
	Steps,       // against it
	Row,         // twenty-six metres of street
	End,         // of the rope; the third level
	Call,
	Hook,
	Over,
	Light,
	Done
};
enum class Place { Floor, Street, Rim };
Place PlaceOf(Step S);

enum class CueKind
{
	Say, There, Radio, Far, Prompt,      // Far: from up there, with an echo
	Card,        // Text: black, how deep, how late
	Goes,        // Lena goes up the rope
	Nods,        // it still nods
	Still,       // it does not any more
	Water,       // over the sill
	Climb,       // he may
	Cut,         // black, and then he hangs under the bolt
	Turns,       // the bolt, with his fingers
	Comes,       // the bolt has come out; he falls as far as his arm is long
	Next,        // the next level
	Chord,       // the water has found the bellows
	Rises,       // it is in the chapel
	Dim,         // his lamp gives up
	Bright,      // new batteries
	Stone,       // on her hand
	Echo,        // his own voice
	Answer,      // somebody else's
	Hook,        // it comes down
	Hoist,
	Lamp,        // the one at the edge
	Holds,       // what she holds out to the camera; Text: Core, Slate or Card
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
	WayUp::Bag Has;
	double Deep = 0.0;                   // m of water on him
	bool bHangs = false;                 // he is on the rope
	double Up = 0.0;                     // m that he has climbed since he may
	int Mend = -1;                       // at the bolt: 0 the drill, 1 a sling round the pillar, 2 past it as it is
	bool bOverSill = false;
	bool bAtYard = false, bAtSteps = false, bAtTop = false, bAtRope = false;      // where he is in the street
	bool bAtKnot = false, bAtLip = false;                                         // on the rope: under the bolt, and under the sill
	bool bAtBeam = false;                // on the steps, where a timber has come down and he has to stoop
	bool bOut = false;                   // off the boards by the houses, where it is deeper and quicker
	double Along = 0.0;                  // 0 to 1 of the Row
	bool bSwept = false;                 // since the last tick
	int Calls = 0;                       // how often he has called out since the last tick
	bool bHookHers = false, bHookHis = false;
	double Hoisted = 0.0;                // 0 to 1
	bool bLooksBack = false;
	bool bSpoken = false, bBusy = false;
};

struct Tuning
{
	double StartDelay = 1.2;
	double RemindEvery = 24.0;
	double SheNeeds = 62.0;              // s that she is on the rope
};

class Mission
{
public:
	explicit Mission(const WayUp::Bag& Has = WayUp::Bag(), Tuning InTuning = Tuning()) : T(InTuning), Way(Has) {}
	std::vector<Cue> Tick(double Dt, const Input& In);
	Step GetStep() const { return Now; }
	double GetClock() const { return Clock; }
	std::vector<Cue> GoTo(Step Next);
	const WayUp::Clock& GetWay() const { return Way; }
	WayUp::Bolt GetBolt() const { return How; }
	double GetFear() const;                                  // 0 to 1
	double Floor() const;                                    // m of water on the white floor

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
	void Enter(Step Next, const Input& In, std::vector<Cue>& Out);
	void Listen(double Dt, const Input& In);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	std::string Help(const Input& In) const;

	Tuning T;
	WayUp::Clock Way;
	WayUp::Bolt How = WayUp::Bolt::Risk;
	Step Now = Step::Wait;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false;
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0, SinceFalls = -1.0;
	int Called = 0, Sweeps = 0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
}  // namespace TD::Mission::Up45
