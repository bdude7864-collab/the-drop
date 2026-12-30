// THE DROP - tests for Mission/TDRings: the lake that falls, the tape, the core.
#include "../Source/TheDrop/Mission/TDRings.h"

#include <cmath>
#include <cstdio>

using namespace TD::Rings;

namespace
{
int Passed = 0, Failed = 0;
void Report(const char* Name, bool bOk, const char* What)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, What);
	++(bOk ? Passed : Failed);
}
bool Near(double A, double B, double By) { return std::fabs(A - B) <= By; }
}

int main()
{
	Report("r_two_pumps", Near(FallPerWeek(84.0, 32.0, 20000.0), 1.57, 0.01), "two pumps on the lake of today: a metre and fifty-seven a week");
	Report("r_wide", Near(FallPerWeek(84.0, 32.0, 26200.0), 1.20, 0.01), "higher up the lake was wider: a metre and twenty");
	Report("r_dry", FallPerWeek(84.0, 32.0, 0.0) == 0.0, "no lake, no fall");
	Report("r_hours", Near(HoursBetween(2.857, 1.2), 400.0, 1.0), "two metres eighty-six at that pace: four hundred hours");
	Report("r_hours_bad", HoursBetween(0.0, 1.2) == 0.0 && HoursBetween(2.0, 0.0) == 0.0, "nothing out of nothing");
	Report("r_years", Near(YearsIn(110.0, 0.1), 1100.0, 1e-9) && YearsIn(110.0, 0.0) == 0.0, "eleven centimetres: eleven hundred years");
	Tape T;
	Report("t_not_hooked", T.Read(3.0) == TapeSays::NotHooked && T.Count() == 0, "a tape without a hook reads nothing");
	T.Hook(1.26);
	Report("t_same", T.Read(1.40) == TapeSays::TooShort && T.Count() == 0, "the same line again is no distance");
	Report("t_first", T.Read(4.12) == TapeSays::Read && Near(T.Last(), 2.86, 1e-9), "from the first line to the second");
	Report("t_goes_on", T.Read(6.99) == TapeSays::Read && Near(T.Last(), 2.87, 1e-9), "the hook has come along");
	Report("t_few", T.Judge() == Series::Few, "two are not three");
	Report("t_down", T.Read(4.13) == TapeSays::Read && Near(T.Last(), 2.86, 1e-9), "downwards it is as far as upwards");
	Report("t_good", T.Judge() == Series::Good && Near(T.Mean(), 2.863, 0.001) && T.Spread() < 0.02, "three that agree");
	(void)T.Read(9.90);
	Report("t_loose", T.Judge() == Series::Loose, "and one that was two lines at once spoils it");
	Report("t_none", Tape().Judge() == Series::None && Tape().Mean() == 0.0 && Tape().Spread() == 0.0, "an empty tape says so");
	std::printf("rings: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
