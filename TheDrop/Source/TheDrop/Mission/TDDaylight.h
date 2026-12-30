// THE DROP - what it was all worth. Four things that can be put on a table, and what follows from how many of them there are; and the last picture of the game: small lights that come up a wall after
// somebody has left a lamp on. Mission 4.6; no engine in here: unreal/RopeTests/test_daylight.cpp.
#pragma once

#include <string>
#include <vector>

namespace TD { namespace Daylight {

enum class Proof { Page = 0, Ring, Plate, Record, Count };                 // Harker's page of 1894; the core; DW-3 on his own film; eighteen months in a lunch box
enum class Ending { Charged, Sued, Delayed };

struct Brought
{
	bool bPage = false, bRing = false, bPlate = false, bRecord = true;      // the last one has been down her neck ever since: nobody can leave that behind
	bool bNames = false;                                                    // nineteen, in the rail of a chapel; they change nothing, and are said all the same
	bool Has(Proof P) const;
	int Count() const;
	Ending Which() const;                                                  // all four; two or three; one
};
const char* Name(Proof P);
const char* Name(Ending E);
bool Read(Brought& Into, const std::string& Words);                        // "page ring plate names", "full", "partial", "minimal"

// Lights on a wall, in the dark, a long way off. None of them is in a hurry; each comes from below, stops, and looks. They know about lamps.
struct Light
{
	double Across = 0.0, Up = 0.0;                                         // m on the wall
	double Bright = 0.0;                                                   // 0 to 1
};
class Wall
{
public:
	Wall(int Many, double WideM, double HighM, unsigned Seed);
	void Tick(double Dt);
	const std::vector<Light>& Lights() const { return Shown; }
	int Lit() const;
	double Clock() const { return Time; }
	double Lasts() const;                                                  // s until the last one is there

private:
	struct One { double From = 0.0, X = 0.0, Y = 0.0, Climbs = 0.0, Phase = 0.0; };
	std::vector<One> All;
	std::vector<Light> Shown;
	double Time = 0.0;
};

} }
