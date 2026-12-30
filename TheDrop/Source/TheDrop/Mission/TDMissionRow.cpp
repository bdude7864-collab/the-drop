#include "TDMissionRow.h"

namespace TD::Mission
{
namespace
{
// Map names come back from the engine as they were typed, so L_M1_THEEDGE is the same level.
bool SameMapName(const std::string& A, const std::string& B)
{
	if (A.size() != B.size())
	{
		return false;
	}
	for (size_t I = 0; I < A.size(); ++I)
	{
		const auto Low = [](char C) { return C >= 'A' && C <= 'Z' ? static_cast<char>(C + ('a' - 'A')) : C; };
		if (Low(A[I]) != Low(B[I]))
		{
			return false;
		}
	}
	return true;
}
}  // namespace

const std::vector<RowMission>& MissionRow()
{
	static const std::vector<RowMission> Row = {
		{"M11", "L_M1_Graybridge"},   // 2:14 a.m., the bridge job
		{"M12", "L_M1_TheEdge"},      // the first anchor, at the edge of the hole
		{"M13", "L_M1_TheCourt"},     // Halloran Court, the half that hangs
		{"M14", "L_M1_Bus41"},        // the night bus, 57 m down
		{"M15", "L_M1_DeadAir"},      // the relay, and a light let fall
		{"M16", "L_M1_Aftershock"},   // Theo under the front of the Court
		{"M17", "L_M1_CornerShop"},   // Mr Okafor, 90 m down, is closed
		{"M18", "L_M1_Cordon"},       // three mornings later, and somebody else's bolt
		{"M21", "L_M2_Permit"},       // a car park, a kettle, and the plan for the way down
		{"M22", "L_M2_StreetBelow"},  // the street that fell, and the first night under it
		{"M23", "L_M2_UnderPavement"},  // and what that street lies on
		{"M24", "L_M2_OldLowBank"},     // through the ginnel, to the pit yard and the chapel
		{"M25", "L_M2_BadAir"},         // the door that knocks, and what lies behind it
		{"M26", "L_M2_FloodPulse"},     // the pump house, and nine hours over the water in it
		{"M27", "L_M2_River"},          // the hole that nobody dug, the river, and somebody's numbers on its wall
		{"M28", "L_M2_Pool"},           // the last of her numbers, and the notebook beside it
		{"M31", "L_M3_BackDoor"},       // under the church there is another way in
		{"M32", "L_M3_NightWork"},      // a shelf in the hole's wall, and whoever is on it
		{"M33", "L_M3_Cabin"},          // ten point eight degrees, in January, in a ditch
		{"M34", "L_M3_Cathedral"},      // a shout that comes back after a second and three quarters
		{"M35", "L_M3_BathtubRing"},    // a cord through a hole in the rock, and a line every four hundred hours
		{"M36", "L_M3_TheosLine"},      // a man of sixty-one on one leg, and a hundred and forty metres
		{"M37", "L_M3_StoryBreaks"},    // ten things on a table, and three sentences; it goes on in L_M3_Stall
		{"M41", "L_M4_LastSupplies"},   // what brings two people back, and a bell that nobody knew was there
		{"M42", "L_M4_Sump"},           // two hundred and forty metres, one hand on a string
		{"M43", "L_M4_Lake"},           // a roof full of small lights, somebody else's pipe, and a lunch box
		{"M44", "L_M4_Storm"},          // the same string the other way, against a river, and nine things
		{"M45", "L_M4_WhiteFloor"},     // six hundred and fifty metres, in three places; it goes on in L_M4_OldStreet and L_M4_Rim
		{"M46", "L_M4_Hearing"},        // four things on a table, if he has them; it goes on in L_M4_Daylight, and that is the end
	};
	return Row;
}

const RowMission* FindMission(const std::string& Id)
{
	for (const RowMission& M : MissionRow())
	{
		if (Id == M.Id)
		{
			return &M;
		}
	}
	return nullptr;
}

const RowMission* MissionInLevel(const std::string& Level)
{
	for (const RowMission& M : MissionRow())
	{
		if (SameMapName(Level, M.Level))
		{
			return &M;
		}
	}
	return nullptr;
}

const RowMission* MissionAfter(const std::string& Id)
{
	const std::vector<RowMission>& Row = MissionRow();
	for (size_t I = 0; I + 1 < Row.size(); ++I)
	{
		if (Id == Row[I].Id)
		{
			return &Row[I + 1];
		}
	}
	return nullptr;
}
}  // namespace TD::Mission
