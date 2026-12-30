// THE DROP - what Lena Ward makes of him, see the header.
#include "TDTrust.h"

#include <algorithm>

namespace TD::Mission
{
void Trust::Begin(bool bDoorShut, bool bFloatsBack, int Timing) { Before = (bDoorShut ? 1 : -1) + (bFloatsBack ? 1 : 0) + (std::max)(-1, (std::min)(1, Timing)); }

void Trust::Hear(Word W)
{
	switch (W)
	{
	case Word::Fact:
	case Word::Right: ++Facts; break;
	case Word::Press: ++Pressed; break;
	case Word::Quiet: ++Silent; break;
	case Word::ShowTag: bTag = true; break;
	case Word::ShowGauge: bGauge = true; break;
	case Word::ShowGirl: bGirl = true; break;
	case Word::Enough: bEnough = true; break;
	}
}

// Silence is worth something twice; after that it is only somebody who does not speak.
int Trust::GetPoints() const { return Before + Facts + (std::min)(2, Silent) - Pressed + (bFebruary ? 1 : 0); }

std::string Trust::Left() const
{
	if (bEnough || GetShown() >= 2) { return ""; }
	return std::string(bTag ? "" : "T") + (bGauge ? "" : "G") + (bGirl ? "" : "N");
}

bool WordFromName(const std::string& Name, Word& Out)
{
	static const char* const Names[] = {"Fact", "Press", "Quiet", "ShowTag", "ShowGauge", "ShowGirl", "Enough", "Right"};
	for (int I = 0; I < 8; ++I)
	{
		if (Name == Names[I]) { Out = static_cast<Word>(I); return true; }
	}
	return false;
}
}  // namespace TD::Mission
