// THE DROP - six hundred and fifty metres of rope that hang there already: how long two people need for them with what they have in the bag, what the black cards between the three places say, and how
// one gets on in a street that is a canal. Mission 4.5; no engine in here: unreal/RopeTests/test_wayup.cpp. Minutes, metres, kilos.
#pragma once

#include <string>

namespace TD { namespace WayUp {

// What he has taken along from Camp 5 (4.4).
struct Bag
{
	bool bCore = false, bDrill = false, bSleeping = false, bFood = false, bStove = false, bAid = false, bBatteries = false, bRope = false, bSlate = false;
	double Kg() const;
};
// "Core", "Drill" and so on, as 4.4 remembers them; false for a name that there is not.
bool Takes(Bag& Into, const std::string& Name);

enum class Leg { ToFloor = 0, Pitch, ToStreet, ToRope, Rope, Count };
enum class Bolt { New, Sling, Risk };                                      // what he does about the one that turns

class Clock
{
public:
	explicit Clock(const Bag& Has) : Pack(Has) {}

	void Goes(Leg L);                                                     // and has got there
	void Mends(Bolt How);
	void Stops();                                                         // the short stop before the street
	void Hurt();                                                          // the stone on her hand
	void Waits(double Minutes) { Now += Minutes; }

	double Minutes() const { return Now; }                                // since they set out
	double Depth() const { return Deep; }                                 // m, below the street
	std::string Time() const;                                             // "02:15"; they set out at 01:40
	std::string Card() const;                                             // "426 M\n02:15"
	bool HasTea() const { return Pack.bStove; }
	const Bag& Has() const { return Pack; }

	static constexpr double Starts = 100.0;                               // 01:40
	static constexpr double PerKg = 5.0;                                  // over all of it

private:
	Bag Pack;
	double Now = 0.0, Deep = 650.0, Fresh = 1.0;                          // Fresh: below 1 they are quicker than they would have been
};

// ---- water in a street
double Pace(double Deep);                                                 // 0 to 1: of his walking speed, with the water so high on him, m
class Wader
{
public:
	// Deep: on him; Flow: m/s along the street; what it does to him: m/s that it pushes him
	double Tick(double Dt, double Deep, double Flow, bool bHolds);
	bool IsOff() const { return Lost > 0.9; }                             // it has him
	void Back() { Lost = 0.0; }
	double Danger() const { return Lost < 1.0 ? Lost : 1.0; }

	static constexpr double Carries = 1.08;                               // m: to his chest

private:
	double Lost = 0.0;
};
// How high it stands in the street, m over the boards, so many seconds after they have come into it. It does not rise for ever: whoever is slow gets there too.
double Street(double Seconds);
// m/s down the street: by the houses, and out where the boards go down; Surge, 0 to 1: one of its gulps
double Current(bool bByTheHouses, double Surge);

} }
