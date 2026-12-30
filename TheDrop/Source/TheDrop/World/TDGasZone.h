// THE DROP - a pocket of sewer gas (Layer 2: "sewer gas"). Hydrogen sulphide off stagnant, sewage-fouled water: heavier
// than air, it lies in the low places, full strength up to FullHeight above the pocket's floor, thinning to nothing
// FadeHeight above that, and fading out over EdgeFade toward the sides. It can't be seen. You know it by the smell of
// rotten eggs at a fraction of a part per million, until at about 100 ppm it numbs your sense of smell, and by the
// detector on your chest strap. UTDGasMonitorComponent (on the player) reads it at the mouth and does the rest.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDGasZone.generated.h"

class UBoxComponent;

UCLASS()
class THEDROP_API ATDGasZone : public AActor
{
	GENERATED_BODY()

public:
	ATDGasZone();

	virtual void OnConstruction(const FTransform& Transform) override;

	UPROPERTY(VisibleAnywhere, Category="Gas")
	TObjectPtr<UBoxComponent> Box;

	// Half size of the box the pocket fills (cm).
	UPROPERTY(EditAnywhere, Category="Gas")
	FVector TriggerHalfExtent = FVector(1000.f, 1000.f, 400.f);

	// What the gas lies on, world Z (cm): the water, or the lowest ground in the pocket.
	UPROPERTY(EditAnywhere, Category="Gas")
	float FloorZ = 0.f;

	// Full strength up to this height above the floor (cm)...
	UPROPERTY(EditAnywhere, Category="Gas", meta=(ClampMin="0"))
	float FullHeight = 60.f;

	// ...then thinning to nothing over this much more (cm).
	UPROPERTY(EditAnywhere, Category="Gas", meta=(ClampMin="1"))
	float FadeHeight = 140.f;

	// It fades out over this distance inside the box's sides (cm).
	UPROPERTY(EditAnywhere, Category="Gas", meta=(ClampMin="1"))
	float EdgeFade = 500.f;

	// Hydrogen sulphide where it's thickest (ppm).
	UPROPERTY(EditAnywhere, Category="Gas", meta=(ClampMin="0"))
	float PeakPpm = 300.f;

	float PpmAt(const FVector& At) const;

	// The strongest of every pocket in the level at At (ppm).
	static float PpmAtWorld(const UWorld* World, const FVector& At);
};
