// THE DROP - the backpack in play: open it (Tab, pad Y), kneel, make things from what you've scavenged or put a med
// kit on an injury; G and T throw a red flare or a lure. It all takes real seconds and the world keeps running: a fall, a hit or being on the rope stops
// the work, and nothing is used up until it's done. The rules are TDCrafting.h; the screen is STDBackpack.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Inventory/TDCrafting.h"
#include "TDCraftingComponent.generated.h"

class STDBackpack;
class UTDInventoryComponent;
class UTDInjuryComponent;
class UTDColdComponent;
class UTDRopeComponent;
class UTDHandsComponent;
class UTDPaperJournalComponent;
class UTDPlaytestLogComponent;
class UTDHeadLampComponent;
struct FKey;

enum class ETDLightKind : uint8;

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDCraftingComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDCraftingComponent();

	// Putting a med kit on: cleaning, dressing, strapping or splinting.
	UPROPERTY(EditAnywhere, Category="Crafting", meta=(ClampMin="1"))
	float TreatSeconds = 6.f;

	UPROPERTY(EditAnywhere, Category="Crafting")
	FSoftObjectPath OpenSound;

	// Tearing rags (med kit, red flare), pulling tape (lure, pry spike), a dressing's wrapper (treating).
	UPROPERTY(EditAnywhere, Category="Crafting")
	FSoftObjectPath ClothSound;

	UPROPERTY(EditAnywhere, Category="Crafting")
	FSoftObjectPath TapeSound;

	UPROPERTY(EditAnywhere, Category="Crafting")
	FSoftObjectPath TreatSound;

	UPROPERTY(EditAnywhere, Category="Crafting")
	FSoftObjectPath DoneSound;

	bool IsOpen() const { return Screen.IsValid(); }
	bool IsWorking() const { return Work.IsBusy() || TreatElapsed >= 0.f; }

	// Opens the backpack if you can (not hanging on the rope, falling, reading or dead); says why not otherwise.
	void Open();
	// Closes it; work half done is put down and nothing is used.
	void Close();
	// Starts making recipe Index (0..3, TD::Craft::Recipes()).
	void Make(int32 Index);
	// Starts putting a med kit on the worst untreated injury.
	void Treat();

	// Throws a red flare (G, pad left), a lure (T, pad right) or a rescue flare (Q, pad down) the way you're looking,
	// if you have one.
	void Throw(ETDLightKind Kind);

	// Sets a radio relay down in front of you (Z), if you have one (Radio/TDRadioStations).
	void SetRelay();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void HandleKey(const FKey& Key);
	void Cancel(const FText& Why);
	FText CantOpen() const;
	FText StopReason() const;
	void Refresh();
	void Say(const FText& Text);
	void PlaySound(const FSoftObjectPath& Sound, float Volume = 1.f) const;

	TD::Craft::Work Work;
	float TreatElapsed = -1.f;   // < 0: not treating
	int32 Selected = 0;
	bool bShownSwap = false;
	FText Note;
	TSharedPtr<STDBackpack> Screen;

	UPROPERTY()
	TObjectPtr<UTDInventoryComponent> Inventory;

	UPROPERTY()
	TObjectPtr<UTDInjuryComponent> Injury;

	UPROPERTY(Transient)
	TObjectPtr<UTDColdComponent> Chill;

	UPROPERTY()
	TObjectPtr<UTDRopeComponent> Rope;

	UPROPERTY()
	TObjectPtr<UTDHandsComponent> Hands;

	UPROPERTY()
	TObjectPtr<UTDPaperJournalComponent> Journal;

	UPROPERTY()
	TObjectPtr<UTDPlaytestLogComponent> PlaytestLog;

	UPROPERTY()
	TObjectPtr<UTDHeadLampComponent> Lamp;
};
