// THE DROP - looter behaviour. See TDLooterBrain.h.
#include "TDLooterBrain.h"

#include <algorithm>
#include <cmath>

namespace TD::Creature
{
namespace
{
Vec LooterAwayFrom(const Vec& Self, const Vec& Other, double Metres)
{
	double X = Self.X - Other.X, Y = Self.Y - Other.Y;
	const double Len = std::sqrt(X * X + Y * Y);
	if (Len < 1e-6)
	{
		X = 1.0;
		Y = 0.0;
	}
	else
	{
		X /= Len;
		Y /= Len;
	}
	Vec Out = Self;
	Out.X += X * Metres;
	Out.Y += Y * Metres;
	return Out;
}
} // namespace

void LooterBrain::Reset(const Vec& InHome)
{
	Home = InHome;
	Spot = InHome;
	State = LooterState::Work;
	Timer = 0.0;
	Unseen = 0.0;
	bThreatened = false;
	bWarned = false;
	ShotsFired = 0;
	bParley = false;
	Calm = 0.0;
	bAtSpot = false;
	DullLeft = 0.0;
	bFromGlim = false;
	Wary = 0.0;
	LastPos = InHome;
	LastSpeed = 0.0;
	Still = 0.0;
	Dread = InHome;
}

double LooterBrain::SeesLampFrom(double Lumens) const
{
	return std::min(Spec.SeeFarthest, Spec.SeePerRootLumen * std::sqrt(std::max(0.0, Lumens)));
}

bool LooterBrain::SeesPlayer(const LooterSense& In) const
{
	if (In.bPlayerInSight && Distance(In.Pos, In.Player) <= Spec.WorkLightReach)
	{
		return true;
	}
	for (int I = 0; I < In.NumLights; ++I)
	{
		const LooterLight& L = In.Lights[I];
		if (L.bPlayer && L.bInSight && L.Lumens > 0.0 && Distance(In.Pos, L.Pos) <= SeesLampFrom(L.Lumens))
		{
			return true;
		}
	}
	return false;
}

bool LooterBrain::Stimulus(const LooterSense& In, Vec& OutAt) const
{
	bool bAny = false;
	double Best = 1e18;
	for (int I = 0; I < In.NumLights; ++I)
	{
		const LooterLight& L = In.Lights[I];
		const double D = Distance(In.Pos, L.Pos);
		if (!L.bInSight || L.Lumens <= 0.0 || D > SeesLampFrom(L.Lumens))
		{
			continue;
		}
		if (!L.bPlayer && DullLeft > 0.0 && Distance(L.Pos, Dull) <= Spec.IgnoreRange)
		{
			continue;
		}
		if (L.bPlayer && Calm > 0.0)
		{
			continue;
		}
		if (D < Best)
		{
			Best = D;
			OutAt = L.Pos;
			bAny = true;
		}
	}
	for (int I = 0; I < In.NumNoises; ++I)
	{
		const LooterNoise& N = In.Noises[I];
		const double D = Distance(In.Pos, N.Pos);
		if (N.bPlayer && Calm > 0.0)
		{
			continue;
		}
		if (D <= N.Reach && D < Best)
		{
			Best = D;
			OutAt = N.Pos;
			bAny = true;
		}
	}
	return bAny;
}

void LooterBrain::SetParley(bool bTalking)
{
	if (bParley && !bTalking)   // talk's over with nothing agreed: he gives you the moment again
	{
		SinceThreat = 0.0;
		SinceShot = 0.0;
	}
	bParley = bTalking;
}

void LooterBrain::Truce()
{
	Calm = Spec.TruceSeconds;
	bParley = false;
	if (State == LooterState::Confront || State == LooterState::Alert || State == LooterState::Search)
	{
		Enter(LooterState::Return);
	}
}

void LooterBrain::Enter(LooterState S)
{
	State = S;
	Timer = 0.0;
	bAtSpot = false;
	if (S == LooterState::Confront)
	{
		Unseen = 0.0;
		BackedOff = 0.0;
	}
	if (S == LooterState::Work)   // the meeting's over: next time he says it all again (the gun stays as empty as it is)
	{
		bThreatened = false;
		bWarned = false;
	}
}

LooterMove LooterBrain::Tick(double Dt, const LooterSense& In)
{
	LooterMove Out;
	Timer += Dt;
	DullLeft = std::max(0.0, DullLeft - Dt);
	Wary = std::max(0.0, Wary - Dt);
	SinceThreat += Dt;
	SinceShot += Dt;
	// walking and getting nowhere: something's in the way
	if (LastSpeed > 0.0 && Dt > 0.0 && Distance(In.Pos, LastPos) < 0.2 * LastSpeed * Dt)
	{
		Still += Dt;
	}
	else
	{
		Still = 0.0;
	}
	LastPos = In.Pos;
	const bool bStuck = Still >= Spec.StuckSeconds;
	Calm = std::max(0.0, Calm - Dt);
	const bool bSeesAtAll = SeesPlayer(In);
	const double ToPlayer = Distance(In.Pos, In.Player);
	if (Calm > 0.0 && bSeesAtAll && In.bPlayerArmed && ToPlayer <= Spec.ConfrontRange && State != LooterState::Flee)
	{
		// he'd let you by, and now there's a pistol: that's the end of that
		Calm = 0.0;
		Enter(LooterState::Flee);
		bFromGlim = false;
		Dread = In.Player;
		Out.Event = LooterEvent::Fled;
	}
	const bool bSees = bSeesAtAll && Calm <= 0.0;
	Vec At;
	const bool bSomething = Stimulus(In, At) || bSees;
	if (bSees)
	{
		At = In.Player;
	}

	// a Glim in sight and close beats everything: he runs, torch and all
	const bool bGlim = In.bGlimInSight && Distance(In.Pos, In.Glim) <= Spec.GlimFearRange;
	if (bGlim)
	{
		Dread = In.Glim;
		if (State != LooterState::Flee || !bFromGlim)
		{
			Enter(LooterState::Flee);
			bFromGlim = true;
			Out.Event = LooterEvent::Fled;
		}
	}

	// a person in plain view and close: whatever he was doing, he faces them
	if (bSees && ToPlayer <= Spec.ConfrontRange && State != LooterState::Confront && State != LooterState::Flee)
	{
		if (State == LooterState::Work)
		{
			Out.Event = LooterEvent::Noticed;
		}
		Enter(LooterState::Confront);
	}

	switch (State)
	{
	case LooterState::Work:
		if (bSomething)
		{
			Spot = At;
			Enter(LooterState::Alert);
			Out.Event = LooterEvent::Noticed;
		}
		break;
	case LooterState::Alert:
		if (bSomething)
		{
			Spot = At;
		}
		if (Timer >= Spec.AlertSeconds)
		{
			Enter(LooterState::Search);
		}
		break;
	case LooterState::Search:
		if (bSomething)
		{
			Spot = At;
		}
		if (!bAtSpot && (Distance(In.Pos, Spot) <= Spec.ArriveRange || bStuck))
		{
			bAtSpot = true;
			Timer = 0.0;
		}
		if (bAtSpot && Timer >= Spec.SearchSeconds)
		{
			Dull = Spot;
			DullLeft = Spec.IgnoreSeconds;
			Enter(LooterState::Return);
			Out.Event = LooterEvent::GaveUp;
		}
		break;
	case LooterState::Return:
		if (bSomething)
		{
			Spot = At;
			Enter(LooterState::Alert);
			Out.Event = LooterEvent::Noticed;
		}
		else if (Distance(In.Pos, Home) <= Spec.ArriveRange || bStuck)
		{
			Enter(LooterState::Work);   // can't get back: he makes do where he is
		}
		break;
	case LooterState::Confront:
		if (bSees)
		{
			Unseen = 0.0;
			Spot = In.Player;
			// You've backed right off, lamp or no lamp: after a few seconds of that he goes back to what he was doing
			// (seeing you far away used to hold him here for ever).
			BackedOff = (!bParley && ToPlayer > Spec.ConfrontRange * Spec.BackOffFactor) ? BackedOff + Dt : 0.0;
			if (bThreatened && BackedOff >= Spec.LoseSeconds)
			{
				Enter(LooterState::Return);
				break;
			}
			if (!bThreatened)
			{
				bThreatened = true;
				SinceThreat = 0.0;
				Out.Event = LooterEvent::Threat;
			}
			else if (In.bPlayerArmed || (!bParley && ToPlayer <= Spec.CorneredRange))
			{
				Enter(LooterState::Flee);
				bFromGlim = false;
				Dread = In.Player;
				Out.Event = LooterEvent::Fled;
			}
			else if (bParley)
			{
				// you're talking: he hears you out
			}
			else if (ToPlayer <= Spec.WarnRange && !bWarned && SinceThreat >= Spec.WarnDelay)
			{
				if (ShotsFired >= Spec.Rounds)
				{
					// he emptied it at an earlier meeting: nothing to warn you with, so he goes
					Enter(LooterState::Flee);
					bFromGlim = false;
					Dread = In.Player;
					Out.Event = LooterEvent::Fled;
				}
				else
				{
					bWarned = true;
					SinceShot = 0.0;
					++ShotsFired;
					Out.Event = LooterEvent::WarningShot;
				}
			}
			else if (ToPlayer <= Spec.WarnRange && bWarned && SinceShot >= Spec.WarnAgainSeconds)
			{
				if (ShotsFired >= Spec.Rounds)
				{
					// the gun's empty and you're still there: that's him gone
					Enter(LooterState::Flee);
					bFromGlim = false;
					Dread = In.Player;
					Out.Event = LooterEvent::Fled;
				}
				else
				{
					// you're still there: he's frightened now, and fires into the air again
					SinceShot = 0.0;
					++ShotsFired;
					Out.Event = LooterEvent::ScaredShot;
				}
			}
		}
		else
		{
			Unseen += Dt;
			if (Unseen >= Spec.LoseSeconds)
			{
				Enter(LooterState::Search);
			}
		}
		break;
	case LooterState::Flee:
		if (!bFromGlim && bSees)
		{
			Dread = In.Player;
		}
		if (Timer >= Spec.FleeSeconds || (!bGlim && !(bSees && !bFromGlim) && Distance(In.Pos, Dread) >= Spec.FleeDistance))
		{
			Wary = bFromGlim ? Spec.WarySeconds : 0.0;
			Enter(LooterState::Return);
		}
		break;
	}

	Out.State = State;
	Out.LookAt = Spot;
	switch (State)
	{
	case LooterState::Search:
		Out.Goal = Spot;
		Out.Speed = bAtSpot ? 0.0 : Spec.WalkSpeed;
		break;
	case LooterState::Return:
		Out.Goal = Home;
		Out.LookAt = Home;
		Out.Speed = Wary > 0.0 ? 0.0 : Spec.WalkSpeed;   // after a Glim he stands off and watches a while first
		break;
	case LooterState::Flee:
		Out.Goal = LooterAwayFrom(In.Pos, Dread, 10.0);
		Out.LookAt = Out.Goal;
		Out.Speed = Spec.FleeSpeed;
		break;
	default:
		Out.Goal = In.Pos;
		Out.Speed = 0.0;
		break;
	}
	LastSpeed = Out.Speed;
	return Out;
}

const char* LooterStateName(LooterState S)
{
	switch (S)
	{
	case LooterState::Work: return "working";
	case LooterState::Alert: return "alert";
	case LooterState::Search: return "searching";
	case LooterState::Confront: return "confronting";
	case LooterState::Flee: return "fleeing";
	case LooterState::Return: return "going back";
	}
	return "?";
}

const char* LooterEventName(LooterEvent E)
{
	switch (E)
	{
	case LooterEvent::None: return "";
	case LooterEvent::Noticed: return "noticed";
	case LooterEvent::Threat: return "threat";
	case LooterEvent::WarningShot: return "warning shot";
	case LooterEvent::ScaredShot: return "frightened: another shot into the air";
	case LooterEvent::Fled: return "fled";
	case LooterEvent::GaveUp: return "gave up";
	}
	return "?";
}
} // namespace TD::Creature
