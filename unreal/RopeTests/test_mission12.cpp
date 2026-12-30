// THE DROP - mission 1.2 tests: the two-point anchor's geometry (Mission/TDAnchorMath) and the mission's steps, in order
// and out of it (Mission/TDMission12).
// g++ -std=c++17 -Wall -Wextra -Wpedantic -O2 test_mission12.cpp ../Source/TheDrop/Mission/TDMission12.cpp ../Source/TheDrop/Mission/TDAnchorMath.cpp -o test_mission12
#include "../Source/TheDrop/Mission/TDMission12.h"

#include <cmath>
#include <cstdio>

using namespace TD::Mission;
namespace E12 = TD::Mission::Edge12;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

bool Near(double A, double B, double Tol) { return std::fabs(A - B) <= Tol; }

// ------------------------------------------------------------------ the geometry
void TestLegFactor()
{
	Report("a_factor_0", Near(LegFactor(0.0), 0.5, 1e-9), "side by side: half each");
	Report("a_factor_60", Near(LegFactor(60.0), 0.577, 0.001), "60 degrees: 58 %");
	Report("a_factor_90", Near(LegFactor(90.0), 0.7071, 0.001), "90 degrees: 71 %");
	Report("a_factor_120", Near(LegFactor(120.0), 1.0, 1e-6), "120 degrees: the whole load on each");
	Report("a_factor_150", LegFactor(150.0) > 1.9 && LegFactor(180.0) < 200.0, "beyond: more than the load, and no division by zero at 180");
}

// A symmetrical site: anchors 10 m back and 4 m to each side of the middle line, the lip along X at Y 0 (the hole at Y < 0).
const Point3 LipA{-1.5, 0.0, -0.2};
const Point3 LipB{1.5, 0.0, -0.2};
const Point3 Left{-4.0, 12.5, 0.6};
const Point3 Right{4.0, 12.5, 0.6};

void TestCheck()
{
	const MasterCheck Good = CheckMaster(Left, Right, {0.0, 2.5, 0.4}, LipA, LipB);
	Report("c_good", Good.bOk && Good.Why == Reason::None && Near(Good.AngleDeg, 43.6, 0.2) && Near(Good.ToEdge, 2.5, 1e-9) && Near(Good.OffLineDeg, 0.0, 0.1),
		"2.5 m from the lip, in line: good");
	Report("c_good_factor", Near(Good.Factor, LegFactor(Good.AngleDeg), 1e-9), "the share goes with the angle");
	const MasterCheck Wide = CheckMaster(Left, Right, {0.0, 11.0, 0.4}, LipA, LipB);
	Report("c_too_wide", !Wide.bOk && Wide.Why == Reason::TooWide && Wide.AngleDeg > 120.0 && Wide.Factor > 1.0, "just in front of the anchors: far too wide, before too far");
	const MasterCheck Far = CheckMaster(Left, Right, {0.0, 6.0, 0.4}, LipA, LipB);
	Report("c_too_far", !Far.bOk && Far.Why == Reason::TooFar && Far.AngleDeg < 90.0, "6 m from the lip: narrow enough, but too far");
	Report("c_edge_near", CheckMaster(Left, Right, {0.0, 1.51, 0.4}, LipA, LipB).bOk && CheckMaster(Left, Right, {0.0, 1.49, 0.4}, LipA, LipB).Why == Reason::TooClose,
		"1.5 m from the lip is the line");
	Report("c_edge_far", CheckMaster(Left, Right, {0.0, 4.49, 0.4}, LipA, LipB).bOk && CheckMaster(Left, Right, {0.0, 4.51, 0.4}, LipA, LipB).Why == Reason::TooFar,
		"4.5 m from the lip is the line");
	const MasterCheck Aside = CheckMaster(Left, Right, {5.0, 2.0, 0.4}, LipA, LipB);
	Report("c_not_in_line", !Aside.bOk && Aside.Why == Reason::NotTowardsEdge && Aside.OffLineDeg > 30.0, "off to the side: it would pull on one leg");
	const MasterCheck Behind = CheckMaster({-1.0, 2.2, 0.6}, {1.0, 2.2, 0.6}, {0.0, 4.4, 0.4}, LipA, LipB);
	Report("c_wrong_side", !Behind.bOk && Behind.Why == Reason::NotTowardsEdge && Behind.OffLineDeg > 150.0, "the anchors between you and the edge: wrong side");
	const MasterCheck Long = CheckMaster({-4.0, 17.0, 0.6}, Right, {0.0, 2.5, 0.4}, LipA, LipB);
	Report("c_leg_too_long", !Long.bOk && Long.Why == Reason::LegTooLong && Long.LongestLeg > 14.0, "15 m to one anchor: the rope doesn't reach");
	const MasterCheck Between = CheckMaster(Left, Right, {0.0, 12.5, 0.6}, LipA, LipB);
	Report("c_between", Near(Between.AngleDeg, 180.0, 1e-6) && Between.Why == Reason::TooWide && std::isfinite(Between.Factor), "right between the anchors: 180, still a number");
	const MasterCheck At = CheckMaster(Left, Right, Left, LipA, LipB);
	Report("c_on_anchor", std::isfinite(At.AngleDeg) && std::isfinite(At.Factor) && !At.bOk, "standing on an anchor breaks nothing");
	const MasterCheck Point = CheckMaster(Left, Right, {0.0, 2.5, 0.4}, {0.0, 0.0, -0.2}, {0.0, 0.0, -0.2});
	Report("c_lip_is_a_point", Point.bOk && Near(Point.ToEdge, 2.5, 1e-9), "a lip of no length is a point");
}

// L_M1_TheEdge as unreal/Python/td_ue_edge.py lays it out: the lamp column, the engine's tow eyes and the clean lip.
void TestLevel()
{
	const Point3 Lamp{54.0, 2.4, 0.62};
	const Point3 EyeL{65.24, 3.95, 0.62};
	const Point3 EyeR{65.24, 5.65, 0.62};
	const Point3 From{61.12, -8.73, -0.21};
	const Point3 To{63.96, -7.63, -0.19};
	const double Mx = 0.5 * (From.X + To.X), My = 0.5 * (From.Y + To.Y);
	const Point3 At{Mx - 0.31 * 2.5, My + 0.95 * 2.5, 0.42};   // 2.5 m back from the middle of the lip
	for (const Point3& Eye : {EyeL, EyeR})
	{
		const MasterCheck C = CheckMaster(Lamp, Eye, At, From, To);
		Report("l_level_good", C.bOk && C.AngleDeg > 50.0 && C.AngleDeg < 75.0, "2.5 m from the middle of the lip is good with either tow eye");
	}
	const MasterCheck Near1 = CheckMaster(Lamp, EyeL, {60.0, 1.0, 0.5}, From, To);
	Report("l_level_wide", Near1.Why == Reason::TooWide && Near1.AngleDeg > 120.0, "by the engine it is too wide first");
	const MasterCheck Walk = CheckMaster(Lamp, EyeL, {61.0, -3.0, 0.5}, From, To);
	Report("l_level_further", Walk.Why == Reason::TooFar, "half way it says further");
}

// ------------------------------------------------------------------ the steps
struct Seen
{
	std::vector<E12::Cue> All;
	int Count(E12::CueKind Kind) const
	{
		int N = 0;
		for (const E12::Cue& C : All) { N += C.Kind == Kind; }
		return N;
	}
	bool Has(E12::CueKind Kind, const std::string& Text) const
	{
		for (const E12::Cue& C : All) { if (C.Kind == Kind && C.Text.find(Text) != std::string::npos) { return true; } }
		return false;
	}
};

Seen Run(E12::Mission& M, double Seconds, const E12::Input& In)
{
	Seen S;
	for (double T = 0.0; T < Seconds; T += 1.0 / 60.0)
	{
		for (const E12::Cue& C : M.Tick(1.0 / 60.0, In)) { S.All.push_back(C); }
	}
	return S;
}

void TestOrder()
{
	using K = E12::CueKind;
	using S = E12::Step;
	E12::Mission M;
	E12::Input In;
	Seen A = Run(M, 1.9, In);
	Report("e_quiet_start", A.All.empty(), "nothing in the first two seconds");
	A = Run(M, 0.5, In);
	Report("e_moss", A.Count(K::Radio) == 1 && A.Has(K::Radio, "M12_Moss_01") && A.Has(K::Prompt, "white helmet") && M.GetStep() == S::Arrive, "Moss comes on, and the help says who to find");
	A = Run(M, 30.0, In);
	Report("e_waits_for_talk", A.All.empty() && M.GetStep() == S::Arrive, "it waits for the talk, without nagging");
	A = Run(M, 15.0, In);
	Report("e_reminds", A.Count(K::Prompt) == 1, "after a while it says so again, once");

	In.bKitOffered = true;
	In.bBusy = true;    // she is still talking
	A = Run(M, 4.0, In);
	Report("e_kit_waits_its_turn", M.GetStep() == S::Kit && A.Count(K::Prompt) == 0, "the help waits until she has finished");
	In.bBusy = false;
	A = Run(M, 0.1, In);
	Report("e_kit_help", A.Count(K::Prompt) == 1 && A.Has(K::Prompt, "anchor kit"), "then it says where the kit is");

	In.bKitTaken = true;
	A = Run(M, 0.1, In);
	Report("e_anchors", M.GetStep() == S::Anchors && A.Has(K::Prompt, "Pick two anchors"), "two anchors");
	In.AnchorsSlung = 1;
	A = Run(M, 0.1, In);
	Report("e_one_is_none", M.GetStep() == S::Anchors && A.Has(K::Prompt, "find a second"), "one slung: it asks for another");
	In.AnchorsSlung = 2;
	A = Run(M, 5.0, In);
	Report("e_master", M.GetStep() == S::Master && A.Count(K::Prompt) == 0, "the master point brings its own line, no help text over it");
	In.bTied = true;
	A = Run(M, 0.1, In);
	Report("e_load", M.GetStep() == S::Load && A.Has(K::Prompt, "Lean on it"), "lean on it");
	In.bLoaded = true;
	A = Run(M, 0.1, In);
	Report("e_edge", M.GetStep() == S::Edge && A.Has(K::Prompt, "edge roller"), "the roller");
	In.bRollerSet = true;
	A = Run(M, 6.0, In);
	Report("e_say_go", M.GetStep() == S::SayGo && A.Count(K::SayGo) == 1 && A.Has(K::SayGo, "M12_Ruiz_SayGo") && A.Count(K::Prompt) == 0, "she says it once, and nothing talks over her");
	In.bGoSaid = true;
	A = Run(M, 0.1, In);
	Report("e_over", M.GetStep() == S::Over && A.Has(K::Prompt, "R to clip in"), "clip in");
	In.bOnRope = true;
	In.BelowLip = -0.9;
	A = Run(M, 0.1, In);
	Report("e_on_rope_help", M.GetStep() == S::Over && A.Has(K::Prompt, "let rope through"), "on the rope: how to go down");
	In.BelowLip = 2.9;
	Run(M, 1.0, In);
	Report("e_not_yet", M.GetStep() == S::Over, "2.9 m down is not over");
	In.BelowLip = 3.1;
	A = Run(M, 0.1, In);
	Report("e_done", M.GetStep() == S::Done && A.Count(K::Done) == 1 && A.Has(K::Radio, "M12_Moss_02"), "3 m under the lip: Moss, and done");
	A = Run(M, 120.0, In);
	Report("e_done_once", A.All.empty(), "nothing after done");
}

void TestOutOfOrder()
{
	using K = E12::CueKind;
	using S = E12::Step;
	// 3 m down without the rope is a fall, not the mission
	{
		E12::Mission M;
		E12::Input In;
		In.bKitOffered = In.bKitTaken = In.bTied = In.bLoaded = In.bRollerSet = In.bGoSaid = true;
		In.AnchorsSlung = 2;
		In.BelowLip = 40.0;
		Run(M, 3.0, In);
		Report("o_fell", M.GetStep() == S::Over, "a fall past the lip is not going over it");
	}
	// everything already true: straight through, each step's cues still told, and only once
	{
		E12::Mission M;
		E12::Input In;
		In.bKitOffered = In.bKitTaken = In.bTied = In.bLoaded = In.bRollerSet = true;
		In.AnchorsSlung = 3;
		const Seen A = Run(M, 0.05, In);
		Report("o_skips", M.GetStep() == S::SayGo && A.Count(K::SayGo) == 1 && A.Count(K::Radio) == 0, "steps already done are passed at once, also in the first two seconds");
	}
	// the talk before Moss: he stays quiet instead of sending you to her again
	{
		E12::Mission M;
		E12::Input In;
		In.bKitOffered = true;
		const Seen A = Run(M, 5.0, In);
		Report("o_quick_talk", M.GetStep() == S::Kit && A.Count(K::Radio) == 0, "found her before the radio came on");
	}
	// off the rope and on again: the help follows
	{
		E12::Mission M;
		E12::Input In;
		In.bKitOffered = In.bKitTaken = In.bTied = In.bLoaded = In.bRollerSet = In.bGoSaid = true;
		In.AnchorsSlung = 2;
		Run(M, 1.0, In);
		In.bOnRope = true;
		Run(M, 1.0, In);
		In.bOnRope = false;
		const Seen A = Run(M, 0.1, In);
		Report("o_off_again", M.GetStep() == S::Over && A.Has(K::Prompt, "R to clip in"), "unclipped again: it says how to clip in");
	}
}

void TestWords()
{
	const Point3 At{0.0, 2.5, 0.4};
	const MasterCheck Good = CheckMaster(Left, Right, At, LipA, LipB);
	Report("w_good", E12::MasterLine(Good, false) == "Angle 44: each leg takes 54 %   [E] Tie the master point", E12::MasterLine(Good, false).c_str());
	Report("w_good_pad", E12::MasterLine(Good, true).find("[X] Tie") != std::string::npos, "a pad has no E");
	MasterCheck C;
	C.Why = Reason::TooWide;
	C.AngleDeg = 128.0;
	C.Factor = LegFactor(128.0);
	Report("w_wide", E12::MasterLine(C, false).find("Too wide: 128. Each leg would carry more than the load. Step back") == 0, E12::MasterLine(C, false).c_str());
	C.AngleDeg = 104.0;
	C.Factor = LegFactor(104.0);
	Report("w_wide_but_less", E12::MasterLine(C, false).find("81 % of the load") != std::string::npos, E12::MasterLine(C, false).c_str());
	int Named = 0;
	for (const Reason R : {Reason::None, Reason::LegTooLong, Reason::TooWide, Reason::TooFar, Reason::TooClose, Reason::NotTowardsEdge})
	{
		C.Why = R;
		C.LongestLeg = 15.2;
		Named += !E12::MasterLine(C, false).empty() && E12::MasterLine(C, false).size() < 100 && ReasonName(R)[0] != '?';
	}
	Report("w_every_reason", Named == 6, "every reason has a line, and none runs off the screen");
	// every help text that names a key has its own wording for a pad
	const char* Keys[] = {"hold E", "R to", "Hold E"};
	E12::Mission M;
	E12::Input In;
	Seen All;
	const auto Add = [&All, &M, &In]() { for (const E12::Cue& Q : Run(M, 0.1, In).All) { All.All.push_back(Q); } };
	Run(M, 2.5, In);
	In.bKitOffered = true; Add();
	In.bKitTaken = true; Add();
	In.AnchorsSlung = 1; Add();
	In.AnchorsSlung = 2; Add();
	In.bTied = true; Add();
	In.bLoaded = true; Add();
	In.bRollerSet = true; Add();
	In.bGoSaid = true; Add();
	In.bOnRope = true; Add();
	int Wrong = 0, Prompts = 0;
	for (const E12::Cue& Q : All.All)
	{
		if (Q.Kind != E12::CueKind::Prompt) { continue; }
		++Prompts;
		bool bNamesKey = false;
		for (const char* Key : Keys) { bNamesKey = bNamesKey || Q.Text.find(Key) != std::string::npos; }
		Wrong += bNamesKey == Q.PadText.empty();
	}
	Report("w_pad_prompts", Prompts == 7 && Wrong == 0, "every text with a key in it has a pad's wording, the others need none");
}
}  // namespace

int main()
{
	TestLegFactor();
	TestCheck();
	TestLevel();
	TestOrder();
	TestOutOfOrder();
	TestWords();
	std::printf("mission 1.2: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
