// THE DROP - turning emergency beacons on fire engines and incident vehicles (actors tagged TD_Emergency).
// Rotating beams sweep wet brick without strobe flashes (capped well below 3 Hz for photosensitive safety).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDEmergencyLights.generated.h"

class ULightComponent;
class UMaterialInstanceDynamic;

UCLASS()
class THEDROP_API ATDEmergencyLights : public AActor
{
	GENERATED_BODY()

public:
	ATDEmergencyLights();

	// Revolutions per minute around world up; clamped < 180 rpm (< 3 rev/s) so nothing flashes faster than 3 Hz.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Beacons", meta=(ClampMin="0", ClampMax="175"))
	float Rpm = 95.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Beacons")
	TArray<FName> LensSlots;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Beacons")
	float GlowIdle = 2.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Beacons")
	float GlowPeak = 60.f;

	// Accessibility: beacons and lenses stay on and still instead of turning.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Beacons")
	bool bSteady = false;

	void SetSteady(bool bInSteady);
	void RefreshActors();

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	static bool IsWorthTurning(const ULightComponent& L, const FVector& Eye, const FVector& Ahead, uint32 Frame);
	uint32 Turn = 0;

	struct FBeaconLight
	{
		TWeakObjectPtr<ULightComponent> Light;
		FRotator InitialWorldRot = FRotator::ZeroRotator;
	};
	struct FBeaconActor
	{
		TWeakObjectPtr<AActor> Actor;
		float StartAngleDeg = 0.f;
		float SpeedScale = 1.f;
		TArray<FBeaconLight> Lights;
		TArray<TObjectPtr<UMaterialInstanceDynamic>> Lenses;
	};

	void HandleLevelAdded(ULevel* InLevel, UWorld* InWorld);

	TArray<FBeaconActor> Beacons;
	FDelegateHandle LevelAddedHandle;
	bool bAppliedSteady = false;
};
