// THE DROP - a line from bank to bank: does it hang and pull like a real one? g++ test_line.cpp ../Source/TheDrop/Rope/TDLineAcross.cpp
#include "../Source/TheDrop/Rope/TDLineAcross.h"

#include <cmath>
#include <cstdio>

using namespace TD::Rope;

static int Passed = 0, Failed = 0;
static void Check(bool bOk, const char* What)
{
	std::printf("[%s] %s\n", bOk ? "PASS" : "FAIL", What);
	(bOk ? Passed : Failed)++;
}
static bool Near(double A, double B, double By) { return std::fabs(A - B) <= By; }

int main()
{
	const double Him = 1.05, Bag = 0.25;      // kN, with all that hangs on them
	LineAcross L;
	L.Length = LengthForPull(L, 1.0);
	Check(Near(PullOf(L), 1.0, 1e-9), "hauled to one kilonewton, it pulls with one kilonewton");
	Check(L.Length < StraightOf(L), "and there is less rope between the anchors than the way is long");

	const Hang Mid = HangAt(L, 6.0, Him);
	Check(Near(Mid.Tension, Him * std::hypot(6.0, Mid.Sag) / (2.0 * Mid.Sag), 1e-6), "in the middle the two sides carry him between them");
	Check(Mid.Sag > 1.3 && Mid.Sag < 1.8, "a man in the middle of twelve metres hangs about a metre and a half down");
	Check(Mid.Tension > 1.9 * Him && Mid.Tension < 2.3 * Him, "and each anchor feels twice his weight, not half of it");
	Check(Near(Mid.Towards, 0.0, 1e-6), "nothing draws him along there");
	Check(Near(Mid.Below, Mid.Sag, 1e-9), "both anchors are level: below and sag are the same");

	double Last = 0.0, LastSag = 9.0;
	bool bPulls = true, bLess = true;
	for (double P = 0.0; P <= 3.0; P += 0.25)
	{
		LineAcross T;
		T.Length = LengthForPull(T, P);
		const Hang H = HangAt(T, 6.0, Him);
		bPulls = bPulls && H.Tension > Last;
		bLess = bLess && H.Sag < LastSag;
		Last = H.Tension;
		LastSag = H.Sag;
	}
	Check(bPulls, "the tighter it is hauled, the harder it pulls at the anchors with him on it");
	Check(bLess, "and the less it hangs");

	// the rule of ropes: a tenth of the way down is enough
	LineAcross Steel;
	Steel.Stiffness = 500000.0;
	Steel.Length = 2.0 * std::hypot(6.0, 1.2);
	Check(Near(HangAt(Steel, 6.0, Him).Tension, 2.55 * Him, 0.03), "a tenth of the way down: two and a half times his weight");
	Steel.Length = 2.0 * std::hypot(6.0, 0.3);
	Check(HangAt(Steel, 6.0, Him).Tension > 8.0 * Him, "hardly any sag: eight times his weight and more. That is what breaks things");

	LineAcross Slack;                       // 40 cm too long
	const Hang Deep = HangAt(Slack, 6.0, Him);
	Check(PullOf(Slack) <= 0.0, "a line that is too long does not pull");
	Check(Deep.Sag > 2.2 && Deep.Tension < Mid.Tension, "it lets him down more than two metres, and spares the anchors");

	// what a bag tells about a man
	bool bTwice = true;
	for (double P = 0.4; P <= 1.4; P += 0.1)
	{
		LineAcross T;
		T.Length = LengthForPull(T, P);
		const double By = HangAt(T, 6.0, Him).Sag / HangAt(T, 6.0, Bag).Sag;
		bTwice = bTwice && By > 1.85 && By < 3.0;
	}
	Check(bTwice, "he hangs two to three times as deep as the bag that went first");

	// along it
	Check(HangAt(L, 2.0, Him).Towards > 0.1, "from the near bank it runs by itself");
	Check(HangAt(L, 10.0, Him).Towards < -0.1, "up to the far one he has to pull");
	Check(Near(HangAt(L, 2.0, Him).Towards, -HangAt(L, 10.0, Him).Towards, 1e-6), "as hard as it drew him before");
	Check(Near(RestsAt(L, Him), 6.0, 0.02), "let go, and he ends in the middle");
	Check(Near(Worst(L, Him).Tension, Mid.Tension, 1e-3), "where it pulls hardest, too");
	Check(HangAt(L, 1.0, Him).Tension < Mid.Tension, "close to an anchor it pulls less");

	LineAcross Up = L;
	Up.Rise = 1.0;
	Up.Length = LengthForPull(Up, 1.0);
	Check(RestsAt(Up, Him) < 5.0, "the far anchor is higher: he comes to rest nearer to the low one");
	Check(HangAt(Up, 6.0, Him).Below < Mid.Below, "and hangs higher in the middle");
	LineAcross Down = Up;
	Down.Rise = -1.0;
	Check(Near(RestsAt(Down, Him), 12.0 - RestsAt(Up, Him), 0.02), "the same the other way round");

	// the river
	Check(WaterPull(0.0, 2.5) <= 0.0, "dry boots: the river does nothing");
	Check(WaterPull(0.3, 2.5) > 0.2 && WaterPull(0.3, 2.5) < 0.45, "shins in two and a half metres a second: thirty kilos sideways");
	Check(WaterPull(0.9, 2.5) > 1.0, "to the waist: more than he weighs");
	Check(Near(WaterPull(0.5, 2.0), 4.0 * WaterPull(0.5, 1.0), 1e-9), "twice as fast, four times the pull");
	Check(HangAt(L, 6.0, Him, 1.0).Tension > 1.3 * Mid.Tension, "and all of that hangs on the anchors as well");

	// nonsense must not blow up
	LineAcross Bad;
	Bad.Length = 0.0;
	Bad.Span = -1.0;
	Bad.Stiffness = 0.0;
	const Hang H = HangAt(Bad, 50.0, -3.0);
	Check(std::isfinite(H.Below) && std::isfinite(H.Tension) && std::isfinite(H.Towards), "rubbish in: numbers out, not an error");

	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
