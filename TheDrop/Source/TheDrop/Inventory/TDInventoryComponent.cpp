// THE DROP - carried resources.
#include "Inventory/TDInventoryComponent.h"

#define LOCTEXT_NAMESPACE "TDInventory"

FText TDItems::Name(ETDItem Item)
{
	switch (Item)
	{
	case ETDItem::Cloth:   return LOCTEXT("Cloth", "Cloth");
	case ETDItem::Alcohol: return LOCTEXT("Alcohol", "Alcohol");
	case ETDItem::Tape:    return LOCTEXT("Tape", "Tape");
	case ETDItem::Blade:   return LOCTEXT("Blade", "Blade");
	case ETDItem::Battery: return LOCTEXT("Battery", "Battery");
	case ETDItem::Parts:   return LOCTEXT("Parts", "Parts");
	case ETDItem::Ammo:    return LOCTEXT("Ammo", "9mm rounds");
	case ETDItem::MedKit:  return LOCTEXT("MedKit", "Med kit");
	case ETDItem::Lure:    return LOCTEXT("Lure", "Lure");
	case ETDItem::RedFlare: return LOCTEXT("RedFlare", "Red flare");
	case ETDItem::PrySpike: return LOCTEXT("PrySpike", "Pry spike");
	case ETDItem::RescueFlare: return LOCTEXT("RescueFlare", "Rescue flare");
	case ETDItem::RadioRelay: return LOCTEXT("RadioRelay", "Radio relay");
	}
	return FText::GetEmpty();
}

int32 TDItems::Carry(ETDItem Item)
{
	return TD::Craft::Carry(ToCraft(Item));
}

int32 UTDInventoryComponent::Add(ETDItem Item, int32 Amount)
{
	return Stock.Add(TDItems::ToCraft(Item), Amount);
}

bool UTDInventoryComponent::Consume(ETDItem Item, int32 Amount)
{
	return Stock.Take(TDItems::ToCraft(Item), Amount);
}

int32 UTDInventoryComponent::Count(ETDItem Item) const
{
	return Stock.Count(TDItems::ToCraft(Item));
}

FString UTDInventoryComponent::Describe() const
{
	FString Out;
	for (int32 i = 0; i < TDItems::Num; ++i)
	{
		const ETDItem Item = static_cast<ETDItem>(i);
		Out += FString::Printf(TEXT("%s%s %d/%d"), Out.IsEmpty() ? TEXT("") : TEXT(", "), *TDItems::Name(Item).ToString(),
			Count(Item), TDItems::Carry(Item));
	}
	return Out;
}

#undef LOCTEXT_NAMESPACE
