// THE DROP - the missions in a row, as plain data (no engine types), so it can be tested: which level each mission
// plays in, and which one comes after it. UTDGameInstance saves the last one reached and opens their levels.
#pragma once

#include <string>
#include <vector>

namespace TD::Mission
{
struct RowMission
{
	const char* Id;      // as the save has it: "M11"
	const char* Level;   // the map's short name; they are all in /Game/TheDrop/Maps
};

const std::vector<RowMission>& MissionRow();

// nullptr for a mission or a level that isn't in the row ("None" and "" included).
const RowMission* FindMission(const std::string& Id);
const RowMission* MissionInLevel(const std::string& Level);   // by the short name, in capitals or not

// The one after it; nullptr after the last one, and for a mission that isn't in the row.
const RowMission* MissionAfter(const std::string& Id);
}  // namespace TD::Mission
