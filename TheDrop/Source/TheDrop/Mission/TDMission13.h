// THE DROP - mission 1.3 "Halloran Court", as plain logic (no engine types), so it can be tested offline and in Unreal
// automation tests:
//   - Flammable mains gas (% LEL) accumulation and clearing (World/TDFlammableZone, Body/TDGasMonitorComponent)
//   - Call-out search answer phrasing ("Three knocks. Below you, to the left, faint.") (Mission/TDCallOutComponent)
//   - Stretcher guide-line brake, damped pendulum and corner-rub knocks (Mission/TDStretcherLine)
//   - The 10 playable steps + Done of Mission 1.3 (Mission/TDMissionCourt), working in any order the player invents.
#pragma once

#include "TDAnchorMath.h"

#include <string>
#include <vector>

namespace TD::Mission::Court13
{
// ------------------------------------------------------------------ 1. Flammable gas (% LEL)
double StepFlammableLel(double CurrentLel, bool bLeaking, double RisePerMinute, double FallPerMinute, double MaxLel, double DtSeconds);

// 0 = clear, 1 = low alarm (10 %: 1 beep/s), 2 = high alarm (20 %: fast double beeps).
int FlammableAlarmLevel(double LelPercent);

// ------------------------------------------------------------------ 3. Calling and listening
// Formats what a hearing player would know from a call point at TargetM relative to PlayerM and the player's flat look
// direction LookDir2D: "Three knocks. Below you, to the left, faint."
std::string DescribeCallAnswer(const Point3& PlayerM, const Point3& LookDir2D, const Point3& TargetM, double HearMetres, int FloorsBetween = 0);

// ------------------------------------------------------------------ 4. Stretcher brake & damped pendulum
struct StretcherTuning
{
	double TopSpeedMps = 0.7;         // top lowering speed, m/s
	double AccelTimeS = 2.0;          // 2 s to reach top speed
	double StopTimeS = 0.42;          // stops within half a second when let go
	double RubMaxSpeedMps = 0.35;     // faster than this at a Rub knocks the corner
	double KnockHoldS = 3.0;          // stops and swings for 3 s on a knock
	double HaulSeconds = 9.0;         // empty stretcher hauled up to the flat in 9 s
	double BridleLengthM = 1.15;      // effective pendulum length under the two pulleys
	double DampingRatio = 0.22;       // damped swing
	double WindRadPerSec2 = 0.14;     // gentle wind excitation
	double GravityMps2 = 9.81;
};

struct StretcherState
{
	double Progress01 = 0.0;          // 0 at FlatEnd, 1 at RimEnd
	double SpeedMps = 0.0;            // along the line, m/s
	double SwingRad = 0.0;            // pendulum angle, radians
	double SwingVelRad = 0.0;         // rad/s
	double KnockPauseLeft = 0.0;      // > 0 while stopped after knocking a corner
	double Time = 0.0;
	bool bHalfwayPassed = false;
	bool bLanded = false;
};

struct StretcherStepResult
{
	bool bKnocked = false;            // hit a corner > 0.35 m/s this step
	bool bHalfwayJustNow = false;     // crossed 0.5 this step
	bool bLandedJustNow = false;      // reached 1.0 this step
};

// Advances the lowering stretcher by DtSeconds along a line of LengthMetres ( Throttle01 in [0..1] ).
StretcherStepResult StepStretcherLower(StretcherState& State, double DtSeconds, double Throttle01, double LengthMetres,
	const std::vector<double>& Rubs, const StretcherTuning& Tuning = StretcherTuning());

// Formats the HUD line: "Lowering 0.4 m/s, 6 m to go".
std::string StretcherHudLine(const StretcherState& State, double LengthMetres);

// ------------------------------------------------------------------ 6. Mission 1.3 state machine
enum class Step
{
	Roof,      // clip in and go over the back parapet
	Search,    // stop at a floor and call: H, then listen
	Gas,       // shut the gas cock, switch off the fuse board (< 10 % LEL), under 10 % where Ana lies
	Ana,       // talk to Ana -> outcome M13_Free
	Crib,      // set the wooden block under the wardrobe's edge
	Lift,      // lift the wardrobe (4 s) + Creep(0.8) + pull Ana clear (2.5 s)
	Line,      // pull in the throw line (2 s) and sling two good anchors in different groups -> stretcher Coming
	StrapIn,   // strap Ana into the stretcher (4 s) once it arrives
	Lower,     // lower her to the rope team at the rim
	Out,       // Creep(1.0), clip to the line and get out
	Done
};

enum class CueKind
{
	Radio,     // say this row from DT_TD_Radio
	Prompt,    // show this help text (Text for keys, PadText for pad; empty: same)
	Creep,     // trigger block creep (Strength stored in Number: 0.8 or 1.0)
	Done
};

struct Cue
{
	CueKind Kind = CueKind::Prompt;
	std::string Text;
	std::string PadText;
	double Number = 0.0;
};

struct Input
{
	bool bOnRope = false;
	double BelowRoofM = 0.0;          // m below the roof's back edge
	bool bHeardKnocks = false;        // heard Ana's knocks (from calling or walking straight into Flat)
	bool bInFlat = false;             // player stands inside Ana's flat (2A)
	bool bCockShut = false;
	bool bPowerOff = false;
	double LelAtAna = 20.0;           // % LEL where Ana lies
	bool bAnaTalked = false;          // talk outcome M13_Free
	bool bBlockSet = false;
	bool bWardrobeUp = false;
	bool bPulledClear = false;
	bool bLinePulledIn = false;
	int AnchorsSlung = 0;             // good anchors slung in distinct groups
	bool bStretcherHere = false;      // empty stretcher has arrived at the flat (Waiting or beyond)
	bool bStrappedIn = false;
	bool bStretcherHalf = false;
	bool bStretcherLanded = false;
	bool bRodeOut = false;

	// Side events during Search / exploration (work in any order, emitted at most once each):
	bool bCalledAny = false;
	bool bCalledFloor5 = false;
	bool bCalledFloor3 = false;
	bool bDummySeen = false;
	bool bHeardFirstCall = false;     // first time Call_Ana answered a call-out

	bool bBusy = false;               // talking, holding E, listening or another toast up
};

struct Tuning
{
	double StartDelay = 2.0;          // s before Moss and Ruiz come on
	double RemindEvery = 40.0;
	double DoneBelowRoofM = 1.0;      // 1 m below the roof's edge
	double SafeLelPercent = 10.0;     // under 10 % LEL
	int AnchorsNeeded = 2;
};

class Mission
{
public:
	explicit Mission(Tuning InTuning = Tuning()) : T(InTuning) {}

	std::vector<Cue> Tick(double Dt, const Input& In);

	Step GetStep() const { return Now; }
	void SetStepForGoto(Step Target);

private:
	bool IsDone(const Input& In) const;
	void Enter(Step Next, std::vector<Cue>& Out);
	Cue Help(const Input& In) const;

	Tuning T;
	Step Now = Step::Roof;
	double Clock = 0.0;
	double HelpIn = 0.0;
	int HelpFor = 0;
	bool bStarted = false;

	bool bSentListen = false;
	bool bSentHollis = false;
	bool bSentFerreira = false;
	bool bSentDummy = false;
	bool bSentHeard = false;
	bool bSentGas = false;
	bool bSentLiftCreep = false;
	bool bSentHalf = false;
};

// Refusal line when trying the fuse board at >= 10 % LEL: "Not with the meter at 34 %. A switch is a spark."
std::string FuseRefusalLine(double LelPercent);

const char* StepName(Step S);
bool ParseStep(const std::string& Name, Step& OutStep);
}  // namespace TD::Mission::Court13
