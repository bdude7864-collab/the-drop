// THE DROP - tests for the missions in a row: their order, their levels, and what an old save or another level gives.
//   g++ -std=c++17 -O2 -Wall -Wextra -o test_row test_row.cpp ../Source/TheDrop/Mission/TDMissionRow.cpp
#include "../Source/TheDrop/Mission/TDMissionRow.h"

#include <cstdio>
#include <set>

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
}  // namespace

int main()
{
	const std::vector<RowMission>& Row = MissionRow();
	Report("r_first", !Row.empty() && std::string(Row.front().Id) == "M11" && std::string(Row.front().Level) == "L_M1_Graybridge",
	       "a new game starts with the bridge job");
	std::set<std::string> Ids, Levels;
	for (const RowMission& M : Row)
	{
		Ids.insert(M.Id);
		Levels.insert(M.Level);
	}
	Report("r_unique", Ids.size() == Row.size() && Levels.size() == Row.size(), "no mission and no level twice");
	Report("r_after", MissionAfter("M11") != nullptr && std::string(MissionAfter("M11")->Id) == "M12"
	       && MissionAfter("M12") != nullptr && std::string(MissionAfter("M12")->Level) == "L_M1_TheCourt"
	       && MissionAfter("M13") != nullptr && std::string(MissionAfter("M13")->Level) == "L_M1_Bus41"
	       && MissionAfter("M14") != nullptr && std::string(MissionAfter("M14")->Level) == "L_M1_DeadAir"
	       && MissionAfter("M15") != nullptr && std::string(MissionAfter("M15")->Level) == "L_M1_Aftershock"
	       && MissionAfter("M16") != nullptr && std::string(MissionAfter("M16")->Level) == "L_M1_CornerShop"
	       && MissionAfter("M17") != nullptr && std::string(MissionAfter("M17")->Level) == "L_M1_Cordon"
	       && MissionAfter("M18") != nullptr && std::string(MissionAfter("M18")->Level) == "L_M2_Permit"
	       && MissionAfter("M21") != nullptr && std::string(MissionAfter("M21")->Level) == "L_M2_StreetBelow"
	       && MissionAfter("M22") != nullptr && std::string(MissionAfter("M22")->Level) == "L_M2_UnderPavement"
	       && MissionAfter("M23") != nullptr && std::string(MissionAfter("M23")->Level) == "L_M2_OldLowBank"
	       && MissionAfter("M24") != nullptr && std::string(MissionAfter("M24")->Level) == "L_M2_BadAir"
	       && MissionAfter("M25") != nullptr && std::string(MissionAfter("M25")->Level) == "L_M2_FloodPulse"
	       && MissionAfter("M26") != nullptr && std::string(MissionAfter("M26")->Level) == "L_M2_River"
	       && MissionAfter("M27") != nullptr && std::string(MissionAfter("M27")->Level) == "L_M2_Pool"
	       && MissionAfter("M28") != nullptr && std::string(MissionAfter("M28")->Level) == "L_M3_BackDoor"
	       && MissionAfter("M31") != nullptr && std::string(MissionAfter("M31")->Level) == "L_M3_NightWork"
	       && MissionAfter("M32") != nullptr && std::string(MissionAfter("M32")->Level) == "L_M3_Cabin"
	       && MissionAfter("M33") != nullptr && std::string(MissionAfter("M33")->Level) == "L_M3_Cathedral"
	       && MissionAfter("M34") != nullptr && std::string(MissionAfter("M34")->Level) == "L_M3_BathtubRing"
	       && MissionAfter("M35") != nullptr && std::string(MissionAfter("M35")->Level) == "L_M3_TheosLine"
	       && MissionAfter("M36") != nullptr && std::string(MissionAfter("M36")->Level) == "L_M3_StoryBreaks"
	       && MissionAfter("M37") != nullptr && std::string(MissionAfter("M37")->Level) == "L_M4_LastSupplies"
	       && MissionAfter("M41") != nullptr && std::string(MissionAfter("M41")->Level) == "L_M4_Sump"
	       && MissionAfter("M42") != nullptr && std::string(MissionAfter("M42")->Level) == "L_M4_Lake"
	       && MissionAfter("M43") != nullptr && std::string(MissionAfter("M43")->Level) == "L_M4_Storm"
	       && MissionAfter("M44") != nullptr && std::string(MissionAfter("M44")->Level) == "L_M4_WhiteFloor"
	       && MissionAfter("M45") != nullptr && std::string(MissionAfter("M45")->Level) == "L_M4_Hearing" && MissionAfter("M46") == nullptr, "1.1 to 1.8, 2.1 to 2.8, 3.1 to 3.7, 4.1 to 4.6, and then nothing");
	Report("r_last", MissionAfter(Row.back().Id) == nullptr, "nothing after the last one");
	Report("r_old_save", FindMission("None") == nullptr && FindMission("") == nullptr && MissionAfter("None") == nullptr,
	       "an old save has no mission: None finds none");
	Report("r_level", MissionInLevel("l_m1_theedge") != nullptr && std::string(MissionInLevel("l_m1_theedge")->Id) == "M12",
	       "a level is found by its name, in capitals or not");
	Report("r_other_level", MissionInLevel("L_HalloranCourt") == nullptr && MissionInLevel("L_M1") == nullptr && MissionInLevel("") == nullptr,
	       "the street, the rope lab and the rest are no missions");
	std::printf("row: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
