// THE DROP - mission 3.3 "Finding Lena" as plain logic (no engine types), so it can be tested. A January morning by a river, a cabin with nobody in it, a ditch that steams, and somebody in
// the reeds who watches how he goes about it.
#pragma once

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::Lena
{
enum class Step
{
	Van,         // the label, and how Moss found the place
	Path,        // light, frost, birds
	Cabin,       // nobody in
	Ditch,       // warm water, a slate
	Float,       // three times from post to post
	Lena,        // a voice
	Talk,        // what he has to show
	Second,      // more water than there ought to be
	Map,         // white paper
	Done
};

enum class CueKind
{
	Say,         // this line of the radio table (Text), aloud
	Radio,       // the same, out of the radio
	Hers,        // Lena says it, from where she stands
	Prompt,      // show this help text (Text for keys, PadText for a pad; empty: the same)
	LenaComes,   // she stands on the path, behind him
	Talk,        // the talk that begins with this line of the talk table (Text)
	PumpTwo,     // it starts, 22 miles away and 40 minutes ago
	GoIn,        // black for a moment; then at her table
	Boots,       // she looks for the other one (she comes along)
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
	bool bOut = false;           // he has set out from the van
	double Path = 0.0;           // 0 at the van, 1 at the cabin
	bool bKnocked = false;
	bool bMug = false, bJars = false, bFourteen = false, bSign = false, bHelmet = false;      // looked at; the label is back on its jar
	bool bDoorTried = false;     // his hand on it
	bool bInside = false;        // he has gone in
	bool bDitch = false;         // at the wall with the pipe
	bool bPlate = false, bSlate = false;
	int Good = 0;                // times that count
	int Hung = 0;                // times that a float hung on the wall
	int Odd = 0;                 // times that did not agree
	bool bStaff = false, bLine = false;      // read; written on the slate
	bool bFloatsBack = false;
	bool bCarries = false;       // floats in his hands: he is putting them away
	int Timing = 0;              // 1 good, 0 late, -1 a guess
	bool bTalking = false;
	std::string Next;            // which talk is still to come: TGN, GN, TN, TG; nothing when it is enough
	double Deep = 0.10;          // m on the staff
	bool bTimedAgain = false;    // the two of them
	bool bAtTable = false;
	bool bCounted = false;       // the talk about the stone is over
	bool bComes = false;         // she would
	bool bAsked = false;         // the last talk is over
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
	std::vector<Cue> GoTo(Step Next);              // for the console

private:
	struct Beat
	{
		double Wait = 0.0;       // s after the one before it is over
		CueKind Kind = CueKind::Say;
		std::string Text;
		Step Until = Step::Done;
	};

	bool IsDone(const Input& In) const;
	void Enter(Step Next, const Input& In, std::vector<Cue>& Out);
	void Listen(const Input& In, std::vector<Cue>& Out);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	Cue Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Van;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false, bWasTalking = false;
	int Good = 0, Hung = 0, Odd = 0;               // as far as they have been spoken about
	std::string Begun;                             // the last talk that was begun
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0;
	double SinceLine = 0.0;                        // s since today's line was written
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
}  // namespace TD::Mission::Lena
