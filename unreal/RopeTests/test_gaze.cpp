// THE DROP - where people look and when they blink: attention, eyes before head, limits, blinks, frame rates.
#include "../Source/TheDrop/Cast/TDGaze.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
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

GazeInput At(double Yaw, double Pitch, double Cm)
{
	GazeInput In;
	In.bHasTarget = true;
	In.TargetYaw = Yaw;
	In.TargetPitch = Pitch;
	In.TargetCm = Cm;
	return In;
}

double SightYaw(const GazePose& P) { return P.HeadYaw + P.EyeYaw; }
double SightPitch(const GazePose& P) { return P.HeadPitch + P.EyePitch; }

void Run(Gaze& G, const GazeInput& In, double Seconds, double Rate)
{
	const int N = static_cast<int>(std::lround(Seconds * Rate));
	for (int I = 0; I < N; ++I)
	{
		G.Tick(1.0 / Rate, In);
	}
}

void TestAttention()
{
	Gaze G(3);
	Run(G, At(20, 0, 700), 0.5, 60);
	const bool bFar = G.IsLooking();
	Run(G, At(20, 0, 590), 0.1, 60);
	const bool bNear = G.IsLooking();
	Run(G, At(20, 0, 740), 0.5, 60);
	const bool bHeld = G.IsLooking();
	Run(G, At(20, 0, 760), 0.1, 60);
	const bool bGone = G.IsLooking();
	Run(G, At(20, 0, 700), 0.5, 60);
	const bool bBetween = G.IsLooking();
	Run(G, At(109, 0, 300), 0.1, 60);
	const bool bSide = G.IsLooking();
	Run(G, At(-111, 0, 300), 0.1, 60);
	const bool bBehind = G.IsLooking();
	Run(G, At(-109, 0, 300), 0.1, 60);
	GazeInput None;
	G.Tick(1.0 / 60, None);
	const bool bNone = G.IsLooking();
	char B[200];
	std::snprintf(B, sizeof B, "7 m %d, 5.9 m %d, back to 7.4 m %d, 7.6 m %d, 7 m again %d, at 109 deg %d, at -111 deg %d, no target %d", bFar, bNear, bHeld, bGone, bBetween, bSide, bBehind, bNone);
	Report("z1 notices inside 6 m, lets go outside 7.5 m or behind the back", !bFar && bNear && bHeld && !bGone && !bBetween && bSide && !bBehind && !bNone, B);
}

void TestEyesFirst()
{
	Gaze G(5);
	Run(G, GazeInput(), 0.5, 120);
	const GazeInput In = At(40, 10, 250);
	Run(G, In, 0.15, 120);
	const GazePose Early = G.Get();
	double Worst = 0.0;
	for (int I = 0; I < 480; ++I)
	{
		G.Tick(1.0 / 120, In);
		Worst = (std::fmax)(Worst, (std::fmax)(std::fabs(SightYaw(G.Get()) - 40), std::fabs(SightPitch(G.Get()) - 10)));
	}
	const GazePose End = G.Get();
	char B[260];
	std::snprintf(B, sizeof B, "after 0.15 s head %.1f eyes %.1f; worst miss after that %.2f; at the end head %.2f/%.2f eyes %.2f/%.2f", Early.HeadYaw, Early.EyeYaw, Worst, End.HeadYaw, End.HeadPitch, End.EyeYaw, End.EyePitch);
	Report("z2 the eyes get there first and hold on while the head catches up", Early.EyeYaw > 28 && Early.HeadYaw < 15 && Early.HeadYaw > 0.1
		&& std::fabs(SightYaw(Early) - 40) < 5 && Worst < 5 && std::fabs(End.HeadYaw - 30) < 0.5 && std::fabs(End.HeadPitch - 7.5) < 0.5
		&& std::fabs(SightYaw(End) - 40) < 0.1 && std::fabs(SightPitch(End) - 10) < 0.1, B);
}

void TestHold()
{
	// once the line of sight is on the target it stays there within a degree
	Gaze G(5);
	const GazeInput In = At(28, -6, 250);
	bool bOn = false;
	double Worst = 0.0;
	double When = -1.0;
	for (int I = 0; I < 600; ++I)
	{
		G.Tick(1.0 / 60, In);
		const double Miss = (std::fmax)(std::fabs(SightYaw(G.Get()) - 28), std::fabs(SightPitch(G.Get()) + 6));
		if (!bOn && Miss < 0.2)
		{
			bOn = true;
			When = (I + 1) / 60.0;
		}
		else if (bOn)
		{
			Worst = (std::fmax)(Worst, Miss);
		}
	}
	char B[160];
	std::snprintf(B, sizeof B, "on the target after %.2f s, worst drift later %.3f deg", When, Worst);
	Report("z3 the line of sight stays on the target", bOn && When < 0.15 && Worst < 1.0, B);
}

void TestEyesOnly()
{
	Gaze G(9);
	Run(G, At(8, 4, 300), 2.0, 60);
	const GazePose A = G.Get();
	Run(G, At(8, 7, 300), 2.0, 60);
	const GazePose C = G.Get();
	char B[200];
	std::snprintf(B, sizeof B, "8/4 deg: head %.2f/%.2f eyes %.2f/%.2f; 8/7 deg: head %.2f/%.2f", A.HeadYaw, A.HeadPitch, A.EyeYaw, A.EyePitch, C.HeadYaw, C.HeadPitch);
	Report("z4 a small turn is done with the eyes alone", std::fabs(A.HeadYaw) < 1e-9 && std::fabs(A.HeadPitch) < 1e-9 && std::fabs(A.EyeYaw - 8) < 0.01
		&& std::fabs(A.EyePitch - 4) < 0.01 && std::fabs(C.HeadYaw - 6) < 0.1 && std::fabs(C.HeadPitch - 5.25) < 0.1, B);
}

void TestSpeedAndOvershoot()
{
	Gaze G(2);
	const GazeInput In = At(100, 60, 200);
	GazePose Last = G.Get();
	double HeadFast = 0.0, EyeFast = 0.0, Over = 0.0;
	bool bBack = false;
	for (int I = 0; I < 1200; ++I)
	{
		G.Tick(1.0 / 240, In);
		const GazePose& P = G.Get();
		HeadFast = (std::fmax)(HeadFast, (std::fmax)(std::fabs(P.HeadYaw - Last.HeadYaw), std::fabs(P.HeadPitch - Last.HeadPitch)) * 240);
		EyeFast = (std::fmax)(EyeFast, (std::fmax)(std::fabs(P.EyeYaw - Last.EyeYaw), std::fabs(P.EyePitch - Last.EyePitch)) * 240);
		bBack = bBack || P.HeadYaw < Last.HeadYaw - 1e-6;
		Last = P;
	}
	const GazePose End = Last;
	Gaze H(2);
	for (int I = 0; I < 1200; ++I)
	{
		H.Tick(1.0 / 240, At(60, 0, 200));
		Over = (std::fmax)(Over, H.Get().HeadYaw - 45);
	}
	char B[240];
	std::snprintf(B, sizeof B, "head at most %.0f deg/s, eyes %.0f deg/s; at the limits head %.2f/%.2f eyes %.2f/%.2f; overshoot %.3f", HeadFast, EyeFast, End.HeadYaw, End.HeadPitch, End.EyeYaw, End.EyePitch, Over);
	Report("z5 never faster than a neck or an eye, no overshoot, stops at the limits", HeadFast <= 200.01 && EyeFast <= 480.01 && HeadFast > 60 && !bBack
		&& std::fabs(End.HeadYaw - 65) < 0.3 && std::fabs(End.HeadPitch - 35) < 0.3 && std::fabs(End.EyeYaw - 32) < 0.3 && std::fabs(End.EyePitch - 22) < 0.3 && Over < 0.5, B);
}

void TestLetsGo()
{
	Gaze G(4);
	Run(G, At(-50, 12, 200), 3.0, 60);
	const double Before = SightYaw(G.Get());
	Run(G, GazeInput(), 0.2, 60);
	const GazePose Soon = G.Get();
	Run(G, GazeInput(), 4.0, 60);
	const GazePose P = G.Get();
	char B[200];
	std::snprintf(B, sizeof B, "looked at %.1f; 0.2 s after letting go sight %.1f; later head %.3f/%.3f eyes %.3f/%.3f", Before, SightYaw(Soon), P.HeadYaw, P.HeadPitch, P.EyeYaw, P.EyePitch);
	Report("z6 with nobody there the eyes and head go back to straight ahead", std::fabs(Before + 50) < 0.1 && std::fabs(SightYaw(Soon)) < 12 && std::fabs(P.HeadYaw) < 0.05
		&& std::fabs(P.HeadPitch) < 0.05 && std::fabs(P.EyeYaw) < 0.05 && std::fabs(P.EyePitch) < 0.05, B);
}

struct Blinks
{
	int Count = 0;
	double Shortest = 1e9, Longest = 0.0, Sum = 0.0, Length = 0.0, Highest = 0.0, First = -1.0;
	int Quarter[4] = {0, 0, 0, 0};
};

Blinks Watch(std::uint32_t Seed, double Seconds, double Rate)
{
	Gaze G(Seed);
	Blinks R;
	bool bShut = false;
	double Start = 0.0, End = 0.0;
	const long N = static_cast<long>(Seconds * Rate);
	for (long I = 0; I < N; ++I)
	{
		G.Tick(1.0 / Rate, GazeInput());
		const double T = (I + 1) / Rate;
		const double Lid = G.Get().Lid;
		R.Highest = (std::fmax)(R.Highest, Lid);
		if (!bShut && Lid > 0.0)
		{
			bShut = true;
			Start = T;
			if (R.Count > 0)
			{
				const double Gap = Start - End;
				R.Shortest = (std::fmin)(R.Shortest, Gap);
				R.Longest = (std::fmax)(R.Longest, Gap);
				R.Sum += Gap;
				const int Q = static_cast<int>((Gap - 1.5) / 5.5 * 4);
				R.Quarter[Q < 0 ? 0 : Q > 3 ? 3 : Q]++;
			}
			else
			{
				R.First = Start;
			}
			R.Count++;
		}
		else if (bShut && Lid <= 0.0)
		{
			bShut = false;
			End = T;
			R.Length = (std::fmax)(R.Length, End - Start);
		}
	}
	return R;
}

void TestBlinks()
{
	const Blinks R = Watch(7, 3600, 500);
	const double Mean = R.Sum / (std::fmax)(1.0, R.Count - 1.0);
	const int Fair = (R.Count - 1) / 4;
	bool bSpread = true;
	for (int Q : R.Quarter)
	{
		bSpread = bSpread && std::abs(Q - Fair) < Fair * 0.3;
	}
	char B[260];
	std::snprintf(B, sizeof B, "%d in an hour, gaps %.2f to %.2f s, mean %.2f, longest blink %.3f s, lid to %.3f, first at %.2f s, spread %d %d %d %d", R.Count, R.Shortest, R.Longest, Mean, R.Length, R.Highest, R.First, R.Quarter[0], R.Quarter[1], R.Quarter[2], R.Quarter[3]);
	Report("z7 blinks 1.5 to 7 s apart, evenly spread, 0.16 s long, right down", R.Count > 700 && R.Count < 950 && R.Shortest > 1.49 && R.Longest < 7.02 && R.Longest > 6.8
		&& R.Shortest < 1.7 && Mean > 4.05 && Mean < 4.45 && R.Length > 0.150 && R.Length < 0.166 && R.Highest > 0.95 && R.Highest <= 1.0 && R.First > 1.49 && R.First < 7.02 && bSpread, B);
}

void TestBlinkShape()
{
	// a jump starts a blink at once: walk along it in 5 ms steps
	Gaze G(11);
	Run(G, GazeInput(), 0.5, 200);
	const double Quiet = G.Get().Lid;
	const GazeInput In = At(45, 0, 200);
	double Peak = -1.0, PeakAt = 0.0, HalfUp = 0.0, HalfDown = 0.0, Done = 0.0;
	double Last = 0.0;
	for (int I = 1; I <= 80; ++I)
	{
		G.Tick(0.005, In);
		const double L = G.Get().Lid;
		if (L > Peak)
		{
			Peak = L;
			PeakAt = I * 0.005;
		}
		HalfUp = Last < 0.5 && L >= 0.5 ? I * 0.005 : HalfUp;
		HalfDown = Last > 0.5 && L <= 0.5 ? I * 0.005 : HalfDown;
		Done = Last > 0.0 && L <= 0.0 ? I * 0.005 : Done;
		Last = L;
	}
	Gaze H(11);
	Run(H, GazeInput(), 0.5, 200);
	double Small = 0.0;
	for (int I = 0; I < 60; ++I)
	{
		H.Tick(0.005, At(24, 0, 200));
		Small = (std::fmax)(Small, H.Get().Lid);
	}
	char B[260];
	std::snprintf(B, sizeof B, "before %.2f; peak %.2f at %.3f s, half open again at %.3f, done at %.3f; after a turn of 24 deg %.2f", Quiet, Peak, PeakAt, HalfDown, Done, Small);
	Report("z8 a big turn brings a blink: shut in a third, open in two thirds", Quiet == 0.0 && Peak > 0.9 && std::fabs(PeakAt - 0.0533) < 0.0085 && std::fabs(HalfUp - 0.0267) < 0.0085
		&& std::fabs(HalfDown - 0.1067) < 0.0085 && std::fabs(Done - 0.16) < 0.0085 && Small == 0.0, B);
}

void TestSeeds()
{
	Gaze A(42), C(42), D(43), Zero(0);
	bool bSame = true, bOther = false;
	double ZeroLid = 0.0;
	for (int I = 0; I < 60 * 60; ++I)
	{
		const GazeInput In = (I / 200) % 2 ? At(30, 5, 300) : GazeInput();
		A.Tick(1.0 / 60, In);
		C.Tick(1.0 / 60, In);
		D.Tick(1.0 / 60, In);
		Zero.Tick(1.0 / 60, GazeInput());
		const GazePose &P = A.Get(), &Q = C.Get();
		bSame = bSame && P.HeadYaw == Q.HeadYaw && P.EyeYaw == Q.EyeYaw && P.HeadPitch == Q.HeadPitch && P.EyePitch == Q.EyePitch && P.Lid == Q.Lid;
		bOther = bOther || P.Lid != D.Get().Lid;
		ZeroLid = (std::fmax)(ZeroLid, Zero.Get().Lid);
	}
	const Blinks Z = Watch(0, 600, 200);
	char B[160];
	std::snprintf(B, sizeof B, "same seed equal %d, other seed differs %d, seed 0 blinks %d times in 10 min, gaps %.2f to %.2f", bSame, bOther, Z.Count, Z.Shortest, Z.Longest);
	Report("z9 the same seed repeats, another one doesn't, seed 0 works", bSame && bOther && ZeroLid > 0.5 && Z.Count > 100 && Z.Longest - Z.Shortest > 3, B);
}

void TestBadInput()
{
	const double Nan = std::numeric_limits<double>::quiet_NaN();
	const double Inf = std::numeric_limits<double>::infinity();
	Gaze G(6);
	Run(G, At(30, 5, 300), 0.12, 60);
	const GazePose P = G.Get();
	for (double Dt : {0.0, -0.02, Nan, Inf, -Inf})
	{
		G.Tick(Dt, At(-60, 0, 300));
	}
	const GazePose Q = G.Get();
	const bool bStill = P.HeadYaw == Q.HeadYaw && P.EyeYaw == Q.EyeYaw && P.HeadPitch == Q.HeadPitch && P.EyePitch == Q.EyePitch && P.Lid == Q.Lid && G.IsLooking();
	Gaze L(6), M(6);
	L.Tick(5.0, At(30, 5, 300));
	M.Tick(0.1, At(30, 5, 300));
	const bool bLong = L.Get().HeadYaw == M.Get().HeadYaw && L.Get().EyeYaw == M.Get().EyeYaw && L.Get().Lid == M.Get().Lid;
	bool bAbsent = true;
	for (int K = 0; K < 3; ++K)
	{
		Gaze N(6);
		Run(N, At(30, 5, 300), 0.2, 60);
		GazeInput In = At(K == 0 ? Nan : 30, K == 1 ? -Inf : 5, K == 2 ? Nan : 300);
		N.Tick(1.0 / 60, In);
		bAbsent = bAbsent && !N.IsLooking() && std::isfinite(N.Get().HeadYaw) && std::isfinite(N.Get().EyePitch);
	}
	char B[160];
	std::snprintf(B, sizeof B, "bad steps change nothing %d, a 5 s hitch counts as 0.1 s %d, a broken target counts as none %d", bStill, bLong, bAbsent);
	Report("z10 bad steps and broken targets do no harm", bStill && bLong && bAbsent, B);
}

void TestFuzz()
{
	std::uint32_t S = 12345;
	const auto Next = [&S]() { S ^= S << 13; S ^= S >> 17; S ^= S << 5; return S / 4294967296.0; };
	bool bIn = true, bSlow = true;
	Gaze G(1);
	GazePose Last = G.Get();
	for (int I = 0; I < 400000; ++I)
	{
		GazeInput In = At((Next() - 0.5) * 400, (Next() - 0.5) * 300, Next() * 1000);
		In.bHasTarget = Next() > 0.2;
		if (Next() < 0.7 && I > 0)
		{
			In = At(35 * std::sin(I * 0.01), 20 * std::cos(I * 0.007), 300);
		}
		const double Dt = Next() < 0.02 ? Next() * 0.3 : 0.002 + Next() * 0.03;
		G.Tick(Dt, In);
		const GazePose& P = G.Get();
		const double Step = (std::fmin)(Dt, 0.1);
		bIn = bIn && std::fabs(P.HeadYaw) <= 65.0 + 1e-9 && std::fabs(P.HeadPitch) <= 35.0 + 1e-9 && std::fabs(P.EyeYaw) <= 32.0 + 1e-9 && std::fabs(P.EyePitch) <= 22.0 + 1e-9
			&& P.Lid >= 0.0 && P.Lid <= 1.0;
		bSlow = bSlow && std::fabs(P.HeadYaw - Last.HeadYaw) <= 200.0 * Step + 1e-6 && std::fabs(P.HeadPitch - Last.HeadPitch) <= 200.0 * Step + 1e-6
			&& std::fabs(P.EyeYaw - Last.EyeYaw) <= 480.0 * Step + 1e-6 && std::fabs(P.EyePitch - Last.EyePitch) <= 480.0 * Step + 1e-6;
		Last = P;
	}
	char B[120];
	std::snprintf(B, sizeof B, "400000 wild ticks: inside the limits %d, inside the speeds %d", bIn, bSlow);
	Report("z11 nothing breaks it", bIn && bSlow, B);
}

void TestFrameRates()
{
	double Worst = 0.0, WorstAt = 0.0;
	const double Times[] = {0.1, 0.2, 0.3, 0.5, 0.8, 1.2, 2.0};
	for (double T : Times)
	{
		GazePose P[3];
		const double Rates[3] = {30, 60, 144};
		for (int K = 0; K < 3; ++K)
		{
			Gaze G(8);
			// the first tick sees the target, as in the game
			const int N = static_cast<int>(std::floor(T * Rates[K] + 1e-9));
			for (int I = 0; I < N; ++I)
			{
				G.Tick(1.0 / Rates[K], At(70, 15, 300));
			}
			const double Rest = T - N / Rates[K];
			if (Rest > 1e-9)
			{
				G.Tick(Rest, At(70, 15, 300));
			}
			P[K] = G.Get();
		}
		for (int K = 1; K < 3; ++K)
		{
			const double D = (std::fmax)((std::fmax)(std::fabs(P[K].HeadYaw - P[0].HeadYaw), std::fabs(P[K].HeadPitch - P[0].HeadPitch)),
				(std::fmax)(std::fabs(P[K].EyeYaw - P[0].EyeYaw), std::fabs(P[K].EyePitch - P[0].EyePitch)));
			if (D > Worst)
			{
				Worst = D;
				WorstAt = T;
			}
		}
	}
	char B[120];
	std::snprintf(B, sizeof B, "largest difference between 30, 60 and 144 a second: %.2f deg (at %.1f s)", Worst, WorstAt);
	Report("z12 the same at every frame rate", Worst < 1.0, B);
}

void TestBlinkNow()
{
	// asked for in every frame it still is one whole blink after the other, never a lid that stands still
	Gaze G(3);
	G.Tick(0.01, GazeInput());
	G.BlinkNow();
	int Shut = 0, Open = 0;
	double Peak = 0.0;
	for (int I = 0; I < 160; ++I)
	{
		G.Tick(0.01, GazeInput());
		G.BlinkNow();
		Peak = std::fmax(Peak, G.Get().Lid);
		Shut += G.Get().Lid > 0.9 ? 1 : 0;
		Open += G.Get().Lid < 0.1 ? 1 : 0;
	}
	char B[120];
	std::snprintf(B, sizeof B, "lids down to %.2f; %d frames of 160 shut, %d open", Peak, Shut, Open);
	Report("z13 a blink can be asked for, and runs its course", Peak > 0.9 && Shut > 5 && Shut < 40 && Open > 5, B);
}
} // namespace

int main()
{
	TestAttention();
	TestEyesFirst();
	TestHold();
	TestEyesOnly();
	TestSpeedAndOvershoot();
	TestLetsGo();
	TestBlinks();
	TestBlinkShape();
	TestSeeds();
	TestBadInput();
	TestFuzz();
	TestFrameRates();
	TestBlinkNow();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
