// THE DROP - what a small float has written down every ten minutes for eighteen months: how high the lake stands. A slope of four hundred hours, a step where the pump is serviced, the next slope;
// then nine days without a step, twice as steep; then a street that falls into it. And the box on which one reads that: 128 by 80 dots, black on grey. Mission 4.3; no engine in here:
// unreal/RopeTests/test_record.cpp.
#pragma once

#include <string>
#include <vector>

namespace TD { namespace Record {

// Days since she clipped it on; metres, 0 where the lake stood on that day.
struct Story
{
	double FallPerWeek = 1.20, RunsH = 400.0, StandsH = 44.0;      // the pump, and how long it stands for the service (3.5)
	double HurryFrom = 531.0, HurryDays = 9.0, HurryTimes = 2.0;   // from then on nobody services it any more, and there are two
	double JumpM = 0.62;                                           // the street
	double SinceDays = 17.4;                                       // from there until now: nobody pumps
	std::vector<double> Tries;                                     // days before now on which he tried them again, half a minute each
	double LastUpM = 0.0;                                          // and what the last point has added
};

constexpr double Every = 10.0 / 1440.0;                            // of a day

double Now(const Story& S);
double Level(const Story& S, double Day);
double Steep(const Story& S, double Day);                          // metres a week, over the day before and after
bool Stands(const Story& S, double Day);                           // they are at the pump
int Points(const Story& S, double Day);

// The dots.
class Glass
{
public:
	static constexpr int Wide = 128, High = 80;
	void Clear() { Dots.assign(static_cast<std::size_t>(Wide * High), false); }
	void Put(int X, int Y, bool bOn = true);
	bool Is(int X, int Y) const;
	void Line(int X0, int Y0, int X1, int Y1);
	void Text(int X, int Y, const std::string& Says);              // four by six, capitals, figures and . - + : /
	int Count() const;

private:
	std::vector<bool> Dots = std::vector<bool>(static_cast<std::size_t>(Wide * High), false);
};

// The box: a wheel, and a button that puts a mark.
class Reader
{
public:
	explicit Reader(const Story& InStory);

	void Turn(double Dt, double Wheel);                            // -1 to 1: back and on; the longer the faster
	void Zoom(int By);                                             // closer, or further away
	bool Press();                                                  // is that where it begins
	void Show(Glass& G) const;

	double At() const { return Day; }
	double Shows() const { return Windows[Window]; }               // days across the glass
	bool HasFound() const { return bFound; }
	int Tried() const { return Wrong; }
	void Update(const Story& Newer) { S = Newer; }

private:
	Story S;
	double Day = 0.0, Speed = 0.0;
	int Window = 1, Wrong = 0;
	bool bFound = false;
	static constexpr double Windows[4] = {540.0, 120.0, 30.0, 5.0};
};

} }
