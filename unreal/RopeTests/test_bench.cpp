// THE DROP - workbench tests: upgrades in order, paid in parts, the pistol's waiting, what they add up to.
#include "../Source/TheDrop/Inventory/TDWorkbench.h"

#include <cstdio>

using namespace TD::Craft;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

void TestOrderAndCost()
{
	Stock S;
	S.Add(Item::Parts, 30);
	Done Got{};
	const int Reflector = UpgradeIndex("LampReflector"), Driver = UpgradeIndex("LampDriver");
	const BenchRefusal DriverFirst = CheckUpgrade(S, Got, Driver, false);
	const BenchRefusal ReflectorOk = CheckUpgrade(S, Got, Reflector, false);
	Got[Reflector] = true;
	S.Take(Item::Parts, Upgrades()[Reflector].Parts);
	const BenchRefusal Again = CheckUpgrade(S, Got, Reflector, false);
	const BenchRefusal DriverNow = CheckUpgrade(S, Got, Driver, false);   // 18 parts left, needs 20
	char B[220];
	std::snprintf(B, sizeof B, "driver first: %s; reflector: %s; again: %s; driver with %d parts: %s", BenchRefusalText(DriverFirst),
		ReflectorOk == BenchRefusal::None ? "ok" : BenchRefusalText(ReflectorOk), BenchRefusalText(Again), S.Count(Item::Parts),
		BenchRefusalText(DriverNow));
	Report("b1 each kit's upgrades in order, paid in parts, once", DriverFirst == BenchRefusal::NeedsPrevious
		&& ReflectorOk == BenchRefusal::None && Again == BenchRefusal::Owned && DriverNow == BenchRefusal::Parts, B);
}

void TestPistolWaits()
{
	Stock S;
	S.Add(Item::Parts, 100);
	Done Got{};
	const int Grip = UpgradeIndex("PistolGrip");
	const BenchRefusal Without = CheckUpgrade(S, Got, Grip, false), With = CheckUpgrade(S, Got, Grip, true);
	char B[120];
	std::snprintf(B, sizeof B, "without a pistol: %s; with one: %s; bad index: %s", BenchRefusalText(Without),
		With == BenchRefusal::None ? "ok" : BenchRefusalText(With), BenchRefusalText(CheckUpgrade(S, Got, 99, true)));
	Report("b2 pistol upgrades wait for the pistol", Without == BenchRefusal::NeedsPistol && With == BenchRefusal::None
		&& CheckUpgrade(S, Got, 99, true) != BenchRefusal::None && UpgradeIndex("nope") == -1, B);
}

void TestTunings()
{
	Done None{}, All{};
	All.fill(true);
	const LampTuning L0 = LampFor(None), L1 = LampFor(All);
	const RopeTuning R0 = RopeFor(None), R1 = RopeFor(All);
	char B[260];
	std::snprintf(B, sizeof B, "lamp white x%.2f reach x%.2f cells x%.2f red x%.2f; rope wear x%.2f climb x%.2f rig x%.2f; none: %.0f %.0f",
		L1.WhiteLumens, L1.WhiteReach, L1.CellLife, L1.RedLumens, R1.EdgeWear, R1.ClimbRate, R1.RigTime, L0.WhiteLumens, R0.EdgeWear);
	Report("b3 what the upgrades add up to (and nothing without them)", L0.WhiteLumens == 1.0 && L0.CellLife == 1.0 && R0.ClimbRate == 1.0
		&& L1.WhiteLumens * 450.0 > 649.0 && L1.CellLife == 1.5 && L1.RedLumens * 22.0 > 39.0 && R1.EdgeWear == 0.5
		&& R1.ClimbRate == 1.15 && R1.RigTime == 0.85, B);
}
} // namespace

int main()
{
	TestOrderAndCost();
	TestPistolWaits();
	TestTunings();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
