// THE DROP - somebody who goes over a river on a pulley: how he rolls, how he pulls himself along, and what the line and the water say to it. Plain C++17 (tested offline).
#pragma once

#include "TDLineAcross.h"

namespace TD::Rope
{
struct Crosser
{
	double Load = 1.05;          // kN, with everything that hangs on him
	double Hand = 0.42;          // kN, hand over hand, when they are warm
	double HandSpeed = 0.95;     // m/s: faster than that his hands do not follow
	double Glove = 1.5;          // m/s: faster than that he does not let it run
	double Drag = 0.022;         // of the pulley, by what it carries
	double Reach = 1.35;         // m from the rope down to his boots, legs drawn up
	double NearHigh = 3.3;       // m that the near anchor lies over the water
	double River = 2.5;          // m/s
	double Holds = 2.3;          // kN that the weaker anchor bears
	double From = 1.15;          // m from the near anchor at which he clips on, and as far from the other one he can step off
};

enum class CrossState { On, Over, Back, Broken };

class Crossing
{
public:
	void Begin(const LineAcross& InLine, const Crosser& InWho, bool bFromFar = false);
	// Pull: -1 back, 0 nothing, 1 on. Warm: 1, or less when his fingers are stiff.
	CrossState Tick(double Dt, double Pull, bool bBrake, double Warm = 1.0);

	double GetAlong() const { return X; }          // m from the near anchor
	double GetSpeed() const { return V; }
	double GetClear() const { return Clear; }      // m between his boots and the water; below 0: they are in it
	double GetShare() const { return Share; }      // of what the weaker anchor bears; it goes at 1
	const Hang& GetHang() const { return H; }
	CrossState GetState() const { return State; }

private:
	void Settle();

	LineAcross Line;
	Crosser Who;
	Hang H;
	double X = 0.0, V = 0.0, Clear = 1.0, Share = 0.0;
	CrossState State = CrossState::On;
};
}  // namespace TD::Rope
