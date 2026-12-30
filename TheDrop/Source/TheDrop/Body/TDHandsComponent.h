// THE DROP - first-person arms posed by the rope work.
#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "Gear/TDPistolMoves.h"
#include "TDHandsComponent.generated.h"

class UCameraComponent;
class UPoseableMeshComponent;
class UTDRopeComponent;
class UTDNerveComponent;
class UStaticMesh;
class USkeletalMesh;
class UInstancedStaticMeshComponent;
class UStaticMeshComponent;
class UTDRiggingComponent;

namespace TDHands
{
	// How a hand can be closed: round a rope, round a handle, hanging open, finger and thumb, something flat by its edge.
	enum EHold { HoldRope, HoldHandle, HoldLoose, HoldPinch, HoldSheet, HoldNum };
}

UENUM(BlueprintType)
enum class ETDHandsPose : uint8
{
	Auto,       // follow the rope: down when walking, on the rope when clipped in
	Down,
	Rope,       // guide hand on the rope above, brake hand low on the rope below the descender
	Ascend,     // pumping the hand ascender, the other hand on the rope below
	Rig,        // both hands up at the bolt
	Work,       // both hands low in front, busy: crafting, treating an injury
	Pistol,     // both hands on the pistol, just under the line of sight (Body/TDPistolGrips)
	Carry,      // a rope end in each fist, low in front, while you look for the place to tie them
	Haul,       // both fists on a rope that comes from in front, pulling it in (Rope/TDHaulRig)
	Crate,      // a crate held over the head, or pushed along in front (mission 1.7)
	Task,       // each hand at a place of its own in the world (mission 4.2)
	Drill       // a cordless drill in both, its bit in the rock (Drills)
};

// Eli's arms in first person: his own MetaHuman arms in work gloves and jacket sleeves (blender/eli_arms), posed in
// code. One two-bone IK per arm whose elbow looks for the place where the wrist has least to twist and bend; the
// forearm shares the hand's roll out along its length; each finger closes to the angles of the grip that is wanted.
// Walking, the arms hang out of sight. Attached to the camera at BeginPlay; the template's own arms are hidden.
UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDHandsComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	UTDHandsComponent();
	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// Anything but Auto holds that pose (TD_Hands rope|ascend|rig|down|auto), to look at the arms without the rope.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hands")
	ETDHandsPose ForcedPose = ETDHandsPose::Auto;

	// TD_Hands: a rope speed (cm/s) for the brake hand to show; below 0 it follows the rope.
	float PreviewFeedCmS = -1.f;

	// Hands busy with something in front of you (UTDCraftingComponent): the Work pose unless a pose is forced.
	bool bWorking = false;

	// At a workbench (ATDWorkbench): the Work pose too.
	bool bAtBench = false;

	// Checking or slinging an anchor, tying a master point or pushing himself through a gap (RigSpot says which): both hands on it, the Rig pose.
	bool bRiggingSpot = false;
	TWeakObjectPtr<AActor> RigSpot;

	// A rope end in each hand (mission 1.2's anchor legs): the Carry pose.
	bool bCarryingRope = false;

	// Both hands on a haul rope: it comes from HaulFrom (world), and HaulPull, 0 to 1, is how far the stroke is that they pull just now.
	bool bHauling = false;
	FVector HaulFrom = FVector::ZeroVector;
	float HaulPull = 0.f;
	float HaulWork = 0.f;      // how hard that is, 0 to 1 (UTDColdComponent's effort)

	// A crate over his head: 0 up there, 1 pushed along in front, on the floor or on the water. Below 0: none.
	float Crate = -1.f;
	// Where the middle of its bottom is then, and how it lies (camera space); its long side across, 50 by 36 by 28 cm.
	static FTransform CratePlace(float Down);

	// Something for each hand to do at a place of its own: the string he follows under water, what hangs on his chest. A hand without a task hangs.
	struct FTask
	{
		bool bOn = false;
		FVector At = FVector::ZeroVector;         // world
		FVector Along = FVector::ZeroVector;      // world: what the fist is round; nothing: open fingers that reach for it
		FVector Thumb = FVector::ZeroVector;      // world: something flat held by its edge: out of the side of it that the thumb lies on,
		FVector Points = FVector::ZeroVector;     // and which way the fingers point behind it
		bool bBelow = false;                      // held before his chest or belly: to look down at it he bends his neck and not his back
		bool bInView = false;                     // all of this is in the camera's space and as his arms are drawn: for what he has taken (Takes)
		FVector Face = FVector::ZeroVector;       // world: an open palm laid against something that looks this way
		bool bThick = false;                      // a rod as thick as a handle, held upright: Along is the way it stands out of the fist past the thumb
		float Loose = 0.f;
	};
	FTask Tasks[2];                               // left, right

	// Black neoprene in place of leather and wool, while he is under water.
	void Dives(bool bOn);

	// Where the rope inside a closed fist is (world); false while the arms aren't there.
	bool GetFist(bool bLeftSide, FVector& OutWorld) const;

	// What he takes up goes with his eyes from then on and is drawn the way his arms are, or his fingers would not meet it. In that moment it is
	// seen where it was. What he lets go of is a thing of the world again.
	void Takes(AActor* Thing) const;
	void LetsGo(AActor* Thing) const;
	// The middle between his fingers and his thumb, in the camera's space and as his arms are drawn; false while the arms aren't there.
	bool GetPinch(bool bLeftSide, FVector& OutInView) const;
	// Where something has to be in that space to be seen as big and in the same place as something of the world.
	FVector AsSeen(const FVector& InView) const { return FVector(InView.X / Narrow(), InView.Y, InView.Z); }

	// He drills: the drill comes up into both hands, its bit goes Deep (cm) into the rock at Hole, and it goes down again when nobody calls this any more.
	// Out: the way the rock looks there; nothing: he finds it himself. What Thing is (the box of the prompt) is not taken for the rock.
	// bCore: with the tube for a core in its chuck instead of a bit.
	void Drills(const FVector& Hole, const FVector& Out, float Deep, const AActor* Thing = nullptr, bool bCore = false);

	// The pistol is drawn (UTDPistolComponent): both hands on it, unless they're busy or on the rope.
	bool bPistol = false;
	// What it is doing just now, and where it is under the camera (its origin is the middle of the grip): the hands go with it
	// and with its magazine.
	TD::Gear::PistolPicture PistolPicture;
	FTransform PistolAt = FTransform(FVector(44.5f, 5.f, -11.5f));

	// The eyes in Eli's own space, from his head bone (cm): forward is +Y, up is +Z.
	UPROPERTY(EditAnywhere, Category="Hands")
	FVector EyeFromHead = FVector(0.f, 9.f, 7.f);

	// How fast the hands get to where they are going (1/s).
	UPROPERTY(EditAnywhere, Category="Hands", meta=(ClampMin="1"))
	float Responsiveness = 12.f;

	// What the watch on the left wrist shows when the level starts (seconds after midnight); below 0: 09:41 by day,
	// 02:14 in a night level. It runs on from there.
	UPROPERTY(EditAnywhere, Category="Hands")
	float WatchStartSeconds = -1.f;

	// Gloves, sleeves, watch and the bare fingertips of the right hand on the MetaHuman's own bones (unreal/Python/td_ue_eli_arms.py).
	UPROPERTY(EditAnywhere, Category="Hands")
	TSoftObjectPtr<USkeletalMesh> ArmsMesh{FSoftObjectPath(TEXT("/Game/TheDrop/Characters/Eli/Arms/SKM_EliArms.SKM_EliArms"))};

	// The SRT gear you see in first person: the descender on the rope at your harness while going down, the chest
	// ascender there and the hand ascender in your left hand while climbing (blender/rope_gear).
	UPROPERTY(EditAnywhere, Category="Hands|Gear")
	TSoftObjectPtr<UStaticMesh> DescenderMesh{FSoftObjectPath(TEXT("/Game/TheDrop/Gear/SM_Gear_Descender.SM_Gear_Descender"))};

	UPROPERTY(EditAnywhere, Category="Hands|Gear")
	TSoftObjectPtr<UStaticMesh> CrollMesh{FSoftObjectPath(TEXT("/Game/TheDrop/Gear/SM_Gear_Croll.SM_Gear_Croll"))};

	UPROPERTY(EditAnywhere, Category="Hands|Gear")
	TSoftObjectPtr<UStaticMesh> HandAscenderMesh{FSoftObjectPath(TEXT("/Game/TheDrop/Gear/SM_Gear_HandAscender.SM_Gear_HandAscender"))};

	// How far up the rope from the body's centre (cm) the descender and the chest ascender sit.
	// The tip of its bit is the mesh's origin, and it looks along +X (blender/crypt31/td_crypt31_hand.py).
	UPROPERTY(EditAnywhere, Category="Hands|Gear")
	TSoftObjectPtr<UStaticMesh> DrillMesh{FSoftObjectPath(TEXT("/Game/TheDrop/Props/Crypt31/SM_Crypt31_Drill.SM_Crypt31_Drill"))};

	// The same one with a tube of 32 mm in its chuck, whose crown stands 4.5 cm in front of the origin (td_crypt31_corer.py).
	UPROPERTY(EditAnywhere, Category="Hands|Gear")
	TSoftObjectPtr<UStaticMesh> CoreDrillMesh{FSoftObjectPath(TEXT("/Game/TheDrop/Props/Crypt31/SM_Crypt31_DrillCore.SM_Crypt31_DrillCore"))};

	UPROPERTY(EditAnywhere, Category="Hands|Gear")
	float DescenderUpRopeCm = 12.f;

	UPROPERTY(EditAnywhere, Category="Hands|Gear")
	float CrollUpRopeCm = 30.f;

	// Logs where the arms are and how they are bent, then again 3 s later with a screenshot (TD_ShowSuit).
	void LogSuit(bool bFollowUp = false) const;

private:
	// One hand's wish in camera space (cm: +X ahead, +Y right, +Z up).
	struct FAim
	{
		FVector Grip = FVector::ZeroVector;            // where the middle of what it holds is
		FVector Finger = FVector::ForwardVector;       // wrist to knuckles
		FVector Palm = FVector::ZeroVector;            // the way the palm looks; unused with an Axis
		FVector Axis = FVector::ZeroVector;            // along the thing held, out past the thumb; the hand closes round it
		int32 Hold = 0;                                // TDHands::EHold
		float Loose = 0.f;                             // 0 closed .. 1 hanging open
		float Index = 0.f;                             // and the first finger by itself: on a trigger
		bool bOnRope = false;                          // closed round the rope or what sits on it: it goes wherever that goes
		bool bBrakes = false;                          // round the loose end under the descender
	};
	struct FFinger
	{
		int32 Joint[3] = {INDEX_NONE, INDEX_NONE, INDEX_NONE};   // knuckle to tip
		int32 Half[3] = {INDEX_NONE, INDEX_NONE, INDEX_NONE};    // the MetaHuman's half joints: they turn half as far
	};
	struct FArm
	{
		bool bLeft = true;
		int32 Upper = INDEX_NONE, Lower = INDEX_NONE, Hand = INDEX_NONE, HalfElbow = INDEX_NONE;
		int32 ForeTwist[2] = {INDEX_NONE, INDEX_NONE};           // near the elbow, near the wrist
		FFinger Fingers[5];                                      // index, middle, ring, pinky, thumb
		float LenU = 0.f, LenL = 0.f;
		// at rest, component space
		FVector F = FVector::ForwardVector, T = FVector::RightVector, P = FVector::UpVector;   // to the knuckles, to the thumb's side, out of the palm
		float Handed = 1.f;                                      // P = Handed * F x T
		FVector DirU, DirL, Hinge;                               // along the bones, the elbow's axis
		FVector ThumbAlong, ThumbPad;                            // the thumb's last joints: along them, towards the ball
		// smoothed state
		FVector Grip = FVector::ZeroVector;                      // camera space
		FQuat Frame = FQuat::Identity;                           // (F,T) of the hand, camera space
		float Along = 8.4f, Depth = 2.85f;
		float Angles[5][3][3] = {};
		float Swivel = 0.f;
		float Held = 0.f;                                        // 0 to 1: how firmly it has closed round the rope, and goes wherever that goes
		bool bPlaced = false;
		// solved, component space
		FVector ElbowAt = FVector::ZeroVector, Fist = FVector::ZeroVector;
		float Roll = 0.f, Bend = 0.f;                            // of the wrist (deg), for the log
	};

	UPROPERTY(Transient)
	TObjectPtr<UPoseableMeshComponent> Arms;
	UPROPERTY(Transient)
	TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(Transient)
	TObjectPtr<UTDRopeComponent> Rope;

	UPROPERTY(Transient)
	TObjectPtr<UTDRiggingComponent> Rigging;
	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> RigRope;      // the knot in his hands, his cowstail, a sling
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> RigKrab[2];

	UPROPERTY(Transient)
	TObjectPtr<UTDNerveComponent> Nerves;
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Descender;
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Croll;
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> HandAscender;
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> DrillGear;

	FVector DrillHole = FVector::ZeroVector, DrillInto = FVector::ForwardVector, DrillSpot = FVector::ZeroVector;      // world
	FTransform DrillAt;                    // under the camera, as the arms are drawn
	double DrillsAt = -1.0;                // when somebody last said so
	float DrillDeep = 0.f, DrillUp = 0.f;  // 0 to 1: down by his side, at the rock
	bool bCoreDrill = false;

	FArm Left;
	FArm Right;
	FTransform MeshToCamera;               // the arms' place under the camera
	FQuat LastEye = FQuat::Identity;       // how the camera stood in the last frame
	bool bHadEye = false;
	TArray<int32> Parents;
	TArray<FTransform> RestLocal, Rest;    // the mesh's reference pose: from the parent, in component space
	TArray<FTransform> Posed;              // this frame, component space
	TArray<bool> Placed;                   // which of them Solve has set; the others follow their parents
	float StrokePhase = 0.f;
	mutable double SuitLogAt = 0.0;
	bool bReady = false;

	bool InitArms();
	void InitArm(FArm& A, bool bLeftSide);
	void StartWatch();
	UStaticMeshComponent* MakeGear(const TSoftObjectPtr<UStaticMesh>& Mesh, const TCHAR* Name);
	void UpdateGear();
	void TickDrill(float DeltaTime);
	ETDHandsPose CurrentPose() const;
	// The arms are drawn with a narrower view than the world. What a fist holds there must be seen where the fist is, so a hand goes where
	// he sees the thing and not where it is: from the one to the other and back, camera space.
	double Narrow() const;
	FVector Seen(const FVector& P) const { const double N = Narrow(); return FVector(P.X, P.Y * N, P.Z * N); }
	FVector Unseen(const FVector& P) const { const double N = Narrow(); return FVector(P.X, P.Y / N, P.Z / N); }
	FAim Aim(ETDHandsPose Pose, bool bLeftSide) const;

	// Rope work (TDHandsRigging.cpp): where a hand is in it, and the rope and steel that it holds.
	FAim AimRigging(bool bLeftSide) const;
	FAim AimSpot(bool bLeftSide) const;
	void DrawRigging();
	void WatchRigging(float DeltaTime) const;                    // TD_WatchHands
	double RigShare() const;                                     // of the step that he is at, 0 to 1
	bool RigsOut() const;                                        // at the bolt or his gear, and not at the knot before his chest
	FVector TiesAt() const;
	static double JammerOff(double T);                           // how far the hand ascender is off the rope while he moves it
	double JammerOff() const;
	// A place as his arms are drawn, no further than the arm reaches: then it is nearer on the way that he looks, and still seen where the thing is.
	FVector Within(const FArm& Arm, FVector P) const;
	bool bBrakes = false;

	// The rope from the anchor to the body, in camera space; false when not clipped in.
	bool GetRopeInCamera(TArray<FVector>& Out) const;

	// The rope's nearest point to a place in camera space, and up the rope there.
	FVector ClosestOnRope(const FVector& Near, FVector& OutUp) const;

	// The point of the rope this hand goes to: the nearest to Want within the arm's reach. Off is where the fist is from there, in the
	// frame of gear standing on the rope (zero: it holds the rope itself). All in camera space.
	FVector RopeFor(const FArm& A, const FVector& Want, const FVector& Off, FVector& OutUp) const;
	FVector ShoulderOf(const FArm& A) const;                     // camera space
	FRotator LevelTurn() const;                                  // how far the camera is tilted against his shoulders
	float Stays = 0.f;                                           // how much of its tilt his shoulders leave to the camera
	void Place(int32 Bone, const FQuat& Delta, const FVector& At);
	void Solve(FArm& A, float Alpha);
};
