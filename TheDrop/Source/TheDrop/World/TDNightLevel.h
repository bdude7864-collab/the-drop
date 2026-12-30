// THE DROP - Mission 1.2 night level driver. Destroys daylight actors (directional light, sky light, sky atmosphere,
// exponential height fog) brought in by streamed sublevels (L_HalloranCourt) while keeping this level's own lights
// and any local fog volumes, and sets MPC_TD_Weather immediately without bringing daylight tuning in.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDNightLevel.generated.h"

class UTexture2D;

UCLASS()
class THEDROP_API ATDNightLevel : public AActor
{
	GENERATED_BODY()

public:
	ATDNightLevel();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Night")
	float Rain = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Night")
	float Wetness = 0.9f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Night")
	float Puddles = 0.7f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Night")
	float Gloom = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Night")
	float Night = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Night")
	float Blackout = 1.f;

	// The middle of the hole in this level, and how far the streamed city is turned (degrees): the windows round it go
	// dark with Blackout, and the rain and the puddles follow the city's streets. Mission 1.1 streams the city in turned
	// and moved, so its level sets other values.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Night")
	FVector HoleCentre = FVector(7930.f, -3126.f, 0.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Night", meta=(Units="deg"))
	float CityYaw = 0.f;

	// Static meshes in streamed sublevels to hide and strip collision from on night one (e.g. SM_City_Heras).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Night")
	TArray<FName> HideMeshes;

	// Where something else stands in this mission: whatever of the streamed sublevels has its middle in one of these boxes is taken out (cars, trees, kerbs, marks on the
	// ground, single instances of a set).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Night")
	TArray<FBox> ClearBoxes;

	// The rain map of this level (td_ue_height_bake.py with TD_RAIN_NAME), when something with a roof stands here that L_HalloranCourt does not have. None: the city's own.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Night")
	TObjectPtr<UTexture2D> RainMap;

	// Applies the weather scalars immediately and sweeps out daylight actors and excluded meshes from streamed sublevels.
	void ApplyNight();

	virtual void PostInitializeComponents() override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void HandleLevelAdded(ULevel* InLevel, UWorld* InWorld);
	int32 PutOutDaylight();
	int32 TakeOutPlayerStarts();
	int32 HideSublevelMeshes();
	int32 ClearSublevelBoxes();
	int32 GiveRainItsMap();

	FDelegateHandle LevelAddedHandle;
};
