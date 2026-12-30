#include "Radio/TDRadioTrigger.h"

#include "Components/BoxComponent.h"
#include "GameFramework/Pawn.h"
#include "Radio/TDRadioComponent.h"

ATDRadioTrigger::ATDRadioTrigger()
{
	PrimaryActorTick.bCanEverTick = false;
	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	Area->SetBoxExtent(FVector(200.f, 200.f, 150.f));
	Area->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	Area->SetCanEverAffectNavigation(false);
	Area->ShapeColor = FColor(255, 160, 40);
	RootComponent = Area;
}

void ATDRadioTrigger::BeginPlay()
{
	Super::BeginPlay();
	Area->OnComponentBeginOverlap.AddDynamic(this, &ATDRadioTrigger::OnEnter);
}

void ATDRadioTrigger::OnEnter(UPrimitiveComponent* Overlapped, AActor* Other, UPrimitiveComponent* OtherComp, int32 BodyIndex,
	bool bFromSweep, const FHitResult& Sweep)
{
	const APawn* Pawn = Cast<APawn>(Other);
	if ((bOnce && bDone) || Pawn == nullptr || !Pawn->IsPlayerControlled())
	{
		return;
	}
	if (UTDRadioComponent* Radio = Other->FindComponentByClass<UTDRadioComponent>())
	{
		bDone = true;
		for (const FName& Id : LineIds)
		{
			Radio->Say(Id);
		}
	}
}
