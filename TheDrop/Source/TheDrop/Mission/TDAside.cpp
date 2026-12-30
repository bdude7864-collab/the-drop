// THE DROP - out of his way, see the header.
#include "TDAside.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission
{
void Aside::Begin(const AsidePlan& Plan)
{
	*this = Aside();
	m_Plan = Plan;
}

void Aside::Tick(double Dt, const AsideWorld& Now, const RoomAt& Room)
{
	if (!(Dt > 0.0)) { return; }
	const double V = std::hypot(Now.HimVX, Now.HimVY);
	const double DX = Now.HerX - Now.HimX, DY = Now.HerY - Now.HimY;
	bool bComes = false;
	if (V > m_Plan.Comes)
	{
		const double UX = Now.HimVX / V, UY = Now.HimVY / V;
		const double Along = DX * UX + DY * UY;                      // ahead of him
		const double Across = UX * DY - UY * DX;                     // to one side of his way, with the sign of m_Side
		bComes = Along > -30.0 && Along < (std::max)(m_Plan.Sees, V * m_Plan.Ahead) && std::fabs(Across) < m_Plan.Room;
		if (bComes)
		{
			// the way out to this side: how far it would be, and how much of it there is
			const auto Try = [&](int Side, double& Free)
			{
				const double Need = m_Plan.Room - Side * Across;
				Free = Room ? (std::clamp)(Room(-UY * Side, UX * Side, Need), 0.0, Need) : Need;
				return Free / Need;
			};
			double Free = 0.0;
			if (m_Side == 0)
			{
				const int Near = Across >= 0.0 ? 1 : -1;
				double Other = 0.0;
				const double Here = Try(Near, Free), There = Here > 0.95 ? 0.0 : Try(-Near, Other);
				m_Side = There > Here + 0.15 ? -Near : Near;
				if (m_Side != Near) { Free = Other; }
			}
			else { Try(m_Side, Free); }
			m_ToX = -UY * m_Side * Free;
			m_ToY = UX * m_Side * Free;
			m_Hold = m_Plan.Holds;
		}
	}
	if (!bComes)
	{
		m_Hold -= Dt;
		// not back into him if he has stopped where they stood
		if (m_Hold <= 0.0 && std::hypot(DX, DY) > m_Plan.Room) { m_ToX = m_ToY = 0.0; m_Side = 0; }
	}
	const double GoX = m_ToX - m_X, GoY = m_ToY - m_Y, Go = std::hypot(GoX, GoY);
	const double Step = (m_Side != 0 ? m_Plan.Out : m_Plan.Back) * Dt;
	const double Share = Go <= Step || Go < 1.0e-9 ? 1.0 : Step / Go;
	m_X += GoX * Share;
	m_Y += GoY * Share;
	// and wherever they are led meanwhile: not into a wall, and not on to a desk
	const double Off = std::hypot(m_X, m_Y);
	if (Off > 1.0 && Room)
	{
		const double Free = (std::clamp)(Room(m_X / Off, m_Y / Off, Off), 0.0, Off);
		m_X *= Free / Off;
		m_Y *= Free / Off;
	}
}
}  // namespace TD::Mission
