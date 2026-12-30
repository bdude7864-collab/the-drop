// THE DROP - hold-E mission interaction spot. See TDMissionSpot.h.
#include "Mission/TDMissionSpot.h"

#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "UI/TDGameInstance.h"

#define LOCTEXT_NAMESPACE "TDMissionSpot"

ATDMissionSpot::ATDMissionSpot()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.1f;

	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->InitBoxExtent(BoxHalf);
	Box->SetHiddenInGame(true);
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetCollisionObjectType(ECC_WorldDynamic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Box->SetCanEverAffectNavigation(false);
	RootComponent = Box;
}

void ATDMissionSpot::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	SyncBox();
}

void ATDMissionSpot::BeginPlay()
{
	Super::BeginPlay();
	// RevealTag actors start hidden and without collision until the spot is used.
	if (!RevealTag.IsNone())
	{
		SetTaggedActorsVisible(RevealTag, false);
	}
	SyncBox();
}

void ATDMissionSpot::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bEnabled != bLastEnabled)
	{
		SyncBox();
	}
}

void ATDMissionSpot::SetEnabled(bool bInEnabled)
{
	bEnabled = bInEnabled;
	SyncBox();
}

void ATDMissionSpot::SyncBox()
{
	bLastEnabled = bEnabled;
	if (Box != nullptr)
	{
		Box->SetBoxExtent(BoxHalf);
		Box->SetCollisionEnabled(bEnabled ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
	}
}

void ATDMissionSpot::SetTaggedActorsVisible(FName Tag, bool bVisible)
{
	if (Tag.IsNone() || GetWorld() == nullptr)
	{
		return;
	}
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* A = *It;
		if (IsValid(A) && A != this && A->ActorHasTag(Tag))
		{
			A->SetActorHiddenInGame(!bVisible);
			A->SetActorEnableCollision(bVisible);
		}
	}
}

FText ATDMissionSpot::GetInteractVerb() const
{
	if (!bEnabled)
	{
		return FText::GetEmpty();
	}
	return Verb.IsEmpty() ? LOCTEXT("Use", "Use") : Verb;
}

FText ATDMissionSpot::GetInteractName() const
{
	return bEnabled ? SpotName : FText::GetEmpty();
}

bool ATDMissionSpot::CanBeginInteractHold(ATDCharacter* Who)
{
	return bEnabled && (!CanBeginHold || CanBeginHold(Who));
}

void ATDMissionSpot::OnInteractHoldProgress(ATDCharacter* /*Who*/, float Progress01)
{
	OnHoldProgress.Broadcast(this, Progress01);
}

void ATDMissionSpot::OnInteractHoldCancelled(ATDCharacter* /*Who*/)
{
	OnHoldCancelled.Broadcast(this);
}

void ATDMissionSpot::Interact(ATDCharacter* /*Who*/)
{
	if (!bEnabled)
	{
		return;
	}
	bUsed = true;
	SetEnabled(false);
	if (!HideTag.IsNone())
	{
		SetTaggedActorsVisible(HideTag, false);
	}
	if (!RevealTag.IsNone())
	{
		SetTaggedActorsVisible(RevealTag, true);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] spot used: %s (%s)"), *SpotId.ToString(), *SpotName.ToString());
	OnUsed.Broadcast(this);
	if (!OpenLevel.IsEmpty())
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			Game->TravelTo(OpenLevel);
		}
	}
}

#undef LOCTEXT_NAMESPACE
