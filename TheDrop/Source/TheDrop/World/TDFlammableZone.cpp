// THE DROP - flammable mains gas zone. See TDFlammableZone.h.
#include "World/TDFlammableZone.h"

#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Mission/TDMission13.h"

ATDFlammableZone::ATDFlammableZone()
{
	PrimaryActorTick.bCanEverTick = true;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetBoxExtent(BoxHalf);
	Box->ShapeColor = FColor(235, 140, 40);
	Box->SetCanEverAffectNavigation(false);
	RootComponent = Box;
}

void ATDFlammableZone::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (Box != nullptr)
	{
		Box->SetBoxExtent(BoxHalf);
	}
}

void ATDFlammableZone::BeginPlay()
{
	Super::BeginPlay();
	if (Box != nullptr)
	{
		Box->SetBoxExtent(BoxHalf);
	}
	CurrentLel = FMath::Clamp(StartLel, 0.f, FMath::Max(0.f, MaxLel));
}

void ATDFlammableZone::SetLeaking(bool bInLeaking)
{
	bLeaking = bInLeaking;
}

void ATDFlammableZone::SetLel(float InLel)
{
	if (!FollowZone.IsNone())
	{
		if (ATDFlammableZone* Source = FindFollowedZone())
		{
			const float Share = FMath::Max(0.01f, RoomShare);
			Source->CurrentLel = FMath::Clamp(InLel / Share, 0.f, FMath::Max(0.f, Source->MaxLel));
			return;
		}
	}
	CurrentLel = FMath::Clamp(InLel, 0.f, FMath::Max(0.f, MaxLel));
}

ATDFlammableZone* ATDFlammableZone::FindFollowedZone() const
{
	if (FollowZone.IsNone() || GetWorld() == nullptr)
	{
		return nullptr;
	}
	for (TActorIterator<ATDFlammableZone> It(GetWorld()); It; ++It)
	{
		if (*It != this && It->ZoneId == FollowZone)
		{
			return *It;
		}
	}
	return nullptr;
}

float ATDFlammableZone::GetLelInternal(int32 Depth) const
{
	if (!FollowZone.IsNone() && Depth < 4)
	{
		if (const ATDFlammableZone* Source = FindFollowedZone())
		{
			return FMath::Clamp(Source->GetLelInternal(Depth + 1) * RoomShare, 0.f, FMath::Max(0.f, MaxLel));
		}
	}
	return FMath::Clamp(CurrentLel * RoomShare, 0.f, FMath::Max(0.f, MaxLel));
}

void ATDFlammableZone::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (FollowZone.IsNone())
	{
		CurrentLel = static_cast<float>(TD::Mission::Court13::StepFlammableLel(
			CurrentLel, bLeaking, RisePerMinute, FallPerMinute, MaxLel, DeltaSeconds));
	}
}

float ATDFlammableZone::LelAt(const FVector& At) const
{
	const FVector Local = GetActorTransform().InverseTransformPosition(At);
	if (FMath::Abs(Local.X) > BoxHalf.X || FMath::Abs(Local.Y) > BoxHalf.Y || FMath::Abs(Local.Z) > BoxHalf.Z)
	{
		return 0.f;
	}
	return GetLel();
}

float ATDFlammableZone::LelAtWorld(const UWorld* World, const FVector& At)
{
	float Best = 0.f;
	if (World != nullptr)
	{
		for (TActorIterator<ATDFlammableZone> It(World); It; ++It)
		{
			Best = FMath::Max(Best, It->LelAt(At));
		}
	}
	return Best;
}
