// THE DROP - how frightened somebody is, 0 to 1. Plain C++17, no Unreal headers (tested offline: unreal/RopeTests/test_fear.cpp).
//
// A Glim frightens most: the nearer the more, and more again when you see it, when it stalks and when it comes running. What is
// behind somebody they do not see: they hear it first, look round, and then they do. A shot, a groaning building or a window that
// breaks frighten for some seconds. Fear is there at once and takes its time to go, and when something comes out of nothing people
// start.
#pragma once

namespace TD::Cast
{
struct FearSpec
{
	double SeenMetres = 30.0;           // a Glim in sight frightens from this far on ...
	double NearMetres = 5.0;            // ... and at this distance there is nothing else
	double HeardMetres = 14.0;          // out of sight it is only something that moves in the dark
	double HeardMost = 0.42;
	double RunsHeard = 1.6;             // its claws when it runs carry this many times as far, and frighten as much more
	double SideDegrees = 100.0;         // what is further round than this they do not see ...
	double RoundSeconds = 0.9;          // ... until they have heard it for this long and look round; half of it when it runs
	double FeltMetres = 1.8;            // and this close nobody has to look
	double ChargeLeast = 0.85;          // it runs at somebody, and you can see it
	double ShotMetres = 45.0;
	double ShotMost = 0.80;
	double LoudSeconds = 8.0;           // nine tenths of what a shot or a crash does are gone after this long
	double RiseSeconds = 0.30;          // nine tenths of a fright are there after this long ...
	double CalmSeconds = 12.0;          // ... and nine tenths of it have gone again after this long
	double StartleAt = 0.28;            // people start when there is suddenly this much more to be afraid of than they feel
	double StartleAgainSeconds = 5.0;   // but not every other moment
};

struct FearInput
{
	double GlimMetres = -1.0;           // to the nearest one; below 0: there is none
	bool bGlimInSight = false;          // nothing solid is between it and their eyes
	double GlimDegrees = 0.0;           // how far off the way they face it is
	double GlimHeardSeconds = 0.0;      // for how long they have heard it (HearsGlim)
	bool bGlimHunts = false;            // it has seen a light and stalks or searches
	bool bGlimCharges = false;          // it runs at somebody
	double ShotMetres = -1.0;           // below 0: nobody has fired
	double ShotSecondsAgo = 0.0;
	double Loud = 0.0;                  // a rumble, a groan, a crash: how strong it was where this person stands
	double LoudSecondsAgo = 0.0;
};

// Whether they hear the Glim, and whether they see it.
bool HearsGlim(const FearInput& In, const FearSpec& Spec = FearSpec());
bool SeesGlim(const FearInput& In, const FearSpec& Spec = FearSpec());

// How much there is to be afraid of right now, whoever stands there.
double FearOf(const FearInput& In, const FearSpec& Spec = FearSpec());

class Fear
{
public:
	FearSpec Spec;

	// Threat: what FearOf says.
	void Tick(double Dt, double Threat);
	double Get() const { return Level; }
	// Keeps somebody at a level, for a look at them.
	void Hold(double At);
	// How hard somebody starts, once each time: 0 if they do not.
	double TakeStartle();
	void Startle(double Strength) { Started = Strength; }

private:
	double Level = 0.0;
	double Started = 0.0;
	double Since = 1e6;                 // seconds since they last started
};
} // namespace TD::Cast
