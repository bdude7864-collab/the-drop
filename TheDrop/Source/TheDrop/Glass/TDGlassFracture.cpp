// THE DROP - annealed glass fracture. See TDGlassFracture.h.
#include "TDGlassFracture.h"

#include <algorithm>
#include <cmath>

namespace TD::Glass
{
namespace
{
constexpr double Pi = 3.14159265358979323846;

// Small deterministic generator (the shard pattern must not depend on the platform's rand()).
class Rng
{
public:
	explicit Rng(std::uint32_t Seed) : State(Seed ? Seed : 0x9E3779B9u) {}
	double Uniform()   // [0, 1)
	{
		State ^= State << 13;
		State ^= State >> 17;
		State ^= State << 5;
		return (State & 0xFFFFFFu) / static_cast<double>(0x1000000);
	}
	double Range(double Lo, double Hi) { return Lo + (Hi - Lo) * Uniform(); }

private:
	std::uint32_t State;
};

// Sutherland-Hodgman against one axis-aligned edge: keep points with Sign * (coord - Edge) >= 0.
std::vector<Vec2> ClipAxis(const std::vector<Vec2>& In, bool bX, double Edge, double Sign)
{
	std::vector<Vec2> Out;
	const size_t N = In.size();
	for (size_t I = 0; I < N; ++I)
	{
		const Vec2& A = In[I];
		const Vec2& B = In[(I + 1) % N];
		const double Da = Sign * ((bX ? A.X : A.Y) - Edge);
		const double Db = Sign * ((bX ? B.X : B.Y) - Edge);
		if (Da >= 0.0) { Out.push_back(A); }
		if ((Da >= 0.0) != (Db >= 0.0))
		{
			const double T = Da / (Da - Db);
			Out.push_back(Vec2{A.X + (B.X - A.X) * T, A.Y + (B.Y - A.Y) * T});
		}
	}
	return Out;
}

std::vector<Vec2> ClipToPane(std::vector<Vec2> P, double W, double H)
{
	P = ClipAxis(P, true, 0.0, 1.0);
	if (P.size() >= 3) { P = ClipAxis(P, true, W, -1.0); }
	if (P.size() >= 3) { P = ClipAxis(P, false, 0.0, 1.0); }
	if (P.size() >= 3) { P = ClipAxis(P, false, H, -1.0); }
	// Drop near-duplicate points the clipping can leave behind.
	std::vector<Vec2> Out;
	for (const Vec2& Q : P)
	{
		if (Out.empty() || std::hypot(Q.X - Out.back().X, Q.Y - Out.back().Y) > 1e-6) { Out.push_back(Q); }
	}
	if (Out.size() > 1 && std::hypot(Out.front().X - Out.back().X, Out.front().Y - Out.back().Y) <= 1e-6) { Out.pop_back(); }
	return Out;
}

Vec2 Centroid(const std::vector<Vec2>& P)
{
	double A = 0.0, Cx = 0.0, Cy = 0.0;
	for (size_t I = 0; I < P.size(); ++I)
	{
		const Vec2& U = P[I];
		const Vec2& V = P[(I + 1) % P.size()];
		const double C = U.X * V.Y - V.X * U.Y;
		A += C;
		Cx += (U.X + V.X) * C;
		Cy += (U.Y + V.Y) * C;
	}
	if (std::fabs(A) < 1e-12)
	{
		return P.empty() ? Vec2{} : P.front();
	}
	return Vec2{Cx / (3.0 * A), Cy / (3.0 * A)};
}
} // namespace

double PolygonArea(const std::vector<Vec2>& P)
{
	double A = 0.0;
	for (size_t I = 0; I < P.size(); ++I)
	{
		const Vec2& U = P[I];
		const Vec2& V = P[(I + 1) % P.size()];
		A += U.X * V.Y - V.X * U.Y;
	}
	return 0.5 * A;
}

bool IsConvex(const std::vector<Vec2>& P)
{
	if (P.size() < 3) { return false; }
	for (size_t I = 0; I < P.size(); ++I)
	{
		const Vec2& A = P[I];
		const Vec2& B = P[(I + 1) % P.size()];
		const Vec2& C = P[(I + 2) % P.size()];
		const double Cross = (B.X - A.X) * (C.Y - B.Y) - (B.Y - A.Y) * (C.X - B.X);
		if (Cross < -1e-9) { return false; }   // counter-clockwise: every turn is a left turn
	}
	return true;
}

std::vector<Shard> Fracture(double Width, double Height, const Vec2& Impact, std::uint32_t Seed, const FractureParams& P)
{
	std::vector<Shard> Shards;
	if (!(Width > 0.0) || !(Height > 0.0)) { return Shards; }
	Rng R(Seed);
	const Vec2 Hit{std::clamp(Impact.X, 0.0, Width), std::clamp(Impact.Y, 0.0, Height)};

	// Radial cracks.
	const int Rays = P.MinRays + static_cast<int>(R.Uniform() * (P.MaxRays - P.MinRays + 1));
	const double Step = 2.0 * Pi / Rays;
	const double Spin = R.Range(0.0, Step);
	std::vector<double> Angles(static_cast<size_t>(Rays));
	for (int I = 0; I < Rays; ++I)
	{
		Angles[static_cast<size_t>(I)] = Spin + I * Step + R.Range(-P.RayJitter, P.RayJitter) * Step;
	}
	std::sort(Angles.begin(), Angles.end());

	// Rings, out past the farthest corner so every bit of the pane is covered.
	const double Reach = std::hypot((std::max)(Hit.X, Width - Hit.X), (std::max)(Hit.Y, Height - Hit.Y)) * 1.05;
	std::vector<double> Rings;
	for (double Rad = P.FirstRing; ; Rad *= P.RingGrowth)
	{
		Rings.push_back(Rad);
		if (Rad > Reach) { break; }
	}
	Rings.back() = (std::max)(Rings.back(), Reach) * 1.6;   // the last ring is never wobbled inside the pane
	const size_t K = Rings.size();

	// Crack point on ray i, ring k: wobbled, but always outside the ring inside it on the same ray.
	std::vector<std::vector<Vec2>> Pt(static_cast<size_t>(Rays), std::vector<Vec2>(K));
	for (size_t I = 0; I < static_cast<size_t>(Rays); ++I)
	{
		double Prev = 0.0;
		for (size_t Kk = 0; Kk < K; ++Kk)
		{
			const double Wobble = (Kk + 1 == K) ? 0.0 : R.Range(-P.RingWobble, P.RingWobble);
			const double Rad = (std::max)(Rings[Kk] * (1.0 + Wobble), Prev * 1.15 + 1e-3);
			Prev = Rad;
			Pt[I][Kk] = Vec2{Hit.X + Rad * std::cos(Angles[I]), Hit.Y + Rad * std::sin(Angles[I])};
		}
	}

	double FarthestShard = 0.0;
	for (size_t I = 0; I < static_cast<size_t>(Rays); ++I)
	{
		const size_t J = (I + 1) % static_cast<size_t>(Rays);
		size_t Inner = 0;   // ring the current cell starts from (0 = the hit itself)
		for (size_t Kk = 0; Kk < K; ++Kk)
		{
			// Beyond the first two rings a concentric crack may not cross this wedge: the cell runs on outward.
			if (Kk >= 2 && Kk + 1 < K && R.Uniform() < P.RingSkip) { continue; }
			std::vector<Vec2> Cell;
			if (Inner == 0)
			{
				Cell = {Hit, Pt[I][Kk], Pt[J][Kk]};
			}
			else
			{
				Cell = {Pt[I][Inner - 1], Pt[I][Kk], Pt[J][Kk], Pt[J][Inner - 1]};
			}
			Inner = Kk + 1;
			if (PolygonArea(Cell) < 0.0) { std::reverse(Cell.begin(), Cell.end()); }
			std::vector<Vec2> Clipped = ClipToPane(Cell, Width, Height);
			if (Clipped.size() < 3) { continue; }
			const double Area = PolygonArea(Clipped);
			if (Area < P.MinShardArea) { continue; }
			Shard S;
			S.Outline = std::move(Clipped);
			S.Area = Area;
			S.Centroid = Centroid(S.Outline);
			FarthestShard = (std::max)(FarthestShard, std::hypot(S.Centroid.X - Hit.X, S.Centroid.Y - Hit.Y));
			Shards.push_back(std::move(S));
		}
	}

	// Pieces along the frame, far from the hit, stay in it.
	const double Edge = 0.005;
	for (Shard& S : Shards)
	{
		bool bTouchesFrame = false;
		for (const Vec2& Q : S.Outline)
		{
			if (Q.X < Edge || Q.Y < Edge || Q.X > Width - Edge || Q.Y > Height - Edge) { bTouchesFrame = true; break; }
		}
		const double D = std::hypot(S.Centroid.X - Hit.X, S.Centroid.Y - Hit.Y);
		S.bStaysInFrame = bTouchesFrame && D > P.FrameHoldDistance * FarthestShard && R.Uniform() < P.FrameHoldChance;
	}
	return Shards;
}

PaneStartOdds StartOdds(double Wear)
{
	const double W = std::clamp(Wear, 0.0, 1.0);
	const double Damaged = std::clamp(0.05 + 1.6 * W, 0.0, 0.98);
	// How the damaged ones split: cracks early on, empty frames deep down.
	const double Cracked = 1.0 - W;
	const double Holed = 1.0;
	const double Gone = 2.0 * W * W;
	const double Sum = Cracked + Holed + Gone;
	PaneStartOdds O;
	O.Intact = 1.0 - Damaged;
	O.Cracked = Damaged * Cracked / Sum;
	O.Holed = Damaged * Holed / Sum;
	O.Gone = Damaged * Gone / Sum;
	return O;
}

PaneStart StartState(double Wear, std::uint32_t Seed)
{
	Rng R(Seed * 2654435761u + 0x51A7u);
	R.Uniform();   // the first draw of a fresh seed is weakly mixed
	const double U = R.Uniform();
	const PaneStartOdds O = StartOdds(Wear);
	if (U < O.Intact) { return PaneStart::Intact; }
	if (U < O.Intact + O.Cracked) { return PaneStart::Cracked; }
	if (U < O.Intact + O.Cracked + O.Holed) { return PaneStart::Holed; }
	return PaneStart::Gone;
}
} // namespace TD::Glass
