// THE DROP - what Eli carries: scavenged resources for crafting and the workbench, and what he has made from them.
// Everything is scarce and has a carry limit, so a full pocket means leaving things behind. The rules (limits,
// recipes) are plain C++ in TDCrafting.h, tested offline.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Inventory/TDCrafting.h"
#include "TDInventoryComponent.generated.h"

UENUM(BlueprintType)
enum class ETDItem : uint8
{
	Cloth,      // rags and torn clothing: bandages, wicks
	Alcohol,    // spirits and cleaning alcohol: medkits, fire
	Tape,       // duct and electrical tape: binds everything
	Blade,      // scrap blades and saw pieces: tools and spikes
	Battery,    // lamp cells
	Parts,      // screws, springs and fittings for the workbench
	Ammo,       // 9 mm rounds for the pistol
	MedKit,     // crafted: treats one injury
	Lure,       // crafted: a flashing white light that draws Glims
	RedFlare,   // crafted: red light Glims can't see
	PrySpike,   // crafted: forces a jammed cache or door
	RescueFlare, // found: a mine-rescue flare that drives a Glim off for a few seconds
	RadioRelay   // found or given: set down with Z, carries the radio further down
};

namespace TDItems
{
	constexpr int32 Num = TD::Craft::NumItems;
	THEDROP_API FText Name(ETDItem Item);
	THEDROP_API int32 Carry(ETDItem Item);   // most you can hold
	inline TD::Craft::Item ToCraft(ETDItem Item) { return static_cast<TD::Craft::Item>(Item); }
	inline ETDItem FromCraft(TD::Craft::Item Item) { return static_cast<ETDItem>(Item); }
}
static_assert(static_cast<int32>(ETDItem::RadioRelay) + 1 == TD::Craft::NumItems, "ETDItem must match TD::Craft::Item");
static_assert(static_cast<int32>(ETDItem::MedKit) == static_cast<int32>(TD::Craft::Item::MedKit), "ETDItem must match TD::Craft::Item");

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDInventoryComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	// Adds up to the carry limit and returns how many actually went in.
	UFUNCTION(BlueprintCallable, Category="Inventory")
	int32 Add(ETDItem Item, int32 Amount);

	// Takes Amount if there is that much; false (and nothing taken) if not.
	UFUNCTION(BlueprintCallable, Category="Inventory")
	bool Consume(ETDItem Item, int32 Amount);

	UFUNCTION(BlueprintPure, Category="Inventory")
	int32 Count(ETDItem Item) const;

	// "Cloth 2/3, Alcohol 0/3, ..." for the log and the console.
	FString Describe() const;

	TD::Craft::Stock& GetStock() { return Stock; }
	const TD::Craft::Stock& GetStock() const { return Stock; }

private:
	TD::Craft::Stock Stock;
};
