// THE DROP - an answer point for call-out search (Mission 1.3 "Halloran Court", e.g. Ana knocking on a pipe in 2A).
// During UTDCallOutComponent's 4 s silent listening window, answers 1..1.8 s in when enabled and within HearMetres,
// attenuated by any floors/walls in between, and shows the directional caption so search works with or without sound.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDCallPoint.generated.h"

class USceneComponent;
class USoundBase;

UCLASS()
class THEDROP_API ATDCallPoint : public AActor
{
	GENERATED_BODY()

public:
	ATDCallPoint();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Call")
	FName CallId;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Call", meta=(ClampMin="1", Units="m"))
	float HearMetres = 22.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Call")
	TObjectPtr<USoundBase> Answer;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Call")
	bool bEnabled = true;

private:
	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Root;
};
