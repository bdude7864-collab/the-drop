// THE DROP - mission 1.3 "Halloran Court" offline tests:
//   - Flammable gas (% LEL) rise, fall, caps and alarm thresholds
//   - Call-out search directional/distance captions
//   - Stretcher brake ramp-up (2 s to 0.7 m/s), stop (< 0.5 s), damped pendulum, corner-rub knocks (> 0.35 m/s) and HUD
//   - Court13 mission steps in normal order, arbitrary player-invented order, and fuse refusal text
#include "../Source/TheDrop/Mission/TDMission13.h"

#include <cmath>
#include <cstdio>

using namespace TD::Mission;
namespace C13 = TD::Mission::Court13;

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

void TestFlammableGas()
{
	const double Risen = C13::StepFlammableLel(12.0, true, 30.0, 45.0, 160.0, 60.0);
	Report("g_rise_1min", Near(Risen, 42.0, 1e-6), "12 % + 30 %/min for 60 s = 42 %");
	const double Capped = C13::StepFlammableLel(150.0, true, 30.0, 45.0, 160.0, 60.0);
	Report("g_cap_max", Near(Capped, 160.0, 1e-6), "capped at MaxLel 160 %");
	const double Fallen = C13::StepFlammableLel(45.0, false, 30.0, 45.0, 160.0, 60.0);
	Report("g_fall_1min", Near(Fallen, 0.0, 1e-6), "45 % - 45 %/min for 60 s = 0 %");
	const double Floor0 = C13::StepFlammableLel(5.0, false, 30.0, 45.0, 160.0, 60.0);
	Report("g_floor_0", Near(Floor0, 0.0, 1e-6), "never drops below 0 %");
	Report("g_alarms", C13::FlammableAlarmLevel(9.9) == 0 && C13::FlammableAlarmLevel(10.0) == 1
		&& C13::FlammableAlarmLevel(19.9) == 1 && C13::FlammableAlarmLevel(20.0) == 2,
		"clear < 10 %, low alarm at 10 %, high alarm at 20 %");
	Report("g_fuse_refusal", C13::FuseRefusalLine(34.2) == "Not with the meter at 34 %. A switch is a spark.",
		C13::FuseRefusalLine(34.2).c_str());
}

void TestCallCaptions()
{
	// Player at origin facing +X; target below (-6 m Z), to the left (-8 m Y), 15 m away on 22 m range -> faint.
	const std::string SpecExample = C13::DescribeCallAnswer({0.0, 0.0, 10.0}, {1.0, 0.0, 0.0}, {0.0, -13.0, 3.0}, 22.0, 1);
	Report("k_below_left_faint", SpecExample == "Three knocks. Below you, to the left, faint.", SpecExample.c_str());

	const std::string AboveRightClose = C13::DescribeCallAnswer({0.0, 0.0, 0.0}, {1.0, 0.0, 0.0}, {1.0, 3.0, 2.5}, 22.0, 0);
	Report("k_above_right_close", AboveRightClose == "Three knocks. Above you, to the right, close.", AboveRightClose.c_str());

	const std::string LevelAheadClear = C13::DescribeCallAnswer({0.0, 0.0, 5.0}, {0.0, 1.0, 0.0}, {0.5, 9.0, 5.4}, 22.0, 0);
	Report("k_level_ahead_clear", LevelAheadClear == "Three knocks. Level with you, ahead, clear.", LevelAheadClear.c_str());

	const std::string Behind = C13::DescribeCallAnswer({0.0, 0.0, 5.0}, {1.0, 0.0, 0.0}, {-10.0, 0.2, 5.0}, 22.0, 0);
	Report("k_behind", Behind.find("behind") != std::string::npos, Behind.c_str());
}

void TestStretcher()
{
	// 1. Ramp-up takes 2 s to reach 0.7 m/s, and letting go stops within 0.5 s.
	C13::StretcherState S;
	C13::StepStretcherLower(S, 1.0, 1.0, 30.0, {});
	Report("s_half_ramp", Near(S.SpeedMps, 0.35, 0.02), "1 s of full brake release reaches ~0.35 m/s");
	C13::StepStretcherLower(S, 1.05, 1.0, 30.0, {});
	Report("s_top_speed", Near(S.SpeedMps, 0.7, 0.01), "2 s reaches top speed 0.7 m/s");
	Report("s_swings_on_start", std::fabs(S.SwingRad) > 0.005, "starting and wind move the pendulum");

	C13::StepStretcherLower(S, 0.48, 0.0, 30.0, {});
	Report("s_stops_under_half_sec", S.SpeedMps == 0.0, "letting go stops within half a second");

	// 2. Corner rub faster than 0.35 m/s knocks and holds for 3 s; <= 0.35 m/s glides past cleanly.
	C13::StretcherState Fast;
	bool bKnocked = false;
	for (int I = 0; I < 100 && !bKnocked; ++I)
	{
		bKnocked = C13::StepStretcherLower(Fast, 0.05, 1.0, 10.0, {0.10}).bKnocked;
	}
	Report("s_rub_knock", bKnocked && Fast.SpeedMps == 0.0 && Near(Fast.KnockPauseLeft, 3.0, 0.1),
		"crossing a Rub > 0.35 m/s knocks, stops and holds 3 s");

	C13::StretcherState Gentle;
	bool bGentleKnocked = false;
	while (Gentle.Progress01 < 0.25)
	{
		bGentleKnocked = bGentleKnocked || C13::StepStretcherLower(Gentle, 0.05, 0.45, 10.0, {0.10}).bKnocked;
	}
	Report("s_rub_gentle", !bGentleKnocked, "crossing a Rub <= 0.35 m/s passes smoothly without knocking");

	// 3. Halfway cue, HUD line and landing.
	C13::StretcherState Full;
	Full.Progress01 = 0.4;
	Full.SpeedMps = 0.4;
	Report("s_hud_line", C13::StretcherHudLine(Full, 10.0) == "Lowering 0.4 m/s, 6 m to go",
		C13::StretcherHudLine(Full, 10.0).c_str());

	bool bSawHalf = false, bSawLand = false;
	for (int I = 0; I < 400 && !Full.bLanded; ++I)
	{
		const C13::StretcherStepResult R = C13::StepStretcherLower(Full, 0.1, 1.0, 10.0, {});
		bSawHalf = bSawHalf || R.bHalfwayJustNow;
		bSawLand = bSawLand || R.bLandedJustNow;
	}
	Report("s_half_and_land", bSawHalf && bSawLand && Full.bLanded && Near(Full.Progress01, 1.0, 1e-9),
		"crosses halfway once and lands cleanly at 1.0");
}

bool HasCue(const std::vector<C13::Cue>& Cues, C13::CueKind K, const std::string& Sub = "")
{
	for (const C13::Cue& C : Cues)
	{
		if (C.Kind == K && (Sub.empty() || C.Text.find(Sub) != std::string::npos))
		{
			return true;
		}
	}
	return false;
}

void TestMissionSteps()
{
	using S = C13::Step;
	using K = C13::CueKind;
	C13::Mission M;
	C13::Input In;

	auto Step = [&](double Dt) { return M.Tick(Dt, In); };

	Report("m_quiet_start", Step(1.5).empty() && M.GetStep() == S::Roof, "quiet for first 2 s on roof");
	auto C = Step(0.6);
	Report("m_roof_intro", HasCue(C, K::Radio, "M13_Moss_01") && HasCue(C, K::Radio, "M13_Ruiz_01")
		&& HasCue(C, K::Prompt, "Clip in"), "Moss & Ruiz open on the roof");

	In.bOnRope = true;
	In.BelowRoofM = 1.2;
	C = Step(0.1);
	Report("m_search", M.GetStep() == S::Search && HasCue(C, K::Prompt, "call: H"), "1 m below roof -> Search");

	In.bCalledAny = true;
	In.bCalledFloor5 = true;
	In.bDummySeen = true;
	C = Step(0.1);
	Report("m_side_radios", HasCue(C, K::Radio, "M13_Moss_Listen") && HasCue(C, K::Radio, "M13_Moss_Hollis")
		&& HasCue(C, K::Radio, "M13_Eli_Dummy"), "call, floor 5 and dummy lines fire");

	In.bCalledFloor3 = true;
	In.bHeardFirstCall = true;
	In.bHeardKnocks = true;
	In.bInFlat = true;
	C = Step(0.1);
	Report("m_gas_enter", M.GetStep() == S::Gas && HasCue(C, K::Radio, "M13_Moss_Ferreira")
		&& HasCue(C, K::Radio, "M13_Eli_Heard") && HasCue(C, K::Radio, "M13_Moss_Gas"),
		"heard knocks + in flat -> Gas with M13_Moss_Gas");

	In.bCockShut = true;
	In.bPowerOff = true;
	In.LelAtAna = 14.0;
	Step(0.1);
	Report("m_gas_waits_under_10", M.GetStep() == S::Gas, "14 % LEL at Ana is still not safe");
	In.LelAtAna = 8.5;
	Step(0.1);
	Report("m_ana", M.GetStep() == S::Ana, "cock shut, power off and < 10 % -> Ana");

	In.bAnaTalked = true;
	C = Step(0.1);
	Report("m_crib", M.GetStep() == S::Crib && HasCue(C, K::Prompt, "block"), "M13_Free -> Crib");

	In.bBlockSet = true;
	C = Step(0.1);
	Report("m_lift", M.GetStep() == S::Lift && HasCue(C, K::Prompt, "Lift the wardrobe"), "block set -> Lift");

	In.bWardrobeUp = true;
	C = Step(0.1);
	Report("m_lift_creep", M.GetStep() == S::Lift && HasCue(C, K::Creep) && HasCue(C, K::Prompt, "Pull Ana clear"),
		"wardrobe up triggers Creep(0.8) and PullClear");

	In.bPulledClear = true;
	C = Step(0.1);
	Report("m_line", M.GetStep() == S::Line && HasCue(C, K::Prompt, "Pull in the line"), "pulled clear -> Line");

	In.bLinePulledIn = true;
	In.AnchorsSlung = 2;
	In.bStretcherHere = true;
	C = Step(0.1);
	Report("m_strap", M.GetStep() == S::StrapIn && HasCue(C, K::Prompt, "Strap her in"), "2 anchors + stretcher here -> StrapIn");

	In.bStrappedIn = true;
	C = Step(0.1);
	Report("m_lower", M.GetStep() == S::Lower, "strapped in -> Lower");

	In.bStretcherHalf = true;
	C = Step(0.1);
	Report("m_lower_half", HasCue(C, K::Radio, "M13_Ana_Half"), "halfway down -> M13_Ana_Half");

	In.bStretcherLanded = true;
	C = Step(0.1);
	Report("m_out", M.GetStep() == S::Out && HasCue(C, K::Radio, "M13_Ruiz_GotHer")
		&& HasCue(C, K::Creep) && HasCue(C, K::Radio, "M13_Moss_Out"),
		"landed -> Out with Ruiz GotHer, Creep(1.0) and Moss Out");

	In.bRodeOut = true;
	C = Step(0.1);
	Report("m_done", M.GetStep() == S::Done && HasCue(C, K::Done), "RideOut -> Done");

	// Out-of-order: player rappels straight into Flat and clears gas BEFORE calling -> skips straight to Ana!
	C13::Mission OutOfOrder;
	C13::Input Early;
	Early.bOnRope = true;
	Early.BelowRoofM = 12.0;
	Early.bInFlat = true;
	Early.bHeardKnocks = true;   // she knocks when he walks in
	Early.bCockShut = true;
	Early.bPowerOff = true;
	Early.LelAtAna = 3.0;
	OutOfOrder.Tick(0.1, Early);
	Report("m_any_order_gas_first", OutOfOrder.GetStep() == S::Ana, "doing gas before calling skips straight to Ana");

	S Parsed = S::Roof;
	Report("m_parse_goto", C13::ParseStep("StrapIn", Parsed) && Parsed == S::StrapIn && C13::ParseStep("gas", Parsed) && Parsed == S::Gas,
		"ParseStep resolves goto names case-insensitively");
}
}  // namespace

int main()
{
	TestFlammableGas();
	TestCallCaptions();
	TestStretcher();
	TestMissionSteps();
	std::printf("mission 1.3: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
