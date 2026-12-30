#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDSpentCase.generated.h"

class UCapsuleComponent;
class UStaticMeshComponent;
class USoundBase;

// A fired 9 mm case thrown out of the pistol's ejection port: brass, 9.9 mm across and 19 mm long, real physics
// (it bounces and rolls), a tink when it lands, gone after half a minute. Spawned by UTDPistolComponent::Fire.
UCLASS()
class THEDROP_API ATDSpentCase : public AActor
{
	GENERATED_BODY()

public:
	ATDSpentCase();

	// Throw it: out of the port at Where, moving at Velocity (cm/s), tumbling.
	void Eject(const FVector& Where, const FVector& Velocity);

private:
	UFUNCTION()
	void Landed(UPrimitiveComponent* HitComp, AActor* Other, UPrimitiveComponent* OtherComp, FVector Impulse, const FHitResult& Hit);

	// What falls and rolls; the brass (blender/rope_gear/pistol.py) goes with it.
	UPROPERTY(VisibleAnywhere, Category="Case")
	TObjectPtr<UCapsuleComponent> Hull;

	UPROPERTY(VisibleAnywhere, Category="Case")
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY()
	TObjectPtr<USoundBase> Tink;

	int32 Bounces = 0;
	float LastTink = -1.f;
};
