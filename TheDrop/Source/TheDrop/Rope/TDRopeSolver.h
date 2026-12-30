// THE DROP - engine-agnostic single-rope (SRT) solver. Plain C++17, SI units (m, kg, s, N).
// No Unreal headers: the UE wrapper (TDRopeComponent) converts cm <-> m at the boundary.
#pragma once

#include <cstdint>
#include <vector>

namespace TD::Rope
{
struct Vec3
{
	double X = 0.0;
	double Y = 0.0;
	double Z = 0.0;

	constexpr Vec3() = default;
	constexpr Vec3(double InX, double InY, double InZ) : X(InX), Y(InY), Z(InZ) {}

	constexpr Vec3 operator+(const Vec3& O) const { return Vec3(X + O.X, Y + O.Y, Z + O.Z); }
	constexpr Vec3 operator-(const Vec3& O) const { return Vec3(X - O.X, Y - O.Y, Z - O.Z); }
	constexpr Vec3 operator*(double S) const { return Vec3(X * S, Y * S, Z * S); }
	constexpr Vec3 operator/(double S) const { return Vec3(X / S, Y / S, Z / S); }
	constexpr Vec3 operator-() const { return Vec3(-X, -Y, -Z); }
	Vec3& operator+=(const Vec3& O) { X += O.X; Y += O.Y; Z += O.Z; return *this; }
	Vec3& operator-=(const Vec3& O) { X -= O.X; Y -= O.Y; Z -= O.Z; return *this; }
};

constexpr double Dot(const Vec3& A, const Vec3& B) { return A.X * B.X + A.Y * B.Y + A.Z * B.Z; }
double Length(const Vec3& V);
Vec3 SafeNormal(const Vec3& V, const Vec3& Fallback = Vec3(0.0, 0.0, -1.0));
constexpr Vec3 Lerp(const Vec3& A, const Vec3& B, double T) { return A + (B - A) * T; }

// Tuning. Defaults: 85 kg caver with gear on 10.5 mm EN 1891 type A static rope.
struct RopeParams
{
	double MassKg = 85.0;
	double Gravity = 9.81;
	double StiffnessEA = 25000.0;        // N per unit strain (~3.3 % stretch at 85 kg)
	double DampingRatio = 0.2;           // internal rope damping (fraction of critical)
	double LockForce = 3000.0;           // N, descender hold force at Feed = 0
	double MinHoldForce = 150.0;         // N, descender hold force at Feed = 1
	double DeviceViscous = 220.0;        // N per (m/s) of rope sliding: makes speed follow Feed
	double MaxFeedSpeed = 3.0;           // m/s, device heat limit
	double HandFeedSpeed = 0.4;          // m/s at Feed = 1: unweighted, the brake hand pushes rope through the device
	double HandFeedMaxTension = 0.25;    // x body weight: below this the rope is too slack to slide on its own
	double HandFeedMaxSlackM = 0.4;      // hand-fed slack stops this far past the straight-line length: you feed what
	                                     // you need to step over, not a loop to fall onto (that was a 5 kN catch)
	double AscendRate = 1.2;             // m/s at which a queued ascend stroke takes in rope
	double AscendBlockTension = 1.35;    // x body weight, averaged over ~0.3 s: above this you cannot stand up in the
	                                     // foot loop (body jammed under a roof), so strokes are refused. Averaged so the
	                                     // normal bounce of a stroke on a short, stiff rope doesn't count
	double MinAscendClearance = 0.5;     // m: no strokes closer than this to the anchor or the edge above
	double RockFriction = 0.25;          // capstan mu, rope on rock (wraps)
	double DeviationFriction = 0.12;     // capstan mu, rope through a deviation karabiner
	double RopeRadius = 0.005;           // m, wrap points sit this far off the rock
	double SubstepHz = 240.0;
	double MaxFrameDt = 0.1;             // longer frames are clamped (no spiral of death)
	double ContactSkin = 0.03;           // m, ray start skipped after a rope point (no wrap chains)
	double ClimberClearance = 0.20;      // m, ray end skipped before the climber (body holds rope off)
	double UnwrapHysteresisRad = 0.035;  // bend must reverse by ~2 deg before unwrapping
	double AbrasionEnergyToFail = 150000.0; // J of tension x slide on a sharpness-1 edge to cut through.
	                                     // Every edge is sharpness 1 until physical materials set it, so this is
	                                     // generous: a rope survives a few full ascents over a hard edge.
	double AirDensity = 1.2;             // kg/m^3
	double DragArea = 0.5;               // m^2, Cd x A of a caver in a harness (~0.4 upright, ~0.8 spread out):
	                                     // terminal velocity about 53 m/s, like a skydiver's
	double SwingDamping = 12.0;          // N per m/s across the rope while it holds you: the body, the rope's bend and
	                                     // the air take a hanging swing down in roughly 15 s
	double RebelayLoopSlack = 0.5;       // m of spare rope a rigger leaves in a rebelay loop: enough to pass the knot,
	                                     // small enough that changing ropes there doesn't drop you far
	double RopeLength = 0.0;             // m of rope from the top anchor to its end; 0 = no end
	double KnotLength = 0.8;             // m a rebelay's figure-8 on a bight ties up (its loop's slack is counted apart)
	double StopperKnotLength = 0.3;      // m the stopper knot at the end ties up
	bool bStopperKnot = true;            // the end is knotted: it jams in the descender instead of running out of it
	double MinRopeLength = 0.05;         // m
	double MinCatchFall = 0.2;           // m of slack fall before a catch is reported
	int MaxPoints = 64;
};

struct RayHit
{
	Vec3 Point;
	Vec3 Normal;
	double Sharpness = 1.0;              // 0 = smooth/rounded, 1 = sharp limestone/steel edge
};

class ICollisionQuery
{
public:
	virtual ~ICollisionQuery() = default;
	// First blocking hit on the segment From -> To. Return false if clear. Hits from inside a solid
	// should be ignored (return false), as UE line traces do.
	virtual bool Raycast(const Vec3& From, const Vec3& To, RayHit& OutHit) const = 0;
};

struct CatchEvent
{
	double PeakForce = 0.0;   // N at the climber
	double FallFactor = 0.0;  // slack fall distance / rope length in play
	double FallDistance = 0.0;
	double RopeLength = 0.0;
};

class IRopeListener
{
public:
	virtual ~IRopeListener() = default;
	virtual void OnCatch(const CatchEvent&) {}
	// Fired each time a contact's damage crosses another 5 %.
	virtual void OnContactDamage(int, double) {}
	// The rappel reached the end of the rope: the stopper knot jammed in the descender (true), or the end ran out of
	// it and the climber is off the rope (false).
	virtual void OnRopeEnd(bool) {}
	// A knot that joins two ropes: the descender has run up against it (true), or the ascenders have come up under it.
	virtual void OnJoint(bool) {}
};

enum class PointKind : std::uint8_t
{
	Anchor,
	Deviation,
	Wrap
};

struct RopePoint
{
	Vec3 Position;
	Vec3 Normal;
	Vec3 InsideDir;          // wraps: bend direction at creation (points into the rock)
	PointKind Kind = PointKind::Anchor;
	double Sharpness = 1.0;
	double Damage = 0.0;     // 0..1
	double Tension = 0.0;    // N, mean rope tension across this point
	double Load = 0.0;       // N, force the rope puts on this point
	double BendAngle = 0.0;  // rad
	double CumLength = 0.0;  // m, geometric length from the anchor to this point
	double MaterialCoord = 0.0; // m of unstretched rope from the anchor (abrasion tracking)
	int DamageStep = 0;
};

class RopeSolver
{
public:
	explicit RopeSolver(const RopeParams& InParams = RopeParams());

	void SetParams(const RopeParams& InParams);
	const RopeParams& GetParams() const { return Params; }
	void SetCollision(const ICollisionQuery* InQuery) { Collision = InQuery; }
	void SetListener(IRopeListener* InListener) { Listener = InListener; }

	void ClipIn(const Vec3& AnchorPos, double PaidOutLength);
	void ClipOut();
	bool IsClippedIn() const { return bClipped; }

	void SetFeed(double Feed01);
	double GetFeed() const { return Feed; }
	// He stands on his feet, though the rope still pulls at him (a long one stays stretched when he lands): with the brake off his hand
	// draws rope through until it hangs slack.
	void SetStanding(bool bInStanding) { bStanding = bInStanding; }
	bool AscendStep(double Meters);
	// Re-anchors at a rebelay below the current anchor. The pitch above (its anchor, deviations and wraps, and its rope
	// down to the knot plus the loop's slack) is kept, so the climber can change back onto it on the way up.
	void AddRebelay(const Vec3& Pos);
	void PassDeviation(const Vec3& Pos);
	// On the way up at a rebelay knot: the climber changes onto the pitch above. False if there is none.
	bool PassRebelayUp();
	// On the way up at a lip: over the edge the rope bends round (the newest wrap, plus any further wraps within
	// LipDepthM of it, like a slab's bottom and top edges), still on the rope. Where the rope runs back across a ledge
	// the climber stands on it, OverM past the edge and UpM above it (the body's height); where it runs on up a face
	// the climber hangs OverM above the edge. False with no edge there. OutOnLedge says which. On a ledge the rope is
	// left LedgeSlackM slack: the weight is on the feet.
	static constexpr double LedgeSlackM = 0.1;
	bool PassLipUp(double OverM, double UpM, bool& OutOnLedge, double LipDepthM = 1.5);
	// The rope from the anchor to where the climber now is, plus SlackM: after the climber has been put somewhere
	// new (over a lip, the body moved out of something it landed in), so it isn't left stretched. Clipped in only.
	void SlackenFromHere(double SlackM);
	// The same, keeping the rope's present strain (so the tension doesn't jump): for a climber still hanging.
	void KeepStrainFromHere();
	// On the way up at a deviation: the rope is unclipped from it, so it no longer runs through that point.
	bool RemoveDeviation(const Vec3& Pos, double Tolerance);
	int GetPitchesAbove() const { return static_cast<int>(UpperPitches.size()); }
	// Those pitches as they were left, the top one first: what the rope runs through, and the metres of it from its anchor to the rebelay below.
	const std::vector<RopePoint>& GetPointsAbove(int Which) const { return UpperPitches[static_cast<std::size_t>(Which)].Points; }
	double GetLengthAbove(int Which) const { return UpperPitches[static_cast<std::size_t>(Which)].RestLength; }

	// Ropes tied to each other for a drop longer than one of them: a knot that many metres of rope below the top
	// anchor, one number each, the nearest first. The descender runs up against it and jams, the ascenders come up
	// under it and stop; past it only as below (TDRigging has the steps). A rebelay tied where the knot is takes it
	// into its loop, and then there is nothing to pass.
	static constexpr double JointGapM = 0.04;      // as near as a device gets
	void SetJoints(const std::vector<double>& FromTopM);
	double GetJointBelow() const;                   // m of rope from the climber down to the next one; very large: none
	double GetJointAbove() const;                   // and up to the last one on this pitch
	int GetJointsPassed() const { return JointsPassed; }
	bool IsAtJoint() const { return bAtJoint; }
	bool PassJointDown(double BelowM);              // sits down on the descender this far under it
	bool PassJointUp(double AboveM);                // stands up with both ascenders over it

	void SetClimberState(const Vec3& Pos, const Vec3& Vel);
	// Engine-resolved contact (feet/body on the wall). Lasts until the end of the next Step().
	void ApplyContact(const Vec3& Normal, double Friction);
	void SetExternalForce(const Vec3& ForceN) { ExternalForce = ForceN; }

	// Advances by FrameDt using fixed substeps. Returns the number of substeps run.
	int Step(double FrameDt);

	const Vec3& GetPosition() const { return Pos; }
	const Vec3& GetVelocity() const { return Vel; }
	double GetTension() const { return Tension; }
	double GetAnchorLoad() const { return AnchorLoad; }
	double GetFeedSpeed() const { return FeedSpeed; }       // m/s, + paying out, - taking in
	double GetPaidOutLength() const { return RestLength; }  // unstretched m from active anchor
	// m of rope still below the descender: the rope's length less every pitch above, the knots and the stopper knot.
	// Very large when the rope has no end (RopeLength 0).
	double GetRopeLeft() const;
	bool IsAtRopeEnd() const { return bAtEnd; }
	double GetGeometricLength() const;
	bool IsSlack() const { return bSlack; }
	const std::vector<RopePoint>& GetPoints() const { return Points; }
	int GetContactCount() const;                           // wraps + deviations
	double GetMaxContactDamage() const;
	double GetTotalDamage() const;
	int GetWrapEvents() const { return WrapEvents; }
	int GetUnwrapEvents() const { return UnwrapEvents; }

	// Polyline anchor -> pass points -> climber, with parabolic sag on slack spans.
	void GetRopePoints(std::vector<Vec3>& Out, int SamplesPerSpan) const;

private:
	struct Contact
	{
		Vec3 Normal;
		double Friction = 0.0;
	};

	void Substep(double H, const Vec3& PrevPos);
	void UpdateWraps(const Vec3& PrevPos);
	bool SegmentBlocked(const Vec3& A, const Vec3& B, RayHit& OutHit) const;
	void RebuildCache();
	void UpdateCapstanAndAbrasion();
	void ResetFallTracking();
	double HoldForce() const;
	double FixedLength() const;
	double RopeToHim() const;          // m of rope from the top anchor to the climber, knots and loops included
	void CountJoints();

	RopeParams Params;
	const ICollisionQuery* Collision = nullptr;
	IRopeListener* Listener = nullptr;

	struct Pitch
	{
		std::vector<RopePoint> Points;
		double RestLength = 0.0;   // unstretched rope from its anchor down to the rebelay knot below it, loop included
	};

	std::vector<RopePoint> Points;
	std::vector<Pitch> UpperPitches;   // pitches above the active one, nearest last
	std::vector<Contact> Contacts;
	Vec3 Pos;
	Vec3 Vel;
	Vec3 ExternalForce;
	double RestLength = 0.0;
	double Feed = 0.0;
	bool bStanding = false;
	double FeedSpeed = 0.0;
	double PendingAscend = 0.0;
	double PendingLower = 0.0;      // m still to go down while sitting back under a joining knot
	std::vector<double> Joints;     // m of rope from the top anchor, the nearest first
	int JointsPassed = 0;
	bool bAtJoint = false;
	double Tension = 0.0;
	double TensionSmoothed = 0.0;   // ~0.3 s average: what the body feels when deciding whether it can stand up
	double AnchorLoad = 0.0;
	double Strain = 0.0;
	double Accumulator = 0.0;
	double RetiredDamageSum = 0.0;
	double RetiredDamageMax = 0.0;
	bool bClipped = false;
	bool bAtEnd = false;            // the stopper knot is jammed in the descender
	double KnotsUsed = 0.0;         // m of rope tied up in rebelay knots
	bool bSlack = false;
	bool bCatching = false;
	double FallTopZ = 0.0;
	double CatchPeak = 0.0;
	double CatchFall = 0.0;
	double CatchLength = 0.0;
	int WrapEvents = 0;
	int UnwrapEvents = 0;
};
} // namespace TD::Rope
