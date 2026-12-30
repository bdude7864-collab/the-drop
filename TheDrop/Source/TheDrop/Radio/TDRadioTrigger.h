// THE DROP - a place in a level where the radio says something when you get there (radio v1).
// Lines by row name from the radio line table (DT_TD_Radio), said in order, once unless bOnce is off.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDRadioTrigger.generated.h"

class UBoxComponent;

UCLASS()
class THEDROP_API ATDRadioTrigger : public AActor
{
	GENERATED_BODY()

public:
	ATDRadioTrigger();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Radio")
	TArray<FName> LineIds;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Radio")
	bool bOnce = true;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnEnter(UPrimitiveComponent* Overlapped, AActor* Other, UPrimitiveComponent* OtherComp, int32 BodyIndex, bool bFromSweep,
		const FHitResult& Sweep);

	UPROPERTY(VisibleAnywhere, Category="Radio")
	TObjectPtr<UBoxComponent> Area;

	bool bDone = false;
};
