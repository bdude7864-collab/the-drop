// THE DROP - tests of mission 3.1's rules: the stone, the hammer, the drill and the breath of the mine. No engine.
#include "../Source/TheDrop/Mission/TDDropStone.h"
#include "../Source/TheDrop/Mission/TDShaftBreath.h"
#include "../Source/TheDrop/Rope/TDSounding.h"

#include <cmath>
#include <cstdio>

using namespace TD::Mission;
using namespace TD::Rope;

static int Passed = 0, Failed = 0;
static void Report(const char* Id, bool bOk, const char* What)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What);
	++(bOk ? Passed : Failed);
}

static bool Is(double A, double B, double Within) { return std::fabs(A - B) <= Within; }

int main()
{
	// the stone
	Report("s_fall", Is(StoneFalls(118.0), 4.90, 0.02), "118 m: 4.9 s down");
	Report("s_heard", Is(HeardAfter(118.0), 5.25, 0.02), "and 5.25 until one hears it");
	Report("s_back", Is(DepthFrom(5.25), 118.0, 0.6), "from the time back to the depth");
	bool bRound = true;
	for (double D = 5.0; D <= 300.0; D += 5.0) { bRound = bRound && Is(DepthFrom(HeardAfter(D)), D, 1e-6); }
	Report("s_round", bRound, "there and back, 5 to 300 m");
	Report("s_forgot", DepthFrom(4.9) < 118.0 && 0.5 * 9.81 * 5.25 * 5.25 > 130.0, "whoever forgets the sound's way back takes 17 m too much rope");
	Report("s_near", GoodCount(5.3, 118.0) && GoodCount(5.0, 118.0) && !GoodCount(4.7, 118.0) && !GoodCount(5.8, 118.0), "0.4 s is near enough");
	const double Bags[] = {100.0, 130.0, 160.0};
	Report("s_rope", RopeFor(118.0, Bags, 3) == 1 && RopeFor(95.0, Bags, 3) == 1 && RopeFor(91.0, Bags, 3) == 0 && RopeFor(155.0, Bags, 3) == -1, "the shortest that reaches, with 8 m to spare");
	Report("s_nothing", DepthFrom(0.0) == 0.0 && DepthFrom(-1.0) == 0.0 && HeardAfter(-3.0) == 0.0, "no time, no depth");

	// the hammer
	Report("h_rings", TapOn(Stuff::Rock).What == Tone::Rings && TapOn(Stuff::Rock).Rings > 3.0 * TapOn(Stuff::Shaken).Rings && !TapOn(Stuff::Rock).bComesOff, "good rock rings, and nothing comes off it");
	Report("h_hollow", TapOn(Stuff::Slab).What == Tone::Hollow && TapOn(Stuff::Slab).Pitch < 0.6, "a loose slab is a drum");
	Report("h_oak", TapOn(Stuff::Oak).What == Tone::Thud && TapOn(Stuff::Oak).bComesOff, "the oak takes the hammer in");
	bool bAlone = true;
	for (int I = 1; I <= static_cast<int>(Stuff::Iron); ++I) { bAlone = bAlone && TapOn(static_cast<Stuff>(I)).What != Tone::Rings; }
	Report("h_alone", bAlone, "nothing else rings");
	const Dust Good = DustOf(Stuff::Rock), Bad = DustOf(Stuff::Shaken), Red = DustOf(Stuff::Brick);
	Report("h_dust", Good.R > 0.8 && Good.Grain < 0.1 && Bad.Grain > 0.8 && Bad.R < 0.6 && Red.R > 2.0 * Red.G, "cream flour, grey crumbs, red brick");

	// what holds
	Report("b_good", Bears(Stuff::Rock, BoltDeep) > 10.0 * PersonPull, "a bolt in good rock holds a car");
	bool bNone = true;
	for (int I = 1; I <= static_cast<int>(Stuff::Iron); ++I) { bNone = bNone && Bears(static_cast<Stuff>(I), BoltDeep) < PersonPull && Bears(static_cast<Stuff>(I), BoltDeep) > 0.3; }
	Report("b_bad", bNone, "in anything else it holds until he hangs on it");
	Report("b_half", Is(Bears(Stuff::Rock, 4.0), 0.25 * Bears(Stuff::Rock, 8.0), 1e-9), "half as deep, a quarter");

	Drilling D(40.0);
	D.Begin(Stuff::Rock);
	double T = 0.0;
	while (!D.IsDeepEnough() && T < 60.0) { D.Tick(0.02, true); T += 0.02; }
	Report("d_time", T > 7.0 && T < 10.0 && D.HoldsHim(), "eight seconds and a half for a good hole");
	Report("d_battery", Is(D.GetBattery(), 32.0, 0.05), "it has cost eight centimetres of the battery");
	D.Tick(1.0, true);
	Report("d_stops", Is(D.GetDeep(), BoltDeep, 1e-9) && !D.IsTurning(), "deep enough is deep enough");
	D.Begin(Stuff::Brick);
	T = 0.0;
	while (!D.IsDeepEnough() && T < 60.0) { D.Tick(0.02, true); T += 0.02; }
	Report("d_brick", T < 3.0 && !D.HoldsHim(), "brick goes like cake, and holds like it");
	D.Begin(Stuff::Rock);
	D.Tick(3.0, false);
	Report("d_idle", D.GetDeep() == 0.0 && !D.IsTurning(), "nothing without a finger on it");
	Drilling Low(5.0);
	Low.Begin(Stuff::Rock);
	for (int I = 0; I < 600; ++I) { Low.Tick(0.02, true); }
	Report("d_empty", Low.IsEmpty() && !Low.IsDeepEnough() && !Low.HoldsHim(), "an empty battery leaves a hole that is no good");

	// the breath
	const std::vector<ShaftBreath::Beam> Loose = {{20.0, 9.0}, {32.0, 13.5}, {38.0, 21.0}, {50.0, 26.0}, {56.0, 33.0}};
	ShaftBreath B(Loose);
	double Low1 = 99.0, High1 = -99.0;
	for (int I = 0; I < 3000; ++I) { B.Tick(0.02); Low1 = std::min(Low1, B.GetWind()); High1 = std::max(High1, B.GetWind()); }
	Report("a_out", Low1 > 1.5 && High1 < 3.2 && B.GetLean() == 1.0 && B.GetPhase() == ShaftBreath::Phase::Out, "it blows up the shaft for as long as he likes, and the tissue stands");
	Report("a_kept", !B.IsLoose(0) && B.GetBeamDepth(3) == 50.0 && !B.CameThrough(0.0, 118.0), "and every beam stays where it is");
	B.Turn();
	bool bHung = false;
	double Quiet = 0.0;
	while (B.GetPhase() == ShaftBreath::Phase::Still) { B.Tick(0.02); if (std::fabs(B.GetWind()) < 0.2) { Quiet += 0.02; } bHung = bHung || B.GetLean() <= -0.9; }
	Report("a_still", Quiet > 3.5 && bHung, "then it stops: four seconds of nothing at least, and the tissue hangs down");
	double Hardest = 0.0, Note = 0.0, Push = 0.0;
	int Came = 0;
	double Last = -9.0, Clock = 0.0;
	bool bOrder = true;
	while (B.GetPhase() == ShaftBreath::Phase::In)
	{
		B.Tick(0.02);
		Clock += 0.02;
		Hardest = std::min(Hardest, B.GetWind());
		Note = std::max(Note, B.GetNote());
		Push = std::min(Push, B.GetPush());
		if (B.CameThrough(71.0, 71.2) && Clock - Last > 0.5) { ++Came; bOrder = bOrder && Clock > 9.0; Last = Clock; }
	}
	Report("a_in", Hardest < -12.0 && Hardest > -18.0, "it turns and draws down, thirteen metres a second and gusts");
	Report("a_push", Push < -80.0 && Push > -180.0, "ten to eighteen kilos on somebody who hangs in it");
	Report("a_note", Note > 0.95, "and the organ plays");
	Report("a_beams", Came == 5 && bOrder, "five beams go past the refuge, the first after nine seconds at the earliest");
	bool bDown = true;
	for (int I = 0; I < 1000; ++I) { B.Tick(0.02); }
	for (int I = 0; I < B.GetCount(); ++I) { bDown = bDown && B.IsDown(I) && B.GetBeamDepth(I) == 118.0; }
	Report("a_spent", B.IsOver() && B.GetWind() > -1.5 && bDown, "then it is spent, and they lie at the bottom");
	B.Again();
	Report("a_again", B.GetPhase() == ShaftBreath::Phase::Still && !B.IsLoose(0) && B.GetBeamDepth(0) == 20.0, "once more: from the quiet, and they lie up there again");
	std::printf("shaft: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
