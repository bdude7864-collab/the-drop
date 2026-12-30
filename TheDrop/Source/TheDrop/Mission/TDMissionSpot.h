// THE DROP - a hold-E mission interaction spot (taking the anchor kit from the command table, placing the edge roller).
// Uses the shared hold-to-use flow in UTDInteractionComponent (Work hands pose, thin progress bar, 60 cm move cancel).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/TDInteractable.h"
#include "TDMissionSpot.generated.h"

class ATDCharacter;
class ATDMissionSpot;
class UBoxComponent;

DECLARE_MULTICAST_DELEGATE_OneParam(FTDMissionSpotUsed, ATDMissionSpot*);
DECLARE_MULTICAST_DELEGATE_TwoParams(FTDMissionSpotProgress, ATDMissionSpot*, float /*Progress01*/);

UCLASS()
class THEDROP_API ATDMissionSpot : public AActor, public ITDInteractable
{
	GENERATED_BODY()

public:
	ATDMissionSpot();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Spot")
	TObjectPtr<UBoxComponent> Box;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spot")
	FName SpotId;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spot")
	FText Verb;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spot")
	FText SpotName;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spot", meta=(ClampMin="0"))
	float HoldSeconds = 1.5f;

	// Held as long as he likes: whoever listens to OnHoldProgress does what it does, and says how far it is in Share. It is never used up.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spot")
	bool bHoldsOn = false;
	float Share = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spot")
	FVector BoxHalf = FVector(30.f, 30.f, 30.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spot")
	bool bEnabled = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spot")
	FName HideTag;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spot")
	FName RevealTag;

	// Set: using the spot fades to black in a second and opens this level behind the loading screen (a map's short name
	// or its whole path).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spot")
	FString OpenLevel;

	FTDMissionSpotUsed OnUsed;
	FTDMissionSpotProgress OnHoldProgress;
	FTDMissionSpotUsed OnHoldCancelled;
	TFunction<bool(ATDCharacter*)> CanBeginHold;

	void SetEnabled(bool bInEnabled);
	bool WasUsed() const { return bUsed; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	// ITDInteractable
	virtual FText GetInteractVerb() const override;
	virtual FText GetInteractName() const override;
	virtual float GetInteractHoldSeconds() const override { return FMath::Max(0.f, HoldSeconds); }
	virtual bool HoldsOn() const override { return bHoldsOn; }
	virtual float GetHoldsOnShare() const override { return Share; }
	virtual bool InteractUsesRigPose() const override { return false; }   // Work pose
	virtual bool CanBeginInteractHold(ATDCharacter* Who) override;
	virtual void OnInteractHoldProgress(ATDCharacter* Who, float Progress01) override;
	virtual void OnInteractHoldCancelled(ATDCharacter* Who) override;
	virtual void Interact(ATDCharacter* Who) override;

protected:
	virtual void BeginPlay() override;

private:
	void SyncBox();
	void SetTaggedActorsVisible(FName Tag, bool bVisible);

	bool bLastEnabled = false;
	bool bUsed = false;
};
