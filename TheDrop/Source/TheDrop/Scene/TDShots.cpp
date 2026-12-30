// THE DROP - the camera of a cutscene. See TDShots.h.
#include "TDShots.h"

#include <algorithm>
#include <cmath>

namespace TD::Scene
{
namespace
{
constexpr double Pi = 3.14159265358979323846;
constexpr double Degrees = 180.0 / Pi;
constexpr double Waves[3] = {0.31, 0.83, 2.10};      // the hand's movements, cycles a second
constexpr double Shares[3] = {0.60, 0.30, 0.10};
constexpr double HandTurn[3] = {0.90, 0.70, 0.50};   // degrees: yaw, pitch, roll
constexpr double HandMove[3] = {1.5, 1.5, 0.6};      // cm: sideways, up, ahead
constexpr double Close = 1.0;                         // cm: nearer than this there is nothing to look at
constexpr double Upright = 0.001;                     // cm

bool Finite(const Vec& V) { return std::isfinite(V.X) && std::isfinite(V.Y) && std::isfinite(V.Z); }

double Clamp(double V, double Low, double High) { return (std::min)((std::max)(V, Low), High); }

// -180 up to, but not including, 180.
double Around(double Yaw)
{
	double Out = std::fmod(Yaw + 180.0, 360.0);
	if (Out < 0.0)
	{
		Out += 360.0;
	}
	Out -= 180.0;
	return Out >= 180.0 ? -180.0 : Out;
}

// A small generator (xorshift), so that a seed always gives the same hand.
double Next(uint32_t& State)
{
	State ^= State << 13;
	State ^= State >> 17;
	State ^= State << 5;
	return State / 4294967296.0;
}

double Curve(double A, double B, double SlopeA, double SlopeB, double Seconds, double U)
{
	const double U2 = U * U;
	const double U3 = U2 * U;
	return (2.0 * U3 - 3.0 * U2 + 1.0) * A + (U3 - 2.0 * U2 + U) * Seconds * SlopeA + (3.0 * U2 - 2.0 * U3) * B + (U3 - U2) * Seconds * SlopeB;
}
} // namespace

bool Shots::Add(const ShotSpec& Spec, const ShotKey* Keys, std::size_t NumKeys)
{
	if (Count >= MaxShots || Keys == nullptr || NumKeys == 0 || NumKeys > MaxKeys || !std::isfinite(Spec.Seconds) || Spec.Seconds <= 0.05
		|| !std::isfinite(Spec.Hand) || !std::isfinite(Spec.FadeIn) || !std::isfinite(Spec.FadeOut) || !std::isfinite(Total + Spec.Seconds))
	{
		return false;
	}
	for (std::size_t I = 0; I < NumKeys; ++I)
	{
		const ShotKey& Key = Keys[I];
		if (!std::isfinite(Key.Time) || !Finite(Key.At) || !Finite(Key.LookAt) || !std::isfinite(Key.Fov) || !std::isfinite(Key.Roll)
			|| (I == 0 ? Key.Time < 0.0 : Key.Time <= Keys[I - 1].Time))
		{
			return false;
		}
	}
	Take& New = Takes[Count];
	New = Take();
	New.Spec = Spec;
	New.Spec.Hand = Clamp(Spec.Hand, 0.0, 1.0);
	New.Spec.FadeIn = (std::max)(Spec.FadeIn, 0.0);
	New.Spec.FadeOut = (std::max)(Spec.FadeOut, 0.0);
	const double Fades = New.Spec.FadeIn + New.Spec.FadeOut;
	if (Fades > Spec.Seconds)
	{
		New.Spec.FadeIn *= Spec.Seconds / Fades;
		New.Spec.FadeOut *= Spec.Seconds / Fades;
	}
	for (std::size_t I = 0; I < NumKeys; ++I)
	{
		New.Keys[I] = Keys[I];
		New.Keys[I].Fov = Clamp(Keys[I].Fov, 5.0, 150.0);
	}
	New.NumKeys = NumKeys;
	New.Begin = Total;
	uint32_t State = Spec.Seed * 2654435761u + 0x9E3779B9u;
	State = State == 0 ? 0x6D2B79F5u : State;
	for (int I = 0; I < 8; ++I)      // the first numbers of neighbouring seeds are too much alike
	{
		Next(State);
	}
	for (double (&Channel)[3] : New.Phase)
	{
		for (double& P : Channel)
		{
			P = 2.0 * Pi * Next(State);
		}
	}
	Total += Spec.Seconds;
	++Count;
	return true;
}

void Shots::Clear()
{
	Count = 0;
	Total = 0.0;
	Now = 0.0;
	bPlaying = false;
	EndBlows();
	Pose = CameraPose();
}

std::size_t Shots::Num() const { return Count; }

double Shots::GetSeconds() const { return Total; }

bool Shots::IsPlaying() const { return bPlaying; }

// The shot a time belongs to: the border between two belongs to the later one, the very end to the last.
std::size_t Shots::Which(double Seconds) const
{
	std::size_t I = Count - 1;
	while (I > 0 && Seconds < Takes[I].Begin)
	{
		--I;
	}
	return I;
}

void Shots::Play(double FromSeconds)
{
	if (Count == 0)
	{
		return;
	}
	EndBlows();
	Now = Clamp(std::isfinite(FromSeconds) ? FromSeconds : 0.0, 0.0, Total);
	bPlaying = Now < Total;
	Pose = At(Now);
	Pose.bCut = bPlaying;
}

void Shots::Stop()
{
	bPlaying = false;
	Pose.bCut = false;
	EndBlows();
}

void Shots::Tick(double Dt)
{
	if (!bPlaying || !std::isfinite(Dt) || Dt <= 0.0)
	{
		return;
	}
	const int Before = Pose.Shot;
	Now += Dt;
	for (Blow& B : Blows)
	{
		if (B.Age >= 0.0)
		{
			B.Age += Dt;
			if (B.Age >= B.Seconds)
			{
				B = Blow();
			}
		}
	}
	if (Now >= Total)
	{
		Now = Total;
		bPlaying = false;
		Pose = At(Now);
		EndBlows();
		return;
	}
	Pose = At(Now);
	Pose.bCut = Pose.Shot != Before;
	Shake(Pose);
}

CameraPose Shots::At(double Seconds) const
{
	if (Count == 0)
	{
		return CameraPose();
	}
	const double Time = Clamp(std::isfinite(Seconds) ? Seconds : 0.0, 0.0, Total);
	const std::size_t I = Which(Time);
	CameraPose Out = Look(Takes[I], Clamp(Time - Takes[I].Begin, 0.0, Takes[I].Spec.Seconds));
	Out.Shot = static_cast<int>(I);
	return Out;
}

// Where a key looks; if it stands on what it looks at, or looks straight up, an earlier key says it.
void Shots::Aim(const Take& Shot, double Time, std::size_t Key, double& Yaw, double& Pitch) const
{
	(void)Time;
	bool bYaw = false;
	bool bPitch = false;
	for (std::size_t I = Key + 1; I-- > 0 && !(bYaw && bPitch);)
	{
		const Vec& A = Shot.Keys[I].At;
		const Vec& B = Shot.Keys[I].LookAt;
		const double X = B.X - A.X;
		const double Y = B.Y - A.Y;
		const double Z = B.Z - A.Z;
		const double Level = std::sqrt(X * X + Y * Y);
		if (std::sqrt(X * X + Y * Y + Z * Z) < Close)
		{
			continue;
		}
		if (!bPitch)
		{
			Pitch = std::atan2(Z, Level) * Degrees;
			bPitch = true;
		}
		if (!bYaw && Level >= Upright)
		{
			Yaw = std::atan2(Y, X) * Degrees;
			bYaw = true;
		}
	}
}

CameraPose Shots::Look(const Take& Shot, double Time) const
{
	const ShotKey* K = Shot.Keys;
	const std::size_t N = Shot.NumKeys;
	std::size_t A = 0;
	while (A + 1 < N && Time >= K[A + 1].Time)
	{
		++A;
	}
	CameraPose Out;
	Vec Aimed = K[A].LookAt;
	Out.At = K[A].At;
	Out.Fov = K[A].Fov;
	Out.Roll = K[A].Roll;
	if (A + 1 < N && Time > K[A].Time)
	{
		const std::size_t B = A + 1;
		const double Span = K[B].Time - K[A].Time;
		const double U = (Time - K[A].Time) / Span;
		const auto Run = [&](auto Get)
		{
			const auto Slope = [&](std::size_t I) { return I == 0 || I + 1 == N ? 0.0 : (Get(K[I + 1]) - Get(K[I - 1])) / (K[I + 1].Time - K[I - 1].Time); };
			return Curve(Get(K[A]), Get(K[B]), Slope(A), Slope(B), Span, U);
		};
		Out.At = Vec{Run([](const ShotKey& Q) { return Q.At.X; }), Run([](const ShotKey& Q) { return Q.At.Y; }), Run([](const ShotKey& Q) { return Q.At.Z; })};
		Aimed = Vec{Run([](const ShotKey& Q) { return Q.LookAt.X; }), Run([](const ShotKey& Q) { return Q.LookAt.Y; }), Run([](const ShotKey& Q) { return Q.LookAt.Z; })};
		Out.Fov = Run([](const ShotKey& Q) { return Q.Fov; });
		Out.Roll = Run([](const ShotKey& Q) { return Q.Roll; });
	}
	Out.Fov = Clamp(Out.Fov, 5.0, 150.0);

	const double X = Aimed.X - Out.At.X;
	const double Y = Aimed.Y - Out.At.Y;
	const double Z = Aimed.Z - Out.At.Z;
	const double Level = std::sqrt(X * X + Y * Y);
	const bool bFar = std::sqrt(X * X + Y * Y + Z * Z) >= Close;
	if (!bFar || Level < Upright)
	{
		Aim(Shot, Time, A, Out.Yaw, Out.Pitch);
	}
	if (bFar)
	{
		Out.Pitch = std::atan2(Z, Level) * Degrees;
		if (Level >= Upright)
		{
			Out.Yaw = std::atan2(Y, X) * Degrees;
		}
	}

	if (Shot.Spec.Hand > 0.0)
	{
		double Channel[6];
		for (int C = 0; C < 6; ++C)
		{
			Channel[C] = 0.0;
			for (int W = 0; W < 3; ++W)
			{
				Channel[C] += Shares[W] * std::sin(2.0 * Pi * Waves[W] * Time + Shot.Phase[C][W]);
			}
			Channel[C] *= Shot.Spec.Hand;
		}
		// the axes of the picture, before it is turned
		const double SinYaw = std::sin(Out.Yaw / Degrees);
		const double CosYaw = std::cos(Out.Yaw / Degrees);
		const double SinPitch = std::sin(Out.Pitch / Degrees);
		const double CosPitch = std::cos(Out.Pitch / Degrees);
		const double Side = Channel[3] * HandMove[0];
		const double Up = Channel[4] * HandMove[1];
		const double Ahead = Channel[5] * HandMove[2];
		Out.At.X += Ahead * CosPitch * CosYaw - Side * SinYaw - Up * SinPitch * CosYaw;
		Out.At.Y += Ahead * CosPitch * SinYaw + Side * CosYaw - Up * SinPitch * SinYaw;
		Out.At.Z += Ahead * SinPitch + Up * CosPitch;
		const double Lens = (std::min)(Out.Fov / 60.0, 1.0);
		Out.Yaw += Channel[0] * HandTurn[0] * Lens;
		Out.Pitch = Clamp(Out.Pitch + Channel[1] * HandTurn[1] * Lens, -90.0, 90.0);
		Out.Roll += Channel[2] * HandTurn[2] * Lens;
	}
	Out.Yaw = Around(Out.Yaw);

	const double Left = Shot.Spec.Seconds - Time;
	const double In = Shot.Spec.FadeIn > 0.0 ? 1.0 - Time / Shot.Spec.FadeIn : 0.0;
	const double Gone = Shot.Spec.FadeOut > 0.0 ? 1.0 - Left / Shot.Spec.FadeOut : 0.0;
	Out.Black = Clamp((std::max)(In, Gone), 0.0, 1.0);
	return Out;
}

double Shots::Blow::Size() const
{
	if (Age < 0.0 || Age >= Seconds)
	{
		return 0.0;
	}
	const double Rest = 1.0 - Age / Seconds;
	return Strength * Rest * Rest;
}

void Shots::Jolt(double Strength, double Seconds)
{
	if (!bPlaying || !std::isfinite(Strength) || !std::isfinite(Seconds) || Strength <= 0.0 || Seconds <= 0.0)
	{
		return;
	}
	Blow* Place = &Blows[0];
	for (Blow& B : Blows)
	{
		if (B.Age < 0.0)
		{
			Place = &B;
			break;
		}
		if (B.Size() < Place->Size())
		{
			Place = &B;
		}
	}
	Place->Strength = (std::min)(Strength, 1.0);
	Place->Seconds = Seconds;
	Place->Age = 0.0;
}

void Shots::Shake(CameraPose& Out) const
{
	for (const Blow& B : Blows)
	{
		const double Size = B.Size();
		if (Size > 0.0)
		{
			Out.Pitch += Size * 2.4 * std::sin(2.0 * Pi * 9.0 * B.Age);
			Out.Yaw += Size * 1.6 * std::sin(2.0 * Pi * 7.0 * B.Age + 0.9);
			Out.Roll += Size * 1.2 * std::sin(2.0 * Pi * 5.0 * B.Age + 2.1);
		}
	}
	Out.Pitch = Clamp(Out.Pitch, -90.0, 90.0);
	Out.Yaw = Around(Out.Yaw);
}

void Shots::EndBlows()
{
	for (Blow& B : Blows)
	{
		B = Blow();
	}
}
} // namespace TD::Scene
