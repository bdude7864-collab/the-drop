// THE DROP - a shout into the dark, and what comes back: how long it takes from which wall, how loud it still is, and what a count of seconds makes in metres. No engine types: tested in
// RopeTests/test_echo.cpp. Used in mission 3.4.
#pragma once

#include <vector>

namespace TD::Mission
{
double SoundSpeed(double Celsius);                      // m/s

struct Wall
{
	double Away = 10.0;          // m
	double Big = 100.0;          // m2 that look towards him
	double Hard = 0.9;           // 1 bare rock, 0.3 clay
};

struct Return
{
	double After = 0.0;          // s
	double Loud = 0.0;           // 1: a bare wall at ten metres
	double Dull = 0.0;           // 0 to 1: the air keeps the high notes
};

// What he hears after a shout, the earliest first; what comes back within a twentieth of a second is part of the shout, and what is too faint is not there.
std::vector<Return> Echoes(const std::vector<Wall>& Walls, double Celsius);

// The count: he shouts, and says when it has come back.
class Count
{
public:
	void Shout() { Clock = 0.0; bRuns = true; }
	void Tick(double Dt) { if (bRuns) { Clock += Dt; } }
	double Stop();                                       // s; 0 if nobody has shouted
	bool IsRunning() const { return bRuns; }
	double GetClock() const { return Clock; }

private:
	double Clock = 0.0;
	bool bRuns = false;
};

double Metres(double Seconds, double Celsius);           // there and back
enum class Ear { Right, Near, Wrong };                   // within six per cent, within twenty, or he has counted something else
Ear Heard(double Counted, double True);
}  // namespace TD::Mission
