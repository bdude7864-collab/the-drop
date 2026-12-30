// THE DROP - the Layer 2 set piece (design doc, Looters): "he watches from the dark as a Glim takes a looter who won't
// switch his light off, heard and not seen". When the player has been inside the trigger (this actor's box,
// TriggerHalfExtent about its location and turn), a Glim is let out at GlimFrom after DelaySeconds. The man's own
// head torch does the rest: he is the lit person nearest it (unless you are, with your lamp on white). Once only.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDSetPieceTaken.generated.h"

class ATDLooter;
class UBoxComponent;

UCLASS()
class THEDROP_API ATDSetPieceTaken : public AActor
{
	GENERATED_BODY()

public:
	ATDSetPieceTaken();

	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;

	// the trigger (no collision: the player's position is tested against it each tick), and the actor's place
	UPROPERTY(VisibleAnywhere, Category="Set piece")
	TObjectPtr<UBoxComponent> Box;

	UPROPERTY(EditAnywhere, Category="Set piece")
	TObjectPtr<ATDLooter> Looter;

	// where the Glim comes from (its own ground, which it goes back to): out of the player's sight
	UPROPERTY(EditAnywhere, Category="Set piece")
	TObjectPtr<AActor> GlimFrom;

	UPROPERTY(EditAnywhere, Category="Set piece", meta=(ForceUnits="cm"))
	FVector TriggerHalfExtent = FVector(700.f, 700.f, 300.f);

	UPROPERTY(EditAnywhere, Category="Set piece", meta=(ClampMin="0", ForceUnits="s"))
	float DelaySeconds = 8.f;

	// Lets it go now, wherever the player is (TD_SetPiece).
	void Fire();

	// Where the player is in the trigger's own frame, cm (for the log).
	FVector PlayerLocal() const;

private:
	bool bArmed = false;
	bool bFired = false;
	float Wait = 0.f;
};
