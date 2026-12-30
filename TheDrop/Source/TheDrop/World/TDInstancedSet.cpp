// THE DROP - instanced set. See TDInstancedSet.h.
#include "World/TDInstancedSet.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "HAL/IConsoleManager.h"

namespace TDInstancedSet
{
	TAutoConsoleVariable<int32> PlainInstances(TEXT("TD_PlainInstances"), 1, TEXT("1: hierarchical instanced components from older levels become plain ones when they are loaded; 0: they stay as they are"));
}

ATDInstancedSet::ATDInstancedSet()
{
	PrimaryActorTick.bCanEverTick = false;
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Static);
	RootComponent = Root;
}

void ATDInstancedSet::Rebuild()
{
	TInlineComponentArray<UInstancedStaticMeshComponent*> Old(this);
	for (UInstancedStaticMeshComponent* C : Old)
	{
		RemoveInstanceComponent(C);
		C->DestroyComponent();
	}

	int32 Total = 0;
	for (const FTDInstanceBatch& B : Batches)
	{
		if (!B.Mesh || B.Transforms.Num() == 0)
		{
			continue;
		}
		const FName Name = MakeUniqueObjectName(this, UInstancedStaticMeshComponent::StaticClass(), *FString::Printf(TEXT("ISM_%s"), *B.Mesh->GetName()));
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this, Name, RF_Transactional);
		C->CreationMethod = EComponentCreationMethod::Instance;
		C->SetMobility(EComponentMobility::Static);
		C->SetupAttachment(RootComponent);
		C->SetStaticMesh(B.Mesh);
		C->SetCollisionEnabled(B.bCollision ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(B.bCollision);
		C->SetCastShadow(B.bCastShadow);
		C->bAffectDistanceFieldLighting = B.bLumenScene;
		C->bAffectDynamicIndirectLighting = B.bLumenScene;
		if (B.CullDistance > 0.f)
		{
			C->SetCullDistances(FMath::RoundToInt(B.CullDistance * 0.85f), FMath::RoundToInt(B.CullDistance));
		}
		AddInstanceComponent(C);
		C->RegisterComponent();
		C->AddInstances(B.Transforms, false);
		Total += B.Transforms.Num();
	}
	UE_LOG(LogTemp, Display, TEXT("[TD city] %s: %d instances in %d batches"), *GetName(), Total, Batches.Num());
}

void ATDInstancedSet::PreRegisterAllComponents()
{
	Super::PreRegisterAllComponents();
	if (IsTemplate() || TDInstancedSet::PlainInstances.GetValueOnAnyThread() == 0)
	{
		return;
	}
	TInlineComponentArray<UHierarchicalInstancedStaticMeshComponent*> Old(this);
	for (UHierarchicalInstancedStaticMeshComponent* H : Old)
	{
		if (H->IsRegistered() || H->GetClass() != UHierarchicalInstancedStaticMeshComponent::StaticClass())
		{
			continue;
		}
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this, MakeUniqueObjectName(this, UInstancedStaticMeshComponent::StaticClass(), H->GetFName()), H->GetFlags() & RF_PropagateToSubObjects);
		UEngine::FCopyPropertiesForUnrelatedObjectsParams How;
		How.bDoDelta = false;
		How.bNotifyObjectReplacement = false;
		UEngine::CopyPropertiesForUnrelatedObjects(H, C, How);
		// the places themselves are saved in a block of their own, which the line above does not know
		TArray<FTransform> Places;
		Places.SetNum(H->PerInstanceSMData.Num());
		for (int32 I = 0; I < Places.Num(); ++I)
		{
			H->GetInstanceTransform(I, Places[I], false);
		}
		C->AddInstances(Places, false, false);
		const int32 Floats = H->NumCustomDataFloats;
		if (Floats > 0 && H->PerInstanceSMCustomData.Num() == Floats * Places.Num())
		{
			C->SetNumCustomDataFloats(Floats);
			for (int32 I = 0; I < Places.Num(); ++I)
			{
				C->SetCustomData(I, MakeArrayView(&H->PerInstanceSMCustomData[I * Floats], Floats));
			}
		}
		C->bUseGpuLodSelection = true;
		C->CreationMethod = EComponentCreationMethod::Instance;
		C->SetupAttachment(H->GetAttachParent() != nullptr ? H->GetAttachParent() : RootComponent.Get());
		RemoveInstanceComponent(H);
		H->DestroyComponent();
		AddInstanceComponent(C);
	}
}

int32 ATDInstancedSet::NumInstances() const
{
	int32 N = 0;
	TInlineComponentArray<UInstancedStaticMeshComponent*> Comps(this);
	for (const UInstancedStaticMeshComponent* C : Comps)
	{
		N += C->GetInstanceCount();
	}
	return N;
}
