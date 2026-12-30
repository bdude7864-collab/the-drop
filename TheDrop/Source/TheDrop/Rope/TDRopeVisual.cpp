// THE DROP - ropes that aren't the climber's own. See TDRopeVisual.h.
#include "Rope/TDRopeVisual.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"

namespace TDRopeVisual
{
UInstancedStaticMeshComponent* Make(AActor* Owner, FName Name)
{
	UStaticMesh* Piece = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Owner == nullptr || Owner->GetRootComponent() == nullptr || Piece == nullptr)
	{
		return nullptr;
	}
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(Owner, Name);
	C->SetupAttachment(Owner->GetRootComponent());
	C->SetUsingAbsoluteLocation(true);
	C->SetUsingAbsoluteRotation(true);
	C->SetUsingAbsoluteScale(true);
	C->SetMobility(EComponentMobility::Movable);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->SetStaticMesh(Piece);
	if (UMaterialInterface* Sheath = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Materials/M_TD_Rope.M_TD_Rope"), nullptr, LOAD_NoWarn))
	{
		C->SetMaterial(0, Sheath);
	}
	C->RegisterComponent();
	C->SetWorldTransform(FTransform::Identity);
	return C;
}

void AddRope(const TArray<FVector>& Points, double DiameterCm, TArray<FTransform>& Out)
{
	for (int32 I = 0; I + 1 < Points.Num(); ++I)
	{
		const FVector Span = Points[I + 1] - Points[I];
		const double Length = Span.Size();
		if (Length < 0.05)
		{
			continue;
		}
		Out.Add(FTransform(FRotationMatrix::MakeFromZ(Span / Length).ToQuat(), (Points[I] + Points[I + 1]) * 0.5,
			FVector(DiameterCm / 100.0, DiameterCm / 100.0, (Length + DiameterCm * 0.8) / 100.0)));
	}
}

void Eight(const FTransform& Frame, double Size, double Share, double DiameterCm, TArray<FVector>& A, TArray<FVector>& B)
{
	// The way through it, tight (cm): x along the knot, y across, z over (1) or under (-1) at each place where it crosses itself. In under the near bow, over the
	// middle, round the far bow, back over and under the middle, round the near bow and out over the far one. The second strand lies beside the first all the way.
	static const FVector Marks[] = {{-5.6, 0.0, -0.1}, {-3.95, 0.0, -1.0}, {-2.2, -0.3, 0.0}, {-0.85, -0.72, 1.0}, {0.6, -1.35, 0.6}, {1.95, -1.75, 0.1}, {3.2, -1.2, -0.6},
		{3.95, 0.0, -1.0}, {3.25, 1.3, -0.4}, {2.15, 1.75, 0.0}, {1.45, 1.3, 0.6}, {0.85, 0.72, 1.0}, {0.0, 0.0, 0.0}, {-0.85, -0.72, -1.0}, {-1.45, -1.3, -0.6}, {-2.15, -1.75, 0.0},
		{-3.25, -1.3, 0.4}, {-3.95, 0.0, 1.0}, {-3.2, 1.2, 0.6}, {-1.95, 1.75, -0.1}, {-0.6, 1.35, -0.6}, {0.85, 0.72, -1.0}, {2.2, 0.3, 0.0}, {3.95, 0.0, 1.0}, {5.6, 0.0, 0.1}};
	constexpr int32 Num = static_cast<int32>(UE_ARRAY_COUNT(Marks)), Fine = 5, Pieces = 42;
	const FVector Big(Size, Size, 0.62 * DiameterCm * (1.0 + 0.25 * FMath::Max(Size - 1.0, 0.0)));
	TArray<FVector> Way;
	TArray<double> Gone;
	const auto Goes = [&](const FVector& P)
	{
		Gone.Add(Way.Num() > 0 ? Gone.Last() + FVector::Dist(Way.Last(), P) : 0.0);
		Way.Add(P);
	};
	for (int32 I = 0; I + 1 < Num; ++I)
	{
		const FVector P1 = Marks[I] * Big, P2 = Marks[I + 1] * Big;
		const FVector P0 = I > 0 ? Marks[I - 1] * Big : 2.0 * P1 - P2, P3 = I + 2 < Num ? Marks[I + 2] * Big : 2.0 * P2 - P1;
		for (int32 K = 0; K < Fine; ++K) { Goes(FMath::CubicInterp(P1, (P2 - P0) * 0.5, P2, (P3 - P1) * 0.5, static_cast<double>(K) / Fine)); }
	}
	Goes(Marks[Num - 1] * Big);
	int32 At = 0;
	for (int32 K = 0; K <= Pieces; ++K)
	{
		const double Want = Gone.Last() * FMath::Clamp(Share, 0.01, 1.0) * K / Pieces;
		while (At + 2 < Way.Num() && Gone[At + 1] < Want) { ++At; }
		const FVector Runs = (Way[At + 1] - Way[At]).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector), Beside = FVector(-Runs.Y, Runs.X, 0.0) * (0.54 * DiameterCm);
		const FVector P = FMath::Lerp(Way[At], Way[At + 1], FMath::Clamp((Want - Gone[At]) / FMath::Max(Gone[At + 1] - Gone[At], 1.0e-4), 0.0, 1.0));
		A.Add(Frame.TransformPosition(P + Beside));
		B.Add(Frame.TransformPosition(P - Beside));
	}
}

void AddKnot(const FVector& At, const FVector& Dir, double DiameterCm, TArray<FTransform>& Out, bool bEnd)
{
	const FVector Along = Dir.GetSafeNormal(KINDA_SMALL_NUMBER, FVector::ForwardVector);
	const FVector Side = FVector::CrossProduct(FVector::UpVector, Along).GetSafeNormal(KINDA_SMALL_NUMBER, FVector::RightVector);
	const double Size = DiameterCm / 1.05;
	TArray<FVector> A, B;
	Eight(FTransform(FRotationMatrix::MakeFromXY(-Along, Side).ToQuat(), At), Size, 1.0, DiameterCm, A, B);
	if (bEnd) { B.Insert(At + Along * (11.5 * Size) - Side * (1.5 * Size) - FVector(0.0, 0.0, 0.6), 0); }
	AddRope(A, DiameterCm, Out);
	AddRope(B, DiameterCm, Out);
}

void Slack(const FVector& From, const FVector& To, double Length, const FVector& Side, TArray<FVector>& Out)
{
	const double Span = FVector::Dist(From, To), Extra = Length - Span;
	Out.Add(From);
	if (Extra < 1.5)
	{
		Out.Add(To);
		return;
	}
	if (From.Z - To.Z < 0.5 * Span)      // more beside it than over it: it just sags
	{
		const double Sag = FMath::Sqrt(3.0 * Span * Extra / 8.0);
		for (int32 K = 1; K <= 14; ++K) { Out.Add(FMath::Lerp(From, To, K / 14.0) - FVector(0.0, 0.0, 4.0 * Sag * K / 14.0 * (1.0 - K / 14.0))); }
		return;
	}
	const FVector Beside = Side.GetSafeNormal2D(UE_SMALL_NUMBER, FVector::RightVector);
	const double Round = FMath::Min(8.0, Extra / UE_DOUBLE_PI), Down = FMath::Max(0.0, 0.5 * (Extra - UE_DOUBLE_PI * Round));
	const FVector Turn = To + Beside * Round - FVector(0.0, 0.0, Down);
	for (int32 K = 1; K < 8; ++K) { Out.Add(FMath::Lerp(From, Turn + Beside * Round, K / 8.0)); }
	for (int32 K = 0; K <= 10; ++K)
	{
		const double Angle = UE_DOUBLE_PI * K / 10.0;
		Out.Add(Turn + Beside * (Round * FMath::Cos(Angle)) - FVector(0.0, 0.0, Round * FMath::Sin(Angle)));
	}
	Out.Add(To);
}

// Steel is a copy: most callers hand over the first point of the very rope that is cut here.
void TieIn(FVector Steel, const FVector& Out, TArray<FVector>& Rope, double DiameterCm, TArray<FTransform>& Pieces, bool bEnd)
{
	const double KnotAt = 4.6 + 5.6 * DiameterCm / 1.05, FreeFrom = 2.0 * KnotAt - 4.8;      // its middle, and where the rope leaves it
	double Gone = 0.0;
	int32 First = 0;
	while (First + 2 < Rope.Num() && Gone + FVector::Dist(Rope[First], Rope[First + 1]) < FreeFrom)
	{
		Gone += FVector::Dist(Rope[First], Rope[First + 1]);
		++First;
	}
	if (Rope.Num() < 2)
	{
		return;
	}
	const double Step = FMath::Max(0.01, FVector::Dist(Rope[First], Rope[First + 1]));
	const FVector Free = FMath::Lerp(Rope[First], Rope[First + 1], FMath::Clamp((FreeFrom - Gone) / Step, 0.0, 1.0));
	Rope.RemoveAt(0, First + 1);
	Rope.Insert(Free, 0);
	const FVector Dir = (Free - Steel).GetSafeNormal(KINDA_SMALL_NUMBER, Out);
	const FVector Side = FVector::CrossProduct(FVector::UpVector, Dir).GetSafeNormal(KINDA_SMALL_NUMBER, FVector::RightVector);
	const FVector Knot = Steel + Dir * KnotAt, Nose = Steel - Out * 1.8 + FVector(0.0, 0.0, 0.3 * DiameterCm);
	AddKnot(Knot, Dir, DiameterCm, Pieces, bEnd);
	const FVector Leaves = Steel + Dir * 4.8;
	AddRope({Leaves + Side * 0.57, Steel + Dir * 2.0 + Side * 1.45, Steel + Side * 1.35, Nose + Side * 0.6, Nose - Side * 0.6, Steel - Side * 1.35, Steel + Dir * 2.0 - Side * 1.45, Leaves - Side * 0.57}, DiameterCm, Pieces);
}

bool EyeNear(UWorld* World, const FVector& Place, double WithinCm, FVector& Steel, FVector& Through, FVector& Out)
{
	// as the models are built (blender/river27/td_river27_survey.py, blender/crypt31/td_crypt31_hand.py); they go into the rock along their -X
	struct FEye { const TCHAR* Name; FVector Steel, Through; };
	static const FEye Eyes[] = {{TEXT("SM_River27_Bolt"), FVector(2.03, -1.75, -2.52), FVector(0.0, 1.0, 0.0)}, {TEXT("SM_Crypt31_Bolt"), FVector(2.61, 0.0, -3.86), FVector(0.616, 0.0, 0.788)}};
	double Best = WithinCm * WithinCm;
	bool bFound = false;
	if (World == nullptr) { return false; }
	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		const double Away = FVector::DistSquared(It->GetActorLocation(), Place);
		const UStaticMesh* Mesh = Away < Best && !It->IsHidden() && It->GetStaticMeshComponent() != nullptr ? It->GetStaticMeshComponent()->GetStaticMesh().Get() : nullptr;
		if (Mesh == nullptr) { continue; }
		for (const FEye& E : Eyes)
		{
			if (Mesh->GetName() != E.Name) { continue; }
			Best = Away;
			bFound = true;
			Steel = It->GetActorTransform().TransformPosition(E.Steel);
			Through = It->GetActorTransform().TransformVectorNoScale(E.Through);
			Out = It->GetActorForwardVector();
		}
	}
	return bFound;
}

FTransform KarabinerAt(const FVector& NearEnd, const FVector& Along, const FVector& Across)
{
	// the model hangs from its origin: 1.1 cm of it lie above, 10.8 below
	return FTransform(FRotationMatrix::MakeFromZX(-Along, Across).ToQuat(), NearEnd + Along * 1.1);
}

UStaticMeshComponent* Karabiner(AActor* Owner, USceneComponent* Parent, const FTransform& At)
{
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/TheDrop/Props/Pool28/SM_Pool28_Krab.SM_Pool28_Krab"), nullptr, LOAD_NoWarn);
	if (Owner == nullptr || Parent == nullptr || Mesh == nullptr)
	{
		return nullptr;
	}
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner);
	C->SetStaticMesh(Mesh);
	C->SetMobility(EComponentMobility::Movable);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->SetupAttachment(Parent);
	C->RegisterComponent();
	C->SetWorldTransform(KarabinerAt(At.GetLocation(), At.GetUnitAxis(EAxis::X), At.GetUnitAxis(EAxis::Y)));
	return C;
}

void Show(UInstancedStaticMeshComponent* On, const TArray<FTransform>& Pieces, bool bMoves, int32 Still)
{
	if (On == nullptr)
	{
		return;
	}
	if (bMoves)
	{
		On->SetHasPerInstancePrevTransforms(true);
	}
	if (On->GetInstanceCount() != Pieces.Num())
	{
		On->ClearInstances();
		On->PerInstancePrevTransform.Reset();      // clearing leaves the old places there, and with more of them than pieces the engine takes no notice of either
		if (Pieces.Num() > 0)
		{
			On->AddInstances(Pieces, false);
		}
		return;
	}
	// Most ropes lie or hang where they did a frame ago: nothing is sent for them. And of one that moves only the places are sent; marking its render state as well
	// had the engine take the whole rope out of the scene and put it in again, every frame, and a thing that is new in the scene has no motion to draw.
	const bool bHadPlaces = On->PerInstancePrevTransform.Num() == Pieces.Num();
	bool bRests = true;
	for (int32 I = 0; I < Pieces.Num() && bRests; ++I)
	{
		const FMatrix& Here = On->PerInstanceSMData[I].Transform;
		bRests = Here.Equals(Pieces[I].ToMatrixWithScale(), 1.e-4) && (!bHadPlaces || Here.Equals(On->PerInstancePrevTransform[I], 1.e-4));
	}
	if (bRests)
	{
		return;
	}
	if (bHadPlaces)
	{
		TArray<FTransform> Were = Pieces;      // a rope that has come to rest has to say so, or it is drawn as if it still flew
		if (bMoves)
		{
			for (int32 I = Still; I < Pieces.Num(); ++I)
			{
				On->GetInstanceTransform(I, Were[I], false);
			}
		}
		On->BatchUpdateInstancesTransforms(0, Pieces, Were, false, false, false);
	}
	else
	{
		On->BatchUpdateInstancesTransforms(0, Pieces, false, false, true);
	}
}
}  // namespace TDRopeVisual
