// THE DROP - decides when something small happens around him: a stone, a groan in the rock, a knock far away. Plain C++17, no Unreal headers (tested offline).
#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

namespace TD::World
{
struct PaceKind                        // one kind of small thing
{
	double LeastGap = 40.0;            // s between two of this kind, at least
	double Weight = 1.0;               // how often it is chosen against the others, 0: never
	double LeastCalm = 0.0;            // only when he is at least this calm, 0 to 1
	int Most = 0;                      // how many of it at most, 0: no limit
};

struct PacePlan
{
	double FirstAfter = 20.0;          // s until the first thing may happen
	double ShortGap = 12.0;            // s between two things of any kind while he is calm, about
	double LongGap = 45.0;             // s when he is as frightened as can be, about
	double Spread = 0.5;               // 0: exactly these, 1: very different from each other
	std::uint32_t Seed = 1;
};

class Pace
{
public:
	void Begin(const PacePlan& Plan, const std::vector<PaceKind>& Kinds);
	int Tick(double Dt, double Fright, bool bBusy);    // which kind happens now, -1: nothing
	void Happened(std::size_t Kind);                   // one of this kind has happened without us
	double GetToNext() const;                          // s until the next thing may happen
	double GetCalm() const;                            // 0 to 1: frightened at once, calm again in twenty seconds
	int GetCount(std::size_t Kind) const;              // how many of it so far
	double GetSince(std::size_t Kind) const;           // s since the last of it, -1: none so far

private:
	struct KindState
	{
		int Count = 0;
		double Since = 0.0;
		bool Ever = false;
	};

	std::vector<PaceKind> m_Kinds;
	std::vector<KindState> m_States;
	double m_ShortGap = 0.0;
	double m_LongGap = 0.0;
	double m_Spread = 0.0;
	double m_Calm = 1.0;
	double m_Clock = 0.0;
	std::uint64_t m_State = 1;
	int m_LastKind = -1;

	double Draw();
};
} // namespace TD::World
