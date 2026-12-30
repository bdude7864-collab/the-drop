// THE DROP - a paper lying in the world: a real sheet, a little curled, showing its own page. Looking at it within arm's
// reach shows "E  Read  <title>"; reading it puts it in the journal for good and takes it off the floor.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/TDInteractable.h"
#include "TDPaperPickup.generated.h"

class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDPaperPickup : public AActor, public ITDInteractable
{
	GENERATED_BODY()

public:
	ATDPaperPickup();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Paper")
	TObjectPtr<UStaticMeshComponent> Sheet;

	// Row in DT_TD_Papers ("P07").
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paper")
	FName PaperId;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

	virtual FText GetInteractVerb() const override;
	virtual FText GetInteractName() const override;
	virtual void Interact(ATDCharacter* Who) override;

private:
	void ApplyPage();
	FText Title;
};
