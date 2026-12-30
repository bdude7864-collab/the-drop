// THE DROP - paper in the world.
#include "Papers/TDPaperPickup.h"

#include "Papers/TDPaperJournalComponent.h"
#include "Papers/TDPaperTypes.h"
#include "UI/TDGameInstance.h"
#include "TDCharacter.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "TDPapers"

ATDPaperPickup::ATDPaperPickup()
{
	PrimaryActorTick.bCanEverTick = false;
	Sheet = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Sheet"));
	RootComponent = Sheet;
	// Something to look at and pick up, not to trip over: only the interaction sweep (Visibility) sees it.
	Sheet->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Sheet->SetCollisionResponseToAllChannels(ECR_Ignore);
	Sheet->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Sheet->SetGenerateOverlapEvents(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> SheetMesh(TEXT("/Game/TheDrop/Papers/SM_TD_Paper.SM_TD_Paper"));
	if (SheetMesh.Succeeded())
	{
		Sheet->SetStaticMesh(SheetMesh.Object);
	}
}

void ATDPaperPickup::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyPage();    // so the right page shows in the editor too
}

void ATDPaperPickup::BeginPlay()
{
	Super::BeginPlay();
	const UTDGameInstance* GI = GetGameInstance<UTDGameInstance>();
	if (GI != nullptr && GI->HasFoundPaper(PaperId))
	{
		Destroy();   // already in the journal
		return;
	}
	ApplyPage();
}

void ATDPaperPickup::ApplyPage()
{
	const FTDPaperRow* Row = TDPapers::Find(PaperId);
	if (Row == nullptr)
	{
		Title = FText::GetEmpty();
		return;
	}
	Title = Row->Title;
	UTexture2D* Page = Row->Image.LoadSynchronous();
	if (Page != nullptr && Page->GetSizeY() > 0 && Sheet != nullptr)
	{
		// The sheet is modelled as A4 (21 x 29.7 cm); widen or narrow it to this page's own proportions.
		const float Aspect = static_cast<float>(Page->GetSizeX()) / static_cast<float>(Page->GetSizeY());
		Sheet->SetRelativeScale3D(FVector(Aspect / 0.7071f, 1.f, 1.f));
	}
	if (Page != nullptr && Sheet != nullptr && Sheet->GetMaterial(0) != nullptr)
	{
		UMaterialInstanceDynamic* MID = Sheet->CreateDynamicMaterialInstance(0);
		if (MID != nullptr)
		{
			MID->SetTextureParameterValue(TEXT("Paper"), Page);
		}
	}
}

FText ATDPaperPickup::GetInteractVerb() const
{
	return PaperId.IsNone() ? FText::GetEmpty() : LOCTEXT("Read", "Read");
}

FText ATDPaperPickup::GetInteractName() const
{
	return Title.IsEmpty() ? LOCTEXT("Paper", "Paper") : Title;
}

void ATDPaperPickup::Interact(ATDCharacter* Who)
{
	UTDPaperJournalComponent* Journal = Who != nullptr ? Who->FindComponentByClass<UTDPaperJournalComponent>() : nullptr;
	if (Journal == nullptr)
	{
		return;
	}
	Journal->Collect(PaperId);
	Destroy();
}

#undef LOCTEXT_NAMESPACE
