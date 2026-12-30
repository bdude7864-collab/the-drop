// THE DROP - tests of mission 3.2's rules: who sees him, and the night shift's times. No engine.
#include "../Source/TheDrop/Mission/TDNightShift.h"
#include "../Source/TheDrop/Mission/TDWatched.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

using namespace TD::Mission;

static int Passed = 0, Failed = 0;
static void Report(const char* Id, bool bOk, const char* What)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What);
	++(bOk ? Passed : Failed);
}

static double SeenAfter(const Sight& S, const Looker& L, double Longest = 60.0)
{
	Suspicion Q;
	for (double T = 0.0; T < Longest; T += 0.02)
	{
		Q.Tick(0.02, Plain(S, L));
		if (Q.IsSeen()) { return T; }
	}
	return Longest;
}

int main()
{
	// from the rim, in the lamp that turns
	Looker Rim;
	Rim.Away = 108.0;
	Sight S;
	Report("w_dark", Plain(S, Rim) == 0.0 && SeenAfter(S, Rim) >= 60.0, "in the dark, without a lamp: nobody sees him, moving or not");
	S.Lux = 22.0;
	Report("w_still", Plain(S, Rim) < 0.5 && SeenAfter(S, Rim) >= 60.0, "taped up and still in the middle of their light: nobody turns his head");
	S.Moves = 1.5;
	const double Walks = SeenAfter(S, Rim);
	S.Moves = 0.4;
	const double Creeps = SeenAfter(S, Rim);
	Report("w_moves", Walks < 4.0 && Creeps > Walks, "whoever walks in it is seen in a few seconds, whoever creeps later");
	S.Moves = 0.0;
	S.Strips = 0.2;
	Report("w_strip", SeenAfter(S, Rim) < 0.6, "one bare strip of five, and still: at once");
	S.Strips = 0.0;
	S.WhiteHat = 1.0;
	const double White = Plain(S, Rim);
	S.WhiteHat = 0.2;
	Report("w_hat", White > 0.5 && Plain(S, Rim) < 0.5, "a white helmet is noticed; with mud on it, not");
	S.WhiteHat = 0.0;
	S.bAgainstLight = true;
	Report("w_against", Plain(S, Rim) > 1.9 * [&] { Sight X = S; X.bAgainstLight = false; return Plain(X, Rim); }(), "before something bright one sees twice as much of him");
	Sight Lamp;
	Lamp.OwnCandela = 700.0;
	Report("w_lamp", SeenAfter(Lamp, Rim) < 0.5, "his own lamp, turned to them");
	Lamp.OwnCandela = 0.4;
	Report("w_hand", SeenAfter(Lamp, Rim) > 0.5 && Plain(Lamp, Rim) < 1.5, "the red light in the hollow of a hand: hardly");
	S.bAgainstLight = false;
	S.Moves = 1.5;
	S.Covered = 1.0;
	Report("w_cover", Plain(S, Rim) == 0.0, "behind the tub he may do what he likes");
	S.Covered = 0.0;
	Rim.Off = 31.0;
	Report("w_away", Plain(S, Rim) == 0.0, "and whoever looks elsewhere sees nothing");

	// the camera
	Looker Eye;
	Eye.Away = 8.0;
	Eye.bMachine = true;
	Eye.Haze = 0.01;
	Sight C;
	C.Lux = 78.0;
	Report("w_machine", SeenAfter(C, Eye) >= 60.0, "eight metres before a camera, still, taped: it has seen that wall before");
	C.Moves = 0.5;
	Report("w_machine_moves", SeenAfter(C, Eye) < 1.2, "half a metre a second is enough for it");
	C.Moves = 0.0;
	C.Strips = 0.2;
	const double One = SeenAfter(C, Eye);
	Report("w_machine_strip", One > 0.8 && One < 2.5, "one strip: it stops, and looks again");
	C.Strips = 0.0;
	C.Lux = 0.0;
	C.Moves = 1.5;
	Report("w_machine_dark", Plain(C, Eye) == 0.0, "without light it is as blind as everybody");

	Suspicion Q;
	for (int I = 0; I < 50; ++I) { Q.Tick(0.02, 1.0); }
	const double Half = Q.Get();
	for (int I = 0; I < 100; ++I) { Q.Tick(0.02, 0.0); }
	Report("w_fades", Half > 0.6 && Half < 0.7 && Q.Get() < Half - 0.3 && !Q.IsSeen(), "what was nearly seen is forgotten, more slowly than it was seen");
	for (int I = 0; I < 200; ++I) { Q.Tick(0.02, 2.0); }
	Q.Tick(10.0, 0.0);
	Report("w_seen", Q.IsSeen() && Q.Get() == 1.0, "what was seen was seen");
	Q.Forget();
	Report("w_forget", !Q.IsSeen() && Q.Get() == 0.0, "until the night begins again");

	// the lamp
	NightShift N;
	double Lit = 0.0, Longest = 0.0, Dark = 0.0;
	int Times = 0;
	bool bWas = false;
	for (double T = 0.0; T < 400.0; T += 0.05)
	{
		const bool bNow = N.GetLux(30.0) > 0.2;
		if (bNow) { Lit += 0.05; Dark = 0.0; } else { Dark += 0.05; Longest = std::max(Longest, Dark); }
		if (bNow && !bWas) { ++Times; }
		bWas = bNow;
		N.Tick(0.05);
	}
	Report("n_lamp", Times == 10 && Lit / Times > 0.8 && Lit / Times < 2.6 && Longest > 36.0, "every forty seconds, for a second and a half or two; between them it is dark for more than half a minute");
	N.Set(0.0);
	bool bRight = true;
	for (double T = 0.0; T < 120.0; T += 0.5)
	{
		N.Set(T);
		const double In = N.GetLampIn(41.0);
		NightShift Later = N;
		Later.Set(T + In + 0.25);
		bRight = bRight && (In == 0.0 || (Later.GetLux(41.0) > 0.0 && In <= 40.0));
	}
	Report("n_lamp_in", bRight, "and when it comes again he can be told");

	// the drill
	N.Set(100.0);
	const bool bLoud = N.IsLoud() && std::fabs(N.GetLoudFor() - 140.0) < 1e-9;
	N.Set(250.0);
	Report("n_drill", bLoud && !N.IsLoud() && std::fabs(N.GetLoudFor() - 80.0) < 1e-9, "four minutes on, one and a half off");
	N.Set(236.5);
	Report("n_covers", N.IsLoud() && !N.Covers(4.9) && N.Covers(2.0), "a stone that lands in five seconds lands in the quiet");

	// the camera's way
	N.SetEye(0.0);
	double LowZ = 99.0, HighZ = -99.0, LastX = N.GetEyeX(), LastZ = N.GetEyeZ(), Fast = 0.0;
	bool bAll[12] = {};
	for (double T = 0.0; T < 240.0; T += 0.05)
	{
		N.TickEye(0.05);
		const double X = N.GetEyeX(), Z = N.GetEyeZ();
		if (T < 215.0) { Fast = std::max(Fast, std::hypot(X - LastX, Z - LastZ) / 0.05); }
		LastX = X;
		LastZ = Z;
		LowZ = std::min(LowZ, Z);
		HighZ = std::max(HighZ, Z);
		if (std::fabs(Z) < 0.5) { bAll[std::clamp(static_cast<int>(X / 6.0), 0, 11)] = true; }
	}
	bool bEvery = true;
	for (const bool B : bAll) { bEvery = bEvery && B; }
	Report("n_eye", bEvery && LowZ < -9.5 && HighZ > 13.5 && Fast < 1.8, "it flies off every strip of the wall, past the shelf, never faster than it can look");
	const double X0 = N.GetEyeX(), Z0 = N.GetEyeZ();
	N.HoldEye(6.0);
	for (int I = 0; I < 100; ++I) { N.TickEye(0.05); }
	const bool bStands = N.IsEyeStopped() && N.GetEyeX() == X0 && N.GetEyeZ() == Z0;
	for (int I = 0; I < 40; ++I) { N.TickEye(0.05); }
	Report("n_eye_stops", bStands && !N.IsEyeStopped() && (N.GetEyeX() != X0 || N.GetEyeZ() != Z0), "it stops when something is new, for six seconds, and goes on");
	std::printf("watched: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
