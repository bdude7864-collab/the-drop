// THE DROP - from bolt to bolt on two slings, see the header.
#include "TDTraverse.h"

#include <algorithm>
#include <cmath>

namespace TD::Rope
{
constexpr double Traverse::Sling[2];

Traverse::Traverse(std::vector<double> InBolts, std::vector<Slick> InSlicks, double InEnd) : Bolts(std::move(InBolts)), Slicks(std::move(InSlicks)), End(std::max(0.5, InEnd))
{
	std::sort(Bolts.begin(), Bolts.end());
	Begin();
}

void Traverse::Begin()
{
	X = 0.0;
	On[0] = On[1] = Bolts.empty() ? -1 : 0;
	Goes[0] = Goes[1] = -1;
	Hand = Hand0 = Hand1 = Sliding = 0.0;
}

double Traverse::GetReach(bool bOnward) const
{
	double Way = bOnward ? End : 0.0;
	for (int S = 0; S < 2; ++S)
	{
		const bool bIsOn = On[S] >= 0 && (S == 0 ? Hand0 : Hand1) <= 0.0;
		if (!bIsOn) { continue; }
		const double At = Bolts[static_cast<size_t>(On[S])];
		Way = bOnward ? std::min(Way, At + Sling[S]) : std::max(Way, At - Sling[S]);
	}
	return Way;
}

int Traverse::GetNext() const
{
	const int Last = std::min(On[0], On[1]);
	const int Far = std::max(On[0], On[1]);
	// first the second hook follows the first one, then the first goes on
	const int Want = Last < Far ? Far : Far + 1;
	return Want < static_cast<int>(Bolts.size()) && std::fabs(Bolts[static_cast<size_t>(Want)] - X) <= Reaches ? Want : -1;
}

int Traverse::GetPast() const
{
	return static_cast<int>(std::count_if(Bolts.begin(), Bolts.end(), [this](double B) { return B < X - 0.05; }));
}

bool Traverse::IsOnSlick() const
{
	return std::any_of(Slicks.begin(), Slicks.end(), [this](const Slick& S) { return X >= S.From && X <= S.To; });
}

bool Traverse::Move(bool bBoth)
{
	const int Far = std::max(On[0], On[1]);
	const int Want = bBoth ? Far + 1 : GetNext();
	if (Hand > 0.0 || Want < 0 || Want >= static_cast<int>(Bolts.size()) || std::fabs(Bolts[static_cast<size_t>(Want)] - X) > Reaches) { return false; }
	if (bBoth)
	{
		Goes[0] = Goes[1] = Want;
		Hand = Hand0 = Hand1 = 1.35 * HandTime;
		return true;
	}
	const int S = On[0] <= On[1] ? 0 : 1;            // the one that hangs farther back
	Goes[S] = Want;
	Hand = HandTime;
	(S == 0 ? Hand0 : Hand1) = HandTime;
	return true;
}

Foot Traverse::Tick(double Dt, double Pace)
{
	if (Dt <= 0.0) { return Foot::Stands; }
	if (Hand > 0.0)
	{
		Hand -= Dt;
		Hand0 -= Dt;
		Hand1 -= Dt;
		if (Hand <= 0.0)
		{
			for (int S = 0; S < 2; ++S)
			{
				if (Goes[S] >= 0) { On[S] = Goes[S]; }
				Goes[S] = -1;
			}
			Hand = Hand0 = Hand1 = 0.0;
		}
	}
	const double Was = X;
	X = std::clamp(X + Pace * Dt, std::min(X, GetReach(false)), std::max(X, GetReach(true)));
	X = std::clamp(X, 0.0, End);
	const double Went = std::fabs(X - Was) / Dt;
	// once he has hung there he sets his feet with care for a while
	Sliding = (Sliding < 0.0 || (IsOnSlick() && Went > Careful)) ? Sliding + Dt : 0.0;
	if (Sliding < 0.35) { return Foot::Stands; }
	Sliding = -2.4;
	return GetOn() > 0 ? Foot::Held : Foot::Gone;
}
}  // namespace TD::Rope
