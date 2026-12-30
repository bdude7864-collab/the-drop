#include "TDAnchorMath.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission
{
namespace AnchorDetail
{
constexpr double DegPerRad = 57.29577951308232;
constexpr double Tiny = 1e-9;

struct Flat
{
	double X = 0.0;
	double Y = 0.0;
};

inline double AngleOf(double Cosine) { return std::acos(std::clamp(Cosine, -1.0, 1.0)) * DegPerRad; }

inline double Long(const Flat& V) { return std::sqrt(V.X * V.X + V.Y * V.Y); }

inline Flat Unit(const Flat& V)
{
	const double L = Long(V);
	return L > Tiny ? Flat{V.X / L, V.Y / L} : Flat{};
}
}  // namespace AnchorDetail

double LegFactor(double AngleDeg)
{
	// At 180 the legs pull straight against each other and nothing holds the load up: capped, so nobody divides by zero.
	const double Half = std::clamp(AngleDeg, 0.0, 179.0) * 0.5 / AnchorDetail::DegPerRad;
	return 1.0 / (2.0 * std::cos(Half));
}

MasterCheck CheckMaster(const Point3& A, const Point3& B, const Point3& At, const Point3& LipFrom, const Point3& LipTo,
	const MasterLimits& Limits)
{
	using namespace AnchorDetail;
	MasterCheck C;
	const Point3 ToA{A.X - At.X, A.Y - At.Y, A.Z - At.Z};
	const Point3 ToB{B.X - At.X, B.Y - At.Y, B.Z - At.Z};
	const double LegA = std::sqrt(ToA.X * ToA.X + ToA.Y * ToA.Y + ToA.Z * ToA.Z);
	const double LegB = std::sqrt(ToB.X * ToB.X + ToB.Y * ToB.Y + ToB.Z * ToB.Z);
	C.LongestLeg = (std::max)(LegA, LegB);
	C.AngleDeg = (LegA > Tiny && LegB > Tiny) ? AngleOf((ToA.X * ToB.X + ToA.Y * ToB.Y + ToA.Z * ToB.Z) / (LegA * LegB)) : 180.0;
	C.Factor = LegFactor(C.AngleDeg);

	// Over the ground from here on: the lip is lower than the knot, and what counts is where you stand.
	const Flat Lip{LipTo.X - LipFrom.X, LipTo.Y - LipFrom.Y};
	const double LipLong2 = Lip.X * Lip.X + Lip.Y * Lip.Y;
	const double Along = LipLong2 > Tiny
		? std::clamp(((At.X - LipFrom.X) * Lip.X + (At.Y - LipFrom.Y) * Lip.Y) / LipLong2, 0.0, 1.0) : 0.0;
	const Flat Pull{LipFrom.X + Lip.X * Along - At.X, LipFrom.Y + Lip.Y * Along - At.Y};
	C.ToEdge = Long(Pull);

	// The load pulls towards the lip; the two legs together pull along their middle line. They have to be opposite.
	const Flat UA = Unit({ToA.X, ToA.Y});
	const Flat UB = Unit({ToB.X, ToB.Y});
	const Flat Middle = Unit({UA.X + UB.X, UA.Y + UB.Y});
	const Flat PullDir = Unit(Pull);
	C.OffLineDeg = AngleOf(-(Middle.X * PullDir.X + Middle.Y * PullDir.Y));

	if (C.LongestLeg > Limits.MaxLeg) { C.Why = Reason::LegTooLong; }
	else if (C.AngleDeg > Limits.MaxAngleDeg) { C.Why = Reason::TooWide; }
	else if (C.ToEdge > Limits.MaxToEdge) { C.Why = Reason::TooFar; }
	else if (C.ToEdge < Limits.MinToEdge) { C.Why = Reason::TooClose; }
	else if (C.OffLineDeg > Limits.MaxOffLineDeg) { C.Why = Reason::NotTowardsEdge; }
	C.bOk = C.Why == Reason::None;
	return C;
}

const char* ReasonName(Reason R)
{
	switch (R)
	{
	case Reason::None: return "good";
	case Reason::LegTooLong: return "leg too long";
	case Reason::TooWide: return "too wide";
	case Reason::TooFar: return "too far from the edge";
	case Reason::TooClose: return "too close to the edge";
	case Reason::NotTowardsEdge: return "not towards the edge";
	}
	return "?";
}
}  // namespace TD::Mission
