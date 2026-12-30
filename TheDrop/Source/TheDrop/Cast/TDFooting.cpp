// THE DROP - feet that stay where they stand. See TDFooting.h.
#include "TDFooting.h"

#include <algorithm>
#include <cmath>

namespace TD::Cast
{
namespace
{
constexpr double FootPi = 3.14159265358979;

double FootClamp(double V, double Low, double High) { return (std::min)((std::max)(V, Low), High); }

// The short way round.
double FootTurn(double From, double To)
{
	const double D = std::fmod(To - From, 360.0);
	return D > 180.0 ? D - 360.0 : D < -180.0 ? D + 360.0 : D;
}

bool FootSound(const Foot& F) { return std::isfinite(F.X) && std::isfinite(F.Y) && std::isfinite(F.Z) && std::isfinite(F.Yaw); }

LegPoint Minus(const LegPoint& A, const LegPoint& B) { return LegPoint{A.X - B.X, A.Y - B.Y, A.Z - B.Z}; }
LegPoint Along(const LegPoint& A, const LegPoint& B, double S) { return LegPoint{A.X + B.X * S, A.Y + B.Y * S, A.Z + B.Z * S}; }
double Times(const LegPoint& A, const LegPoint& B) { return A.X * B.X + A.Y * B.Y + A.Z * B.Z; }
double Long(const LegPoint& A) { return std::sqrt(Times(A, A)); }

LegPoint OneLong(const LegPoint& A, const LegPoint& Otherwise)
{
	const double L = Long(A);
	return L > 1e-6 ? LegPoint{A.X / L, A.Y / L, A.Z / L} : Otherwise;
}
} // namespace

void Footing::Tick(double Dt, const Foot (&Want)[2], double Haste)
{
	if (!FootSound(Want[0]) || !FootSound(Want[1]) || !std::isfinite(Dt))
	{
		return;
	}
	for (int S = 0; S < 2 && bStands; ++S)
	{
		bStands = std::hypot(Want[S].X - Last[S].X, Want[S].Y - Last[S].Y) < Spec.SnapCm && std::fabs(Want[S].Z - Last[S].Z) < Spec.SnapCm;
	}
	if (!bStands)
	{
		bStands = true;
		for (int S = 0; S < 2; ++S)
		{
			At[S] = Last[S] = Want[S];
			At[S].Toes = 0.0;
			Speed[S] = Foot();
			Way[S] = -1.0;
			Air[S] = 0.0;
		}
		return;
	}
	Dt = FootClamp(Dt, 0.0, 0.25);
	const double Seconds = Spec.SecondsCalm + (Spec.SecondsScared - Spec.SecondsCalm) * (std::isfinite(Haste) ? FootClamp(Haste, 0.0, 1.0) : 0.0);
	double Off[2] = {0.0, 0.0};
	for (int S = 0; S < 2; ++S)
	{
		if (Dt > 1e-6)
		{
			const double New = 1.0 - std::exp(-Dt / 0.04);
			Speed[S].X += ((Want[S].X - Last[S].X) / Dt - Speed[S].X) * New;
			Speed[S].Y += ((Want[S].Y - Last[S].Y) / Dt - Speed[S].Y) * New;
			Speed[S].Yaw += (FootTurn(Last[S].Yaw, Want[S].Yaw) / Dt - Speed[S].Yaw) * New;
		}
		Last[S] = Want[S];
		Foot To = Want[S];
		const double Ahead = std::hypot(Speed[S].X, Speed[S].Y) * Spec.LeadSeconds, Share = Ahead > Spec.LeadCm ? Spec.LeadCm / Ahead : 1.0;
		To.X += Speed[S].X * Spec.LeadSeconds * Share;
		To.Y += Speed[S].Y * Spec.LeadSeconds * Share;
		To.Yaw += FootClamp(Speed[S].Yaw * Spec.LeadSeconds, -Spec.LeadDegrees, Spec.LeadDegrees);
		double Up = 0.0;
		if (Way[S] >= 0.0)
		{
			Way[S] = (std::min)(Way[S] + Dt / (std::max)(Seconds, 1e-3), 1.0);
			const double Go = Way[S] * Way[S] * (3.0 - 2.0 * Way[S]);
			At[S].X = From[S].X + (To.X - From[S].X) * Go;
			At[S].Y = From[S].Y + (To.Y - From[S].Y) * Go;
			At[S].Yaw = From[S].Yaw + FootTurn(From[S].Yaw, To.Yaw) * Go;
			Up = std::sin(FootPi * Way[S]);
			if (Way[S] >= 1.0)
			{
				Way[S] = -1.0;
				Up = 0.0;
				++Steps;
			}
		}
		Air[S] = Up;
		At[S].Z = Want[S].Z + Spec.LiftCm * Up;
		At[S].Toes = Spec.ToesHang * Up;
		Off[S] = Way[S] >= 0.0 ? 0.0 : (std::max)(std::hypot(Want[S].X - At[S].X, Want[S].Y - At[S].Y) / Spec.StepCm, std::fabs(FootTurn(At[S].Yaw, Want[S].Yaw)) / Spec.StepDegrees);
	}
	// the foot that is farther off goes first; when they turn and it is all the same, the one on the side they turn to
	const int Next = Off[0] > 1.15 * Off[1] ? 0 : Off[1] > 1.15 * Off[0] ? 1 : Speed[0].Yaw + Speed[1].Yaw > 0.0 ? 1 : 0;
	const double Other = Way[1 - Next];
	if (Off[Next] > 1.0 && (Other < 0.0 || (Other > Spec.OtherAt && Off[Next] > 1.6)))
	{
		Way[Next] = 0.0;
		From[Next] = At[Next];
	}
}

Leg BendLeg(const Leg& Was, const LegPoint& Ankle, const LegPoint& Forward, LegPoint& OutBend)
{
	const LegPoint Down{0.0, 0.0, -1.0};
	const double Upper = Long(Minus(Was.Knee, Was.Hip)), Lower = Long(Minus(Was.Ankle, Was.Knee));
	const LegPoint WasDown = OneLong(Minus(Was.Ankle, Was.Hip), Down), NowDown = OneLong(Minus(Ankle, Was.Hip), WasDown);
	// which way the knee stood out, as far as it did; a straight leg says nothing, so there Forward counts
	const LegPoint ToKnee = Minus(Was.Knee, Was.Hip);
	const LegPoint Out = Along(ToKnee, WasDown, -Times(ToKnee, WasDown));
	const LegPoint Ahead = OneLong(Along(Forward, WasDown, -Times(Forward, WasDown)), LegPoint{0.0, 1.0, 0.0});
	const LegPoint Bend = Along(Out, Ahead, (std::max)(0.0, 2.0 - Long(Out)));
	OutBend = OneLong(Along(Bend, NowDown, -Times(Bend, NowDown)), Ahead);
	const double Reach = FootClamp(Long(Minus(Ankle, Was.Hip)), std::fabs(Upper - Lower) + 1e-3, (Upper + Lower) * 0.9995);
	const double Cos = FootClamp((Upper * Upper + Reach * Reach - Lower * Lower) / (std::max)(2.0 * Upper * Reach, 1e-9), -1.0, 1.0);
	Leg Now;
	Now.Hip = Was.Hip;
	Now.Knee = Along(Along(Was.Hip, NowDown, Upper * Cos), OutBend, Upper * std::sqrt(1.0 - Cos * Cos));
	Now.Ankle = Along(Was.Hip, NowDown, Reach);
	return Now;
}
} // namespace TD::Cast
