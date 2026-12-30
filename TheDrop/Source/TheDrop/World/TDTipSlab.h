// THE DROP - a slab that tips (Layer 2: "slabs that tip"). A piece of the street lies across the rubble, balanced on a
// ridge, one end resting on the slope and the other hanging out over a dip. Walk out past the ridge and it shifts under
// you: grit runs off its edge and it grinds. Step back and it holds. Stay out on the end and it goes, front end down
// onto the rubble with a crack and a jolt, and a puff of dust, and you ride it down. Once down, it stays down.
// The actor's origin is the ridge (the slab's underside crosses it there); +X is the end that overhangs.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDTipSlab.generated.h"

class UAudioComponent;
class USoundAttenuation;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;
class UTDDustComponent;

UCLASS()
class THEDROP_API ATDTipSlab : public AActor
{
	GENERATED_BODY()

public:
	ATDTipSlab();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, Category="Tip")
	TObjectPtr<USceneComponent> Ridge;

	UPROPERTY(VisibleAnywhere, Category="Tip")
	TObjectPtr<UStaticMeshComponent> Slab;

	// The slab's mesh, modelled at full size and centred on its middle (blender/td_l2_slab.py: SM_L2_TipSlab, broken
	// pavement). Left empty, the engine cube is scaled to SlabSize as a stand-in.
	UPROPERTY(EditAnywhere, Category="Tip")
	TObjectPtr<UStaticMesh> SlabMesh;

	// The slab (cm): length along X, width, thickness.
	UPROPERTY(EditAnywhere, Category="Tip")
	FVector SlabSize = FVector(320.f, 200.f, 22.f);

	// How much of the length lies behind the ridge (cm); the rest overhangs.
	UPROPERTY(EditAnywhere, Category="Tip")
	float BackLength = 140.f;

	// How far the overhanging end drops (degrees) before it meets the rubble.
	UPROPERTY(EditAnywhere, Category="Tip", meta=(ClampMin="2", ClampMax="40"))
	float TipDegrees = 14.f;

	// How long it grinds with you out past the ridge before it goes (s).
	UPROPERTY(EditAnywhere, Category="Tip", meta=(ClampMin="0.3"))
	float GrindSeconds = 1.4f;

	// Drop it now (TD_Tip).
	UFUNCTION(BlueprintCallable, Category="Tip")
	void Tip();

	bool IsDown() const { return Stage == EStage::Down; }

private:
	enum class EStage : uint8 { Still, Grinding, Tipping, Down };

	bool PlayerOut() const;
	void SetTilt(float Degrees);

	EStage Stage = EStage::Still;
	float StageTime = 0.f;
	float RestPitch = 0.f;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> GrindSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> DropSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Attenuation;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Grinding;

	// the dust knocked up where its end comes down
	UPROPERTY()
	TObjectPtr<UTDDustComponent> Dust;
};
