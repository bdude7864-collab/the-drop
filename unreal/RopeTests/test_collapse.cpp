// THE DROP - tests for the collapse in mission 1.1: a tremor that builds and dies away, a push that swings the man on
// the rope without knocking him about, and a power cut that flickers unevenly but never flashes fast.
//   g++ -std=c++17 -O2 -Wall -Wextra -o test_collapse test_collapse.cpp ../Source/TheDrop/Mission/TDCollapse.cpp
//       ../Source/TheDrop/Rope/TDRopeSolver.cpp
#include "../Source/TheDrop/Mission/TDCollapse.h"
#include "../Source/TheDrop/Rope/TDRopeSolver.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

using namespace TD::Mission;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

// How strongly the view moves around this moment: the largest of the angles, as shares of their own limits.
double Moving(double Seconds, const CollapseTuning& T)
{
	double Most = 0.0;
	for (double S = Seconds - 0.4; S <= Seconds + 0.4; S += 0.01)
	{
		const CollapseNow N = CollapseAt(S, T);
		Most = (std::max)({Most, std::fabs(N.Pitch) / T.PitchDeg, std::fabs(N.Yaw) / T.YawDeg, std::fabs(N.Roll) / T.RollDeg});
	}
	return Most;
}

void TestTremor()
{
	const CollapseTuning T;
	const CollapseNow Before = CollapseAt(0.0);
	Report("c_nothing_before", Before.Pitch == 0.0 && Before.Push == 0.0 && Before.Blackout == 0.0, "nothing moves before it begins");
	Report("c_builds", Moving(0.3, T) < 0.5 * Moving(1.7, T), "it builds: weak at first");
	Report("c_dies_away", Moving(3.9, T) < 0.4 * Moving(1.7, T), "and dies away");
	const CollapseNow After = CollapseAt(T.TremorSeconds + 0.01);
	Report("c_still_after", After.Pitch == 0.0 && After.Yaw == 0.0 && After.Roll == 0.0 && After.Up == 0.0 && After.Right == 0.0,
	       "still again after about four seconds");
	bool bWithin = true;
	double Quickest = 0.0;
	CollapseNow Last = CollapseAt(0.0);
	for (double S = 0.0; S < 5.0; S += 1.0 / 60.0)
	{
		const CollapseNow N = CollapseAt(S);
		bWithin = bWithin && std::fabs(N.Pitch) <= T.PitchDeg && std::fabs(N.Yaw) <= T.YawDeg && std::fabs(N.Roll) <= T.RollDeg
			&& std::fabs(N.Up) <= T.UpCm && std::fabs(N.Right) <= T.RightCm;
		Quickest = (std::max)(Quickest, std::fabs(N.Roll - Last.Roll) * 60.0);
		Last = N;
	}
	Report("c_within_limits", bWithin, "never more than the tuning says");
	Report("c_slow", Quickest < 15.0, "the horizon never tips faster than 15 degrees a second");
}

void TestPower()
{
	const CollapseTuning T;
	const std::vector<PowerStep>& Steps = PowerSteps();
	Report("c_goes_dark", CollapseAt(T.PowerFrom).Blackout == 0.0 && CollapseAt(T.PowerFrom + 2.55).Blackout == 1.0,
	       "from lit to dark in about 2.5 s");
	Report("c_stays_dark", CollapseAt(60.0).Blackout == 1.0, "and it stays dark");
	int Returns = 0;
	double Shortest = 1e9, Longest = 0.0;
	for (size_t I = 1; I < Steps.size(); ++I)
	{
		Returns += Steps[I].To < Steps[I - 1].To;
		Shortest = (std::min)(Shortest, Steps[I].At - Steps[I - 1].At);
		Longest = (std::max)(Longest, Steps[I].At - Steps[I - 1].At);
	}
	Report("c_flickers", Returns >= 3 && Returns <= 4, "three or four flickers on the way");
	Report("c_uneven", Longest > 2.0 * Shortest, "of uneven length");
	bool bWeaker = true;
	double LastLit = -1.0;
	for (size_t I = 1; I < Steps.size(); ++I)
	{
		if (Steps[I].To < Steps[I - 1].To)
		{
			bWeaker = bWeaker && Steps[I].To > LastLit;
			LastLit = Steps[I].To;
		}
	}
	Report("c_weaker_each_time", bWeaker, "each time it comes back weaker");
	// photosensitive epilepsy: no four changes may start, or still be running, within any one second
	bool bCalm = true;
	for (size_t I = 3; I < Steps.size(); ++I)
	{
		bCalm = bCalm && Steps[I].At - (Steps[I - 3].At + T.PowerRamp) >= 1.0 - 1e-9;
	}
	Report("c_no_fast_flashing", bCalm, "never more than three changes in any second");
	// the lit faces of the lamps go out as one when the blackout passes a half: that must not flash either
	std::vector<double> Switches;
	bool bLit = true;
	for (double S = 0.0; S < 6.0; S += 0.001)
	{
		const bool bNow = CollapseAt(S).Blackout <= 0.5;
		if (bNow != bLit)
		{
			Switches.push_back(S);
			bLit = bNow;
		}
	}
	bool bLampsCalm = !bLit;
	for (size_t I = 3; I < Switches.size(); ++I)
	{
		bLampsCalm = bLampsCalm && Switches[I] - Switches[I - 3] > 1.0;
	}
	Report("c_lamps_calm", bLampsCalm && Switches.size() >= 3, "the lamps' faces go off and on no faster, and end up dark");
}

// The push on a man of 85 kg at the end of the rope, as the game gives it to him.
void TestPush()
{
	const CollapseTuning T;
	Report("c_push_ends", CollapseAt(CollapseEnd()).Push == 0.0 && CollapseEnd() < 5.0, "the push is over with the rest");
	for (const double Length : {2.5, 3.2, 4.5})
	{
		TD::Rope::RopeSolver Rope{TD::Rope::RopeParams()};
		Rope.ClipIn(TD::Rope::Vec3(0.0, 0.0, 30.0), Length);
		Rope.SetClimberState(TD::Rope::Vec3(0.0, 0.0, 30.0 - Length), TD::Rope::Vec3());
		for (int I = 0; I < 600; ++I)
		{
			Rope.Step(1.0 / 60.0);
		}
		double Widest = 0.0, Fastest = 0.0, Tightest = 0.0;
		for (double S = 0.0; S < 9.0; S += 1.0 / 60.0)
		{
			Rope.SetExternalForce(TD::Rope::Vec3(45.0 * CollapseAt(S, T).Push, 0.0, 0.0));   // ATDMissionBridge::RopePush is 45 N
			Rope.Step(1.0 / 60.0);
			Widest = (std::max)(Widest, std::fabs(Rope.GetPosition().X));
			Fastest = (std::max)(Fastest, TD::Rope::Length(Rope.GetVelocity()));
			Tightest = (std::max)(Tightest, Rope.GetTension());
		}
		char Detail[160];
		std::snprintf(Detail, sizeof(Detail), "%.1f m of rope: swings %.0f cm, %.2f m/s, at most %.0f N", Length, 100.0 * Widest, Fastest, Tightest);
		// felt, but far under what hurts (3.5 m/s into the steel) or what a climber notices on the rope (his own weight and a tenth)
		Report("c_swing", Widest > 0.20 && Widest < 0.60 && Fastest < 1.0 && Tightest < 1.1 * 85.0 * 9.81, Detail);
	}
}
}  // namespace

int main()
{
	TestTremor();
	TestPower();
	TestPush();
	std::printf("collapse: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
