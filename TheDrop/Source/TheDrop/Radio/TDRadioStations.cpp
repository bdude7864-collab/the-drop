#include "Radio/TDRadioStations.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/TDInteractionComponent.h"
#include "Inventory/TDInventoryComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Radio/TDRadioComponent.h"
#include "TDCharacter.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "TDRadio"

namespace
{
void RadioShape(UStaticMeshComponent* Part, UStaticMesh* Mesh, UMaterialInterface* Plain, const FVector& At, const FVector& Scale)
{
	Part->SetStaticMesh(Mesh);
	Part->SetMaterial(0, Plain);   // the plain shape material takes a colour
	Part->SetRelativeLocation(At);
	Part->SetRelativeScale3D(Scale);
	Part->SetCanEverAffectNavigation(false);
}

void RadioPaint(UStaticMeshComponent* Part, const FLinearColor& Color)
{
	if (UMaterialInstanceDynamic* Paint = Part->CreateAndSetMaterialInstanceDynamic(0))
	{
		Paint->SetVectorParameterValue(TEXT("Color"), Color);
	}
}
}

ATDRadioBase::ATDRadioBase()
{
	PrimaryActorTick.bCanEverTick = false;
	// stand-in: a 3 m mast until the Rim Base is built round it
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Plain(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	Mast = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mast"));
	RootComponent = Mast;
	RadioShape(Mast, Cylinder.Object, Plain.Object, FVector::ZeroVector, FVector(0.06f, 0.06f, 3.f));
	Mast->SetCollisionProfileName(TEXT("BlockAll"));
	// The mast as built (blender/td_radio_props.py, unreal/Python/td_ue_radio_props.py): alloy tube on a tripod, a
	// ground-plane aerial, the set at its foot. The plain pole stays, hidden, as what you bump into.
	Model = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Model"));
	Model->SetupAttachment(Mast);
	Model->SetUsingAbsoluteScale(true);
	Model->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Model->SetCanEverAffectNavigation(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Built(TEXT("/Game/TheDrop/Props/Radio/SM_TD_Radio_Base.SM_TD_Radio_Base"));
	if (Built.Succeeded())
	{
		Model->SetStaticMesh(Built.Object);
		Mast->SetVisibility(false);
	}
}

FVector ATDRadioBase::GetAntenna() const
{
	return GetActorLocation() + FVector(0.f, 0.f, 150.f);
}

ATDRadioRelay::ATDRadioRelay()
{
	PrimaryActorTick.bCanEverTick = true;
	// stand-in: a rugged case, 30 x 20 x 25 cm, with a 60 cm whip antenna and a red pilot light
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Plain(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	Case = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Case"));
	RootComponent = Case;
	RadioShape(Case, Cube.Object, Plain.Object, FVector::ZeroVector, FVector(0.3f, 0.2f, 0.25f));
	Case->SetCollisionProfileName(TEXT("BlockAll"));
	Whip = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Whip"));
	Whip->SetupAttachment(Case);
	RadioShape(Whip, Cylinder.Object, Plain.Object, FVector(-30.f, 30.f, 160.f), FVector(0.04f, 0.04f, 2.4f));
	Whip->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// The relay as built: an olive transit case with its whip on a spring base. The plain box stays, hidden, as
	// what you bump into and pick up.
	Model = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Model"));
	Model->SetupAttachment(Case);
	Model->SetUsingAbsoluteScale(true);
	Model->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Model->SetCanEverAffectNavigation(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Built(TEXT("/Game/TheDrop/Props/Radio/SM_TD_Radio_Relay.SM_TD_Radio_Relay"));
	if (Built.Succeeded())
	{
		Model->SetStaticMesh(Built.Object);
		Case->SetVisibility(false);
		Whip->SetVisibility(false);
	}
	Pilot = CreateDefaultSubobject<UPointLightComponent>(TEXT("Pilot"));
	Pilot->SetupAttachment(Case);
	Pilot->SetRelativeLocation(FVector(55.f, 0.f, 30.f));
	Pilot->SetIntensityUnits(ELightUnits::Lumens);
	Pilot->SetIntensity(0.f);
	Pilot->SetLightColor(FLinearColor(1.f, 0.05f, 0.02f));
	Pilot->SetAttenuationRadius(120.f);
	Pilot->SetCastShadows(false);
}

void ATDRadioRelay::BeginPlay()
{
	Super::BeginPlay();
	RadioPaint(Case, FLinearColor(0.12f, 0.1f, 0.02f));    // olive drab
	RadioPaint(Whip, FLinearColor(0.01f, 0.01f, 0.01f));
}

FVector ATDRadioRelay::GetAntenna() const
{
	return GetActorLocation() + FVector(0.f, 0.f, 70.f);
}

void ATDRadioRelay::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	if (Age >= NextLook)
	{
		NextLook = Age + 1.f;
		const APawn* Eli = GetWorld()->GetFirstPlayerController() != nullptr ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr;
		const UTDRadioComponent* Set = Eli != nullptr ? Eli->FindComponentByClass<UTDRadioComponent>() : nullptr;
		bHears = Set == nullptr || Set->GetSignalAt(GetAntenna()) >= 0.25f;
	}
	Pilot->SetIntensity(FMath::Fmod(Age, bHears ? 2.f : 0.4f) < 0.12f ? 3.f : 0.f);   // a red blink every two seconds
}

FText ATDRadioRelay::GetInteractVerb() const
{
	return LOCTEXT("PickUp", "Pick up");
}

FText ATDRadioRelay::GetInteractName() const
{
	return LOCTEXT("Relay", "radio relay");
}

void ATDRadioRelay::Interact(ATDCharacter* Who)
{
	UTDInventoryComponent* Inventory = Who != nullptr ? Who->FindComponentByClass<UTDInventoryComponent>() : nullptr;
	if (Inventory == nullptr)
	{
		return;
	}
	if (Inventory->Add(ETDItem::RadioRelay, 1) <= 0)
	{
		if (UTDInteractionComponent* Interaction = Who->FindComponentByClass<UTDInteractionComponent>())
		{
			Interaction->ShowToast(LOCTEXT("RelayFull", "No room for another relay"));
		}
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD radio] relay picked up at %s"), *GetActorLocation().ToCompactString());
	Destroy();
}

#undef LOCTEXT_NAMESPACE
