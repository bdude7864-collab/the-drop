// THE DROP - radio coverage tests: where the radio dies going down the hole, and relays carrying it further.
#include "../Source/TheDrop/Radio/TDRadioSignal.h"

#include <cstdio>

using namespace TD::Radio;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

const Spec S;
const Point Base{0, 0, 0};

void TestDepth()
{
	const double At20 = Strength(S, Base, {5, 0, -20}, nullptr, 0);
	const double At42 = Strength(S, Base, {5, 0, -42}, nullptr, 0);
	const double At55 = Strength(S, Base, {5, 0, -55}, nullptr, 0);
	const double Up = Strength(S, Base, {300, 0, 10}, nullptr, 0);
	char B[160];
	std::snprintf(B, sizeof B, "20 m down %.2f, 42 m %.2f, 55 m %.2f; on the street 300 m off %.2f", At20, At42, At55, Up);
	Report("r1 clear to 35 m below the base, fading, dead by 50 m; the surface is always clear", At20 == 1.0 && At42 > 0.4
		&& At42 < 0.6 && At55 == 0.0 && Up == 1.0, B);
}

void TestRelayChain()
{
	// a relay at 30 m (clear) and one at 75 m, 45 m below the first: Eli at 100 m hears through both
	const Relay Two[2] = {{{0, 0, -30}, false}, {{0, 0, -75}, true}};
	const double Without = Strength(S, Base, {0, 0, -100}, nullptr, 0);
	const double Chain = Strength(S, Base, {0, 0, -100}, Two, 2);
	const Relay OnlyDeep[1] = {{{0, 0, -75}, true}};
	const double Orphan = Strength(S, Base, {0, 0, -100}, OnlyDeep, 1);
	char B[160];
	std::snprintf(B, sizeof B, "100 m down: alone %.2f, through two relays %.2f, through a relay nothing reaches %.2f", Without, Chain, Orphan);
	Report("r2 a chain of relays carries Moss down; a relay that hears nothing passes nothing on", Without == 0.0 && Chain == 1.0
		&& Orphan == 0.0, B);
}

void TestSight()
{
	// the same chain, but the deep relay is round a corner from Eli, or the relays can't see each other
	const Relay Hidden[2] = {{{0, 0, -30}, false}, {{0, 0, -75}, false}};
	const Relay Two[2] = {{{0, 0, -30}, false}, {{0, 0, -75}, true}};
	const bool Blind[4] = {true, false, false, true};
	const double NoSight = Strength(S, Base, {0, 0, -100}, Hidden, 2);
	const double NoLink = Strength(S, Base, {0, 0, -100}, Two, 2, Blind);
	char B[160];
	std::snprintf(B, sizeof B, "relay hidden from Eli %.2f; relays hidden from each other %.2f", NoSight, NoLink);
	Report("r3 relays need line of sight, to you and to each other", NoSight == 0.0 && NoLink == 0.0, B);
}

void TestRange()
{
	// one relay at 30 m: clear within 45 m of it, fading to nothing by 60 m
	const Relay One[1] = {{{0, 0, -30}, true}};
	const double Near = Strength(S, Base, {0, 0, -70}, One, 1);
	const double Edge = Strength(S, Base, {0, 0, -82}, One, 1);
	const double Far = Strength(S, Base, {0, 0, -95}, One, 1);
	char B[160];
	std::snprintf(B, sizeof B, "40 m from the relay %.2f, 52 m %.2f, 65 m %.2f", Near, Edge, Far);
	Report("r4 a relay carries 45 m clear and fades out by 60 m", Near == 1.0 && Edge > 0.4 && Edge < 0.6 && Far == 0.0, B);
}
} // namespace

int main()
{
	TestDepth();
	TestRelayChain();
	TestSight();
	TestRange();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
