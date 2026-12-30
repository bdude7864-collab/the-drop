// THE DROP - how somebody walks from point to point. See TDWalk.h.
#include "TDWalk.h"

#include <algorithm>
#include <cmath>

namespace TD::Cast
{
namespace
{
	constexpr double StepSeconds = 1.0 / 60.0;
	constexpr double Degrees = 57.29577951308232;
	constexpr double TurnStanding = 130.0;   // degrees a second
	constexpr double TurnWalking = 95.0;
	constexpr double TurnFirst = 50.0;       // degrees: with more than this to turn he does it before he sets off
	constexpr double SpeedsUp = 110.0;       // cm/s per second
	constexpr double SlowsDown = 160.0;
	constexpr double Brakes = 140.0;         // what he reckons with before a point he stops at: less than he can
	constexpr double There = 3.0;            // cm
	constexpr double NearlyThere = 12.0;     // cm: near enough for somebody who stands already
	constexpr double Past = 30.0;            // cm: as near as he comes to a point he walks past
	constexpr double Missed = 90.0;          // cm: a point beside or behind him that is nearer than this counts as passed

	double ShortWay(double From, double To)
	{
		return std::remainder(To - From, 360.0);
	}

	double Limit(double V, double Low, double High)
	{
		return (std::min)((std::max)(V, Low), High);
	}
} // namespace

double Walk::CycleCm(double Speed)
{
	return 78.0 + 0.55 * Speed;
}

bool Walk::SetPath(const WalkPoint* InPoints, int Count, bool bLoop)
{
	if (InPoints == nullptr || Count < 1 || Count > MostPoints)
	{
		return false;
	}
	for (int I = 0; I < Count; ++I)
	{
		if (!std::isfinite(InPoints[I].X) || !std::isfinite(InPoints[I].Y))
		{
			return false;
		}
	}
	for (int I = 0; I < Count; ++I)
	{
		Way[I] = InPoints[I];
		Way[I].Wait = std::isfinite(Way[I].Wait) ? Limit(Way[I].Wait, 0.0, 600.0) : 0.0;
		Way[I].bFace = Way[I].bFace && std::isfinite(Way[I].FaceYaw);
	}
	Points = Count;
	bLoops = bLoop;
	bWaits = false;
	Waited = 0.0;
	Now.Next = 0;
	Now.bDone = false;
	return true;
}

void Walk::Place(double X, double Y, double Yaw)
{
	if (!std::isfinite(X) || !std::isfinite(Y) || !std::isfinite(Yaw))
	{
		return;
	}
	Now.X = X;
	Now.Y = Y;
	Now.Yaw = ShortWay(0.0, Yaw);
	Now.Speed = 0.0;
	Now.TurnSpeed = 0.0;
	Now.Phase = 0.0;
	Now.bStanding = true;
	bWaits = false;
	Waited = 0.0;
}

void Walk::SetPace(double CmPerSecond)
{
	Pace = std::isfinite(CmPerSecond) ? Limit(CmPerSecond, 40.0, 200.0) : Pace;
}

void Walk::Halt() { bHalted = true; }
void Walk::Go() { bHalted = false; }
bool Walk::IsHalted() const { return bHalted; }
WalkPose Walk::Get() const { return Now; }

void Walk::Tick(double Dt)
{
	if (!std::isfinite(Dt) || Dt <= 0.0)
	{
		return;
	}
	Rest += (std::min)(Dt, 10.0);
	while (Rest >= StepSeconds - 1e-9)
	{
		Rest = (std::max)(Rest - StepSeconds, 0.0);
		Step();
	}
}

void Walk::Step()
{
	const bool bStays = Points == 0 || Now.bDone || bWaits;
	const WalkPoint& To = Way[Now.Next];
	double Want = Now.Yaw;
	double Off = 0.0;            // cm to the next point
	if (bStays)
	{
		Want = Points > 0 && To.bFace ? To.FaceYaw : Now.Yaw;
	}
	else
	{
		Off = std::hypot(To.X - Now.X, To.Y - Now.Y);
		Want = Off < 0.5 ? Now.Yaw : std::atan2(To.Y - Now.Y, To.X - Now.X) * Degrees;
	}

	const bool bFirstTurns = Now.Speed <= 0.0 && std::fabs(ShortWay(Now.Yaw, Want)) > TurnFirst;
	const double Most = (Now.Speed > 0.0 ? TurnWalking : TurnStanding) * StepSeconds;
	const double Missing = ShortWay(Now.Yaw, Want);
	const double Turned = Limit(Missing, -Most, Most);
	Now.Yaw = ShortWay(0.0, std::fabs(Missing) <= Most ? Want : Now.Yaw + Turned);
	Now.TurnSpeed = Turned / StepSeconds;

	double Aim = 0.0;
	if (!bStays && !bHalted && !bFirstTurns)
	{
		const double Left = std::fabs(ShortWay(Now.Yaw, Want)) / Degrees;
		Aim = Pace * Limit(std::cos(Left), 0.25, 1.0);
		// Only as fast as lets him come round to the point on one bend: any faster and he would walk in circles about it for ever.
		const double Bend = Left < 1.5707963267948966 ? std::sin(Left) : 1.0;
		Aim = (std::min)(Aim, TurnWalking / Degrees * Off / (2.0 * (std::max)(Bend, 0.05)));
		if (To.Wait > 0.0 || (!bLoops && Now.Next == Points - 1))
		{
			Aim = (std::min)(Aim, std::sqrt(2.0 * Brakes * (std::max)(0.0, Off - 1.0)));
		}
	}
	Now.Speed = Limit(Aim, Now.Speed - SlowsDown * StepSeconds, Now.Speed + SpeedsUp * StepSeconds);
	Now.Speed = Now.Speed < 1.0 && Aim < 1.0 ? 0.0 : (std::max)(Now.Speed, 0.0);
	Now.X += std::cos(Now.Yaw / Degrees) * Now.Speed * StepSeconds;
	Now.Y += std::sin(Now.Yaw / Degrees) * Now.Speed * StepSeconds;
	MoveFeet(Turned);

	if (!bStays)
	{
		Arrive();
	}
	else if (bWaits && !bHalted)
	{
		Waited += StepSeconds;
		if (Waited >= To.Wait - 1e-9)
		{
			bWaits = false;
			Now.Next = (Now.Next + 1) % Points;
		}
	}
	Now.bStanding = Now.Speed <= 0.0;
}

void Walk::MoveFeet(double Turned)
{
	if (Now.Speed > 0.0)
	{
		Now.Phase += Now.Speed * StepSeconds / CycleCm(Now.Speed);
	}
	else if (std::fabs(Turned) > 20.0 * StepSeconds)
	{
		Now.Phase += std::fabs(Turned) / 90.0;
	}
	else if (Now.Phase > 0.0 && Now.Phase < 0.5)
	{
		Now.Phase = (std::min)(Now.Phase + 0.02, 0.5);
	}
	else if (Now.Phase > 0.5)
	{
		Now.Phase = (std::min)(Now.Phase + 0.02, 1.0);
	}
	Now.Phase = Now.Phase >= 1.0 ? Now.Phase - 1.0 : Now.Phase;
}

void Walk::Arrive()
{
	const WalkPoint& To = Way[Now.Next];
	const double Off = std::hypot(To.X - Now.X, To.Y - Now.Y);
	const bool bLast = !bLoops && Now.Next == Points - 1;
	if (To.Wait > 0.0 || bLast)
	{
		if (Off <= There || (Now.Speed <= 0.0 && Off <= NearlyThere))
		{
			Now.Speed = 0.0;
			Now.bDone = bLast;
			bWaits = !bLast;
			Waited = 0.0;
		}
		return;
	}
	const double Beside = std::fabs(ShortWay(Now.Yaw, std::atan2(To.Y - Now.Y, To.X - Now.X) * Degrees));
	if (Off <= Past || (Off <= Missed && Beside > 100.0))
	{
		Now.Next = (Now.Next + 1) % Points;
	}
}
} // namespace TD::Cast
