// THE DROP - a workbench at a camp. E steps up to it: the screen lists the upgrades (TDWorkbench.h), and working on
// one takes your hands for some seconds with the camp still going on round you. Upgrades are saved for good
// (UTDGameInstance) and read by the lamp and the rope kit through TDBench::Finished().
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/TDInteractable.h"
#include "Inventory/TDWorkbench.h"
#include "TDWorkbenchActor.generated.h"

class STDWorkbench;
class UStaticMeshComponent;
class ATDCharacter;
struct FKey;

namespace TDBench
{
	// The upgrades done so far in this save.
	THEDROP_API TD::Craft::Done Finished(const UObject* WorldContext);
	// Whether the pistol has been found in this save (its upgrades wait for it).
	THEDROP_API bool HasPistol(const UObject* WorldContext);
}

UCLASS()
class THEDROP_API ATDWorkbench : public AActor, public ITDInteractable
{
	GENERATED_BODY()

public:
	ATDWorkbench();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Workbench")
	TObjectPtr<UStaticMeshComponent> Bench;

	UPROPERTY(EditAnywhere, Category="Workbench")
	FSoftObjectPath WorkSound;

	UPROPERTY(EditAnywhere, Category="Workbench")
	FSoftObjectPath DoneSound;

	virtual FText GetInteractVerb() const override;
	virtual FText GetInteractName() const override;
	virtual void Interact(ATDCharacter* Who) override;

	bool IsOpen() const { return Screen.IsValid(); }
	void Close();
	// Starts work on upgrade Index (TD::Craft::Upgrades()).
	void Work(int32 Index);

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	// the modelled bench is there (else the block)
	bool bModelled = false;

	void HandleKey(const FKey& Key);
	void Refresh();
	void Say(const FText& Text);

	TSharedPtr<STDWorkbench> Screen;
	TWeakObjectPtr<ATDCharacter> User;
	int32 Selected = 0;
	int32 Working = -1;
	float Elapsed = 0.f;
	FText Note;
};
