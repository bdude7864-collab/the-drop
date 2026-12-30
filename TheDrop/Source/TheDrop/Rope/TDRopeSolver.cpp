// THE DROP - engine-agnostic single-rope (SRT) solver. See TDRopeSolver.h and Rope/ROPE_README.md.
#include "TDRopeSolver.h"

#include <algorithm>
#include <cstddef>
#include <cmath>

namespace TD::Rope
{
namespace SolverDetail
{
constexpr double Tiny = 1e-9;

inline double Clamp01(double V) { return V < 0.0 ? 0.0 : (V > 1.0 ? 1.0 : V); }
inline bool IsFiniteVec(const Vec3& V) { return std::isfinite(V.X) && std::isfinite(V.Y) && std::isfinite(V.Z); }
inline double AngleBetween(const Vec3& A, const Vec3& B)
{
	const double C = Dot(A, B);
	return std::acos(C < -1.0 ? -1.0 : (C > 1.0 ? 1.0 : C));
}
} // namespace SolverDetail

double Length(const Vec3& V) { return std::sqrt(Dot(V, V)); }

Vec3 SafeNormal(const Vec3& V, const Vec3& Fallback)
{
	const double L = Length(V);
	return L > SolverDetail::Tiny ? V / L : Fallback;
}

RopeSolver::RopeSolver(const RopeParams& InParams) : Params(InParams)
{
	Points.reserve(16);
	Contacts.reserve(4);
}

void RopeSolver::SetParams(const RopeParams& InParams)
{
	Params = InParams;
	if (!(Params.SubstepHz >= 30.0)) { Params.SubstepHz = 240.0; }
	if (!(Params.MassKg > 1.0)) { Params.MassKg = 1.0; }
	if (!(Params.StiffnessEA > 100.0)) { Params.StiffnessEA = 100.0; }
	if (Params.MaxPoints < 2) { Params.MaxPoints = 2; }
}

void RopeSolver::ClipIn(const Vec3& AnchorPos, double PaidOutLength)
{
	Points.clear();
	UpperPitches.clear();
	TensionSmoothed = 0.0;
	RopePoint A;
	A.Position = AnchorPos;
	A.Kind = PointKind::Anchor;
	Points.push_back(A);
	RestLength = (std::max)(Params.MinRopeLength, PaidOutLength);
	bClipped = true;
	bAtEnd = false;
	KnotsUsed = 0.0;
	PendingAscend = 0.0;
	PendingLower = 0.0;
	CountJoints();
	FeedSpeed = 0.0;
	Accumulator = 0.0;
	RebuildCache();
	ResetFallTracking();
}

void RopeSolver::ClipOut()
{
	bClipped = false;
	for (const Pitch& Up : UpperPitches)
	{
		for (const RopePoint& P : Up.Points)
		{
			RetiredDamageSum += P.Damage;
			RetiredDamageMax = (std::max)(RetiredDamageMax, P.Damage);
		}
	}
	UpperPitches.clear();
	for (const RopePoint& P : Points)
	{
		RetiredDamageSum += P.Damage;
		RetiredDamageMax = (std::max)(RetiredDamageMax, P.Damage);
	}
	Points.clear();
	Tension = 0.0;
	TensionSmoothed = 0.0;
	AnchorLoad = 0.0;
	FeedSpeed = 0.0;
	PendingAscend = 0.0;
	bCatching = false;
}

void RopeSolver::SetFeed(double Feed01) { Feed = SolverDetail::Clamp01(Feed01); }

bool RopeSolver::AscendStep(double Meters)
{
	if (!bClipped || !(Meters > 0.0)) { return false; }
	const double Weight = Params.MassKg * Params.Gravity;
	if (TensionSmoothed > Params.AscendBlockTension * Weight) { return false; }  // cannot stand up
	if (!Points.empty() && Length(Pos - Points.back().Position) < Params.MinAscendClearance) { return false; }
	// The rope runs down from the harness (standing on a ledge above the anchor or edge): nothing to climb, and each
	// stroke would only drag the body into the ground and spike the tension.
	if (!Points.empty() && Points.back().Position.Z < Pos.Z - 0.1) { return false; }
	PendingAscend += Meters;
	return true;
}

void RopeSolver::AddRebelay(const Vec3& RebelayPos)
{
	if (!bClipped) { return; }
	// The pitch above stays rigged: its rope reaches the climber's harness, now at the knot, plus the loop's slack.
	Pitch Up;
	Up.Points = Points;
	Up.RestLength = RestLength + Params.RebelayLoopSlack;
	UpperPitches.push_back(Up);
	KnotsUsed += Params.KnotLength;
	const double KeepStrain = Strain;
	Points.clear();
	RopePoint A;
	A.Position = RebelayPos;
	A.Kind = PointKind::Anchor;
	Points.push_back(A);
	RebuildCache();
	RestLength = (std::max)(Params.MinRopeLength, Length(Pos - RebelayPos) / (1.0 + KeepStrain));
	CountJoints();
	ResetFallTracking();
}

double RopeSolver::GetRopeLeft() const
{
	if (!(Params.RopeLength > 0.0)) { return 1e9; }
	double Used = RestLength + KnotsUsed + (Params.bStopperKnot ? Params.StopperKnotLength : 0.0);
	for (const Pitch& Up : UpperPitches) { Used += Up.RestLength; }
	return Params.RopeLength - Used;
}

// Of the rebelay knots only those above him: one that he has passed on the way up lies below, and is still tied.
double RopeSolver::RopeToHim() const
{
	double Used = RestLength + Params.KnotLength * static_cast<double>(UpperPitches.size());
	for (const Pitch& Up : UpperPitches) { Used += Up.RestLength; }
	return Used;
}

void RopeSolver::SetJoints(const std::vector<double>& FromTopM)
{
	Joints = FromTopM;
	std::sort(Joints.begin(), Joints.end());
	CountJoints();
}

void RopeSolver::CountJoints()
{
	const double Used = RopeToHim();
	JointsPassed = 0;
	for (const double J : Joints) { JointsPassed += J < Used ? 1 : 0; }
	bAtJoint = false;
}

double RopeSolver::GetJointBelow() const
{
	return JointsPassed < static_cast<int>(Joints.size()) ? Joints[static_cast<size_t>(JointsPassed)] - RopeToHim() : 1e9;
}

double RopeSolver::GetJointAbove() const
{
	if (JointsPassed <= 0) { return 1e9; }
	const double Up = RopeToHim() - Joints[static_cast<size_t>(JointsPassed - 1)];
	return Up <= RestLength ? Up : 1e9;      // further up than this pitch's own anchor: in a loop, or on the pitch above
}

bool RopeSolver::PassJointDown(double BelowM)
{
	const double Down = GetJointBelow();
	if (!bClipped || Down > 1.5) { return false; }
	++JointsPassed;
	bAtJoint = false;
	PendingAscend = 0.0;
	PendingLower = (std::max)(0.0, Down) + (std::max)(0.0, BelowM);
	return true;
}

bool RopeSolver::PassJointUp(double AboveM)
{
	const double Up = GetJointAbove();
	if (!bClipped || Up > 1.5) { return false; }
	--JointsPassed;
	bAtJoint = false;
	PendingLower = 0.0;
	PendingAscend = (std::max)(0.0, Up) + (std::max)(0.0, AboveM);
	return true;
}

bool RopeSolver::PassLipUp(double OverM, double UpM, bool& OutOnLedge, double LipDepthM)
{
	OutOnLedge = false;
	if (!bClipped || Points.size() < 2 || Points.back().Kind != PointKind::Wrap) { return false; }
	const Vec3 First = Points.back().Position;
	size_t Pop = 1;
	while (Points.size() > Pop + 1 && Points[Points.size() - 1 - Pop].Kind == PointKind::Wrap &&
		Length(Points[Points.size() - 1 - Pop].Position - First) <= LipDepthM)
	{
		++Pop;
	}
	const RopePoint W = Points[Points.size() - Pop];          // the outermost edge of the lip
	const Vec3 Next = Points[Points.size() - 1 - Pop].Position;
	const Vec3 Dir = SafeNormal(Next - W.Position, Vec3(0.0, 0.0, 1.0));
	const Vec3 Flat(Dir.X, Dir.Y, 0.0);
	OutOnLedge = Dir.Z < 0.7 && Length(Flat) > 1e-3;
	for (size_t K = 0; K < Pop; ++K)
	{
		RetiredDamageSum += Points.back().Damage;
		RetiredDamageMax = (std::max)(RetiredDamageMax, Points.back().Damage);
		Points.pop_back();
	}
	RebuildCache();
	Pos = OutOnLedge ? W.Position + SafeNormal(Flat, Vec3()) * OverM + Vec3(0.0, 0.0, UpM) : W.Position + Dir * OverM;
	Vel = Vec3();
	// On a ledge the weight goes onto the feet: the rope from there to the anchor is left just slack, or an anchor close
	// behind the edge (and below the harness) would hold the climber down on the ledge, weighted, unable to unclip.
	// Still on the face (no ledge), the strain carries over so the tension doesn't jump.
	RestLength = (std::max)(Params.MinRopeLength, OutOnLedge ? GetGeometricLength() + LedgeSlackM : GetGeometricLength() / (1.0 + Strain));
	PendingAscend = 0.0;
	ResetFallTracking();
	return true;
}

void RopeSolver::SlackenFromHere(double SlackM)
{
	if (!bClipped) { return; }
	RestLength = (std::max)(Params.MinRopeLength, GetGeometricLength() + (std::max)(0.0, SlackM));
	ResetFallTracking();
}

void RopeSolver::KeepStrainFromHere()
{
	if (!bClipped) { return; }
	RestLength = (std::max)(Params.MinRopeLength, GetGeometricLength() / (1.0 + Strain));
}

bool RopeSolver::PassRebelayUp()
{
	if (!bClipped || UpperPitches.empty()) { return false; }
	for (const RopePoint& P : Points)
	{
		RetiredDamageSum += P.Damage;
		RetiredDamageMax = (std::max)(RetiredDamageMax, P.Damage);
	}
	Points = UpperPitches.back().Points;
	RestLength = (std::max)(Params.MinRopeLength, UpperPitches.back().RestLength);
	UpperPitches.pop_back();
	RebuildCache();
	CountJoints();
	ResetFallTracking();
	return true;
}

bool RopeSolver::RemoveDeviation(const Vec3& DevPos, double Tolerance)
{
	if (!bClipped) { return false; }
	for (size_t I = Points.size(); I-- > 1;)
	{
		if (Points[I].Kind != PointKind::Deviation || Length(Points[I].Position - DevPos) > Tolerance) { continue; }
		const double OldGeo = GetGeometricLength();
		RetiredDamageSum += Points[I].Damage;
		RetiredDamageMax = (std::max)(RetiredDamageMax, Points[I].Damage);
		Points.erase(Points.begin() + static_cast<std::ptrdiff_t>(I));
		RebuildCache();
		// Keep the strain (and so the tension) continuous: the straighter path is shorter.
		if (OldGeo > SolverDetail::Tiny)
		{
			RestLength = (std::max)(Params.MinRopeLength, RestLength * GetGeometricLength() / OldGeo);
		}
		return true;
	}
	return false;
}

void RopeSolver::PassDeviation(const Vec3& DevPos)
{
	if (!bClipped || static_cast<int>(Points.size()) >= Params.MaxPoints) { return; }
	const double OldGeo = GetGeometricLength();
	RopePoint D;
	D.Position = DevPos;
	D.Kind = PointKind::Deviation;
	Points.push_back(D);
	RebuildCache();
	// Keep the strain (and so the tension) continuous: the redirect lengthens the path.
	if (OldGeo > SolverDetail::Tiny)
	{
		RestLength = (std::max)(Params.MinRopeLength, RestLength * GetGeometricLength() / OldGeo);
	}
}

void RopeSolver::SetClimberState(const Vec3& InPos, const Vec3& InVel)
{
	if (SolverDetail::IsFiniteVec(InPos)) { Pos = InPos; }
	if (SolverDetail::IsFiniteVec(InVel)) { Vel = InVel; }
}

void RopeSolver::ApplyContact(const Vec3& Normal, double Friction)
{
	const Vec3 N = SafeNormal(Normal, Vec3(0.0, 0.0, 1.0));
	const double Vn = Dot(Vel, N);
	if (Vn < 0.0) { Vel -= N * Vn; }
	if (Contacts.size() < 8)
	{
		Contact C;
		C.Normal = N;
		C.Friction = (std::max)(0.0, Friction);
		Contacts.push_back(C);
	}
}

double RopeSolver::FixedLength() const { return Points.empty() ? 0.0 : Points.back().CumLength; }

double RopeSolver::GetGeometricLength() const
{
	if (Points.empty()) { return 0.0; }
	return FixedLength() + Length(Pos - Points.back().Position);
}

int RopeSolver::GetContactCount() const { return Points.empty() ? 0 : static_cast<int>(Points.size()) - 1; }

double RopeSolver::GetMaxContactDamage() const
{
	double M = RetiredDamageMax;
	for (const RopePoint& P : Points) { M = (std::max)(M, P.Damage); }
	for (const Pitch& Up : UpperPitches)
	{
		for (const RopePoint& P : Up.Points) { M = (std::max)(M, P.Damage); }
	}
	return M;
}

double RopeSolver::GetTotalDamage() const
{
	double S = RetiredDamageSum;
	for (const RopePoint& P : Points) { S += P.Damage; }
	for (const Pitch& Up : UpperPitches)
	{
		for (const RopePoint& P : Up.Points) { S += P.Damage; }
	}
	return S;
}

double RopeSolver::HoldForce() const
{
	return Params.LockForce + (Params.MinHoldForce - Params.LockForce) * Feed;
}

void RopeSolver::RebuildCache()
{
	double Cum = 0.0;
	for (size_t I = 0; I < Points.size(); ++I)
	{
		if (I > 0) { Cum += Length(Points[I].Position - Points[I - 1].Position); }
		Points[I].CumLength = Cum;
	}
}

void RopeSolver::ResetFallTracking()
{
	bSlack = GetGeometricLength() <= RestLength;
	FallTopZ = Pos.Z;
	bCatching = false;
	CatchPeak = 0.0;
}

int RopeSolver::Step(double FrameDt)
{
	if (!bClipped || !(FrameDt > 0.0))
	{
		Contacts.clear();
		return 0;
	}
	const double H = 1.0 / Params.SubstepHz;
	const int MaxSteps = static_cast<int>(std::ceil(Params.MaxFrameDt * Params.SubstepHz)) + 1;
	Accumulator += (std::min)(FrameDt, Params.MaxFrameDt);
	int Count = 0;
	while (Accumulator >= H - 1e-12 && Count < MaxSteps)
	{
		const Vec3 PrevPos = Pos;
		Substep(H, PrevPos);
		Accumulator -= H;
		++Count;
		if (!bClipped) { break; }
	}
	if (Count >= MaxSteps) { Accumulator = 0.0; }
	Contacts.clear();
	return Count;
}

void RopeSolver::Substep(double H, const Vec3& PrevPos)
{
	const RopeParams& P = Params;
	const double Weight = P.MassKg * P.Gravity;

	// 1. Ascend strokes take rope in through the jammers at a finite rate (no tension spikes).
	double DeltaRest = 0.0;
	if (PendingAscend > 0.0 && (TensionSmoothed > P.AscendBlockTension * Weight ||
	                            Length(Pos - Points.back().Position) < P.MinAscendClearance))
	{
		PendingAscend = 0.0;   // body blocked or at the top: the stroke goes nowhere
	}
	if (PendingAscend > 0.0)
	{
		// under a joining knot the upper ascender stops
		const double D = (std::max)(0.0, (std::min)((std::min)(PendingAscend, P.AscendRate * H), GetJointAbove() - JointGapM));
		PendingAscend = GetJointAbove() - D <= JointGapM + 1e-6 ? 0.0 : PendingAscend - D;
		if (PendingAscend == 0.0 && GetJointAbove() - D <= JointGapM + 1e-6 && !bAtJoint)
		{
			bAtJoint = true;
			if (Listener) { Listener->OnJoint(false); }
		}
		const double NewRest = (std::max)(P.MinRopeLength, RestLength - D);
		DeltaRest = NewRest - RestLength;
		RestLength = NewRest;
	}

	// 2. Geometry of the loaded (last) span.
	const Vec3 LastPoint = Points.back().Position;
	const Vec3 ToClimber = Pos - LastPoint;
	const double LastSpan = Length(ToClimber);
	const Vec3 U = LastSpan > SolverDetail::Tiny ? ToClimber / LastSpan : Vec3(0.0, 0.0, -1.0);
	const double Geo = FixedLength() + LastSpan;

	// 3. Static rope stretch: T = EA * strain. Rope only pulls.
	double Ext = Geo - RestLength;
	double Elastic = Ext > 0.0 ? P.StiffnessEA * Ext / RestLength : 0.0;

	// 4. Descender: slips when tension exceeds the hold force. Implicit (linearised) slip so the
	//    elastic tension lands on HoldForce + DeviceViscous * slideSpeed; capped at MaxFeedSpeed.
	FeedSpeed = DeltaRest / H;
	if (PendingLower > 0.0)
	{
		// sitting back onto the descender under a joining knot, foot by foot out of the footloop
		const double D = (std::min)(PendingLower, 0.35 * H);
		PendingLower -= D;
		RestLength += D;
		FeedSpeed = D / H;
		Ext = Geo - RestLength;
		Elastic = Ext > 0.0 ? P.StiffnessEA * Ext / RestLength : 0.0;
	}
	else if (DeltaRest == 0.0)
	{
		const double ToJoint = GetJointBelow() - JointGapM;
		const double Hold = HoldForce();
		const bool bByHand = Feed > 0.0 && (bStanding || Elastic < P.HandFeedMaxTension * Weight) && RestLength < Geo + P.HandFeedMaxSlackM;
		// (on the ground both hands are free for it: twice as fast)
		const double HandSlide = bByHand ? (std::max)(0.0, (std::min)(Feed * P.HandFeedSpeed * (bStanding ? 2.0 : 1.0) * H, (std::min)(GetRopeLeft(), ToJoint))) : 0.0;
		if (Elastic > Hold)
		{
			const double KL = P.StiffnessEA * Geo / (RestLength * RestLength);
			double Slide = (Elastic - Hold) / (P.DeviceViscous / H + KL);
			Slide = (std::min)(Slide, P.MaxFeedSpeed * H);
			const double Left = GetRopeLeft();
			if (Slide >= ToJoint && ToJoint < Left)
			{
				Slide = (std::max)(0.0, ToJoint);         // the knot between two ropes jams in the descender
				if (!bAtJoint)
				{
					bAtJoint = true;
					if (Listener) { Listener->OnJoint(true); }
				}
			}
			else if (Slide >= Left)
			{
				if (!P.bStopperKnot)
				{
					// the end runs out of the descender: nothing holds the climber any more
					if (Listener) { Listener->OnRopeEnd(false); }
					ClipOut();
					return;
				}
				Slide = (std::max)(0.0, Left);   // the stopper knot jams in the descender
				if (!bAtEnd)
				{
					bAtEnd = true;
					if (Listener) { Listener->OnRopeEnd(true); }
				}
			}
			if (bStanding) { Slide = (std::max)(Slide, HandSlide); }
			RestLength += Slide;
			FeedSpeed = Slide / H;
			Ext = Geo - RestLength;
			Elastic = Ext > 0.0 ? P.StiffnessEA * Ext / RestLength : 0.0;
		}
		else if (bByHand)
		{
			// Unweighted (standing at the top, about to go over the edge): nothing pulls rope through, so the brake
			// hand feeds it by hand. Without this you could not get far enough from the anchor to go over.
			RestLength += HandSlide;
			FeedSpeed = HandSlide / H;
			Ext = Geo - RestLength;
			Elastic = Ext > 0.0 ? P.StiffnessEA * Ext / RestLength : 0.0;
		}
	}

	// 5. Internal damping on the material strain rate (not on rope sliding through the device).
	double T = 0.0;
	if (Ext > 0.0)
	{
		const double K = P.StiffnessEA / RestLength;
		const double C = 2.0 * P.DampingRatio * std::sqrt(K * P.MassKg);
		const double Rate = Dot(Vel, U) - FeedSpeed;
		T = (std::max)(0.0, Elastic + C * Rate);
	}
	if (bAtEnd && GetRopeLeft() > 0.05) { bAtEnd = false; }   // climbed back up off the knot
	if (bAtJoint && GetJointBelow() > JointGapM + 0.02 && GetJointAbove() > JointGapM + 0.02) { bAtJoint = false; }
	Tension = T;
	TensionSmoothed += (T - TensionSmoothed) * (std::min)(1.0, H / 0.3);
	Strain = Ext > 0.0 ? Ext / RestLength : 0.0;

	// 6. Forces: gravity + rope + player/external + air, then engine contacts (normal + Coulomb friction).
	Vec3 F = Vec3(0.0, 0.0, -Weight) + ExternalForce - U * T;
	const double Speed2 = Dot(Vel, Vel);
	if (Speed2 > 1e-12)
	{
		F -= Vel * (0.5 * P.AirDensity * P.DragArea * std::sqrt(Speed2));   // quadratic drag
	}
	if (T > 0.0)
	{
		F -= (Vel - U * Dot(Vel, U)) * P.SwingDamping;                       // swing losses while the rope holds you
	}
	for (const Contact& Cn : Contacts)
	{
		const double Fn = Dot(F, Cn.Normal);
		if (Fn < 0.0)
		{
			F -= Cn.Normal * Fn;
			const double MaxFriction = Cn.Friction * (-Fn);
			const Vec3 Vt = Vel - Cn.Normal * Dot(Vel, Cn.Normal);
			const double Speed = Length(Vt);
			if (Speed > 1e-4)
			{
				const double Fr = (std::min)(MaxFriction, Speed * P.MassKg / H);
				F -= Vt / Speed * Fr;
			}
			else
			{
				const Vec3 Ft = F - Cn.Normal * Dot(F, Cn.Normal);
				const double FtLen = Length(Ft);
				F -= FtLen <= MaxFriction ? Ft : Ft / FtLen * MaxFriction;
			}
		}
		const double Vn = Dot(Vel, Cn.Normal);
		if (Vn < 0.0) { Vel -= Cn.Normal * Vn; }
	}

	// 7. Semi-implicit Euler.
	Vel += F * (H / P.MassKg);
	Pos += Vel * H;
	if (!SolverDetail::IsFiniteVec(Pos) || !SolverDetail::IsFiniteVec(Vel))
	{
		Pos = PrevPos;
		Vel = Vec3();
	}

	// 8. Falls: track slack, report the catch when the climber stops moving away.
	const bool bTautNow = Ext > 0.0;
	if (!bTautNow)
	{
		if (!bSlack) { FallTopZ = Pos.Z; }
		bSlack = true;
		FallTopZ = (std::max)(FallTopZ, Pos.Z);
		bCatching = false;
	}
	else
	{
		if (bSlack)
		{
			bSlack = false;
			const double FallDist = FallTopZ - Pos.Z;
			if (FallDist > P.MinCatchFall)
			{
				bCatching = true;
				CatchPeak = T;
				CatchFall = FallDist;
				CatchLength = RestLength;
			}
		}
		if (bCatching)
		{
			CatchPeak = (std::max)(CatchPeak, T);
			if (Dot(Vel, U) <= 0.0)
			{
				bCatching = false;
				if (Listener)
				{
					CatchEvent E;
					E.PeakForce = CatchPeak;
					E.FallDistance = CatchFall;
					E.RopeLength = CatchLength;
					E.FallFactor = CatchLength > SolverDetail::Tiny ? CatchFall / CatchLength : 0.0;
					Listener->OnCatch(E);
				}
			}
		}
	}

	// 9. Edge wrapping, then friction / anchor load / abrasion on the new geometry.
	UpdateWraps(PrevPos);
	UpdateCapstanAndAbrasion();
}

bool RopeSolver::SegmentBlocked(const Vec3& A, const Vec3& B, RayHit& OutHit) const
{
	if (!Collision) { return false; }
	const Vec3 D = B - A;
	const double Len = Length(D);
	if (Len <= Params.ContactSkin + Params.ClimberClearance + 1e-4) { return false; }
	const Vec3 Dir = D / Len;
	return Collision->Raycast(A + Dir * Params.ContactSkin, B - Dir * Params.ClimberClearance, OutHit);
}

void RopeSolver::UpdateWraps(const Vec3& PrevPos)
{
	if (!Collision || Points.empty()) { return; }
	const RopeParams& P = Params;

	// Unwrap the newest wrap: bend reversed by the hysteresis angle AND line of sight clear.
	if (Points.size() >= 2 && Points.back().Kind == PointKind::Wrap)
	{
		const RopePoint& W = Points.back();
		const Vec3& Before = Points[Points.size() - 2].Position;
		const Vec3 E = SafeNormal(W.Position - Before);
		const Vec3 Fd = SafeNormal(Pos - W.Position);
		const double Bend = Dot(Fd - E, W.InsideDir);
		RayHit Tmp;
		if (Bend < -std::sin(P.UnwrapHysteresisRad) && !SegmentBlocked(Before, Pos, Tmp))
		{
			RetiredDamageSum += W.Damage;
			RetiredDamageMax = (std::max)(RetiredDamageMax, W.Damage);
			Points.pop_back();
			++UnwrapEvents;
			RebuildCache();
			return;
		}
	}

	if (static_cast<int>(Points.size()) >= P.MaxPoints) { return; }
	const Vec3 Last = Points.back().Position;
	RayHit Hit;
	if (!SegmentBlocked(Last, Pos, Hit)) { return; }

	// Find the grazing line (the edge). Preferred: sweep from last substep's clear line.
	RayHit Tmp;
	if (!SegmentBlocked(Last, PrevPos, Tmp))
	{
		double Lo = 0.0;
		double Hi = 1.0;
		for (int I = 0; I < 12; ++I)
		{
			const double Mid = 0.5 * (Lo + Hi);
			RayHit Hm;
			if (SegmentBlocked(Last, Lerp(PrevPos, Pos, Mid), Hm)) { Hi = Mid; Hit = Hm; }
			else { Lo = Mid; }
		}
	}
	else
	{
		// No history (teleport / clip-in inside a wrap): lift the target along the hit normal
		// until the line clears, then take the hit at the boundary.
		const Vec3 N = SafeNormal(Hit.Normal, Vec3(0.0, 0.0, 1.0));
		const double Span = Length(Pos - Last);
		if (!SegmentBlocked(Last, Pos + N * Span, Tmp))
		{
			double Lo = 0.0;
			double Hi = 1.0;
			for (int I = 0; I < 14; ++I)
			{
				const double Mid = 0.5 * (Lo + Hi);
				RayHit Hm;
				if (SegmentBlocked(Last, Pos + N * (Span * Mid), Hm)) { Lo = Mid; Hit = Hm; }
				else { Hi = Mid; }
			}
		}
	}

	const Vec3 U1 = SafeNormal(Last - Hit.Point);
	const Vec3 U2 = SafeNormal(Pos - Hit.Point);
	const Vec3 N = SafeNormal(Hit.Normal, Vec3(0.0, 0.0, 1.0));
	const Vec3 In = U1 + U2;
	const double InLen = Length(In);
	const Vec3 InDir = InLen > 1e-6 ? In / InLen : -N;

	RopePoint W;
	W.Position = Hit.Point + N * P.RopeRadius - InDir * P.RopeRadius;
	W.Normal = N;
	W.InsideDir = InDir;
	W.Kind = PointKind::Wrap;
	W.Sharpness = SolverDetail::Clamp01(Hit.Sharpness);
	Points.push_back(W);
	RebuildCache();
	Points.back().MaterialCoord = Points.back().CumLength / (1.0 + Strain);
	++WrapEvents;
}

void RopeSolver::UpdateCapstanAndAbrasion()
{
	const RopeParams& P = Params;
	const size_t Count = Points.size();
	if (Count == 0) { return; }

	// Walk from the climber up: tension above = tension below * exp(-mu * theta).
	double Below = Tension;
	for (size_t I = Count - 1; I >= 1; --I)
	{
		RopePoint& Pt = Points[I];
		const Vec3 Next = (I + 1 < Count) ? Points[I + 1].Position : Pos;
		const Vec3 E = SafeNormal(Pt.Position - Points[I - 1].Position);
		const Vec3 Fd = SafeNormal(Next - Pt.Position);
		Pt.BendAngle = SolverDetail::AngleBetween(E, Fd);
		const double Mu = Pt.Kind == PointKind::Deviation ? P.DeviationFriction : P.RockFriction;
		const double Above = Below * std::exp(-Mu * Pt.BendAngle);
		Pt.Tension = 0.5 * (Below + Above);
		Pt.Load = Length(Fd * Below - E * Above);

		// Abrasion: rope slides over a fixed contact when the stretch of the rope above it changes
		// (bouncing, ascending yo-yo, catches). Feeding through the device does not move rope over
		// an edge above the device, only through the stretch it causes.
		const double Material = Pt.CumLength / (1.0 + Strain);
		const double Slide = std::fabs(Material - Pt.MaterialCoord);
		Pt.MaterialCoord = Material;
		if (Pt.Kind == PointKind::Wrap && Slide > 0.0 && Pt.Damage < 1.0)
		{
			Pt.Damage = (std::min)(1.0, Pt.Damage + Pt.Tension * Slide * Pt.Sharpness / P.AbrasionEnergyToFail);
			const int StepNow = static_cast<int>(Pt.Damage * 20.0);
			if (StepNow > Pt.DamageStep)
			{
				Pt.DamageStep = StepNow;
				if (Listener) { Listener->OnContactDamage(static_cast<int>(I), Pt.Damage); }
			}
		}
		Below = Above;
	}
	AnchorLoad = Below;
	Points[0].Tension = Below;
	Points[0].Load = Below;
}

void RopeSolver::GetRopePoints(std::vector<Vec3>& Out, int SamplesPerSpan) const
{
	Out.clear();
	if (!bClipped || Points.empty()) { return; }
	const int Samples = (std::max)(1, SamplesPerSpan);
	const double Geo = GetGeometricLength();
	const double Excess = (std::max)(0.0, RestLength - Geo);
	Out.reserve(Points.size() * static_cast<size_t>(Samples) + 1);
	Out.push_back(Points[0].Position);
	const size_t SpanCount = Points.size();
	for (size_t I = 0; I < SpanCount; ++I)
	{
		const Vec3 A = Points[I].Position;
		const Vec3 B = (I + 1 < SpanCount) ? Points[I + 1].Position : Pos;
		const Vec3 Chord = B - A;
		const double C = Length(Chord);
		double Sag = 0.0;
		Vec3 SagDir(0.0, 0.0, -1.0);
		if (Excess > 0.0 && C > 1e-4 && Geo > 1e-4)
		{
			// Parabola: arc length ~= chord + 8 d^2 / (3 chord)  =>  d = sqrt(3 chord extra / 8).
			const double Extra = Excess * C / Geo;
			Sag = std::sqrt(3.0 * C * Extra / 8.0);
			const Vec3 Dir = Chord / C;
			const Vec3 Down(0.0, 0.0, -1.0);
			const Vec3 Perp = Down - Dir * Dot(Down, Dir);
			SagDir = Length(Perp) > 0.05 ? SafeNormal(Perp) : Vec3(1.0, 0.0, 0.0);
		}
		for (int S = 1; S <= Samples; ++S)
		{
			const double T = static_cast<double>(S) / static_cast<double>(Samples);
			Out.push_back(Lerp(A, B, T) + SagDir * (4.0 * Sag * T * (1.0 - T)));
		}
	}
}
} // namespace TD::Rope
