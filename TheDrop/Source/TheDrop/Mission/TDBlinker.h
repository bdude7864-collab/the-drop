// THE DROP - something left running on a battery: every light and mesh in the level tagged with Tag flashes on and
// off together. Lights go between their own brightness and nothing; meshes have the scalar Glow of their Slot
// material set (between GlowOn and GlowOff). With bFailing the battery is going: now and then a flash is missed or
// comes weak. Placed by unreal/Python/td_ue_dalton.py for Dalton Street's traffic signal (amber, once a second).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDBlinker.generated.h"

class ULightComponent;
class UMaterialInstanceDynamic;

UCLASS()
class THEDROP_API ATDBlinker : public AActor
{
	GENERATED_BODY()

public:
	ATDBlinker();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, Category="Blinker")
	FName Tag = TEXT("TD_Blink");

	// the material slot to light on tagged meshes
	UPROPERTY(EditAnywhere, Category="Blinker")
	FName Slot = TEXT("M_L2_SigAmber");

	UPROPERTY(EditAnywhere, Category="Blinker", meta=(ClampMin="0.1", ForceUnits="s"))
	float Period = 1.f;

	UPROPERTY(EditAnywhere, Category="Blinker", meta=(ClampMin="0.05", ClampMax="0.95"))
	float OnFraction = 0.5f;

	UPROPERTY(EditAnywhere, Category="Blinker")
	float GlowOn = 30.f;

	UPROPERTY(EditAnywhere, Category="Blinker")
	float GlowOff = 0.f;

	UPROPERTY(EditAnywhere, Category="Blinker")
	bool bFailing = true;

protected:
	virtual void BeginPlay() override;

private:
	void Apply(float Level);

	UPROPERTY(Transient)
	TArray<TObjectPtr<ULightComponent>> Lights;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> Glows;

	TArray<float> LightOn;   // each light's own brightness, as placed
	float Level = -1.f;      // what was last applied (0 off, 1 full)
	int32 Beat = -1;
	float BeatLevel = 1.f;   // this flash's strength: a failing battery misses some and gives some weak
};
