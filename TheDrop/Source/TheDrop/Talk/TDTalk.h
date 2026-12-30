// The Drop: how a conversation runs. Plain C++ (no engine types), so it is tested offline in RopeTests/test_talk.cpp.
//
// A conversation is a handful of lines that point at each other (the line table, Talk/TDTalkComponent). Someone says
// a line and it moves on by itself when it has been heard; a line with choices waits for you to pick one, Eli says
// what you picked, and it goes where that choice leads. Any line can carry an outcome (he lets you past, say), which
// is told once when the line comes up. Conversations are optional: walk off, and it stops.
#pragma once

#include <cstdint>

namespace TD::Talk
{
constexpr int MaxChoices = 3;

struct Line
{
	double Seconds = 2.0;                 // how long it's heard (the recording's length, or a reading time)
	int Next = -1;                        // the line after this one; -1: the conversation ends here
	int NumChoices = 0;                   // > 0: it waits for you instead
	int ChoiceNext[MaxChoices] = {-1, -1, -1};
	double ChoiceSeconds[MaxChoices] = {1.5, 1.5, 1.5};   // how long Eli takes to say each
	bool bOutcome = false;                // carries an outcome: told once, when the line comes up
};

enum class Phase : std::uint8_t
{
	Idle,     // nobody's talking
	Line,     // a line is being said
	Choosing, // the line has been said: your turn (the choices are up from the start, and you may cut in)
	Reply     // Eli is saying what you picked
};

enum class Event : std::uint8_t
{
	None,
	NewLine,   // Current() changed: show it (and its outcome, if it has one)
	Replying,  // you picked Picked(): show Eli's line
	Ended
};

// How long to leave a line of this many characters up when there's no recording, s.
double ReadingSeconds(int Characters);

class Runner
{
public:
	// The lines must outlive the conversation. False (and nothing starts) if First isn't one of them.
	bool Start(const Line* InLines, int InNum, int First);
	Event Tick(double Dt);
	// Pick a choice (0-based). True if this line has that choice; Eli then says it.
	bool Choose(int Index);
	// Hear the rest later: move on now. Only a line without choices (those wait for you), and a reply.
	bool Skip();
	// Walked off, or he ran: it just stops. The next Tick reports Ended.
	void Stop();

	bool IsTalking() const { return State != Phase::Idle; }
	Phase GetPhase() const { return State; }
	int Current() const { return At; }
	int Picked() const { return Pick; }
	bool HasOutcome() const { return At >= 0 && Lines[At].bOutcome; }

private:
	bool Go(int To);

	const Line* Lines = nullptr;
	int Num = 0;
	int At = -1;
	int Pick = -1;
	Phase State = Phase::Idle;
	double Left = 0.0;
	Event Pending = Event::None;   // told on the next Tick (Start, Choose and Skip happen between ticks)
	int Steps = 0;                 // lines since Start: a table that points round in a ring is stopped
};
} // namespace TD::Talk
