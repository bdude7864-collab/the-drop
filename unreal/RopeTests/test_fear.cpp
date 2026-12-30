// THE DROP - fear: what frightens how much, how fast it comes and goes, when people start.
#include "../Source/TheDrop/Cast/TDFear.h"

#include <cmath>
#include <cstdio>
#include <limits>

using namespace TD::Cast;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

double Glim(double Metres, bool bSeen, bool bHunts = false, bool bCharges = false)
{
	FearInput In;
	In.GlimMetres = Metres;
	In.bGlimInSight = bSeen;
	In.bGlimHunts = bHunts || bCharges;
	In.bGlimCharges = bCharges;
	return FearOf(In);
}

double Shot(double Metres, double Ago)
{
	FearInput In;
	In.ShotMetres = Metres;
	In.ShotSecondsAgo = Ago;
	return FearOf(In);
}

double Loud(double Strength, double Ago)
{
	FearInput In;
	In.Loud = Strength;
	In.LoudSecondsAgo = Ago;
	return FearOf(In);
}

void TestGlim()
{
	char B[200];
	bool bOk = FearOf(FearInput()) == 0.0;
	double Last = 2.0;
	for (double M = 0.0; M < 60.0; M += 0.5)
	{
		const double F = Glim(M, true);
		bOk = bOk && F <= Last + 1e-12;
		Last = F;
	}
	std::snprintf(B, sizeof B, "seen at 4 m %.2f, at 12 m %.2f, at 25 m %.2f, at 40 m %.2f", Glim(4, true), Glim(12, true), Glim(25, true), Glim(40, true));
	Report("f1 the nearer a Glim, the worse", bOk && Glim(4, true) > 0.85 && Glim(12, true) > 0.5 && Glim(25, true) > 0.28 && Glim(25, true) < 0.5 && Glim(40, true) == 0.0, B);
	std::snprintf(B, sizeof B, "at 8 m: heard %.2f, seen %.2f, stalking %.2f, charging %.2f; charging far off %.2f", Glim(8, false), Glim(8, true), Glim(8, true, true), Glim(8, true, true, true), Glim(27, true, true, true));
	Report("f2 seen is worse than heard, stalking worse than standing, charging worst", Glim(8, false) < 0.45 && Glim(8, false) > 0.15 && Glim(8, true) > Glim(8, false) + 0.2 && Glim(8, true, true) > Glim(8, true)
		&& Glim(27, true, true, true) >= 0.85 && Glim(20, false) == 0.0, B);
}

// A Glim comes up from behind at this speed: how far away it is when they look round, and when it has them.
double NoticedAt(double Speed, bool bCharges, double Degrees, double& OutUneasyAt, double& OutLevel)
{
	Fear F;
	FearInput In;
	In.bGlimInSight = true;
	In.bGlimHunts = true;
	In.bGlimCharges = bCharges;
	In.GlimDegrees = Degrees;
	OutUneasyAt = OutLevel = -1.0;
	double Seen = -1.0;
	const double Dt = 0.05;
	for (double M = 25.0; M > 1.0; M -= Speed * Dt)
	{
		In.GlimMetres = M;
		In.GlimHeardSeconds = HearsGlim(In) ? In.GlimHeardSeconds + Dt : 0.0;
		F.Tick(Dt, FearOf(In));
		OutUneasyAt = OutUneasyAt < 0.0 && F.Get() > 0.05 ? M : OutUneasyAt;
		Seen = Seen < 0.0 && SeesGlim(In) ? M : Seen;
		OutLevel = M > 2.0 ? F.Get() : OutLevel;
	}
	return Seen;
}

void TestBehind()
{
	char B[240];
	double Uneasy = 0.0, Level = 0.0, UneasyRun = 0.0, LevelRun = 0.0, Side = 0.0, LevelSide = 0.0;
	const double Stalk = NoticedAt(1.4, false, 175.0, Uneasy, Level), Run = NoticedAt(4.0, true, 175.0, UneasyRun, LevelRun), Before = NoticedAt(1.4, false, 60.0, Side, LevelSide);
	std::snprintf(B, sizeof B, "stalking: uneasy at %.1f m, seen at %.1f m, %.2f at 2 m; running: uneasy at %.1f m, seen at %.1f m, %.2f at 2 m; before them it is seen at %.1f m", Uneasy, Stalk, Level, UneasyRun, Run, LevelRun, Before);
	Report("f11 what comes from behind is heard, then seen, and in time", Uneasy > Stalk + 0.5 && Stalk > 7.0 && Stalk < 13.0 && Level > 0.85 && UneasyRun > Run && Run > 9.0 && LevelRun > 0.85 && Before > 24.0, B);
	FearInput Wall;
	Wall.GlimMetres = 3.0;
	Wall.GlimHeardSeconds = 60.0;
	std::snprintf(B, sizeof B, "%.2f", FearOf(Wall));
	Report("f12 through a wall it is only heard", !SeesGlim(Wall) && HearsGlim(Wall) && FearOf(Wall) > 0.3 && FearOf(Wall) < 0.5, B);
}

void TestLoud()
{
	char B[200];
	std::snprintf(B, sizeof B, "a shot at 3 m %.2f, at 30 m %.2f, at 60 m %.2f; after 4 s %.2f, after 8 s %.2f", Shot(3, 0), Shot(30, 0), Shot(60, 0), Shot(3, 4), Shot(3, 8));
	Report("f3 a shot frightens for some seconds", Shot(3, 0) > 0.7 && Shot(30, 0) > 0.3 && Shot(30, 0) < 0.65 && Shot(60, 0) == 0.0 && Shot(3, 4) < 0.35 && Shot(3, 8) < 0.1, B);
	std::snprintf(B, sizeof B, "a creak %.2f, a collapse %.2f, and after 8 s %.2f", Loud(0.3, 0), Loud(1.0, 0), Loud(1.0, 8));
	Report("f4 so does a building that breaks", std::fabs(Loud(0.3, 0) - 0.3) < 1e-9 && Loud(1.0, 0) > 0.99 && Loud(1.0, 8) < 0.11, B);
	FearInput Both;
	Both.GlimMetres = 15.0;
	Both.bGlimInSight = true;
	Both.ShotMetres = 10.0;
	std::snprintf(B, sizeof B, "both %.2f, the Glim alone %.2f, the shot alone %.2f", FearOf(Both), Glim(15, true), Shot(10, 0));
	Report("f5 two things at once are worse than one, and never too much", FearOf(Both) > Glim(15, true) && FearOf(Both) > Shot(10, 0) && FearOf(Both) <= 1.0, B);
}

// Seconds until the level has gone nine tenths of the way.
double Takes(Fear& F, double Threat, double Dt)
{
	const double From = F.Get();
	double T = 0.0;
	while (std::fabs(F.Get() - From) < 0.9 * std::fabs(Threat - From) - 1e-9 && T < 100.0)
	{
		F.Tick(Dt, Threat);
		T += Dt;
	}
	return T;
}

void TestTimes()
{
	Fear F;
	const double Up = Takes(F, 1.0, 0.005);
	for (int I = 0; I < 400; ++I) { F.Tick(0.01, 1.0); }
	const double Down = Takes(F, 0.0, 0.01);
	char B[160];
	std::snprintf(B, sizeof B, "up in %.2f s, down in %.1f s", Up, Down);
	Report("f6 it shoots up and calms down slowly", std::fabs(Up - 0.30) < 0.02 && std::fabs(Down - 12.0) < 0.1, B);
	Fear A, C;
	for (int I = 0; I < 30; ++I) { A.Tick(1.0 / 30.0, 0.8); }
	for (int I = 0; I < 144; ++I) { C.Tick(1.0 / 144.0, 0.8); }
	for (int I = 0; I < 60; ++I) { A.Tick(1.0 / 30.0, 0.1); }
	for (int I = 0; I < 288; ++I) { C.Tick(1.0 / 144.0, 0.1); }
	std::snprintf(B, sizeof B, "%.4f and %.4f", A.Get(), C.Get());
	Report("f7 the same at every frame rate", std::fabs(A.Get() - C.Get()) < 1e-3, B);
}

void TestStartle()
{
	char B[160];
	Fear F;
	for (int I = 0; I < 100; ++I) { F.Tick(0.02, 0.0); }
	const double None = F.TakeStartle();
	F.Tick(0.02, 0.8);
	const double Once = F.TakeStartle(), Twice = F.TakeStartle();
	int More = 0;
	for (int I = 0; I < 500; ++I) { F.Tick(0.02, 0.8); More += F.TakeStartle() > 0.0 ? 1 : 0; }
	std::snprintf(B, sizeof B, "quiet %.2f, a Glim round the corner %.2f, asked again %.2f, while it stays %d", None, Once, Twice, More);
	Report("f8 people start once when something comes out of nothing", None == 0.0 && Once > 0.6 && Twice == 0.0 && More == 0, B);
	Fear Slow;
	int Starts = 0;
	for (int I = 0; I < 2000; ++I) { Slow.Tick(0.02, I / 2000.0); Starts += Slow.TakeStartle() > 0.0 ? 1 : 0; }
	Fear Again;
	int Shots = 0;
	for (int I = 0; I < 1500; ++I) { Again.Tick(0.02, (I / 50) % 2 == 0 ? 1.0 : 0.0); Shots += Again.TakeStartle() > 0.0 ? 1 : 0; }
	std::snprintf(B, sizeof B, "what grows slowly: %d; a bang every other second for half a minute: %d", Starts, Shots);
	Report("f9 not at what creeps up, and not every time", Starts == 0 && Shots <= 6 && Shots >= 1, B);
}

void TestRubbish()
{
	const double Nan = std::numeric_limits<double>::quiet_NaN(), Inf = std::numeric_limits<double>::infinity();
	const double Odd[] = {Nan, Inf, -Inf, -3.0, 0.0, 1e300, 0.5};
	bool bOk = true;
	Fear F;
	for (const double A : Odd)
	{
		for (const double C : Odd)
		{
			FearInput In;
			In.GlimMetres = A;
			In.bGlimInSight = C > 0.0;
			In.bGlimCharges = A > 0.0;
			In.GlimDegrees = C;
			In.GlimHeardSeconds = A;
			In.ShotMetres = C;
			In.ShotSecondsAgo = A;
			In.Loud = C;
			In.LoudSecondsAgo = C;
			const double V = FearOf(In);
			bOk = bOk && V >= 0.0 && V <= 1.0;
			F.Tick(A, C);
			bOk = bOk && F.Get() >= 0.0 && F.Get() <= 1.0;
			F.Hold(C);
			bOk = bOk && F.Get() >= 0.0 && F.Get() <= 1.0;
		}
	}
	Report("f10 no rubbish out, whatever goes in", bOk, "distances, times and strengths that are no numbers, negative, endless");
}
} // namespace

int main()
{
	TestGlim();
	TestBehind();
	TestLoud();
	TestTimes();
	TestStartle();
	TestRubbish();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
