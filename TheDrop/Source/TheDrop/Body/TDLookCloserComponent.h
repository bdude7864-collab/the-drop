// THE DROP - looking closely: whoever holds the right mouse button (pad: the left trigger, off the rope) narrows his eyes at a tag, a gauge, a page. The view comes nearer, and as with real eyes only
// while he stands or hangs still; walking ends it. A mission can ask for it as well (a book that lies open before him).
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TDLookCloserComponent.generated.h"

class UCameraComponent;

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDLookCloserComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDLookCloserComponent();

	// The share of the usual field of view that is left at its narrowest.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Look", meta=(ClampMin="0.2", ClampMax="1"))
	float Narrowest = 0.45f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Look", meta=(ClampMin="50"))
	float StillCmS = 90.f;

	// For as long as a mission calls it every frame.
	void Ask() { Asked = 0.1f; }
	float GetHow() const { return How; }                 // 0 to 1

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	UPROPERTY(Transient) TObjectPtr<UCameraComponent> Camera;
	float Wide = 0.f, How = 0.f, Asked = 0.f;
};
