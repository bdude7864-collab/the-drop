// THE DROP - breath, see the header.
#include "TDLungs.h"

#include <algorithm>
#include <cmath>

namespace TD::Body
{
void Lungs::Begin(const LungsPlan& Plan)
{
	*this = Lungs();
	m_Plan = Plan;
}

double Lungs::Rise(double Share) const
{
	return std::pow((std::max)(0.0, Share - m_Plan.Least) / m_Plan.Bad, 2.2) / m_Plan.Faints;
}

void Lungs::Give(double Dose) { m_Dose = (std::clamp)(m_Dose + Dose, 0.0, 1.0); }

void Lungs::Tick(double Dt, const LungsNow& Now)
{
	if (!(Dt > 0.0)) { return; }
	m_Work = (std::clamp)(Now.Work, 0.0, 1.0);
	m_Fear = (std::clamp)(Now.Fear, 0.0, 1.0);
	const double Share = (std::clamp)(Now.Share, 0.0, 1.0);
	if (m_Must && m_Breath > 0.2) { m_Must = false; }                          // a breath or two first, then he can hold it again
	m_Holding = Now.bHolds && !m_Must;
	if (m_Holding)
	{
		m_Breath -= Dt * (1.0 + 1.6 * m_Work + 0.5 * m_Fear) / m_Plan.Holds;
		if (m_Breath <= 0.0)
		{
			m_Breath = 0.0;
			m_Holding = false;
			m_Must = m_Gasped = true;
			m_Dose += Rise(Share) * m_Plan.Gasp;
		}
	}
	else
	{
		// dead air fills the lungs as well, but not with anything he could hold his breath on
		m_Breath = (std::min)(1.0, m_Breath + Dt / m_Plan.Fills * (1.0 - 0.9 * Share));
		if (Share > m_Plan.Least) { m_Dose += Rise(Share) * Dt; }
	}
	if (m_Holding || Share <= m_Plan.Least) { m_Dose -= m_Holding ? 0.0 : Dt / m_Plan.Clears; }
	m_Dose = (std::clamp)(m_Dose, 0.0, 1.0);
	if (m_Dose >= 1.0 && !m_Told) { m_Down = m_Told = true; }
	if (m_Dose < 0.6) { m_Told = false; }
}

double Lungs::GetRate() const
{
	if (m_Holding) { return 0.0; }
	return 13.0 + 11.0 * m_Work + 7.0 * m_Fear + 16.0 * (std::min)(1.0, m_Dose * 1.6) + 12.0 * (1.0 - m_Breath);
}

double Lungs::GetDim() const
{
	const double Air = m_Holding ? (std::clamp)((0.35 - m_Breath) / 0.35, 0.0, 1.0) * 0.55 : 0.0;
	return (std::clamp)((std::max)(Air, (m_Dose - 0.3) / 0.7), 0.0, 1.0);
}

double Lungs::GetPace() const { return 1.0 - 0.55 * (std::clamp)((m_Dose - 0.25) / 0.75, 0.0, 1.0); }

bool Lungs::TakeGasp()
{
	const bool bWas = m_Gasped;
	m_Gasped = false;
	return bWas;
}

bool Lungs::TakeDown()
{
	const bool bWas = m_Down;
	m_Down = false;
	return bWas;
}
}  // namespace TD::Body
