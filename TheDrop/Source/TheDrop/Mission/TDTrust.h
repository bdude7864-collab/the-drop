// THE DROP - what Lena Ward makes of him (mission 3.3). No engine types: tested in RopeTests/test_float.cpp.
//
// Nobody is talked round with words here. She counts what he did before he knew that she was watching, what he can lay on the table, and whether he can hold his tongue when it is
// called for. Whoever presses her goes backwards.
#pragma once

#include <string>

namespace TD::Mission
{
enum class Word { Fact, Press, Quiet, ShowTag, ShowGauge, ShowGirl, Enough, Right };

class Trust
{
public:
	// what she has seen from the reeds
	void Begin(bool bDoorShut, bool bFloatsBack, int Timing);       // Timing: 1 a good one, 0 a little late, -1 a guess
	void Hear(Word W);
	void HearFebruary() { bFebruary = true; }                        // the sum on the slate speaks for him

	int GetPoints() const;
	int GetShown() const { return (bTag ? 1 : 0) + (bGauge ? 1 : 0) + (bGirl ? 1 : 0); }
	// Which talk begins next: "TGN", "GN", "TN", "TG" (what he has not shown yet), or nothing: two things are enough, and so is "that's all".
	std::string Left() const;
	bool Comes() const { return GetPoints() >= 4; }

private:
	int Before = 0, Facts = 0, Pressed = 0, Silent = 0;
	bool bTag = false, bGauge = false, bGirl = false, bEnough = false, bFebruary = false;
};

bool WordFromName(const std::string& Name, Word& Out);              // the outcomes of the talk table: "Fact", "Press" ...
}  // namespace TD::Mission
