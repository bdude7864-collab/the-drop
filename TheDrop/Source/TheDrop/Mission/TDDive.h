// THE DROP - what two people need to swim through a flooded passage on rebreathers and to come out again alive if everything goes wrong at the far end. Mission 4.1 plans with it,
// 4.2 dives with it. No engine in here: unreal/RopeTests/test_dive.cpp.
#pragma once

#include <string>
#include <vector>

namespace TD { namespace Dive {

struct Passage
{
	double LengthM = 240.0;
	double DepthM = 14.0;            // the deepest part; one reckons as if all of it were as deep
	double StayMin = 90.0;           // what they do on the other side costs scrubber only if they keep it on: they take it off there
};

enum class Item { Small, Large, Oxygen, Scrubber, Reel, Lamp, Mask, Count };     // bailout cylinders of 7 and 12 litres, a can of lime, a hundred metres of line

const char* Name(Item I);
double Kg(Item I);

struct Plan
{
	int Has[static_cast<int>(Item::Count)] = {};
	int& operator[](Item I) { return Has[static_cast<int>(I)]; }
	int operator[](Item I) const { return Has[static_cast<int>(I)]; }
	double Weighs() const;
};

constexpr double SwimMpm = 12.0;         // metres a minute along a line one can see
constexpr double BlindMpm = 7.0;         // and along one that one can only feel
constexpr double Calm = 20.0, Afraid = 40.0;      // litres a minute at the surface, out of an open cylinder
constexpr double SmallL = 7.0 * 220.0, LargeL = 12.0 * 220.0, OxygenL = 2.0 * 200.0;
constexpr double ScrubberMin = 130.0;    // in water of six degrees
constexpr double LineM = 100.0;

double Bar(double DepthM);
double Minutes(const Passage& P, bool bBlind);
double BailoutL(const Passage& P);       // one of them, afraid, without sight, from the far end
double LimeMin(const Passage& P);        // one of them, there and back, and a third more
double OxygenNeedL(const Passage& P);
double LineNeedM(const Passage& P);      // it is tied off, it goes round corners

struct Verdict
{
	bool bOk = false;
	std::string Lacks;                   // the row of the radio table for what kills them first; empty if nothing does
	double Out = 0.0;                    // how many metres from the far end they get with what they have, if it goes wrong there
};
Verdict Judge(const Passage& P, const Plan& Has);

// What it takes at the least, for two.
Plan Least(const Passage& P);

// "2-2-2-2-3-6-3" for the save, in the order of Item, and back; a line that is none leaves the plan as it is.
std::string Write(const Plan& P);
bool Read(const std::string& Line, Plan& Out);

} }
