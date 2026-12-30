// THE DROP - head motion tests: cadence and step length against measured gait, the bob and sway of a steady walk and
// jog, frame-rate independence, stopping, landings, the crouch, the air and hitches.
#include "../Source/TheDrop/Body/TDGait.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

using namespace TD::Body::Gait;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

struct Run
{
	int Strikes = 0;
	int LeftStrikes = 0;
	bool bAlternates = true;
	double UpMin = 1e9, UpMax = -1e9, RightMin = 1e9, RightMax = -1e9, RollMax = 0.0;
};

// Moves at a steady speed for Seconds at Fps; measures the bob after Settle seconds.
Run Steady(HeadMotion& H, double Speed, Mode Gait, double Seconds, double Fps, double Settle = 1.0)
{
	Run R;
	const double Dt = 1.0 / Fps;
	bool bLastLeft = H.LastFootLeft();   // standing on the left: the right foot strikes first
	const int N = static_cast<int>(std::lround(Seconds * Fps));
	for (int I = 0; I < N; ++I)
	{
		const int S = H.Step(Dt, Speed, Gait, true);
		R.Strikes += S;
		if (S > 0)
		{
			R.LeftStrikes += H.LastFootLeft() ? 1 : 0;
			R.bAlternates = R.bAlternates && H.LastFootLeft() != bLastLeft;
			bLastLeft = H.LastFootLeft();
		}
		if ((I + 1) * Dt >= Settle)
		{
			R.UpMin = std::min(R.UpMin, H.GaitUp());
			R.UpMax = std::max(R.UpMax, H.GaitUp());
			R.RightMin = std::min(R.RightMin, H.Right());
			R.RightMax = std::max(R.RightMax, H.Right());
			R.RollMax = std::max(R.RollMax, std::fabs(H.Roll()));
		}
	}
	return R;
}

void TestCadence()
{
	const double W1 = Cadence(1.0, Mode::Walk) * 60.0;
	const double W15 = Cadence(1.5, Mode::Walk) * 60.0;
	const double J = Cadence(3.3, Mode::Jog) * 60.0;
	const double C = Cadence(0.7, Mode::Crouch) * 60.0;
	const double StepW = 1.5 / Cadence(1.5, Mode::Walk);
	const double StepJ = 3.3 / Cadence(3.3, Mode::Jog);
	const double StepC = 0.7 / Cadence(0.7, Mode::Crouch);
	char B[300];
	std::snprintf(B, sizeof B, "walk 1.0 m/s %.0f/min, 1.5 m/s %.0f/min (step %.2f m); jog 3.3 m/s %.0f/min (step %.2f m); crouch 0.7 m/s %.0f/min (step %.2f m)",
		W1, W15, StepW, J, StepJ, C, StepC);
	const bool bOk = std::fabs(W1 - 96.0) < 2.0 && std::fabs(W15 - 112.0) < 2.0 && StepW > 0.72 && StepW < 0.86
		&& J > 155.0 && J < 170.0 && StepJ > 1.1 && StepJ < 1.35 && StepC > 0.35 && StepC < 0.5;
	Report("g1 cadence and step length match measured gait", bOk, B);
}

void TestWalk()
{
	HeadMotion H;
	const Run R = Steady(H, 1.5, Mode::Walk, 10.0, 60.0);
	const double Up = R.UpMax - R.UpMin;
	const double Side = R.RightMax - R.RightMin;
	char B[300];
	std::snprintf(B, sizeof B, "10 s at 1.5 m/s: %d strikes (%d left, alternating %s), bob %.2f cm (%.2f..%.2f), sway %.2f cm, roll %.2f deg",
		R.Strikes, R.LeftStrikes, R.bAlternates ? "yes" : "no", Up, R.UpMin, R.UpMax, Side, R.RollMax);
	// 1.86 steps/s, the first strike half a step in: 19 strikes, right foot first. Bob 0.35 x 4.8 cm, never above standing height.
	const bool bOk = R.Strikes == 19 && R.bAlternates && R.LeftStrikes == 9 && std::fabs(Up - 1.68) < 0.08
		&& R.UpMax <= 1e-6 && std::fabs(Side - 1.225) < 0.08 && std::fabs(R.RollMax - 0.25) < 0.02;
	Report("g2 steady walk: one strike per step, small bob below eye height, sway over each foot", bOk, B);
}

void TestFrameRates()
{
	int Strikes[3];
	double Bob[3];
	const double Fps[3] = {24.0, 60.0, 144.0};
	for (int I = 0; I < 3; ++I)
	{
		HeadMotion H;
		const Run R = Steady(H, 1.5, Mode::Walk, 10.0, Fps[I]);
		Strikes[I] = R.Strikes;
		Bob[I] = R.UpMax - R.UpMin;
	}
	char B[200];
	std::snprintf(B, sizeof B, "24/60/144 fps: %d/%d/%d strikes, bob %.3f/%.3f/%.3f cm", Strikes[0], Strikes[1], Strikes[2], Bob[0], Bob[1], Bob[2]);
	const bool bOk = Strikes[0] == Strikes[1] && Strikes[1] == Strikes[2] && std::fabs(Bob[0] - Bob[2]) < 0.05;
	Report("g3 the same walk at any frame rate", bOk, B);
}

void TestStop()
{
	HeadMotion H;
	Steady(H, 1.5, Mode::Walk, 5.0, 60.0);
	double After = 0.0;
	int Strikes = 0;
	for (int I = 0; I < 300; ++I)   // 5 s standing
	{
		Strikes += H.Step(1.0 / 60.0, 0.0, Mode::Walk, true);
		if (I == 35)                 // 0.6 s after stopping
		{
			After = std::fabs(H.GaitUp()) + std::fabs(H.Right());
		}
	}
	char B[200];
	std::snprintf(B, sizeof B, "0.6 s after stopping %.3f cm off; strikes while standing %d; rests at phase %.2f", After, Strikes, H.Phase());
	Report("g4 stopping settles in about half a second and standing takes no steps", After < 0.05 && Strikes == 0 && H.Phase() == 0.5, B);
}

void TestJog()
{
	HeadMotion H;
	const Run R = Steady(H, 3.3, Mode::Jog, 10.0, 60.0);
	const double Up = R.UpMax - R.UpMin;
	char B[200];
	std::snprintf(B, sizeof B, "10 s at 3.3 m/s: %d strikes, bob %.2f cm, sway %.2f cm, roll %.2f deg", R.Strikes, Up, R.RightMax - R.RightMin, R.RollMax);
	Report("g5 a jog bounces more and steps faster", R.Strikes >= 26 && R.Strikes <= 27 && std::fabs(Up - 2.625) < 0.1, B);
}

// Lands at Speed from standing; returns the deepest dip (cm), when it came (s), the deepest nod (deg) and what is
// left after 0.8 s.
void LandAt(double Speed, double& Dip, double& When, double& Nod, double& Left, double& Highest)
{
	HeadMotion H;
	H.Land(Speed);
	Dip = 0.0;
	When = 0.0;
	Nod = 0.0;
	Left = 0.0;
	Highest = -1e9;
	for (int I = 1; I <= 120; ++I)
	{
		H.Step(1.0 / 120.0, 0.0, Mode::Walk, true);
		if (H.LandUp() < Dip)
		{
			Dip = H.LandUp();
			When = I / 120.0;
		}
		Nod = std::min(Nod, H.Pitch());
		Highest = std::max(Highest, H.LandUp());
	}
	for (int I = 0; I < 36; ++I)
	{
		H.Step(1.0 / 120.0, 0.0, Mode::Walk, true);
	}
	Left = std::fabs(H.LandUp());
}

void TestLanding()
{
	const double Heights[] = {0.05, 0.3, 1.0, 3.0};
	char B[400] = "";
	int N = 0;
	bool bOk = true;
	double Dips[4];
	for (int I = 0; I < 4; ++I)
	{
		const double Speed = std::sqrt(2.0 * 9.81 * Heights[I]);
		double Dip, When, Nod, Left, Highest;
		LandAt(Speed, Dip, When, Nod, Left, Highest);
		Dips[I] = Dip;
		N += std::snprintf(B + N, sizeof B - N, "%.2f m (%.1f m/s): dip %.1f cm at %.2f s, nod %.1f deg, %.2f cm left at 1.3 s; ", Heights[I], Speed, Dip, When, Nod, Left);
		bOk = bOk && Highest <= 1e-9 && Left < 0.3;
	}
	// a 1 m drop lands at 4.4 m/s: (4.4 - 1) x 2.2 = 7.5 cm, deepest 1/8 s in; a 3 m drop hits the 14 cm cap
	bOk = bOk && Dips[0] == 0.0 && Dips[1] < -2.5 && Dips[1] > -3.5 && std::fabs(Dips[2] + 7.5) < 0.2 && std::fabs(Dips[3] + 14.0) < 0.2;
	Report("g6 landings: the knees soak it up, harder is deeper, nothing bounces back up", bOk, B);
}

void TestCrouch()
{
	HeadMotion H;
	H.SetCrouchDrop(-60.0);
	double At035 = 0.0;
	double Lowest = 0.0;
	for (int I = 1; I <= 120; ++I)   // 1 s at 120 fps
	{
		H.Step(1.0 / 120.0, 0.0, Mode::Crouch, true);
		Lowest = std::min(Lowest, H.CrouchUp());
		if (I == 42)
		{
			At035 = H.CrouchUp();
		}
	}
	H.SetCrouchDrop(0.0);
	double Highest = -1e9;
	double Up035 = 0.0;
	for (int I = 1; I <= 120; ++I)
	{
		H.Step(1.0 / 120.0, 0.0, Mode::Walk, true);
		Highest = std::max(Highest, H.CrouchUp());
		if (I == 42)
		{
			Up035 = H.CrouchUp();
		}
	}
	char B[200];
	std::snprintf(B, sizeof B, "down: %.1f cm after 0.35 s (lowest %.2f); up: %.1f cm after 0.35 s (highest %.3f)", At035, Lowest, Up035, Highest);
	Report("g7 crouching lowers the eyes in about a third of a second, no overshoot", At035 < -55.0 && Lowest >= -60.0 - 1e-9 && Up035 > -5.0 && Highest <= 1e-9, B);
}

void TestAir()
{
	HeadMotion H;
	Steady(H, 1.5, Mode::Walk, 3.0, 60.0);
	const int Before = H.StepCount();
	double Off = 0.0;
	int Strikes = 0;
	for (int I = 0; I < 60; ++I)   // 1 s in the air at walking speed
	{
		Strikes += H.Step(1.0 / 60.0, 1.5, Mode::Walk, false);
	}
	Off = std::fabs(H.GaitUp()) + std::fabs(H.Right());
	char B[160];
	std::snprintf(B, sizeof B, "1 s airborne: %d strikes, steps %d -> %d, %.3f cm of gait left", Strikes, Before, H.StepCount(), Off);
	Report("g8 no steps in the air", Strikes == 0 && H.StepCount() == Before && Off < 0.01, B);
}

void TestHitch()
{
	HeadMotion H;
	Steady(H, 1.5, Mode::Walk, 2.0, 60.0);
	const int S = H.Step(0.5, 1.5, Mode::Walk, true);   // a half-second frame
	HeadMotion Z;
	const int Zero = Z.Step(0.0, 1.5, Mode::Walk, true) + Z.Step(-1.0, 1.5, Mode::Walk, true);
	char B[160];
	std::snprintf(B, sizeof B, "a 0.5 s frame gives %d strike(s); zero and negative frames give %d", S, Zero);
	Report("g9 hitches and bad frame times are safe", S <= 1 && Zero == 0 && std::isfinite(H.Up()), B);
}
} // namespace

int main()
{
	TestCadence();
	TestWalk();
	TestFrameRates();
	TestStop();
	TestJog();
	TestLanding();
	TestCrouch();
	TestAir();
	TestHitch();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
