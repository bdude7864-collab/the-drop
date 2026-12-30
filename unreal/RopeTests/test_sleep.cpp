// THE DROP - offline tests for camp sleep decisions, duration, caption text and worn-out eyelids (Body/TDSleep).
#include "../Source/TheDrop/Body/TDSleep.h"
#include "../Source/TheDrop/Body/TDTired.h"

#include <cmath>
#include <cstdio>

using namespace TD::Body;

namespace
{
int Passed = 0;
int Failed = 0;

void Check(bool bOk, const char* What)
{
	bOk ? ++Passed : ++Failed;
	std::printf("[%s] %s\n", bOk ? "PASS" : "FAIL", What);
}

bool Near(double A, double B, double Eps = 1e-6)
{
	return std::fabs(A - B) <= Eps;
}
} // namespace

int main()
{
	// 1. Who may sleep: awake >= 6 h or sleepiness >= 0.3, fear < 0.2, no awake Glim within 40 m, mission allows, safe on feet.
	{
		SleepSituation S;
		S.AwakeHours = 5.9;
		S.Sleepiness = 0.0;
		S.Fear = 0.0;
		S.NearestAwakeGlimMetres = 100.0;
		S.bMissionAllows = true;
		S.bSafeOnFeet = true;

		SleepRefusal Why = SleepRefusal::None;
		Check(!MaySleep(S, &Why) && Why == SleepRefusal::NotTired, "s1 under 6 h awake and sleepiness < 0.3: no prompt");

		S.AwakeHours = 6.0;
		Check(MaySleep(S, &Why) && Why == SleepRefusal::None, "s2 6 h awake: may sleep");

		S.AwakeHours = 2.0;
		S.Sleepiness = 0.3;
		Check(MaySleep(S, &Why) && Why == SleepRefusal::None, "s3 sleepiness 0.3 alone: may sleep");

		S.AwakeHours = 18.0;
		S.Sleepiness = 0.4;
		S.Fear = 0.2;
		Check(!MaySleep(S, &Why) && Why == SleepRefusal::Frightened, "s4 fear 0.2 or higher blocks sleep");
		S.Fear = 0.19;
		Check(MaySleep(S, &Why), "s5 fear under 0.2 allows sleep");

		S.NearestAwakeGlimMetres = 40.0;
		Check(!MaySleep(S, &Why) && Why == SleepRefusal::GlimNear, "s6 awake Glim at 40 m blocks sleep");
		S.NearestAwakeGlimMetres = 40.1;
		Check(MaySleep(S, &Why), "s7 awake Glim past 40 m allows sleep");

		S.bMissionAllows = false;
		Check(!MaySleep(S, &Why) && Why == SleepRefusal::MissionWaiting, "s8 mission bMaySleep=false blocks sleep");
		S.bMissionAllows = true;

		S.bSafeOnFeet = false;
		Check(!MaySleep(S, &Why) && Why == SleepRefusal::Unsafe, "s9 falling or on rope blocks sleep");
	}

	// 2. How long he sleeps: clears sleepiness to 0 via Tired::Pass(Hours, true), capped at 8 hours.
	{
		Check(Near(SleepHoursFor(6.0, 0.0), 3.0) && FormatSleepHoursLine(3.0) == "Three hours.", "s10 6 h awake sleeps 3 h");
		Check(Near(SleepHoursFor(10.0, 0.0), 5.0) && FormatSleepHoursLine(5.0) == "Five hours.", "s11 10 h awake sleeps 5 h ('Five hours.')");
		Check(Near(SleepHoursFor(16.0, 0.2), 8.0) && FormatSleepHoursLine(8.0) == "Eight hours.", "s12 16 h awake sleeps 8 h");
		Check(Near(SleepHoursFor(24.0, 1.0), 8.0), "s13 24 h awake caps at 8 h");
		Check(FormatSleepHoursLine(1.0) == "One hour.", "s14 singular 'One hour.'");

		for (double Awake : { 6.0, 10.0, 17.0, 20.0, 24.0, 30.0 })
		{
			Tired T;
			TiredSave Save;
			Save.Breath = 0.2;
			Save.AwakeHours = Awake;
			Save.Hunger = 0.2;
			Save.Thirst = 0.2;
			T.Load(Save);
			const double H = SleepHoursFor(T.GetAwakeHours(), T.GetSleepiness());
			T.Pass(H, true);
			Check(H <= 8.0 && Near(T.GetSleepiness(), 0.0), "s15 Tired::Pass(SleepHoursFor) brings GetSleepiness() to 0");
		}
	}

	// 3. Slow blink interval (12 s at 0.1 -> 4 s at 1.0), duration (0.35 s -> 0.9 s), suppression and head-motion scale.
	{
		Check(Near(BlinkIntervalSeconds(0.1), 12.0) && Near(BlinkIntervalSeconds(1.0), 4.0), "s16 blink interval 12 s at 0.1, 4 s at 1.0");
		Check(Near(BlinkDurationSeconds(0.1), 0.35) && Near(BlinkDurationSeconds(1.0), 0.90), "s17 blink duration 0.35 s at 0.1, 0.9 s at 1.0");

		TiredEyes Eyes;
		EyeInput In;
		In.RawBlur = 1.0;
		In.MotionScale = 1.0;
		EyeOutput Out = Eyes.Tick(3.9, In);
		const bool bNotYet = !Out.bBlinking;
		Out = Eyes.Tick(0.2, In);
		const bool bStartedAt4s = Out.bBlinking;
		Out = Eyes.Tick(0.25, In);
		const bool bHalfClosed = Out.bBlinking && Out.LidClosure > 0.7;

		// Suppress immediately on fall, edge climb, or aiming
		In.bFalling = true;
		Out = Eyes.Tick(0.016, In);
		const bool bClearedOnFall = !Out.bBlinking && Out.LidClosure == 0.0;
		In.bFalling = false;

		Eyes.TriggerBlinkNow(1.0);
		In.bClimbingEdge = true;
		Out = Eyes.Tick(0.016, In);
		const bool bClearedOnEdge = !Out.bBlinking && Out.LidClosure == 0.0;
		In.bClimbingEdge = false;

		Eyes.TriggerBlinkNow(1.0);
		In.bAiming = true;
		Out = Eyes.Tick(0.016, In);
		const bool bClearedOnAim = !Out.bBlinking && Out.LidClosure == 0.0;
		In.bAiming = false;

		// Head-movement setting scales blur and turns off blinks when 0
		In.MotionScale = 0.0;
		Out = Eyes.Tick(0.1, In);
		const bool bScaledOff = Out.EffectiveBlur == 0.0 && Out.LidClosure == 0.0 && !Out.bBlinking;

		Check(bNotYet && bStartedAt4s && bHalfClosed && bClearedOnFall && bClearedOnEdge && bClearedOnAim && bScaledOff,
			"s18 blink cadence, closure, fall/edge/aim suppression and head-motion scaling");
	}

	// 4. Sleep transition curve (1.5 s close, 3.0 s black with caption, 1.5 s open).
	{
		Check(SleepLidClosureAt(0.0) == 0.0 && SleepLidClosureAt(0.75) > 0.4 && SleepLidClosureAt(0.75) < 0.7
			&& SleepLidClosureAt(1.5) == 1.0 && SleepLidClosureAt(4.49) == 1.0 && SleepLidClosureAt(6.0) == 0.0
			&& SleepCaptionOpacityAt(1.0) == 0.0 && SleepCaptionOpacityAt(3.0) == 1.0 && SleepCaptionOpacityAt(5.0) == 0.0,
			"s19 sleep transition closes in 1.5 s, holds black 3 s with caption, opens in 1.5 s");
	}

	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
