// THE DROP - window glass fracture tests: coverage, convex shards, daggers growing away from the hit, determinism,
// pieces left in the frame, hits near a corner.
#include "../Source/TheDrop/Glass/TDGlassFracture.h"

#include <cmath>
#include <cstdio>

using namespace TD::Glass;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

constexpr double W = 1.02;   // Halloran Court double-hung sash pane, m
constexpr double H = 0.64;

void TestCoverageAndShape()
{
	const std::vector<Shard> S = Fracture(W, H, Vec2{0.45, 0.30}, 7u);
	double Sum = 0.0;
	bool bConvex = true, bInside = true;
	for (const Shard& X : S)
	{
		Sum += X.Area;
		bConvex = bConvex && IsConvex(X.Outline) && PolygonArea(X.Outline) > 0.0;
		for (const Vec2& Q : X.Outline)
		{
			bInside = bInside && Q.X > -1e-9 && Q.Y > -1e-9 && Q.X < W + 1e-9 && Q.Y < H + 1e-9;
		}
	}
	char B[200];
	std::snprintf(B, sizeof B, "%zu shards, area %.4f of %.4f m^2, convex %d, inside %d", S.size(), Sum, W * H, bConvex, bInside);
	Report("g1 shards cover the pane, convex, inside it", S.size() >= 20 && std::fabs(Sum - W * H) < 0.01 * W * H && bConvex && bInside, B);
}

void TestDaggersGrow()
{
	const Vec2 Hit{0.5, 0.32};
	const std::vector<Shard> S = Fracture(W, H, Hit, 11u);
	double Near = 0.0, Far = 0.0;
	int Nn = 0, Nf = 0;
	for (const Shard& X : S)
	{
		const double D = std::hypot(X.Centroid.X - Hit.X, X.Centroid.Y - Hit.Y);
		if (D < 0.15) { Near += X.Area; ++Nn; }
		if (D > 0.35) { Far += X.Area; ++Nf; }
	}
	Near /= (std::max)(1, Nn);
	Far /= (std::max)(1, Nf);
	char B[160];
	std::snprintf(B, sizeof B, "mean shard near the hit %.1f cm^2 (%d), far from it %.1f cm^2 (%d)", Near * 1e4, Nn, Far * 1e4, Nf);
	Report("g2 small pieces at the hit, big daggers away from it", Nn > 0 && Nf > 0 && Far > 3.0 * Near, B);
}

void TestDeterministic()
{
	const std::vector<Shard> A = Fracture(W, H, Vec2{0.3, 0.2}, 42u);
	const std::vector<Shard> A2 = Fracture(W, H, Vec2{0.3, 0.2}, 42u);
	const std::vector<Shard> Bb = Fracture(W, H, Vec2{0.3, 0.2}, 43u);
	bool bSame = A.size() == A2.size();
	for (size_t I = 0; bSame && I < A.size(); ++I)
	{
		bSame = std::fabs(A[I].Area - A2[I].Area) < 1e-12 && A[I].bStaysInFrame == A2[I].bStaysInFrame;
	}
	bool bDiffers = A.size() != Bb.size();
	for (size_t I = 0; !bDiffers && I < A.size(); ++I) { bDiffers = std::fabs(A[I].Area - Bb[I].Area) > 1e-9; }
	Report("g3 same seed, same break; another seed, another break", bSame && bDiffers, "");
}

void TestFrameHold()
{
	const Vec2 Hit{0.5, 0.32};
	const std::vector<Shard> S = Fracture(W, H, Hit, 5u);
	int Held = 0, HeldNear = 0, HeldOffFrame = 0;
	for (const Shard& X : S)
	{
		if (!X.bStaysInFrame) { continue; }
		++Held;
		if (std::hypot(X.Centroid.X - Hit.X, X.Centroid.Y - Hit.Y) < 0.15) { ++HeldNear; }
		bool bTouch = false;
		for (const Vec2& Q : X.Outline) { bTouch = bTouch || Q.X < 0.006 || Q.Y < 0.006 || Q.X > W - 0.006 || Q.Y > H - 0.006; }
		if (!bTouch) { ++HeldOffFrame; }
	}
	char B[160];
	std::snprintf(B, sizeof B, "%d of %zu shards stay in the frame, %d of them near the hit, %d not touching the frame", Held, S.size(), HeldNear, HeldOffFrame);
	Report("g4 some pieces stay in the frame, only edge pieces away from the hit", Held > 0 && Held < static_cast<int>(S.size()) / 2 && HeldNear == 0 && HeldOffFrame == 0, B);
}

void TestCornerHit()
{
	const std::vector<Shard> S = Fracture(W, H, Vec2{0.02, 0.62}, 3u);
	double Sum = 0.0;
	for (const Shard& X : S) { Sum += X.Area; }
	char B[120];
	std::snprintf(B, sizeof B, "%zu shards, %.4f of %.4f m^2", S.size(), Sum, W * H);
	Report("g5 a hit near the corner still breaks the whole pane", S.size() >= 8 && std::fabs(Sum - W * H) < 0.01 * W * H, B);
}
} // namespace

void TestStartOdds()
{
	bool bSum = true, bMonotone = true;
	PaneStartOdds Prev = StartOdds(0.0);
	for (int I = 0; I <= 100; ++I)
	{
		const PaneStartOdds O = StartOdds(I / 100.0);
		bSum = bSum && std::fabs(O.Intact + O.Cracked + O.Holed + O.Gone - 1.0) < 1e-9;
		bMonotone = bMonotone && O.Intact <= Prev.Intact + 1e-12 && O.Gone >= Prev.Gone - 1e-12;
		Prev = O;
	}
	const PaneStartOdds S = StartOdds(0.0), Q = StartOdds(0.25), F = StartOdds(1.0);
	char B[300];
	std::snprintf(B, sizeof B, "street: %.0f%% intact; wear 0.25 (~40 m): %.0f%% intact, %.0f%% cracked, %.0f%% holed, %.0f%% gone; floor: %.0f%% intact, %.0f%% gone",
		100 * S.Intact, 100 * Q.Intact, 100 * Q.Cracked, 100 * Q.Holed, 100 * Q.Gone, 100 * F.Intact, 100 * F.Gone);
	const bool bOk = bSum && bMonotone && std::fabs(S.Intact - 0.95) < 1e-9 && Q.Intact > 0.5 && Q.Intact < 0.6 && F.Intact < 0.03 && F.Gone > 0.6;
	Report("g6 deeper panes are likelier to start cracked, holed or gone", bOk, B);
}

void TestStartStates()
{
	const double Wears[3] = {0.0, 0.25, 1.0};
	bool bOk = true;
	char B[400] = "";
	int Len = 0;
	for (double Wear : Wears)
	{
		int Count[4] = {0, 0, 0, 0};
		const int N = 20000;
		for (int I = 0; I < N; ++I)
		{
			Count[static_cast<int>(StartState(Wear, static_cast<std::uint32_t>(I) * 7919u + 13u))]++;
		}
		const PaneStartOdds O = StartOdds(Wear);
		const double Want[4] = {O.Intact, O.Cracked, O.Holed, O.Gone};
		for (int K = 0; K < 4; ++K)
		{
			bOk = bOk && std::fabs(Count[K] / static_cast<double>(N) - Want[K]) < 0.015;
		}
		Len += std::snprintf(B + Len, sizeof B - Len, "wear %.2f: %d/%d/%d/%d; ", Wear, Count[0], Count[1], Count[2], Count[3]);
	}
	const bool bSame = StartState(0.5, 123u) == StartState(0.5, 123u);
	Report("g7 rolled states follow the odds (20000 panes each), same seed same state", bOk && bSame, B);
}

int main()
{
	TestCoverageAndShape();
	TestDaggersGrow();
	TestDeterministic();
	TestFrameHold();
	TestCornerHit();
	TestStartOdds();
	TestStartStates();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
