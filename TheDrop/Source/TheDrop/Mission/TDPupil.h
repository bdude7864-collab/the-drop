// THE DROP - somebody on a rope who has never done it, and whoever stands below and holds it for him; his hands when he changes over, and whether one sees what is wrong; and a small light that
// climbs after white lamps. Mission 5.1; plain logic without the engine, so it can be tested: unreal/RopeTests/test_pupil.cpp.
#pragma once

#include <vector>

namespace TD::Pupil
{
// ------------------------------------------------------------------ the way down
constexpr double Wall = 57.0;            // m from the lip to the shelf
constexpr double TryAt = 54.0;           // m above the shelf: here he wants to be stopped once, to know that it works
constexpr double SeesAt = 18.0;          // here he sees what is under him
constexpr double Goes = 0.9;             // m/s
constexpr double NoWayBack = 2.2;        // m/s: from here on he cannot stop it himself
constexpr double HardAt = 3.5;           // m/s on the shelf: he sits down
constexpr double AgainFrom = 20.0;       // m above the shelf, after that

enum class Does
{
	Waits,       // at the lip
	Tries,       // hangs three metres under it and waits to be stopped
	Comes,
	Runs,        // it gets away from him
	Held,        // the rope is tight
	Frozen,
	Stands,      // on the shelf
	Sat          // on the shelf, and too fast
};

// What the one below does in this moment.
struct Hold
{
	bool bTight = false;            // he pulls at the rope
	bool bBeside = false;           // his lamp lies on the rock beside him
	bool bInFace = false;           // or in his face
	bool bWord = false;             // he has just said something to him
};

class Belay
{
public:
	explicit Belay(unsigned Seed = 1);
	void Begin();                                   // he leans back over the lip
	void Again();                                   // once more, from twenty metres
	void SkipTo(double Above);                      // as if he had got that far without trouble
	void Tick(double Dt, const Hold& H);

	Does GetDoes() const { return Now; }
	double GetAbove() const { return Above; }       // m above the shelf
	double GetSpeed() const { return Speed; }       // m/s, down
	double GetHum() const;                          // 0 to 1: what the hands feel of him
	double GetNerve() const { return Nerve; }       // 0 to 1
	int GetRuns() const { return Runs; }            // how often it has got away from him
	int GetSat() const { return Sat; }
	bool HasTried() const { return bTried; }
	bool HasSeen() const { return bSeen; }          // he has frozen once
	bool IsOut() const { return Speed > NoWayBack; }

private:
	void Feels(double Dt, const Hold& H);

	Does Now = Does::Waits;
	double Above = Wall, Speed = 0.0, Nerve = 0.7;
	double RunAt[2] = {44.0, 31.0};                 // m above the shelf
	double In = 0.0, Slack = 0.0, WordIn = 0.0, Tight = 0.0, Clock = 0.0;
	int Runs = 0, Sat = 0;
	bool bTried = false, bSeen = false, bNeeded = false;
};

// ------------------------------------------------------------------ from the descender to the ascenders: six moves, and what can be wrong with them
enum class Move
{
	Tail,        // the cowstail into the bolt
	Off,         // the descender off
	Chest,       // the chest ascender on, its gate shut
	Hand,        // the hand ascender above it
	Safety,      // the safety to the hand ascender
	TailOut      // the cowstail out
};

enum class Slip
{
	None,
	OffFirst,    // the descender off before anything holds him
	Open,        // the chest ascender's gate stays open
	Under,       // the hand ascender under the other one
	OutFirst     // the cowstail out before the safety is on
};

struct Act
{
	Move What = Move::Tail;
	Slip Wrong = Slip::None;
};

enum class News
{
	None,
	Begins,      // he says a move and starts with it
	Done,
	Caught,      // stop, and rightly
	Missed,      // it was wrong, and nobody said anything
	ForNothing,  // stop, and there was nothing
	Yours,       // "You do it, then."
	Through
};

constexpr double MoveFor = 3.4;          // s that a move takes, and so long there is to say stop
constexpr double Between = 1.8;          // s until the next one
constexpr double Sorts = 7.5;            // s that he needs to understand what was wrong, and to say so

class Watch
{
public:
	explicit Watch(unsigned Seed = 1);
	News Tick(double Dt);
	News Stop();                                    // the player says it
	void Done();                                    // the player has done the rest himself

	Act GetAct() const { return At < static_cast<int>(Way.size()) ? Way[static_cast<unsigned>(At)] : Act(); }
	int GetAt() const { return At; }
	double GetShare() const { return bMoves ? In / MoveFor : 0.0; }
	bool IsMoving() const { return bMoves; }
	bool IsThrough() const { return bThrough; }
	bool IsYours() const { return bYours; }
	int GetCaught() const { return Caught; }
	int GetMissed() const { return Missed; }
	int GetForNothing() const { return ForNothing; }

private:
	void PutsRight();

	std::vector<Act> Way;
	int At = 0, Caught = 0, Missed = 0, ForNothing = 0;
	double In = 0.0, Wait = Between;
	bool bMoves = false, bThrough = false, bYours = false;
};

// ------------------------------------------------------------------ what climbs after them
constexpr double FirstSeen = 38.0;       // m under him
constexpr double Close = 6.0;            // here his nerve goes
constexpr double Touch = 1.5;            // and here it goes black
constexpr double ItClimbs = 1.15;        // m/s, as long as it sees white

class Climber
{
public:
	void Begin(double InBelow = FirstSeen);
	void Tick(double Dt, bool bWhite, double Gained);       // Gained: m that he has climbed in this time

	double GetBelow() const { return Below; }
	double GetBlind() const { return Blind; }       // s that it has seen nothing white
	bool IsThere() const { return bThere; }
	bool IsClimbing() const { return bThere && Sees > 0.6; }
	bool IsClose() const { return bThere && Below < Close; }
	bool HasTouched() const { return bThere && Below <= Touch; }
	bool IsLost() const { return bThere && Blind > 25.0; }

private:
	double Below = FirstSeen, Blind = 0.0, Sees = 0.0;
	bool bThere = false;
};

const char* MoveName(Move M);
const char* SlipName(Slip S);
}  // namespace TD::Pupil