// THE DROP - see TDNudge.h. Written by Qwen 3.8 27b to our header and rules on Dec 23, 2026; tests: unreal/RopeTests/test_nudge.cpp.
#include "TDNudge.h"

#include <cmath>

namespace
{

bool NudgeIsFinite(double Value)
{
	return std::isfinite(Value);
}

} // namespace

namespace TD::Mission
{

void Nudge::Begin(const NudgePlan& Plan)
{
	NudgePlan Sanitised;

	Sanitised.First = NudgeIsFinite(Plan.First) ? Plan.First : NudgePlan{}.First;
	Sanitised.Again = NudgeIsFinite(Plan.Again) ? Plan.Again : NudgePlan{}.Again;
	Sanitised.NearerCm = NudgeIsFinite(Plan.NearerCm) ? Plan.NearerCm : NudgePlan{}.NearerCm;
	Sanitised.Walking = NudgeIsFinite(Plan.Walking) ? Plan.Walking : NudgePlan{}.Walking;
	Sanitised.Levels = Plan.Levels;

	if (Sanitised.First < 1.0)
	{
		Sanitised.First = 1.0;
	}
	if (Sanitised.Again < 1.0)
	{
		Sanitised.Again = 1.0;
	}
	if (Sanitised.NearerCm < 1.0)
	{
		Sanitised.NearerCm = 1.0;
	}
	if (Sanitised.Walking < 0.0)
	{
		Sanitised.Walking = 0.0;
	}
	if (Sanitised.Walking > 1.0)
	{
		Sanitised.Walking = 1.0;
	}
	if (Sanitised.Levels < 1)
	{
		Sanitised.Levels = 1;
	}
	if (Sanitised.Levels > 5)
	{
		Sanitised.Levels = 5;
	}

	m_Plan = Sanitised;
	m_StepId = 0;
	m_HasStep = false;
	m_Waiting = 0.0;
	m_Level = 0;
	m_Nearest = -1.0;
}

void Nudge::Step(int Id)
{
	if (m_HasStep && Id == m_StepId)
	{
		return;
	}

	m_HasStep = true;
	m_StepId = Id;
	m_Waiting = 0.0;
	m_Level = 0;
	m_Nearest = -1.0;
}

void Nudge::Did()
{
	m_Waiting = 0.0;
}

int Nudge::Tick(double Dt, double GoalCm, double SpeedCmS, bool bBusy)
{
	if (!NudgeIsFinite(Dt) || Dt <= 0.0)
	{
		return 0;
	}

	const double ClampedDt = Dt > 1.0 ? 1.0 : Dt;

	if (bBusy)
	{
		return 0;
	}

	if (NudgeIsFinite(GoalCm) && GoalCm >= 0.0)
	{
		if (m_Nearest < 0.0)
		{
			m_Nearest = GoalCm;
		}
		else if (GoalCm <= m_Nearest - m_Plan.NearerCm)
		{
			m_Nearest = GoalCm;
			m_Waiting = 0.0;
		}
	}

	const double Speed = NudgeIsFinite(SpeedCmS) ? SpeedCmS : 0.0;
	const bool bWalking = std::fabs(Speed) > 50.0;

	if (bWalking)
	{
		m_Waiting += ClampedDt * m_Plan.Walking;
	}
	else
	{
		m_Waiting += ClampedDt;
	}

	if (m_Level < m_Plan.Levels)
	{
		const double Threshold = (m_Level == 0) ? m_Plan.First : m_Plan.Again;
		if (m_Waiting >= Threshold - 0.000000001)
		{
			++m_Level;
			m_Waiting = 0.0;
			return m_Level;
		}
	}

	return 0;
}

double Nudge::GetWaiting() const
{
	return m_Waiting;
}

int Nudge::GetLevel() const
{
	return m_Level;
}

double Nudge::GetNearest() const
{
	return m_Nearest;
}

} // namespace TD::Mission
