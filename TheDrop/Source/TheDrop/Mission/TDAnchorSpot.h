// THE DROP - a candidate anchor point in Mission 1.2 (fire engine tow eye, lamp column, or an unsafe fence/bumper/post).
// Always checked before trusted: Unchecked -> Check (1.4 s, Rig hands, toast Verdict) -> Bad (shows Verdict) or
// Good -> Sling (4 s, Rig hands, draws 11 mm sling + karabiner). Refuses a second spot in an already-slung Group.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/TDInteractable.h"
#include "TDAnchorSpot.generated.h"

class ATDAnchorSpot;
class UBoxComponent;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class ETDAnchorSpotState : uint8
{
	Unchecked,
	Bad,
	Good,
	Slung
};

DECLARE_MULTICAST_DELEGATE_OneParam(FTDAnchorSpotChanged, ATDAnchorSpot*);

UCLASS()
class THEDROP_API ATDAnchorSpot : public AActor, public ITDInteractable
{
	GENERATED_BODY()

public:
	ATDAnchorSpot();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Anchor")
	TObjectPtr<UBoxComponent> Box;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Anchor")
	FText SpotName;

	// Two eyes on one engine share a Group and count as one anchor.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Anchor")
	FName Group;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Anchor")
	bool bGood = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Anchor")
	FText Verdict;

	// > 0: sling wraps three times around a vertical column of this radius (cm) centred on the actor; 0: eye at actor.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Anchor", meta=(ClampMin="0"))
	float WrapRadiusCm = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Anchor", meta=(ClampMin="0"))
	float CheckSeconds = 1.4f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Anchor", meta=(ClampMin="0"))
	float SlingSeconds = 4.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Anchor")
	FVector BoxHalf = FVector(30.f, 30.f, 30.f);

	FTDAnchorSpotChanged OnStateChanged;

	ETDAnchorSpotState GetState() const { return State; }
	bool IsSlung() const { return State == ETDAnchorSpotState::Slung; }
	void SetUsable(bool bInUsable);
	bool IsUsable() const { return bUsable; }

	// World location of the karabiner eye once slung (where the anchor leg attaches).
	FVector GetKarabinerWorldLocation() const;

	// Turns a slung anchor's sling and karabiner round its upright to pull towards Target (world).
	void PointAt(const FVector& Target);

	// Slung before anybody comes: what a mission finds rigged already (ATDMasterPoint::Rig).
	void SlingNow(const FVector& Target);

	virtual void OnConstruction(const FTransform& Transform) override;

	// ITDInteractable
	virtual FText GetInteractVerb() const override;
	virtual FText GetInteractName() const override;
	virtual bool ShowLabelWithoutVerb() const override;
	virtual float GetInteractHoldSeconds() const override;
	virtual bool InteractUsesRigPose() const override { return true; }
	virtual bool CanBeginInteractHold(ATDCharacter* Who) override;
	virtual void Interact(ATDCharacter* Who) override;

protected:
	virtual void BeginPlay() override;

private:
	bool IsGroupAlreadySlung() const;
	void BuildSlingAndKarabiner(const FVector& OutwardWorld);
	void SyncBox();

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> SlingVisual;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> KarabinerParts;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMesh> CylinderMesh;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> SlingMaterial;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> ClipSound;

	ETDAnchorSpotState State = ETDAnchorSpotState::Unchecked;
	bool bUsable = true;
	FVector KarabinerOffsetWorld = FVector(14.f, 0.f, 0.f);
};
