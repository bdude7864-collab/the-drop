// THE DROP - planning an expedition at the map table of the Rim Base, as plain logic (no engine types), so it can be tested.
// When, with whom, with what, and on how much rope. The table shows all of it and forbids nothing until somebody wants to go: then whoever knows better says what is
// wrong, one thing at a time. What was decided goes down with them and is kept in the save.
#pragma once

#include <array>
#include <string>
#include <vector>

namespace TD::Mission::Plan
{
// Rain by the hour from now on, and how long it takes to arrive below.
struct Forecast
{
	std::vector<double> Rain;      // mm in each hour; before the first and after the last there is none
	int Lag = 6;                   // h

	double Above(int Hour) const;
	// What runs down there in that hour: the rain of some hours ago, spread over three of them.
	double Below(int Hour) const;
};

struct Window
{
	std::string Name;              // "Tomorrow, 06 to 14"
	int From = 0;                  // hours from now
	int To = 0;
};

enum class Carrier { Stays, Eli, Priya, Moss };

struct Thing
{
	std::string Id;
	std::string Name;
	double Kg = 0.0;
	bool bMust = false;            // without it nobody goes
	bool bHers = false;            // Priya gives it to nobody
};

struct Rope
{
	std::string Id;
	std::string Name;
	double Metres = 0.0;
	double Kg = 0.0;
	bool bChecked = false;         // run through the hands
	bool bFlaw = false;            // there is a flat, stiff place in it, FlawAt metres from one end
	double FlawAt = 0.0;
};

struct Pitch
{
	std::string Name;              // "The rim to the ledge"
	double Metres = 0.0;
};

struct Tables
{
	Forecast Sky;
	std::vector<Window> Windows;
	std::vector<Thing> Things;
	std::vector<Rope> Ropes;
	std::vector<Pitch> Pitches;
	double MostEli = 18.0, MostPriya = 12.0, MostMoss = 14.0;      // kg
	double Edge = 2.0;             // m of rope that go over the edge and round the anchor
	double Knot = 1.5;             // m for the knot at its foot and the hand's breadth under it
	double Rebelay = 1.0;          // m for every anchor that it is tied in at on the way
	double Rescue = 95.0;          // m: a rope as long as this stays on the rim, for whoever has to come after them
	double Dry = 1.0;              // mm: more than this arriving below is a wet pitch
};

struct Choice
{
	int Window = -1;
	bool bMoss = false;            // he comes along; then Joyce has the radio
	std::vector<Carrier> Has;      // for every thing, who carries it
	std::vector<int> RopeFor;      // for every pitch, which rope; the same one for neighbours: it runs on over the anchor between them
	std::vector<Carrier> RopeWith; // for every rope, who carries it. The one that begins at the rim nobody has to carry
};

enum class Fault
{
	NoWindow,
	Wet,            // Index: the hour, By: mm
	NoRope,         // Index: the pitch
	Split,          // Index: the pitch; its rope is already hanging somewhere else and cannot be in two places
	Unchecked,      // Index: the rope
	Flawed,         // Index: the rope
	Short,          // Index: the pitch at which it ends, By: metres
	Rescue,         // no long rope is left on the rim
	Forgotten,      // Index: the thing
	NotHers,        // Index: the thing; she carries it herself
	LeftBehind,     // Index: the rope that hangs below and that nobody carries there
	Heavy,          // Index: 1 Eli, 2 Priya, 3 Moss, By: kg
	NobodyThere     // Index: the thing or the rope (from 100 on) given to Moss, who stays up
};

struct Problem
{
	Fault What = Fault::NoWindow;
	int Index = 0;
	double By = 0.0;
};

// The expedition of 2.1: down to the street that dropped whole.
Tables FirstExpedition();
// An empty sheet for these tables.
Choice Blank(const Tables& T);

double Load(const Tables& T, const Choice& C, Carrier Who);
double Needs(const Tables& T, int First, int Last);      // m of one rope from the top of pitch First to the foot of pitch Last
// Everything that is wrong with it, the gravest first; empty: they can go.
std::vector<Problem> Check(const Tables& T, const Choice& C);
// The flawed rope cut in two at the bad place; false if it has none. The longer piece keeps its place in the list, the stub comes at its end.
bool Cut(Tables& T, int Rope);

// One line of text for the save, and back again; a line that does not fit these tables gives an empty sheet.
std::string Write(const Choice& C);
Choice Read(const Tables& T, const std::string& Line);
// The tables that a line of 2.1 was written for: the first expedition's, with the bad rope cut in two if he did that before he planned.
Tables AsWritten(const std::string& Line);
}  // namespace TD::Mission::Plan
