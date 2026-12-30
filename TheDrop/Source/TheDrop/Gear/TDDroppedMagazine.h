#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDDroppedMagazine.generated.h"

class UBoxComponent;
class USoundBase;
class UStaticMeshComponent;

// The empty magazine that a reload lets fall: it leaves the pistol where the first-person one was, tumbles, clatters and
// stays on the floor for a few minutes. Spawned by UTDPistolComponent.
UCLASS()
class THEDROP_API ATDDroppedMagazine : public AActor
{
	GENERATED_BODY()

public:
	ATDDroppedMagazine();

	// Magazine: where it is, in the pistol's own frame (its origin is the middle of the grip). Velocity in cm/s.
	void Drop(const FTransform& Magazine, const FVector& Velocity);

private:
	UFUNCTION()
	void Landed(UPrimitiveComponent* HitComp, AActor* Other, UPrimitiveComponent* OtherComp, FVector Impulse, const FHitResult& Hit);

	UPROPERTY(VisibleAnywhere, Category="Magazine")
	TObjectPtr<UBoxComponent> Box;

	UPROPERTY(VisibleAnywhere, Category="Magazine")
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY()
	TObjectPtr<USoundBase> Clatter;

	int32 Bounces = 0;
	float LastSound = -1.f;
};
