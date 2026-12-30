// The Drop: how a looter thinks. Plain C++ (no engine types), so it is tested offline in RopeTests/test_looter.cpp.
//
// Looters are the human threat of Layers 1 and 2 (design doc: Looters). Unlike a Glim a looter hears (footsteps,
// falling debris, a dropped tool, a shot) and sees any lamp, red included, so stealth against one is shadow, sound and
// timing. Nobody kills anybody: he works, notices, comes to look, and face to face he threatens, fires a warning
// shot into the air (and more, frightened, if you ignore it: never at you), and runs if he's cornered or a pistol
// comes out. ATDLooter (Creature/TDLooter) is the body.
#pragma once

#include "TDGlimBrain.h"

namespace TD::Creature
{
struct LooterLight
{
	Vec Pos;
	double Lumens = 0.0;     // any colour: he sees red as well as white, only less far
	bool bPlayer = false;    // the player's own lamp: a person, not just a light
	bool bInSight = true;    // the caller's line-of-sight test from his eyes
};

struct LooterNoise
{
	Vec Pos;
	double Reach = 0.0;      // m it carries: a crouched step 2, a walk 6, a run 14, a shot 80
	bool bPlayer = false;    // yours: he lets it go while he has agreed to leave you be
};

enum class LooterState : std::uint8_t
{
	Work,      // at his spot, cutting copper under his work light
	Alert,     // stopped, looking toward what he heard or saw
	Search,    // walking over to where it was, then looking about
	Confront,  // he can see you: he stands his ground and tells you to clear off
	Flee,      // cornered, a pistol came out, or a Glim is on him: he runs
	Return     // nothing there: back to his spot
};

enum class LooterEvent : std::uint8_t
{
	None,
	Noticed,      // stopped work: something's there
	Threat,       // "Clear off!" (once per meeting)
	WarningShot,  // one shot into the air (once per meeting): loud, and a white flash
	ScaredShot,   // you ignored it: another into the air, and "I have a gun! Stay back!" (again for as long as you stay)
	Fled,
	GaveUp        // nothing found: going back to work
};

struct LooterSpec
{
	double SeePerRootLumen = 2.0;  // m per sqrt(lumen): a 60 lm red flood from 15 m, a white beam from the cap
	double SeeFarthest = 45.0;     // m
	double WorkLightReach = 6.0;   // m: inside his own light he sees a person with no lamp at all
	double AlertSeconds = 2.0;     // s he stands and looks before he does anything
	double WalkSpeed = 1.4;        // m/s
	double FleeSpeed = 4.5;
	double ArriveRange = 1.0;
	double SearchSeconds = 6.0;    // s looking about where it was
	double ConfrontRange = 12.0;   // m: a person seen inside this is told to clear off
	double BackOffFactor = 1.5;    // x ConfrontRange: stay beyond this for LoseSeconds and the meeting is over
	double WarnRange = 6.0;        // m: come this close after the threat and he fires into the air
	double WarnDelay = 2.5;        // s he gives you to take the hint first
	double WarnAgainSeconds = 4.0; // s between his next shots into the air while you go on ignoring them
	double TruceSeconds = 300.0;   // s he leaves you be once you've talked your way past
	int Rounds = 6;                // what's in his gun: when it's empty and you're still there, he runs
	double CorneredRange = 3.0;    // m: this close and he runs
	double LoseSeconds = 4.0;      // s without seeing you before he comes to look where you were
	double FleeSeconds = 12.0;
	double FleeDistance = 30.0;    // m he puts between you before he stops
	double GlimFearRange = 10.0;   // m: a Glim he can see this close and he runs from it, whatever he was doing
	double StuckSeconds = 2.0;     // s of walking and getting nowhere (a wall, a drop) = as near as he can get
	double WarySeconds = 20.0;     // s he keeps away after running from a Glim before he dares go back
	double IgnoreRange = 3.0;      // m: a light he has been to look at and found nothing by is left alone...
	double IgnoreSeconds = 60.0;   // ...for this long
};

struct LooterSense
{
	Vec Pos;                       // where he is
	Vec Player;
	bool bPlayerInSight = false;   // line of sight to the player's body
	bool bPlayerArmed = false;     // the pistol is out
	bool bGlimInSight = false;     // the nearest Glim he can see (in his torch, or by its own glow)
	Vec Glim;
	const LooterLight* Lights = nullptr;
	int NumLights = 0;
	const LooterNoise* Noises = nullptr;
	int NumNoises = 0;
};

struct LooterMove
{
	LooterState State = LooterState::Work;
	Vec Goal;
	double Speed = 0.0;            // m/s, 0 = standing
	Vec LookAt;                    // what he's facing
	LooterEvent Event = LooterEvent::None;
};

class LooterBrain
{
public:
	LooterSpec Spec;

	void Reset(const Vec& InHome);
	LooterMove Tick(double Dt, const LooterSense& In);
	LooterState GetState() const { return State; }

	// You're talking (Talk/TDTalkComponent): he holds his ground and his fire while you do.
	void SetParley(bool bTalking);
	// You talked your way past: he goes back to his work and lets you and your lamp be for Spec.TruceSeconds. Show
	// him the pistol and that's over.
	void Truce();
	bool IsCalm() const { return Calm > 0.0; }

	// How far he sees a lamp of this many lumens, m.
	double SeesLampFrom(double Lumens) const;
	// Can he see the person: their lamp (any colour) in reach and in sight, or their body inside his work light.
	bool SeesPlayer(const LooterSense& In) const;

private:
	void Enter(LooterState S);

	LooterState State = LooterState::Work;
	Vec Home;
	Vec Spot;                 // the last place something was
	double Timer = 0.0;       // s in this state
	double Unseen = 0.0;      // confronting: s since he last saw you
	bool bThreatened = false;
	double SinceThreat = 0.0;
	double SinceShot = 0.0;
	int ShotsFired = 0;          // since he was made: the gun is never reloaded
	double BackedOff = 0.0;      // s the player has kept well away during a confrontation
	bool bParley = false;
	double Calm = 0.0;        // s of truce left
	bool bWarned = false;
	bool bAtSpot = false;
	Vec LastPos;
	double LastSpeed = 0.0;
	double Still = 0.0;       // s he has been trying to walk and not moving
	Vec Dread;                // what he's running from
	bool bFromGlim = false;
	double Wary = 0.0;        // s left before he'll walk back toward where the Glim was
	Vec Dull;                 // a light he went to look at: nothing there
	double DullLeft = 0.0;    // s he goes on ignoring it

	// The nearest thing worth a look this tick (a light that isn't the dull one, a noise): true and its place.
	bool Stimulus(const LooterSense& In, Vec& OutAt) const;
};

const char* LooterStateName(LooterState S);
const char* LooterEventName(LooterEvent E);
} // namespace TD::Creature
