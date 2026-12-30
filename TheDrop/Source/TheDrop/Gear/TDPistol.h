// THE DROP - the pistol (plain C++, no engine types; tests: unreal/RopeTests/test_pistol.cpp).
//
// A 9 mm service pistol, found, with never enough rounds. It is for Glims and it never kills one: a hit sends it
// bolting for its own ground (TD::Creature::GlimBrain::Hurt). Every shot is a flash of white light that every Glim in
// sight of it comes to, so shooting is the last resort. Aim wanders: more with each shot until the muzzle settles,
// more when winded, and more in the dark when you can't see the sights (the workbench's glow sights fix that; its
// grip steadies the rest).
#pragma once

namespace TD::Gear
{
struct PistolSpec
{
	int MagazineSize = 10;
	double DrawSeconds = 0.6;
	double FireInterval = 0.3;       // s between shots: as fast as a careful hand
	double ReloadSeconds = 3.1;       // Gear/TDPistolMoves.h TimesOf: longer with rounds still in the gun
	double SwayDegrees = 1.6;        // how far the muzzle wanders while you aim (half angle)
	double KickDegrees = 2.2;        // added by each shot ...
	double SettlePerSecond = 5.0;    // ... and settling at this rate
	double DarkSway = 2.0;           // times the sway with no white light to see the sights by
	double WindedSway = 2.0;         // times the sway when winded
	bool bGlowSights = false;        // sights you can find in the dark: no DarkSway
	double FlashLumens = 9000.0;     // a 9 mm muzzle flash
	double FlashSeconds = 0.25;      // how long a Glim's eyes keep it
	double RangeMetres = 60.0;
};

enum class PistolState
{
	Holstered,
	Drawing,
	Ready,
	Reloading
};

enum class FireResult
{
	Fired,
	Empty,       // drawn, nothing in the magazine: a dry click
	NotReady,    // holstered, drawing or reloading
	TooSoon      // the last shot hasn't cycled
};

class Pistol
{
public:
	PistolSpec Spec;

	void Draw();
	void Holster();                    // also drops a reload half done: nothing is lost
	FireResult Fire();
	// Starts a reload if there's room in the magazine and rounds to put in it; returns how many it will take.
	int StartReload(int SpareRounds);
	// Advances time; returns the rounds that went into the magazine this tick (take them from the pack now).
	int Tick(double Dt);
	void SetMagazine(int Rounds);

	PistolState GetState() const { return State; }
	bool IsDrawn() const { return State != PistolState::Holstered; }
	int InMagazine() const { return Magazine; }
	double ReloadProgress() const;     // 0..1 while reloading, else 0
	double DrawProgress() const;       // 0..1 while it is being drawn, 1 once it is out, 0 in the holster
	// How far off the aim a shot may go right now, degrees (half angle of the cone).
	double Spread(bool bCanSeeSights, bool bWinded) const;

private:
	PistolState State = PistolState::Holstered;
	int Magazine = 0;
	int Pending = 0;        // rounds the reload under way will put in
	double Timer = 0.0;     // s left of the draw or the reload
	double Cycle = 0.0;     // s until the next shot can go
	double Kick = 0.0;      // degrees of muzzle rise not yet settled
};

// Does a shot from O along the unit direction D, as far as MaxDist, pass within Radius of the body's axis A-B?
// OutDist: how far along the shot. Any one length unit throughout.
bool ShotHitsBody(const double O[3], const double D[3], const double A[3], const double B[3], double Radius, double MaxDist,
	double& OutDist);
}
