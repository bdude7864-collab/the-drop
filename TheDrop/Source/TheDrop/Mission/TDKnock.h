// THE DROP - things one can knock on with a hammer before one hangs one's life on them. Knocking tells, only the pull proves. Plain C++, tested offline (test_mission23.cpp).
#pragma once

#include <vector>

namespace TD::Mission::Knock
{
enum class Answer { Rings, Sounds, Thuds, Hollow };      // iron that holds; whole stone or wood; rotten; nothing behind it
const char* Caption(Answer A);                           // for whoever does not hear it

struct Thing
{
	Answer Says = Answer::Sounds;
	double Holds = 20.0;         // kN
	bool bRolls = false;         // it is strong enough, but it comes along until something lies behind its wheel
};

enum class Pull { Holds, Gives, Rolls };
constexpr double HardPull = 3.0; // kN: a man of 80 kg who throws himself back on a rope, twice

Pull Try(const Thing& It, bool bChocked, double Load = HardPull);

// What he has tied the rope to, and which of it he has tried.
class Set
{
public:
	enum class State { Free, Tied, Proven, Gone };

	explicit Set(std::vector<Thing> InThings) : Things(static_cast<std::vector<Thing>&&>(InThings)), Now(Things.size(), State::Free), Stones(Things.size(), false) {}

	Answer HitIt(int I);                      // and it counts as knocked on
	bool Tie(int I);                          // false: nothing left there to tie to
	void Untie(int I);
	void Chock(int I);
	Pull TryIt(int I);                        // only what is tied can be tried; Gives: it is gone for good
	State Get(int I) const { return Has(I) ? Now[static_cast<size_t>(I)] : State::Gone; }
	bool IsChocked(int I) const { return Has(I) && Stones[static_cast<size_t>(I)]; }
	bool HasHit(int I) const;
	int Tied() const;
	int Proven() const;
	bool IsGood() const { return Proven() >= 2 && Tied() == Proven(); }      // two that hold, and nothing on the rope that he has not tried

private:
	bool Has(int I) const { return I >= 0 && I < static_cast<int>(Things.size()); }

	std::vector<Thing> Things;
	std::vector<State> Now;
	std::vector<bool> Stones;
	std::vector<int> Hits;
};
}  // namespace TD::Mission::Knock
