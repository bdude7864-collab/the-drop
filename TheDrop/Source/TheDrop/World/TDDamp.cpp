// THE DROP - blackdamp, see the header.
#include "TDDamp.h"

#include <algorithm>
#include <cmath>

namespace TD::World
{
void Damp::Begin(const DampPlan& Plan)
{
	m_Plan = Plan;
	m_Plan.Edge = (std::max)(m_Plan.Edge, 0.01);
	m_Level = (std::clamp)(Plan.Level, 0.0, Plan.Spill);
	m_Held = Volume(m_Level);
	m_Edge = m_Plan.Edge;
}

double Damp::Volume(double Level) const
{
	double V = 0.0;
	for (std::size_t I = 1; I < m_Plan.Floor.size(); ++I)
	{
		const double L = m_Plan.Floor[I].first - m_Plan.Floor[I - 1].first;
		const double A = Level - m_Plan.Floor[I - 1].second, B = Level - m_Plan.Floor[I].second;      // how deep it is at both ends
		if (L <= 0.0 || (A <= 0.0 && B <= 0.0)) { continue; }
		if (A >= 0.0 && B >= 0.0) { V += L * (A + B) * 0.5; continue; }
		const double Deep = (std::max)(A, B), Dry = (std::min)(A, B);
		V += L * Deep / (Deep - Dry) * Deep * 0.5;                                                     // a wedge up to where it ends
	}
	return V * m_Plan.Width;
}

void Damp::Tick(double Dt, double Fan, bool bWayOut, double Wades)
{
	if (!(Dt > 0.0)) { return; }
	// what a fan takes away is what it pushes out: good air in, bad air out, less and less of it the lower it stands
	const double Goes = Fan > 0.0 && bWayOut ? Fan * (std::clamp)(m_Level / 0.45, 0.12, 1.0) : 0.0;
	m_Held = (std::clamp)(m_Held + (m_Plan.Leak - Goes) * Dt, 0.0, Volume((std::min)(m_Plan.Spill, 50.0)));
	double Low = 0.0, High = (std::min)(m_Plan.Spill, 50.0);
	for (int I = 0; I < 40; ++I)
	{
		const double Mid = 0.5 * (Low + High);
		(Volume(Mid) < m_Held ? Low : High) = Mid;
	}
	m_Level = 0.5 * (Low + High);
	const double Stirred = m_Plan.Edge + (Fan > 0.0 ? (bWayOut ? 0.05 : 0.55) : 0.0) + 0.05 * (std::clamp)(Wades, 0.0, 1.0);
	const double Takes = Stirred > m_Edge ? 7.0 : 35.0;                                                // s
	m_Edge += (Stirred - m_Edge) * (1.0 - std::exp(-Dt / Takes));
}

double Damp::ShareAt(double Height) const
{
	if (m_Held <= 1.0e-6) { return m_Plan.Thin; }
	const double Way = (Height - m_Level) / m_Edge;
	return m_Plan.Thin + (m_Plan.Core - m_Plan.Thin) / (1.0 + std::exp((std::clamp)(Way, -60.0, 60.0)));
}

double Damp::FloorAt(double Along) const
{
	if (m_Plan.Floor.empty()) { return 0.0; }
	if (Along <= m_Plan.Floor.front().first) { return m_Plan.Floor.front().second; }
	for (std::size_t I = 1; I < m_Plan.Floor.size(); ++I)
	{
		if (Along > m_Plan.Floor[I].first) { continue; }
		const double L = m_Plan.Floor[I].first - m_Plan.Floor[I - 1].first;
		const double T = L > 0.0 ? (Along - m_Plan.Floor[I - 1].first) / L : 1.0;
		return m_Plan.Floor[I - 1].second + T * (m_Plan.Floor[I].second - m_Plan.Floor[I - 1].second);
	}
	return m_Plan.Floor.back().second;
}

double Damp::Oxygen(double Share) { return 20.9 * (1.0 - (std::clamp)(Share, 0.0, 1.0)); }
double Damp::CarbonDioxide(double Share) { return 0.04 + 13.0 * (std::clamp)(Share, 0.0, 1.0); }
bool Damp::Burns(double Share) { return Oxygen(Share) > 16.5; }
}  // namespace TD::World
