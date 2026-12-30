// THE DROP - Mission 1.2 night level driver. See TDNightLevel.h.
#include "World/TDNightLevel.h"

#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UI/TDGameInstance.h"

ATDNightLevel::ATDNightLevel()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	HideMeshes = {TEXT("SM_City_Heras")};
}

void ATDNightLevel::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	// Always-loaded sublevels are in the world by now, and the player isn't spawned until every actor is set up.
	TakeOutPlayerStarts();
}

// The streamed city brings its own player start along, and the engine picks at random among all the free ones: about
// half the time the mission began in the street instead of where this level wants it.
int32 ATDNightLevel::TakeOutPlayerStarts()
{
	UWorld* World = GetWorld();
	if (World == nullptr || !World->IsGameWorld())
	{
		return 0;
	}
	TArray<AActor*> ToDestroy;
	for (const ULevel* Level : World->GetLevels())
	{
		if (Level == nullptr || Level == GetLevel())
		{
			continue;
		}
		for (AActor* A : Level->Actors)
		{
			if (IsValid(A) && A->IsA<APlayerStart>())
			{
				ToDestroy.Add(A);
			}
		}
	}
	for (AActor* A : ToDestroy)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD night] took out the streamed level's player start %s at %s"), *A->GetName(), *A->GetActorLocation().ToCompactString());
		A->Destroy();
	}
	return ToDestroy.Num();
}

void ATDNightLevel::BeginPlay()
{
	Super::BeginPlay();
	LevelAddedHandle = FWorldDelegates::LevelAddedToWorld.AddUObject(this, &ATDNightLevel::HandleLevelAdded);
	ApplyNight();
}

void ATDNightLevel::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	FWorldDelegates::LevelAddedToWorld.Remove(LevelAddedHandle);
	LevelAddedHandle.Reset();
	Super::EndPlay(EndPlayReason);
}

void ATDNightLevel::HandleLevelAdded(ULevel* InLevel, UWorld* InWorld)
{
	if (InWorld == GetWorld() && HasActorBegunPlay())
	{
		ApplyNight();
	}
}

int32 ATDNightLevel::PutOutDaylight()
{
	UWorld* World = GetWorld();
	if (World == nullptr || !World->IsGameWorld())
	{
		return 0;
	}
	ULevel* OwnLevel = GetLevel();
	TArray<AActor*> ToDestroy;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* A = *It;
		if (!IsValid(A) || A == this || A->IsActorBeingDestroyed() || A->GetLevel() == OwnLevel)
		{
			continue;
		}
		if (A->IsA<ADirectionalLight>() || A->IsA<ASkyLight>() || A->IsA<ASkyAtmosphere>() || A->IsA<AExponentialHeightFog>()
			|| A->IsA<APostProcessVolume>())
		{
			ToDestroy.Add(A);
		}
	}
	for (AActor* A : ToDestroy)
	{
		A->Destroy();
	}
	return ToDestroy.Num();
}

int32 ATDNightLevel::HideSublevelMeshes()
{
	UWorld* World = GetWorld();
	if (World == nullptr || !World->IsGameWorld() || HideMeshes.Num() == 0)
	{
		return 0;
	}
	TSet<FName> Targets;
	for (const FName& Name : HideMeshes)
	{
		if (!Name.IsNone())
		{
			Targets.Add(Name);
		}
	}
	if (Targets.Num() == 0)
	{
		return 0;
	}
	ULevel* OwnLevel = GetLevel();
	int32 Hid = 0;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* A = *It;
		if (!IsValid(A) || A == this || A->IsActorBeingDestroyed() || A->GetLevel() == OwnLevel)
		{
			continue;
		}
		TInlineComponentArray<UStaticMeshComponent*> Comps(A);
		for (UStaticMeshComponent* Comp : Comps)
		{
			if (Comp == nullptr || Comp->bHiddenInGame)
			{
				continue;
			}
			const UStaticMesh* SM = Comp->GetStaticMesh();
			if (SM != nullptr && Targets.Contains(SM->GetFName()))
			{
				Comp->SetVisibility(false, false);
				Comp->SetHiddenInGame(true);
				Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				++Hid;
			}
		}
	}
	return Hid;
}

int32 ATDNightLevel::ClearSublevelBoxes()
{
	UWorld* World = GetWorld();
	if (World == nullptr || !World->IsGameWorld() || ClearBoxes.Num() == 0) { return 0; }
	const auto InOne = [this](const FVector& At) { return ClearBoxes.ContainsByPredicate([&At](const FBox& B) { return B.IsInside(At); }); };
	int32 Gone = 0;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* A = *It;
		if (!IsValid(A) || A == this || A->IsActorBeingDestroyed() || A->GetLevel() == GetLevel()) { continue; }
		TInlineComponentArray<UPrimitiveComponent*> Comps(A);
		for (UPrimitiveComponent* Comp : Comps)
		{
			UInstancedStaticMeshComponent* Many = Cast<UInstancedStaticMeshComponent>(Comp);
			if (Many != nullptr && Many->GetStaticMesh() != nullptr)
			{
				const FVector Middle = Many->GetStaticMesh()->GetBoundingBox().GetCenter();
				TArray<int32> Out;
				for (int32 I = 0; I < Many->GetInstanceCount(); ++I)
				{
					FTransform T;
					if (Many->GetInstanceTransform(I, T, true) && InOne(T.TransformPosition(Middle))) { Out.Add(I); }
				}
				if (Out.Num() > 0) { Many->RemoveInstances(Out); }
				Gone += Out.Num();
			}
			else if (!Comp->bHiddenInGame && InOne(Comp->Bounds.Origin))
			{
				Comp->SetVisibility(false, false);
				Comp->SetHiddenInGame(true);
				Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				++Gone;
			}
		}
		TInlineComponentArray<UDecalComponent*> Marks(A);
		for (UDecalComponent* Mark : Marks)
		{
			if (Mark->IsVisible() && InOne(Mark->GetComponentLocation())) { Mark->SetVisibility(false); ++Gone; }
		}
	}
	return Gone;
}

int32 ATDNightLevel::GiveRainItsMap()
{
	UWorld* World = GetWorld();
	if (World == nullptr || !World->IsGameWorld() || RainMap == nullptr) { return 0; }
	int32 Given = 0;
	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		UStaticMeshComponent* Comp = It->GetStaticMeshComponent();
		const UStaticMesh* Mesh = Comp != nullptr ? Comp->GetStaticMesh() : nullptr;
		if (Mesh == nullptr || !Mesh->GetName().StartsWith(TEXT("SM_TD_Rain")) || Mesh->GetName().Contains(TEXT("Drips"))) { continue; }
		if (UMaterialInstanceDynamic* Mid = Comp->CreateAndSetMaterialInstanceDynamic(0))
		{
			Mid->SetTextureParameterValue(TEXT("RainMap"), RainMap);
			++Given;
		}
	}
	return Given;
}

void ATDNightLevel::ApplyNight()
{
	const int32 Removed = PutOutDaylight();
	const int32 Hid = HideSublevelMeshes() + ClearSublevelBoxes();
	const int32 OwnMap = GiveRainItsMap();
	TakeOutPlayerStarts();   // a level that streams in later may bring one too: a restart would find it
	if (UTDGameInstance* GI = Cast<UTDGameInstance>(UGameplayStatics::GetGameInstance(this)))
	{
		GI->SetWeatherImmediate(Wetness, Puddles, Gloom, Rain, Night, Blackout, true);
		GI->SetWeatherPlace(HoleCentre, CityYaw);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD night] put out %d daylight actors, hid %d components; rain %.2f with %s; the hole at %s, the city turned %.1f"),
		Removed, Hid, Rain, OwnMap > 0 ? *GetNameSafe(RainMap) : TEXT("the city's map"), *HoleCentre.ToCompactString(), CityYaw);
}
