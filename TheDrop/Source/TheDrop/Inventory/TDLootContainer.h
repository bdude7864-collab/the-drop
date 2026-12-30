// THE DROP - something to search: an ammo can a caver left as a cache, a drawer, a dropped pack. Each one is rolled
// once from its own name, so a level always holds the same things, and is empty after you've been through it.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/TDInteractable.h"
#include "Inventory/TDInventoryComponent.h"
#include "TDLootContainer.generated.h"

class UStaticMeshComponent;

USTRUCT(BlueprintType)
struct FTDLootEntry
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category="Loot")
	ETDItem Item = ETDItem::Parts;

	UPROPERTY(EditAnywhere, Category="Loot", meta=(ClampMin="0"))
	int32 Min = 0;

	UPROPERTY(EditAnywhere, Category="Loot", meta=(ClampMin="0"))
	int32 Max = 1;

	// Chance this entry is in there at all.
	UPROPERTY(EditAnywhere, Category="Loot", meta=(ClampMin="0", ClampMax="1"))
	float Chance = 1.f;
};

UCLASS()
class THEDROP_API ATDLootContainer : public AActor, public ITDInteractable
{
	GENERATED_BODY()

public:
	ATDLootContainer();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Loot")
	TObjectPtr<UStaticMeshComponent> Mesh;

	UPROPERTY(EditAnywhere, Category="Loot")
	FText DisplayName;

	// Scarce by default: a few workbench parts and a fair chance of one crafting item; rounds are rare.
	UPROPERTY(EditAnywhere, Category="Loot")
	TArray<FTDLootEntry> Loot;

	UPROPERTY(EditAnywhere, Category="Loot")
	FSoftObjectPath SearchSound;

	// Rusted or wedged shut: only a pry spike opens it, and the spike bends doing it. Nobody has been through a jammed
	// one, so every entry is twice as likely to be in there.
	UPROPERTY(EditAnywhere, Category="Loot")
	bool bJammed = false;

	UPROPERTY(EditAnywhere, Category="Loot")
	FSoftObjectPath ForceSound;

	// The cache the pistol is in: whoever searches it finds the pistol (once, for good; Gear/TDPistolComponent) and a
	// few rounds with it, on top of the usual. Place one where the story hands Eli the gun.
	UPROPERTY(EditAnywhere, Category="Loot")
	bool bHoldsPistol = false;

	UPROPERTY(EditAnywhere, Category="Loot", meta=(EditCondition="bHoldsPistol", ClampMin="0"))
	int32 PistolRounds = 7;

	virtual FText GetInteractVerb() const override;
	virtual FText GetInteractName() const override;
	virtual void Interact(ATDCharacter* Who) override;

private:
	bool bSearched = false;
};
