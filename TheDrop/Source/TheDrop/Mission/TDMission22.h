// THE DROP - mission 2.2 "The Street Below", as plain logic (no engine types), so it can be tested. Six in the morning: Eli and Dr Shah go down ninety metres to the piece
// of Dalton Street that fell in one piece. She takes three measurements, he holds the staff for her in the dark; he finds a place for the night, and they set up Camp 1.
// What he planned at the table in 2.1 is what they have with them. The mission actor tells it what has happened so far and acts on the cues.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

#include "TDCampSite.h"

namespace TD::Mission::Below
{
enum class Step
{
	Hang,        // the last pitch, on the rope he chose for it
	Street,      // they stand on it, and it is quiet
	Survey,      // three measurements, in any order
	Place,       // where to sleep
	Camp,        // Camp 1, out of what is in the packs
	Lights,      // the other end of the street
	Done
};

// What came down with them: the plan of 2.1.
struct Packs
{
	bool bGasMeter = false;
	bool bStove = false;
	bool bDryClothes = false;
	bool bTarpaulin = false;
	bool bBags = false;          // two sleeping bags
	bool bCamera = false;
	bool bRelay = false;         // without it nobody upstairs hears them
	bool bMoss = false;          // he came along; then Joyce has the radio
};

enum class Station { Lamp, Doorstep, Crack };
constexpr int Stations = 3;

// What there is to set up, in no order but that the relay comes last.
enum class Part { Tarpaulin, Stove, Bags, Relay };
constexpr int Parts = 4;

enum class CueKind
{
	Radio,       // say this line from the radio table (Text). Not without the relay
	Say,         // the same, aloud
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Reading,     // she has her number for station Number
	Heard,       // in the dark: 1 something that dripped stops, 2 something that is no water
	Sign,        // the place answers: Number 1 the first sign, 2 nobody can miss it
	WhiteLights, // at the other end of the street two lights go on
	Shade,       // her hand over their lamp
	Done         // Number 1: they sleep, 0: one of them sits up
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
	bool bFeet = false;          // he stands on the street, on the rope or off it
	bool bDown = false;          // and has let go of the rope
	bool bHerDown = false;       // so does she
	int Holds = -1;              // the station at which he holds the staff upright; -1: he does not
	bool bLamp = true;           // his head lamp is on
	int Found = 0;               // how many of the things that people left he has picked up
	int BagAt = -1;              // the place at which the kit bag stands; -1: he carries it
	const Camp::Site* Site = nullptr;      // that place
	bool bSetUp[Parts] = {false, false, false, false};
	bool bSeen = false;          // he looks at the lights
	bool bBusy = false;          // talking, hands full: help texts wait
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text
	double RemindEvery = 45.0;   // s without getting on: the help text once more
	double Hush = 7.0;           // s that nobody says a word on the street
	double Reading = 10.0;       // s of dark and of holding still for one number
	double Slip = 2.0;           // how much faster than it came her number goes when he moves
	double LampSaid = 14.0;      // s between two times she asks for the dark
	double Settle = 5.0;         // s at a good place before it is one
	double Evening = 12.0;       // s in the finished camp before the lights
	double Count = 9.0;          // s that they look at them
};

class Mission
{
public:
	explicit Mission(const Packs& InPacks = Packs(), Tuning InTuning = Tuning()) : Have(InPacks), T(InTuning) {}

	// One frame; returns what to do now, in order.
	std::vector<Cue> Tick(double Dt, const Input& In);

	Step GetStep() const { return Now; }
	bool HasReading(Station S) const { return bRead[static_cast<int>(S)]; }
	int Readings() const { return (bRead[0] ? 1 : 0) + (bRead[1] ? 1 : 0) + (bRead[2] ? 1 : 0); }
	double GetReading() const { return Held / T.Reading; }      // 0 to 1 of the one she is taking
	bool Needs(Part P) const;                                   // it is in the packs, or is wanted at every camp
	bool IsSetUp(const Input& In) const;
	bool IsWarm(const Input& In) const { return Have.bStove && In.bSetUp[static_cast<int>(Part::Stove)]; }
	bool CanSleep() const { return Have.bBags; }
	int GetMoved() const { return Moved; }                      // how often a place has sent them on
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

	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Listen(double Dt, const Input& In, std::vector<Cue>& Out);
	void Measure(double Dt, const Input& In, std::vector<Cue>& Out);
	void Settle(double Dt, const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	Cue Help(const Input& In) const;
	std::vector<Beat> Opening(Step S) const;

	Packs Have;
	Tuning T;
	Step Now = Step::Hang;
	std::vector<Beat> Beats;     // what is still to be said, in order
	double Quiet = 0.0;          // s since the last one was over
	double Clock = 0.0;          // s in this step
	double HelpIn = 0.0;
	std::string HelpFor;
	bool bRead[Stations] = {false, false, false};
	int Taking = -1;             // the station of the number she is taking
	double Held = 0.0;           // s of it
	double LampIn = 0.0;         // s until she may ask for the dark again
	bool bHeard = false;         // this station's sound in the dark has been
	Camp::Waiting Bag;
	int BagWas = -1;
	int Moved = 0;
	int FoundTold = 0;
	double SeenFor = 0.0;
	bool bCounted = false;
	bool bStands[Parts] = {false, false, false, false};
	bool bStarted = false;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);      // "survey", "camp"; Done if there is no such step
}  // namespace TD::Mission::Below
