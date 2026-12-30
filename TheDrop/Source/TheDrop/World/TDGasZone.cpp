// THE DROP - a pocket of sewer gas. See TDGasZone.h.
#include "World/TDGasZone.h"

#include "Components/BoxComponent.h"
#include "EngineUtils.h"

ATDGasZone::ATDGasZone()
{
	PrimaryActorTick.bCanEverTick = false;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetBoxExtent(TriggerHalfExtent);
	Box->ShapeColor = FColor(150, 160, 60);
	RootComponent = Box;
}

void ATDGasZone::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(TriggerHalfExtent);
}

float ATDGasZone::PpmAt(const FVector& At) const
{
	const FVector L = GetActorTransform().InverseTransformPosition(At);
	const float InX = TriggerHalfExtent.X - FMath::Abs(L.X);
	const float InY = TriggerHalfExtent.Y - FMath::Abs(L.Y);
	if (InX <= 0.f || InY <= 0.f || FMath::Abs(L.Z) > TriggerHalfExtent.Z)
	{
		return 0.f;
	}
	const float Side = FMath::SmoothStep(0.f, 1.f, FMath::Min(InX, InY) / EdgeFade);
	const float Over = At.Z - FloorZ - FullHeight;
	const float Up = Over <= 0.f ? 1.f : FMath::SmoothStep(0.f, 1.f, 1.f - Over / FadeHeight);
	return PeakPpm * Side * Up;
}

float ATDGasZone::PpmAtWorld(const UWorld* World, const FVector& At)
{
	float Best = 0.f;
	if (World != nullptr)
	{
		for (TActorIterator<ATDGasZone> It(World); It; ++It)
		{
			Best = FMath::Max(Best, It->PpmAt(At));
		}
	}
	return Best;
}
