// THE DROP - mission 3.7 "The Story Breaks" as plain logic (no engine types), so it can be tested. A reporter who asks one question, three sentences that have to stand, a face for them, a stone
// held into the light, and six o'clock at a cabbage stall.
#pragma once

#include "TDStory.h"

#include <initializer_list>
#include <string>
#include <vector>

namespace TD::Mission::News37
{
enum class Step
{
	Visitor,     // who she is, what she has, what she needs
	Table,       // three sheets, two things on each
	Face,        // somebody says it
	Lamp,        // the core in the light
	Stall,       // six o'clock
	Answer,      // his
	Done
};

enum class Face { Priya, Ruiz, Lena, Theo, Eli, Count };

constexpr double HoldFor = 3.0;           // s that the lines have to be seen

enum class CueKind
{
	Say, There, Prompt,        // There: somebody in the same room
	Sheets,      // she lays three sheets on the table
	Faces,       // one of them can be chosen now
	Light,       // her lamp on, the core in his hand
	Later,       // dark, and the street in the evening
	Tv,          // the small telly says it
	Live,        // and shows him, at the hoarding
	Lamps,       // everything on the rim goes on
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
};

struct Input
{
	TD::Story::Thing Up = TD::Story::Thing::Count;          // what he has just picked up
	bool bTried = false;                                    // two things lie on a sheet since the last tick
	TD::Story::Verdict Was = TD::Story::Verdict::Missing;
	TD::Story::Pair Try;
	TD::Story::Pair Laid[TD::Story::Sentences];             // what lies there and stands
	bool bOpen[TD::Story::Sentences] = {true, true, true};  // could still be done with what is left
	Face Chosen = Face::Count;
	double Seen = 0.0;                                      // s that the lines have been good to see
	bool bInLight = true;                                   // the stone is in the beam of her lamp
	bool bThere = false;                                    // he stands at the stall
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
	void Listen(const Input& In);
	void Judge(const Input& In);
	void Broadcast(const Input& In);
	void Speak(double Dt, const Input& In, std::vector<Cue>& Out);
	void Tell(std::initializer_list<Beat> More);
	bool Once(int Bit);
	bool Has(int Bit) const { return (Told & (1ull << Bit)) != 0ull; }
	std::string Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Visitor;
	std::vector<Beat> Beats;
	unsigned long long Told = 0;
	bool bStarted = false;
	double Clock = 0.0, Quiet = 0.0, HelpIn = 0.0;
	int Wrong = 0, Stood = 0;
	std::string HelpFor;
};

const char* StepName(Step S);
Step StepFromName(const std::string& Name);
const char* Name(Face F);
int Standing(const Input& In);
}  // namespace TD::Mission::News37
