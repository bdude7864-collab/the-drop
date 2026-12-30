// THE DROP - stones that come down a wall. See TDRockfall.h.
#include "TDRockfall.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission
{
namespace
{
	constexpr double RockStepS = 1.0 / 60.0;
	constexpr double RockEps = 1e-9;
	constexpr double RockHoldAfterS = 2.0;      // s of quiet after somebody spoke or was hit
	constexpr double RockFadeS = 1.2;          // the danger is over so long after the last stone
	constexpr double RockBesideDanger = 0.35;

	double RockLimited(double Value, double Low, double High, double Fallback)
	{
		return std::isfinite(Value) ? (std::min)((std::max)(Value, Low), High) : Fallback;
	}
}

Rockfall::Rockfall()
{
	Begin(RockfallSetup());
}

double Rockfall::Next()
{
	X ^= X << 13;
	X ^= X >> 17;
	X ^= X << 5;
	return static_cast<double>(X) / 4294967296.0;
}

void Rockfall::Begin(const RockfallSetup& Setup)
{
	const RockfallSetup Default;
	Has = Setup;
	Has.Lanes = (std::min)((std::max)(Setup.Lanes, 3), MaxLanes);
	Has.Quiet = RockLimited(Setup.Quiet, 5.0, 600.0, Default.Quiet);
	Has.Busy = (std::min)(RockLimited(Setup.Busy, 2.0, 600.0, Default.Busy), Has.Quiet);
	Has.Warning = RockLimited(Setup.Warning, 0.5, 10.0, Default.Warning);
	X = Setup.Seed != 0 ? Setup.Seed : 1;
	Rest = 0.0;
	Paused = 0.0;
	Free = RockHoldAfterS;
	First = 0;
	Waiting = 0;
	bFalling = false;
	Stones = 0;
	Fallen = 0;
	for (double& D : Danger)
	{
		D = 0.0;
	}
	Share = Next();
}

void Rockfall::Tick(double Dt, const RockfallInput& Input)
{
	if (!std::isfinite(Dt) || Dt <= 0.0)
	{
		return;
	}
	Rest += (std::min)(Dt, 10.0);
	while (Rest >= RockStepS - RockEps)
	{
		Rest = (std::max)(Rest - RockStepS, 0.0);
		Step(Input);
	}
}

void Rockfall::Step(const RockfallInput& In)
{
	const int HisLane = In.Lane < 0 ? -1 : (std::min)(In.Lane, Has.Lanes - 1);
	Free = In.bHold ? 0.0 : Free + RockStepS;
	if (bFalling)
	{
		Time += RockStepS;
		if (Time >= NextAt - RockEps)
		{
			DropStone(HisLane);
		}
	}
	else
	{
		if (HisLane >= 0)
		{
			Paused += RockStepS;
		}
		const double Unrest = RockLimited(In.Unrest, 0.0, 1.0, 0.0);
		const double Pause = (Has.Quiet + (Has.Busy - Has.Quiet) * Unrest) * (1.0 + 0.6 * Share);
		if (HisLane >= 0 && !In.bHold && Free >= RockHoldAfterS - RockEps && Paused >= Pause - RockEps)
		{
			BeginFall(In, HisLane);
		}
	}
	if (!bFalling)
	{
		for (double& D : Danger)
		{
			D = (std::max)(D - RockStepS / RockFadeS, 0.0);
		}
	}
}

int Rockfall::Beside(int From, bool bLeft) const
{
	const int To = bLeft ? From - 1 : From + 1;
	return To >= 0 && To < Has.Lanes ? To : (bLeft ? From + 1 : From - 1);
}

void Rockfall::MarkDanger(int InLane)
{
	for (int L = 0; L < MaxLanes; ++L)
	{
		Danger[L] = L >= Has.Lanes ? 0.0 : L == InLane ? 1.0 : (L == InLane - 1 || L == InLane + 1) ? RockBesideDanger : 0.0;
	}
}

void Rockfall::BeginFall(const RockfallInput& In, int HisLane)
{
	const double A = Next(), B = Next(), C = Next(), D = Next(), E = Next(), F = Next();
	const double Unrest = RockLimited(In.Unrest, 0.0, 1.0, 0.0);
	FallLane = A < 0.45 ? HisLane : A < 0.80 ? Beside(HisLane, B < 0.5) : static_cast<int>(B * Has.Lanes);
	if (C < 0.12 * Unrest)
	{
		Main = RockSize::Large;
		Stones = 2 + static_cast<int>(D * 3.0);
	}
	else if (C < 0.12 * Unrest + 0.15 + 0.25 * Unrest)
	{
		Main = RockSize::Medium;
		Stones = 1 + static_cast<int>(D * 3.0);
	}
	else
	{
		Main = RockSize::Small;
		Stones = 2 + static_cast<int>(D * 4.0);
	}
	Fallen = 0;
	Time = 0.0;
	NextAt = Has.Warning * (1.0 + 0.5 * E);
	bFalling = true;
	MarkDanger(FallLane);
	Put(RockSize::Pebbles, FallLane, F - 0.5);
}

void Rockfall::DropStone(int HisLane)
{
	const double G = Next(), H = Next();
	const RockSize Size = Fallen == 0 ? Main : RockSize::Small;
	int Lane = FallLane;
	if (Size == RockSize::Large && Lane == HisLane)
	{
		Lane = Beside(Lane, G < 0.5);          // the big one passes him, it never hits him straight on
		Danger[Lane] = 1.0;
	}
	Put(Size, Lane, G - 0.5);
	++Fallen;
	NextAt = Time + 0.12 + 0.5 * H;
	if (Fallen >= Stones)
	{
		bFalling = false;
		Paused = 0.0;
		Share = Next();
	}
}

void Rockfall::Force(RockSize Size, int Lane)
{
	const int At = (std::min)((std::max)(Lane, 0), Has.Lanes - 1);
	bFalling = false;
	Put(RockSize::Pebbles, At, 0.0);
	if (Size == RockSize::Pebbles)
	{
		Paused = 0.0;
		return;
	}
	FallLane = At;
	Main = Size;
	Stones = 1;
	Fallen = 0;
	Time = 0.0;
	NextAt = Has.Warning;
	bFalling = true;
	MarkDanger(At);
}

void Rockfall::Put(RockSize InSize, int InLane, double InOff)
{
	if (Waiting == MaxDrops)
	{
		First = (First + 1) % MaxDrops;
		--Waiting;
	}
	RockfallDrop& Into = Drops[(First + Waiting) % MaxDrops];
	Into.Size = InSize;
	Into.Lane = InLane;
	Into.Off = InOff;
	++Waiting;
}

bool Rockfall::TakeDrop(RockfallDrop& Out)
{
	if (Waiting == 0)
	{
		return false;
	}
	Out = Drops[First];
	First = (First + 1) % MaxDrops;
	--Waiting;
	return true;
}

bool Rockfall::IsWarning() const
{
	return bFalling && Fallen == 0;
}

bool Rockfall::IsFalling() const
{
	return bFalling;
}

double Rockfall::GetDanger(int Lane) const
{
	return Lane >= 0 && Lane < Has.Lanes ? Danger[Lane] : 0.0;
}
} // namespace TD::Mission
