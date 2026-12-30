#include "Camp/TDCamp.h"

#include "Body/TDTiredComponent.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Sound/SoundBase.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Inventory/TDWorkbenchActor.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "TDCharacter.h"
#include "UI/TDGameInstance.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "TDCamp"

ATDCamp::ATDCamp()
{
	PrimaryActorTick.bCanEverTick = false;
	CampName = LOCTEXT("Camp", "Camp");
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	// A packed rope bag on the ground, 60 x 40 x 45 cm, strapped, a coil of rope on top (blender/td_camp_props.py,
	// unreal/Python/td_ue_camp_props.py). Without the asset an orange block stands in.
	Kit = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Kit"));
	Kit->SetupAttachment(Root);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Bag(TEXT("/Game/TheDrop/Props/Camp/SM_TD_Camp_KitBag.SM_TD_Camp_KitBag"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Lamp(TEXT("/Game/TheDrop/Props/Camp/SM_TD_Camp_Lantern.SM_TD_Camp_Lantern"));
	bModelled = Bag.Succeeded() && Lamp.Succeeded();
	if (bModelled)
	{
		Kit->SetStaticMesh(Bag.Object);
	}
	else
	{
		static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
		if (Cube.Succeeded())
		{
			Kit->SetStaticMesh(Cube.Object);
		}
		// the plain shape material takes a colour (the cube's own default is the checker grid)
		static ConstructorHelpers::FObjectFinder<UMaterialInterface> Plain(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		if (Plain.Succeeded())
		{
			Kit->SetMaterial(0, Plain.Object);
		}
		Kit->SetRelativeLocation(FVector(0.f, 0.f, 22.5f));
		Kit->SetRelativeScale3D(FVector(0.6f, 0.4f, 0.45f));
	}
	Kit->SetCollisionProfileName(TEXT("BlockAll"));

	// a red hurricane lantern stood on the bag's lid: enough to find the camp by, invisible to Glims. The light
	// sits in its globe, so the lantern itself casts no shadow or it would shut the light in.
	LanternMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("LanternMesh"));
	LanternMesh->SetupAttachment(Root);
	LanternMesh->SetRelativeLocation(FVector(-13.f, 0.f, 44.4f));
	LanternMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	LanternMesh->SetCastShadow(false);
	if (bModelled)
	{
		LanternMesh->SetStaticMesh(Lamp.Object);
	}
	Lantern = CreateDefaultSubobject<UPointLightComponent>(TEXT("Lantern"));
	Lantern->SetupAttachment(Root);
	Lantern->SetRelativeLocation(bModelled ? FVector(-13.f, 0.f, 58.2f) : FVector(0.f, 0.f, 70.f));
	Lantern->SetIntensityUnits(ELightUnits::Lumens);
	Lantern->SetIntensity(60.f);
	Lantern->SetLightColor(FLinearColor(1.f, 0.08f, 0.03f));
	Lantern->SetAttenuationRadius(700.f);
	Lantern->SetCastShadows(true);

	// The gas stove, a pot and a mug of tea, on the ground to the side of the bag. Its light sits between the burner and the pot.
	const FVector StoveAt(40.f, -32.f, 0.f);
	Stove = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Stove"));
	Stove->SetupAttachment(Root);
	Stove->SetRelativeLocationAndRotation(StoveAt, FRotator(0.f, 35.f, 0.f));
	Stove->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	static ConstructorHelpers::FObjectFinderOptional<UStaticMesh> Gas(TEXT("/Game/TheDrop/Props/Camp/SM_TD_Camp_Stove.SM_TD_Camp_Stove"));
	if (Gas.Succeeded())
	{
		Stove->SetStaticMesh(Gas.Get());
	}
	Flame = CreateDefaultSubobject<UPointLightComponent>(TEXT("Flame"));
	Flame->SetupAttachment(Root);
	Flame->SetRelativeLocation(StoveAt + FVector(0.f, 0.f, 16.9f));
	Flame->SetIntensityUnits(ELightUnits::Lumens);
	Flame->SetIntensity(9.f);
	Flame->SetLightColor(FLinearColor(0.16f, 0.36f, 1.f));
	Flame->SetAttenuationRadius(140.f);
	Flame->SetSourceRadius(2.5f);
	Flame->SetVisibility(Stove->GetStaticMesh() != nullptr);
	Burner = CreateDefaultSubobject<UAudioComponent>(TEXT("Burner"));
	Burner->SetupAttachment(Stove);
	Burner->bAutoActivate = false;
	Burner->VolumeMultiplier = 0.2f;
	Burner->PitchMultiplier = 1.3f;
	Burner->bOverrideAttenuation = true;
	Burner->AttenuationOverrides.AttenuationShapeExtents = FVector(40.f, 0.f, 0.f);
	Burner->AttenuationOverrides.FalloffDistance = 450.f;

	Reach = CreateDefaultSubobject<USphereComponent>(TEXT("Reach"));
	Reach->SetupAttachment(Root);
	Reach->SetSphereRadius(300.f);
	Reach->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	Reach->SetCanEverAffectNavigation(false);
}

void ATDCamp::BeginPlay()
{
	Super::BeginPlay();
	if (!bModelled)
	{
		if (UMaterialInstanceDynamic* Paint = Kit->CreateAndSetMaterialInstanceDynamic(0))
		{
			Paint->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.32f, 0.12f, 0.02f));   // a faded orange rope bag
		}
	}
	if (Stove->GetStaticMesh() != nullptr)
	{
		if (USoundBase* Hiss = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Court/S_TD_Gas_Hiss.S_TD_Gas_Hiss"), nullptr, LOAD_NoWarn))
		{
			Burner->SetSound(Hiss);
			Burner->Play();
		}
		// It stands on whatever ground there is at that spot: rubble is not level.
		FHitResult Ground;
		FCollisionQueryParams Mine(SCENE_QUERY_STAT(TDCampStove), true, this);
		const FVector Above = Stove->GetComponentLocation() + FVector(0.f, 0.f, 45.f);
		if (GetWorld()->LineTraceSingleByChannel(Ground, Above, Above - FVector(0.f, 0.f, 95.f), ECC_Visibility, Mine))
		{
			const FVector Down(0.f, 0.f, Ground.ImpactPoint.Z - Stove->GetComponentLocation().Z);
			Stove->AddWorldOffset(Down);
			Flame->AddWorldOffset(Down);
		}
	}
	if (bWithBench)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		const FVector Where = GetActorTransform().TransformPosition(FVector(-40.f, 170.f, 45.f));
		GetWorld()->SpawnActor<ATDWorkbench>(Where, GetActorRotation(), Params);
	}
	Reach->OnComponentBeginOverlap.AddDynamic(this, &ATDCamp::OnReach);
	// someone already standing in it when it appears (TD_Camp) has reached it too
	TArray<AActor*> Inside;
	Reach->GetOverlappingActors(Inside, APawn::StaticClass());
	for (AActor* A : Inside)
	{
		OnReach(Reach, A, nullptr, 0, false, FHitResult());
	}
}

FTransform ATDCamp::GetWakeTransform() const
{
	// on your feet in front of the kit, facing it
	const FVector At = GetActorTransform().TransformPosition(WakeOffset) + FVector(0.f, 0.f, 100.f);
	return FTransform((GetActorLocation() - At).GetSafeNormal2D().Rotation(), At);
}

void ATDCamp::OnReach(UPrimitiveComponent* Overlapped, AActor* Other, UPrimitiveComponent* OtherComp, int32 BodyIndex, bool bFromSweep,
	const FHitResult& Sweep)
{
	const APawn* Pawn = Cast<APawn>(Other);
	if (Pawn == nullptr || !Pawn->IsPlayerControlled())
	{
		return;
	}
	if (UTDGameInstance* GI = GetGameInstance<UTDGameInstance>())
	{
		GI->ReachCamp(this, const_cast<APawn*>(Pawn));
	}
}

FText ATDCamp::GetInteractVerb() const
{
	const ATDCharacter* Who = Cast<ATDCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (Who != nullptr && Who->Tired != nullptr && Who->Tired->CanSleep())
	{
		return LOCTEXT("Sleep", "Sleep");
	}
	return FText::GetEmpty();
}

FText ATDCamp::GetInteractName() const
{
	return LOCTEXT("KitBag", "Kit bag");
}

bool ATDCamp::CanBeginInteractHold(ATDCharacter* Who)
{
	return Who != nullptr && Who->Tired != nullptr && Who->Tired->CanSleep();
}

void ATDCamp::Interact(ATDCharacter* Who)
{
	if (Who != nullptr && Who->Tired != nullptr)
	{
		Who->Tired->StartSleep(this);
	}
}

#undef LOCTEXT_NAMESPACE
