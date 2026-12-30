// THE DROP - see TDWayUp.h.
#include "Mission/TDWayUp.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace TD { namespace WayUp {

namespace
{
	struct Stretch { double Metres, Minutes; };
	// Camp 5 to the white floor; the great pitch; from the sill to the old street; from there to the last rope; and that one
	constexpr Stretch Legs[] = {{84.0, 45.0}, {140.0, 80.0}, {313.0, 95.0}, {73.0, 55.0}, {40.0, 15.0}};
	constexpr double AllOfIt = 290.0;
}

double Bag::Kg() const
{
	return (bCore ? 2.1 : 0.0) + (bDrill ? 3.8 : 0.0) + (bSleeping ? 2.4 : 0.0) + (bFood ? 1.6 : 0.0) + (bStove ? 1.1 : 0.0) + (bAid ? 1.2 : 0.0) + (bBatteries ? 0.9 : 0.0) + (bRope ? 6.5 : 0.0) + (bSlate ? 0.6 : 0.0);
}

bool Takes(Bag& Into, const std::string& Name)
{
	const struct { const char* Is; bool* What; } All[] = {{"Core", &Into.bCore}, {"Drill", &Into.bDrill}, {"Bag", &Into.bSleeping}, {"Food", &Into.bFood}, {"Stove", &Into.bStove}, {"Aid", &Into.bAid}, {"Batteries", &Into.bBatteries}, {"Rope", &Into.bRope}, {"Slate", &Into.bSlate}};
	for (const auto& A : All) { if (Name == A.Is) { *A.What = true; return true; } }
	return false;
}

void Clock::Goes(Leg L)
{
	const Stretch& S = Legs[static_cast<int>(L)];
	Now += Fresh * S.Minutes * (1.0 + PerKg * Pack.Kg() / AllOfIt);
	Deep = std::max(0.0, Deep - S.Metres);
	if (L == Leg::Rope) { Deep = 0.0; }
}

void Clock::Mends(Bolt How)
{
	if (How == Bolt::New) { Now += Pack.bDrill ? 4.0 : 16.0; }
	else if (How == Bolt::Sling) { Now += Pack.bRope ? 6.0 : 9.0; }
}

void Clock::Stops()
{
	// ten minutes are well spent if there is something to spend them on
	Now += 10.0 + (Pack.bStove ? 6.0 : 0.0);
	Fresh = 1.0 - (Pack.bFood ? 0.12 : 0.0) - (Pack.bSleeping ? 0.07 : 0.0) - (Pack.bStove ? 0.05 : 0.0);
}

void Clock::Hurt() { Now += Pack.bAid ? 5.0 : 17.0; }

std::string Clock::Time() const
{
	const int All = static_cast<int>(std::floor(Starts + Now + 0.5)) % (24 * 60);
	char Text[16];
	std::snprintf(Text, sizeof(Text), "%02d:%02d", All / 60, All % 60);
	return Text;
}

std::string Clock::Card() const
{
	char Text[48];
	std::snprintf(Text, sizeof(Text), "%d M\n%s", static_cast<int>(std::floor(Deep + 0.5)), Time().c_str());
	return Text;
}

// ------------------------------------------------------------------ the street
double Pace(double Deep)
{
	if (Deep <= 0.08) { return 1.0; }
	if (Deep < 0.45) { return 1.0 - 0.45 * (Deep - 0.08) / 0.37; }
	return std::max(0.34, 0.55 - 0.28 * (Deep - 0.45) / 0.55);
}

double Wader::Tick(double Dt, double Deep, double Flow, bool bHolds)
{
	const double Over = std::max(0.0, Deep - 0.35);
	const double Push = std::fabs(Flow) * std::min(1.0, Over / 0.75) * (bHolds ? 0.12 : 1.0);
	const bool bBad = Deep > Carries && !bHolds;
	Lost = std::min(1.0, std::max(0.0, Lost + Dt * (bBad ? 0.55 + 1.2 * (Deep - Carries) : -0.8)));
	return (Flow < 0.0 ? -1.0 : 1.0) * Push;
}

double Street(double Seconds)
{
	// it comes with a sound like a train, and then it only goes on rising
	const double T = std::max(0.0, Seconds);
	return std::min(0.88, 0.32 + 0.0030 * T + 0.10 * std::min(1.0, T / 20.0));
}

double Current(bool bByTheHouses, double Surge) { return (bByTheHouses ? 0.20 : 0.60) + 0.40 * Surge; }

} }
