// THE DROP - a place to spend the night in, and what is wrong with it, as plain logic (no engine types), so it can be tested. Below ground three things kill a camp: what
// hangs over it, the water that comes while everybody sleeps, and having only one way out. A place shows all three to whoever looks up, down and back. Nothing forbids a
// bad one: it answers for itself, in good time for picking the bag up again.
#pragma once

#include <string>
#include <vector>

namespace TD::Mission::Camp
{
struct Site
{
	std::string Name;              // "under the awning"
	double Loose = 0.0;            // 0 to 1: how ready what hangs above it is to come down
	double Line = -1.0;            // cm: up to here water has stood, as the wall shows; below nought: never
	int Ways = 2;                  // ways to leave
	double Wind = 0.0;             // m/s: what goes through it
};

enum class Fault { None, Overhead, Water, Trap, Wind };

struct Limits
{
	double Loose = 0.25;           // more than this comes down sooner or later
	double Line = 0.0;             // cm: any line at all is one too many
	int Ways = 2;
	double Wind = 2.5;             // m/s: nobody sleeps in more, and a stove does not burn in it
};

// What is wrong with it, the gravest first.
std::vector<Fault> Judge(const Site& S, const Limits& L = Limits());
bool WillDo(const Site& S, const Limits& L = Limits());

// Which way one has to look to see it: up, at the floor, or back the way one came. Wind is felt.
enum class Look { Up, Floor, Back, Nowhere };
Look WhereToSee(Fault F);

// Somebody has put the bag down in a place. It answers after a while: a trickle of grit, a wet edge that creeps nearer. It gets clearer, and it never does worse than that
// before there was time to go.
class Waiting
{
public:
	explicit Waiting(double InFirst = 7.0, double InSecond = 16.0) : First(InFirst), Second(InSecond) {}

	void PutDown(const Site& S);
	void PickUp();
	// Returns 1 at the first sign, 2 when nobody can miss it any more, otherwise 0. Each of them once for every time the bag is put down.
	int Tick(double Dt);

	bool IsDown() const { return bDown; }
	bool HasSaidAll() const { return bDown && Given >= 2; }      // nobody can miss it any more
	Fault GetWorst() const { return Worst; }
	double GetFor() const { return For; }

private:
	double First, Second;
	bool bDown = false;
	Fault Worst = Fault::None;
	double For = 0.0;
	int Given = 0;
};
}  // namespace TD::Mission::Camp
