// THE DROP - see TDSump.h.
#include "Mission/TDSump.h"

#include <algorithm>
#include <cmath>

namespace TD { namespace Sump {

namespace
{
	double ClampSump(double X, double A, double B) { return X < A ? A : X > B ? B : X; }
	double SmoothSump(double X) { X = ClampSump(X, 0.0, 1.0); return X * X * (3.0 - 2.0 * X); }
	Vec3 CrossSump(const Vec3& A, const Vec3& B) { return Vec3(A.Y * B.Z - A.Z * B.Y, A.Z * B.X - A.X * B.Z, A.X * B.Y - A.Y * B.X); }
	double SignSump(double X) { return X < 0.0 ? -1.0 : 1.0; }
}

Tube::Tube(const std::vector<Station>& Stations)
{
	// a smooth curve through the stations, then points at even distances on it
	std::vector<Vec3> Fine;
	std::vector<double> FineW, FineH;
	const int N = static_cast<int>(Stations.size());
	const auto P = [&](int I) { const Station& A = Stations[static_cast<std::size_t>(std::max(0, std::min(N - 1, I)))]; return Vec3(A.X, A.Y, A.Z); };
	constexpr int Parts = 60;
	for (int I = 0; I + 1 < N; ++I)
	{
		const Vec3 A = P(I - 1), B = P(I), C = P(I + 1), D = P(I + 2);
		for (int K = 0; K < Parts + (I + 2 == N ? 1 : 0); ++K)
		{
			const double X = static_cast<double>(K) / Parts;
			Fine.push_back((B * 2.0 + (C - A) * X + (A * 2.0 - B * 5.0 + C * 4.0 - D) * (X * X) + (B * 3.0 - A - C * 3.0 + D) * (X * X * X)) * 0.5);
			const Station& M = Stations[static_cast<std::size_t>(I)];
			const Station& O = Stations[static_cast<std::size_t>(I + 1)];
			FineW.push_back(M.W + (O.W - M.W) * SmoothSump(X));
			FineH.push_back(M.H + (O.H - M.H) * SmoothSump(X));
		}
	}
	double Left = 0.0;
	Points.push_back(Fine.front());
	Wides.push_back(FineW.front());
	Highs.push_back(FineH.front());
	for (std::size_t I = 1; I < Fine.size(); ++I)
	{
		const double Long = TD::Rope::Length(Fine[I] - Fine[I - 1]);
		double At = Step - Left;
		while (At <= Long)
		{
			const double X = At / Long;
			Points.push_back(TD::Rope::Lerp(Fine[I - 1], Fine[I], X));
			Wides.push_back(FineW[I - 1] + (FineW[I] - FineW[I - 1]) * X);
			Highs.push_back(FineH[I - 1] + (FineH[I] - FineH[I - 1]) * X);
			At += Step;
		}
		Left = Long - (At - Step);
	}
	for (std::size_t I = 0; I < Points.size(); ++I)
	{
		const std::size_t A = I < 3 ? 0 : I - 3, B = std::min(Points.size() - 1, I + 3);
		Ways.push_back(TD::Rope::SafeNormal(Points[B] - Points[A], Vec3(1.0, 0.0, 0.0)));
	}
}

void Tube::Where(double S, int& I, double& F) const
{
	const double X = ClampSump(S / Step, 0.0, static_cast<double>(Points.size() - 1));
	I = std::min(static_cast<int>(X), static_cast<int>(Points.size()) - 2);
	F = X - I;
}

Vec3 Tube::At(double S) const { int I; double F; Where(S, I, F); return TD::Rope::Lerp(Points[static_cast<std::size_t>(I)], Points[static_cast<std::size_t>(I) + 1], F); }
Vec3 Tube::Along(double S) const { int I; double F; Where(S, I, F); return TD::Rope::SafeNormal(TD::Rope::Lerp(Ways[static_cast<std::size_t>(I)], Ways[static_cast<std::size_t>(I) + 1], F), Vec3(1.0, 0.0, 0.0)); }
Vec3 Tube::Right(double S) const { const Vec3 A = Along(S); return TD::Rope::SafeNormal(Vec3(-A.Y, A.X, 0.0), Vec3(0.0, 1.0, 0.0)); }
Vec3 Tube::Up(double S) const { return CrossSump(Along(S), Right(S)); }
double Tube::Wide(double S) const { int I; double F; Where(S, I, F); return Wides[static_cast<std::size_t>(I)] + (Wides[static_cast<std::size_t>(I) + 1] - Wides[static_cast<std::size_t>(I)]) * F; }
double Tube::High(double S) const { int I; double F; Where(S, I, F); return Highs[static_cast<std::size_t>(I)] + (Highs[static_cast<std::size_t>(I) + 1] - Highs[static_cast<std::size_t>(I)]) * F; }

double Tube::Near(const Vec3& P, double Guess) const
{
	double S = ClampSump(Guess, 0.0, Length());
	for (int I = 0; I < 6; ++I) { S = ClampSump(S + ClampSump(TD::Rope::Dot(P - At(S), Along(S)), -2.0, 2.0), 0.0, Length()); }
	return S;
}

Vec3 Tube::Keep(const Vec3& P, double R, double& S, double* Touched) const
{
	S = Near(P, S);
	const Vec3 M = At(S), A = Along(S), Ri = Right(S), U3 = Up(S), D = P - M;
	double Ahead = TD::Rope::Dot(D, A), U = TD::Rope::Dot(D, Ri), Vz = TD::Rope::Dot(D, U3);
	const double U0 = U, V0 = Vz;
	// the ends are shut
	Ahead = ClampSump(Ahead, 0.0, 0.0);
	const double W = std::max(Wide(S) - R, 0.05), H = std::max(High(S) - 0.8 * R, 0.05);
	const double Out = std::pow(std::fabs(U) / W, 3.0) + std::pow(std::fabs(Vz) / H, 3.0);
	if (Out > 1.0) { const double K = 1.0 / std::cbrt(Out); U *= K; Vz *= K; }
	for (const Pillar& Pi : Pillars)
	{
		const double L = Pi.Long + R, B = Pi.Wide + R, X = (S - Pi.S) / L, Y = (U - Pi.U) / B;
		const double Q = std::pow(std::fabs(X), 4.0) + std::pow(std::fabs(Y), 4.0);
		if (Q >= 1.0) { continue; }
		// before its two ends he is pushed back along the passage, so that he can feel his way along its face; beside it to the side
		const double Beside = B * std::pow(1.0 - std::pow(std::fabs(X), 4.0), 0.25), Before = L * std::pow(1.0 - std::pow(std::fabs(Y), 4.0), 0.25);
		const double Past = Pi.U + SignSump(U - Pi.U) * Beside;
		const bool bShut = std::fabs(Past) > W;                           // on that side there is no way between it and the wall
		if (!bShut && std::fabs(S - Pi.S) < 0.75 * Pi.Long) { U = Past; }
		else { S = Pi.S + SignSump(S - Pi.S) * Before; }
	}
	const Vec3 Q = Place(S, U, Vz) + A * Ahead;
	if (Touched != nullptr) { *Touched = std::hypot(U - U0, Vz - V0); }
	return Q;
}

bool Tube::Inside(const Vec3& P, double Guess, double Spare) const
{
	const double S = Near(P, Guess);
	const Vec3 D = P - At(S);
	const double U = std::fabs(TD::Rope::Dot(D, Right(S))) / std::max(Wide(S) - Spare, 0.01), Vz = std::fabs(TD::Rope::Dot(D, Up(S))) / std::max(High(S) - Spare, 0.01);
	return U * U * U + Vz * Vz * Vz <= 1.0;
}

// ------------------------------------------------------------------ the line
Guideline::Guideline(const Tube& T, const std::vector<Tie>& In)
{
	for (const Tie& A : In)
	{
		Corners.push_back(T.Place(A.S, A.U, A.V));
		Along_.push_back(Corners.size() < 2 ? 0.0 : Along_.back() + TD::Rope::Length(Corners.back() - Corners[Corners.size() - 2]));
	}
}

int Guideline::Section(double L) const
{
	int I = 0;
	while (I + 2 < Ties() && L > TieAt(I + 1)) { ++I; }
	return I;
}

Vec3 Guideline::At(double L) const
{
	const int I = Section(L);
	const double A = TieAt(I), B = TieAt(I + 1), X = ClampSump((L - A) / std::max(B - A, 1.0e-6), 0.0, 1.0);
	// between two tie-offs it hangs a little
	Vec3 P = TD::Rope::Lerp(Corner(I), Corner(I + 1), X);
	P.Z -= 0.012 * (B - A) * 4.0 * X * (1.0 - X);
	return P;
}

Vec3 Guideline::Direction(double L) const { const int I = Section(L); return TD::Rope::SafeNormal(Corner(I + 1) - Corner(I), Vec3(1.0, 0.0, 0.0)); }

double Guideline::Nearest(const Vec3& P, double From, double To) const
{
	double Best = From, Far = 1.0e9;
	for (int I = 0; I + 1 < Ties(); ++I)
	{
		const double A = std::max(From, TieAt(I)), B = std::min(To, TieAt(I + 1));
		if (A > B) { continue; }
		const double L = ClampSump(TieAt(I) + TD::Rope::Dot(P - Corner(I), Direction(TieAt(I) + 0.001)), A, B), D = TD::Rope::Length(P - At(L));
		if (D < Far) { Far = D; Best = L; }
	}
	return Best;
}

double Guideline::NearestThere(const Vec3& P) const
{
	if (!IsBroken()) { return Nearest(P, 0.0, Length()); }
	const double A = Nearest(P, 0.0, GapFrom), B = Nearest(P, GapTo, Length());
	return TD::Rope::Length(At(A) - P) <= TD::Rope::Length(At(B) - P) ? A : B;
}

// ------------------------------------------------------------------ the passage of 4.2
Tube ThePassage()
{
	Tube T({{2.6, 0.0, -1.2, 2.2, 1.1}, {12.0, 0.5, -3.2, 2.0, 1.1}, {26.5, 2.0, -6.5, 2.6, 1.5}, {45.5, 7.0, -9.0, 3.0, 1.8}, {63.0, 15.0, -11.0, 2.4, 1.4}, {77.0, 27.0, -12.4, 2.1, 1.2}, {80.0, 40.0, -13.2, 2.4, 1.0},
		{74.0, 56.0, -13.8, 3.0, 0.72}, {70.0, 74.0, -14.0, 3.3, 0.62}, {73.0, 92.0, -13.9, 3.2, 0.62}, {80.0, 108.0, -13.4, 1.15, 0.92}, {88.0, 122.0, -12.0, 1.40, 1.0}, {99.0, 135.0, -9.2, 2.1, 1.3}, {110.0, 147.0, -4.8, 2.6, 1.7},
		{116.0, 155.0, -1.3, 3.0, 1.9}});
	Pillar Slot;
	Slot.S = 170.0; Slot.U = -0.62; Slot.Long = 1.5; Slot.Wide = 0.16;
	T.Pillars.push_back(Slot);
	return T;
}

// Tied off where the rock has a nose for it, now on the left, now on the right, and always so that it runs free in between; at 170 m it goes through on the wrong side of the pillar.
std::vector<Tie> HerLine()
{
	return {{0.0, -0.9, 0.2}, {9.0, -1.2, 0.1}, {21.0, -1.3, 0.3}, {33.0, -1.5, 0.2}, {46.0, -1.7, 0.4}, {58.0, -1.4, 0.2}, {70.0, -1.2, 0.1}, {80.0, 0.9, 0.1}, {88.0, 1.4, -0.1}, {97.0, 1.6, -0.1}, {108.0, 1.4, -0.2},
		{119.0, 0.6, -0.2}, {130.0, -0.7, -0.15}, {141.0, -1.3, -0.1}, {152.0, -1.5, -0.1}, {160.0, -1.25, -0.1}, {167.0, -0.95, -0.1}, {173.2, -0.95, -0.1}, {183.0, -0.85, 0.1}, {194.0, -1.0, 0.2}, {205.0, -1.2, 0.3}, {216.0, -1.5, 0.3}, {225.0, -1.7, 0.2}};
}

double Sight(double In, double Since)
{
	constexpr double Clear = 9.0, Mud = 0.30, Settled = 5.0;
	if (Since < 0.0) { return Clear; }
	const double Then = Mud * std::pow(Settled / Mud, SmoothSump((In - 196.0) / 20.0));
	return Clear * std::pow(Then / Clear, SmoothSump((Since - 1.5) / 9.0));
}

double Current(double SinceOn, double SinceBack)
{
	constexpr double Always = 0.05;
	const auto Swell = [](double X, double Long, double Rises) { return X < 0.0 || X > Long ? 0.0 : SmoothSump(X / Rises) * SmoothSump((Long - X) / Rises); };
	return Always + 0.30 * Swell(SinceOn, PumpsFor, 5.0) - 0.47 * Swell(SinceBack, BackFor, 3.0);
}

// ------------------------------------------------------------------ somebody in it
Swimmer::Swimmer(const Tube& InTube, const Guideline& InLine, double InS, double U, double Vz) : T(InTube), G(InLine) { Put(InS, U, Vz, false); }

void Swimmer::Put(double InS, double U, double InV, bool bOnLine)
{
	S = InS;
	P = T.Keep(T.Place(S, U, InV), Thick, S);
	V = Vec3();
	bHolds = bOnLine;
	bClipped = bStopped = false;
	PassesFor = 0.0;
	if (bOnLine)
	{
		HandAt = G.Nearest(P, 0.0, G.Length());
		From = G.Section(HandAt);
	}
}

Vec3 Swimmer::HandIs() const { return bHolds ? G.At(HandAt) : P + TD::Rope::SafeNormal(T.Along(S), Vec3(1.0, 0.0, 0.0)) * 0.5; }

bool Swimmer::AtTie() const
{
	if (!bHolds || PassesFor > 0.0) { return false; }
	return Way > 0.0 ? From + 2 < G.Ties() && HandAt > G.TieAt(From + 1) - Finger - 1.0e-3 : From > 0 && HandAt < G.TieAt(From) + Finger + 1.0e-3;
}

void Swimmer::Tether(const Vec3& To, double Long, double& Pulls)
{
	const Vec3 D = P - To;
	const double Far = TD::Rope::Length(D);
	if (Far <= Long) { return; }
	const Vec3 N = D / Far;
	Pulls = std::max(Pulls, Far - Long);
	P = To + N * Long;
	const double Outward = TD::Rope::Dot(V, N);
	if (Outward > 0.0) { V -= N * Outward; }
}

std::vector<Felt> Swimmer::Tick(double Dt, const Wants& W, double Sight, double Flow)
{
	std::vector<Felt> Out;
	const auto Say = [&Out](Feels What, double Hard = 0.0) { Felt F; F.What = What; F.Hard = Hard; Out.push_back(F); };
	const bool bBlind = Sight < 1.2;

	// ---- the hand
	if (W.bHand)
	{
		if (bHolds) { bHolds = bStopped = false; PassesFor = 0.0; Say(Feels::LetsGo); }
		else
		{
			// what he sees he can take; what he does not see he has to find first
			const double L = G.NearestThere(P);
			if (TD::Rope::Length(G.At(L) - P) < Reach && !bBlind) { bHolds = true; HandAt = L; From = G.Section(L); Say(Feels::Takes); }
		}
	}
	if (W.bSweeps && !bHolds)
	{
		// the arm goes round before him from left to right and back
		SweepsFor += Dt;
		Turn = std::sin(1.9 * SweepsFor);
		const Vec3 F = TD::Rope::SafeNormal(Vec3(W.Looks.X, W.Looks.Y, 0.0), Vec3(1.0, 0.0, 0.0)), Ri(-F.Y, F.X, 0.0);
		const double Angle = 1.45 * Turn;
		const Vec3 Arm = F * std::cos(Angle) + Ri * std::sin(Angle);
		for (double A = 0.35; A <= 1.0 && !bHolds; A += 0.05)
		{
			const Vec3 Tip = P + Arm * A;
			const double L = G.NearestThere(Tip);
			const Vec3 D = G.At(L) - Tip;
			// fingers are spread, and the arm goes up and down as well
			if (std::hypot(D.X, D.Y) < 0.10 && std::fabs(D.Z) < 0.70) { bHolds = true; HandAt = L; From = G.Section(L); Say(Feels::Finds); }
		}
	}
	else { SweepsFor = 0.0; Turn = 0.0; }
	if (W.bClip)
	{
		if (bClipped) { bClipped = false; Say(Feels::Unclips); }
		else if (bHolds) { bClipped = true; ClipAt = HandAt; ClipFrom = From; Say(Feels::Clips); }
	}

	// ---- which way he goes. With the hand on it he goes along the line, whichever way of the two he looks, and beside it at arm's length
	Vec3 Looks = TD::Rope::SafeNormal(W.Looks, Vec3(1.0, 0.0, 0.0));
	double Drifts = 0.0, Lifts = 0.0;
	if (bHolds)
	{
		const Vec3 Line = G.Direction(HandAt);
		const double A = TD::Rope::Dot(Looks, Line);
		if (std::fabs(A) > 0.15) { Face = SignSump(A); }
		Looks = TD::Rope::SafeNormal(Looks * 0.2 + Line * (0.8 * Face), Line);
		if (std::fabs(W.Ahead) > 0.1)
		{
			const Vec3 To = G.At(G.Nearest(P, 0.0, G.Length())) - P;
			const double U = TD::Rope::Dot(To, T.Right(S)), LineU = TD::Rope::Dot(P + To - T.At(S), T.Right(S));
			if (LineU > 0.35) { Beside = -1.0; } else if (LineU < -0.05) { Beside = 1.0; }
			if (std::fabs(W.Aside) < 0.1) { Drifts = ClampSump(1.6 * (U + Beside * Off), -0.6, 0.6); }
			if (std::fabs(W.Rise) < 0.1) { Lifts = ClampSump(1.6 * (To.Z + 0.05), -0.6, 0.6); }
		}
	}
	else
	{
		// he hangs where he is, neither up nor down, and goes with the ground when it rises: nobody who sees nothing looks up a slope
		const Vec3 Runs = T.Along(S);
		const double Flat = std::max(std::hypot(Runs.X, Runs.Y), 0.2);
		Looks = TD::Rope::SafeNormal(Looks + Vec3(0.0, 0.0, (Looks.X * Runs.X + Looks.Y * Runs.Y) / Flat * Runs.Z / Flat), Looks);
		if (std::fabs(W.Rise) < 0.1) { Lifts = ClampSump(0.9 * TD::Rope::Dot(T.At(S) - P, T.Up(S)), -0.5, 0.5); }
	}
	const Vec3 Aside = TD::Rope::SafeNormal(Vec3(-Looks.Y, Looks.X, 0.0), Vec3(0.0, 1.0, 0.0));
	Vec3 Go = Looks * W.Ahead + Aside * W.Aside + Vec3(0.0, 0.0, W.Rise);
	const double Big = TD::Rope::Length(Go);
	if (Big > 1.0) { Go = Go / Big; }
	if (bHolds && Big > 0.1) { const double A = TD::Rope::Dot(Go, G.Direction(HandAt)); if (std::fabs(A) > 0.25) { Way = SignSump(A); } }

	if (PassesFor > 0.0)
	{
		PassesFor -= Dt;
		if (PassesFor <= 0.0)
		{
			From += Way > 0.0 ? 1 : -1;
			HandAt = Way > 0.0 ? G.TieAt(From) + Finger : G.TieAt(From + 1) - Finger;
			bStopped = false;
			if (bClipped) { ClipFrom = From; ClipAt = HandAt; }          // the sling goes along with the second hand
			Say(Feels::Past);
		}
	}
	else if (W.bPast && AtTie()) { PassesFor = 0.9; }

	// ---- the water, and he in it
	const double Most = std::fabs(W.Ahead) > std::fabs(W.Aside) ? (bBlind ? Blind : Clear) : Side;
	const Vec3 Water = T.Along(S) * Flow, Target = Go * Most + (T.Right(S) * Drifts + Vec3(0.0, 0.0, Lifts)) * Side + Water;
	V += (Target - V) * std::min(1.0, Dt / 0.7);
	const Vec3 Before = P;
	P += V * Dt;
	double Touched = 0.0;
	P = T.Keep(P, Thick, S, &Touched);
	if (Touched > 1.0e-4)
	{
		const Vec3 Real = (P - Before) / std::max(Dt, 1.0e-4);
		const double Lost = TD::Rope::Length(V - Real);
		if (!bTouched && Lost > 0.12) { Say(Feels::Bumps, Lost); }
		V = Real;
	}
	bTouched = Touched > 1.0e-4;

	// ---- the hand slides along as far as the next tie-off, and holds him there
	if (bHolds)
	{
		double A = G.TieAt(From) + (From > 0 ? Finger : 0.0), B = G.TieAt(From + 1) - (From + 2 < G.Ties() ? Finger : 0.0);
		if (G.IsBroken()) { if (HandAt <= G.BrokenFrom()) { B = std::min(B, G.BrokenFrom()); } else { A = std::max(A, G.BrokenTo()); } }
		// it slides ahead of him while he goes, and closes when he does not
		const double Near = G.Nearest(P, A, B), Off_ = TD::Rope::Length(G.At(Near) - P), Arm = std::sqrt(std::max(0.0, (Reach - 0.06) * (Reach - 0.06) - Off_ * Off_));
		const double Want = Big > 0.1 ? ClampSump(Near + std::min(Lead, Arm) * Way, A, B) : ClampSump(HandAt, A, B);
		const double Was = HandAt;
		if (PassesFor <= 0.0) { HandAt += ClampSump(Want - HandAt, -1.3 * Dt, 1.3 * Dt); }
		const double K = Guideline::KnotEvery;
		if (std::floor(Was / K) != std::floor(HandAt / K)) { Say(Feels::Knot, K * std::floor(std::max(Was, HandAt) / K)); }
		double Pulls = 0.0;
		Tether(G.At(HandAt), Reach, Pulls);
		if (Pulls > 0.0) { P = T.Keep(P, Thick, S); }
		const bool bNow = AtTie() && Big > 0.1;
		if (bNow && !bStopped) { Say(Feels::Stops); }
		bStopped = bNow;
	}
	if (bClipped)
	{
		if (!bHolds)
		{
			const double A = G.TieAt(ClipFrom), B = G.TieAt(ClipFrom + 1);
			ClipAt += ClampSump(G.Nearest(P, A, B) - ClipAt, -0.6 * Dt, 0.6 * Dt);
		}
		else { ClipAt = HandAt; ClipFrom = From; }
		double Pulls = 0.0;
		Tether(G.At(ClipAt), Sling, Pulls);
		if (Pulls > 0.0) { P = T.Keep(P, Thick, S); }
	}
	if (bReel)
	{
		double Pulls = 0.0;
		Tether(Anchor, ReelLong, Pulls);
		if (Pulls > 0.0) { P = T.Keep(P, Thick, S); }
	}
	return Out;
}

// ------------------------------------------------------------------ the loop
void Loop::Tick(double Dt, double Effort, double Fear)
{
	const double E = ClampSump(Effort, 0.0, 1.0), F = ClampSump(Fear, 0.0, 1.0);
	// calm work is taken out as it comes; what is over it adds up
	const double Makes = 0.0035 + 0.030 * E * E + 0.030 * F * E + 0.004 * F, Takes = 0.020 + 0.012 * (1.0 - E);
	Co2 = ClampSump(Co2 + (Makes - Takes * (bSpent ? 1.4 : 1.0)) * Dt, 0.0, 1.0);
	if (Co2 >= 1.0) { bSpent = true; }
	if (bSpent && Co2 < 0.45) { bSpent = false; }
	const double Wanted = 9.0 + 7.0 * E + 9.0 * F + 16.0 * Co2 * Co2;
	Rate += (Wanted - Rate) * std::min(1.0, Dt / 6.0);
}

} }
