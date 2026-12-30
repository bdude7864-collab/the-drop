// THE DROP - the lines of a falling lake, see the header.
#include "TDRings.h"

#include <algorithm>
#include <cmath>

namespace TD::Rings
{
namespace
{
constexpr double WeekS35 = 7.0 * 24.0 * 3600.0, SameLine35 = 0.5;
}

double FallPerWeek(double OutLs, double InLs, double AreaM2)
{
	return AreaM2 > 0.0 ? (OutLs - InLs) * 0.001 * WeekS35 / AreaM2 : 0.0;
}

double HoursBetween(double ApartM, double PerWeekM) { return PerWeekM > 0.0 && ApartM > 0.0 ? ApartM / PerWeekM * 168.0 : 0.0; }

double YearsIn(double CoreMm, double MmPerYear) { return MmPerYear > 0.0 && CoreMm > 0.0 ? CoreMm / MmPerYear : 0.0; }

TapeSays Tape::Read(double HeightM)
{
	if (!bHooked) { return TapeSays::NotHooked; }
	const double Long = std::fabs(HeightM - From);
	if (Long < SameLine35) { return TapeSays::TooShort; }
	Reads.push_back(Long);
	From = HeightM;                                                  // the hook comes along to this line
	return TapeSays::Read;
}

double Tape::Mean() const
{
	double Sum = 0.0;
	for (const double R : Reads) { Sum += R; }
	return Reads.empty() ? 0.0 : Sum / static_cast<double>(Reads.size());
}

double Tape::Spread() const
{
	if (Reads.size() < 2) { return 0.0; }
	const auto Ends = std::minmax_element(Reads.begin(), Reads.end());
	return *Ends.second - *Ends.first;
}

Series Tape::Judge(int Enough, double Loosest) const
{
	if (Reads.empty()) { return Series::None; }
	if (Count() < std::max(2, Enough)) { return Series::Few; }
	return Spread() > Loosest * Mean() ? Series::Loose : Series::Good;
}
}  // namespace TD::Rings
