// THE DROP - blackdamp: air of old workings with the oxygen gone out of it, 13 parts in 100 carbon dioxide and the rest nitrogen. It is heavier than air, so it lies in a dip like
// water, it cannot be seen and does not smell, and it comes out when the barometer falls. How high it stands, how much of it there is at a height, and what a fan does to it.
// Plain C++17, no Unreal headers (tested offline).
#pragma once

#include <utility>
#include <vector>

namespace TD::World
{
struct DampPlan
{
	std::vector<std::pair<double, double>> Floor;   // the dip: m along the drift, m over its deepest point
	double Width = 1.7;                             // m
	double Core = 0.86;                             // how much of the air is blackdamp, down in it
	double Thin = 0.012;                            // and everywhere else down here
	double Edge = 0.06;                             // m, how sharp its surface is when nobody stirs it
	double Level = 1.2;                             // m over the deepest point
	double Leak = 0.0;                              // m3 a second that come out of the old workings
	double Spill = 1.0e6;                           // m over the deepest point: there it runs off
};

class Damp
{
public:
	void Begin(const DampPlan& Plan);
	// Fan: m3 of good air a second that are blown in at the bottom. bWayOut: what is down there can go somewhere. Without that the fan only stirs it up. Wades: 0 to 1, somebody walks through it
	void Tick(double Dt, double Fan, bool bWayOut, double Wades);
	void SetLeak(double M3) { m_Plan.Leak = M3; }

	double GetLevel() const { return m_Level; }     // m over the deepest point
	double GetEdge() const { return m_Edge; }
	double ShareAt(double Height) const;            // of the air at this height (m over the deepest point) that is blackdamp, 0 to 1
	double FloorAt(double Along) const;             // m over the deepest point
	double Volume(double Level) const;              // m3 of dip under this level

	static double Oxygen(double Share);             // per cent
	static double CarbonDioxide(double Share);      // per cent
	static bool Burns(double Share);                // a candle

private:
	DampPlan m_Plan;
	double m_Level = 0.0;
	double m_Held = 0.0;                            // m3 of it in the dip
	double m_Edge = 0.06;
};
}  // namespace TD::World
