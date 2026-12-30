// THE DROP - first-person arms posed by the rope work.
#include "Body/TDHandsComponent.h"

#include "Body/TDNerveComponent.h"
#include "Body/TDPistolGrips.h"
#include "Camera/CameraComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Kismet/GameplayStatics.h"
#include "Gear/TDHeadLampComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Rope/TDRiggingComponent.h"
#include "Rope/TDRopeComponent.h"
#include "UnrealClient.h"
#include "World/TDNightLevel.h"

namespace TDHands
{
	// How a hand can be closed (EHold). Angles in degrees for index, middle, ring, little finger and thumb, three joints each:
	// flex (curls towards the palm), spread (towards the thumb's side), twist (turns the pad towards the thumb).
	// The rope's come from a fit of Eli's own hand round a 10.5 mm rope (blender/eli_arms), the gloves are
	// modelled on that one, so it has no part inside another.
	const float Angles[HoldNum][5][3][3] = {
		{{{62.f, 8.9f, 0.f}, {84.f, 0.f, 0.f}, {52.2f, 0.f, 0.f}}, {{62.f, -0.1f, 0.f}, {84.f, 0.f, 0.f}, {50.4f, 0.f, 0.f}},
			{{62.f, 8.4f, 0.f}, {84.f, 0.f, 0.f}, {38.f, 0.f, 0.f}}, {{70.2f, 12.f, 0.f}, {108.f, 0.f, 0.f}, {53.8f, 0.f, 0.f}},
			{{17.7f, 9.6f, -45.f}, {19.6f, 0.f, 0.f}, {31.8f, 0.f, 0.f}}},
		{{{55.f, 6.f, 0.f}, {72.f, 0.f, 0.f}, {42.f, 0.f, 0.f}}, {{56.f, 0.f, 0.f}, {74.f, 0.f, 0.f}, {42.f, 0.f, 0.f}},
			{{57.f, 5.f, 0.f}, {76.f, 0.f, 0.f}, {38.f, 0.f, 0.f}}, {{62.f, 9.f, 0.f}, {88.f, 0.f, 0.f}, {44.f, 0.f, 0.f}},
			{{17.f, 9.f, -43.f}, {20.f, 0.f, 0.f}, {26.f, 0.f, 0.f}}},
		{{{20.f, 3.f, 0.f}, {30.f, 0.f, 0.f}, {16.f, 0.f, 0.f}}, {{27.f, 0.f, 0.f}, {36.f, 0.f, 0.f}, {20.f, 0.f, 0.f}},
			{{33.f, 1.f, 0.f}, {40.f, 0.f, 0.f}, {23.f, 0.f, 0.f}}, {{38.f, 4.f, 0.f}, {40.f, 0.f, 0.f}, {23.f, 0.f, 0.f}},
			{{6.f, -4.f, -14.f}, {12.f, 0.f, 0.f}, {14.f, 0.f, 0.f}}},
		{{{46.f, 2.f, 0.f}, {54.f, 0.f, 0.f}, {30.f, 0.f, 0.f}}, {{52.f, 0.f, 0.f}, {58.f, 0.f, 0.f}, {32.f, 0.f, 0.f}},
			{{62.f, 3.f, 0.f}, {74.f, 0.f, 0.f}, {38.f, 0.f, 0.f}}, {{66.f, 7.f, 0.f}, {78.f, 0.f, 0.f}, {40.f, 0.f, 0.f}},
			{{20.f, -14.f, -34.f}, {20.f, 0.f, 0.f}, {30.f, 0.f, 0.f}}},
		// something flat by its edge, four fingers behind it and the thumb in front (blender/eli_arms/fit_sheet.py)
		{{{24.1f, 3.f, 0.f}, {22.f, 0.f, 0.f}, {10.f, 0.f, 0.f}}, {{23.f, 0.f, 0.f}, {24.f, 0.f, 0.f}, {11.f, 0.f, 0.f}},
			{{15.5f, -1.f, 0.f}, {25.f, 0.f, 0.f}, {12.f, 0.f, 0.f}}, {{0.4f, -4.f, 0.f}, {24.f, 0.f, 0.f}, {12.f, 0.f, 0.f}},
			{{6.9f, 10.6f, -58.0f}, {0.0f, 0.0f, 0.0f}, {-8.0f, 0.0f, 0.0f}}}};
	constexpr float SheetTurn = 58.f;      // how far the fingertips have turned from the back of the hand towards the palm then
	// Where the middle of what is held lies: cm from the wrist towards the knuckles, cm out of the palm, and how many
	// degrees it leans from the thumb's side towards the fingers.
	struct FSeat { float Along, Depth, Lean; };
	const FSeat Seats[HoldNum] = {{8.4f, 2.85f, 8.f}, {7.9f, 3.5f, 11.f}, {8.0f, 2.8f, 8.f}, {9.6f, 3.6f, 8.f}, {9.3f, 6.6f, 0.f}};
	// From the rope to the middle of the hand ascender's grip, in the gear's own frame (blender/rope_gear/gear.py: +X looks back at
	// the eyes, +Y is to the left as you look at it, +Z is up the rope).
	const FVector AscenderGrip(-1.f, 7.7f, -7.1f);
	// The drill's, from the tip of its bit: the middle of its grip and the way up that, and the underside of the battery where the other hand carries it.
	const FVector DrillGrip(-29.7f, 0.f, -8.0f), DrillGripUp(0.11f, 0.f, 0.99f), DrillFoot(-29.0f, 0.f, -21.5f);
	// How gear stands on the rope, in camera space.
	FQuat OnRopeTurn(const FVector& Up)
	{
		return FRotationMatrix::MakeFromZX(Up, -FVector::ForwardVector).ToQuat();
	}
	// The hand's roll reaches the elbow bit by bit: the share the two bones in the forearm take of it.
	const float RollShare[2] = {0.42f, 0.85f};

	FQuat Turn(const FVector& From, const FVector& To, float Degrees)
	{
		return FQuat(FVector::CrossProduct(From, To).GetSafeNormal(), FMath::DegreesToRadians(Degrees));
	}
	// The rotation that takes one pair of directions at right angles to another.
	FQuat PairToPair(const FVector& X0, const FVector& Y0, const FVector& X1, const FVector& Y1)
	{
		return FRotationMatrix::MakeFromXY(X1, Y1).ToQuat() * FRotationMatrix::MakeFromXY(X0, Y0).ToQuat().Inverse();
	}
	// How far Q turns about Axis (deg, -180..180).
	float TwistAbout(const FQuat& Q, const FVector& Axis)
	{
		return FMath::UnwindDegrees(FMath::RadiansToDegrees(2.f * FMath::Atan2(static_cast<float>(FVector(Q.X, Q.Y, Q.Z) | Axis), static_cast<float>(Q.W))));
	}
}

UTDHandsComponent::UTDHandsComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;   // after the camera has moved this frame
}

void UTDHandsComponent::BeginPlay()
{
	Super::BeginPlay();
	AActor* Owner = GetOwner();
	if (Owner == nullptr)
	{
		return;
	}
	Camera = Owner->FindComponentByClass<UCameraComponent>();
	Rope = Owner->FindComponentByClass<UTDRopeComponent>();
	Rigging = Owner->FindComponentByClass<UTDRiggingComponent>();
	Nerves = Owner->FindComponentByClass<UTDNerveComponent>();
	Descender = MakeGear(DescenderMesh, TEXT("TDGearDescender"));
	Croll = MakeGear(CrollMesh, TEXT("TDGearCroll"));
	HandAscender = MakeGear(HandAscenderMesh, TEXT("TDGearHandAscender"));

	// the template's first-person arms stay out of sight; their animation keeps running so anything attached to them (the
	// camera) still moves as before
	TInlineComponentArray<USkeletalMeshComponent*> Meshes(Owner);
	for (USkeletalMeshComponent* M : Meshes)
	{
		if (M != nullptr && M->GetName().Contains(TEXT("FirstPerson")))
		{
			M->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			M->SetVisibility(false, false);
			break;
		}
	}
	USkeletalMesh* Mesh = ArmsMesh.LoadSynchronous();
	if (Camera == nullptr || Mesh == nullptr)
	{
		UE_LOG(LogTemp, Warning, TEXT("TDHands: no camera or no %s on %s, no arms"), *ArmsMesh.ToString(), *Owner->GetName());
		return;
	}
	Arms = NewObject<UPoseableMeshComponent>(Owner, TEXT("TDArms"));
	Arms->SetupAttachment(Camera);
	Arms->SetSkinnedAssetAndUpdate(Mesh);
	Arms->SetOnlyOwnerSee(true);
	Arms->SetCastShadow(false);
	Arms->SetLightingChannels(true, true, false);   // channel 1: the lamp's glow (TDHeadLampComponent)
	Arms->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
	Arms->SetBoundsScale(4.f);   // the bounds stay those of the rest pose: grow them to cover every place the hands reach
	Arms->RegisterComponent();
	StartWatch();
	// what is held a hand's breadth from the eye is in nobody's reflection, and would be built anew for the rays every frame
	for (UPrimitiveComponent* P : TInlineComponentArray<UPrimitiveComponent*>(Owner)) { P->SetVisibleInRayTracing(false); }
}

void UTDHandsComponent::StartWatch()
{
	const int32 Slot = Arms->GetMaterialIndex(TEXT("M_Eli_Watch"));
	if (Slot == INDEX_NONE)
	{
		return;
	}
	if (UMaterialInstanceDynamic* Watch = Arms->CreateDynamicMaterialInstance(Slot))
	{
		const bool bNight = UGameplayStatics::GetActorOfClass(this, ATDNightLevel::StaticClass()) != nullptr;
		const float Start = WatchStartSeconds >= 0.f ? WatchStartSeconds : bNight ? 2.f * 3600.f + 14.f * 60.f + 7.f : 9.f * 3600.f + 41.f * 60.f + 12.f;
		Watch->SetScalarParameterValue(TEXT("StartSeconds"), Start);
	}
}

void UTDHandsComponent::Dives(bool bOn)
{
	if (UTDHeadLampComponent* Lamp = GetOwner() != nullptr ? GetOwner()->FindComponentByClass<UTDHeadLampComponent>() : nullptr) { Lamp->HandShare = bOn ? 0.45f : 1.f; }
	const TCHAR* const Slots[3][2] = {{TEXT("M_Eli_Gloves"), TEXT("MI_Dive_Glove")}, {TEXT("M_Eli_Sleeves"), TEXT("MI_Dive_Sleeve")}, {TEXT("M_Eli_Skin"), TEXT("MI_Dive_Tips")}};
	for (const auto& S : Slots)
	{
		const int32 I = Arms != nullptr ? Arms->GetMaterialIndex(S[0]) : INDEX_NONE;
		if (I == INDEX_NONE) { continue; }
		// without one of its own a slot shows what the mesh wears
		Arms->SetMaterial(I, bOn ? LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Characters/Eli/Arms/%s.%s"), S[1], S[1]), nullptr, LOAD_NoWarn | LOAD_Quiet) : nullptr);
	}
}

bool UTDHandsComponent::InitArms()
{
	if (Arms == nullptr || Arms->GetSkinnedAsset() == nullptr || Arms->GetNumBones() == 0)
	{
		return false;
	}
	const FReferenceSkeleton& Skeleton = Arms->GetSkinnedAsset()->GetRefSkeleton();
	RestLocal = Skeleton.GetRefBonePose();
	const int32 Num = RestLocal.Num();
	if (Num == 0 || Arms->BoneSpaceTransforms.Num() != Num)
	{
		return false;
	}
	Rest = RestLocal;
	Parents.SetNum(Num);
	for (int32 I = 0; I < Num; ++I)
	{
		Parents[I] = Skeleton.GetParentIndex(I);
		if (Parents[I] != INDEX_NONE)
		{
			Rest[I] = RestLocal[I] * Rest[Parents[I]];
		}
	}
	Posed = Rest;
	Placed.Init(false, Num);
	// the eyes go where the camera is; Eli faces +Y, the camera +X
	const int32 Head = Arms->GetBoneIndex(TEXT("head"));
	if (Head == INDEX_NONE)
	{
		return false;
	}
	const FRotator Turn(0.f, -90.f, 0.f);
	MeshToCamera = FTransform(Turn, -Turn.RotateVector(Rest[Head].GetLocation() + EyeFromHead));
	Arms->SetRelativeTransform(MeshToCamera);
	InitArm(Left, true);
	InitArm(Right, false);
	return Left.LenU > 1.f && Right.LenU > 1.f;
}

void UTDHandsComponent::InitArm(FArm& A, bool bLeftSide)
{
	const TCHAR* Side = bLeftSide ? TEXT("_l") : TEXT("_r");
	auto Bone = [this, Side](const FString& Base) { return Arms->GetBoneIndex(FName(*(Base + Side))); };
	auto At = [this](int32 I) { return Rest[I].GetLocation(); };
	A.bLeft = bLeftSide;
	A.Upper = Bone(TEXT("upperarm"));
	A.Lower = Bone(TEXT("lowerarm"));
	A.Hand = Bone(TEXT("hand"));
	A.HalfElbow = Bone(TEXT("lowerarm_correctiveRoot"));
	A.ForeTwist[0] = Bone(TEXT("lowerarm_twist_02"));
	A.ForeTwist[1] = Bone(TEXT("lowerarm_twist_01"));
	bool bAll = A.Upper != INDEX_NONE && A.Lower != INDEX_NONE && A.Hand != INDEX_NONE;
	const TCHAR* Names[5] = {TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky"), TEXT("thumb")};
	for (int32 K = 0; K < 5; ++K)
	{
		for (int32 J = 0; J < 3; ++J)
		{
			A.Fingers[K].Joint[J] = Bone(FString::Printf(TEXT("%s_%02d"), Names[K], J + 1));
			A.Fingers[K].Half[J] = Bone(FString::Printf(TEXT("%s_%02d_half"), Names[K], J + 1));
			bAll &= A.Fingers[K].Joint[J] != INDEX_NONE;
		}
	}
	if (!bAll)
	{
		UE_LOG(LogTemp, Warning, TEXT("TDHands: bones missing in the %s arm"), bLeftSide ? TEXT("left") : TEXT("right"));
		return;
	}
	const FVector U = At(A.Upper), L = At(A.Lower), H = At(A.Hand);
	A.LenU = FVector::Dist(U, L);
	A.LenL = FVector::Dist(L, H);
	A.DirU = (L - U).GetSafeNormal();
	A.DirL = (H - L).GetSafeNormal();
	A.Hinge = FVector::CrossProduct(A.DirU, A.DirL).GetSafeNormal();   // the elbow is a little bent at rest
	A.F = (At(A.Fingers[1].Joint[0]) - H).GetSafeNormal();
	A.T = At(A.Fingers[0].Joint[0]) - At(A.Fingers[3].Joint[0]);
	A.T = (A.T - (A.T | A.F) * A.F).GetSafeNormal();
	A.P = FVector::CrossProduct(A.F, A.T);
	// the way the fingers already bend at rest is the palm side
	A.Handed = (A.P | (At(A.Fingers[0].Joint[2]) - At(A.Fingers[0].Joint[0]))) >= 0.f ? 1.f : -1.f;
	A.P *= A.Handed;
	const FVector T1 = At(A.Fingers[4].Joint[0]), T2 = At(A.Fingers[4].Joint[1]), T3 = At(A.Fingers[4].Joint[2]);
	const FVector D1 = (T2 - T1).GetSafeNormal();
	A.ThumbAlong = (T3 - T2).GetSafeNormal();
	const FVector Bent = (A.ThumbAlong - D1 * (A.ThumbAlong | D1)).GetSafeNormal();
	A.ThumbPad = (Bent - A.ThumbAlong * (Bent | A.ThumbAlong)).GetSafeNormal();
	A.ElbowAt = L;
}

ETDHandsPose UTDHandsComponent::CurrentPose() const
{
	if (ForcedPose != ETDHandsPose::Auto)
	{
		return ForcedPose;
	}
	if (DrillUp > 0.f)
	{
		return ETDHandsPose::Drill;
	}
	if (Tasks[0].bOn || Tasks[1].bOn)
	{
		return ETDHandsPose::Task;
	}
	if (bRiggingSpot)
	{
		return ETDHandsPose::Rig;
	}
	if (bWorking || bAtBench)
	{
		return ETDHandsPose::Work;
	}
	if (bHauling)
	{
		return ETDHandsPose::Haul;
	}
	if (bCarryingRope)
	{
		return ETDHandsPose::Carry;
	}
	if (Crate >= 0.f)
	{
		return ETDHandsPose::Crate;
	}
	if (Rope == nullptr || !Rope->IsClippedIn())
	{
		return bPistol ? ETDHandsPose::Pistol : ETDHandsPose::Down;
	}
	if (Rope->AreHandsBusy() && Rigging != nullptr && Rigging->IsRigging())      // busy with anything else he only hangs there and holds on
	{
		return ETDHandsPose::Rig;
	}
	return Rope->IsOnAscenders() ? ETDHandsPose::Ascend : ETDHandsPose::Rope;
}

double UTDHandsComponent::Narrow() const
{
	if (Camera == nullptr || !Camera->bEnableFirstPersonFieldOfView)
	{
		return 1.0;
	}
	const double Near = FMath::Tan(FMath::DegreesToRadians(0.5 * Camera->FirstPersonFieldOfView)), Far = FMath::Tan(FMath::DegreesToRadians(0.5 * Camera->FieldOfView));
	return FMath::Clamp(Near / FMath::Max(Far, 0.1), 0.2, 5.0);
}

bool UTDHandsComponent::GetRopeInCamera(TArray<FVector>& Out) const
{
	Out.Reset();
	if (Rope != nullptr && Camera != nullptr && Rope->IsClippedIn())
	{
		Rope->GetSeenRopePoints(Out);      // from the anchor to the device in front of the belly
		const FTransform Cam = Camera->GetComponentTransform();
		for (FVector& P : Out)
		{
			P = Cam.InverseTransformPosition(P);
		}
	}
	return Out.Num() >= 2;
}

FVector UTDHandsComponent::ClosestOnRope(const FVector& Near, FVector& OutUp) const
{
	OutUp = FVector::UpVector;
	TArray<FVector> Points;
	if (!GetRopeInCamera(Points))
	{
		return Near;
	}
	FVector Best = Near;
	float BestD = TNumericLimits<float>::Max();
	for (int32 I = 0; I + 1 < Points.Num(); ++I)
	{
		const FVector C = FMath::ClosestPointOnSegment(Near, Points[I], Points[I + 1]);
		const float D = FVector::Dist(C, Near);
		if (D < BestD && !(Points[I] - Points[I + 1]).IsNearlyZero())
		{
			BestD = D;
			Best = C;
			OutUp = (Points[I] - Points[I + 1]).GetSafeNormal();
		}
	}
	return Best;
}

FVector UTDHandsComponent::ShoulderOf(const FArm& A) const
{
	return LevelTurn().UnrotateVector(MeshToCamera.TransformPosition(Rest[A.Upper].GetLocation()));
}

FRotator UTDHandsComponent::LevelTurn() const
{
	const float Pitch = Camera != nullptr ? FRotator::NormalizeAxis(Camera->GetComponentRotation().Pitch) : 0.f;
	return FRotator(Stays * FMath::Clamp(Pitch, -80.f, 35.f), 0.f, 0.f);
}

FVector UTDHandsComponent::RopeFor(const FArm& A, const FVector& Want, const FVector& Off, FVector& OutUp) const
{
	OutUp = FVector::UpVector;
	TArray<FVector> Points;
	if (!GetRopeInCamera(Points))
	{
		return Want;
	}
	// Along the rope near the body: as close as can be to where the hand wants to be, but not further from the shoulder than the arm
	// is long. The rope ends at the harness, so there is always such a point.
	const FVector Shoulder = ShoulderOf(A);
	const float Reach = A.LenU + A.LenL + 4.f;   // to the middle of the fist, the elbow still a little bent
	auto Cost = [&](const FVector& P, const FVector& Up)
	{
		const float TooFar = FVector::Dist(Seen(P + TDHands::OnRopeTurn(Up).RotateVector(Off)), Shoulder) - Reach;
		return static_cast<float>(FVector::Dist(P, Want)) + 6.f * FMath::Max(TooFar, 0.f);
	};
	constexpr float Near = 130.f, Stride = 4.f;
	float BestCost = TNumericLimits<float>::Max(), BestAt = 0.f;
	int32 BestI = INDEX_NONE;
	for (int32 I = 0; I + 1 < Points.Num(); ++I)
	{
		const FVector Way = Points[I] - Points[I + 1];   // up the rope, from its lower end
		const float Len = static_cast<float>(Way.Size());
		if (Len < 0.1f || FMath::PointDistToSegment(FVector::ZeroVector, Points[I], Points[I + 1]) > Near)
		{
			continue;
		}
		const FVector Up = Way / Len;
		const float Middle = static_cast<float>(-(Points[I + 1] | Up));   // where this span passes closest to the eyes
		for (float At = FMath::Max(Middle - Near, 0.f); At <= FMath::Min(Middle + Near, Len); At += Stride)
		{
			const float C = Cost(Points[I + 1] + Up * At, Up);
			if (C < BestCost)
			{
				BestCost = C;
				BestAt = At;
				BestI = I;
			}
		}
	}
	if (BestI == INDEX_NONE)
	{
		return Want;
	}
	const FVector Way = Points[BestI] - Points[BestI + 1];
	const float Len = static_cast<float>(Way.Size());
	OutUp = Way / Len;
	for (float Step = Stride * 0.5f; Step > 0.02f; Step *= 0.5f)   // between the strides
	{
		for (const float Try : {BestAt - Step, BestAt + Step})
		{
			const float C = Try >= 0.f && Try <= Len ? Cost(Points[BestI + 1] + OutUp * Try, OutUp) : BestCost;
			if (C < BestCost)
			{
				BestCost = C;
				BestAt = Try;
			}
		}
	}
	return Points[BestI + 1] + OutUp * BestAt;
}

FTransform UTDHandsComponent::CratePlace(float Down)
{
	const float D = FMath::SmoothStep(0.f, 1.f, Down);
	const FVector At = FMath::Lerp(FVector(17.f, 0.f, 18.f), FVector(56.f, 0.f, -36.f), D);
	return FTransform(FRotator(FMath::Lerp(4.f, 0.f, D), 90.f, 0.f), At);
}

UTDHandsComponent::FAim UTDHandsComponent::Aim(ETDHandsPose Pose, bool bLeftSide) const
{
	using namespace TDHands;
	const float Side = bLeftSide ? -1.f : 1.f;
	const float Now = GetWorld() != nullptr ? GetWorld()->GetTimeSeconds() : 0.f;
	FAim Out;
	Out.Palm = FVector(0.f, -Side, 0.f);   // palms face in, towards the rope or the body's middle
	switch (Pose)
	{
	case ETDHandsPose::Rope:
		Out.Hold = HoldRope;
		Out.bOnRope = bLeftSide;
		Out.bBrakes = !bLeftSide;
		if (bLeftSide)   // guide hand round the rope above the descender
		{
			Out.Grip = Seen(RopeFor(Left, FVector(44.f, -8.f, -12.f), FVector::ZeroVector, Out.Axis));
			Out.Axis = Seen(Out.Axis);
			Out.Finger = FVector(1.f, 0.15f, 0.15f);
		}
		else             // brake hand low on the rope coming out of the descender
		{
			// Still: locked down by the hip. Letting rope run, it eases up and forward (less wrap round the bobbin),
			// no higher than the descender (~53 cm under the eyes), and loosens its grip, full by 1.5 m/s, with the
			// rope buzzing through the glove.
			const float Feed = PreviewFeedCmS >= 0.f ? PreviewFeedCmS : (Rope != nullptr ? Rope->GetFeedSpeed() : 0.f);
			const float Run = FMath::Clamp(Feed / 150.f, 0.f, 1.f);
			const float Buzz = FMath::Sin(Now * 47.f);
			Out.Grip = FMath::Lerp(FVector(22.f, 16.f, -55.f), FVector(34.f, 12.f, -48.f), Run) + FVector(0.f, 0.f, 0.35f * Run * Buzz);
			Out.Finger = FMath::Lerp(FVector(1.f, 0.f, -0.3f), FVector(1.f, 0.f, 0.05f), Run);
			// the rope runs from the descender in the middle to this hand and on down behind it
			Out.Axis = FVector(FMath::Lerp(0.55f, 0.25f, Run), -0.75f, FMath::Lerp(0.55f, 0.35f, Run));
			Out.Loose = 0.12f * Run;
			if (Rope != nullptr && Camera != nullptr && Rope->IsClippedIn())
			{
				// It is at his hip and not under his eyes: whoever looks down along the rope sees it there, the loose end running through it.
				const FTransform Hips = Rope->GetHips(), Eye = Camera->GetComponentTransform();
				const auto FromHips = [&](const FVector& V) { return Eye.InverseTransformVectorNoScale(Hips.TransformVectorNoScale(V)); };
				Out.Grip = Seen(Eye.InverseTransformPosition(Hips.TransformPosition(FMath::Lerp(FVector(-8.0, 22.0, -4.0), FVector(2.0, 18.0, 8.0), Run)))) + FVector(0.0, 0.0, 0.35 * Run * Buzz);
				Out.Finger = FromHips(Out.Finger);
				Out.Axis = Seen(FromHips(Out.Axis));
			}
		}
		break;
	case ETDHandsPose::Ascend:
	{
		const float Stroke = 0.5f + 0.5f * FMath::Sin(StrokePhase);   // 0 = hand ascender down, 1 = slid up
		Out.Axis = FVector::UpVector;
		Out.bOnRope = true;
		if (bLeftSide)
		{
			// the fist on the ascender's handle
			const FVector OnRope = RopeFor(Left, FVector(44.f, -8.f, FMath::Lerp(-16.f, 6.f, Stroke)), TDHands::AscenderGrip, Out.Axis);
			Out.Grip = Seen(OnRope + TDHands::OnRopeTurn(Out.Axis).RotateVector(TDHands::AscenderGrip));
			Out.Axis = Seen(Out.Axis);
			Out.Finger = FVector(1.f, 0.1f, 0.15f);
			Out.Hold = HoldHandle;
		}
		else
		{
			// pulls the rope down out of the chest ascender
			Out.Grip = Seen(RopeFor(Right, FVector(30.f, 4.f, -47.f), FVector::ZeroVector, Out.Axis));
			Out.Axis = Seen(Out.Axis);
			Out.Finger = FVector(1.f, -0.1f, -0.2f);
			Out.Hold = HoldRope;
		}
		break;
	}
	case ETDHandsPose::Rig:
		Out = AimRigging(bLeftSide);
		break;
	case ETDHandsPose::Work:
	{
		// low in front and close together, palms down-in, each hand on its own slow rhythm: tearing, wrapping, tying.
		// A little left of centre and in view: the backpack screen covers the right of it.
		const float Phase = Now * (bLeftSide ? 3.1f : 3.7f) + (bLeftSide ? 0.f : 1.7f);
		Out.Grip = FVector(42.f + 2.f * FMath::Sin(Phase * 0.5f), 7.f * Side - 10.f + 1.5f * FMath::Sin(Phase), -17.f + 2.5f * FMath::Sin(Phase + 0.6f));
		Out.Finger = FVector(1.f, -0.35f * Side, -0.25f);
		Out.Palm = FVector(0.f, -0.6f * Side, -0.8f);
		Out.Hold = HoldPinch;
		Out.Loose = 0.35f + 0.3f * FMath::Sin(Phase * 1.3f);
		break;
	}
	case ETDHandsPose::Crate:
	{
		// over his head the hands hold its sides from below; pushed along they lie on its near rim
		const float Down = FMath::SmoothStep(0.f, 1.f, FMath::Max(Crate, 0.f));
		const FVector At = CratePlace(FMath::Max(Crate, 0.f)).GetLocation();
		const float Breath = 0.25f * FMath::Sin(Now * 1.7f + (bLeftSide ? 0.f : 0.4f));
		Out.Grip = At + FMath::Lerp(FVector(12.f, 25.5f * Side, 2.f), FVector(-19.f, 16.f * Side, 27.f), Down) + FVector(0.f, 0.f, Breath);
		Out.Finger = FMath::Lerp(FVector(0.35f, -0.2f * Side, 1.f), FVector(1.f, 0.f, -0.35f), Down).GetSafeNormal();
		Out.Palm = FMath::Lerp(FVector(0.f, -Side, 0.15f), FVector(0.15f, 0.f, -1.f), Down).GetSafeNormal();
		Out.Hold = HoldLoose;
		Out.Loose = 0.25f;
		break;
	}
	case ETDHandsPose::Carry:   // both fists closed round a rope, just in view
		Out.Grip = FVector(43.f, 12.f * Side, -19.f);
		Out.Finger = FVector(1.f, -0.15f * Side, 0.1f);
		Out.Axis = FVector(0.25f, 0.35f * Side, 0.9f);
		Out.Hold = HoldRope;
		break;
	case ETDHandsPose::Haul:
	{
		// one fist behind the other on the line, the left one in front; they come in with the stroke, from the straight arm to the chest,
		// and go out again for the next one (Responsiveness)
		const FVector From = Camera != nullptr ? Camera->GetComponentTransform().InverseTransformPosition(HaulFrom) : FVector(300.f, 0.f, -40.f);
		// the front fist on the straight arm, low in the picture. The line may come from the ground or from beside him: only its angle follows, the fists
		// stay where he sees them
		const FVector Reach(46.f, -2.f, -14.5f);
		const float Pull = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp(HaulPull, 0.f, 1.f), 1.6f);
		const FVector Front = Reach + FVector(-15.f, 1.5f, 1.5f) * Pull;
		FVector Behind = (Reach - From).GetSafeNormal(UE_SMALL_NUMBER, -FVector::ForwardVector) * 16.f;
		Behind.X = FMath::Clamp(Behind.X, -15.5, 4.0);
		Behind.Z = FMath::Clamp(Behind.Z, -5.0, 5.0);
		const FVector Line = -Behind.GetSafeNormal(UE_SMALL_NUMBER, -FVector::ForwardVector);
		Out.Grip = bLeftSide ? Front : Front + Behind;
		Out.Finger = FVector(1.f, -0.55f * Side, -0.05f);
		Out.Palm = FVector(0.f, -0.35f * Side, -0.9f);
		Out.Axis = Line * -Side;
		Out.Hold = HoldRope;
		break;
	}
	case ETDHandsPose::Drill:
		if (bLeftSide)   // from below, the palm under the battery
		{
			Out.Grip = DrillAt.TransformPosition(DrillFoot + FVector(1.f, 0.f, -1.4f));
			Out.Finger = DrillAt.TransformVectorNoScale(FVector(0.80f, 0.55f, 0.12f));
			Out.Palm = DrillAt.TransformVectorNoScale(FVector(-0.1f, 0.15f, 1.f));
			Out.Hold = HoldLoose;
		}
		else
		{
			Out.Grip = DrillAt.TransformPosition(DrillGrip);
			Out.Axis = DrillAt.TransformVectorNoScale(DrillGripUp);
			Out.Finger = DrillAt.TransformVectorNoScale(FVector(1.f, -0.12f, -0.1f));
			Out.Hold = HoldHandle;
			Out.Index = 0.45f;
		}
		break;
	case ETDHandsPose::Task:
		if (const FTask& Its = Tasks[bLeftSide ? 0 : 1]; Its.bOn && Camera != nullptr)
		{
			const FTransform Eye = Camera->GetComponentTransform();
			Out.Grip = Its.bInView ? Its.At : Seen(Eye.InverseTransformPosition(Its.At));
			if (!Its.Face.IsNearlyZero())
			{
				// the palm flat on it, the fingers up and a little in
				Out.Palm = -(Its.bInView ? Its.Face : Eye.InverseTransformVectorNoScale(Its.Face)).GetSafeNormal();
				Out.Finger = FVector::VectorPlaneProject(FVector(0.15f, -0.3f * Side, 0.95f), Out.Palm);
				Out.Hold = HoldLoose;
				Out.Loose = 1.f;
			}
			else if (!Its.Thumb.IsNearlyZero())
			{
				const FVector Away = -(Its.bInView ? Its.Thumb : Eye.InverseTransformVectorNoScale(Its.Thumb)).GetSafeNormal();
				const FVector Lie = FVector::VectorPlaneProject(Its.bInView ? Its.Points : Eye.InverseTransformVectorNoScale(Its.Points), Away).GetSafeNormal(UE_SMALL_NUMBER, FVector(0.f, -Side, 0.f));
				float S, C;
				FMath::SinCos(&S, &C, FMath::DegreesToRadians(SheetTurn));
				Out.Finger = S * Away + C * Lie;
				Out.Palm = S * Lie - C * Away;
				Out.Hold = HoldSheet;
				Out.Loose = Its.Loose;
			}
			else if (Its.bThick)
			{
				Out.Axis = Its.bInView ? Its.Along : Eye.InverseTransformVectorNoScale(Its.Along);
				Out.Finger = FVector(1.f, -0.35f * Side, 0.1f);
				Out.Hold = HoldHandle;
				Out.Loose = Its.Loose;
			}
			else if (!Its.Along.IsNearlyZero())
			{
				// over it from outside, as on a handrail that runs along beside him
				const FVector Runs = Eye.InverseTransformVectorNoScale(Its.Along);
				Out.Finger = FVector(1.f, -0.55f * Side, -0.05f);
				Out.Palm = FVector(0.f, -0.35f * Side, -0.9f);
				Out.Axis = Runs * (Runs.X >= 0.f ? -Side : Side);
				Out.Hold = HoldRope;
				Out.Loose = Its.Loose;
			}
			else
			{
				Out.Finger = Out.Grip.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector) + FVector(0.25f, 0.f, 0.f);
				Out.Palm = FVector(0.f, -0.45f * Side, -0.85f);
				Out.Hold = HoldLoose;
				Out.Loose = Its.Loose;
			}
			break;
		}
		[[fallthrough]];
	default:             // hanging by the hips, out of sight
		Out.Grip = FVector(6.f, 26.f * Side, -78.f);
		Out.Finger = FVector(0.1f, 0.f, -1.f);
		Out.Hold = HoldLoose;
		if (const float Raised = Nerves != nullptr ? Nerves->GetGuard() : 0.f; Raised > 0.01f)
		{
			const float Guard = 1.f - FMath::Square(1.f - Raised);      // up at once, down late
			// frightened, with nothing in his hands: the left one goes up against whatever it is, the right one half way
			const FVector Up = bLeftSide ? FVector(35.f, -11.5f, -11.f) : FVector(27.f, 13.f, -23.f);
			Out.Grip = FMath::Lerp(Out.Grip, Up, Guard);
			Out.Finger = FMath::Lerp(Out.Finger, bLeftSide ? FVector(0.18f, 0.24f, 0.95f) : FVector(0.55f, -0.42f, 0.72f), Guard);
			Out.Palm = FMath::Lerp(Out.Palm, bLeftSide ? FVector(0.97f, 0.12f, -0.2f) : FVector(0.35f, -0.9f, -0.25f), Guard);
		}
		break;
	}
	if (Pose != ETDHandsPose::Down)   // nobody holds a hand perfectly still
	{
		Out.Grip += 0.12f * FVector(FMath::Sin(Now * 1.7f + Side), FMath::Sin(Now * 1.3f + 2.f * Side), FMath::Sin(Now * 1.9f - Side));
	}
	Out.Finger.Normalize();
	Out.Palm.Normalize();
	Out.Axis = Out.Axis.GetSafeNormal();
	return Out;
}

void UTDHandsComponent::Place(int32 Bone, const FQuat& Delta, const FVector& At)
{
	if (Bone != INDEX_NONE)
	{
		Posed[Bone] = FTransform(Delta * Rest[Bone].GetRotation(), At, Rest[Bone].GetScale3D());
		Placed[Bone] = true;
	}
}

void UTDHandsComponent::Solve(FArm& A, float Alpha)
{
	const FQuat Frame = MeshToCamera.GetRotation().Inverse() * A.Frame;
	const FVector F = Frame.GetAxisX();
	const FVector T = Frame.GetAxisY();
	const FVector P = A.Handed * FVector::CrossProduct(F, T);
	const FQuat HandDelta = TDHands::PairToPair(A.F, A.T, F, T);
	const FVector Wrist = MeshToCamera.InverseTransformPosition(A.Grip) - F * A.Along - P * A.Depth;

	// two bones from the shoulder to the wrist, or as far towards it as they reach
	FVector Shoulder = MeshToCamera.InverseTransformPosition(ShoulderOf(A));
	const FVector Dir = (Wrist - Shoulder).GetSafeNormal(KINDA_SMALL_NUMBER, FVector::ForwardVector);
	// the last few centimetres towards a rope come from leaning over to it
	Shoulder += Dir * (Stays * FMath::Clamp(static_cast<float>((Wrist - Shoulder).Size()) - 0.97f * (A.LenU + A.LenL), 0.f, 12.f));
	const float D = FMath::Clamp(static_cast<float>((Wrist - Shoulder).Size()), FMath::Abs(A.LenU - A.LenL) + 1.f, A.LenU + A.LenL - 0.5f);
	const float Along = (A.LenU * A.LenU - A.LenL * A.LenL + D * D) / (2.f * D);
	const float Out = FMath::Sqrt(FMath::Max(A.LenU * A.LenU - Along * Along, 0.f));
	const FVector WristAt = Shoulder + Dir * D;
	const FVector Pole = MeshToCamera.InverseTransformVectorNoScale(LevelTurn().UnrotateVector(FVector(-0.2f, A.bLeft ? -0.55f : 0.55f, -1.f)));
	FVector Hang = Pole - (Pole | Dir) * Dir;
	if (!Hang.Normalize())
	{
		Hang = FVector::CrossProduct(Dir, FVector::ForwardVector).GetSafeNormal();
	}
	// The elbow can swing round the line from the shoulder to the wrist. It hangs down and out by itself and goes where the
	// wrist has less to twist and to bend.
	struct FTry { FVector Elbow, U, L, Hinge; FQuat Lower; float Roll, Bend; };
	auto At = [&](float Swivel)
	{
		FTry R;
		const FVector B = FQuat(Dir, FMath::DegreesToRadians(Swivel)).RotateVector(Hang);
		R.Elbow = Shoulder + Dir * Along + B * Out;
		R.U = (R.Elbow - Shoulder).GetSafeNormal();
		R.L = (WristAt - R.Elbow).GetSafeNormal();
		R.Hinge = FVector::CrossProduct(B, Dir).GetSafeNormal();
		R.Lower = TDHands::PairToPair(A.DirL, A.Hinge, R.L, R.Hinge);
		R.Roll = TDHands::TwistAbout(HandDelta * R.Lower.Inverse(), R.L);
		R.Bend = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(static_cast<float>(HandDelta.RotateVector(A.DirL) | R.L), -1.f, 1.f)));
		return R;
	};
	float Best = 0.f, BestCost = TNumericLimits<float>::Max();
	for (float S = -70.f; S <= 70.f; S += 10.f)
	{
		const FTry R = At(S);
		const float Cost = FMath::Square(R.Roll / 70.f) + 0.8f * FMath::Square(R.Bend / 45.f) + 0.7f * FMath::Square(S / 55.f);
		if (Cost < BestCost)
		{
			BestCost = Cost;
			Best = S;
		}
	}
	A.Swivel = A.bPlaced ? FMath::Lerp(A.Swivel, Best, Alpha * 0.5f) : Best;
	const FTry R = At(A.Swivel);
	A.Roll = R.Roll;
	A.Bend = R.Bend;
	A.ElbowAt = R.Elbow;

	const FQuat Upper = TDHands::PairToPair(A.DirU, A.Hinge, R.U, R.Hinge);
	const FVector RestElbow = Rest[A.Lower].GetLocation();
	Place(A.Upper, Upper, Shoulder);
	Place(A.Lower, R.Lower, R.Elbow);
	Place(A.HalfElbow, FQuat::Slerp(Upper, R.Lower, 0.5f), R.Elbow);
	for (int32 I = 0; I < 2; ++I)
	{
		if (A.ForeTwist[I] != INDEX_NONE)
		{
			const FQuat Share(R.L, FMath::DegreesToRadians(R.Roll * TDHands::RollShare[I]));
			Place(A.ForeTwist[I], Share * R.Lower, R.Elbow + R.Lower.RotateVector(Rest[A.ForeTwist[I]].GetLocation() - RestElbow));
		}
	}
	Place(A.Hand, HandDelta, WristAt);
	A.Fist = WristAt + F * A.Along + P * A.Depth;

	// the fingers: each joint turns in the hand at rest and carries the ones after it, then the hand carries them all
	const FVector RestWrist = Rest[A.Hand].GetLocation();
	for (int32 K = 0; K < 5; ++K)
	{
		FQuat Before = FQuat::Identity, Turned = FQuat::Identity;
		FVector Shift = FVector::ZeroVector;
		for (int32 J = 0; J < 3; ++J)
		{
			const float* G = A.Angles[K][J];
			const bool bThumbTip = K == 4 && J > 0;
			const FQuat Q = bThumbTip ? TDHands::Turn(A.ThumbAlong, A.ThumbPad, G[0])
				: TDHands::Turn(A.F, A.T, G[1]) * TDHands::Turn(A.F, A.P, G[0]) * TDHands::Turn(A.P, A.T, G[2]);
			const int32 Joint = A.Fingers[K].Joint[J];
			const FVector From = Rest[Joint].GetLocation();
			const FVector To = Turned.RotateVector(From) + Shift;
			Before = Turned;
			Turned = Turned * Q;
			Shift = To - Turned.RotateVector(From);
			Place(Joint, HandDelta * Turned, WristAt + HandDelta.RotateVector(To - RestWrist));
			const int32 Half = A.Fingers[K].Half[J];
			if (Half != INDEX_NONE)
			{
				const FVector HalfAt = Turned.RotateVector(Rest[Half].GetLocation()) + Shift;
				Place(Half, HandDelta * FQuat::Slerp(Before, Turned, 0.5f), WristAt + HandDelta.RotateVector(HalfAt - RestWrist));
			}
		}
	}
}

void UTDHandsComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!bReady)
	{
		bReady = InitArms();
		if (!bReady)
		{
			return;
		}
	}
	if (SuitLogAt > 0.0 && GetWorld()->GetTimeSeconds() > SuitLogAt)
	{
		SuitLogAt = 0.0;
		LogSuit(true);
		FScreenshotRequest::RequestScreenshot(TEXT("TD_SuitShot"), false, true);
	}
	TickDrill(DeltaTime);
	const ETDHandsPose Pose = CurrentPose();
	const bool bClimbing = ForcedPose == ETDHandsPose::Ascend || (Rope != nullptr && Rope->GetFeedSpeed() < -2.f);
	if (Pose == ETDHandsPose::Ascend && bClimbing)   // the hand ascender only moves while you climb
	{
		StrokePhase += DeltaTime * 5.5f;   // a stroke a little under every 1.2 s
	}
	const float Alpha = 1.f - FMath::Exp(-Responsiveness * DeltaTime);
	// On a rope he bends his neck and not his back: when he looks down along it his shoulders stay level, and his hands still reach it.
	const bool bLevel = Pose == ETDHandsPose::Rope || Pose == ETDHandsPose::Ascend || (Pose == ETDHandsPose::Rig && !bRiggingSpot && RigsOut()) || (Pose == ETDHandsPose::Task && (Tasks[0].bBelow || Tasks[1].bBelow));
	Stays = FMath::Lerp(Stays, bLevel ? 0.85f : 0.f, 1.f - FMath::Exp(-7.f * DeltaTime));
	// Hands that hold on to something out there stay on it when he only turns his head; they do not swing along with his eyes and come back.
	const FQuat Eye = Camera != nullptr ? Camera->GetComponentQuat() : FQuat::Identity;
	if (bHadEye && (Pose == ETDHandsPose::Rope || Pose == ETDHandsPose::Ascend || Pose == ETDHandsPose::Task || (Pose == ETDHandsPose::Rig && (bRiggingSpot || RigsOut()))))
	{
		const FQuat Turned = Eye.Inverse() * LastEye;
		for (FArm* A : {&Left, &Right})
		{
			if (A->bPlaced)
			{
				A->Grip = Seen(Turned.RotateVector(Unseen(A->Grip)));
				A->Frame = Turned * A->Frame;
			}
		}
	}
	LastEye = Eye;
	bHadEye = Camera != nullptr;
	for (bool& B : Placed)
	{
		B = false;
	}
	for (FArm* A : {&Left, &Right})
	{
		if (Pose == ETDHandsPose::Pistol)
		{
			// with the gun, exactly: a hand that trailed behind it would slide about on the grip
			const TDPistolGrips::FHandPose Hand = A->bLeft ? TDPistolGrips::LeftHand(PistolPicture, PistolAt) : TDPistolGrips::RightHand(PistolPicture, PistolAt);
			A->Grip = Hand.Wrist;
			A->Frame = Hand.Frame;
			A->Along = 0.f;
			A->Depth = 0.f;
			FMemory::Memcpy(A->Angles, Hand.Angles, sizeof(A->Angles));
			Solve(*A, Alpha);
			A->bPlaced = true;
			continue;
		}
		const FAim Want = Aim(Pose, A->bLeft);
		if (!A->bLeft) { bBrakes = Want.bBrakes; }
		const TDHands::FSeat& Seat = TDHands::Seats[Want.Hold];
		FVector F, T;
		if (!Want.Axis.IsZero())
		{
			// Round a rope or a handle the hand can turn freely about it: it goes mostly where the forearm points, which keeps
			// the wrist nearly straight.
			const FVector Reach = (Want.Grip - MeshToCamera.TransformPosition(A->ElbowAt)).GetSafeNormal();
			FVector N = A->bPlaced ? FMath::Lerp(Want.Finger, Reach, 0.55f) : Want.Finger;
			N = (N - (N | Want.Axis) * Want.Axis).GetSafeNormal(KINDA_SMALL_NUMBER, FVector::ForwardVector);
			float S, C;
			FMath::SinCos(&S, &C, FMath::DegreesToRadians(Seat.Lean));
			F = N * C + Want.Axis * S;
			T = Want.Axis * C - N * S;
		}
		else
		{
			F = Want.Finger;
			const FVector P = (Want.Palm - (Want.Palm | F) * F).GetSafeNormal(KINDA_SMALL_NUMBER, FVector::UpVector);
			T = A->Handed * FVector::CrossProduct(P, F).GetSafeNormal();
		}
		const FQuat Frame = FRotationMatrix::MakeFromXY(F, T).ToQuat();
		const float Jolt = Nerves != nullptr ? Nerves->GetJolt() : 0.f;
		// a fright is quicker than anything he means to do, and on the drill they go wherever that goes
		const float Step = A->bPlaced && Pose != ETDHandsPose::Drill ? FMath::Max(Alpha, 1.f - FMath::Exp(-26.f * Jolt * DeltaTime)) : 1.f;
		A->Grip = FMath::Lerp(A->Grip, Want.Grip, Step);
		if (!Want.Axis.IsZero() && Want.bOnRope)
		{
			// Once it has closed round the rope it stays on it, however the rope swings, and only slides along it: easing towards it left the fist a hand's breadth beside it.
			A->Held = FMath::Min(A->Held + 2.5f * DeltaTime, 1.f);
			A->Grip -= FMath::SmoothStep(0.f, 1.f, A->Held) * FVector::VectorPlaneProject(A->Grip - Want.Grip, Want.Axis.GetSafeNormal());
		}
		else
		{
			A->Held = 0.f;
		}
		A->Frame = FQuat::Slerp(A->Frame, Frame, Step);
		A->Along = FMath::Lerp(A->Along, Seat.Along, Step);
		A->Depth = FMath::Lerp(A->Depth, Seat.Depth, Step);
		for (int32 K = 0; K < 5; ++K)
		{
			for (int32 J = 0; J < 3; ++J)
			{
				for (int32 I = 0; I < 3; ++I)
				{
					const float Goal = FMath::Lerp(TDHands::Angles[Want.Hold][K][J][I], TDHands::Angles[TDHands::HoldLoose][K][J][I], FMath::Clamp(K == 0 ? Want.Loose + Want.Index : Want.Loose, 0.f, 1.f));
					A->Angles[K][J][I] = FMath::Lerp(A->Angles[K][J][I], Goal, Step);
				}
			}
		}
		// shaking is laid on top, so that it is never smoothed away
		const FVector Still = A->Grip;
		const FQuat StillFrame = A->Frame;
		if (Nerves != nullptr)
		{
			const int32 Which = A->bLeft ? 1 : 0;
			A->Grip += Nerves->GetShake(Which) + (Pose != ETDHandsPose::Down ? Jolt * FVector(-1.6f, 0.f, 0.9f) : FVector::ZeroVector);
			A->Frame = Nerves->GetShakeTurn(Which).Quaternion() * A->Frame;
		}
		Solve(*A, Alpha);
		A->Grip = Still;
		A->Frame = StillFrame;
		A->bPlaced = true;
	}
	// what Solve did not place follows its parent; the mesh wants every bone from its parent
	for (int32 I = 0; I < Posed.Num(); ++I)
	{
		const int32 Up = Parents[I];
		if (!Placed[I])
		{
			Posed[I] = Up != INDEX_NONE ? RestLocal[I] * Posed[Up] : RestLocal[I];
		}
		Arms->BoneSpaceTransforms[I] = Up != INDEX_NONE ? Posed[I].GetRelativeTransform(Posed[Up]) : Posed[I];
	}
	Arms->RefreshBoneTransforms();
	if (Rope != nullptr && Camera != nullptr && Rope->IsClippedIn())
	{
		// The loose end runs through the brake hand as it is posed, out at the little finger.
		float S, C;
		FMath::SinCos(&S, &C, FMath::DegreesToRadians(TDHands::Seats[TDHands::HoldRope].Lean));
		const FVector Axis = Right.Frame.GetAxisX() * S + Right.Frame.GetAxisY() * C;
		const FTransform Cam = Camera->GetComponentTransform();
		Rope->DrawInHands(DeltaTime, bBrakes && (Pose == ETDHandsPose::Rope || Pose == ETDHandsPose::Rig), Cam.TransformPosition(Unseen(MeshToCamera.TransformPosition(Right.Fist))), -Cam.TransformVectorNoScale(Unseen(Axis)).GetSafeNormal());
	}
	UpdateGear();
	DrawRigging();
	WatchRigging(DeltaTime);
}

UStaticMeshComponent* UTDHandsComponent::MakeGear(const TSoftObjectPtr<UStaticMesh>& Mesh, const TCHAR* Name)
{
	AActor* Owner = GetOwner();
	UStaticMesh* Asset = Mesh.LoadSynchronous();
	if (Owner == nullptr || Asset == nullptr)
	{
		return nullptr;
	}
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner, Name);
	C->SetStaticMesh(Asset);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	C->SetLightingChannels(true, true, false);
	C->SetUsingAbsoluteLocation(true);
	C->SetUsingAbsoluteRotation(true);
	C->SetupAttachment(Owner->GetRootComponent());
	C->RegisterComponent();
	C->SetVisibility(false);
	return C;
}

bool UTDHandsComponent::GetFist(bool bLeftSide, FVector& OutWorld) const
{
	const FArm& Arm = bLeftSide ? Left : Right;
	if (!bReady || Arms == nullptr || !Arm.bPlaced)
	{
		return false;
	}
	OutWorld = Arms->GetComponentTransform().TransformPosition(Arm.Fist);
	if (Camera != nullptr)
	{
		// the arms are drawn with a narrower view: a rope at the fist's own place would run past beside it
		const FTransform Cam = Camera->GetComponentTransform();
		OutWorld = Cam.TransformPosition(Unseen(Cam.InverseTransformPosition(OutWorld)));
	}
	return true;
}

bool UTDHandsComponent::GetPinch(bool bLeftSide, FVector& OutInView) const
{
	const FArm& Arm = bLeftSide ? Left : Right;
	if (!bReady || Arms == nullptr || !Arm.bPlaced)
	{
		return false;
	}
	OutInView = MeshToCamera.TransformPosition(Arm.Fist);
	return true;
}

void UTDHandsComponent::Takes(AActor* Thing) const
{
	USceneComponent* Root = Thing != nullptr ? Thing->GetRootComponent() : nullptr;
	if (Root == nullptr || Camera == nullptr || Root->GetAttachParent() == Camera)
	{
		return;
	}
	Root->AttachToComponent(Camera, FAttachmentTransformRules::KeepWorldTransform);
	Root->SetRelativeLocation(AsSeen(Root->GetRelativeLocation()));
	Thing->ForEachComponent<UPrimitiveComponent>(false, [](UPrimitiveComponent* Piece) { Piece->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson); });
}

void UTDHandsComponent::LetsGo(AActor* Thing) const
{
	USceneComponent* Root = Thing != nullptr ? Thing->GetRootComponent() : nullptr;
	if (Root == nullptr || Camera == nullptr || Root->GetAttachParent() != Camera)
	{
		return;
	}
	const FVector At = Root->GetRelativeLocation();
	Root->SetRelativeLocation(FVector(At.X * Narrow(), At.Y, At.Z));
	Root->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
	Thing->ForEachComponent<UPrimitiveComponent>(false, [](UPrimitiveComponent* Piece) { Piece->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::None); });
}

void UTDHandsComponent::Drills(const FVector& Hole, const FVector& Out, float Deep, const AActor* Thing, bool bCore)
{
	if (Camera == nullptr || GetWorld() == nullptr) { return; }
	const double Now = GetWorld()->GetTimeSeconds();
	if (DrillsAt < 0.0 || Now > DrillsAt + 0.25 || FVector::DistSquared(Hole, DrillSpot) > 1.0)
	{
		// a new hole: where the rock begins there, and square to it as well as he can
		const FVector Eye = Camera->GetComponentLocation(), Way = (Hole - Eye).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		FVector Face = Out.GetSafeNormal();
		DrillSpot = DrillHole = Hole;
		FCollisionQueryParams Free(SCENE_QUERY_STAT(TDDrill), true, GetOwner());
		if (Thing != nullptr) { Free.AddIgnoredActor(Thing); }
		FHitResult Hit;
		if (Face.IsNearlyZero() && GetWorld()->LineTraceSingleByChannel(Hit, Eye, Hole + Way * 60.0, ECC_Visibility, Free) && FVector::Dist(Hit.ImpactPoint, Hole) < 60.0)
		{
			DrillHole = Hit.ImpactPoint;
			Face = Hit.ImpactNormal;
		}
		DrillInto = (Face.IsNearlyZero() ? Way : 0.4 * Way - 0.6 * Face).GetSafeNormal(UE_SMALL_NUMBER, Way);
	}
	DrillsAt = Now;
	DrillDeep = Deep - (bCore ? 4.5f : 0.f);
	bCoreDrill = bCore;
}

void UTDHandsComponent::TickDrill(float DeltaTime)
{
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bOn = DrillsAt >= 0.0 && Now - DrillsAt < 0.12 && Camera != nullptr;
	DrillUp = FMath::FInterpConstantTo(DrillUp, bOn ? 1.f : 0.f, DeltaTime, bOn ? 2.8f : 3.4f);
	if (DrillGear == nullptr && bOn)
	{
		DrillGear = MakeGear(bCoreDrill ? CoreDrillMesh : DrillMesh, TEXT("TDGearDrill"));
		if (DrillGear != nullptr)
		{
			DrillGear->SetUsingAbsoluteLocation(false);
			DrillGear->SetUsingAbsoluteRotation(false);
			DrillGear->AttachToComponent(Camera, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			DrillGear->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
			DrillGear->SetVisibleInRayTracing(false);
		}
	}
	if (DrillGear == nullptr) { DrillUp = 0.f; return; }
	if (bOn && DrillUp < 0.1f)
	{
		if (UStaticMesh* Asset = (bCoreDrill ? CoreDrillMesh : DrillMesh).LoadSynchronous()) { DrillGear->SetStaticMesh(Asset); }
	}
	DrillGear->SetVisibility(DrillUp > 0.f);
	if (DrillUp <= 0.f || Camera == nullptr) { return; }
	const FTransform Cam = Camera->GetComponentTransform();
	const FVector Hole = Cam.InverseTransformPosition(DrillHole), In = Cam.InverseTransformPosition(DrillHole + DrillInto * 10.0);
	const FVector Into = (AsSeen(In) - AsSeen(Hole)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	const FQuat Turn = FRotationMatrix::MakeFromXZ(Into, FVector(0.0, -0.10, 1.0)).ToQuat();
	FVector Tip = AsSeen(Hole) + Into * DrillDeep;
	// No further than his arm reaches: then the drill is held nearer on the way that he looks, and its bit is still seen where the hole is. Nor in his face.
	const FVector Look = Tip.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector), Grip = Turn.RotateVector(TDHands::DrillGrip), Shoulder = ShoulderOf(Right);
	for (int32 I = 0; I < 200 && FVector::Dist(Tip + Grip, Shoulder) > 60.0 && Tip.X > 45.0; ++I) { Tip -= Look; }
	for (int32 I = 0; I < 25 && (Tip + Grip).X < 27.0; ++I) { Tip += Look; }
	if (bOn && DrillUp > 0.95f) { Tip += FMath::VRand() * 0.07; }
	const float Share = FMath::SmoothStep(0.f, 1.f, DrillUp);
	const FTransform Low(FRotator(-28.0, -6.0, 0.0), FVector(58.0, 14.0, -58.0));
	DrillAt = FTransform(FQuat::Slerp(Low.GetRotation(), Turn, Share), FMath::Lerp(Low.GetLocation(), Tip, Share));
	DrillGear->SetRelativeLocationAndRotation(DrillAt.GetLocation(), DrillAt.GetRotation());
}

void UTDHandsComponent::UpdateGear()
{
	const bool bClipped = Rope != nullptr && Rope->IsClippedIn();
	const bool bClimbing = bClipped && Rope->IsOnAscenders();
	TArray<FVector> Points;
	if (bClipped)
	{
		Rope->GetSeenRopePoints(Points, 1);
	}
	const bool bShow = Camera != nullptr && Points.Num() >= 2;
	if (Descender != nullptr) { Descender->SetVisibility(bShow && !bClimbing); }
	if (Croll != nullptr) { Croll->SetVisibility(bShow && bClimbing); }
	if (HandAscender != nullptr) { HandAscender->SetVisibility(bShow && bClimbing); }
	if (!bShow)
	{
		return;
	}
	// The rope ends in front of the belly; the gear sits on it just above, facing you, +Z up the rope.
	const FVector End = Points.Last();
	const FVector Above = Points[Points.Num() - 2];
	const FVector Up = (Above - End).GetSafeNormal();
	const FTransform Cam = Camera->GetComponentTransform();
	const FRotator Facing = FRotationMatrix::MakeFromZX(Up, -Rope->GetHips().GetRotation().GetForwardVector()).Rotator();      // to his belly, and not after his eyes
	if (Descender != nullptr && !bClimbing)
	{
		Descender->SetWorldLocationAndRotation(End + Up * DescenderUpRopeCm, Facing);
	}
	if (bClimbing)
	{
		if (Croll != nullptr)
		{
			Croll->SetWorldLocationAndRotation(End + Up * CrollUpRopeCm, Facing);
		}
		if (HandAscender != nullptr)
		{
			// on the rope beside the left fist, its handle in it. The fist is taken from the posed hand, not from where it is
			// going, so that they move together.
			FVector Hand = Cam.TransformPosition(Unseen(Left.Grip)), Along = FVector::UpVector;
			GetFist(true, Hand);
			const FVector Fist = Cam.InverseTransformPosition(Hand);
			ClosestOnRope(Fist, Along);
			const FVector OnRope = ClosestOnRope(Fist - TDHands::OnRopeTurn(Along).RotateVector(TDHands::AscenderGrip), Along);
			const FVector InHand = Fist - TDHands::OnRopeTurn(Along).RotateVector(TDHands::AscenderGrip);      // off the rope while he puts it on again further up
			HandAscender->SetWorldLocationAndRotation(Cam.TransformPosition(FMath::Lerp(OnRope, InHand, FMath::Min(1.0, 3.0 * JammerOff()))), Cam.GetRotation() * TDHands::OnRopeTurn(Along));
		}
	}
}

void UTDHandsComponent::LogSuit(bool bFollowUp) const
{
	if (!bFollowUp && GetWorld() != nullptr) { SuitLogAt = GetWorld()->GetTimeSeconds() + 3.0; }
	if (Arms == nullptr) { UE_LOG(LogTemp, Display, TEXT("TD_ShowSuit: no arms")); return; }
	UE_LOG(LogTemp, Display, TEXT("TD_ShowSuit: arms vis %d reg %d rendered %d bones %d at %s bounds %s"), Arms->IsVisible(), Arms->IsRegistered(),
		Arms->WasRecentlyRendered(), Rest.Num(), *Arms->GetComponentLocation().ToString(), *Arms->Bounds.ToString());
	for (const FArm* A : {&Left, &Right})
	{
		UE_LOG(LogTemp, Display, TEXT("TD_ShowSuit: %s fist %s elbow %s (camera, cm), swivel %.0f, wrist rolled %.0f and bent %.0f, handed %.0f, arm %.1f + %.1f cm"),
			A->bLeft ? TEXT("left") : TEXT("right"), *MeshToCamera.TransformPosition(A->Fist).ToString(), *MeshToCamera.TransformPosition(A->ElbowAt).ToString(),
			A->Swivel, A->Roll, A->Bend, A->Handed, A->LenU, A->LenL);
	}
	for (int32 I = 0; I < Arms->GetNumMaterials(); ++I)
	{
		const UMaterialInterface* M = Arms->GetMaterial(I);
		UE_LOG(LogTemp, Display, TEXT("TD_ShowSuit: slot %d %s"), I, M ? *M->GetName() : TEXT("none"));
	}
}
