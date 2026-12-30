// THE DROP - what a hand on a rope feels of the man who is on it, and the way he takes down a hundred and forty metres with one good leg, as plain logic (no engine types). It hums while he
// slides, it nods when he stands up in his foot loop, and when he only hangs there is nothing.
#pragma once

#include <cstddef>
#include <vector>

namespace TD::Feel
{
enum class Does
{
	Waits,       // he has not gone yet
	Slides,
	Stands,      // once up in the loop and down again
	Hangs,
	Off          // his weight has gone from it
};

struct Beat
{
	Does What = Does::Hangs;
	double Seconds = 1.0;
	double To = 0.0;             // m under the sill at its end
};

constexpr double RebelayAt = 14.0, KnotAt = 84.0, FloorAt = 140.0;      // m under the sill

class WayDown
{
public:
	void Begin();                                   // over the sill
	void Begin(const std::vector<Beat>& Other);
	void Tick(double Dt);
	void SkipTo(double Down);                       // as if he had got that far

	Does GetDoes() const;
	double GetDown() const { return Down; }         // m under the sill
	double GetSpeed() const { return Speed; }       // m/s, down
	double GetHum() const;                          // 0 to 1
	double GetNod() const;                          // 0 to 1, one hump for each time he stands up
	double GetStill() const { return Still; }       // s that nothing has moved on it
	bool HasGone() const { return bGone; }
	bool IsAtRebelay() const { return bGone && Down > RebelayAt - 0.8 && Down < RebelayAt + 1.0; }
	bool IsAtKnot() const { return bGone && Down > KnotAt - 0.9 && Down < KnotAt + 0.6; }
	bool IsPastKnot() const { return bGone && Down >= KnotAt + 0.6; }
	bool IsDown() const { return bGone && At >= Way.size(); }

private:
	std::vector<Beat> Way;
	std::size_t At = 0;
	double In = 0.0;                                // s into the beat
	double From = 0.0, Down = 0.0, Speed = 0.0, Still = 0.0;
	bool bGone = false;
};

std::vector<Beat> TheosWay();
}  // namespace TD::Feel
