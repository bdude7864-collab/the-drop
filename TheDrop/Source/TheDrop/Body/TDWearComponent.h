// THE DROP - clothes on a person: a skeletal mesh that goes along with the body it is attached to (a MetaHuman's Body).
#pragma once

#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "TDWearComponent.generated.h"

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDWearComponent : public USkeletalMeshComponent
{
	GENERATED_BODY()

public:
	// The clothes bring their own hands, so the body under them is not drawn. It still moves them, and the head on it.
	UPROPERTY(EditAnywhere, Category="Wear")
	bool bHidesBody = true;

	virtual void OnRegister() override;
	virtual void BeginPlay() override;

private:
	void Follow();
};
