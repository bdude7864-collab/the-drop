// THE DROP - still water you wade into (Layer 2: the flooded hollow at the foot of the debris cone; "wading").
// The deeper it is at your feet, the slower you go: no jogging past the knee, no crouching past the thigh, no jumping
// past the waist, and no further than chest deep. The floor drops away under the scum, so past that the cold and the
// drop-off turn you back to where you last stood. The water itself blocks nothing: you walk on the floor under it.
// The box only bounds the check; you're in the water wherever the floor under you is below SurfaceZ.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDWadeZone.generated.h"

class ATDCharacter;
class UBoxComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDWadeZone : public AActor
{
	GENERATED_BODY()

public:
	ATDWadeZone();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, Category="Wade")
	TObjectPtr<UBoxComponent> Box;

	// Half size of the box the water lies in (cm).
	UPROPERTY(EditAnywhere, Category="Wade")
	FVector TriggerHalfExtent = FVector(1000.f, 1000.f, 500.f);

	// The water's surface, world Z (cm).
	UPROPERTY(EditAnywhere, Category="Wade")
	float SurfaceZ = 0.f;

	// Deepest you can stand in (cm of water at the feet): chest deep on Eli.
	UPROPERTY(EditAnywhere, Category="Wade", meta=(ClampMin="40"))
	float MaxDepth = 125.f;

	// The rings a wading step sends across the water (M_L2_Ripple; found by path when empty).
	UPROPERTY(EditAnywhere, Category="Wade")
	TObjectPtr<UMaterialInterface> RippleMaterial;

	// Pace in the water, from ankle deep to chest deep: a share of your pace on dry ground.
	UFUNCTION(BlueprintPure, Category="Wade")
	static float SpeedAtDepth(float DepthCm);

	// How deep it is over a place on the floor (world, cm); 0 where there is no water.
	float GetDepthAt(const FVector& Floor) const;

	// Whoever plays is somewhere below that is no part of it (a cellar under the flooded floor): it lets him be.
	bool bLetsHimBe = false;

	// A ring on the water where nobody wades, Size metres across at its widest.
	void RingAt(const FVector& At, float Size) { Ripple(At, Size); }

private:
	void Leave(ATDCharacter* C);
	void TurnBack(ATDCharacter* C);
	void Ripple(const FVector& At, float Size);
	void TickRipples(float DeltaSeconds);

	UPROPERTY(Transient)
	TObjectPtr<UStaticMesh> RipplePlane;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> RippleMeshes;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> RippleMids;

	TArray<float> RippleAge;
	float RippleTimer = 0.f;
	bool bLoggedRipple = false;

	bool bIn = false;
	bool bHaveSafe = false;
	FVector LastSafe = FVector::ZeroVector;
	int32 Band = -1;
	float LastToast = -100.f;
};
