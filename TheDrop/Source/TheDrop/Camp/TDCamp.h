// THE DROP - a rescuers' camp: where you come to after a Glim gets you.
//
// A kit bag and a red lantern (Glims can't see red), a gas stove to get warm at (Body/TDColdComponent), with a workbench beside it. Walking into it makes it your camp
// (UTDGameInstance::ReachCamp), which saves; when a Glim catches you, the screen goes black and Eli comes to here with
// the injury it gave him (design doc: "You wake at the last camp, and the injury systems apply"). Stand-in shapes until
// the camp kit is modelled. TD_Camp drops one where you stand.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/TDInteractable.h"
#include "TDCamp.generated.h"

class UAudioComponent;
class UPointLightComponent;
class USphereComponent;
class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDCamp : public AActor, public ITDInteractable
{
	GENERATED_BODY()

public:
	ATDCamp();

	virtual FText GetInteractVerb() const override;
	virtual FText GetInteractName() const override;
	virtual float GetInteractHoldSeconds() const override { return 1.5f; }
	virtual bool CanBeginInteractHold(ATDCharacter* Who) override;
	virtual void Interact(ATDCharacter* Who) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Camp")
	FText CampName;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Camp")
	bool bWithBench = true;

	// Where you come to, from the camp (on the ground in front of the kit).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Camp", meta=(MakeEditWidget))
	FVector WakeOffset = FVector(160.f, 0.f, 0.f);

	FTransform GetWakeTransform() const;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnReach(UPrimitiveComponent* Overlapped, AActor* Other, UPrimitiveComponent* OtherComp, int32 BodyIndex, bool bFromSweep,
		const FHitResult& Sweep);

	UPROPERTY(VisibleAnywhere, Category="Camp")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, Category="Camp")
	TObjectPtr<UStaticMeshComponent> Kit;

	UPROPERTY(VisibleAnywhere, Category="Camp")
	TObjectPtr<UPointLightComponent> Lantern;

	UPROPERTY(VisibleAnywhere, Category="Camp")
	TObjectPtr<UStaticMeshComponent> LanternMesh;

	// The gas stove beside the bag: its small blue light and its hiss. Nothing of it is there without the model.
	UPROPERTY(VisibleAnywhere, Category="Camp")
	TObjectPtr<UStaticMeshComponent> Stove;

	UPROPERTY(VisibleAnywhere, Category="Camp")
	TObjectPtr<UPointLightComponent> Flame;

	UPROPERTY(VisibleAnywhere, Category="Camp")
	TObjectPtr<UAudioComponent> Burner;

	// the modelled bag and lantern are there (else the orange block)
	bool bModelled = false;

	UPROPERTY(VisibleAnywhere, Category="Camp")
	TObjectPtr<USphereComponent> Reach;
};
