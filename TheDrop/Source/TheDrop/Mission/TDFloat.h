// THE DROP - how much water runs in a channel: a net float, a stopwatch, two posts and a staff with centimetres on it. No engine types: tested in RopeTests/test_float.cpp.
//
// The water in a channel goes as fast as its fall and its walls let it (Manning), fastest at the top and in the middle, slowly along the walls. Whoever times a float times the top; the whole of
// the water goes at about eighty-five per cent of that. Speed times width times depth is the flow.
#pragma once

#include <vector>

namespace TD::Water
{
constexpr double Off = 0.85;             // the whole of the water as a share of its top
constexpr double Between = 10.0;         // m from post to post

struct Channel
{
	double Wide = 0.90;                  // m
	double Falls = 0.0014;               // m in a metre
	double Rough = 0.015;                // concrete that has stood in water for years
};

double Whole(const Channel& C, double Deep);               // m/s: all of the water, on the average
double Top(const Channel& C, double Deep);                 // m/s: what a float does in the middle
double TopAt(const Channel& C, double Deep, double Side);  // the same at Side: 0 in the middle, 1 and -1 at the walls
double Flow(const Channel& C, double Deep);                // litres a second
double DeepFor(const Channel& C, double Litres);           // m
double FlowFrom(const Channel& C, double Seconds, double Deep);      // what a time from post to post and a staff say, with the fifteen per cent off

// One float on its way.
class Float
{
public:
	void Drop(double InAlong, double InSide, unsigned Seed);         // m from the first post (before it: less than nought); -1 to 1
	void Tick(double Dt, const Channel& C, double Deep);
	double GetAlong() const { return Along; }
	double GetSide() const { return Side; }
	double GetTurn() const { return Turn; }                          // rad: it turns slowly
	bool Hangs() const { return Hung > 0.0; }
	bool HasHung() const { return bHung; }                           // since it was dropped: this time is worth nothing

private:
	double Next();                       // 0 to 1

	double Along = 0.0, Side = 0.0, Turn = 0.0, Drift = 0.0, NewDrift = 0.0, Hung = 0.0;
	unsigned State = 1u;
	bool bHung = false;
};

// The three times.
class Times
{
public:
	void Add(double Seconds, bool bHasHung);
	int GetGood() const { return static_cast<int>(Good.size()); }
	double GetLast() const { return Last; }
	bool WasLastGood() const { return bLastGood; }
	bool HasOdd() const { return bOdd; }               // the last three did not agree, and the odd one is out
	bool IsDone() const { return Good.size() >= 3; }
	double Mean() const;
	void Clear();

private:
	std::vector<double> Good;
	double Last = 0.0;
	bool bLastGood = false, bOdd = false;
};

enum class Verdict { Good, Late, Guess };
Verdict Judge(double His, double True);        // within three per cent, within twelve, or not

// A lake that is pumped, and what runs into it whatever they do.
struct Lake
{
	double Area = 20000.0;               // m2
	double RunsIn = 32.0;                // litres a second
	double Left = 9.1;                   // m that it may still fall before the roof has nothing under it
};
double FallsAWeek(const Lake& L, double Pumped);           // m
double WeeksLeft(const Lake& L, double Pumped);            // -1: for ever
}  // namespace TD::Water
