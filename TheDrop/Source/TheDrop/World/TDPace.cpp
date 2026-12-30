// THE DROP - see TDPace.h. Written by Qwen 3.8 27b to our header and rules on Dec 23, 2026; tests: unreal/RopeTests/test_pace.cpp.
#include "TDPace.h"

#include <cmath>

namespace TD::World
{
namespace
{
constexpr double PaceEps = 0.000000001;
constexpr std::uint64_t PaceModulo = 2147483647ULL;
constexpr std::uint64_t PaceMultiplier = 48271ULL;
} // namespace

double Pace::Draw()
{
	m_State = (m_State * PaceMultiplier) % PaceModulo;
	return static_cast<double>(m_State) / static_cast<double>(PaceModulo);
}

void Pace::Begin(const PacePlan& Plan, const std::vector<PaceKind>& Kinds)
{
	double FirstAfter = Plan.FirstAfter;
	double ShortGap = Plan.ShortGap;
	double LongGap = Plan.LongGap;
	double Spread = Plan.Spread;
	std::uint32_t Seed = Plan.Seed;

	if (!std::isfinite(FirstAfter)) FirstAfter = 20.0;
	if (!std::isfinite(ShortGap)) ShortGap = 12.0;
	if (!std::isfinite(LongGap)) LongGap = 45.0;
	if (!std::isfinite(Spread)) Spread = 0.5;

	if (FirstAfter < 0.0) FirstAfter = 0.0;
	if (ShortGap < 0.5) ShortGap = 0.5;
	if (LongGap < ShortGap) LongGap = ShortGap;
	if (Spread < 0.0) Spread = 0.0;
	if (Spread > 1.0) Spread = 1.0;

	m_Kinds.clear();
	m_States.clear();
	m_Kinds.reserve(Kinds.size());
	m_States.reserve(Kinds.size());

	for (std::size_t i = 0; i < Kinds.size(); ++i)
	{
		double LeastGap = Kinds[i].LeastGap;
		double Weight = Kinds[i].Weight;
		double LeastCalm = Kinds[i].LeastCalm;
		int Most = Kinds[i].Most;

		if (!std::isfinite(LeastGap)) LeastGap = 40.0;
		if (!std::isfinite(Weight)) Weight = 1.0;
		if (!std::isfinite(LeastCalm)) LeastCalm = 0.0;

		if (LeastGap < 0.0) LeastGap = 0.0;
		if (Weight < 0.0) Weight = 0.0;
		if (LeastCalm < 0.0) LeastCalm = 0.0;
		if (LeastCalm > 1.0) LeastCalm = 1.0;
		if (Most < 0) Most = 0;

		m_Kinds.push_back({ LeastGap, Weight, LeastCalm, Most });
		m_States.push_back(KindState{});
	}

	m_ShortGap = ShortGap;
	m_LongGap = LongGap;
	m_Spread = Spread;
	m_Calm = 1.0;
	m_Clock = FirstAfter;
	m_LastKind = -1;

	if (static_cast<std::uint64_t>(Seed) % PaceModulo == 0ULL)
		m_State = 1ULL;
	else
		m_State = static_cast<std::uint64_t>(Seed);
}

int Pace::Tick(double Dt, double Fright, bool bBusy)
{
	if (!std::isfinite(Dt) || Dt <= 0.0) return -1;
	if (Dt > 1.0) Dt = 1.0;

	if (!std::isfinite(Fright)) Fright = 0.0;
	if (Fright < 0.0) Fright = 0.0;
	if (Fright > 1.0) Fright = 1.0;

	const double Goal = 1.0 - Fright;
	if (Goal < m_Calm)
	{
		m_Calm = Goal;
	}
	else if (Goal > m_Calm)
	{
		m_Calm += 0.05 * Dt;
		if (m_Calm > Goal) m_Calm = Goal;
	}

	for (auto& st : m_States)
	{
		if (st.Ever) st.Since += Dt;
	}

	m_Clock -= Dt;

	if (bBusy && m_Clock < 3.0)
	{
		m_Clock = 3.0;
		return -1;
	}

	if (m_Clock > PaceEps) return -1;

	std::vector<int> candidates;
	candidates.reserve(m_Kinds.size());

	for (std::size_t i = 0; i < m_Kinds.size(); ++i)
	{
		const PaceKind& kind = m_Kinds[i];
		const KindState& st = m_States[i];

		if (kind.Weight <= 0.0) continue;
		if (kind.Most != 0 && st.Count >= kind.Most) continue;
		if (st.Ever && st.Since < kind.LeastGap - PaceEps) continue;
		if (m_Calm < kind.LeastCalm - PaceEps) continue;

		candidates.push_back(static_cast<int>(i));
	}

	if (candidates.empty())
	{
		m_Clock = 1.0;
		return -1;
	}

	double Sum = 0.0;
	for (int idx : candidates)
	{
		double w = m_Kinds[static_cast<std::size_t>(idx)].Weight;
		if (idx == m_LastKind) w *= 0.5;
		Sum += w;
	}

	const double u = Draw();
	const double Threshold = u * Sum;
	double Accum = 0.0;
	int Chosen = candidates.back();

	for (int idx : candidates)
	{
		double w = m_Kinds[static_cast<std::size_t>(idx)].Weight;
		if (idx == m_LastKind) w *= 0.5;
		Accum += w;
		if (Accum > Threshold)
		{
			Chosen = idx;
			break;
		}
	}

	KindState& chosenState = m_States[static_cast<std::size_t>(Chosen)];
	chosenState.Count += 1;
	chosenState.Ever = true;
	chosenState.Since = 0.0;
	m_LastKind = Chosen;

	const double v = Draw();
	const double Base = m_ShortGap + (m_LongGap - m_ShortGap) * (1.0 - m_Calm);
	const double Multiplier = 1.0 + m_Spread * (2.0 * v - 1.0);
	double NewClock = Base * Multiplier;
	if (NewClock < 0.5) NewClock = 0.5;
	m_Clock = NewClock;

	return Chosen;
}

void Pace::Happened(std::size_t Kind)
{
	if (Kind >= m_Kinds.size()) return;

	KindState& st = m_States[Kind];
	st.Count += 1;
	st.Ever = true;
	st.Since = 0.0;
	m_LastKind = static_cast<int>(Kind);

	if (m_Clock < m_ShortGap) m_Clock = m_ShortGap;
}

double Pace::GetToNext() const
{
	if (!std::isfinite(m_Clock) || m_Clock < 0.0) return 0.0;
	return m_Clock;
}

double Pace::GetCalm() const
{
	if (!std::isfinite(m_Calm)) return 0.0;
	if (m_Calm < 0.0) return 0.0;
	if (m_Calm > 1.0) return 1.0;
	return m_Calm;
}

int Pace::GetCount(std::size_t Kind) const
{
	if (Kind >= m_Kinds.size()) return 0;
	return m_States[Kind].Count;
}

double Pace::GetSince(std::size_t Kind) const
{
	if (Kind >= m_Kinds.size()) return -1.0;
	return m_States[Kind].Ever ? m_States[Kind].Since : -1.0;
}
} // namespace TD::World
