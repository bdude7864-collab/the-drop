// THE DROP - mission 2.6 "Flood Pulse", as plain logic (no engine types), so it can be tested. At the foot of the winze lies the old pump house, and the water has written on its
// walls how high it comes. It comes again. He has a minute and a half to get himself, her and what he can carry to the one place that is dry on every line; then they wait nine
// hours for it to go down, mostly in the dark. The mission actor tells it what has happened so far and acts on the cues.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::FloodPulse
{
enum class Step
{
	Foot,        // off the rope, along the level to the pump house
	Marks,       // three things the water has left
	Signs,       // water on the rope, wind, a low note
	Up,          // to the loft, with what he can carry
	Rise,        // it comes, and stops
	Wait,        // nine hours, seven scenes
	Down,        // mud, and an opening that was not there
	Done
};

enum class Scene { Lamps, Cold, Second, Candle, Mother, Dark, Sleep, Count };

constexpr int Marks = 3;             // lines on the wall, a crisp packet, a dead man's scratch
constexpr double LoftFloor = 3.95;   // m over the pump house's floor
constexpr double GantryFloor = 2.35;
constexpr double GantryGoes = 2.90;
constexpr double Scratch = 3.40;
constexpr double FirstCrest = 3.42, SecondCrest = 3.97;

int HourOf(Scene S);                 // what the clock says when it begins: 1, 2, 3, 5, 6, 7, 8
double LevelAfter(double Seconds);   // m over the floor, by the seconds since the first sign; below 0: dry
double CurrentAfter(double Seconds); // m/s along the level and through the room
double LevelInHour(double Hour);     // while they wait, 0 to 9
double SecondPulse(double Seconds);  // in the third hour, by the seconds since its scene began

// Can he stand in that? Depth at his feet, m, and how fast it goes.
enum class Footing { Dry, Wades, Pushed, Taken };
Footing FootingIn(double Depth, double Current);

enum class CueKind
{
	Say,         // this line of the radio table (Text), aloud: nothing gets through down here
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	Flood,       // the first sign: LevelAfter(0) is now
	SheGoes,     // up the ladder
	SheReaches,  // for the bag he holds up: the Number-th
	HerLamp,     // Number 1: on, 0: off
	Hour,        // black, and then it is the Number-th hour: LevelInHour, and what that scene needs
	Ask,         // he can answer now. Number: which question
	NoAnswer,    // or not: the question is over
	Noise,       // the second pulse is heard
	Sleep,       // black
	Wake,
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
	bool bInHouse = false;       // he has come into the pump house
	bool bLines = false, bPacket = false, bScratch = false;      // looked at
	double Level = -1.0;         // of the water, m over the floor
	bool bInWater = false;       // it is round his legs
	int Handed = 0;              // bags she has taken off him
	bool bCamp = false;          // the one with the foil bag and the stove is up there
	bool bHeIsUp = false;
	bool bGantryGone = false;
	bool bLamp = true;           // his
	bool bTogether = false;      // in the foil bag, or back to back
	bool bBagHigh = false;       // what they have hangs on the pipe
	bool bChalk = false;         // he has drawn a line where the water stands
	bool bCandle = false;
	bool bHot = false;           // they have drunk it
	bool bAnswers = false;       // he has begun to answer
	bool bIsDown = false;        // on the floor again
	bool bOpening = false;       // he has looked into it
	bool bBusy = false;          // hands full, or climbing: help texts wait
	bool bSpoken = false;        // somebody is speaking: the next line waits
};

struct Tuning
{
	double StartDelay = 1.5;     // s before a step's first help text
	double RemindEvery = 40.0;
	double Patience = 170.0;     // s among the marks, then it comes all the same
	double FirstSigns = 15.0;    // s from the first sign to "up, now"
	double Answer = 11.0;        // s he has for one
	double Darkness = 7.0;       // s of it before anybody says a word
	double Holds = 24.0;         // s that the second pulse stands at its height
	double Slept = 6.0;          // s of black
	double Look = 5.0;           // s at the end that nobody needs to say anything
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}

	std::vector<Cue> Tick(double Dt, const Input& In);           // one frame; what to do now, in order

	Step GetStep() const { return Now; }
	Scene GetScene() const { return At; }                         // only in the step Wait
	double GetSceneClock() const { return Clock; }                // s since the step, or the scene, began
	bool IsAsked() const { return Asked >= 0.0; }
	bool WasAnswered(int Question) const { return Question >= 0 && Question < 3 && Answered[Question]; }
	// For the console, for trying things out and after the water has taken him: goes there at once; what lies before it is taken as done and told.
	std::vector<Cue> GoTo(Step Next, Scene S = Scene::Lamps);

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
	bool SceneIsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	void Begin(Scene S, std::vector<Cue>& Out);
	void Listen(const Input& In);
	void InScene(double Dt, const Input& In, std::vector<Cue>& Out);
	void Question(double Dt, const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	Cue Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Foot;
	Scene At = Scene::Lamps;
	std::vector<Beat> Beats;     // what is still to be said, in order
	unsigned long long Told = 0;
	bool bStarted = false;
	bool Answered[3] = {false, false, false};
	int Which = 0;               // the question that is, or was, open
	double Asked = -1.0;         // s he still has for an answer; below 0: nobody has asked
	double Clock = 0.0;          // s in this step, or scene
	double Quiet = 0.0;          // s since the last line was over
	double Dark = 0.0;           // s without a light
	double HelpIn = 0.0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);       // Done if there is no such step
const char* SceneName(Scene S);
Scene SceneFromName(const std::string& Name);     // Count if there is no such scene
}  // namespace TD::Mission::FloodPulse
