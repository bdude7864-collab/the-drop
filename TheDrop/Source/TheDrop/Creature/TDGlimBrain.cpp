// THE DROP - Glim behaviour. See TDGlimBrain.h.
#include "TDGlimBrain.h"

#include <algorithm>
#include <cmath>

namespace TD::Creature
{
double Distance(const Vec& A, const Vec& B)
{
	const double X = A.X - B.X, Y = A.Y - B.Y, Z = A.Z - B.Z;
	return std::sqrt(X * X + Y * Y + Z * Z);
}

const char* GlimStateName(GlimState S)
{
	switch (S)
	{
	case GlimState::Drawn: return "drawn";
	case GlimState::Hunt: return "hunting";
	case GlimState::Search: return "searching";
	case GlimState::Strike: return "struck";
	case GlimState::Withdraw: return "withdrawing";
	case GlimState::Recoil: return "driven off";
	default: return "roaming";
	}
}

void GlimBrain::Reset(const Vec& InHome, std::uint32_t Seed)
{
	Home = InHome;
	LastSeen = InHome;
	State = GlimState::Roam;
	Timer = 0.0;
	Watching = 0.0;
	Rng = Seed != 0 ? Seed : 1;
	RoamGoal = InHome;
	LastPos = InHome;
	LastSpeed = 0.0;
	Still = 0.0;
	bAtSpot = false;
	Unfazed = 0.0;
}

Vec GlimBrain::NextRoamGoal()
{
	// xorshift: the same wandering every run for the same seed
	auto Next = [this]() { Rng ^= Rng << 13; Rng ^= Rng >> 17; Rng ^= Rng << 5; return (Rng & 0xFFFF) / 65535.0; };
	const double A = Next() * 6.283185307, R = std::sqrt(Next()) * Spec.RoamRadius;
	return {Home.X + R * std::cos(A), Home.Y + R * std::sin(A), Home.Z};
}

double GlimBrain::Seen(const Vec& Pos, const GlimLight& L) const
{
	if (!L.bWhite || !L.bInSight || !(L.Lumens > 0.0))
	{
		return 0.0;
	}
	const double D = (std::max)(Distance(Pos, L.Pos), 0.5);
	const double Lux = L.Lumens / (4.0 * 3.14159265 * D * D);
	return Lux >= Spec.NoticeLux ? Lux : 0.0;
}

void GlimBrain::Hurt()
{
	State = GlimState::Withdraw;
	Timer = Spec.HurtSeconds;
	Watching = 0.0;
	bAtSpot = false;
}

GlimMove GlimBrain::Tick(double Dt, const Vec& Pos, const GlimLight* Lights, int NumLights)
{
	Dt = (std::max)(0.0, Dt);
	// the brain only knows where the body is, so it notices for itself when the body can't go where it wants
	Still = LastSpeed > 0.0 && Distance(Pos, LastPos) < LastSpeed * Dt * 0.2 ? Still + Dt : 0.0;
	LastPos = Pos;
	const GlimMove Out = Think(Dt, Pos, Lights, NumLights);
	LastSpeed = Out.Speed;
	return Out;
}

GlimMove GlimBrain::Think(double Dt, const Vec& Pos, const GlimLight* Lights, int NumLights)
{
	GlimMove Out;
	if (State == GlimState::Withdraw)
	{
		// it has had its catch: back to its own ground, and no light draws it until it settles
		Timer -= Dt;
		Out.Goal = Home;
		Out.Speed = Distance(Pos, Home) > Spec.ArriveRange ? Spec.WithdrawSpeed : 0.0;
		if (Timer <= 0.0)
		{
			State = GlimState::Roam;
			Timer = 0.0;
			RoamGoal = Home;
		}
		Out.State = State;
		return Out;
	}

	Unfazed = (std::max)(0.0, Unfazed - Dt);
	if (State == GlimState::Recoil)
	{
		Timer -= Dt;
		if (Timer > 0.0)
		{
			Out.State = State;
			Out.Goal = AwayFrom;
			Out.Speed = Spec.RecoilSpeed;
			return Out;
		}
		// it gathers itself where it ended up, and the flare can't drive it off again for a while
		State = GlimState::Search;
		Timer = Spec.SearchSeconds;
		LastSeen = Pos;
		bAtSpot = true;
		Unfazed = Spec.UnfazedSeconds;
	}
	for (int I = 0; I < NumLights && Lights != nullptr && Unfazed <= 0.0; ++I)
	{
		const GlimLight& L = Lights[I];
		if (L.bRepels && L.bInSight && L.Lumens > 0.0 && Distance(Pos, L.Pos) <= Spec.RepelRange)
		{
			double DX = Pos.X - L.Pos.X, DY = Pos.Y - L.Pos.Y;
			const double Len = std::sqrt(DX * DX + DY * DY);
			DX = Len > 1e-6 ? DX / Len : 1.0;
			DY = Len > 1e-6 ? DY / Len : 0.0;
			const double Back = Spec.RecoilSpeed * Spec.RecoilSeconds * 1.5;
			State = GlimState::Recoil;
			Timer = Spec.RecoilSeconds;
			Watching = 0.0;
			AwayFrom = {Pos.X + DX * Back, Pos.Y + DY * Back, Pos.Z};
			Out.State = State;
			Out.Goal = AwayFrom;
			Out.Speed = Spec.RecoilSpeed;
			return Out;
		}
	}
	int Best = -1;
	double BestLux = 0.0;
	int Prey = -1;
	double PreyDist = 0.0;
	for (int I = 0; I < NumLights && Lights != nullptr; ++I)
	{
		const double Lux = Seen(Pos, Lights[I]);
		if (Lux > BestLux)
		{
			BestLux = Lux;
			Best = I;
		}
		// a lit person: you, or a looter under his head torch. With two in reach it goes for the nearer
		const double D = Distance(Pos, Lights[I].Pos);
		if (Lux > 0.0 && (Lights[I].bPlayer || Lights[I].bLooter) && D < Spec.ChargeRange && (Prey < 0 || D < PreyDist))
		{
			Prey = I;
			PreyDist = D;
		}
	}
	// the brightest light draws it, but a lit person close by beats any lure or flare: a decoy only helps you in the dark
	if (Prey >= 0)
	{
		Best = Prey;
	}

	if (Best >= 0)
	{
		const GlimLight& L = Lights[Best];
		LastSeen = L.Pos;
		if (State == GlimState::Roam || State == GlimState::Search)
		{
			State = GlimState::Drawn;
			Watching = 0.0;
		}
		const double D = Distance(Pos, L.Pos);
		Out.Target = Best;
		Out.Goal = L.Pos;
		if (L.bPlayer || L.bLooter)
		{
			const int Kind = L.bPlayer ? 1 : 2;
			if (Kind != PreyKind)
			{
				// someone else now (the looter's torch, then yours): it watches this one afresh before it charges
				PreyKind = Kind;
				Watching = 0.0;
				if (State == GlimState::Hunt)
				{
					State = GlimState::Drawn;
				}
			}
			Watching += Dt;
			if (D <= Spec.StrikeRange || (State == GlimState::Hunt && Stuck() && D <= Spec.LungeRange))
			{
				State = GlimState::Withdraw;
				Timer = Spec.WithdrawSeconds;
				Watching = 0.0;
				Out.State = GlimState::Strike;
				Out.Speed = 0.0;
				Out.bStrike = true;
				return Out;
			}
			if (D < Spec.ChargeRange && Watching >= Spec.WindUp)
			{
				State = GlimState::Hunt;
			}
			Out.Speed = State == GlimState::Hunt ? Spec.ChargeSpeed : Spec.StalkSpeed;
		}
		else
		{
			// a lure: go to it and stay by it while it flashes
			State = GlimState::Drawn;
			PreyKind = 0;
			Watching = 0.0;
			Out.Speed = D > Spec.ArriveRange ? Spec.StalkSpeed : 0.0;
		}
		Out.State = State;
		return Out;
	}

	if (State == GlimState::Drawn || State == GlimState::Hunt)
	{
		State = GlimState::Search;
		Timer = Spec.SearchSeconds;
		bAtSpot = false;
	}
	if (State == GlimState::Search)
	{
		Out.Goal = LastSeen;
		bAtSpot = bAtSpot || Distance(Pos, LastSeen) <= Spec.ArriveRange || Stuck();
		if (!bAtSpot)
		{
			Out.Speed = Spec.StalkSpeed;
		}
		else
		{
			Timer -= Dt;
			if (Timer <= 0.0)
			{
				State = GlimState::Roam;
				Timer = 0.0;
			}
		}
		Out.State = State;
		return Out;
	}

	// roaming: drift to a spot near home, pause, drift on
	if (Stuck())
	{
		RoamGoal = NextRoamGoal();
		Still = 0.0;
	}
	if (Distance(Pos, RoamGoal) <= Spec.ArriveRange)
	{
		Timer -= Dt;
		if (Timer <= 0.0)
		{
			RoamGoal = NextRoamGoal();
			Timer = Spec.RoamPause;
		}
	}
	Out.Goal = RoamGoal;
	Out.Speed = Distance(Pos, RoamGoal) > Spec.ArriveRange ? Spec.RoamSpeed : 0.0;
	Out.State = State;
	return Out;
}
} // namespace TD::Creature
