// THE DROP - see TDKnock.h.
#include "TDKnock.h"

#include <algorithm>

namespace TD::Mission::Knock
{
const char* Caption(Answer A)
{
	switch (A)
	{
	case Answer::Rings: return "(it rings)";
	case Answer::Sounds: return "(a short, hard knock)";
	case Answer::Thuds: return "(a dull thud)";
	case Answer::Hollow: return "(hollow)";
	}
	return "";
}

Pull Try(const Thing& It, bool bChocked, double Load)
{
	if (It.Holds < Load) { return Pull::Gives; }
	return It.bRolls && !bChocked ? Pull::Rolls : Pull::Holds;
}

Answer Set::HitIt(int I)
{
	if (!Has(I)) { return Answer::Hollow; }
	if (!HasHit(I)) { Hits.push_back(I); }
	return Things[static_cast<size_t>(I)].Says;
}

bool Set::HasHit(int I) const
{
	return std::find(Hits.begin(), Hits.end(), I) != Hits.end();
}

bool Set::Tie(int I)
{
	if (!Has(I) || Now[static_cast<size_t>(I)] == State::Gone) { return false; }
	if (Now[static_cast<size_t>(I)] == State::Free) { Now[static_cast<size_t>(I)] = State::Tied; }
	return true;
}

void Set::Untie(int I)
{
	if (Has(I) && Now[static_cast<size_t>(I)] != State::Gone) { Now[static_cast<size_t>(I)] = State::Free; }
}

void Set::Chock(int I)
{
	if (Has(I)) { Stones[static_cast<size_t>(I)] = true; }
}

Pull Set::TryIt(int I)
{
	if (!Has(I) || Now[static_cast<size_t>(I)] == State::Free || Now[static_cast<size_t>(I)] == State::Gone) { return Pull::Gives; }
	const Pull Is = Try(Things[static_cast<size_t>(I)], Stones[static_cast<size_t>(I)]);
	if (Is == Pull::Holds) { Now[static_cast<size_t>(I)] = State::Proven; }
	if (Is == Pull::Gives) { Now[static_cast<size_t>(I)] = State::Gone; }
	return Is;
}

int Set::Tied() const
{
	return static_cast<int>(std::count_if(Now.begin(), Now.end(), [](State S) { return S == State::Tied || S == State::Proven; }));
}

int Set::Proven() const
{
	return static_cast<int>(std::count(Now.begin(), Now.end(), State::Proven));
}
}  // namespace TD::Mission::Knock
