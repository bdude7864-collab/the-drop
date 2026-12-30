// THE DROP - water that comes up in pulses: when, how high, and what one notices before. Plain C++17, no Unreal headers (tested offline).
#pragma once

#include <cstdint>

namespace TD::World
{
enum class FloodSign : std::uint8_t { None, Hush, Breath, Roar };

struct FloodPlan
{
	double BaseCm = 20.0;          // how high it stands between two pulses
	double PeakCm = 180.0;         // how high it comes, about
	double QuietMinutes = 18.0;    // from the end of one pulse (or from Begin) to the beginning of the next, about
	double RiseSeconds = 40.0;
	double CrestSeconds = 25.0;
	double FallSeconds = 240.0;
	double Spread = 0.2;           // 0: all alike, 1: very different from each other
	std::uint32_t Seed = 1;
};

class Flood
{
public:
	void Begin(const FloodPlan& Plan);
	void Tick(double Dt);                // seconds
	void Hold(bool bHold);               // somebody talks, or something else goes on: a new pulse waits
	void Bring(double InSeconds);        // the next pulse begins in so many seconds

	double GetLevel() const;             // cm
	double GetSpeed() const;             // cm per second at this moment: above 0 while it rises, below 0 while it falls
	FloodSign GetSign() const;
	double GetToNext() const;            // seconds until the next pulse begins to rise, 0 while one is on
	int GetPulses() const;               // how many have begun since Begin
	bool TakeStart();                    // true once for each pulse that has begun to rise
	bool TakeCrest();                    // true once for each pulse that has reached its height
	bool TakeEnd();                      // true once for each pulse that is over

private:
	enum class Phase : std::uint8_t { Quiet, Rise, Crest, Fall };

	double Draw();
	void EnterQuiet();
	void Advance();

	FloodPlan plan;                      // made safe
	std::uint64_t rngState = 1;
	Phase phase = Phase::Quiet;
	double phaseDuration = 6.0;
	double phaseElapsed = 0.0;
	double topCm = 20.0;
	bool held = false;
	int pulses = 0;
	int pendingStart = 0;
	int pendingCrest = 0;
	int pendingEnd = 0;
};
} // namespace TD::World
