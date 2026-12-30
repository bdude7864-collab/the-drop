// THE DROP - the lights under the roof of the lake, and what a lamp does to them, without the engine.
#include "Mission/TDStars.h"

#include <cstdio>

using namespace TD::Stars;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }
}

int main()
{
	Sky S(140.0, 70.0, 19.0, 56, 28, 43u);
	const Vec3 Eye(-55.0, 0.0, 0.15), Up(0.5, 0.0, 0.85);
	Check("s_all", S.Share() > 0.999, "in the dark all of them burn");
	for (double A = 0.0; A < 4.0; A += 0.05) { S.Tick(0.05, true, Eye, Up); }
	const double Some = S.Share();
	std::printf("   four seconds of lamp into the roof leave %.0f per cent\n", 100.0 * Some);
	Check("s_lamp", Some > 0.4 && Some < 0.97, "a lamp puts out what it touches, and only that");
	for (double A = 0.0; A < 5.0; A += 0.05) { S.Tick(0.05, false, Eye, Up); }
	Check("s_wait", S.Share() < Some + 0.22, "for a while only those come back that it has hardly touched");
	double Took = 5.0;
	while (Took < 80.0 && S.Share() < 0.995) { S.Tick(0.05, false, Eye, Up); Took += 0.05; }
	std::printf("   all of them are back after %.0f s\n", Took);
	Check("s_back", Took > 20.0 && Took < 50.0, "then one after another");
	Sky All(140.0, 70.0, 19.0, 56, 28, 43u);
	for (int I = 0; I < 400; ++I) { All.Tick(0.05, true, Vec3(0.0, 0.0, 0.1), Vec3(0.0, 0.0, 1.0)); }
	Check("s_far", All.Lit(0, 0) > 0.6 && All.Lit(28, 14) < 0.01, "far away they do not mind");
	bool bIn = true;
	for (int Y = 0; Y < All.Deep(); ++Y) { for (int X = 0; X < All.Across(); ++X) { bIn = bIn && All.Lit(X, Y) >= 0.0 && All.Lit(X, Y) <= 1.0; } }
	Check("s_range", bIn, "none is darker than dark");

	Eyes E;
	double At3 = 0.0, At18 = 0.0;
	for (double A = 0.0; A < 18.0; A += 0.02) { E.Tick(0.02, false); if (A < 3.0) { At3 = E.Dark(); } At18 = E.Dark(); }
	E.Tick(0.3, true);
	std::printf("   his eyes: %.2f after three seconds, %.2f after eighteen\n", At3, At18);
	Check("e_dark", At3 > 0.25 && At3 < 0.65 && At18 > 0.90 && E.Dark() < 0.05, "eyes need a quarter of a minute, and lose it at once");
	Check("p_tells", !CanTell(Eye, 17.0, 6.0, 0.40, 0.2, 1.0) && CanTell(Eye, 17.0, 6.0, 0.40, 0.95, 1.0) && !CanTell(Eye, 17.0, 6.0, 0.40, 0.95, 0.2), "a pipe of forty centimetres can be told from the lights at seventy metres, by eyes that are used to the dark");
	std::printf("stars: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
