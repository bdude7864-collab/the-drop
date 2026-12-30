// THE DROP - a crafted light you throw: the red flare (a spirit-soaked rag burning in a tin behind a red tail-light
// lens, 90 s) or the lure (a torch bulb on a cell and a clicking relay, flashing white for 40 s). It flies, bounces and
// rolls like a small can, lights what's round it, and burns out. Glims hunt white light and can't see red (design doc:
// Glims), so the lure draws them and the flare is light to work by that they never notice; looters see both.
// GetLights() is how the creature AI will find them.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDThrownLight.generated.h"

class UMaterialInstanceDynamic;
class UStaticMesh;
class UAudioComponent;
class UPointLightComponent;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class ETDLightKind : uint8
{
	RedFlare,
	Lure,
	RescueFlare
};

UCLASS()
class THEDROP_API ATDThrownLight : public AActor
{
	GENERATED_BODY()

public:
	ATDThrownLight();

	// Sets what it is; call before BeginPlay (SpawnActorDeferred) or straight after spawning.
	void Setup(ETDLightKind InKind);

	// Throws it from Where along Velocity (cm/s).
	void Launch(const FVector& Velocity);

	ETDLightKind GetKind() const { return Kind; }
	bool IsLit() const { return Age < BurnSeconds; }
	// Glims see white light only.
	// a red lens hides the crafted flare; a lure's bulb and a rescue flare's flame they see
	bool IsVisibleToGlims() const { return Kind != ETDLightKind::RedFlare && IsLit(); }
	// a rescue flare burning hot drives a Glim off; not once it's sputtering out
	bool RepelsGlims() const { return Kind == ETDLightKind::RescueFlare && Age < BurnSeconds - 8.f; }
	const TCHAR* KindName() const;

	// Every lit thrown light in the world.
	static void GetLights(const UWorld* World, TArray<ATDThrownLight*>& Out);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere, Category="Light")
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY(VisibleAnywhere, Category="Light")
	TObjectPtr<UPointLightComponent> Light;

	UPROPERTY()
	TObjectPtr<UAudioComponent> Hiss;

	// The three as modelled (blender/td_light_props.py, unreal/Python/td_ue_light_props.py): the red flare's tin,
	// the lure, the mine-rescue flare. Without one, the plain tin stands in.
	UPROPERTY()
	TObjectPtr<UStaticMesh> Tin;

	UPROPERTY()
	TObjectPtr<UStaticMesh> RedFlareModel;

	UPROPERTY()
	TObjectPtr<UStaticMesh> LureModel;

	UPROPERTY()
	TObjectPtr<UStaticMesh> RescueFlareModel;

	// the lit end's material (lens, bulb, flame): it glows as bright as the light is
	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> LitEnd;

	bool bModelled = false;

	ETDLightKind Kind = ETDLightKind::RedFlare;
	float BurnSeconds = 90.f;
	float PeakLumens = 1800.f;
	float Age = 0.f;
	float NextClick = 0.f;
	bool bLogged = false;
};
