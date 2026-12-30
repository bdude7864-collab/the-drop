// THE DROP - where the radio reaches (plain C++, no engine types; tests: unreal/RopeTests/test_radio.cpp).
//
// Moss talks from the base at the surface. Straight down a shaft the radio carries a few dozen metres, then the
// rock eats it: clear to DirectDepth below the base, fading out over FadeDepth more ("learn where the radio dies",
// mission 1.5). A relay you place re-sends whatever reaches it, as far as RelayRange, if it can see you (line of
// sight is the caller's test) and has signal itself, so a chain of relays carries Moss down the hole. Strength is
// 0 (nothing gets through) to 1 (clear).
#pragma once

namespace TD::Radio
{
struct Point
{
	double X = 0.0, Y = 0.0, Z = 0.0;   // metres, Z up
};

struct Spec
{
	double DirectDepth = 35.0;   // m below the base that's clear
	double FadeDepth = 15.0;     // m more over which it fades to nothing
	double RelayRange = 60.0;    // m a relay carries, line of sight
	double RelayFade = 15.0;     // m at the edge of that over which it fades
};

struct Relay
{
	Point Where;
	bool bSeesListener = true;   // line of sight from the relay to the listener
};

// How strong the base is at a point by depth alone.
double FromBase(const Spec& S, const Point& Base, const Point& At);

// The strength at the listener: the base directly, or through the best chain of relays (each relay is fed by the base
// or by another relay it can reach). RelaySees[i][j]: relay i can see relay j (the caller's line-of-sight tests);
// may be null, then relays within range see each other.
double Strength(const Spec& S, const Point& Base, const Point& Listener, const Relay* Relays, int NumRelays,
	const bool* RelaySees = nullptr);
}
