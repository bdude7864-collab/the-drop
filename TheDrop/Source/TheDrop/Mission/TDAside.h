// THE DROP - whoever goes along with him steps out of his way when he comes at them. Plain C++17, no Unreal headers (tested offline).
#pragma once

#include <functional>

namespace TD::Mission
{
struct AsidePlan
{
	double Room = 70.0;                // cm between the two of them, sideways, when he goes past
	double Sees = 160.0;               // cm, from here on they notice that he is coming
	double Ahead = 0.6;                // s, and at a run from further away: this much time
	double Comes = 50.0;               // cm/s, slower than this he is not on his way anywhere
	double Out = 210.0;                // cm/s, the step aside
	double Back = 80.0;                // cm/s, and back again
	double Holds = 0.7;                // s they stay aside after he has gone past
};

struct AsideWorld
{
	double HerX = 0.0, HerY = 0.0;     // cm, where they would stand if he were not coming
	double HimX = 0.0, HimY = 0.0;
	double HimVX = 0.0, HimVY = 0.0;   // cm/s
};

class Aside
{
public:
	// how far one can go from where they would stand, in this direction (a unit vector), if one wants to go that far
	using RoomAt = std::function<double(double DirX, double DirY, double Far)>;

	void Begin(const AsidePlan& Plan);
	void Tick(double Dt, const AsideWorld& Now, const RoomAt& Room);
	double GetX() const { return m_X; }        // cm, to be added to where they would stand
	double GetY() const { return m_Y; }
	bool IsAside() const { return m_Side != 0; }

private:
	AsidePlan m_Plan;
	double m_X = 0.0, m_Y = 0.0;
	double m_ToX = 0.0, m_ToY = 0.0;
	double m_Hold = 0.0;
	int m_Side = 0;                            // 1: to his left, -1: to his right
};
}  // namespace TD::Mission
