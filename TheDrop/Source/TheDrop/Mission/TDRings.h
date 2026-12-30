// THE DROP - what a lake writes on its wall: a thick ring where it stood for a thousand years, thin lines where it paused while it fell; the tape that measures them, and what the numbers
// mean. No engine types: tested in RopeTests/test_rings.cpp. Used in mission 3.5.
#pragma once

#include <vector>

namespace TD::Rings
{
double FallPerWeek(double OutLs, double InLs, double AreaM2);        // m a week, from litres a second out and in
double HoursBetween(double ApartM, double PerWeekM);                 // from one line to the next
double YearsIn(double CoreMm, double MmPerYear);

enum class TapeSays { NotHooked, TooShort, Read };
enum class Series { None, Few, Loose, Good };                        // Few: less than two; Loose: they do not agree

// One end hooked on a line, the other read at the next; as often as he likes.
class Tape
{
public:
	void Hook(double HeightM) { From = HeightM; bHooked = true; }
	TapeSays Read(double HeightM);                                   // under half a metre it is the same line
	bool IsHooked() const { return bHooked; }
	double GetFrom() const { return From; }
	double Last() const { return Reads.empty() ? 0.0 : Reads.back(); }
	int Count() const { return static_cast<int>(Reads.size()); }
	double Mean() const;
	double Spread() const;                                           // the largest less the smallest, m
	Series Judge(int Enough = 3, double Loosest = 0.12) const;       // Loosest: that share of the mean

private:
	double From = 0.0;
	bool bHooked = false;
	std::vector<double> Reads;
};
}  // namespace TD::Rings
