// THE DROP - workbench rules. See TDWorkbench.h.
#include "TDWorkbench.h"

#include <cstring>

namespace TD::Craft
{
const std::array<Upgrade, NumUpgrades>& Upgrades()
{
	static const std::array<Upgrade, NumUpgrades> All = {{
		{"LampReflector", Kit::Lamp, "Polished reflector", 12, 8.0, "White beam brighter and longer: 650 lm, 50 m"},
		{"LampDriver", Kit::Lamp, "Efficient driver", 20, 10.0, "Cells last half as long again"},
		{"LampRedDiffuser", Kit::Lamp, "Red diffuser", 10, 6.0, "Red flood brighter and wider: reaches about 9 m"},
		{"RopeProtectors", Kit::RopeKit, "Rope protectors", 15, 8.0, "Sleeves at the edges: the rope wears half as fast"},
		{"RopeFootloop", Kit::RopeKit, "Footloop tuned", 12, 6.0, "Ascending strokes 15 % quicker"},
		{"RopeCowstails", Kit::RopeKit, "Cowstails re-tied", 10, 6.0, "Rigging steps 15 % quicker"},
		{"PistolGrip", Kit::Pistol, "Steadier grip", 20, 8.0, "Less sway when you aim"},
		{"PistolSights", Kit::Pistol, "Glow sights", 25, 10.0, "Sights you can find in the dark"},
	}};
	return All;
}

int UpgradeIndex(const char* Id)
{
	if (Id == nullptr)
	{
		return -1;
	}
	for (int I = 0; I < NumUpgrades; ++I)
	{
		if (std::strcmp(Upgrades()[I].Id, Id) == 0)
		{
			return I;
		}
	}
	return -1;
}

const char* BenchRefusalText(BenchRefusal R)
{
	switch (R)
	{
	case BenchRefusal::Owned: return "Done";
	case BenchRefusal::NeedsPrevious: return "Needs the one before";
	case BenchRefusal::NeedsPistol: return "Needs the pistol";
	case BenchRefusal::Parts: return "Not enough parts";
	default: return "";
	}
}

BenchRefusal CheckUpgrade(const Stock& Have, const Done& Finished, int Index, bool bHasPistol)
{
	if (Index < 0 || Index >= NumUpgrades)
	{
		return BenchRefusal::NeedsPrevious;
	}
	const Upgrade& U = Upgrades()[Index];
	if (Finished[Index])
	{
		return BenchRefusal::Owned;
	}
	if (U.For == Kit::Pistol && !bHasPistol)
	{
		return BenchRefusal::NeedsPistol;
	}
	for (int I = 0; I < Index; ++I)
	{
		if (Upgrades()[I].For == U.For && !Finished[I])
		{
			return BenchRefusal::NeedsPrevious;
		}
	}
	if (Have.Count(Item::Parts) < U.Parts)
	{
		return BenchRefusal::Parts;
	}
	return BenchRefusal::None;
}

LampTuning LampFor(const Done& Finished)
{
	LampTuning T;
	if (Finished[UpgradeIndex("LampReflector")])
	{
		T.WhiteLumens = 650.0 / 450.0;
		T.WhiteReach = 1.25;
	}
	if (Finished[UpgradeIndex("LampDriver")])
	{
		T.CellLife = 1.5;
	}
	if (Finished[UpgradeIndex("LampRedDiffuser")])
	{
		T.RedLumens = 40.0 / 22.0;
		T.RedReach = 9.0 / 7.0;
	}
	return T;
}

RopeTuning RopeFor(const Done& Finished)
{
	RopeTuning T;
	if (Finished[UpgradeIndex("RopeProtectors")])
	{
		T.EdgeWear = 0.5;
	}
	if (Finished[UpgradeIndex("RopeFootloop")])
	{
		T.ClimbRate = 1.15;
	}
	if (Finished[UpgradeIndex("RopeCowstails")])
	{
		T.RigTime = 0.85;
	}
	return T;
}

PistolTuning PistolFor(const Done& Finished)
{
	PistolTuning T;
	if (Finished[UpgradeIndex("PistolGrip")])
	{
		T.Sway = 0.6;
	}
	if (Finished[UpgradeIndex("PistolSights")])
	{
		T.bGlowSights = true;
	}
	return T;
}
} // namespace TD::Craft
