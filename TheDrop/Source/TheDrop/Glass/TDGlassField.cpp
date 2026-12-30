// THE DROP - the glass of a street, drawn together. See TDGlassField.h.
#include "Glass/TDGlassField.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Level.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Glass/TDBreakableGlass.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"

namespace TDGlassFieldRules
{
	TAutoConsoleVariable<int32> On(TEXT("TD_GlassField"), 1, TEXT("1: the whole panes of a street and the rooms behind its windows are drawn together; 0: every one by itself (for levels loaded after this)"));

	constexpr double CellCm = 3000.0;

	/** What may be drawn as one thing: the same level, material, direction and piece of street. */
	struct FSame
	{
		const ULevel* Level = nullptr;
		const UMaterialInterface* Material = nullptr;
		FIntVector Cell = FIntVector::ZeroValue;
		FIntVector Turn = FIntVector::ZeroValue;
		bool bShadow = false;

		bool operator==(const FSame& O) const { return Level == O.Level && Material == O.Material && Cell == O.Cell && Turn == O.Turn && bShadow == O.bShadow; }
		friend uint32 GetTypeHash(const FSame& K)
		{
			return HashCombine(HashCombine(HashCombine(PointerHash(K.Level), PointerHash(K.Material)), HashCombine(GetTypeHash(K.Cell), GetTypeHash(K.Turn))), K.bShadow ? 1u : 0u);
		}
	};

	FIntVector Cell(const FVector& At)
	{
		return FIntVector(FMath::FloorToInt32(At.X / CellCm), FMath::FloorToInt32(At.Y / CellCm), FMath::FloorToInt32(At.Z / CellCm));
	}

	FIntVector Turn(const FRotator& R)
	{
		// a tenth of a degree: the shader of the rooms works in the direction of the thing it is drawn with
		return FIntVector(FMath::RoundToInt32(FRotator::NormalizeAxis(R.Pitch) * 10.0), FMath::RoundToInt32(FRotator::ClampAxis(R.Yaw) * 10.0) % 3600, FMath::RoundToInt32(FRotator::NormalizeAxis(R.Roll) * 10.0));
	}
}

TStatId UTDGlassField::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UTDGlassField, STATGROUP_Tickables);
}

void UTDGlassField::Add(ATDBreakableGlass* Glass)
{
	if (Glass != nullptr && TDGlassFieldRules::On.GetValueOnGameThread() != 0)
	{
		Waiting.Add(Glass);
		Quiet = 0;
	}
}

void UTDGlassField::Struck(const ATDBreakableGlass* Glass)
{
	FPlace Place;
	if (Places.RemoveAndCopyValue(Glass, Place) && Place.In.IsValid())
	{
		FTransform Gone;
		Place.In->GetInstanceTransform(Place.At, Gone, false);
		Gone.SetScale3D(FVector::ZeroVector);
		Place.In->UpdateInstanceTransform(Place.At, Gone, false, true, true);
	}
}

void UTDGlassField::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (Waiting.Num() > 0 && ++Quiet >= 3)
	{
		Gather();
	}
}

void UTDGlassField::Gather()
{
	using namespace TDGlassFieldRules;
	TMap<FSame, TArray<ATDBreakableGlass*>> Panes, Rooms;
	for (const TWeakObjectPtr<ATDBreakableGlass>& W : Waiting)
	{
		ATDBreakableGlass* G = W.Get();
		if (G == nullptr) { continue; }
		FSame K;
		K.Level = G->GetLevel();
		K.Cell = Cell(G->GetActorLocation());
		if (const UStaticMeshComponent* Pane = G->WholePane())
		{
			K.Material = Pane->GetMaterial(0);
			K.bShadow = Pane->CastShadow;
			if (K.Material != nullptr) { Panes.FindOrAdd(K).Add(G); }
		}
		if (UProceduralMeshComponent* Room = G->PaintedRoom())
		{
			K.Material = Room->GetMaterial(0);
			K.bShadow = false;
			K.Turn = Turn(G->GetActorRotation());
			if (K.Material != nullptr && Room->GetProcMeshSection(0) != nullptr) { Rooms.FindOrAdd(K).Add(G); }
		}
	}
	Waiting.Reset();
	Quiet = 0;

	// one holder in every level, so that it goes when its level goes
	TMap<const ULevel*, AActor*> Holders;
	const auto Holder = [this, &Holders](const ULevel* Level) -> AActor*
	{
		AActor*& A = Holders.FindOrAdd(Level);
		if (A == nullptr)
		{
			FActorSpawnParameters P;
			P.OverrideLevel = const_cast<ULevel*>(Level);
			P.ObjectFlags |= RF_Transient;
			P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			A = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, P);
			if (A != nullptr)
			{
				USceneComponent* Root = NewObject<USceneComponent>(A, TEXT("Root"));
				A->SetRootComponent(Root);
				Root->RegisterComponent();
			}
		}
		return A;
	};

	int32 Together = 0, Things = 0;
	for (const TPair<FSame, TArray<ATDBreakableGlass*>>& It : Panes)
	{
		AActor* A = It.Value.Num() > 1 ? Holder(It.Key.Level) : nullptr;
		if (A == nullptr) { continue; }
		const UStaticMeshComponent* First = It.Value[0]->WholePane();
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(A);
		C->SetupAttachment(A->GetRootComponent());
		C->SetStaticMesh(First->GetStaticMesh());
		C->SetMaterial(0, First->GetMaterial(0));
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetCastShadow(First->CastShadow);
		C->bAffectDynamicIndirectLighting = First->bAffectDynamicIndirectLighting;
		C->bAffectDistanceFieldLighting = First->bAffectDistanceFieldLighting;
		C->SetVisibleInRayTracing(First->bVisibleInRayTracing);
		C->TranslucencySortPriority = First->TranslucencySortPriority;
		TArray<FTransform> At;
		for (const ATDBreakableGlass* G : It.Value) { At.Add(G->WholePane()->GetComponentTransform()); }
		C->AddInstances(At, false, true);
		C->RegisterComponent();
		for (int32 I = 0; I < It.Value.Num(); ++I)
		{
			FPlace Place;
			Place.In = C;
			Place.At = I;
			Places.Add(It.Value[I], Place);
			It.Value[I]->WholePane()->SetVisibility(false);
		}
		Together += It.Value.Num();
		++Things;
	}
	for (const TPair<FSame, TArray<ATDBreakableGlass*>>& It : Rooms)
	{
		AActor* A = It.Value.Num() > 1 ? Holder(It.Key.Level) : nullptr;
		if (A == nullptr) { continue; }
		const FTransform Frame(It.Value[0]->GetActorQuat(), It.Value[0]->GetActorLocation());
		TArray<FVector> Verts, Normals;
		TArray<int32> Tris;
		TArray<FVector2D> UV0, UV1, UV2, UV3;
		TArray<FColor> Colors;
		TArray<FProcMeshTangent> Tangents;
		for (ATDBreakableGlass* G : It.Value)
		{
			UProceduralMeshComponent* Room = G->PaintedRoom();
			const FTransform T = Room->GetComponentTransform().GetRelativeTransform(Frame);
			FProcMeshSection* S = Room->GetProcMeshSection(0);
			const int32 Base = Verts.Num();
			for (const FProcMeshVertex& V : S->ProcVertexBuffer)
			{
				Verts.Add(T.TransformPosition(V.Position));
				Normals.Add(T.TransformVectorNoScale(V.Normal));
				Tangents.Add(FProcMeshTangent(T.TransformVectorNoScale(V.Tangent.TangentX), V.Tangent.bFlipTangentY));
				UV0.Add(V.UV0);
				UV1.Add(V.UV1);
				UV2.Add(V.UV2);
				UV3.Add(V.UV3);
				Colors.Add(V.Color);
			}
			for (const uint32 I : S->ProcIndexBuffer) { Tris.Add(Base + static_cast<int32>(I)); }
		}
		const UProceduralMeshComponent* First = It.Value[0]->PaintedRoom();
		UProceduralMeshComponent* C = NewObject<UProceduralMeshComponent>(A);
		C->SetupAttachment(A->GetRootComponent());
		C->SetRelativeTransform(Frame);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetCanEverAffectNavigation(false);
		C->SetVisibleInRayTracing(First->bVisibleInRayTracing);
		C->CreateMeshSection(0, Verts, Tris, Normals, UV0, UV1, UV2, UV3, Colors, Tangents, false);
		C->SetMaterial(0, First->GetMaterial(0));
		C->RegisterComponent();
		for (ATDBreakableGlass* G : It.Value) { G->PaintedRoom()->SetVisibility(false); }
		Together += It.Value.Num();
		++Things;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD glass] %d panes and rooms are drawn as %d things"), Together, Things);
}
