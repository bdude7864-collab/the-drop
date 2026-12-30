// THE DROP - rope solver tests. Heights from the M0 rope lab tower (TD_M0_RopeLab_anchors.json):
// top bolts at 50.0 m, S2 rebelay at 33.8 m, S3 deviation at 28.0 m.
#include "../Source/TheDrop/Rope/TDRopeSolver.h"

#include <cmath>
#include <cstdio>
#include <functional>
#include <vector>

using namespace TD::Rope;

namespace
{
constexpr double TwoPi = 6.283185307179586;
constexpr double TopZ = 50.0;
constexpr double RebelayZ = 33.8;
constexpr double DeviationZ = 28.0;

int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

bool Finite(const Vec3& V) { return std::isfinite(V.X) && std::isfinite(V.Y) && std::isfinite(V.Z); }

struct Box
{
	Vec3 Lo;
	Vec3 Hi;
};

class BoxWorld : public ICollisionQuery
{
public:
	std::vector<Box> Boxes;
	bool Raycast(const Vec3& From, const Vec3& To, RayHit& OutHit) const override
	{
		double BestT = 2.0;
		bool bAny = false;
		for (const Box& B : Boxes)
		{
			const double O[3] = {From.X, From.Y, From.Z};
			const double D[3] = {To.X - From.X, To.Y - From.Y, To.Z - From.Z};
			const double L[3] = {B.Lo.X, B.Lo.Y, B.Lo.Z};
			const double H[3] = {B.Hi.X, B.Hi.Y, B.Hi.Z};
			double T0 = 0.0, T1 = 1.0;
			int Axis = -1;
			double Sign = 0.0;
			bool bMiss = false;
			for (int A = 0; A < 3 && !bMiss; ++A)
			{
				if (std::fabs(D[A]) < 1e-12)
				{
					if (O[A] < L[A] || O[A] > H[A]) { bMiss = true; }
					continue;
				}
				double Ta = (L[A] - O[A]) / D[A];
				double Tb = (H[A] - O[A]) / D[A];
				const double Na = D[A] > 0.0 ? -1.0 : 1.0;
				if (Ta > Tb) { const double S = Ta; Ta = Tb; Tb = S; }
				if (Ta > T0) { T0 = Ta; Axis = A; Sign = Na; }
				if (Tb < T1) { T1 = Tb; }
				if (T0 > T1) { bMiss = true; }
			}
			if (bMiss || Axis < 0) { continue; } // Axis < 0: started inside -> ignored, like UE
			if (T0 < BestT)
			{
				BestT = T0;
				bAny = true;
				OutHit.Point = Lerp(From, To, T0);
				OutHit.Normal = Vec3(Axis == 0 ? Sign : 0.0, Axis == 1 ? Sign : 0.0, Axis == 2 ? Sign : 0.0);
				OutHit.Sharpness = 1.0;
			}
		}
		return bAny;
	}
};

class Recorder : public IRopeListener
{
public:
	std::vector<CatchEvent> Catches;
	int DamageEvents = 0;
	void OnCatch(const CatchEvent& E) override { Catches.push_back(E); }
	void OnContactDamage(int, double) override { ++DamageEvents; }
	std::vector<bool> Ends;
	void OnRopeEnd(bool bKnot) override { Ends.push_back(bKnot); }
};

void Run(RopeSolver& S, double Seconds, double Dt, const std::function<void(double)>& PerFrame = nullptr)
{
	const int Frames = static_cast<int>(std::lround(Seconds / Dt));
	for (int I = 0; I < Frames; ++I)
	{
		if (PerFrame) { PerFrame(I * Dt); }
		S.Step(Dt);
	}
}

// Hang a climber on a free rope from the 50 m tower top and let it settle.
void Hang(RopeSolver& S, double Rope, double Settle)
{
	S.ClipIn(Vec3(0, 0, TopZ), Rope);
	S.SetClimberState(Vec3(0, 0, TopZ - Rope), Vec3());
	S.SetFeed(0.0);
	Run(S, Settle, 1.0 / 60.0);
}

void TestStaticHang()
{
	RopeSolver S;
	Hang(S, 30.0, 120.0);
	const RopeParams& P = S.GetParams();
	const double Expected = P.MassKg * P.Gravity * 30.0 / P.StiffnessEA;
	const double Stretch = S.GetGeometricLength() - S.GetPaidOutLength();
	const double Err = std::fabs(Stretch - Expected) / Expected;
	const bool bOk = Err < 0.05 && Finite(S.GetPosition()) && Finite(S.GetVelocity()) && Length(S.GetVelocity()) < 0.01;
	char B[256];
	std::snprintf(B, sizeof B, "stretch %.3f m expected %.3f m (err %.2f%%), T=%.0f N, |v|=%.4f", Stretch, Expected, Err * 100, S.GetTension(), Length(S.GetVelocity()));
	Report("a static hang 85 kg / 30 m", bOk, B);
}

void TestBrake()
{
	char B[512];
	RopeSolver S;
	Hang(S, 5.0, 5.0);
	const double Z0 = S.GetPosition().Z;
	Run(S, 10.0, 1.0 / 60.0);
	const double Locked = std::fabs(S.GetPosition().Z - Z0);

	double Speeds[3] = {0, 0, 0};
	const double Feeds[3] = {0.8, 0.9, 1.0};
	for (int I = 0; I < 3; ++I)
	{
		RopeSolver R;
		Hang(R, 5.0, 5.0);
		R.SetFeed(Feeds[I]);
		Run(R, 4.0, 1.0 / 60.0);
		const double Za = R.GetPosition().Z;
		Run(R, 1.0, 1.0 / 60.0);
		Speeds[I] = Za - R.GetPosition().Z;
	}
	// Lock after 4 s at Feed 1: measure distance to the low point.
	RopeSolver L;
	Hang(L, 5.0, 5.0);
	L.SetFeed(1.0);
	Run(L, 4.0, 1.0 / 60.0);
	const double LockSpeed = -L.GetVelocity().Z;
	const double ZLock = L.GetPosition().Z;
	L.SetFeed(0.0);
	double Lowest = ZLock;
	Run(L, 5.0, 1.0 / 240.0, [&](double) { Lowest = (std::min)(Lowest, L.GetPosition().Z); });
	const double Stop = ZLock - Lowest;
	const bool bOk = Locked < 0.01 && Speeds[0] > 0.05 && Speeds[1] > Speeds[0] && Speeds[2] > Speeds[1] && Stop < 1.5 && L.GetFeedSpeed() == 0.0;
	std::snprintf(B, sizeof B, "locked drift %.4f m/10 s; speed @Feed .8/.9/1 = %.2f/%.2f/%.2f m/s; lock at %.2f m/s stops in %.2f m", Locked, Speeds[0], Speeds[1], Speeds[2], LockSpeed, Stop);
	Report("b brake / descender", bOk, B);
}

void TestAscend()
{
	RopeSolver S;
	Hang(S, 30.0, 60.0);
	const double Z0 = S.GetPosition().Z;
	for (int I = 0; I < 20; ++I)
	{
		S.AscendStep(0.4);
		Run(S, 1.0, 1.0 / 60.0);
	}
	Run(S, 30.0, 1.0 / 60.0);
	const double Rise = S.GetPosition().Z - Z0;
	char B[256];
	std::snprintf(B, sizeof B, "20 x 0.4 m strokes raised %.2f m (target 8, stretch recovery adds ~0.27)", Rise);
	Report("c ascend (frog)", std::fabs(Rise - 8.0) < 0.8, B);
}

void TestPendulum()
{
	RopeSolver S;
	Hang(S, 10.0, 60.0);
	const double L = S.GetGeometricLength();
	const double Expected = TwoPi * std::sqrt(L / S.GetParams().Gravity);
	S.SetClimberState(S.GetPosition(), Vec3(0.3 * std::sqrt(9.81 / L), 0, 0));
	const double Dt = 1.0 / 240.0;
	double PrevX = S.GetPosition().X, T = 0.0, First = -1.0, LastC = -1.0;
	int Crossings = 0;
	for (int I = 0; I < static_cast<int>(40.0 / Dt); ++I)
	{
		S.Step(Dt);
		T += Dt;
		const double X = S.GetPosition().X;
		if (PrevX < 0.0 && X >= 0.0)
		{
			const double Tc = T - Dt * X / (X - PrevX);
			if (First < 0.0) { First = Tc; } else { ++Crossings; LastC = Tc; }
		}
		PrevX = X;
	}
	const double Period = Crossings > 0 ? (LastC - First) / Crossings : 0.0;
	const double Err = std::fabs(Period - Expected) / Expected;
	char B[256];
	std::snprintf(B, sizeof B, "period %.3f s expected %.3f s (L=%.3f m, err %.2f%%, %d periods)", Period, Expected, L, Err * 100, Crossings);
	Report("d pendulum period", Crossings >= 4 && Err < 0.05, B);
}

void TestWrap()
{
	BoxWorld W;
	W.Boxes.push_back({Vec3(-6.0, -3.0, 44.0), Vec3(-0.3, 3.0, 49.0)}); // block left of the hang line
	RopeSolver S;
	RopeParams NoLoss = S.GetParams();   // a geometry test: no air drag or swing losses, so the swing reaches the block
	NoLoss.AirDensity = 0.0;
	NoLoss.SwingDamping = 0.0;
	S.SetParams(NoLoss);
	S.SetCollision(&W);
	Hang(S, 10.0, 20.0);
	S.SetClimberState(S.GetPosition(), Vec3(-5.0, 0, 0));
	int MaxPts = 1;
	bool bWrappedLeft = false, bUnwrappedRight = false, bThrough = false;
	Run(S, 20.0, 1.0 / 60.0, [&](double) {
		const int N = static_cast<int>(S.GetPoints().size());
		MaxPts = (std::max)(MaxPts, N);
		const Vec3 X = S.GetPosition();
		if (N == 2 && X.X < -3.0) { bWrappedLeft = true; }
		if (N == 1 && X.X > 1.0) { bUnwrappedRight = true; }
		RayHit H;
		const auto& Pts = S.GetPoints();
		for (size_t I = 0; I + 1 < Pts.size(); ++I)
		{
			const Vec3 Dir = SafeNormal(Pts[I + 1].Position - Pts[I].Position);
			if (W.Raycast(Pts[I].Position + Dir * 0.03, Pts[I + 1].Position - Dir * 0.03, H)) { bThrough = true; }
		}
	});
	const int Events = S.GetWrapEvents() + S.GetUnwrapEvents();
	char B[256];
	std::snprintf(B, sizeof B, "wraps %d unwraps %d (events %d, max points %d), wrapped-left %d unwrapped-right %d, rope-through-rock %d",
		S.GetWrapEvents(), S.GetUnwrapEvents(), Events, MaxPts, bWrappedLeft, bUnwrappedRight, bThrough);
	Report("e wrap / unwrap box edge", bWrappedLeft && bUnwrappedRight && Events <= 10 && MaxPts <= 3 && !bThrough, B);
}

CatchEvent Fall(double Rope, double FallFactor, double Lock)
{
	RopeParams P;
	P.LockForce = Lock;
	RopeSolver S(P);
	Recorder R;
	S.SetListener(&R);
	S.ClipIn(Vec3(0, 0, TopZ), Rope);
	S.SetClimberState(Vec3(0.01, 0, TopZ - Rope + FallFactor * Rope), Vec3());
	Run(S, 4.0, 1.0 / 60.0);
	return R.Catches.empty() ? CatchEvent() : R.Catches.front();
}

void TestFalls()
{
	const CatchEvent F1 = Fall(1.5, 1.0, 1e9);
	const CatchEvent F03 = Fall(1.5, 0.3, 1e9);
	const CatchEvent F1Dev = Fall(1.5, 1.0, 3000.0);
	char B[384];
	std::snprintf(B, sizeof B, "no-slip FF%.2f peak %.2f kN | FF%.2f peak %.2f kN | FF1 onto locked descender (slips) %.2f kN",
		F1.FallFactor, F1.PeakForce / 1000, F03.FallFactor, F03.PeakForce / 1000, F1Dev.PeakForce / 1000);
	const bool bOk = std::fabs(F1.FallFactor - 1.0) < 0.1 && F1.PeakForce > 4000 && F1.PeakForce < 12000 &&
		F03.PeakForce > 0 && F03.PeakForce < F1.PeakForce && F1Dev.PeakForce < F1.PeakForce;
	Report("f falls / catches", bOk, B);
}

void TestAbrasion()
{
	BoxWorld W;
	W.Boxes.push_back({Vec3(-10.0, -5.0, 0.0), Vec3(0.0, 5.0, TopZ)}); // tower top, lip at x = 0
	RopeSolver S;
	S.SetCollision(&W);
	Recorder R;
	S.SetListener(&R);
	S.ClipIn(Vec3(-2.0, 0, TopZ + 0.1), 7.0);
	S.SetClimberState(Vec3(2.5, 0, TopZ + 0.1), Vec3()); // starts level with the anchor, swings onto the lip
	auto Wall = [&](double) {
		const Vec3 X = S.GetPosition();
		if (X.X < 0.3)
		{
			const Vec3 V = S.GetVelocity();
			S.SetClimberState(Vec3(0.3, X.Y, X.Z), Vec3((std::max)(0.0, V.X), V.Y, V.Z));
			S.ApplyContact(Vec3(1, 0, 0), 0.6);
		}
	};
	Run(S, 30.0, 1.0 / 60.0, Wall);
	const double D0 = S.GetTotalDamage();
	Run(S, 10.0, 1.0 / 60.0, [&](double T) { S.SetExternalForce(Vec3(0, 0, 400.0 * std::sin(TwoPi * 0.5 * T))); Wall(T); });
	S.SetExternalForce(Vec3());
	Run(S, 10.0, 1.0 / 60.0, Wall);
	const double D1 = S.GetTotalDamage();
	Run(S, 10.0, 1.0 / 60.0, Wall);
	const double D2 = S.GetTotalDamage();
	const double Bounce = D1 - D0;
	const double Still = D2 - D1;

	RopeSolver Free;
	Hang(Free, 7.0, 10.0);
	Run(Free, 10.0, 1.0 / 60.0, [&](double T) { Free.SetExternalForce(Vec3(0, 0, 400.0 * std::sin(TwoPi * 0.5 * T))); });
	char B[320];
	std::snprintf(B, sizeof B, "contacts %d, damage after settle %.5f, +%.5f while bouncing 10 s, +%.6f hanging still 10 s, free rope %.6f, anchor load %.0f N vs climber %.0f N",
		S.GetContactCount(), D0, Bounce, Still, Free.GetTotalDamage(), S.GetAnchorLoad(), S.GetTension());
	const bool bOk = S.GetContactCount() >= 1 && Bounce > 0.001 && Still < 0.1 * Bounce && Free.GetTotalDamage() == 0.0 &&
		S.GetAnchorLoad() < S.GetTension();
	Report("g edge abrasion", bOk, B);
}

void TestStability()
{
	const double Dts[4] = {1.0 / 20.0, 1.0 / 30.0, 1.0 / 60.0, 1.0 / 144.0};
	double Z[4], L[4];
	bool bFinite = true;
	for (int I = 0; I < 4; ++I)
	{
		RopeSolver S;
		S.ClipIn(Vec3(0, 0, TopZ), 2.0);
		S.SetClimberState(Vec3(0, 0, TopZ - 2.0), Vec3());
		Run(S, 30.0, Dts[I], [&](double T) {
			S.SetFeed(0.85 + 0.1 * std::sin(0.5 * T));
			S.SetExternalForce(Vec3(60.0 * std::sin(1.0 * T), 0, 0)); // player pumping
		});
		Z[I] = S.GetPosition().Z;
		L[I] = S.GetPaidOutLength();
		bFinite = bFinite && Finite(S.GetPosition()) && Finite(S.GetVelocity());
	}
	double Worst = 0.0;
	for (int I = 0; I < 3; ++I) { Worst = (std::max)(Worst, std::fabs(Z[I] - Z[3])); }
	const double Descent = TopZ - 2.0 - Z[3];
	char B[256];
	std::snprintf(B, sizeof B, "end z @1/20,1/30,1/60,1/144 = %.3f %.3f %.3f %.3f (descent %.1f m, worst diff %.3f m), paid out %.2f..%.2f",
		Z[0], Z[1], Z[2], Z[3], Descent, Worst, L[0], L[3]);
	Report("h frame-rate stability", bFinite && Descent > 5.0 && Worst < (std::max)(0.3, 0.01 * Descent), B);
}

void TestRebelayDeviation()
{
	RopeSolver S;
	Hang(S, TopZ - RebelayZ + 2.0, 20.0);
	const double T0 = S.GetTension();
	S.AddRebelay(Vec3(0.8, 0, RebelayZ));
	S.Step(1.0 / 240.0);
	const double T1 = S.GetTension();
	const double Paid = S.GetPaidOutLength();
	Run(S, 10.0, 1.0 / 60.0);
	S.PassDeviation(Vec3(-1.5, 0, DeviationZ + 1.0));
	S.SetFeed(0.9);
	Run(S, 3.0, 1.0 / 60.0);
	S.SetFeed(0.0);
	Run(S, 10.0, 1.0 / 60.0);
	char B[256];
	std::snprintf(B, sizeof B, "tension before/after rebelay %.0f/%.0f N, paid out from rebelay %.2f m, deviation: climber %.0f N, anchor %.0f N, z %.2f",
		T0, T1, Paid, S.GetTension(), S.GetAnchorLoad(), S.GetPosition().Z);
	const bool bOk = std::fabs(T1 - T0) < 0.1 * T0 && S.GetContactCount() == 1 && S.GetAnchorLoad() < S.GetTension() && Finite(S.GetPosition());
	Report("x rebelay + deviation (extra)", bOk, B);

	std::vector<Vec3> Pts;
	S.GetRopePoints(Pts, 8);
	RopeSolver Slack;
	Slack.ClipIn(Vec3(0, 0, TopZ), 6.0);
	Slack.SetClimberState(Vec3(3.0, 0, TopZ - 1.0), Vec3());
	std::vector<Vec3> SPts;
	Slack.GetRopePoints(SPts, 8);
	const double MidSag = (TopZ - 0.5) - SPts[4].Z;
	std::snprintf(B, sizeof B, "%zu taut points, slack span mid sag %.2f m below chord", Pts.size(), MidSag);
	Report("x GetRopePoints sag (extra)", Pts.size() == 17 && SPts.size() == 9 && MidSag > 0.5, B);
}
// The rope has an end: rappelling down to it, the stopper knot jams in the descender and holds; with no knot the end
// runs out of the descender and lets go. Rebelay knots and loops use rope up.
void TestRopeEnd()
{
	char B[320];
	RopeSolver K;
	RopeParams P = K.GetParams();
	P.RopeLength = 12.0;
	K.SetParams(P);
	Recorder RK;
	K.SetListener(&RK);
	Hang(K, 5.0, 5.0);
	const double Left0 = K.GetRopeLeft();
	K.SetFeed(1.0);
	Run(K, 20.0, 1.0 / 60.0);
	const double KnotPaid = K.GetPaidOutLength();
	const bool bKnot = K.IsClippedIn() && K.IsAtRopeEnd() && RK.Ends.size() == 1 && RK.Ends[0]
		&& std::fabs(KnotPaid - (12.0 - P.StopperKnotLength)) < 0.01 && std::fabs(K.GetVelocity().Z) < 0.05 && Finite(K.GetPosition());
	K.SetFeed(0.0);   // brake locked, then one stroke up off the knot
	K.AscendStep(0.3);
	Run(K, 2.0, 1.0 / 60.0);
	const bool bOffKnot = !K.IsAtRopeEnd() && K.GetRopeLeft() > 0.05;
	std::snprintf(B, sizeof B, "12 m rope: left %.2f m at 5 m, stops at %.2f m paid out (end events %zu), climbs off the knot: %s",
		Left0, KnotPaid, RK.Ends.size(), bOffKnot ? "yes" : "no");
	Report("y stopper knot holds at the rope's end", bKnot && bOffKnot && std::fabs(Left0 - (12.0 - 5.0 - P.StopperKnotLength)) < 0.01, B);

	RopeSolver N;
	P.bStopperKnot = false;
	N.SetParams(P);
	Recorder RN;
	N.SetListener(&RN);
	Hang(N, 5.0, 5.0);
	N.SetFeed(1.0);
	double Seconds = 0.0;
	Run(N, 20.0, 1.0 / 60.0, [&](double T) { if (N.IsClippedIn()) { Seconds = T; } });
	std::snprintf(B, sizeof B, "no knot: off the rope after %.1f s, falling at %.2f m/s, end events %zu", Seconds, -N.GetVelocity().Z, RN.Ends.size());
	Report("y no stopper knot: the end runs out", !N.IsClippedIn() && RN.Ends.size() == 1 && !RN.Ends[0] && N.GetVelocity().Z < -0.3, B);

	RopeSolver R;
	P.bStopperKnot = true;
	P.RopeLength = 40.0;
	R.SetParams(P);
	Hang(R, TopZ - RebelayZ + 2.0, 20.0);
	const double Before = R.GetRopeLeft();
	R.AddRebelay(Vec3(0.8, 0, RebelayZ));
	const double Used = Before - R.GetRopeLeft();
	const double Expected = P.RebelayLoopSlack + P.KnotLength + R.GetPaidOutLength();
	std::snprintf(B, sizeof B, "rebelay uses %.2f m (loop %.1f + knot %.1f + %.2f m on to the climber)", Used, P.RebelayLoopSlack, P.KnotLength, R.GetPaidOutLength());
	Report("y rebelay knots use rope", std::fabs(Used - Expected) < 0.01, B);

	RopeSolver E;
	Hang(E, 5.0, 2.0);
	Report("y default rope has no end", E.GetRopeLeft() > 1e6 && !E.IsAtRopeEnd(), "RopeLength 0");
}

// Climbing back up to the lip after rappelling over it: the ascender stalls under the edge, then PassLipUp puts the
// climber on the top, still on the rope, with the edge gone from the rope and nothing new wrapping.
// Under a 1 m slab hanging free (a deck that overhangs the tower): the rope bends round the slab's top and bottom
// edges. Getting over it takes both edges off the rope and leaves the climber standing on the deck.
// Standing on a deck above the anchor with the ascenders on: strokes take nothing in (the rope runs down from you).
// Standing at the top on the descender: holding the brake off feeds rope by hand (the rope is too slack to slide),
// so you can walk to the edge; let go and it stops. Hanging, the hand feed adds nothing on top of the normal slide.
void TestHandFeed()
{
	RopeSolver S;
	S.SetClimberState(Vec3(0.0, 0.3, TopZ + 0.95), Vec3());
	S.ClipIn(Vec3(0.0, 0.0, TopZ + 0.14), 1.0);
	auto Stand = [&]() {
		const Vec3 X = S.GetPosition();
		S.SetClimberState(Vec3(X.X, X.Y, TopZ + 0.95), Vec3());
		S.ApplyContact(Vec3(0, 0, 1), 0.6);
	};
	const double Rest0 = S.GetPaidOutLength();
	Run(S, 2.0, 1.0 / 60.0, [&](double) { Stand(); S.SetFeed(1.0); });
	const double Rest1 = S.GetPaidOutLength();
	Run(S, 2.0, 1.0 / 60.0, [&](double) { Stand(); S.SetFeed(0.0); });
	const double Rest2 = S.GetPaidOutLength();
	char B[160];
	std::snprintf(B, sizeof B, "rest length %.2f -> %.2f m after 2 s feeding, %.2f m 2 s after letting go", Rest0, Rest1, Rest2);
	const double Straight = Length(S.GetPosition() - Vec3(0.0, 0.0, TopZ + 0.14));
	Report("y hand feed at the top: feeds up to 0.4 m of slack with the brake off, none with it on",
		Rest1 > Rest0 && std::fabs(Rest1 - (Straight + 0.4)) < 0.05 && std::fabs(Rest2 - Rest1) < 1e-9, B);
}

// Landing 57 m down on the descender: the stretched rope keeps its pull (the device holds it) until he, on his feet, draws slack through.
void TestLandingSlack()
{
	double Pull[2] = {0.0, 0.0};
	double Later = 0.0;
	for (int Feet = 0; Feet < 2; ++Feet)
	{
		RopeSolver S;
		S.SetClimberState(Vec3(0.0, 0.0, -56.0), Vec3());
		S.ClipIn(Vec3(0.0, 0.0, 0.0), 55.6);
		Run(S, 3.0, 1.0 / 60.0, [&](double) { S.SetFeed(0.85); });       // down until the ground is under him
		const double Ground = S.GetPosition().Z;
		const auto Stand = [&]() {
			const Vec3 X = S.GetPosition();
			S.SetStanding(Feet == 1);
			S.SetClimberState(Vec3(X.X, X.Y, (std::max)(X.Z, Ground)), Vec3());
			S.ApplyContact(Vec3(0, 0, 1), 0.6);
		};
		Run(S, 3.0, 1.0 / 60.0, [&](double) { Stand(); S.SetFeed(0.85); });
		Pull[Feet] = S.GetTension();
		if (Feet == 1)
		{
			Run(S, 1.0, 1.0 / 60.0, [&](double) { Stand(); S.SetFeed(0.0); });
			Later = S.GetTension();
		}
	}
	char B[160];
	std::snprintf(B, sizeof B, "pull after 3 s with the brake off: %.0f N if nobody tells it that he stands, %.0f N when he does, %.0f N a second later", Pull[0], Pull[1], Later);
	Report("y on the ground after a long way down: the rope goes slack, so it can come off", Pull[0] > 300.0 && Pull[1] < 20.0 && Later < 20.0, B);
}

// Walking away from the anchor at the top with the brake off: the rope runs out as easily when he is known to stand as it did before.
void TestWalkOutStanding()
{
	double Peak[2] = {0.0, 0.0};
	for (int Told = 0; Told < 2; ++Told)
	{
		RopeSolver S;
		S.SetClimberState(Vec3(0.0, 0.3, TopZ + 0.95), Vec3());
		S.ClipIn(Vec3(0.0, 0.0, TopZ + 0.14), 1.0);
		double Y = 0.3;
		Run(S, 4.0, 1.0 / 60.0, [&](double) {
			Y += 1.3 / 60.0;
			S.SetStanding(Told == 1);
			S.SetClimberState(Vec3(0.0, Y, TopZ + 0.95), Vec3(0.0, 1.3, 0.0));
			S.ApplyContact(Vec3(0, 0, 1), 0.6);
			S.SetFeed(1.0);
			Peak[Told] = (std::max)(Peak[Told], S.GetTension());
		});
	}
	char B[128];
	std::snprintf(B, sizeof B, "peak pull at 1.3 m/s: %.0f N before, %.0f N now", Peak[0], Peak[1]);
	Report("y walking out at the top with the brake off: the rope does not hold him back", Peak[1] < Peak[0] * 1.05, B);
}

void TestNoClimbAboveAnchor()
{
	RopeSolver S;
	S.SetClimberState(Vec3(0.0, 0.3, TopZ + 0.95), Vec3());
	S.ClipIn(Vec3(0.0, 0.0, TopZ + 0.14), 1.2);
	int Taken = 0;
	double Peak = 0.0;
	Run(S, 6.0, 1.0 / 60.0, [&](double T) {
		const Vec3 X = S.GetPosition();
		S.SetClimberState(Vec3(X.X, X.Y, TopZ + 0.95), Vec3());   // standing on the deck
		S.ApplyContact(Vec3(0, 0, 1), 0.6);
		if (std::fmod(T, 0.5) < 1.0 / 60.0 && S.AscendStep(0.3)) { ++Taken; }
		Peak = (std::max)(Peak, S.GetTension());
	});
	char B[128];
	std::snprintf(B, sizeof B, "%d strokes taken, peak tension %.0f N", Taken, Peak);
	Report("y no climbing with the anchor below you (standing on the deck)", Taken == 0 && Peak < 300.0, B);
}

void TestLipCrossingSlab()
{
	BoxWorld W;
	W.Boxes.push_back({Vec3(-6.0, -5.0, TopZ - 1.0), Vec3(0.0, 5.0, TopZ)});
	RopeSolver S;
	S.SetCollision(&W);
	S.SetClimberState(Vec3(0.3, 0, TopZ + 0.3), Vec3());
	S.ClipIn(Vec3(-0.4, 0, TopZ + 0.05), 1.0);
	auto Body = [&]() {
		const Vec3 X = S.GetPosition();
		const Vec3 V = S.GetVelocity();
		if (X.X < 0.0 && X.Z < TopZ + 0.95 && X.Z > TopZ - 0.2)
		{
			S.SetClimberState(Vec3(X.X, X.Y, TopZ + 0.95), Vec3(V.X, V.Y, (std::max)(0.0, V.Z)));
			S.ApplyContact(Vec3(0, 0, 1), 0.6);
		}
		else if (X.X < 0.3 && X.Z <= TopZ - 0.2 && X.Z > TopZ - 1.3)   // against the slab's outer face
		{
			S.SetClimberState(Vec3(0.3, X.Y, X.Z), Vec3((std::max)(0.0, V.X), V.Y, V.Z));
			S.ApplyContact(Vec3(1, 0, 0), 0.6);
		}
	};
	Run(S, 14.0, 1.0 / 60.0, [&](double T) { Body(); S.SetFeed(T > 1.0 && T < 5.0 ? 0.88 : 0.0); });
	const double Low = S.GetPosition().Z;
	const int Edges = S.GetContactCount();
	Run(S, 40.0, 1.0 / 60.0, [&](double T) { Body(); if (std::fmod(T, 0.5) < 1.0 / 60.0) { S.AscendStep(0.3); } });
	const double Stall = S.GetPosition().Z;
	bool bLedge = false;
	const bool bPassed = S.PassLipUp(0.6, 0.95, bLedge);
	const int EdgesAfter = S.GetContactCount();
	const int WrapsBefore = S.GetWrapEvents();
	bool bFinite = true;
	double MinZ = 1e9;
	Run(S, 5.0, 1.0 / 60.0, [&](double) { Body(); bFinite = bFinite && Finite(S.GetPosition()); MinZ = (std::min)(MinZ, S.GetPosition().Z); });
	const Vec3 X = S.GetPosition();
	char B[256];
	std::snprintf(B, sizeof B, "down to z %.2f with %d edges, stalled at z %.2f (slab %.2f-%.2f), over: z %.2f x %.2f (lowest %.2f), edges left %d, new wraps %d",
		Low, Edges, Stall, TopZ - 1.0, TopZ, X.Z, X.X, MinZ, EdgesAfter, S.GetWrapEvents() - WrapsBefore);
	const bool bOk = Low < TopZ - 2.0 && Edges >= 2 && Stall > TopZ - 2.0 && bPassed && bLedge && EdgesAfter == 0 &&
		MinZ > TopZ && X.X < 0.0 && S.GetWrapEvents() == WrapsBefore && bFinite && S.IsClippedIn();
	Report("y lip crossing under a slab: both edges come off the rope, climber stands on the deck", bOk, B);
}

void TestLipCrossing()
{
	BoxWorld W;
	W.Boxes.push_back({Vec3(-10.0, -5.0, 0.0), Vec3(0.0, 5.0, TopZ)});
	RopeSolver S;
	S.SetCollision(&W);
	S.SetClimberState(Vec3(0.3, 0, TopZ + 0.3), Vec3());   // just past the edge, about to go over
	S.ClipIn(Vec3(-2.0, 0, TopZ + 0.1), 2.6);
	auto Wall = [&](double) {
		Vec3 X = S.GetPosition();
		const Vec3 V = S.GetVelocity();
		if (X.X < 0.0 && X.Z < TopZ + 0.95 && X.Z > TopZ - 0.2)   // standing on the top
		{
			S.SetClimberState(Vec3(X.X, X.Y, TopZ + 0.95), Vec3(V.X, V.Y, (std::max)(0.0, V.Z)));
			S.ApplyContact(Vec3(0, 0, 1), 0.6);
		}
		X = S.GetPosition();
		if (X.X < 0.3 && X.Z < TopZ - 0.2)                         // feet on the face below the lip
		{
			const Vec3 V2 = S.GetVelocity();
			S.SetClimberState(Vec3(0.3, X.Y, X.Z), Vec3((std::max)(0.0, V2.X), V2.Y, V2.Z));
			S.ApplyContact(Vec3(1, 0, 0), 0.6);
		}
	};
	Run(S, 14.0, 1.0 / 60.0, [&](double T) { Wall(T); S.SetFeed(T > 1.0 && T < 5.0 ? 0.88 : 0.0); });
	const double Low = S.GetPosition().Z;
	int Strokes = 0;
	Run(S, 40.0, 1.0 / 60.0, [&](double T) { Wall(20.0); if (std::fmod(T, 0.5) < 1.0 / 60.0 && S.AscendStep(0.3)) { ++Strokes; } });
	const double Stall = S.GetPosition().Z;
	const int EdgesBefore = S.GetContactCount();
	bool bLedge = false;
	const bool bPassed = S.PassLipUp(0.6, 0.95, bLedge) && bLedge;
	const int EdgesAfter = S.GetContactCount();
	const int WrapsBefore = S.GetWrapEvents();
	bool bFinite = true;
	Run(S, 5.0, 1.0 / 60.0, [&](double) { Wall(20.0); bFinite = bFinite && Finite(S.GetPosition()); });
	const Vec3 X = S.GetPosition();
	char B[256];
	std::snprintf(B, sizeof B, "down to z %.2f, %d strokes up to z %.2f (edge at %.2f), over: z %.2f x %.2f, edges %d -> %d, new wraps %d",
		Low, Strokes, Stall, TopZ, X.Z, X.X, EdgesBefore, EdgesAfter, S.GetWrapEvents() - WrapsBefore);
	const bool bOk = Low < TopZ - 2.0 && Stall > TopZ - 1.0 && bPassed && EdgesBefore >= 1 && EdgesAfter == EdgesBefore - 1 &&
		X.Z > TopZ && X.X < 0.0 && S.GetWrapEvents() == WrapsBefore && bFinite && S.IsClippedIn();
	Report("y lip crossing on the way up: stall under the edge, then over it onto the top, still clipped", bOk, B);
}

// Over a lip where the anchor is close behind the edge and lower than the harness (bolts in a walkway half a metre
// back, as on the Graybridge bridge): standing there, the weight is on the feet, not the rope, so the climber can
// unclip. The engine's teleport doesn't always leave the body where the solver put it (it moves it out of a bolt or
// a kerb), so UTDRopeComponent::PassLipUp re-measures the rope from where the body ends up (SlackenFromHere). Run
// both ways: with the body left 45 cm further from the anchor, the rope without that call holds him down on the deck.
void TestLipCloseAnchor()
{
	const double DeckZ = 30.18;
	BoxWorld W;
	W.Boxes.push_back({Vec3(-10.0, -5.0, 0.0), Vec3(0.0, 5.0, DeckZ)});
	bool bPassed = true;
	double Hanging = 0.0;
	const auto Standing = [&](bool bSlacken) {
		RopeSolver S;
		S.SetCollision(&W);
		S.SetClimberState(Vec3(0.35, 0, DeckZ - 1.6), Vec3());
		S.ClipIn(Vec3(-0.5, 0, DeckZ + 0.18), 2.1);
		const auto Floor = [&]() {
			const Vec3 X = S.GetPosition();
			const Vec3 V = S.GetVelocity();
			if (X.X < 0.0 && X.Z < DeckZ + 0.95 && X.Z > DeckZ - 0.2)    // standing on the deck
			{
				S.SetClimberState(Vec3(X.X, X.Y, DeckZ + 0.95), Vec3(V.X, V.Y, (std::max)(0.0, V.Z)));
				S.ApplyContact(Vec3(0, 0, 1), 0.6);
			}
			const Vec3 Y = S.GetPosition();
			if (Y.X < 0.35 && Y.Z < DeckZ - 0.2)                           // hanging against the deck's edge
			{
				const Vec3 V2 = S.GetVelocity();
				S.SetClimberState(Vec3(0.35, Y.Y, Y.Z), Vec3((std::max)(0.0, V2.X), V2.Y, V2.Z));
				S.ApplyContact(Vec3(1, 0, 0), 0.6);
			}
		};
		Run(S, 4.0, 1.0 / 60.0, [&](double) { Floor(); });
		Hanging = S.GetTension();
		bool bLedge = false;
		bPassed = bPassed && S.PassLipUp(0.6, 0.97, bLedge) && bLedge;
		const Vec3 Left = S.GetPosition() + Vec3(-0.45, 0.0, 0.0);
		S.SetClimberState(Left, Vec3());
		if (bSlacken)
		{
			S.SlackenFromHere(RopeSolver::LedgeSlackM);
		}
		double MaxTension = 0.0;
		// held where the teleport left him (the engine's floor and capsule do that), so the rope can't pull him back
		Run(S, 2.0, 1.0 / 60.0, [&](double T) { S.SetClimberState(Left, Vec3()); if (T > 0.2) { MaxTension = (std::max)(MaxTension, S.GetTension()); } });
		bPassed = bPassed && S.IsClippedIn();
		return MaxTension;
	};
	const double With = Standing(true);
	const double Without = Standing(false);
	const double BodyWeight = 85.0 * 9.81;
	char B[220];
	std::snprintf(B, sizeof B, "hanging %.0f N, over the lip: %s; standing 45 cm on: %.0f N re-measured, %.0f N if not (unclip below %.0f N)",
		Hanging, bPassed ? "yes" : "no", With, Without, 0.15 * BodyWeight);
	Report("y lip with the anchor just behind the edge: standing on the deck the rope is slack, once re-measured from there",
		bPassed && Hanging > 0.5 * BodyWeight && With < 0.15 * BodyWeight && Without > BodyWeight, B);
}

// Air: a long slack fall reaches a skydiver's terminal velocity; a hanging swing dies down in tens of seconds.
void TestAir()
{
	RopeSolver Fall;
	Fall.ClipIn(Vec3(0, 0, 2000.0), 1500.0);
	Fall.SetClimberState(Vec3(0, 0, 1999.0), Vec3());
	Fall.SetFeed(0.0);
	Run(Fall, 25.0, 1.0 / 60.0);
	const RopeParams& P = Fall.GetParams();
	const double Terminal = std::sqrt(2.0 * P.MassKg * P.Gravity / (P.AirDensity * P.DragArea));
	const double V = Length(Fall.GetVelocity());

	RopeSolver Swing;
	Hang(Swing, 10.0, 30.0);
	Swing.SetClimberState(Swing.GetPosition(), Vec3(1.0, 0, 0));
	double Early = 0.0, Late = 0.0;
	const double X0 = Swing.GetPosition().X;
	Run(Swing, 40.0, 1.0 / 60.0, [&](double T) {
		const double A = std::fabs(Swing.GetPosition().X - X0);
		if (T < 7.0) { Early = (std::max)(Early, A); }
		if (T > 33.0) { Late = (std::max)(Late, A); }
	});
	char B[256];
	std::snprintf(B, sizeof B, "fall after 25 s %.1f m/s (terminal %.1f), swing amplitude %.2f m -> %.2f m after 30 s", V, Terminal, Early, Late);
	Report("i air drag and swing losses", std::fabs(V - Terminal) < 0.05 * Terminal && Late < 0.2 * Early && Early > 0.5, B);
}

// S2-style: walk off the 50 m tower top over the lip, rappel 20 s with feet on the wall, lock.
void TestRappelOverLip()
{
	BoxWorld W;
	W.Boxes.push_back({Vec3(-10.0, -5.0, 0.0), Vec3(0.0, 5.0, TopZ)});
	RopeSolver S;
	S.SetCollision(&W);
	S.SetClimberState(Vec3(-1.0, 0, TopZ + 0.95), Vec3());
	S.ClipIn(Vec3(-2.0, 0, TopZ + 0.1), 4.0);
	int MaxPts = 0;
	bool bFinite = true;
	Run(S, 40.0, 1.0 / 60.0, [&](double T) {
		Vec3 X = S.GetPosition();
		const Vec3 V = S.GetVelocity();
		if (T < 2.0) // walking to the lip on the top surface
		{
			if (X.X < 0.0 && X.Z < TopZ + 0.95)
			{
				S.SetClimberState(Vec3(X.X, X.Y, TopZ + 0.95), Vec3(V.X, V.Y, (std::max)(0.0, V.Z)));
				S.ApplyContact(Vec3(0, 0, 1), 0.6);
			}
			S.SetExternalForce(Vec3(200.0, 0, 0));
		}
		else
		{
			S.SetExternalForce(Vec3());
		}
		X = S.GetPosition();
		if (X.X < 0.3 && X.Z < TopZ)
		{
			const Vec3 V2 = S.GetVelocity();
			S.SetClimberState(Vec3(0.3, X.Y, X.Z), Vec3((std::max)(0.0, V2.X), V2.Y, V2.Z));
			S.ApplyContact(Vec3(1, 0, 0), 0.6);
		}
		S.SetFeed(T > 8.0 && T < 28.0 ? 0.88 : 0.0);
		MaxPts = (std::max)(MaxPts, static_cast<int>(S.GetPoints().size()));
		bFinite = bFinite && Finite(S.GetPosition());
	});
	const Vec3 X = S.GetPosition();
	char B[256];
	std::snprintf(B, sizeof B, "z %.2f, wraps %d unwraps %d, max points %d, climber %.0f N, anchor %.0f N, damage %.3f",
		X.Z, S.GetWrapEvents(), S.GetUnwrapEvents(), MaxPts, S.GetTension(), S.GetAnchorLoad(), S.GetMaxContactDamage());
	const bool bOk = bFinite && X.Z < 25.0 && X.Z > 5.0 && S.GetWrapEvents() <= 4 && MaxPts <= 4 && S.GetContactCount() >= 1 &&
		S.GetAnchorLoad() < S.GetTension() && std::fabs(S.GetVelocity().Z) < 0.05;
	Report("x rappel over lip with feet on wall (extra)", bOk, B);
}
} // namespace

int main()
{
	TestStaticHang();
	TestBrake();
	TestAscend();
	TestPendulum();
	TestWrap();
	TestFalls();
	TestAbrasion();
	TestStability();
	TestRebelayDeviation();
	TestRappelOverLip();
	TestAir();
	TestRopeEnd();
	TestLipCrossing();
	TestLipCloseAnchor();
	TestLipCrossingSlab();
	TestNoClimbAboveAnchor();
	TestHandFeed();
	TestLandingSlack();
	TestWalkOutStanding();
	std::printf("SUMMARY: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
