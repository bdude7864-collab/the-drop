// THE DROP - what can be said on television, as plain logic (no engine types), so it can be tested. Three sentences, and under each of them two things that do not come from the same hand: what
// only they themselves say is not worth much, and what nobody can read is worth nothing.
#pragma once

#include "TDEvidence.h"

#include <array>
#include <string>
#include <vector>

namespace TD::Story
{
// Whose hand a thing comes from.
enum class Hand
{
	Dead,          // the mine's own papers, and what its men scratched into wood
	Lena,
	Carrick,       // measured, screwed in or written by the firm itself
	City,
	Rock,
	Us             // filmed, cut off or copied out by the people who sit at this table
};

enum class Sentence
{
	Drains,        // somebody lets the lake under the town run out
	Knew,          // they knew it before the street went
	Hides,         // and they would rather nobody looked
	Count
};

enum class Thing
{
	Notebook,      // the third page of the yellow book (2.8)
	Slate,         // seven days of a ditch, three times each (3.3)
	Gauge,         // the grey box on the orange wire: a number that goes down (3.2)
	Bolt,          // CARRICK DEV. SB-07, sixty metres down, put there before the street went (1.8)
	Core,          // eleven hundred years, and then a line every four hundred hours (3.5)
	Paper,         // the permit withdrawn (2.8)
	Rope,          // the end of it is clean: a knife (2.8)
	Film,          // twelve seconds of a room that does not exist (3.4)
	Report,        // the inspector's page and what was pressed through on to it (2.4)
	Names,         // nineteen, in the rail of a chapel (2.4)
	Count
};

enum class Verdict
{
	Stands,
	Twice,         // the same thing two times, or it is needed under another sentence already
	Missing,       // they have not got it
	SaysNothing,   // it has to do with something else
	Unreadable,
	SameHand,
	OnlyUs         // nobody outside this table says so
};

constexpr int Things = static_cast<int>(Thing::Count), Sentences = static_cast<int>(Sentence::Count);

struct Pair
{
	Thing A = Thing::Count, B = Thing::Count;
	bool IsWhole() const { return A != Thing::Count && B != Thing::Count; }
};

class Table
{
public:
	Table();
	void Have(Thing T, bool bHas) { bThere[static_cast<int>(T)] = bHas; }
	bool Has(Thing T) const { return bThere[static_cast<int>(T)]; }
	// What they brought back from 2.4: a page that was only copied by hand is one of their own, and without its pictures there is no report.
	void Bring(const TD::Mission::Evidence::Set& From);
	void SetReadable(Thing T, bool bCan) { bReadable[static_cast<int>(T)] = bCan; }

	Hand From(Thing T) const { return Whose[static_cast<int>(T)]; }
	static bool SaysIt(Thing T, Sentence S);
	Verdict Judge(Sentence S, Thing A, Thing B) const;           // as if it were laid there
	Verdict Lay(Sentence S, Thing A, Thing B);                   // stays there if it stands
	void Clear(Sentence S) { Laid[static_cast<int>(S)] = Pair(); }
	Pair Get(Sentence S) const { return Laid[static_cast<int>(S)]; }
	int Standing() const;
	bool IsUsed(Thing T) const;
	bool CanStillStand(Sentence S) const;                        // with what is not used yet
	int Doubts() const { return Wrong; }                         // how often she had to say no
	std::string Write() const;                                   // what lies there, for the next place: "core+gauge|bolt+report|paper+rope"
	bool Read(const std::string& Line);                          // false, and nothing is changed, if it is no such line

private:
	std::array<bool, Things> bThere{};
	std::array<bool, Things> bReadable{};
	std::array<Hand, Things> Whose{};
	std::array<Pair, Sentences> Laid{};
	int Wrong = 0;
};

// How well lines in stone can be seen from a sofa, 0 to 1, when the light falls on them at this angle: from the front there is no shadow in them, too flat and there is no light left.
double Rake(double Degrees);
constexpr double RakeGood = 0.6;

// How many people stand at Mr Okafor's stall so many seconds after the first one has stopped.
int Crowd(double Seconds);

const char* Name(Thing T);
const char* Name(Sentence S);
}  // namespace TD::Story
