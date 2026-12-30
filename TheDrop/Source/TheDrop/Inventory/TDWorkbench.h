// THE DROP - the workbench at each camp: scavenged parts made into lasting upgrades for the lamp, the rope kit and the
// pistol. Plain C++17, no Unreal headers (tested offline). Each kit's upgrades come in order, each costs parts and a
// few minutes' work at the bench (seconds here), and they keep for the rest of the game.
#pragma once

#include <array>
#include <cstdint>

#include "TDCrafting.h"

namespace TD::Craft
{
enum class Kit : std::uint8_t
{
	Lamp,
	RopeKit,
	Pistol
};

struct Upgrade
{
	const char* Id = "";       // saved by this name
	Kit For = Kit::Lamp;
	const char* Name = "";
	int Parts = 0;
	double Seconds = 8.0;
	const char* Effect = "";
};

constexpr int NumUpgrades = 8;
const std::array<Upgrade, NumUpgrades>& Upgrades();
int UpgradeIndex(const char* Id);   // -1 if there's no such upgrade

using Done = std::array<bool, NumUpgrades>;   // which upgrades are done, by index
// Instantiates the array type here, before any function returns it by value (MSVC C4686: a return type's template
// first instantiated at the call can change its calling convention between translation units).
static_assert(sizeof(Done) == sizeof(bool) * NumUpgrades, "Done is a plain array of flags");

enum class BenchRefusal : std::uint8_t
{
	None,
	Owned,          // already done
	NeedsPrevious,  // the kit's earlier upgrade comes first
	NeedsPistol,    // nothing to fit it to yet
	Parts           // not enough parts
};

const char* BenchRefusalText(BenchRefusal R);
BenchRefusal CheckUpgrade(const Stock& Have, const Done& Finished, int Index, bool bHasPistol);

// What the upgrades done so far add up to.
struct LampTuning
{
	double WhiteLumens = 1.0;   // multipliers on TD::Gear::LampSpec and the beam's reach
	double WhiteReach = 1.0;
	double CellLife = 1.0;
	double RedLumens = 1.0;
	double RedReach = 1.0;
};

struct RopeTuning
{
	double EdgeWear = 1.0;      // multiplier on how fast an edge cuts the rope
	double ClimbRate = 1.0;     // multiplier on ascending strokes
	double RigTime = 1.0;       // multiplier on rigging step times
};

struct PistolTuning
{
	double Sway = 1.0;          // multiplier on how far the muzzle wanders (TD::Gear::PistolSpec::SwayDegrees)
	bool bGlowSights = false;   // sights you can find in the dark
};

LampTuning LampFor(const Done& Finished);
RopeTuning RopeFor(const Done& Finished);
PistolTuning PistolFor(const Done& Finished);
} // namespace TD::Craft
