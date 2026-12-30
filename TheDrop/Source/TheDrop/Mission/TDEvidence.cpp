// THE DROP - what they can prove, see the header.
#include "TDEvidence.h"

#include <algorithm>

namespace TD::Mission::Evidence
{
namespace
{
const char* const Names[Items] = {"pages", "last", "pressed", "plan", "tallies", "names"};
}  // namespace

const char* Name(Item I) { return Names[static_cast<int>(I)]; }

void Set::Give(Item I, Worth W)
{
	Worth& Now = Has[static_cast<int>(I)];
	Now = (std::max)(Now, W);
}

int Set::Count() const { return static_cast<int>(std::count_if(Has.begin(), Has.end(), [](Worth W) { return W != Worth::None; })); }

bool Set::HoldsUp() const
{
	const auto Shot = [this](Item I) { return Get(I) == Worth::Photographed; };
	return Shot(Item::Last) && Shot(Item::Pressed) && Shot(Item::Tallies) && Shot(Item::Names);
}

std::string Set::Write() const
{
	std::string Out = "evidence";
	for (int I = 0; I < Items; ++I) { Out += std::string(";") + Names[I] + "=" + std::to_string(static_cast<int>(Has[I])); }
	return Out;
}

Set Set::Read(const std::string& Line)
{
	Set Out;
	if (Line.rfind("evidence", 0) != 0) { return Out; }
	for (int I = 0; I < Items; ++I)
	{
		const std::string Key = std::string(";") + Names[I] + "=";
		const std::size_t At = Line.find(Key);
		if (At == std::string::npos || At + Key.size() >= Line.size()) { continue; }
		const char C = Line[At + Key.size()];
		const std::size_t After = At + Key.size() + 1;
		if (C >= '0' && C <= '2' && (After == Line.size() || Line[After] == ';')) { Out.Has[I] = static_cast<Worth>(C - '0'); }
	}
	return Out;
}
}  // namespace TD::Mission::Evidence
