// THE DROP - a haul system. See TDHaul.h.
#include "TDHaul.h"

#include <algorithm>
#include <cmath>

namespace TD::Rope
{
namespace
{
	constexpr double HaulStepS = 1.0 / 60.0;
	constexpr double HaulEps = 1e-9;
	constexpr double HaulArmM = 0.6;             // rope through his hands in a stroke
	constexpr double HaulHandsBackS = 0.45;
	constexpr double HaulSettleM = 0.02;         // what the clamp gives when it takes the load
	constexpr double HaulSetBackS = 2.5;
	constexpr double HaulLowerMps = 0.25;
	constexpr double HaulSlipAfterS = 4.0;
	constexpr double HaulSlipM = 0.5;
	constexpr double HaulFreeM = 0.25;

	double HaulLimited(double Value, double Low, double High, double Fallback)
	{
		return std::isfinite(Value) ? (std::min)((std::max)(Value, Low), High) : Fallback;
	}
}

Haul::Haul()
{
	Begin(HaulSetup());
}

void Haul::Begin(const HaulSetup& Setup)
{
	const HaulSetup Default;
	Has = Setup;
	Has.LoadKg = HaulLimited(Setup.LoadKg, 20.0, 300.0, Default.LoadKg);
	Has.SlopeDegrees = HaulLimited(Setup.SlopeDegrees, 0.0, 90.0, Default.SlopeDegrees);
	Has.Friction = HaulLimited(Setup.Friction, 0.0, 1.5, Default.Friction);
	Has.Length = HaulLimited(Setup.Length, 1.0, 100.0, Default.Length);
	Has.Travel = HaulLimited(Setup.Travel, 0.5, 10.0, Default.Travel);
	Has.Strands = Setup.Strands == 1 || Setup.Strands == 5 ? Setup.Strands : 3;
	Has.SnagCount = (std::min)((std::max)(Setup.SnagCount, 0), MaxSnags);
	const double Slope = Has.SlopeDegrees * 3.14159265358979323846 / 180.0;
	Weight = Has.LoadKg * 9.81 * (std::sin(Slope) + Has.Friction * std::cos(Slope));
	Needed = Weight / (Has.Strands * (Has.Strands == 1 ? 0.90 : Has.Strands == 3 ? 0.80 : 0.72));
	Rest = Moved = Used = InHands = 0.0;
	State = HaulState::Holding;
	bStroke = bSettingBack = false;
	StrokeFor = StrokeFrom = HandsBack = BackFor = CaughtFor = 0.0;
	StrokeLong = 1.0;
	CaughtAt = -1;
	for (int I = 0; I < MaxSnags; ++I)
	{
		bCounts[I] = I < Has.SnagCount && std::isfinite(Has.Snags[I]) && Has.Snags[I] > 0.05 && Has.Snags[I] < Has.Length - 0.05;
		bWasCaught[I] = false;
		LetDown[I] = 0.0;
	}
	FirstNews = NewsWaiting = 0;
}

void Haul::Tick(double Dt, const HaulInput& Input)
{
	if (!std::isfinite(Dt) || Dt <= 0.0)
	{
		return;
	}
	Rest += (std::min)(Dt, 10.0);
	while (Rest >= HaulStepS - HaulEps)
	{
		Rest = (std::max)(Rest - HaulStepS, 0.0);
		Step(Input);
	}
}

void Haul::Step(const HaulInput& In)
{
	InHands = 0.0;
	if (State == HaulState::Arrived)
	{
		return;
	}
	const bool bPulls = In.bPull && !bSettingBack;
	if (!bPulls)
	{
		if (bStroke)
		{
			EndStroke(true);                 // he has let go in the middle of it
		}
		HandsBack = 0.0;
	}
	if (bPulls)
	{
		PullOn(420.0 * (0.35 + 0.65 * HaulLimited(In.Strength, 0.0, 1.0, 0.0)) + 300.0 * (std::min)((std::max)(In.Helpers, 0), 3));
	}
	else if (!bSettingBack && In.bLower)
	{
		Lower();
		State = HaulState::Lowering;
	}
	else if (bSettingBack || (In.bSetBack && Used > 0.05))
	{
		bSettingBack = true;
		State = HaulState::SettingBack;
		BackFor += HaulStepS;
		if (BackFor >= HaulSetBackS - HaulEps)
		{
			bSettingBack = false;
			BackFor = 0.0;
			Used = 0.0;
			Tell(HaulNews::SetBack);
		}
	}
	else
	{
		State = HaulState::Holding;
	}
}

void Haul::PullOn(double Give)
{
	if (!bStroke)
	{
		if (CaughtAt >= 0)
		{
			State = HaulState::Caught;
			InHands = Give;
			CaughtFor += HaulStepS;
			if (CaughtFor >= HaulSlipAfterS - HaulEps)
			{
				Slip();
			}
			return;
		}
		if (Used > Has.Travel - 0.001)
		{
			State = HaulState::AtTheAnchor;
			InHands = Give;
			return;
		}
		if (HandsBack > HaulEps)
		{
			HandsBack -= HaulStepS;
			State = HaulState::Pulling;
			return;
		}
		if (Needed > Give)
		{
			State = HaulState::TooHeavy;
			InHands = Give;
			return;
		}
		bStroke = true;
		StrokeFor = 0.0;
		StrokeLong = 0.7 + 0.9 * (Needed / Give) * (Needed / Give);
		StrokeFrom = Moved;
		Tell(HaulNews::Stroke);
	}
	State = HaulState::Pulling;
	InHands = Needed;
	Stroke();
}

void Haul::Stroke()
{
	StrokeFor += HaulStepS;
	const bool bDone = StrokeFor >= StrokeLong - HaulEps;
	const double U = bDone ? 1.0 : StrokeFor / StrokeLong;
	const double Want = StrokeFrom + HaulArmM / Has.Strands * U * U * (3.0 - 2.0 * U);

	// what stands in its way: at the same height the end counts first, then the anchor, then a snag
	const double Anchor = Moved + (Has.Travel - Used);
	int Snag = -1;
	for (int I = 0; I < MaxSnags; ++I)
	{
		if (bCounts[I] && Has.Snags[I] > Moved && (Snag < 0 || Has.Snags[I] < Has.Snags[Snag]))
		{
			Snag = I;
		}
	}
	const double Stop = Snag >= 0 ? Has.Snags[Snag] : Has.Length + 1.0;
	if (Want >= Has.Length && Has.Length <= Anchor + HaulEps && Has.Length <= Stop + HaulEps)
	{
		Used = (std::min)(Used + (Has.Length - Moved), Has.Travel);
		Moved = Has.Length;
		EndStroke(false);
		InHands = 0.0;
		State = HaulState::Arrived;
		Tell(HaulNews::Arrived);
		return;
	}
	if (Want >= Anchor && Anchor <= Stop + HaulEps)
	{
		Moved = std::fabs(Anchor - Stop) < 1e-7 ? Stop : Anchor;
		Used = Has.Travel;
		EndStroke(false);
		State = HaulState::AtTheAnchor;
		Tell(HaulNews::AtTheAnchor);
		return;
	}
	if (Want > Stop)
	{
		Used = (std::min)(Used + (Stop - Moved), Has.Travel);
		Moved = Stop;
		EndStroke(false);
		CaughtAt = Snag;
		CaughtFor = 0.0;
		bWasCaught[Snag] = true;
		LetDown[Snag] = 0.0;
		State = HaulState::Caught;
		Tell(HaulNews::Caught);
		return;
	}
	Used = (std::min)(Used + (Want - Moved), Has.Travel);
	Moved = Want;
	if (bDone)
	{
		EndStroke(true);
	}
}

void Haul::EndStroke(bool bSettles)
{
	bStroke = false;
	StrokeFor = 0.0;
	HandsBack = HaulHandsBackS;
	if (bSettles)
	{
		const double To = (std::max)(Moved - HaulSettleM, StrokeFrom);
		Used = (std::max)(Used - (Moved - To), 0.0);
		Moved = To;
		Tell(HaulNews::ClampHolds);
	}
}

void Haul::Lower()
{
	const double Was = Moved;
	Moved = (std::max)(Moved - HaulLowerMps * HaulStepS, 0.0);
	Used = (std::max)(Used - (Was - Moved), 0.0);
	CaughtAt = -1;
	CaughtFor = 0.0;
	for (int I = 0; I < MaxSnags; ++I)
	{
		if (!bCounts[I] || !bWasCaught[I])
		{
			continue;
		}
		LetDown[I] += Was - Moved;
		if (LetDown[I] >= HaulFreeM - HaulEps && Has.Snags[I] - Moved >= HaulFreeM - HaulEps)
		{
			bCounts[I] = false;                  // turned a little on its way down: it goes past next time
			Tell(HaulNews::Free);
		}
	}
}

void Haul::Slip()
{
	const double Was = Moved;
	Moved = (std::max)(Moved - HaulSlipM, 0.0);
	Used = (std::max)(Used - (Was - Moved), 0.0);
	CaughtAt = -1;
	CaughtFor = 0.0;
	Tell(HaulNews::Slips);
}

double Haul::GetStroke() const
{
	return bStroke ? (std::min)(StrokeFor / StrokeLong, 1.0) : 0.0;
}

void Haul::Tell(HaulNews What)
{
	if (NewsWaiting == MaxNews)
	{
		FirstNews = (FirstNews + 1) % MaxNews;
		--NewsWaiting;
	}
	News[(FirstNews + NewsWaiting) % MaxNews] = What;
	++NewsWaiting;
}

bool Haul::TakeNews(HaulNews& Out)
{
	if (NewsWaiting == 0)
	{
		return false;
	}
	Out = News[FirstNews];
	FirstNews = (FirstNews + 1) % MaxNews;
	--NewsWaiting;
	return true;
}
} // namespace TD::Rope
