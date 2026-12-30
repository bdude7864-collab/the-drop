// A shout into the dark, and what comes back (mission 3.4). No engine.
#include "../Source/TheDrop/Mission/TDEcho.h"

#include <cmath>
#include <cstdio>
#include <string>

using namespace TD::Mission;

static int Passed = 0, Failed = 0;
static void Report(const char* Id, bool bOk, const std::string& What)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What.c_str());
	++(bOk ? Passed : Failed);
}
static std::string N(double V)
{
	char B[32];
	std::snprintf(B, sizeof B, "%.4f", V);
	return B;
}

int main()
{
	const double C = 10.8;
	Report("s_speed", std::fabs(SoundSpeed(C) - 337.8) < 0.1, "sound does " + N(SoundSpeed(C)) + " m in a second down there");
	Report("s_sum", std::fabs(Metres(1.75, C) - 295.6) < 0.5, "one and three quarters: " + N(Metres(1.75, C)) + " m");

	// the room: its far wall, a column, the floor, the ceiling, and the wall that he leans out of
	const std::vector<Return> R = Echoes({{295.0, 40000.0, 0.9}, {120.0, 900.0, 0.9}, {150.0, 30000.0, 0.6}, {4.0, 60.0, 0.9}, {236.0, 30000.0, 0.8}}, C);
	Report("e_order", R.size() == 4 && R[0].After < R[1].After && R[1].After < R[2].After && R[2].After < R[3].After, "four come back, the nearest first; the wall behind him is part of the shout");
	Report("e_far", std::fabs(R.back().After - 1.747) < 0.01, "the far wall after " + N(R.back().After) + " s");
	Report("e_small", R[0].Loud < R[1].Loud, "a column at 120 m is quieter than the floor at 150");
	Report("e_dull", R.back().Dull > R[0].Dull && R.back().Dull < 1.0, "what comes from far away has lost its high notes");
	const std::vector<Return> Hall = Echoes({{10.0, 400.0, 1.0}}, C);
	Report("e_one", Hall.size() == 1 && Hall[0].Loud > 0.8 && Hall[0].Loud <= 1.0, "a bare wall at ten metres is what the rest is measured against: " + N(Hall[0].Loud));
	Report("e_loud", R.back().Loud < 0.01 && R.back().Loud > 0.0004, "the far one is still " + N(R.back().Loud) + " of that: to be heard when nobody speaks");
	Report("e_none", Echoes({}, C).empty() && Echoes({{2000.0, 1000.0, 1.0}}, C).empty() && Echoes({{0.0, 10.0, 1.0}}, C).empty(), "nothing there, nothing back; and two kilometres are too far");

	Count K;
	Report("k_none", K.Stop() == 0.0 && !K.IsRunning(), "nobody has shouted");
	K.Shout();
	for (int I = 0; I < 105; ++I) { K.Tick(1.0 / 60.0); }
	const double S = K.Stop();
	K.Tick(5.0);
	Report("k_runs", std::fabs(S - 1.75) < 0.001 && K.GetClock() == S && !K.IsRunning(), "it counts from the shout to his word: " + N(S));
	Report("k_ear", Heard(1.75, 1.747) == Ear::Right && Heard(1.95, 1.747) == Ear::Near && Heard(0.71, 1.747) == Ear::Wrong && Heard(1.0, 0.0) == Ear::Wrong, "right, near, and the column instead of the wall");

	std::printf("echo: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
