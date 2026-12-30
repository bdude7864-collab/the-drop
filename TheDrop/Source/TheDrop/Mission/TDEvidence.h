// THE DROP - what they can prove, as plain logic (no engine types), so it can be tested. A thing that was only copied by hand is worth less than a picture of it. The line of
// text goes into the save and is read again in the later acts.
#pragma once

#include <array>
#include <string>

namespace TD::Mission::Evidence
{
// The inspector's report, its last page, what was pressed through from the one that is gone, the plan, the tally board, the names.
enum class Item { Pages, Last, Pressed, Plan, Tallies, Names };
constexpr int Items = 6;
enum class Worth { None, Copied, Photographed };

class Set
{
public:
	void Give(Item I, Worth W);                                       // never makes it worse than it was
	Worth Get(Item I) const { return Has[static_cast<int>(I)]; }
	bool Is(Item I) const { return Get(I) != Worth::None; }
	int Count() const;
	bool TheyKnew() const { return Is(Item::Last) && Is(Item::Pressed); }          // the city was told, and by whom
	bool TheyLied() const { return Is(Item::Tallies) && Is(Item::Names); }         // there were men below
	bool HoldsUp() const;                                             // both, and all four of them pictures: nobody can talk that away
	std::string Write() const;
	static Set Read(const std::string& Line);                         // what makes no sense is left out

private:
	std::array<Worth, Items> Has{};
};

const char* Name(Item I);
}  // namespace TD::Mission::Evidence
