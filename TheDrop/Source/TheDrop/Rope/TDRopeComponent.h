// THE DROP - UE 5.8 wrapper around TD::Rope::RopeSolver. Unreal units (cm) are converted to the
// solver's meters at this boundary only.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TDRopeSolver.h"
#include "TDRopeComponent.generated.h"

class UTDRopeComponent;
class UInstancedStaticMeshComponent;
class UStaticMeshComponent;
class UMaterialInterface;
class UStaticMesh;
class USoundBase;
class UAudioComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FTDRopeCaughtSignature, float, PeakForceNewtons, float, FallFactor);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FTDRopeDamageSignature, int32, ContactIndex, float, Damage01);
// The body hits rock while on the rope (a swing into the wall): speed into the surface, once per contact.
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FTDRopeImpactSignature, float, SpeedMetersPerSecond, FVector, Normal);
// The rappel reached the end of the rope: the stopper knot jammed in the descender (true), or the end ran out of it
// and let go of the climber (false).
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FTDRopeEndSignature, bool, bKnotHeld);

// Line traces for edge wrapping (ECC_Visibility, ignores the owning actor).
class FTDRopeTraceAdapter final : public TD::Rope::ICollisionQuery
{
public:
	const UTDRopeComponent* Component = nullptr;
	virtual bool Raycast(const TD::Rope::Vec3& From, const TD::Rope::Vec3& To, TD::Rope::RayHit& OutHit) const override;
};

// Forwards solver events to the Blueprint delegates.
class FTDRopeListenerAdapter final : public TD::Rope::IRopeListener
{
public:
	UTDRopeComponent* Component = nullptr;
	virtual void OnCatch(const TD::Rope::CatchEvent& Event) override;
	virtual void OnContactDamage(int ContactIndex, double Damage01) override;
	virtual void OnRopeEnd(bool bKnotHeld) override;
	virtual void OnJoint(bool bGoingDown) override;
};

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDRopeComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDRopeComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// --- Tuning (mirrors TD::Rope::RopeParams; SI units except where the name says Cm) ---
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="20", ClampMax="200"))
	float ClimberMassKg = 85.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="1000"))
	float StiffnessEANewtons = 25000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="0", ClampMax="1"))
	float DampingRatio = 0.2f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="0"))
	float LockForceNewtons = 3000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="0"))
	float MinHoldForceNewtons = 150.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="0"))
	float DeviceViscousNewtonsPerMps = 220.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="0", ClampMax="1"))
	float RockFrictionMu = 0.25f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="0", ClampMax="1"))
	float DeviationFrictionMu = 0.12f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="0.1", ClampMax="5"))
	float RopeRadiusCm = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="10"))
	float MaxFeedSpeedCmPerSec = 300.f;

	// The rope in the bag: its length from the top anchor to its end (rebelay knots and loops use some), and whether
	// its end is knotted. Rappel to the end and the knot jams in the descender; without one the end runs out of it.
	// 0 = a rope with no end.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="0", Units="cm"))
	float RopeLengthCm = 10000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope")
	bool bStopperKnot = true;

	// Rope still below the descender (very large for a rope with no end).
	UFUNCTION(BlueprintPure, Category="Rope")
	float GetRopeLeftCm() const;

	// Coulomb friction between the climber (boots/body) and the wall.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="0", ClampMax="2"))
	float WallFriction = 0.6f;

	// Walking pace while clipped in and standing on the ground (cm/s): on a ledge or the deck you walk on your legs;
	// the push force above only swings you or walks you along a wall. The rope still stops you when it comes tight.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="0"))
	float WalkWhileClippedCmS = 120.f;

	// Movement input (WASD) becomes a push force on the climber: pump swings, walk along the wall.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="0"))
	float InputPushForceNewtons = 250.f;

	// The visible rope: a chain of thin cylinders laid along GetRopePoints every frame while clipped in.
	// Body radius while hanging on the rope. A caver hangs with the harness about 20 cm off the rock (feet on the wall,
	// body upright), far closer than the walking capsule allows, so short rope spans (just below a rebelay) would read
	// too steep and too much tension. The walking size comes back on unclipping, as soon as there is room for it.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope|Body", meta=(ClampMin="10", ClampMax="60"))
	float OnRopeBodyRadiusCm = 20.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope|Visual")
	bool bDrawRopeMesh = true;

	// A unit cylinder (100 cm tall and wide, pivot at the centre). Defaults to /Engine/BasicShapes/Cylinder.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope|Visual")
	TObjectPtr<UStaticMesh> RopeSegmentMesh;

	// Defaults to /Game/TheDrop/Materials/M_TD_Rope when that asset exists.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope|Visual")
	TObjectPtr<UMaterialInterface> RopeMaterial;

	// Placeholder rope sounds (tools/make_rope_sounds.py); left empty, they load from /Game/TheDrop/Audio.
	// A karabiner gate snapping on clipping in and out.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope|Sound")
	TObjectPtr<USoundBase> ClipSound;

	// An ascender pushed up the rope and biting, once per stroke.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope|Sound")
	TObjectPtr<USoundBase> AscendSound;

	// Rope running through the descender: louder and higher the faster it runs.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope|Sound")
	TObjectPtr<USoundBase> DescendLoopSound;

	// Rope speed through the descender at which that sound is at full volume (m/s).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope|Sound", meta=(ClampMin="0.1"))
	float DescendFullVolumeSpeed = 1.5f;

	// Tension colours, anchor and wrap markers. Off by default now that the rope is drawn for real.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope|Debug")
	bool bDebugDraw = false;

	// --- Gameplay API ---
	UFUNCTION(BlueprintCallable, Category="Rope")
	void ClipIn(FVector AnchorWorld, float PaidOutLengthCm);
	// Re-measures the rope along its present path from the anchor to the climber and leaves SlackCm of slack: after
	// the climber has been put somewhere (a level that starts on rope, the body moved by a teleport).
	void SlackenFromHere(float SlackCm);

	UFUNCTION(BlueprintCallable, Category="Rope")
	void ClipOut();

	UFUNCTION(BlueprintCallable, Category="Rope")
	void SetFeed(float Feed01);

	// Which devices are on the rope: the descender (you can only go down) or the chest and hand ascenders (you can
	// only climb). Switching takes a changeover (UTDRiggingComponent::BeginChangeover).
	UFUNCTION(BlueprintCallable, Category="Rope")
	void SetOnAscenders(bool bAscenders);

	UFUNCTION(BlueprintPure, Category="Rope")
	bool IsOnAscenders() const { return bOnAscenders; }

	UFUNCTION(BlueprintCallable, Category="Rope")
	bool AscendStep(float Cm);

	UFUNCTION(BlueprintCallable, Category="Rope")
	void AddRebelay(FVector RebelayWorld);

	UFUNCTION(BlueprintCallable, Category="Rope")
	void PassDeviation(FVector DeviationWorld);

	// On the way up at a rebelay knot: change onto the pitch above. False if there is no rebelay above.
	UFUNCTION(BlueprintCallable, Category="Rope")
	bool PassRebelayUp();

	// On the way up at a lip: over the edge the rope bends round, standing on the ledge above, still on the rope.
	// False if the rope doesn't bend round an edge, or there is no room to stand there.
	UFUNCTION(BlueprintCallable, Category="Rope")
	bool PassLipUp();

	// An edge roller or a mat: where the rope bends over an edge this near to At (over the ground), it doesn't wear.
	void AddEdgeProtector(const FVector& At, float RadiusCm) { Protectors.Add({At, RadiusCm}); }
	// How hard the edge at this point is on the rope: 1 sharp, 0 protected.
	double GetSharpnessAt(const FVector& At) const;

	// Stops the climber dead where they are (a hand on a bolt or the rock).
	void StopClimber();

	// How far past the edge (along the rope) the climber ends up after crossing a lip.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rope", meta=(ClampMin="20", ClampMax="150"))
	float LipOverCm = 60.f;

	// On the way up at a deviation: unclip the rope from it (the rope runs straight above you again).
	UFUNCTION(BlueprintCallable, Category="Rope")
	bool RemoveDeviation(FVector DeviationWorld, float ToleranceCm = 5.f);

	// Ropes tied to each other for a drop longer than one: a knot this many centimetres of rope below the top anchor, one
	// number each. The descender jams against it and the ascenders stop under it; UTDRiggingComponent::BeginKnot gets past.
	void SetJoints(const TArray<double>& FromTopCm);
	bool PassJoint(bool bDown, double BeyondCm);
	double GetJointBelowCm() const;                    // of rope to the next one; very large: none
	double GetJointAboveCm() const;
	bool IsAtJoint() const { return Solver.IsAtJoint(); }

	// Rebelays rigged above the pitch you are on.
	UFUNCTION(BlueprintPure, Category="Rope")
	int32 GetPitchesAbove() const;

	// A push on the climber from outside (the bridge swaying), on top of the player's own. It lasts until it is set again.
	UFUNCTION(BlueprintCallable, Category="Rope")
	void SetExternalForce(FVector ForceNewtons);

	UFUNCTION(BlueprintCallable, BlueprintPure=false, Category="Rope")
	void GetRopePoints(TArray<FVector>& OutPoints, int32 SamplesPerSpan = 8) const;

	// What holds the rope at a rebelay or a deviation, so that one sees it: the steel in the rock, world. Whoever clips it in says so (UTDRiggingComponent); a rebelay
	// that nobody says it of hangs from a place just over its own.
	void HeldBy(const FVector& Point, const FVector& Steel);
	// Whether it is rigged to a bolt there, as a rebelay or through a sling; lying on the rock beside it is not enough.
	bool IsHeldAt(const FVector& Bolt, double WithinCm = 40.0) const;
	// The steel of the rebelay at Point as it is drawn, and how the karabiner lies in it.
	FVector GetSteelAt(const FVector& Point, FVector& Across) const;

	// The same line as he sees it and holds it: its lower end hangs in front of the belly. To the solver he is a point in the
	// middle of his body; a rope from there runs up through his own head, and nobody sees it as soon as it hangs plumb.
	// Without a number as finely as it is drawn: slack rope close to an anchor hangs in a narrow loop, and with few pieces that is a V.
	void GetSeenRopePoints(TArray<FVector>& OutPoints, int32 SamplesPerSpan = 0) const;

	// Where the device hangs in front of the belly, and the way the hips face.
	FTransform GetHips() const { return FTransform(FRotator(0.0, FrontYaw, 0.0), HipsAt); }

	// The hands draw the rope themselves, after the camera has moved and the fists are where they are going to be: with the brake
	// hand on it the loose end runs through At (world) and leaves the fist along Out.
	void DrawInHands(float DeltaTime, bool bHolds, const FVector& At, const FVector& Out);

	UFUNCTION(BlueprintPure, Category="Rope")
	bool IsClippedIn() const;

	// Hands busy (rigging a rebelay or deviation): the descender stays locked, no ascending, no pushing off.
	// Set by UTDRiggingComponent for the length of a rigging procedure.
	UFUNCTION(BlueprintCallable, Category="Rope")
	void SetHandsBusy(bool bBusy);

	UFUNCTION(BlueprintPure, Category="Rope")
	bool AreHandsBusy() const { return bHandsBusy; }

	// Holding on (a hand on a bolt, then a cowstail clipped to it): the body stays where it is instead of swinging
	// back under the rope. Released, the rope takes over again (and swings you in under the new rope line).
	UFUNCTION(BlueprintCallable, Category="Rope")
	void SetHeld(bool bInHeld);

	UFUNCTION(BlueprintPure, Category="Rope")
	bool IsHeld() const { return bHeld; }

	// The climber's weight is on the rope (tension above 15 % of body weight). A loaded descender can't be taken off
	// the rope, so unclipping waits until the climber stands on something.
	UFUNCTION(BlueprintPure, Category="Rope")
	bool IsWeighted() const;

	UFUNCTION(BlueprintPure, Category="Rope")
	float GetTensionNewtons() const;

	UFUNCTION(BlueprintPure, Category="Rope")
	float GetAnchorLoadNewtons() const;

	// Rope sliding through the device in cm/s (+ paying out, - taking in).
	UFUNCTION(BlueprintPure, Category="Rope")
	float GetFeedSpeed() const;

	// Worst contact damage 0..1 (1 = sheath and core cut through at that edge).
	UFUNCTION(BlueprintPure, Category="Rope")
	float GetRopeDamage() const;

	UPROPERTY(BlueprintAssignable, Category="Rope")
	FTDRopeCaughtSignature OnRopeCaught;

	UPROPERTY(BlueprintAssignable, Category="Rope")
	FTDRopeDamageSignature OnRopeDamage;

	UPROPERTY(BlueprintAssignable, Category="Rope")
	FTDRopeImpactSignature OnBodyImpact;

	UPROPERTY(BlueprintAssignable, Category="Rope")
	FTDRopeEndSignature OnRopeEnd;

	// Run into the knot between two ropes: true on the way down, false under it on the way up.
	UPROPERTY(BlueprintAssignable, Category="Rope")
	FTDRopeEndSignature OnRopeJoint;

	TD::Rope::RopeSolver& GetSolver() { return Solver; }
	const TD::Rope::RopeSolver& GetSolver() const { return Solver; }

private:
	// Room to stand behind the edge the rope bends round: where the body would be, cm.
	bool FindStandBehind(const FVector& EdgeCm, double HalfHeightCm, FVector& OutCm) const;
	void PushParamsToSolver();
	void BindAdapters();
	void ShrinkBody();
	bool TryRestoreBody();
	// Off the rope (unclipped, or the rope's end ran out of the descender): falling, body back to its walking size.
	void LetGo();
	bool bOnFloor = false;   // last frame's move ended on something you can stand on
	bool bWasAtEnd = false;
	void ReportImpact(const FVector& Normal);
	void DrawDebugRope() const;
	void UpdateRopeVisual();
	void UpdateJointVisual(const TArray<FVector>& Line, const TArray<FVector>& Tail);
	void LayTail(const FVector& From, TArray<FVector>& Out);
	// The knots and karabiners at rebelays, the slings of deviations and the rope over them. The knot he hangs from is cut into the start of Line.
	void DrawRig(TArray<FVector>& Line, double DiameterCm);
	void ShowRig(const TArray<FTransform>& Pieces, const TArray<FTransform>& Krabs);
	void TurnFront(float DeltaTime);
	void Draw(float DeltaTime);
	FVector Front = FVector::ZeroVector;         // from the middle of the body to the device
	double FrontYaw = 0.0, FrontCm = -1.0;       // the way the hips face, and how far off the device hangs; -1 when off the rope
	FVector HipsAt = FVector::ZeroVector;
	FVector BrakeAt = FVector::ZeroVector, BrakeOut = FVector::DownVector;      // the brake hand, from the device; the rope's way out of it
	double BrakeIn = 0.0;                        // 0: nobody holds the loose end, 1: the fist is round it
	uint64 DrawnByHands = 0;                     // in which frame the hands last drew the rope
	TArray<FVector> TailAt;                      // the loose rope under him, piece by piece
	FVector TailFrom = FVector::ZeroVector;
	double TailTime = -1.0, TailLooks = 0.0, TailFloor = -1.0e9;
	void PlayRopeSound(USoundBase* Sound, float Volume) const;
	void UpdateDescendSound(float DeltaTime);

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> RopeVisual;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> JointVisual;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> RigVisual;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> RigKrabs;

	struct FHeld
	{
		FVector Point = FVector::ZeroVector, Steel = FVector::ZeroVector, Side = FVector::RightVector;      // Side: along the rock, where the loop hangs
		FVector Across = FVector::RightVector, Out = FVector::ForwardVector;      // how the karabiner lies in it; away from the rock
		TArray<float> Face;                      // how far the rock under it stands out beyond the steel, every 6 cm down
		bool bSling = false;
		double Down = 0.0;                       // how far the rope hangs from it, once he is above it
		// Something that hangs from it that way, and a place on a rope under it: lifted off the rock if they would lie in it.
		FVector Clear(const FVector& Way) const;
		FVector Lifted(const FVector& At) const;
	};
	TArray<FHeld> Held, Passed;                  // on his way, and what he has left below him on the way up
	const FHeld* HeldAt(const FVector& Point) const;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> DescendAudio;
	float DescendLevel = 0.f;   // the descender sound's level, eased toward the rope's speed (0..1)
	class UCharacterMovementComponent* GetCharacterMovement() const;

	TD::Rope::RopeSolver Solver;
	struct FEdgeProtector
	{
		FVector At = FVector::ZeroVector;
		float RadiusCm = 0.f;
	};
	TArray<FEdgeProtector> Protectors;
	bool bHandsBusy = false;
	bool bHeld = false;
	bool bOnAscenders = false;
	bool bWasTouching = false;   // in contact with rock last frame (impacts are reported once per contact)
	float WalkingBodyRadiusCm = -1.f;   // capsule radius before clipping in; -1 when the body is at its walking size
	float RequestedFeed = 0.f;   // what the player asks for; held at 0 while the hands are busy
	FVector OutsideForce = FVector::ZeroVector;   // SetExternalForce, N
	FTDRopeTraceAdapter TraceAdapter;
	FTDRopeListenerAdapter ListenerAdapter;
};
