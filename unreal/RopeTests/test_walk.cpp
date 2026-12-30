// THE DROP - tests for how somebody walks from point to point (Cast/TDWalk): he sets off, turns, slows down, stops where he should, waits, faces
// what he is told to, and the moment of his walking animation goes with the way he has made.
#include "../Source/TheDrop/Cast/TDWalk.h"

#include <cmath>
#include <cstdio>
#include <limits>

using namespace TD::Cast;

namespace
{
int Passed = 0;
int Failed = 0;
constexpr double Step = 1.0 / 60.0;

void Check(bool bOk, const char* What, double Got = 0.0)
{
	bOk ? ++Passed : ++Failed;
	std::printf("[%s] %s  %.4f\n", bOk ? "PASS" : "FAIL", What, Got);
}

double Turn(double A, double B)
{
	double D = std::fmod(B - A, 360.0);
	if (D > 180.0) { D -= 360.0; }
	if (D < -180.0) { D += 360.0; }
	return D;
}

WalkPoint At(double X, double Y, double Wait = 0.0, bool bFace = false, double FaceYaw = 0.0)
{
	WalkPoint P;
	P.X = X;
	P.Y = Y;
	P.Wait = Wait;
	P.bFace = bFace;
	P.FaceYaw = FaceYaw;
	return P;
}
} // namespace

int main()
{
	const double Nan = std::numeric_limits<double>::quiet_NaN();
	{
		Walk W;
		W.Tick(5.0);
		const WalkPose P = W.Get();
		Check(P.X == 0.0 && P.Y == 0.0 && P.Speed == 0.0 && P.bStanding && !P.bDone, "w1 without a path he stands");
		WalkPoint Bad[1] = {At(Nan, 0.0)};
		Check(!W.SetPath(nullptr, 3, false) && !W.SetPath(Bad, 1, false) && !W.SetPath(Bad, 0, false) && !W.SetPath(Bad, 17, false), "w2 nonsense is no path");
	}
	{
		Walk W;
		const WalkPoint P[1] = {At(600.0, 0.0)};
		Check(W.SetPath(P, 1, false), "w3 a path of one point");
		W.Tick(Step);
		Check(std::fabs(W.Get().Speed - 110.0 / 60.0) < 1e-9, "w4 he sets off softly", W.Get().Speed);
		W.Tick(2.0);
		Check(std::fabs(W.Get().Speed - 120.0) < 1e-6, "w5 and reaches his pace", W.Get().Speed);
		double Most = 0.0;
		for (int I = 0; I < 600; ++I) { W.Tick(Step); Most = W.Get().X > Most ? W.Get().X : Most; }
		const WalkPose E = W.Get();
		Check(E.bDone && E.bStanding && E.Speed == 0.0 && std::fabs(E.X - 600.0) <= 12.0 && Most < 603.0, "w6 he stops at the last point and not behind it", E.X);
	}
	{
		Walk A, B;
		const WalkPoint P[3] = {At(400.0, 0.0), At(400.0, 400.0, 1.0), At(0.0, 400.0)};
		A.SetPath(P, 3, true);
		B.SetPath(P, 3, true);
		for (int I = 0; I < 1200; ++I) { A.Tick(Step); }
		for (int I = 0; I < 200; ++I) { B.Tick(0.1); }
		Check(std::fabs(A.Get().X - B.Get().X) < 1e-6 && std::fabs(A.Get().Y - B.Get().Y) < 1e-6 && std::fabs(A.Get().Phase - B.Get().Phase) < 1e-6, "w7 the frame rate makes no difference", A.Get().X - B.Get().X);
	}
	{
		Walk W;
		const WalkPoint P[1] = {At(-500.0, 1.0)};
		W.SetPath(P, 1, false);
		bool bStood = true;
		double First = -1.0;
		for (int I = 0; I < 240 && First < 0.0; ++I)
		{
			W.Tick(Step);
			const WalkPose Q = W.Get();
			if (Q.Speed > 0.0) { First = std::fabs(Turn(Q.Yaw, 180.0)); }
			else { bStood = bStood && Q.X == 0.0 && std::fabs(Q.TurnSpeed) <= 130.0 + 1e-6; }
		}
		Check(bStood && First > 40.0 && First <= 50.0 + 1e-6, "w8 behind him: he turns on the spot first", First);
	}
	{
		Walk W;
		const WalkPoint P[3] = {At(400.0, 0.0), At(400.0, 400.0), At(800.0, 400.0)};
		W.SetPath(P, 3, false);
		double Slowest = 1000.0, MostTurn = 0.0, Past = 1000.0;
		bool bSmooth = true;
		double Last = 0.0;
		for (int I = 0; I < 900 && !W.Get().bDone; ++I)
		{
			W.Tick(Step);
			const WalkPose Q = W.Get();
			const double T = I * Step;
			if (T > 1.5 && Q.Next < 2) { Slowest = Q.Speed < Slowest ? Q.Speed : Slowest; }
			MostTurn = std::fabs(Q.TurnSpeed) > MostTurn ? std::fabs(Q.TurnSpeed) : MostTurn;
			const double D = std::hypot(Q.X - 400.0, Q.Y);
			Past = D < Past ? D : Past;
			bSmooth = bSmooth && Q.Speed - Last <= 110.0 / 60.0 + 1e-6 && (Last - Q.Speed <= 160.0 / 60.0 + 1e-6 || Q.Speed == 0.0);
			Last = Q.Speed;
		}
		Check(W.Get().bDone && Slowest > 25.0, "w9 he walks round a corner without stopping", Slowest);
		Check(MostTurn <= 95.0 + 1e-6, "w10 and no faster than people turn", MostTurn);
		Check(Past <= 30.0 + 1e-6, "w11 near enough to the corner", Past);
		Check(bSmooth, "w12 his speed never jumps");
	}
	{
		Walk W;
		const WalkPoint P[2] = {At(200.0, 0.0, 2.0, true, 90.0), At(200.0, 300.0)};
		W.SetPath(P, 2, false);
		double Arrived = -1.0, Left = -1.0, YawThen = 0.0;
		for (int I = 0; I < 1200; ++I)
		{
			W.Tick(Step);
			const WalkPose Q = W.Get();
			if (Arrived < 0.0 && Q.Speed == 0.0 && Q.X > 150.0) { Arrived = I * Step; }
			if (Arrived >= 0.0 && Left < 0.0 && Q.Next == 1) { Left = I * Step; YawThen = Q.Yaw; }
		}
		Check(std::fabs(Left - Arrived - 2.0) < 0.05, "w13 he waits as long as he is told", Left - Arrived);
		Check(std::fabs(Turn(YawThen, 90.0)) < 1e-6 && W.Get().bDone, "w14 facing what he looks at", YawThen);
	}
	{
		Walk W;
		const WalkPoint P[1] = {At(1000.0, 0.0)};
		W.SetPath(P, 1, false);
		W.Tick(3.0);
		const double X0 = W.Get().X, F0 = W.Get().Phase;
		W.Tick(Step * 30.0);
		const double Made = W.Get().X - X0;
		double F = W.Get().Phase - F0;
		F += F < 0.0 ? 1.0 : 0.0;
		Check(std::fabs(F - Made / (78.0 + 0.55 * 120.0)) < 1e-6, "w15 the feet go with the way he makes", F);
		W.Halt();
		W.Tick(1.5);
		const WalkPose H = W.Get();
		Check(W.IsHalted() && H.bStanding && !H.bDone, "w16 halted he stands");
		W.Tick(1.0);
		Check(W.Get().Phase == 0.0 || W.Get().Phase == 0.5, "w17 with his feet together", W.Get().Phase);
		W.Go();
		W.Tick(12.0);
		Check(W.Get().bDone && !W.IsHalted(), "w18 and goes on when he may", W.Get().X);
	}
	{
		Walk W;
		const WalkPoint P[2] = {At(300.0, 0.0, 1.0), At(0.0, 0.0, 1.0)};
		W.SetPath(P, 2, true);
		int Rounds = 0, Was = 0;
		for (int I = 0; I < 60 * 60; ++I)
		{
			W.Tick(Step);
			if (Was == 1 && W.Get().Next == 0) { ++Rounds; }
			Was = W.Get().Next;
		}
		Check(Rounds >= 4 && !W.Get().bDone, "w19 to and fro for ever", Rounds);
	}
	{
		Walk W;
		const WalkPoint P[2] = {At(500.0, 0.0), At(500.0, 60.0)};
		W.SetPath(P, 2, false);
		W.Tick(10.0);
		W.Tick(5.0);
		Check(W.Get().bDone, "w20 a sharp turn close by does not make him run in circles", W.Get().Y);
		W.Place(Nan, 0.0, 0.0);
		Check(W.Get().bDone, "w21 nonsense places nobody");
		W.Place(10.0, 20.0, 200.0);
		const WalkPose Q = W.Get();
		Check(Q.X == 10.0 && Q.Y == 20.0 && std::fabs(Q.Yaw + 160.0) < 1e-9 && Q.Speed == 0.0 && Q.Phase == 0.0, "w22 he is put somewhere else", Q.Yaw);
	}
	{
		Walk W;
		W.SetPace(1e9);
		const WalkPoint P[1] = {At(5000.0, 0.0)};
		W.SetPath(P, 1, false);
		W.Tick(5.0);
		const double Fast = W.Get().Speed;
		W.SetPace(-5.0);
		W.Tick(3.0);
		Check(std::fabs(Fast - 200.0) < 1e-6 && std::fabs(W.Get().Speed - 40.0) < 1e-6, "w23 the pace has its limits", W.Get().Speed);
	}
	{
		Walk W;
		unsigned R = 11u;
		bool bInside = true;
		double Yaw = 0.0;
		for (int N = 0; N < 300; ++N)
		{
			WalkPoint P[16];
			const int Count = 1 + static_cast<int>((R >> 5) % 16u);
			for (int I = 0; I < Count; ++I)
			{
				R = R * 1664525u + 1013904223u;
				P[I] = At(static_cast<double>(R % 1500u), static_cast<double>((R >> 12) % 1500u), (R >> 3) % 3u == 0u ? 0.7 : 0.0, (R >> 7) % 2u == 0u, static_cast<double>(R % 720u) - 360.0);
			}
			W.SetPath(P, Count, (R >> 9) % 2u == 0u);
			for (int I = 0; I < 900; ++I)
			{
				W.Tick(Step);
				const WalkPose Q = W.Get();
				bInside = bInside && std::isfinite(Q.X) && std::isfinite(Q.Y) && Q.Yaw >= -180.0 && Q.Yaw <= 180.0 && Q.Speed >= 0.0 && Q.Speed <= 200.0 && Q.Phase >= 0.0
					&& Q.Phase < 1.0 && Q.Next >= 0 && Q.Next < Count && std::fabs(Turn(Yaw, Q.Yaw)) <= 130.0 / 60.0 + 1e-6 && Q.X > -400.0 && Q.X < 1900.0;
				Yaw = Q.Yaw;
			}
		}
		Check(bInside, "w24 always inside the limits, wherever he is sent");
	}
	{
		unsigned R = 5u;
		double Longest = 0.0;
		for (int N = 0; N < 400; ++N)
		{
			R = R * 1664525u + 1013904223u;
			Walk W;
			W.SetPace(60.0 + (R >> 20) % 120u);
			W.Place(static_cast<double>((R >> 4) % 300u) - 150.0, static_cast<double>((R >> 13) % 300u) - 150.0, static_cast<double>(R % 360u));
			const WalkPoint P[3] = {At(40.0, -30.0), At(0.0, 0.0, 0.5), At(35.0, 45.0)};
			W.SetPath(P, 3, false);
			double T = 0.0;
			for (; T < 60.0 && !W.Get().bDone; T += Step) { W.Tick(Step); }
			Longest = T > Longest ? T : Longest;
		}
		Check(Longest < 20.0, "w25 points close together: he always gets there", Longest);
	}
	std::printf("walk: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
