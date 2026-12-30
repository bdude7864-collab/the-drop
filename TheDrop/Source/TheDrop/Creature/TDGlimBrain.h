// THE DROP - what a Glim does. Plain C++17, no Unreal headers (tested offline).
//
// Glims hunt light by sight (design doc: Glims). They see white light and never red; a white lamp draws them from
// across a cavern, so a light is noticed when it's bright enough where the Glim is (lumens over 4 pi d^2, in lux) and
// nothing solid is in the way. A Glim stalks toward what it saw, takes a moment to commit, then charges a lit person
// inside 12 m and strikes at arm's length. Douse your light and it loses you: it goes to where it last saw you,
// searches, and drifts off. A lure's flashing outshines a lamp further away and holds it until it burns out.
#pragma once

#include <cstdint>

namespace TD::Creature
{
struct Vec
{
	double X = 0.0, Y = 0.0, Z = 0.0;
};

struct GlimLight
{
	Vec Pos;
	double Lumens = 0.0;
	bool bWhite = true;      // red light is invisible to them
	bool bPlayer = false;    // the player's own lamp (a lit person to strike)
	bool bInSight = true;    // the caller's line-of-sight test from the Glim's eyes
	bool bRepels = false;    // a burning mine-rescue flare: draws them from afar, drives them off up close
	bool bLooter = false;    // a looter's head torch: a lit person too, charged and taken the same way
};

enum class GlimState : std::uint8_t
{
	Roam,      // drifting about its home ground
	Drawn,     // stalking toward a light it saw
	Hunt,      // charging a lit person
	Search,    // the light went out: where was it?
	Strike,    // got them (reported on the one tick it happens)
	Withdraw,  // had its catch: back to its ground, blind to light for a while
	Recoil     // a mine-rescue flare drove it off: it backs away for a few seconds
};

struct GlimSpec
{
	double NoticeLux = 0.01;      // a 450 lm lamp from about 60 m, in the dark
	double RoamSpeed = 0.5;       // m/s
	double StalkSpeed = 1.4;
	double ChargeSpeed = 4.0;
	double ChargeRange = 12.0;    // m: closes fast on a lit person inside this
	double StrikeRange = 1.2;
	double LungeRange = 2.0;      // m: charging and blocked (gear, a crate's edge) this close, it lunges the rest
	double WindUp = 0.9;          // s from first seeing a person to charging
	double SearchSeconds = 8.0;
	double ArriveRange = 1.0;
	double RoamRadius = 8.0;
	double RoamPause = 6.0;       // s between new places to drift to
	double WithdrawSpeed = 3.0;   // after a catch it goes off into the dark fast
	double WithdrawSeconds = 30.0;
	double RepelRange = 4.0;      // m from a burning rescue flare that drives it off
	double RecoilSeconds = 4.0;   // "drives one off for a few seconds; it never kills one" (design doc)
	double RecoilSpeed = 3.5;
	double UnfazedSeconds = 20.0; // after being driven off, the next flare doesn't drive it off again for this long
	double HurtSeconds = 20.0;    // shot: it bolts for its own ground and no light draws it for this long; it never dies
	double StuckSeconds = 1.5;    // s of pushing and getting nowhere (a wall, the person it's sniffing at) = as far as it goes
};

struct GlimMove
{
	GlimState State = GlimState::Roam;
	Vec Goal;                 // where it's heading
	double Speed = 0.0;       // m/s, 0 = holding still
	bool bStrike = false;     // true on the tick it reaches a lit person
	int Target = -1;          // index of the light it's after, or -1
};

class GlimBrain
{
public:
	GlimSpec Spec;

	void Reset(const Vec& InHome, std::uint32_t Seed = 1);
	GlimMove Tick(double Dt, const Vec& Pos, const GlimLight* Lights, int NumLights);
	// A bullet found it: it bolts (the pistol never kills one).
	void Hurt();
	GlimState GetState() const { return State; }
	// How bright a light looks from Pos (lux), or 0 if it can't be seen at all.
	double Seen(const Vec& Pos, const GlimLight& L) const;

private:
	GlimMove Think(double Dt, const Vec& Pos, const GlimLight* Lights, int NumLights);
	Vec NextRoamGoal();
	bool Stuck() const { return Still >= Spec.StuckSeconds; }

	GlimState State = GlimState::Roam;
	Vec Home;
	Vec LastSeen;
	Vec RoamGoal;
	double Timer = 0.0;
	double Watching = 0.0;    // s it has seen the person it's after
	int PreyKind = 0;         // who that is: 0 nobody, 1 the player, 2 a looter
	Vec LastPos;
	double LastSpeed = 0.0;
	double Still = 0.0;       // s it has been trying to move and not moving
	bool bAtSpot = false;     // searching: it has got as close to the last-seen spot as it can
	Vec AwayFrom;             // recoiling: where it's backing off to
	double Unfazed = 0.0;     // s left before a flare can drive it off again
	std::uint32_t Rng = 1;
};

double Distance(const Vec& A, const Vec& B);
const char* GlimStateName(GlimState S);
} // namespace TD::Creature
