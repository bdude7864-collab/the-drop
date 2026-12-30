// THE DROP - sleeping at a camp (who may sleep, how long, the line on the black screen) and worn-out eyes
// (heavy-lid slow blinks and far-away blur scaled by the head-movement setting). Plain C++17, no Unreal headers.
#pragma once

#include <cstdint>
#include <string>

namespace TD::Body
{
struct SleepSituation
{
	double AwakeHours = 0.0;
	double Sleepiness = 0.0;
	double Fear = 0.0;
	double NearestAwakeGlimMetres = 1e9;   // <= 40 m blocks sleep
	bool bMissionAllows = true;            // ATDMission*::bMaySleep (false in 1.1 to 1.3)
	bool bSafeOnFeet = true;               // alive, on solid ground, not on a rope, not already asleep
};

enum class SleepRefusal : std::uint8_t
{
	None,
	Unsafe,
	MissionWaiting,
	NotTired,
	Frightened,
	GlimNear
};

// True when Eli may sleep at a camp right now. Prompt is hidden whenever this is false.
bool MaySleep(const SleepSituation& In, SleepRefusal* OutWhy = nullptr);
const char* SleepRefusalText(SleepRefusal Why);

// Hours Eli sleeps: enough to clear sleepiness (1 h of sleep repays 2 h awake in TD::Body::Tired::Pass), 8 hours at most.
double SleepHoursFor(double AwakeHours, double Sleepiness);

// British words at the foot of the black screen: "Three hours.", "Five hours.", "Eight hours.".
std::string FormatSleepHoursLine(double Hours);

// Heavy-lid slow blink timing for a given scaled blur in [0..1]:
// 12 s interval and 0.35 s blink at blur 0.1; 4 s interval and 0.90 s blink at blur 1.0.
double BlinkIntervalSeconds(double ScaledBlur);
double BlinkDurationSeconds(double ScaledBlur);

// Sleep screen timeline: 1.5 s closing, 3.0 s black, 1.5 s opening (6.0 s in all).
constexpr double SleepCloseSeconds = 1.5;
constexpr double SleepBlackSeconds = 3.0;
constexpr double SleepOpenSeconds = 1.5;
constexpr double SleepTotalSeconds = SleepCloseSeconds + SleepBlackSeconds + SleepOpenSeconds;

double SleepLidClosureAt(double ElapsedSeconds);
double SleepCaptionOpacityAt(double ElapsedSeconds);
double SleepMuffleAt(double ElapsedSeconds);

struct EyeInput
{
	double RawBlur = 0.0;        // Tired::GetBlur(), 0..1
	double MotionScale = 1.0;    // Head-movement setting, 0..1+
	bool bFalling = false;
	bool bClimbingEdge = false;
	bool bAiming = false;
};

struct EyeOutput
{
	double EffectiveBlur = 0.0;  // 0..1, drives far-away softness
	double LidClosure = 0.0;     // 0 open .. 1 shut
	bool bBlinking = false;
};

class TiredEyes
{
public:
	EyeOutput Tick(double Dt, const EyeInput& In);
	void TriggerBlinkNow(double ScaledBlur);
	void Reset();

	bool IsBlinking() const { return bBlinking; }
	double GetTimeUntilNextBlink() const { return NextBlinkIn; }

private:
	bool bBlinking = false;
	bool bArmed = false;
	double NextBlinkIn = 0.0;
	double BlinkElapsed = 0.0;
	double ActiveDuration = 0.5;
};
} // namespace TD::Body
