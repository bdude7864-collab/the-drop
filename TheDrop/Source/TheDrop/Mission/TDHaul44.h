// THE DROP - the way back through the sump when the river has begun to rise: the water comes towards them now, in gulps. He does not swim, he pulls himself along the string, hand over hand, and
// holds on with both when it comes. Mission 4.4; no engine in here: unreal/RopeTests/test_haul44.cpp. Metres of string that are still to go, seconds.
#pragma once

#include <vector>

namespace TD { namespace Haul44 {

// The river: a steady push that grows, and gulps that announce themselves: the string begins to hum a second before.
class River
{
public:
	explicit River(unsigned Seed = 44u);

	void Tick(double Dt, double Rising);                  // Rising 0 to 1: how far into it they are
	double Push() const { return Now; }                   // m/s against him
	double Hums() const;                                  // 0 to 1: it is about to come
	bool Comes() const { return In <= 0.0; }              // it is there
	double Left() const { return In > 0.0 ? 0.0 : Lasts + In; }

	static constexpr double Warns = 1.15;                 // s

private:
	double Next(double From, double To);
	double Now = 0.0, In = 6.0, Lasts = 2.4, Base = 0.0;
	unsigned S;
};

struct Hands
{
	bool bPull = false;                                   // now, once
	bool bHold = false;                                   // both of them, for as long as it is pressed
};

enum class Did { Nothing, Pulled, Burnt, Swept, Caught };     // a hand further; the string runs through his glove; off it with one hand; and he has it again

class Hauler
{
public:
	void Put(double InLeft, double InLast);               // where he is, and the last place where it is tied off behind him
	Did Tick(double Dt, const Hands& H, const River& R, double Tie);      // Tie: the next place behind him where it would stop him

	double Left() const { return At; }                    // m
	double Reaches() const;                               // 0 to 1 and back: he works
	double Pulling() const { return Phase; }              // 0 to 1: how far the hand that goes ahead has got; 1: both are on it
	bool IsLeftAhead() const { return bLeft; }
	bool Holds() const { return bHeld; }
	double Tired() const { return Arms; }                 // 0 to 1
	double Slides() const { return Sliding; }             // m/s that he goes back just now
	int Pulls() const { return Count; }

	static constexpr double OnePull = 0.62, PullTakes = 0.78;                 // m, s
	static constexpr double Bears = 0.34;                                     // m/s that one hand holds against

private:
	double At = 0.0, Behind = 0.0, Phase = 1.0, Arms = 0.0, Sliding = 0.0;
	bool bLeft = true, bHeld = false, bWasSwept = false;
	int Count = 0;
};

} }
