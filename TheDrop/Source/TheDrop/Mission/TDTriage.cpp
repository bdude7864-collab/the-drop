// THE DROP - looking a casualty over. See TDTriage.h.
#include "TDTriage.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission
{
namespace
{
	constexpr double TriageStepS = 1.0 / 60.0;
	constexpr double TriageEps = 1e-9;
	constexpr double TriageAskS = 0.6;           // one question
	constexpr double TriageTurnS = 4.0;          // the tourniquet
	constexpr double TriageBackS = 8.0;          // and how long it takes to come loose again
	constexpr double TriageRiseS = 600.0;
	constexpr double TriageRiseTo = 0.6;
}

Triage::Triage()
{
	Begin(TriageFacts());
}

void Triage::Begin(const TriageFacts& Facts)
{
	Has = Facts;
	Has.BleedMinutes = std::isfinite(Facts.BleedMinutes) ? (std::min)((std::max)(Facts.BleedMinutes, 0.5), 60.0) : 6.0;
	At = TriageAsk::Walking;
	Rest = 0.0;
	Asked = 0.0;
	Turned = 0.0;
	Strength = Has.bBreathes ? 1.0 : 0.0;
	bBleedsNow = Has.bBleeds;
	bSeen = false;
	OnWrist = 0;
	First = 0;
	Count = 0;
}

void Triage::Tick(double Dt, bool bAsking, bool bPressing)
{
	if (!std::isfinite(Dt) || Dt <= 0.0)
	{
		return;
	}
	Rest += (std::min)(Dt, 10.0);
	while (Rest >= TriageStepS - TriageEps)
	{
		Rest = (std::max)(Rest - TriageStepS, 0.0);
		Step(bAsking, bPressing);
	}
}

void Triage::Step(bool bAsking, bool bPressing)
{
	if (bBleedsNow)
	{
		Turned = bPressing ? Turned + TriageStepS / TriageTurnS : (std::max)(Turned - TriageStepS / TriageBackS, 0.0);
		if (Turned >= 1.0 - TriageEps)
		{
			Turned = 1.0;
			bBleedsNow = false;
		}
	}
	if (Has.bBreathes)
	{
		if (bBleedsNow)
		{
			Strength = (std::max)(Strength - TriageStepS / (Has.BleedMinutes * 60.0) * (bPressing ? 0.25 : 1.0), 0.0);
		}
		else if (Has.bBleeds && Strength < TriageRiseTo)
		{
			Strength = (std::min)(Strength + TriageStepS / TriageRiseS, TriageRiseTo);
		}
	}
	if (NeedsHands() || At == TriageAsk::Done)
	{
		return;
	}
	Asked = bAsking ? Asked + TriageStepS : (std::max)(Asked - 2.0 * TriageStepS, 0.0);
	if (Asked >= TriageAskS - TriageEps)
	{
		Asked = 0.0;
		Answer();
	}
}

void Triage::Answer()
{
	const bool bAnswers = Strength > 0.0;
	const TriageAsk Was = At;
	bool bYes = false;
	switch (Was)
	{
	case TriageAsk::Walking:
		bYes = Has.bWalks && bAnswers;
		At = bYes ? TriageAsk::Done : TriageAsk::Bleeding;
		break;
	case TriageAsk::Bleeding:
		bYes = Has.bBleeds;
		bSeen = bYes;
		At = TriageAsk::Talking;
		break;
	case TriageAsk::Talking:
		bYes = Has.bTalks && bAnswers;
		At = bYes ? TriageAsk::Penetrating : TriageAsk::Breathing;
		break;
	case TriageAsk::Penetrating:
		bYes = Has.bPenetrating;
		At = TriageAsk::Done;
		break;
	case TriageAsk::Breathing:
		bYes = Has.bBreathes;
		At = TriageAsk::Done;
		break;
	default:
		return;
	}
	if (Count == MaxTold)
	{
		First = (First + 1) % MaxTold;
		--Count;
	}
	Told& Into = Waiting[(First + Count) % MaxTold];
	Into.What = Was;
	Into.bWasYes = bYes;
	++Count;
}

TriageAsk Triage::GetAsk() const { return At; }
double Triage::GetAsking() const { return Asked / TriageAskS; }
bool Triage::NeedsHands() const { return bSeen && bBleedsNow; }
double Triage::GetPressing() const { return Turned; }
bool Triage::IsBleeding() const { return bBleedsNow; }
double Triage::GetStrength() const { return Strength; }
int Triage::GetBand() const { return OnWrist; }

bool Triage::TakeAnswer(TriageAsk& Out, bool& bYes)
{
	if (Count == 0)
	{
		return false;
	}
	Out = Waiting[First].What;
	bYes = Waiting[First].bWasYes;
	First = (First + 1) % MaxTold;
	--Count;
	return true;
}

int Triage::GetRightBand() const
{
	if (Has.bBleeds)
	{
		return 1;                          // also when they walk: the tourniquet comes first
	}
	if (Has.bWalks)
	{
		return 3;
	}
	if (Has.bTalks)
	{
		return Has.bPenetrating ? 1 : 2;
	}
	return Has.bBreathes ? 1 : 0;
}

void Triage::SetBand(int Band)
{
	if (Band >= 0 && Band <= 3)
	{
		OnWrist = Band;
	}
}
} // namespace TD::Mission
