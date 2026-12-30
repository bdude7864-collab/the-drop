// THE DROP - a set of instanced static meshes filled from data (the Low Bank city around the sinkhole).
// Rebuild() turns Batches into one instanced component per batch. They are instance components, saved with the level,
// so the game loads them as they are: nothing is rebuilt at run time.
// Until the end of December 2026 they were hierarchical ones. Those are gone through by the render thread in every frame,
// for the picture and once more for every lamp that throws shadows, and a street has more than nine hundred of them: a plain
// instanced component is culled by the graphics card, which also picks the level of detail for every single instance.
// What an older level still brings along is exchanged before it is drawn for the first time (TD_PlainInstances 0 leaves it).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDInstancedSet.generated.h"

class UStaticMesh;

USTRUCT(BlueprintType)
struct FTDInstanceBatch
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Instances")
	TObjectPtr<UStaticMesh> Mesh = nullptr;

	// Relative to the actor.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Instances")
	TArray<FTransform> Transforms;

	// Off for the far districts and the skyline: nobody can reach them, and it saves physics bodies.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Instances")
	bool bCollision = true;

	// Instances fade out from 85 % of this distance (cm); 0 draws them at any distance.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Instances")
	float CullDistance = 0.f;

	// Off for the far districts and the skyline: their shadows are lost in the haze and they cost the most.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Instances")
	bool bCastShadow = true;

	// Off for the far districts: Lumen leaves them out of its scene (the sun and sky still light them).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Instances")
	bool bLumenScene = true;
};

UCLASS()
class THEDROP_API ATDInstancedSet : public AActor
{
	GENERATED_BODY()

public:
	ATDInstancedSet();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Instances")
	TArray<FTDInstanceBatch> Batches;

	// Replaces this actor's instanced components with one per batch. Editor only in practice: change Batches, call
	// this, save the level.
	UFUNCTION(CallInEditor, BlueprintCallable, Category = "Instances")
	void Rebuild();

	UFUNCTION(BlueprintCallable, Category = "Instances")
	int32 NumInstances() const;

	virtual void PreRegisterAllComponents() override;
};
