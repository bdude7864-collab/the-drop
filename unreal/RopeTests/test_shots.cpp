// THE DROP - the camera of a cutscene: paths through keys, where it looks, the unsteady hand, fades, cuts, jolts.
#include "../Source/TheDrop/Scene/TDShots.h"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <initializer_list>
#include <limits>

using namespace TD::Scene;

namespace
{
int Passed = 0;
int Failed = 0;
constexpr double Pi = 3.14159265358979323846;
constexpr double NaN = std::numeric_limits<double>::quiet_NaN();
constexpr double Inf = std::numeric_limits<double>::infinity();

void Report(const char* Name, bool bOk, const char* Detail = "")
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

bool Near(double A, double B, double E = 1e-9) { return std::fabs(A - B) <= E; }
bool Same(const CameraPose& A, const CameraPose& B, double E = 1e-9)
{
	return Near(A.At.X, B.At.X, E) && Near(A.At.Y, B.At.Y, E) && Near(A.At.Z, B.At.Z, E) && Near(A.Yaw, B.Yaw, E) && Near(A.Pitch, B.Pitch, E)
		&& Near(A.Roll, B.Roll, E) && Near(A.Fov, B.Fov, E) && Near(A.Black, B.Black, E) && A.Shot == B.Shot;
}
bool Sound(const CameraPose& P)
{
	return std::isfinite(P.At.X) && std::isfinite(P.At.Y) && std::isfinite(P.At.Z) && std::isfinite(P.Yaw) && std::isfinite(P.Pitch) && std::isfinite(P.Roll)
		&& std::isfinite(P.Fov) && P.Fov >= 5.0 && P.Fov <= 150.0 && P.Black >= 0.0 && P.Black <= 1.0;
}

ShotKey Key(double T, Vec At, Vec Look, double Fov = 60.0, double Roll = 0.0)
{
	ShotKey K;
	K.Time = T;
	K.At = At;
	K.LookAt = Look;
	K.Fov = Fov;
	K.Roll = Roll;
	return K;
}
ShotSpec Spec(double Seconds, double Hand = 0.0, double In = 0.0, double Out = 0.0, uint32_t Seed = 1)
{
	ShotSpec S;
	S.Seconds = Seconds;
	S.Hand = Hand;
	S.FadeIn = In;
	S.FadeOut = Out;
	S.Seed = Seed;
	return S;
}
const ShotKey Still = Key(0.0, {0, 0, 0}, {100, 0, 0});

void Refusals()
{
	Shots S;
	ShotKey Bad[3] = {Still, Key(1, {1, 0, 0}, {100, 0, 0}), Key(1, {2, 0, 0}, {100, 0, 0})};
	bool bOk = !S.Add(Spec(2), nullptr, 1) && !S.Add(Spec(2), &Still, 0) && !S.Add(Spec(0.05), &Still, 1) && !S.Add(Spec(NaN), &Still, 1) && !S.Add(Spec(Inf), &Still, 1)
		&& !S.Add(Spec(2, NaN), &Still, 1) && !S.Add(Spec(2, 0, Inf), &Still, 1) && !S.Add(Spec(2), Bad, 3);
	ShotKey Early = Key(-0.1, {0, 0, 0}, {1, 0, 0});
	ShotKey Lost = Key(0, {0, NaN, 0}, {1, 0, 0});
	bOk = bOk && !S.Add(Spec(2), &Early, 1) && !S.Add(Spec(2), &Lost, 1) && S.Num() == 0 && S.GetSeconds() == 0.0;
	ShotKey Many[Shots::MaxKeys + 1];
	for (std::size_t I = 0; I <= Shots::MaxKeys; ++I) { Many[I] = Key(double(I), {double(I), 0, 0}, {100, 0, 0}); }
	bOk = bOk && !S.Add(Spec(2), Many, Shots::MaxKeys + 1) && S.Add(Spec(2), Many, Shots::MaxKeys);
	for (std::size_t I = 1; I < Shots::MaxShots; ++I) { bOk = bOk && S.Add(Spec(0.5), &Still, 1); }
	bOk = bOk && !S.Add(Spec(0.5), &Still, 1) && S.Num() == Shots::MaxShots && Near(S.GetSeconds(), 2 + 0.5 * (Shots::MaxShots - 1));
	Report("what cannot be used is refused", bOk);
}

void Paths()
{
	Shots S;
	const ShotKey Two[2] = {Key(1, {0, 0, 0}, {1000, 0, 0}, 40, 2), Key(3, {100, 200, 40}, {1000, 0, 0}, 80, 10)};
	bool bOk = S.Add(Spec(5), Two, 2);
	bOk = bOk && Near(S.At(0.2).At.X, 0) && Near(S.At(4.9).At.Y, 200) && Near(S.At(4.9).Fov, 80);
	const double U = 0.25, H = U * U * (3 - 2 * U);
	const CameraPose P = S.At(1.5);
	bOk = bOk && Near(P.At.X, 100 * H) && Near(P.At.Y, 200 * H) && Near(P.At.Z, 40 * H) && Near(P.Fov, 40 + 40 * H) && Near(P.Roll, 2 + 8 * H);
	Report("two keys: soft start and end, still before and after", bOk);

	Shots T;
	const ShotKey Three[3] = {Key(0, {0, 0, 0}, {1000, 0, 0}), Key(1, {10, 0, 0}, {1000, 0, 0}), Key(4, {100, 0, 0}, {1000, 0, 0})};
	bOk = T.Add(Spec(4), Three, 3);
	const double Slope = 100.0 / 4.0;
	const auto Hermite = [](double A, double B, double Sa, double Sb, double Span, double V) {
		const double V2 = V * V, V3 = V2 * V;
		return (2 * V3 - 3 * V2 + 1) * A + (V3 - 2 * V2 + V) * Span * Sa + (3 * V2 - 2 * V3) * B + (V3 - V2) * Span * Sb;
	};
	bOk = bOk && Near(T.At(1).At.X, 10) && Near(T.At(0.5).At.X, Hermite(0, 10, 0, Slope, 1, 0.5)) && Near(T.At(2.2).At.X, Hermite(10, 100, Slope, 0, 3, 0.4));
	Report("three keys with uneven times: the tangent of the middle one", bOk);
	const double E = 1e-6;
	const double L = (T.At(1).At.X - T.At(1 - E).At.X) / E, R = (T.At(1 + E).At.X - T.At(1).At.X) / E;
	Report("no jerk at a key", Near(L, Slope, 1e-3) && Near(R, Slope, 1e-3));

	Shots F;
	const ShotKey Wide[3] = {Key(0, {0, 0, 0}, {1, 0, 0}, 5), Key(1, {0, 0, 0}, {100, 0, 0}, 5), Key(1.2, {0, 0, 0}, {100, 0, 0}, 500)};
	bOk = F.Add(Spec(2), Wide, 3);
	for (double X = 0; X <= 2; X += 0.01) { bOk = bOk && F.At(X).Fov >= 5 && F.At(X).Fov <= 150; }
	Report("the lens keeps its limits, also where the curve swings out", bOk);
}

void Looking()
{
	Shots S;
	bool bOk = true;
	const Vec Ways[5] = {{100, 0, 0}, {0, 100, 0}, {-100, 0, 0}, {0, -100, 0}, {100, 0, 100}};
	const double Yaws[5] = {0, 90, -180, -90, 0};
	const double Pitches[5] = {0, 0, 0, 0, 45};
	for (int I = 0; I < 5; ++I)
	{
		const ShotKey K = Key(0, {5, 5, 5}, {5 + Ways[I].X, 5 + Ways[I].Y, 5 + Ways[I].Z});
		bOk = bOk && S.Add(Spec(1), &K, 1) && Near(S.At(I + 0.5).Yaw, Yaws[I], 1e-9) && Near(S.At(I + 0.5).Pitch, Pitches[I], 1e-9);
	}
	Report("yaw and pitch, and yaw is -180 and never 180", bOk);
	Shots T;
	const ShotKey Up[3] = {Key(0, {0, 0, 0}, {0, 50, 0}), Key(1, {0, 0, 0}, {0, 0, 50}), Key(2, {0, 0, 0}, {0, 0, 0.5})};
	bOk = T.Add(Spec(3), Up, 3);
	const CameraPose A = T.At(1), B = T.At(2.5);
	bOk = bOk && Near(A.Yaw, 90) && Near(A.Pitch, 90) && Near(B.Yaw, 90) && Near(B.Pitch, 90);
	Shots N;
	const ShotKey Nothing = Key(0, {3, 3, 3}, {3, 3, 3});
	bOk = bOk && N.Add(Spec(1), &Nothing, 1) && Near(N.At(0.5).Yaw, 0) && Near(N.At(0.5).Pitch, 0);
	Report("straight up, or nothing to look at: an earlier key says it", bOk);
}

void Hands()
{
	const ShotKey K = Key(0, {0, 0, 0}, {1000, 0, 0});
	const ShotKey Tele = Key(0, {0, 0, 0}, {1000, 0, 0}, 20);
	const ShotKey Fish = Key(0, {0, 0, 0}, {1000, 0, 0}, 120);
	Shots Full, Half, Long, Broad, Other, Zero, Legs;
	bool bOk = Full.Add(Spec(60, 1), &K, 1) && Half.Add(Spec(60, 0.5), &K, 1) && Long.Add(Spec(60, 1), &Tele, 1) && Broad.Add(Spec(60, 7), &Fish, 1)
		&& Other.Add(Spec(60, 1, 0, 0, 2), &K, 1) && Zero.Add(Spec(60, 1, 0, 0, 0), &K, 1) && Legs.Add(Spec(60, 0), &K, 1);
	double Most[6] = {}, Apart = 0, Quiet = 0;
	for (double T = 0; T < 60; T += 0.02)
	{
		const CameraPose A = Full.At(T), B = Half.At(T), C = Long.At(T), D = Broad.At(T), O = Other.At(T), Z = Zero.At(T), L = Legs.At(T);
		const double V[6] = {A.Yaw, A.Pitch, A.Roll, A.At.Y, A.At.Z, A.At.X};
		for (int I = 0; I < 6; ++I) { Most[I] = std::fmax(Most[I], std::fabs(V[I])); }
		bOk = bOk && Near(B.Yaw, A.Yaw / 2) && Near(B.At.Z, A.At.Z / 2) && Near(C.Yaw, A.Yaw / 3) && Near(C.Pitch, A.Pitch / 3) && Near(C.Roll, A.Roll / 3) && Near(C.At.Y, A.At.Y)
			&& Near(D.Yaw, A.Yaw) && Sound(Z);
		Apart = std::fmax(Apart, std::fabs(A.Yaw - O.Yaw));
		Quiet = std::fmax(Quiet, std::fabs(L.Yaw) + std::fabs(L.At.Z));
	}
	const double Limit[6] = {0.9, 0.7, 0.5, 1.5, 1.5, 0.6};
	bool bSize = true;
	for (int I = 0; I < 6; ++I) { bSize = bSize && Most[I] <= Limit[I] + 1e-9 && Most[I] > 0.55 * Limit[I]; }
	Report("the hand: straight with Hand, less with a long lens, the same with a wide one", bOk);
	Report("the hand stays inside its limits and uses them", bSize);
	Report("another seed is another hand, a tripod is still", Apart > 0.3 && Quiet == 0.0);
	// turned by 90 degrees the sideways movement goes along X, looking down the up movement goes ahead
	const ShotKey East = Key(0, {0, 0, 0}, {0, 1000, 0});
	Shots Side;
	bOk = Side.Add(Spec(60, 1), &East, 1);
	for (double T = 0; T < 5; T += 0.1)
	{
		const CameraPose A = Full.At(T), B = Side.At(T);
		bOk = bOk && Near(B.At.X, -A.At.Y, 1e-9) && Near(B.At.Y, A.At.X, 1e-9) && Near(B.At.Z, A.At.Z, 1e-9);
	}
	Report("sideways is meant along the picture", bOk);
}

void Fades()
{
	Shots S;
	bool bOk = S.Add(Spec(4, 0, 1, 2), &Still, 1) && S.Add(Spec(3, 0, 4, 2), &Still, 1);
	bOk = bOk && Near(S.At(0).Black, 1) && Near(S.At(0.25).Black, 0.75) && Near(S.At(1.5).Black, 0) && Near(S.At(3).Black, 0.5) && Near(S.At(3.999999).Black, 1, 1e-5);
	bOk = bOk && Near(S.At(4).Black, 1) && Near(S.At(5).Black, 0.5) && Near(S.At(6).Black, 0, 1e-9) && Near(S.At(6.5).Black, 0.5) && Near(S.At(7).Black, 1);
	Report("fades, and two that are too long for their shot", bOk);
}

void Playing()
{
	const ShotKey A = Key(0, {1, 0, 0}, {100, 0, 0}), B = Key(0, {2, 0, 0}, {100, 0, 0}), C = Key(0, {3, 0, 0}, {100, 0, 0});
	Shots S;
	S.Play();
	bool bOk = !S.IsPlaying() && S.Get().Shot == -1;
	bOk = bOk && S.Add(Spec(1), &A, 1) && S.Add(Spec(1), &B, 1) && S.Add(Spec(1), &C, 1);
	S.Play();
	bOk = bOk && S.IsPlaying() && S.Get().Shot == 0 && S.Get().bCut && Near(S.Get().At.X, 1);
	S.Tick(0);
	S.Tick(NaN);
	S.Tick(-1);
	S.Tick(Inf);
	bOk = bOk && S.Get().bCut;
	S.Tick(0.5);
	bOk = bOk && !S.Get().bCut && S.Get().Shot == 0;
	S.Tick(0.5);
	bOk = bOk && S.Get().bCut && S.Get().Shot == 1 && Near(S.Get().At.X, 2);
	S.Tick(1.25);
	bOk = bOk && S.Get().bCut && S.Get().Shot == 2 && S.IsPlaying();
	S.Tick(5);
	bOk = bOk && !S.IsPlaying() && S.Get().Shot == 2 && !S.Get().bCut && Near(S.Get().At.X, 3);
	Report("play, cuts, the border belongs to the later shot, the end stays", bOk);
	S.Play(0.5);
	S.Tick(2.0);
	bOk = S.Get().Shot == 2 && S.Get().bCut;
	S.Play(99);
	bOk = bOk && !S.IsPlaying() && S.Get().Shot == 2;
	S.Play(-3);
	bOk = bOk && S.IsPlaying() && S.Get().Shot == 0;
	S.Stop();
	bOk = bOk && !S.IsPlaying() && S.Get().Shot == 0 && !S.Get().bCut;
	S.Clear();
	bOk = bOk && S.Num() == 0 && S.GetSeconds() == 0 && S.Get().Shot == -1 && Same(S.Get(), CameraPose());
	Report("one tick over a whole shot, play from anywhere, stop and clear", bOk);
}

void Agreeing()
{
	Shots S;
	const ShotKey K[3] = {Key(0, {0, 0, 0}, {500, 100, 0}, 30), Key(1, {50, 20, 10}, {500, 0, 50}, 45, 3), Key(2.5, {90, -20, 15}, {400, 0, 90}, 25)};
	bool bOk = S.Add(Spec(2, 0.7, 0.3, 0.3, 9), K, 3) && S.Add(Spec(1.5, 0.2, 0, 0.5, 4), K, 2);
	for (const double Dt : {1.0 / 24, 1.0 / 60, 1.0 / 144})
	{
		S.Play();
		double T = 0;
		while (S.IsPlaying())
		{
			S.Tick(Dt);
			T += Dt;
			bOk = bOk && Same(S.Get(), S.At(T), 1e-6) && !S.At(T).bCut;
		}
	}
	bOk = bOk && Same(S.At(NaN), S.At(0)) && Same(S.At(-5), S.At(0)) && Same(S.At(1e9), S.At(S.GetSeconds())) && Same(Shots().At(1), CameraPose());
	Report("At and Tick show the same, whatever the frame rate", bOk);
}

void Jolting()
{
	Shots S;
	bool bOk = S.Add(Spec(3), &Still, 1) && S.Add(Spec(3), &Still, 1);
	S.Play();
	S.Tick(1);
	S.Jolt(2.0, 1.5);      // counts as 1
	double U = 0;
	double Most = 0;
	for (int I = 0; I < 200; ++I)
	{
		S.Tick(0.01);
		U += 0.01;
		const double Size = U < 1.5 ? (1 - U / 1.5) * (1 - U / 1.5) : 0;
		bOk = bOk && Near(S.Get().Pitch, Size * 2.4 * std::sin(2 * Pi * 9 * U), 1e-6) && Near(S.Get().Yaw, Size * 1.6 * std::sin(2 * Pi * 7 * U + 0.9), 1e-6)
			&& Near(S.Get().Roll, Size * 1.2 * std::sin(2 * Pi * 5 * U + 2.1), 1e-6);
		Most = std::fmax(Most, std::fabs(S.Get().Pitch));
	}
	Report("a jolt: its size, its waves, its end, across a cut", bOk && Most > 1.8);
	S.Play();
	const double Strengths[5] = {0.8, 0.2, 0.6, 0.4, 1.0};
	for (const double Strength : Strengths) { S.Jolt(Strength, 2.0); }
	S.Tick(0.03);
	const double K = (1 - 0.015) * (1 - 0.015) * 2.4 * std::sin(2 * Pi * 9 * 0.03);
	Report("four at once add up, a fifth takes the smallest one's place", Near(S.Get().Pitch, (0.8 + 0.6 + 0.4 + 1.0) * K, 1e-6));
	S.Play();
	S.Jolt(NaN, 1);
	S.Jolt(1, 0);
	S.Jolt(-1, 1);
	S.Jolt(1, Inf);
	S.Tick(0.03);
	bOk = Near(S.Get().Pitch, 0);
	S.Jolt(1, 2);
	S.Play();
	S.Tick(0.03);
	Report("bad jolts do nothing, Play ends the old ones", bOk && Near(S.Get().Pitch, 0));
}

void Storm()
{
	uint32_t R = 12345;
	const auto Rand = [&R]() { R ^= R << 13; R ^= R >> 17; R ^= R << 5; return R; };
	const double Odd[12] = {0, 1, -1, 0.05, 1e-9, 1e9, -1e9, NaN, Inf, -Inf, 3.7, 0.016};
	const auto Any = [&]() { return Rand() % 4 == 0 ? Odd[Rand() % 12] : (double(Rand() % 20000) - 10000) / 100.0; };
	Shots S, Twin;
	bool bOk = true;
	for (int I = 0; I < 60000 && bOk; ++I)
	{
		switch (Rand() % 9)
		{
		case 0:
		{
			ShotKey K[4];
			double T = 0;
			for (ShotKey& Q : K) { Q = Key(T, {Any(), Any(), Any()}, {Any(), Any(), Any()}, Any(), Any()); T += 0.01 + (Rand() % 100) / 50.0; }
			const ShotSpec P = Spec(Any(), Any(), Any(), Any(), Rand() % 3 == 0 ? 0 : Rand());
			const std::size_t N = Rand() % 6;
			if (N <= 4) { bOk = S.Add(P, K, N) == Twin.Add(P, K, N); }
			break;
		}
		case 1: { const double T = Any(); S.Play(T); Twin.Play(T); break; }
		case 2: S.Stop(); Twin.Stop(); break;
		case 3: if (Rand() % 6 == 0) { S.Clear(); Twin.Clear(); } break;
		case 4: { const double A = Any(), B = Any(); S.Jolt(A, B); Twin.Jolt(A, B); break; }
		case 5: bOk = Sound(S.At(Any())); break;
		default: { const double Dt = Any() / 40; S.Tick(Dt); Twin.Tick(Dt); break; }
		}
		bOk = bOk && Sound(S.Get()) && Same(S.Get(), Twin.Get(), 0.0) && S.Get().bCut == Twin.Get().bCut;
	}
	Report("60000 wild calls: finite, inside the limits, and the same twice", bOk);
}
} // namespace

int main()
{
	Refusals();
	Paths();
	Looking();
	Hands();
	Fades();
	Playing();
	Agreeing();
	Jolting();
	Storm();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
