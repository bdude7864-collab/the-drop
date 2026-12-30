// THE DROP - UE 5.8 wrapper around TD::Rope::RopeSolver.
#include "TDRopeComponent.h"

#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Rope/TDRopeRay.h"
#include "Rope/TDRopeVisual.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

#include <vector>

namespace TDRopeUnits
{
constexpr double CmPerM = 100.0;
constexpr double MPerCm = 0.01;

inline TD::Rope::Vec3 ToSolverPos(const FVector& Cm) { return TD::Rope::Vec3(Cm.X * MPerCm, Cm.Y * MPerCm, Cm.Z * MPerCm); }
inline TD::Rope::Vec3 ToSolverDir(const FVector& Dir) { return TD::Rope::Vec3(Dir.X, Dir.Y, Dir.Z); }
inline FVector ToUnrealPos(const TD::Rope::Vec3& M) { return FVector(M.X * CmPerM, M.Y * CmPerM, M.Z * CmPerM); }
inline FVector ToUnrealDir(const TD::Rope::Vec3& Dir) { return FVector(Dir.X, Dir.Y, Dir.Z); }
} // namespace TDRopeUnits

// ---------------------------------------------------------------------------------------------
bool FTDRopeTraceAdapter::Raycast(const TD::Rope::Vec3& From, const TD::Rope::Vec3& To, TD::Rope::RayHit& OutHit) const
{
	if (Component == nullptr) { return false; }
	UWorld* World = Component->GetWorld();
	if (World == nullptr) { return false; }

	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(TDRopeWrapTrace), false, Component->GetOwner());
	FHitResult Hit;
	const FVector Start = TDRopeUnits::ToUnrealPos(From);
	const FVector End = TDRopeUnits::ToUnrealPos(To);
	if (!TDRopeRay::Meets(World, Hit, Start, End, QueryParams)) { return false; }
	if (Hit.bStartPenetrating) { return false; }

	OutHit.Point = TDRopeUnits::ToSolverPos(Hit.ImpactPoint);
	OutHit.Normal = TDRopeUnits::ToSolverDir(Hit.ImpactNormal);
	OutHit.Sharpness = Component->GetSharpnessAt(Hit.ImpactPoint); // TODO(M1): from the physical material (limestone lip vs. rounded concrete)
	return true;
}

void FTDRopeListenerAdapter::OnCatch(const TD::Rope::CatchEvent& Event)
{
	if (Component != nullptr)
	{
		Component->OnRopeCaught.Broadcast(static_cast<float>(Event.PeakForce), static_cast<float>(Event.FallFactor));
	}
}

void FTDRopeListenerAdapter::OnRopeEnd(bool bKnotHeld)
{
	if (Component != nullptr)
	{
		Component->OnRopeEnd.Broadcast(bKnotHeld);
	}
}

void FTDRopeListenerAdapter::OnJoint(bool bGoingDown)
{
	if (Component != nullptr)
	{
		Component->OnRopeJoint.Broadcast(bGoingDown);
	}
}

void FTDRopeListenerAdapter::OnContactDamage(int ContactIndex, double Damage01)
{
	if (Component != nullptr)
	{
		Component->OnRopeDamage.Broadcast(static_cast<int32>(ContactIndex), static_cast<float>(Damage01));
	}
}

// ---------------------------------------------------------------------------------------------
UTDRopeComponent::UTDRopeComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderFinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (CylinderFinder.Succeeded())
	{
		RopeSegmentMesh = CylinderFinder.Object;
	}
}

void UTDRopeComponent::BindAdapters()
{
	TraceAdapter.Component = this;
	ListenerAdapter.Component = this;
	Solver.SetCollision(&TraceAdapter);
	Solver.SetListener(&ListenerAdapter);
}

void UTDRopeComponent::BeginPlay()
{
	Super::BeginPlay();
	BindAdapters();
	PushParamsToSolver();

	// Run before the CharacterMovementComponent so its tick sees the velocity we set.
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->PrimaryComponentTick.AddPrerequisite(this, PrimaryComponentTick);
	}

	// Loaded here rather than in the constructor so the audio import can replace them while the editor runs.
	if (ClipSound == nullptr)
	{
		ClipSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/S_TD_Karabiner.S_TD_Karabiner"), nullptr, LOAD_NoWarn);
	}
	if (AscendSound == nullptr)
	{
		AscendSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/S_TD_AscenderClick.S_TD_AscenderClick"), nullptr, LOAD_NoWarn);
	}
	if (DescendLoopSound == nullptr)
	{
		DescendLoopSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/S_TD_DescenderLoop.S_TD_DescenderLoop"), nullptr, LOAD_NoWarn);
	}

	// The visible rope lives in world space on its own instanced mesh, so it never moves with the climber.
	AActor* Owner = GetOwner();
	if (bDrawRopeMesh && RopeSegmentMesh != nullptr && Owner != nullptr && Owner->GetRootComponent() != nullptr)
	{
		if (RopeMaterial == nullptr)
		{
			RopeMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Materials/M_TD_Rope.M_TD_Rope"), nullptr, LOAD_NoWarn);
		}
		RopeVisual = NewObject<UInstancedStaticMeshComponent>(Owner, TEXT("TDRopeVisual"));
		RopeVisual->SetupAttachment(Owner->GetRootComponent());
		RopeVisual->SetUsingAbsoluteLocation(true);
		RopeVisual->SetUsingAbsoluteRotation(true);
		RopeVisual->SetUsingAbsoluteScale(true);
		RopeVisual->SetMobility(EComponentMobility::Movable);
		RopeVisual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		RopeVisual->SetCanEverAffectNavigation(false);
		RopeVisual->SetStaticMesh(RopeSegmentMesh);
		if (RopeMaterial != nullptr)
		{
			RopeVisual->SetMaterial(0, RopeMaterial);
		}
		RopeVisual->RegisterComponent();
		RopeVisual->SetWorldTransform(FTransform::Identity);
	}
}

// The hips follow the eyes, a little late: a glance to the side leaves the rope where it hangs, whoever turns right round takes
// it along. The head is beside the rope and not behind it. At the wall the device comes as close as the rock leaves room.
void UTDRopeComponent::TurnFront(float DeltaTime)
{
	constexpr double Reach = 32.0, Beside = 6.0, Glance = 35.0, Clear = 4.0;
	const AActor* Owner = GetOwner();
	const UWorld* World = GetWorld();
	if (Owner == nullptr || World == nullptr || !Solver.IsClippedIn())
	{
		Front = FVector::ZeroVector;
		FrontCm = -1.0;
		BrakeIn = 0.0;
		return;
	}
	const bool bNew = FrontCm < 0.0;
	const double Eyes = Owner->GetActorRotation().Yaw;
	const double Off = bNew ? 0.0 : FMath::FindDeltaAngleDegrees(Eyes, FrontYaw) * FMath::Exp(-1.2 * DeltaTime);
	FrontYaw = Eyes + FMath::Clamp(Off, -Glance, Glance);
	const FVector Fwd = FRotator(0.0, FrontYaw, 0.0).Vector();
	double Free = Reach;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(TDRopeFront), false, Owner);
	for (const double Up : {0.0, 60.0})      // at the device and before the face
	{
		FHitResult Hit;
		const FVector From = Owner->GetActorLocation() + FVector(0.0, 0.0, Up);
		if (World->LineTraceSingleByObjectType(Hit, From, From + Fwd * (Reach + Clear), FCollisionObjectQueryParams(ECC_WorldStatic), Params))
		{
			Free = FMath::Min(Free, Hit.Distance - Clear);
		}
	}
	Free = FMath::Max(Free, 10.0);
	FrontCm = bNew ? Free : FMath::Lerp(FrontCm, Free, 1.0 - FMath::Exp(-10.0 * DeltaTime));
	Front = Fwd * FrontCm + FVector(Fwd.Y, -Fwd.X, 0.0) * Beside;
	HipsAt = TDRopeUnits::ToUnrealPos(Solver.GetPosition()) + Front;
}

// At the end of the rope's own tick. As long as the hands draw it later in the frame they do that better: they know where the fists are.
void UTDRopeComponent::Draw(float DeltaTime)
{
	TurnFront(DeltaTime);
	if (GFrameCounter > DrawnByHands + 1)
	{
		BrakeIn = 0.0;
		UpdateRopeVisual();
	}
}

void UTDRopeComponent::DrawInHands(float DeltaTime, bool bHolds, const FVector& At, const FVector& Out)
{
	DrawnByHands = GFrameCounter;
	BrakeIn = FMath::Lerp(BrakeIn, bHolds ? 1.0 : 0.0, 1.0 - FMath::Exp(-10.0 * DeltaTime));
	if (bHolds)
	{
		BrakeAt = At - HipsAt;
		BrakeOut = Out;
	}
	UpdateRopeVisual();
}

void UTDRopeComponent::GetSeenRopePoints(TArray<FVector>& OutPoints, int32 SamplesPerSpan) const
{
	// a loop under an anchor needs 36 pieces to be round; a rope that hangs slack over several edges has them to share
	const int32 Spans = FMath::Max(1, static_cast<int32>(Solver.GetPoints().size()));
	const int32 Samples = SamplesPerSpan > 0 ? SamplesPerSpan : Solver.IsSlack() ? FMath::Clamp(36 / Spans, 8, 36) : 8;
	GetRopePoints(OutPoints, Samples);
	// only the last span leans over to it: where the rope lies on the rock it stays
	for (int32 K = 0; K < FMath::Min(Samples, OutPoints.Num()); ++K)
	{
		OutPoints[OutPoints.Num() - 1 - K] += Front * (static_cast<double>(Samples - K) / Samples);
	}
}

void UTDRopeComponent::UpdateRopeVisual()
{
	if (RopeVisual == nullptr)
	{
		return;
	}
	if (!bDrawRopeMesh || !Solver.IsClippedIn())
	{
		if (RopeVisual->GetInstanceCount() > 0)
		{
			RopeVisual->ClearInstances();
		}
		if (JointVisual != nullptr) { JointVisual->SetVisibility(false); }
		ShowRig(TArray<FTransform>(), TArray<FTransform>());
		return;
	}

	TArray<FVector> Points;
	GetSeenRopePoints(Points);
	const double Diameter = 2.0 * RopeRadiusCm;
	DrawRig(Points, Diameter);
	TArray<FTransform> Segments;
	Segments.Reserve(FMath::Max(0, Points.Num() - 1));
	for (int32 I = 0; I + 1 < Points.Num(); ++I)
	{
		const FVector Span = Points[I + 1] - Points[I];
		const double Length = Span.Size();
		if (Length < 0.1)
		{
			continue;
		}
		// Each piece runs one diameter long so neighbours overlap and bends show no gaps.
		const FQuat Rotation = FRotationMatrix::MakeFromZ(Span / Length).ToQuat();
		const FVector Scale(Diameter / 100.0, Diameter / 100.0, (Length + Diameter) / 100.0);
		Segments.Add(FTransform(Rotation, (Points[I] + Points[I + 1]) * 0.5, Scale));
	}
	const int32 Above = Segments.Num();
	// The rest of the rope hangs out of the bottom of your device: past the brake hand going down, straight under you going
	// up, and on down to whatever is under you, or to its end if that comes first. It doesn't collide.
	TArray<FVector> Tail;
	if (Points.Num() >= 2 && GetRopeLeftCm() > 30.f) { LayTail(Points.Last(), Tail); }
	else { TailAt.Reset(); }
	for (int32 K = 1; K < Tail.Num(); ++K)
	{
		const FVector Span = Tail[K] - Tail[K - 1];
		const double Length = Span.Size();
		if (Length > 0.1)
		{
			Segments.Add(FTransform(FRotationMatrix::MakeFromZ(Span / Length).ToQuat(), (Tail[K - 1] + Tail[K]) * 0.5,
				FVector(Diameter / 100.0, Diameter / 100.0, (Length + Diameter) / 100.0)));
		}
	}
	UpdateJointVisual(Points, Tail);

	// What hangs below the device goes down with him. Drawn as if it stood still, the blur of a quick descent wiped the piece between the device and his fist away.
	TDRopeVisual::Show(RopeVisual, Segments, true, Above);
}

void UTDRopeComponent::HeldBy(const FVector& Point, const FVector& Steel)
{
	UWorld* World = GetWorld();
	FVector Eye, Across = FVector::ZeroVector, Out = HipsAt - Steel;
	(void)TDRopeVisual::EyeNear(World, Steel, 10.0, Eye, Across, Out);
	Out = Out.GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector);
	const auto Same = [&Steel](const FHeld& H) { return FVector::DistSquared(H.Steel, Steel) < 20.0 * 20.0; };
	Held.RemoveAll(Same);
	Passed.RemoveAll(Same);
	FHeld& H = Held.AddDefaulted_GetRef();
	H.Point = Point;
	H.Steel = Steel;
	H.Side = FVector(-Out.Y, Out.X, 0.0);
	H.Across = Across.IsNearlyZero() ? H.Side : Across;
	H.Out = Out;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDRopeFace), false, GetOwner());
	for (int32 K = 0; World != nullptr && K <= 20; ++K)
	{
		float Most = -20.f;
		for (const double Beside : {-7.0, 0.0, 7.0})
		{
			FHitResult Hit;
			const FVector At = Steel + H.Side * Beside - FVector(0.0, 0.0, 6.0 * K);
			if (TDRopeRay::Meets(World, Hit, At + Out * 30.0, At - Out * 20.0, Params) && !Hit.bStartPenetrating) { Most = FMath::Max(Most, static_cast<float>((Hit.ImpactPoint - Steel) | Out)); }
		}
		H.Face.Add(Most);
	}
	H.bSling = FVector::DistSquared(Point, Steel) > 25.0 * 25.0;
}

FVector UTDRopeComponent::FHeld::Clear(const FVector& Way) const
{
	// the karabiner is flat, the knot under it is thick
	double Lean = -UE_DOUBLE_PI;
	for (int32 K = 1; K <= 5 && K < Face.Num(); ++K) { Lean = FMath::Max(Lean, FMath::Atan2(Face[K] + (K <= 2 ? 0.8 : 1.9), 6.0 * K)); }
	const double Off = Way | Out, Plumb = -Way.Z;
	if (FMath::Atan2(Off, Plumb) >= Lean) { return Way; }
	return Way - Out * Off + FVector::UpVector * Plumb + (Out * FMath::Sin(Lean) - FVector::UpVector * FMath::Cos(Lean)) * FMath::Sqrt(Off * Off + Plumb * Plumb);
}

FVector UTDRopeComponent::FHeld::Lifted(const FVector& At) const
{
	const double Deep = (Steel.Z - At.Z) / 6.0;
	const int32 K = FMath::FloorToInt32(Deep);
	if (K < 0 || K + 1 >= Face.Num()) { return At; }
	return At + Out * FMath::Max(0.0, FMath::Lerp(static_cast<double>(Face[K]), static_cast<double>(Face[K + 1]), Deep - K) + 0.8 - ((At - Steel) | Out));
}

FVector UTDRopeComponent::GetSteelAt(const FVector& Point, FVector& Across) const
{
	const FHeld* H = HeldAt(Point);
	Across = H != nullptr ? H->Across : FVector::ZeroVector;
	return H != nullptr ? H->Steel : Point + FVector(0.0, 0.0, 8.0);
}

bool UTDRopeComponent::IsHeldAt(const FVector& Bolt, double WithinCm) const
{
	return Held.ContainsByPredicate([&](const FHeld& H) { return FVector::DistSquared(H.Steel, Bolt) < WithinCm * WithinCm; });
}

const UTDRopeComponent::FHeld* UTDRopeComponent::HeldAt(const FVector& Point) const
{
	return Held.FindByPredicate([&Point](const FHeld& H) { return FVector::DistSquared(H.Point, Point) < 5.0 * 5.0; });
}

void UTDRopeComponent::ShowRig(const TArray<FTransform>& Pieces, const TArray<FTransform>& Krabs)
{
	AActor* Owner = GetOwner();
	if (RigVisual == nullptr && Pieces.Num() > 0) { RigVisual = TDRopeVisual::Make(Owner, TEXT("TDRopeRig")); }
	TDRopeVisual::Show(RigVisual, Pieces, true);
	for (int32 K = 0; K < FMath::Max(Krabs.Num(), RigKrabs.Num()); ++K)
	{
		if (!RigKrabs.IsValidIndex(K))
		{
			UStaticMeshComponent* C = TDRopeVisual::Karabiner(Owner, Owner != nullptr ? Owner->GetRootComponent() : nullptr, FTransform::Identity);
			if (C == nullptr) { return; }
			C->SetUsingAbsoluteLocation(true);
			C->SetUsingAbsoluteRotation(true);
			C->SetUsingAbsoluteScale(true);
			RigKrabs.Add(C);
		}
		RigKrabs[K]->SetVisibility(Krabs.IsValidIndex(K));
		if (Krabs.IsValidIndex(K)) { RigKrabs[K]->SetWorldTransform(Krabs[K]); }
	}
}

void UTDRopeComponent::DrawRig(TArray<FVector>& Line, double Diameter)
{
	TArray<FTransform> Pieces, Krabs;
	const int32 Above = Solver.GetPitchesAbove();
	// The karabiner in the hanger, pulled that way; the rope is tied into its far end. It lies to one side of the hole: his cowstail has the other.
	const auto Hangs = [&Krabs](const FHeld& H, FVector& Way)
	{
		Way = H.Clear(Way);
		const FVector Near = H.Steel - Way * 0.5 - (Way ^ H.Across).GetSafeNormal() * 0.55;
		Krabs.Add(TDRopeVisual::KarabinerAt(Near, Way, H.Across));
		return Near + Way * 11.5;
	};
	const auto Slings = [&](const FHeld& H, const FVector& At)
	{
		const FVector Way = (At - H.Steel).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector), Wide = H.Side * 0.45;
		Krabs.Add(TDRopeVisual::KarabinerAt(H.Steel - Way * 0.5, Way, H.Across));
		Krabs.Add(TDRopeVisual::KarabinerAt(At + Way * 1.4, -Way, H.Side));
		for (const double Edge : {-1.0, 1.0}) { TDRopeVisual::AddRope({H.Steel + Way * 10.0, H.Steel + Way * 13.4 + Wide * Edge, At - Way * 12.5 + Wide * Edge, At - Way * 9.1}, 0.8, Pieces); }
	};
	const auto Deviates = [&](const TD::Rope::RopePoint& P)
	{
		const FVector At = TDRopeUnits::ToUnrealPos(P.Position);
		const FHeld* H = P.Kind == TD::Rope::PointKind::Deviation ? HeldAt(At) : nullptr;
		if (H != nullptr) { Slings(*H, At); }
	};
	const auto Anchored = [&](const FVector& Point)      // a rebelay: what is known of its steel
	{
		FHeld H;
		if (const FHeld* Known = HeldAt(Point)) { H = *Known; }
		else { H.Steel = GetSteelAt(Point, H.Across); H.Across = H.Side; }
		return H;
	};
	for (const TD::Rope::RopePoint& P : Solver.GetPoints()) { Deviates(P); }

	FVector Ends = Line.Num() > 0 ? Line[0] : FVector::ZeroVector;      // of the knot under the pitch that is being drawn
	FHeld Under;
	if (Above > 0 && Line.Num() >= 2)
	{
		const FHeld H = Anchored(Line[0]);
		FVector To = Line.Last();
		for (const FVector& P : Line) { if (FVector::DistSquared(P, H.Steel) > 45.0 * 45.0) { To = P; break; } }
		FVector Way = (To - H.Steel).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
		Line[0] = Hangs(H, Way);
		while (Line.Num() > 2 && ((Line[1] - Line[0]) | Way) < 1.0) { Line.RemoveAt(1); }
		TDRopeVisual::TieIn(Line[0], Way, Line, Diameter, Pieces, false);
		Ends = Line[0];
		Under = H;
	}
	for (int32 I = Above - 1; I >= 0; --I)
	{
		TArray<FVector> Way;
		for (const TD::Rope::RopePoint& P : Solver.GetPointsAbove(I))
		{
			Way.Add(TDRopeUnits::ToUnrealPos(P.Position));
			Deviates(P);
		}
		if (Way.Num() == 0) { continue; }
		double Left = Solver.GetLengthAbove(I) * TDRopeUnits::CmPerM;
		for (int32 K = 1; K < Way.Num(); ++K) { Left -= FVector::Dist(Way[K - 1], Way[K]); }
		const FVector Top = Way[0], Last = Way.Pop();
		TArray<FVector> Loop;
		TDRopeVisual::Slack(Last, Ends + Under.Side * 0.5, Left, Under.Side, Loop);
		for (FVector& P : Loop) { P = Under.Lifted(P); }
		Way.Append(Loop);
		if (I > 0)
		{
			const FHeld H = Anchored(Top);
			FVector Pull = (Way[1] - H.Steel).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
			Way[0] = Hangs(H, Pull);
			TDRopeVisual::TieIn(Way[0], Pull, Way, Diameter, Pieces, false);
			Ends = Way[0];
			Under = H;
		}
		TDRopeVisual::AddRope(Way, Diameter, Pieces);
	}
	// what he has gone past on the way up still hangs there
	for (const FHeld& H : Passed)
	{
		if (H.bSling) { Slings(H, H.Steel + FVector(0.0, 0.0, -FVector::Dist(H.Steel, H.Point))); continue; }
		FVector Plumb = FVector::DownVector;
		const FVector From = Hangs(H, Plumb);
		TArray<FVector> Way = {From};
		for (double Deep = 42.0; Deep < H.Down && Deep < 120.0; Deep += 12.0) { Way.Add(H.Lifted(H.Steel - FVector(0.0, 0.0, Deep))); }
		Way.Add(H.Steel - FVector(0.0, 0.0, H.Down));
		TDRopeVisual::TieIn(From, Plumb, Way, Diameter, Pieces, false);
		TDRopeVisual::AddRope(Way, Diameter, Pieces);
	}
	ShowRig(Pieces, Krabs);
}

// Where the loose rope hangs: out of the device, in a curve through the brake hand if it is there, then plumb, every piece of it a
// little later than the one above, as a long rope follows whoever swings on it.
void UTDRopeComponent::LayTail(const FVector& From, TArray<FVector>& Out)
{
	static const double Marks[] = {95.0, 160.0, 260.0, 420.0, 700.0, 1200.0, 2100.0, 3700.0, 6500.0};
	constexpr int32 Num = static_cast<int32>(UE_ARRAY_COUNT(Marks));
	const AActor* Owner = GetOwner();
	const UWorld* World = GetWorld();
	if (Owner == nullptr || World == nullptr) { return; }
	const double T = World->GetTimeSeconds(), Dt = FMath::Clamp(T - TailTime, 0.0, 0.1);
	const bool bNew = TailAt.Num() != Num || T - TailTime > 0.5 || FVector::DistSquared(From, TailFrom) > 300.0 * 300.0;
	TailTime = T;
	if (bNew || T > TailLooks)
	{
		TailLooks = T + 0.25;
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(TDRopeTail), false, Owner);
		const FVector Start = From - FVector(0.0, 0.0, 60.0);
		TailFloor = World->LineTraceSingleByObjectType(Hit, Start, Start - FVector(0.0, 0.0, Marks[Num - 1]), FCollisionObjectQueryParams(ECC_WorldStatic), Params) ? Hit.ImpactPoint.Z + RopeRadiusCm : -1.0e9;
	}
	TailFrom = From;

	double Left = FMath::Min(static_cast<double>(GetRopeLeftCm()), Marks[Num - 1]);
	Out.Add(From);
	// one more piece; false: it is the last one, because the rope ends there or lies on the ground
	const auto Add = [&](FVector P)
	{
		const bool bLies = P.Z < TailFloor;
		if (bLies) { P.Z = TailFloor; }
		const FVector Step = P - Out.Last();
		const double Way = Step.Size();
		if (Way >= Left)
		{
			Out.Add(Out.Last() + Step * (Left / FMath::Max(Way, 0.01)));
			return false;
		}
		Left -= Way;
		Out.Add(P);
		return !bLies;
	};
	const auto Curve = [&](const FVector& A, const FVector& Leaves, const FVector& B, const FVector& Arrives, int32 Pieces)
	{
		const double Long = FVector::Dist(A, B);
		for (int32 K = 1; K <= Pieces; ++K)
		{
			if (!Add(FMath::CubicInterp(A, Leaves * Long, B, Arrives * Long, static_cast<double>(K) / Pieces))) { return false; }
		}
		return true;
	};
	const FVector Down = FVector::DownVector;
	const FVector Bend = From + FMath::Lerp(Down * 22.0, BrakeAt, BrakeIn);
	const FVector Leaves = FMath::Lerp(Down, BrakeOut, BrakeIn).GetSafeNormal(UE_SMALL_NUMBER, Down);
	const FVector Plumb(Bend.X + 9.0 * Leaves.X, Bend.Y + 9.0 * Leaves.Y, Bend.Z - 40.0);
	if (bNew) { TailAt.Init(Plumb, Num); }
	if (!Curve(From, Down, Bend, Leaves, 8) || !Curve(Bend, Leaves, Plumb, Down, 8)) { return; }
	for (int32 K = 0; K < Num; ++K)
	{
		const double At = Marks[K];
		// as late as a pendulum of that length is
		TailAt[K] = FMath::Lerp(TailAt[K], Plumb, bNew ? 1.0 : 1.0 - FMath::Exp(-Dt * 34.0 / FMath::Sqrt(At)));
		const double Sways = 3.0 * FMath::Min(At / 160.0, 3.0);
		const FVector P(TailAt[K].X + Sways * FMath::Sin(1.3 * T - 0.004 * At), TailAt[K].Y + Sways * FMath::Sin(0.9 * T + 1.0 - 0.004 * At), From.Z - At);
		if (P.Z < Plumb.Z - 10.0 && !Add(P)) { break; }
	}
}
void UTDRopeComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (WalkingBodyRadiusCm >= 0.f)
	{
		if (ACharacter* Character = Cast<ACharacter>(GetOwner()))
		{
			if (UCapsuleComponent* Capsule = Character->GetCapsuleComponent())
			{
				Capsule->SetCapsuleRadius(WalkingBodyRadiusCm, false);
			}
		}
		WalkingBodyRadiusCm = -1.f;
	}
	Solver.SetCollision(nullptr);
	Solver.SetListener(nullptr);
	Super::EndPlay(EndPlayReason);
}

UCharacterMovementComponent* UTDRopeComponent::GetCharacterMovement() const
{
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	return Character != nullptr ? Character->GetCharacterMovement() : nullptr;
}

void UTDRopeComponent::PushParamsToSolver()
{
	TD::Rope::RopeParams P = Solver.GetParams();
	P.MassKg = ClimberMassKg;
	P.StiffnessEA = StiffnessEANewtons;
	P.DampingRatio = DampingRatio;
	P.LockForce = LockForceNewtons;
	P.MinHoldForce = MinHoldForceNewtons;
	P.DeviceViscous = DeviceViscousNewtonsPerMps;
	P.RockFriction = RockFrictionMu;
	P.DeviationFriction = DeviationFrictionMu;
	P.RopeRadius = RopeRadiusCm * TDRopeUnits::MPerCm;
	P.MaxFeedSpeed = MaxFeedSpeedCmPerSec * TDRopeUnits::MPerCm;
	P.RopeLength = RopeLengthCm * TDRopeUnits::MPerCm;
	P.bStopperKnot = bStopperKnot;
	Solver.SetParams(P);
}

void UTDRopeComponent::ClipIn(FVector AnchorWorld, float PaidOutLengthCm)
{
	bOnAscenders = false;   // on the descender, unless the caller puts the ascenders on (clipping in from below)
	Held.Reset();
	Passed.Reset();
	BindAdapters();
	PushParamsToSolver();

	const AActor* Owner = GetOwner();
	if (Owner == nullptr) { return; }
	UCharacterMovementComponent* Move = GetCharacterMovement();
	const FVector VelocityCm = Move != nullptr ? Move->Velocity : Owner->GetVelocity();

	Solver.SetClimberState(TDRopeUnits::ToSolverPos(Owner->GetActorLocation()), TDRopeUnits::ToSolverPos(VelocityCm));
	Solver.ClipIn(TDRopeUnits::ToSolverPos(AnchorWorld), static_cast<double>(PaidOutLengthCm) * TDRopeUnits::MPerCm);

	// The rope component owns the motion: custom mode 0, whose base PhysCustom does nothing.
	if (Move != nullptr)
	{
		Move->SetMovementMode(MOVE_Custom, 0);
	}
	ShrinkBody();
	PlayRopeSound(ClipSound, 0.9f);
}

void UTDRopeComponent::ReportImpact(const FVector& Normal)
{
	// Speed into the rock before the contact takes it away; a fresh contact only, not sliding along the wall.
	const double Into = -TD::Rope::Dot(Solver.GetVelocity(), TDRopeUnits::ToSolverDir(Normal));
	if (!bWasTouching && Into > 1.5)
	{
		OnBodyImpact.Broadcast(static_cast<float>(Into), Normal);
	}
}

void UTDRopeComponent::ShrinkBody()
{
	ACharacter* Character = Cast<ACharacter>(GetOwner());
	UCapsuleComponent* Capsule = Character != nullptr ? Character->GetCapsuleComponent() : nullptr;
	if (Capsule == nullptr)
	{
		return;
	}
	if (WalkingBodyRadiusCm < 0.f)
	{
		WalkingBodyRadiusCm = Capsule->GetUnscaledCapsuleRadius();
	}
	if (OnRopeBodyRadiusCm < WalkingBodyRadiusCm)
	{
		Capsule->SetCapsuleRadius(OnRopeBodyRadiusCm, false);   // shrinking never pushes into anything
	}
}

bool UTDRopeComponent::TryRestoreBody()
{
	if (WalkingBodyRadiusCm < 0.f)
	{
		return true;
	}
	ACharacter* Character = Cast<ACharacter>(GetOwner());
	UCapsuleComponent* Capsule = Character != nullptr ? Character->GetCapsuleComponent() : nullptr;
	UWorld* World = GetWorld();
	if (Capsule == nullptr || World == nullptr)
	{
		WalkingBodyRadiusCm = -1.f;
		return true;
	}
	// Grow back only where the walking-size body fits (not while still pressed against the wall or a ledge).
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDRopeBodyRestore), false, Character);
	FCollisionResponseParams Responses;
	Capsule->InitSweepCollisionParams(Params, Responses);
	const FCollisionShape Full = FCollisionShape::MakeCapsule(WalkingBodyRadiusCm * Capsule->GetShapeScale(), Capsule->GetScaledCapsuleHalfHeight());
	if (World->OverlapBlockingTestByChannel(Capsule->GetComponentLocation(), Capsule->GetComponentQuat(), Capsule->GetCollisionObjectType(), Full, Params, Responses))
	{
		return false;
	}
	Capsule->SetCapsuleRadius(WalkingBodyRadiusCm, true);
	WalkingBodyRadiusCm = -1.f;
	return true;
}

void UTDRopeComponent::ClipOut()
{
	const bool bWasClipped = Solver.IsClippedIn();
	Solver.ClipOut();
	bHeld = false;
	bHandsBusy = false;
	if (!bWasClipped) { return; }
	PlayRopeSound(ClipSound, 0.9f);
	LetGo();
}

void UTDRopeComponent::LetGo()
{
	bHeld = false;
	bHandsBusy = false;
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->Velocity = TDRopeUnits::ToUnrealPos(Solver.GetVelocity());
		Move->SetMovementMode(MOVE_Falling);
	}
	TryRestoreBody();   // or later, from Tick, once there is room
}

float UTDRopeComponent::GetRopeLeftCm() const
{
	return static_cast<float>(FMath::Min(Solver.GetRopeLeft() * TDRopeUnits::CmPerM, 1.0e9));
}

void UTDRopeComponent::SetFeed(float Feed01)
{
	RequestedFeed = Feed01;
	Solver.SetFeed(bHandsBusy || bOnAscenders ? 0.0 : static_cast<double>(Feed01));   // ascenders only grip
}

void UTDRopeComponent::SetOnAscenders(bool bAscenders)
{
	bOnAscenders = bAscenders;
	SetFeed(RequestedFeed);
	PlayRopeSound(ClipSound, 0.6f);
}

void UTDRopeComponent::SetHandsBusy(bool bBusy)
{
	bHandsBusy = bBusy;
	Solver.SetFeed(bHandsBusy ? 0.0 : static_cast<double>(RequestedFeed));
}

void UTDRopeComponent::SetHeld(bool bInHeld)
{
	bHeld = bInHeld;
	if (bHeld)
	{
		Solver.SetClimberState(Solver.GetPosition(), TD::Rope::Vec3());
	}
}

bool UTDRopeComponent::IsWeighted() const
{
	const double BodyWeight = static_cast<double>(ClimberMassKg) * Solver.GetParams().Gravity;
	return Solver.IsClippedIn() && Solver.GetTension() > 0.15 * BodyWeight;
}

bool UTDRopeComponent::AscendStep(float Cm)
{
	if (bHandsBusy || !bOnAscenders) { return false; }
	const bool bStepped = Solver.AscendStep(static_cast<double>(Cm) * TDRopeUnits::MPerCm);
	if (bStepped)
	{
		PlayRopeSound(AscendSound, 0.7f);
	}
	return bStepped;
}

void UTDRopeComponent::PlayRopeSound(USoundBase* Sound, float Volume) const
{
	const AActor* Owner = GetOwner();
	if (Sound != nullptr && Owner != nullptr && GetWorld() != nullptr && GetWorld()->IsGameWorld())
	{
		// At the harness; a slightly different pitch each time, as no two clicks of a gate are alike.
		UGameplayStatics::PlaySoundAtLocation(this, Sound, Owner->GetActorLocation(), Volume, FMath::FRandRange(0.94f, 1.06f));
	}
}

void UTDRopeComponent::UpdateDescendSound(float DeltaTime)
{
	// Rope running through the descender: the level follows the rope's speed, easing in and out over about 0.2 s.
	const float Speed = Solver.IsClippedIn() ? FMath::Abs(GetFeedSpeed()) / 100.f : 0.f;   // m/s
	const float Target = FMath::Clamp(Speed / FMath::Max(DescendFullVolumeSpeed, 0.1f), 0.f, 1.f);
	DescendLevel = FMath::FInterpTo(DescendLevel, Target, DeltaTime, 8.f);
	if (DescendLoopSound == nullptr || GetWorld() == nullptr || !GetWorld()->IsGameWorld())
	{
		return;
	}
	if (DescendLevel < 0.01f)
	{
		if (DescendAudio != nullptr && DescendAudio->IsPlaying())
		{
			DescendAudio->Stop();
		}
		return;
	}
	if (DescendAudio == nullptr)
	{
		AActor* Owner = GetOwner();
		if (Owner == nullptr || Owner->GetRootComponent() == nullptr)
		{
			return;
		}
		DescendAudio = UGameplayStatics::SpawnSoundAttached(DescendLoopSound, Owner->GetRootComponent(), NAME_None,
			FVector(0.0, 0.0, -20.0), EAttachLocation::KeepRelativeOffset, false, 0.01f, 1.f, 0.f, nullptr, nullptr, false);
		if (DescendAudio == nullptr)
		{
			return;
		}
	}
	if (!DescendAudio->IsPlaying())
	{
		DescendAudio->Play();
	}
	DescendAudio->SetVolumeMultiplier(DescendLevel);
	DescendAudio->SetPitchMultiplier(0.8f + 0.45f * DescendLevel);
}

void UTDRopeComponent::AddRebelay(FVector RebelayWorld)
{
	// Whoever hangs the rope on one of our hangers may know no more than where its bolt is. It hangs where one sees it hang, or the knot lies across.
	FVector Steel, Through, Out;
	const bool bOurs = TDRopeVisual::EyeNear(GetWorld(), RebelayWorld, 25.0, Steel, Through, Out);
	if (bOurs) { RebelayWorld = Steel - FVector(0.0, 0.0, 8.0); }
	Solver.AddRebelay(TDRopeUnits::ToSolverPos(RebelayWorld));
	if (bOurs) { HeldBy(RebelayWorld, Steel); }
}

void UTDRopeComponent::PassDeviation(FVector DeviationWorld) { Solver.PassDeviation(TDRopeUnits::ToSolverPos(DeviationWorld)); }

bool UTDRopeComponent::PassRebelayUp()
{
	FHeld Was;
	if (Solver.GetPitchesAbove() > 0 && Solver.GetPoints().size() > 0)
	{
		Was.Point = TDRopeUnits::ToUnrealPos(Solver.GetPoints()[0].Position);
		Was.Steel = Was.Point + FVector(0.0, 0.0, 8.0);
		if (const FHeld* Known = HeldAt(Was.Point)) { Was = *Known; }
	}
	if (!Solver.PassRebelayUp()) { return false; }
	FHitResult Hit;
	const FVector From = Was.Steel + (HipsAt - Was.Steel).GetSafeNormal2D() * 12.0;
	Was.Down = GetWorld() != nullptr && TDRopeRay::Meets(GetWorld(), Hit, From, From - FVector(0.0, 0.0, 6000.0), FCollisionQueryParams(SCENE_QUERY_STAT(TDRopeBelow), false, GetOwner())) ? FMath::Max(Hit.Distance, 60.0) : 6000.0;
	Held.RemoveAll([&Was](const FHeld& H) { return H.Steel.Equals(Was.Steel, 1.0); });
	Passed.Add(Was);
	return true;
}

void UTDRopeComponent::SetJoints(const TArray<double>& FromTopCm)
{
	std::vector<double> M;
	for (const double Cm : FromTopCm) { M.push_back(Cm * 0.01); }
	Solver.SetJoints(M);
}

bool UTDRopeComponent::PassJoint(bool bDown, double BeyondCm) { return bDown ? Solver.PassJointDown(BeyondCm * 0.01) : Solver.PassJointUp(BeyondCm * 0.01); }
double UTDRopeComponent::GetJointBelowCm() const { return 100.0 * Solver.GetJointBelow(); }
double UTDRopeComponent::GetJointAboveCm() const { return 100.0 * Solver.GetJointAbove(); }

// The knot itself, where it is: in the tail under the descender, or up the rope over the ascenders. Far away nobody sees it.
void UTDRopeComponent::UpdateJointVisual(const TArray<FVector>& Line, const TArray<FVector>& Tail)
{
	const double Below = GetJointBelowCm(), Above = GetJointAboveCm();
	AActor* Owner = GetOwner();
	const bool bNear = Owner != nullptr && Line.Num() >= 2 && (Below < 1500.0 || Above < 3000.0);
	if (!bNear)
	{
		if (JointVisual != nullptr) { JointVisual->SetVisibility(false); }
		return;
	}
	if (JointVisual == nullptr)
	{
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/TheDrop/Gear/SM_Gear_JoiningKnot.SM_Gear_JoiningKnot"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		const bool bReal = Mesh != nullptr;
		if (Mesh == nullptr) { Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")); }
		JointVisual = NewObject<UStaticMeshComponent>(Owner, TEXT("TDRopeJoint"));
		JointVisual->SetupAttachment(Owner->GetRootComponent());
		JointVisual->SetUsingAbsoluteLocation(true);
		JointVisual->SetUsingAbsoluteRotation(true);
		JointVisual->SetUsingAbsoluteScale(true);
		JointVisual->SetMobility(EComponentMobility::Movable);
		JointVisual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		JointVisual->SetStaticMesh(Mesh);
		if (!bReal)
		{
			JointVisual->SetWorldScale3D(FVector(0.045, 0.055, 0.12));
			if (RopeMaterial != nullptr) { JointVisual->SetMaterial(0, RopeMaterial); }
		}
		JointVisual->RegisterComponent();
	}
	FVector At = Line.Last(), Along = FVector::UpVector;
	if (Below < Above)
	{
		double Left = Below + 6.0;
		for (int32 I = 1; I < Tail.Num() && Left > 0.0; ++I)
		{
			const FVector Span = Tail[I] - Tail[I - 1];
			const double Long = Span.Size();
			if (Long < 0.1) { continue; }
			Along = Span / -Long;
			At = Tail[I - 1] - Along * FMath::Min(Left, Long);
			Left -= Long;
		}
	}
	else
	{
		double Left = Above + 6.0;
		for (int32 I = Line.Num() - 1; I > 0 && Left > 0.0; --I)
		{
			const FVector Span = Line[I - 1] - Line[I];
			const double Long = Span.Size();
			if (Long < 0.1) { continue; }
			Along = Span / Long;
			At = Line[I] + Along * FMath::Min(Left, Long);
			Left -= Long;
		}
	}
	JointVisual->SetVisibility(true);
	JointVisual->SetWorldLocationAndRotation(At, FRotationMatrix::MakeFromZ(Along).ToQuat());
}

double UTDRopeComponent::GetSharpnessAt(const FVector& At) const
{
	for (int32 I = 0; I < Protectors.Num(); ++I)
	{
		const FVector Off = At - Protectors[I].At;
		const double Reach = Protectors[I].RadiusCm;
		if (Off.X * Off.X + Off.Y * Off.Y <= Reach * Reach && FMath::Abs(Off.Z) < 80.0)
		{
			return 0.0;
		}
	}
	return 1.0;
}

void UTDRopeComponent::StopClimber()
{
	Solver.SetClimberState(Solver.GetPosition(), TD::Rope::Vec3());
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->Velocity = FVector::ZeroVector;
	}
}

bool UTDRopeComponent::FindStandBehind(const FVector& EdgeCm, double HalfHeightCm, FVector& OutCm) const
{
	const AActor* Owner = GetOwner();
	UWorld* World = GetWorld();
	if (Owner == nullptr || World == nullptr) { return false; }
	const FVector From = Owner->GetActorLocation();
	const FVector Anchor = TDRopeUnits::ToUnrealPos(Solver.GetPoints().empty() ? Solver.GetPosition() : Solver.GetPoints().front().Position);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDLipStand), false, Owner);
	// first the way he comes from, on over the edge; then the way to the bolt; then beside both
	const FVector In = (EdgeCm - From).GetSafeNormal2D(), To = (Anchor - EdgeCm).GetSafeNormal2D();
	TArray<FVector> Ways;
	for (const FVector& W : {In, To})
	{
		if (W.IsNearlyZero()) { continue; }
		for (const double Turn : {0.0, 40.0, -40.0, 80.0, -80.0})
		{
			const double A = FMath::DegreesToRadians(Turn), C = FMath::Cos(A), Si = FMath::Sin(A);
			Ways.Add(FVector(W.X * C - W.Y * Si, W.X * Si + W.Y * C, 0.0));
		}
	}
	for (const double Far : {45.0, 65.0, 90.0, 120.0})
	{
		for (const FVector& W : Ways)
		{
			const FVector Top = EdgeCm + W * Far;
			FHitResult Floor;
			if (!TDRopeRay::Meets(World, Floor, Top + FVector(0.0, 0.0, 85.0), Top - FVector(0.0, 0.0, 75.0), Q) || Floor.bStartPenetrating || Floor.ImpactNormal.Z < 0.70) { continue; }
			// a floor, not a step under the edge: further in there is still some
			FHitResult More;
			const FVector On = Top + W * 25.0;
			if (!TDRopeRay::Meets(World, More, On + FVector(0.0, 0.0, 85.0), On - FVector(0.0, 0.0, 95.0), Q)) { continue; }
			const FVector At = Floor.ImpactPoint + FVector(0.0, 0.0, HalfHeightCm + 3.0);
			FVector Fits = At;
			if (World->FindTeleportSpot(Owner, Fits, Owner->GetActorRotation()) && FVector::Dist(Fits, At) < 30.0 && Fits.Z > EdgeCm.Z)
			{
				OutCm = Fits;
				return true;
			}
		}
	}
	return false;
}

bool UTDRopeComponent::PassLipUp()
{
	AActor* Owner = GetOwner();
	if (!Owner) { return false; }
	const UCapsuleComponent* Capsule = Owner->FindComponentByClass<UCapsuleComponent>();
	const double HalfHeightCm = Capsule ? Capsule->GetScaledCapsuleHalfHeight() : 90.0;
	const TD::Rope::RopeSolver Before = Solver;
	const FVector FromCm = Owner->GetActorLocation();
	bool bOnLedge = false;
	if (!Solver.PassLipUp(LipOverCm * TDRopeUnits::MPerCm, (HalfHeightCm + 0.5) * TDRopeUnits::MPerCm, bOnLedge)) { return false; }
	const TD::Rope::RopeSolver Over = Solver;
	const auto StandsBehind = [&]()
	{
		// The bolt may be high in a side wall, or rock in the way of the straight line: whoever is at the edge steps to where there is room for his feet.
		FVector At;
		if (!FindStandBehind(TDRopeUnits::ToUnrealPos(Before.GetPoints().back().Position), HalfHeightCm, At) || !Owner->TeleportTo(At, Owner->GetActorRotation(), false, false)) { return false; }
		if (UCharacterMovementComponent* Move = Owner->FindComponentByClass<UCharacterMovementComponent>()) { Move->Velocity = FVector::ZeroVector; }
		Solver = Over;
		Solver.SetClimberState(TDRopeUnits::ToSolverPos(Owner->GetActorLocation()), TD::Rope::Vec3());
		Solver.SlackenFromHere(TD::Rope::RopeSolver::LedgeSlackM);
		return true;
	};
	// A rope that runs on upwards from the edge says nothing about a ledge: if there is one, nobody goes on hanging beside it.
	if (!bOnLedge && StandsBehind()) { return true; }
	const FVector TargetCm = TDRopeUnits::ToUnrealPos(Solver.GetPosition());
	// Standing on a ledge needs ground under your feet there; otherwise it wasn't a lip you can get over.
	if (bOnLedge && GetWorld())
	{
		FCollisionQueryParams Q(SCENE_QUERY_STAT(TDLipFloor), false, Owner);
		FHitResult Floor;
		if (!TDRopeRay::Meets(GetWorld(), Floor, TargetCm, TargetCm - FVector(0.0, 0.0, HalfHeightCm + 40.0), Q))
		{
			if (StandsBehind()) { return true; }
			Solver = Before;
			return false;
		}
	}
	// A teleport, not a sweep: the body goes over the edge, which a sweep from below would hit. If the only room is
	// somewhere else, stay put.
	if (!Owner->TeleportTo(TargetCm, Owner->GetActorRotation(), false, false) || FVector::Dist(Owner->GetActorLocation(), TargetCm) > 30.0)
	{
		if (StandsBehind()) { return true; }
		Owner->TeleportTo(FromCm, Owner->GetActorRotation(), false, true);
		Solver = Before;
		return false;
	}
	if (UCharacterMovementComponent* Move = Owner->FindComponentByClass<UCharacterMovementComponent>())
	{
		Move->Velocity = FVector::ZeroVector;
	}
	Solver.SetClimberState(TDRopeUnits::ToSolverPos(Owner->GetActorLocation()), TD::Rope::Vec3());
	if (bOnLedge)
	{
		// standing where the teleport put him (it can move the body out of a bolt or a kerb), weight on his feet
		Solver.SlackenFromHere(TD::Rope::RopeSolver::LedgeSlackM);
	}
	else
	{
		// still hanging, above the edge: the same tension as before, measured from where the teleport left the body
		Solver.KeepStrainFromHere();
	}
	return true;
}

void UTDRopeComponent::SlackenFromHere(float SlackCm)
{
	if (const AActor* Owner = GetOwner())
	{
		Solver.SetClimberState(TDRopeUnits::ToSolverPos(Owner->GetActorLocation()), TD::Rope::Vec3());
	}
	Solver.SlackenFromHere(static_cast<double>(SlackCm) * TDRopeUnits::MPerCm);
}

bool UTDRopeComponent::RemoveDeviation(FVector DeviationWorld, float ToleranceCm)
{
	const FHeld* Known = HeldAt(DeviationWorld);
	const FHeld Was = Known != nullptr ? *Known : FHeld();
	if (!Solver.RemoveDeviation(TDRopeUnits::ToSolverPos(DeviationWorld), static_cast<double>(ToleranceCm) * TDRopeUnits::MPerCm)) { return false; }
	if (Known != nullptr)
	{
		Held.RemoveAll([&Was](const FHeld& H) { return H.Steel.Equals(Was.Steel, 1.0); });
		Passed.Add(Was);
	}
	return true;
}

int32 UTDRopeComponent::GetPitchesAbove() const { return static_cast<int32>(Solver.GetPitchesAbove()); }

void UTDRopeComponent::SetExternalForce(FVector ForceNewtons)
{
	OutsideForce = ForceNewtons;   // the tick adds the player's own push to it
	Solver.SetExternalForce(TDRopeUnits::ToSolverDir(ForceNewtons));
}

void UTDRopeComponent::GetRopePoints(TArray<FVector>& OutPoints, int32 SamplesPerSpan) const
{
	std::vector<TD::Rope::Vec3> Points;
	Solver.GetRopePoints(Points, static_cast<int>(SamplesPerSpan));
	OutPoints.Reset(static_cast<int32>(Points.size()));
	for (const TD::Rope::Vec3& P : Points)
	{
		OutPoints.Add(TDRopeUnits::ToUnrealPos(P));
	}
}

bool UTDRopeComponent::IsClippedIn() const { return Solver.IsClippedIn(); }

float UTDRopeComponent::GetTensionNewtons() const { return static_cast<float>(Solver.GetTension()); }

float UTDRopeComponent::GetAnchorLoadNewtons() const { return static_cast<float>(Solver.GetAnchorLoad()); }

float UTDRopeComponent::GetFeedSpeed() const { return static_cast<float>(Solver.GetFeedSpeed() * TDRopeUnits::CmPerM); }

float UTDRopeComponent::GetRopeDamage() const { return static_cast<float>(Solver.GetMaxContactDamage()); }

void UTDRopeComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	UpdateDescendSound(DeltaTime);
	if (!Solver.IsClippedIn())
	{
		if (WalkingBodyRadiusCm >= 0.f)
		{
			TryRestoreBody();
		}
		TurnFront(DeltaTime);
		UpdateRopeVisual();   // clears the rope after an unclip
		return;
	}

	AActor* Owner = GetOwner();
	if (Owner == nullptr) { return; }
	PushParamsToSolver(); // live tuning from the Details panel

	ACharacter* Character = Cast<ACharacter>(Owner);
	UCharacterMovementComponent* Move = Character != nullptr ? Character->GetCharacterMovement() : nullptr;
	USceneComponent* Updated = Move != nullptr ? Move->UpdatedComponent.Get() : nullptr;

	// Accept the engine's position (teleports, moving platforms, last frame's collision).
	const FVector StartCm = Updated != nullptr ? Updated->GetComponentLocation() : Owner->GetActorLocation();
	Solver.SetClimberState(TDRopeUnits::ToSolverPos(StartCm), Solver.GetVelocity());

	// Holding on to a bolt: no motion, and the rope isn't stepped (it keeps the tension it had).
	if (bHeld)
	{
		Solver.SetClimberState(TDRopeUnits::ToSolverPos(StartCm), TD::Rope::Vec3());
		if (Move != nullptr)
		{
			Move->Velocity = FVector(0.0, 0.0, 0.0);
		}
		Draw(DeltaTime);
		return;
	}

	// WASD pushes the climber (pump a swing, walk along the wall). Not while the hands are busy rigging.
	bool bWalking = false;
	if (Character != nullptr && InputPushForceNewtons > 0.f)
	{
		// The movement component may have consumed this frame's input before this tick: fall back to the last one.
		FVector Raw = Character->GetPendingMovementInputVector();
		if (Raw.IsNearlyZero())
		{
			Raw = Character->GetLastMovementInputVector();
		}
		const FVector Input = bHandsBusy ? FVector(0.0, 0.0, 0.0) : Raw.GetClampedToMaxSize(1.f);
		Solver.SetExternalForce(TDRopeUnits::ToSolverDir(OutsideForce + Input * InputPushForceNewtons));
		// Standing on the ground: walk on your legs at a steady pace (a 250 N push never beats your own weight's
		// friction, so you could not walk to the edge once clipped in).
		const FVector Flat(Input.X, Input.Y, 0.0);
		if (bOnFloor && Flat.SizeSquared() > 0.01)
		{
			bWalking = true;
			const TD::Rope::Vec3 V = Solver.GetVelocity();
			const FVector Walk = Flat.GetClampedToMaxSize(1.f) * WalkWhileClippedCmS * TDRopeUnits::MPerCm;
			Solver.SetClimberState(Solver.GetPosition(), TD::Rope::Vec3(Walk.X, Walk.Y, V.Z));
		}
	}

	const bool bWasClipped = Solver.IsClippedIn();
	Solver.SetStanding(bOnFloor);
	Solver.Step(static_cast<double>(DeltaTime));
	if (!Solver.IsClippedIn())
	{
		if (bWasClipped)
		{
			LetGo();   // the rope's end ran out of the descender
		}
		TurnFront(DeltaTime);
		UpdateRopeVisual();
		return;
	}

	if (Solver.IsAtRopeEnd() != bWasAtEnd)
	{
		bWasAtEnd = Solver.IsAtRopeEnd();
		if (bWasAtEnd)
		{
			PlayRopeSound(ClipSound, 0.55f);   // the stopper knot hits the descender
		}
	}

	const FVector TargetCm = TDRopeUnits::ToUnrealPos(Solver.GetPosition());
	const FVector Delta = TargetCm - StartCm;

	bool bTouching = false;
	bOnFloor = false;
	if (Move != nullptr && Updated != nullptr)
	{
		FHitResult Hit;
		Move->SafeMoveUpdatedComponent(Delta, Updated->GetComponentQuat(), true, Hit);
		if (Hit.IsValidBlockingHit())
		{
			bTouching = true;
			bOnFloor = Hit.Normal.Z > 0.7;
			ReportImpact(Hit.Normal);
			// Feet / body on the wall: kill into-wall velocity, add Coulomb friction next step (none under your feet
			// while you walk).
			Solver.ApplyContact(TDRopeUnits::ToSolverDir(Hit.Normal), (bWalking && bOnFloor) ? 0.0 : static_cast<double>(WallFriction));
			// Called through the base class (public there); dispatches to the CMC override.
			static_cast<UMovementComponent*>(Move)->SlideAlongSurface(Delta, 1.f - Hit.Time, Hit.Normal, Hit, true);
		}
		const FVector RealCm = Updated->GetComponentLocation();
		// Standing still or walking flat, a frame's move often touches nothing: check for ground under the feet.
		if (!bOnFloor && Character != nullptr && GetWorld() != nullptr)
		{
			const float Half = Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			FCollisionQueryParams Q(SCENE_QUERY_STAT(TDRopeFloor), false, Owner);
			FHitResult Floor;
			bOnFloor = TDRopeRay::Meets(GetWorld(), Floor, RealCm, RealCm - FVector(0.0, 0.0, Half + 5.0), Q) &&
				Floor.ImpactNormal.Z > 0.7;
		}
		Solver.SetClimberState(TDRopeUnits::ToSolverPos(RealCm), Solver.GetVelocity());
		Move->Velocity = TDRopeUnits::ToUnrealPos(Solver.GetVelocity()); // cm/s, drives animation
		Move->UpdateComponentVelocity();
	}
	else
	{
		FHitResult Hit;
		Owner->SetActorLocation(TargetCm, true, &Hit);
		if (Hit.IsValidBlockingHit())
		{
			bTouching = true;
			ReportImpact(Hit.Normal);
			Solver.ApplyContact(TDRopeUnits::ToSolverDir(Hit.Normal), static_cast<double>(WallFriction));
		}
		Solver.SetClimberState(TDRopeUnits::ToSolverPos(Owner->GetActorLocation()), Solver.GetVelocity());
	}

	bWasTouching = bTouching;
	Draw(DeltaTime);
	if (bDebugDraw)
	{
		DrawDebugRope();
	}
}

void UTDRopeComponent::DrawDebugRope() const
{
	const UWorld* World = GetWorld();
	if (World == nullptr) { return; }

	TArray<FVector> Points;
	GetRopePoints(Points, 8);
	const double Tension = Solver.GetTension();
	const FColor RopeColor = Solver.IsSlack() ? FColor::Cyan : (Tension > 2500.0 ? FColor::Red : (Tension > 1200.0 ? FColor::Yellow : FColor::Green));
	for (int32 I = 0; I + 1 < Points.Num(); ++I)
	{
		DrawDebugLine(World, Points[I], Points[I + 1], RopeColor, false, -1.f, 0, 1.5f);
	}

	const std::vector<TD::Rope::RopePoint>& Contacts = Solver.GetPoints();
	for (const TD::Rope::RopePoint& P : Contacts)
	{
		const FVector At = TDRopeUnits::ToUnrealPos(P.Position);
		FColor C = FColor::White;
		if (P.Kind == TD::Rope::PointKind::Deviation) { C = FColor::Blue; }
		if (P.Kind == TD::Rope::PointKind::Wrap) { C = FColor::MakeRedToGreenColorFromScalar(static_cast<float>(1.0 - P.Damage)); }
		DrawDebugPoint(World, At, 12.f, C, false, -1.f, 0);
		if (P.Kind == TD::Rope::PointKind::Wrap)
		{
			DrawDebugLine(World, At, At + TDRopeUnits::ToUnrealDir(P.Normal) * 15.0, FColor::Magenta, false, -1.f, 0, 0.5f);
		}
	}
}
