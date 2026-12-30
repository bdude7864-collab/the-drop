// THE DROP - the ends of the radio: the base Moss talks from, and the relays you set down to carry him deeper
// (coverage rules: Radio/TDRadioSignal.h).
//
// ATDRadioBase: placed once per level at the surface (the Rim Base mast). A level without one has the radio clear
// everywhere. ATDRadioRelay: a rugged case with an antenna and a red pilot light (Glims can't see red), set down with
// Z from a radio relay in the pack, picked up again with E.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/TDInteractable.h"
#include "TDRadioStations.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDRadioBase : public AActor
{
	GENERATED_BODY()

public:
	ATDRadioBase();

	// where the signal comes from: the top of the mast
	FVector GetAntenna() const;

private:
	UPROPERTY(VisibleAnywhere, Category="Radio")
	TObjectPtr<UStaticMeshComponent> Mast;

	UPROPERTY(VisibleAnywhere, Category="Radio")
	TObjectPtr<UStaticMeshComponent> Model;
};

UCLASS()
class THEDROP_API ATDRadioRelay : public AActor, public ITDInteractable
{
	GENERATED_BODY()

public:
	ATDRadioRelay();

	FVector GetAntenna() const;

	virtual FText GetInteractVerb() const override;
	virtual FText GetInteractName() const override;
	virtual void Interact(ATDCharacter* Who) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere, Category="Radio")
	TObjectPtr<UStaticMeshComponent> Case;

	UPROPERTY(VisibleAnywhere, Category="Radio")
	TObjectPtr<UStaticMeshComponent> Whip;

	UPROPERTY(VisibleAnywhere, Category="Radio")
	TObjectPtr<UStaticMeshComponent> Model;

	UPROPERTY(VisibleAnywhere, Category="Radio")
	TObjectPtr<UPointLightComponent> Pilot;

	float Age = 0.f;
	float NextLook = 0.f;
	bool bHears = true;      // something reaches it: a slow blink; nothing: a hasty one
};
