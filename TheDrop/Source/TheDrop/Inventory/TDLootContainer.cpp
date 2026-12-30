// THE DROP - searchable container.
#include "Inventory/TDLootContainer.h"

#include "Gear/TDPistolComponent.h"
#include "Interaction/TDInteractionComponent.h"
#include "TDCharacter.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "TDLoot"

ATDLootContainer::ATDLootContainer()
{
	PrimaryActorTick.bCanEverTick = false;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	Mesh->SetCollisionProfileName(TEXT("BlockAll"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Can(TEXT("/Game/TheDrop/Props/SM_TD_AmmoCan.SM_TD_AmmoCan"));
	if (Can.Succeeded())
	{
		Mesh->SetStaticMesh(Can.Object);
	}
	DisplayName = LOCTEXT("AmmoCan", "Ammo can");
	SearchSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Papers/S_TD_Search_Can.S_TD_Search_Can"));
	ForceSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Papers/S_TD_Plate_Scrape.S_TD_Plate_Scrape"));

	auto Entry = [this](ETDItem Item, int32 Min, int32 Max, float Chance)
	{
		FTDLootEntry E;
		E.Item = Item;
		E.Min = Min;
		E.Max = Max;
		E.Chance = Chance;
		Loot.Add(E);
	};
	Entry(ETDItem::Parts, 2, 5, 1.f);
	Entry(ETDItem::Cloth, 1, 1, 0.5f);
	Entry(ETDItem::Alcohol, 1, 1, 0.35f);
	Entry(ETDItem::Tape, 1, 1, 0.4f);
	Entry(ETDItem::Blade, 1, 1, 0.25f);
	Entry(ETDItem::Battery, 1, 1, 0.35f);
	Entry(ETDItem::Ammo, 1, 3, 0.2f);
	Entry(ETDItem::RescueFlare, 1, 1, 0.08f);   // a real find: miners kept them for the worst moment
}

FText ATDLootContainer::GetInteractVerb() const
{
	return bSearched ? FText::GetEmpty() : bJammed ? LOCTEXT("Force", "Force open") : LOCTEXT("Search", "Search");
}

FText ATDLootContainer::GetInteractName() const
{
	return bJammed && !bSearched ? FText::Format(LOCTEXT("JammedName", "{0} (jammed)"), DisplayName) : DisplayName;
}

void ATDLootContainer::Interact(ATDCharacter* Who)
{
	if (bSearched || Who == nullptr)
	{
		return;
	}
	UTDInventoryComponent* Inventory = Who->FindComponentByClass<UTDInventoryComponent>();
	UTDInteractionComponent* Interaction = Who->FindComponentByClass<UTDInteractionComponent>();
	const bool bForced = bJammed;
	if (bJammed)
	{
		if (Inventory == nullptr || !Inventory->Consume(ETDItem::PrySpike, 1))
		{
			if (Interaction != nullptr)
			{
				Interaction->ShowToast(LOCTEXT("NeedSpike", "Jammed shut. A pry spike would force it: 1 blade, 1 tape, 1 part"));
			}
			return;
		}
		if (USoundBase* Sound = Cast<USoundBase>(ForceSound.TryLoad()))
		{
			UGameplayStatics::PlaySoundAtLocation(this, Sound, GetActorLocation());
		}
		bJammed = false;
	}
	bSearched = true;

	// The same roll every time this level loads: seeded by the container's own name and the map.
	FRandomStream Roll(static_cast<int32>(GetTypeHash(GetName()) ^ (GetTypeHash(GetWorld()->GetMapName()) * 2654435761u)));
	TArray<FString> Lines;
	if (bForced)
	{
		Lines.Add(LOCTEXT("SpikeBent", "Pry spike bent").ToString());
	}
	if (bHoldsPistol)
	{
		UTDPistolComponent* Gun = Who->FindComponentByClass<UTDPistolComponent>();
		if (Gun != nullptr && !Gun->HasPistol())
		{
			Gun->Find();
			Lines.Add(LOCTEXT("Pistol", "A pistol  [1] draws it").ToString());
		}
		const int32 Rounds = Inventory != nullptr ? Inventory->Add(ETDItem::Ammo, PistolRounds) : 0;
		if (Rounds > 0)
		{
			Lines.Add(FString::Printf(TEXT("%s +%d"), *TDItems::Name(ETDItem::Ammo).ToString(), Rounds));
		}
	}
	for (const FTDLootEntry& E : Loot)
	{
		if (Roll.FRand() > FMath::Min(1.f, E.Chance * (bForced ? 2.f : 1.f)))
		{
			continue;
		}
		const int32 Found = Roll.RandRange(E.Min, FMath::Max(E.Min, E.Max));
		if (Found <= 0)
		{
			continue;
		}
		const int32 Took = Inventory != nullptr ? Inventory->Add(E.Item, Found) : 0;
		Lines.Add(Took > 0 ? FString::Printf(TEXT("%s +%d"), *TDItems::Name(E.Item).ToString(), Took)
			: FString::Printf(TEXT("%s (full)"), *TDItems::Name(E.Item).ToString()));
	}

	if (USoundBase* Sound = Cast<USoundBase>(SearchSound.TryLoad()))
	{
		UGameplayStatics::PlaySoundAtLocation(this, Sound, GetActorLocation());
	}
	if (Interaction != nullptr)
	{
		Interaction->ShowToast(Lines.Num() > 0 ? FText::FromString(FString::Join(Lines, TEXT("     ")))
			: LOCTEXT("Empty", "Empty"));
	}
	UE_LOG(LogTemp, Display, TEXT("[TD loot] %s%s: %s | carrying %s"), *GetName(), bForced ? TEXT(" (forced)") : TEXT(""),
		Lines.Num() > 0 ? *FString::Join(Lines, TEXT(", ")) : TEXT("empty"),
		Inventory != nullptr ? *Inventory->Describe() : TEXT("-"));
}

#undef LOCTEXT_NAMESPACE
