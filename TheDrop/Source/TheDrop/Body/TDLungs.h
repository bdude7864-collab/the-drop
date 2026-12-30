// THE DROP - breath, held and lost, and what dead air does to somebody. Without oxygen nobody feels that anything is missing: breath comes quicker, the head aches, the edges of
// the picture go, and then the legs. Plain C++17, no Unreal headers (tested offline).
#pragma once

namespace TD::Body
{
struct LungsPlan
{
	double Holds = 42.0;       // s on one breath, at rest
	double Fills = 6.0;        // s of good air until they are full again
	double Gasp = 7.0;         // when he cannot hold it any longer: as much of what is there as in so many seconds
	double Least = 0.10;       // of the air may be dead without anything happening
	double Bad = 0.45;         // so much more of it...
	double Faints = 60.0;      // ...and he goes down after so many seconds
	double Clears = 40.0;      // s in good air until nothing is left of it
};

struct LungsNow
{
	double Share = 0.0;        // of the air at his mouth that is dead, 0 to 1
	double Work = 0.0;         // 0: stands, 1: drags somebody
	double Fear = 0.0;         // 0 to 1
	bool bHolds = false;       // his breath
};

class Lungs
{
public:
	void Begin(const LungsPlan& Plan);
	void Tick(double Dt, const LungsNow& Now);
	void Give(double Dose);                                // so much of it at once, for somebody who has been in it already

	double GetBreath() const { return m_Breath; }          // 1: full, 0: he has to breathe
	double GetDose() const { return m_Dose; }              // 1: he is down
	bool IsHolding() const { return m_Holding; }
	double GetRate() const;                                // breaths a minute
	double GetDim() const;                                 // how far the picture closes in, 0 to 1
	double GetPace() const;                                // how much of his pace is left, 0.45 to 1
	bool TakeGasp();                                       // true once each time: he could not hold it any longer
	bool TakeDown();                                       // true once: he goes down

private:
	double Rise(double Share) const;                       // of the dose, a second

	LungsPlan m_Plan;
	double m_Breath = 1.0, m_Dose = 0.0, m_Work = 0.0, m_Fear = 0.0;
	bool m_Holding = false, m_Must = false, m_Gasped = false, m_Down = false, m_Told = false;
};
}  // namespace TD::Body
