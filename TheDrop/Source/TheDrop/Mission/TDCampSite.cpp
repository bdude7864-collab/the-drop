// THE DROP - a place for a camp. See TDCampSite.h.
#include "TDCampSite.h"

#include <cmath>

namespace TD::Mission::Camp
{
std::vector<Fault> Judge(const Site& S, const Limits& L)
{
	std::vector<Fault> Out;
	if (S.Loose > L.Loose) { Out.push_back(Fault::Overhead); }
	if (S.Line >= L.Line) { Out.push_back(Fault::Water); }
	if (S.Ways < L.Ways) { Out.push_back(Fault::Trap); }
	if (S.Wind > L.Wind) { Out.push_back(Fault::Wind); }
	return Out;
}

bool WillDo(const Site& S, const Limits& L)
{
	return Judge(S, L).empty();
}

Look WhereToSee(Fault F)
{
	switch (F)
	{
	case Fault::Overhead: return Look::Up;
	case Fault::Water: return Look::Floor;
	case Fault::Trap: return Look::Back;
	default: return Look::Nowhere;
	}
}

void Waiting::PutDown(const Site& S)
{
	const std::vector<Fault> Wrong = Judge(S);
	bDown = true;
	Worst = Wrong.empty() ? Fault::None : Wrong.front();
	For = 0.0;
	Given = 0;
}

void Waiting::PickUp()
{
	bDown = false;
	For = 0.0;
	Given = 0;
}

int Waiting::Tick(double Dt)
{
	if (!bDown || !std::isfinite(Dt) || Dt <= 0.0) { return 0; }
	For += Dt;
	if (Worst == Fault::None) { return 0; }
	if (Given == 0 && For >= First) { return Given = 1; }
	if (Given == 1 && For >= Second) { return Given = 2; }
	return 0;
}
}  // namespace TD::Mission::Camp
