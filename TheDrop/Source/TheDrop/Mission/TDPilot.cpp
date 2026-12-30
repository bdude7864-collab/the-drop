// THE DROP - the pilot line, see the header.
#include "TDPilot.h"

#include <algorithm>
#include <cmath>

namespace TD::Cord
{
namespace
{
constexpr double FlakeKn35 = 0.55, LedgeKn35 = 0.35, ProofKn35 = 0.85;      // kN
constexpr double FlakeFor35 = 1.6, LedgeFor35 = 1.2, ProofFor35 = 3.0;      // s
constexpr double Lands35 = 2.4;                                             // s after which it lies on the floor
}

bool Pilot::Send(Hold To, double FlightS)
{
	if (To == Hold::None || State == CordState::Flies || State == CordState::Falls || State == CordState::Holds || IsGone(To)) { return false; }
	Over = To;
	Left = std::max(0.0, FlightS);
	Proof = 0.0;
	State = CordState::Flies;
	return true;
}

void Pilot::Tick(double Dt, double PullKn)
{
	if (!(Dt > 0.0)) { return; }
	switch (State)
	{
	case CordState::Flies:
		Left -= Dt;
		if (Left <= 0.0) { State = CordState::Lies; }
		return;
	case CordState::Falls:
		Fallen += Dt;
		if (Fallen >= Lands35) { State = CordState::Slid; }
		return;
	case CordState::Lies:
	case CordState::Creaks:
		break;
	default: return;
	}
	const double Goes = Over == Hold::Flake ? FlakeKn35 : Over == Hold::Ledge ? LedgeKn35 : ProofKn35;
	const double For = Over == Hold::Flake ? FlakeFor35 : Over == Hold::Ledge ? LedgeFor35 : ProofFor35;
	if (PullKn < Goes)
	{
		Proof = std::max(0.0, Proof - 0.5 * Dt / For);               // whoever lets go begins again, almost
		if (Proof <= 0.0) { State = CordState::Lies; }
		return;
	}
	Proof = std::min(1.0, Proof + Dt / For);
	State = Over == Hold::Eye ? CordState::Lies : CordState::Creaks;
	if (Proof < 1.0) { return; }
	switch (Over)
	{
	case Hold::Flake: State = CordState::Falls; bFlakeGone = true; Fallen = 0.0; ++Wrong; break;
	case Hold::Ledge: State = CordState::Slid; ++Wrong; break;
	default: State = CordState::Holds; break;
	}
}

double FallTime(double HeightM) { return std::sqrt(2.0 * std::max(0.0, HeightM) / 9.81); }

bool IsUnder(double AsideM, double SizeM) { return AsideM < 0.5 * SizeM + 0.35; }
}  // namespace TD::Cord
