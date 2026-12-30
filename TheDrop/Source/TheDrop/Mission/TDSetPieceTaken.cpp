#include "Mission/TDSetPieceTaken.h"

#include "Components/BoxComponent.h"
#include "Creature/TDGlim.h"
#include "Creature/TDLooter.h"
#include "GameFramework/PlayerController.h"

ATDSetPieceTaken::ATDSetPieceTaken()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.1f;
	// a root, so the actor has a place and a turn (without one it sat at the origin, and nobody ever reached it)
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetBoxExtent(TriggerHalfExtent);
	RootComponent = Box;
}

void ATDSetPieceTaken::BeginPlay()
{
	Super::BeginPlay();
	Box->SetBoxExtent(TriggerHalfExtent);
	UE_LOG(LogTemp, Display, TEXT("[TD set piece] %s waiting at %s (box %s), looter %s, Glim from %s"), *GetName(), *GetActorLocation().ToCompactString(),
		*TriggerHalfExtent.ToCompactString(), Looter != nullptr ? *Looter->GetName() : TEXT("none"), GlimFrom != nullptr ? *GlimFrom->GetName() : TEXT("none"));
}

FVector ATDSetPieceTaken::PlayerLocal() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC != nullptr ? PC->GetPawn() : nullptr;
	return Pawn != nullptr ? GetActorTransform().InverseTransformPosition(Pawn->GetActorLocation()) : FVector(1e9);
}

void ATDSetPieceTaken::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bFired)
	{
		return;
	}
	if (!bArmed)
	{
		const FVector Local = PlayerLocal();
		if (FMath::Abs(Local.X) <= TriggerHalfExtent.X && FMath::Abs(Local.Y) <= TriggerHalfExtent.Y && FMath::Abs(Local.Z) <= TriggerHalfExtent.Z)
		{
			bArmed = true;
			Wait = DelaySeconds;
			UE_LOG(LogTemp, Display, TEXT("[TD set piece] %s: you're at the camp; the Glim comes in %.0f s"), *GetName(), DelaySeconds);
		}
		return;
	}
	Wait -= DeltaSeconds;
	if (Wait <= 0.f)
	{
		Fire();
	}
}

void ATDSetPieceTaken::Fire()
{
	if (bFired)
	{
		return;
	}
	bFired = true;
	const FVector From = GlimFrom != nullptr ? GlimFrom->GetActorLocation() : GetActorLocation() + GetActorForwardVector() * 3000.f;
	const FVector To = Looter != nullptr ? Looter->GetActorLocation() : GetActorLocation();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	const ATDGlim* Glim = GetWorld()->SpawnActor<ATDGlim>(From + FVector(0.f, 0.f, 60.f), (To - From).GetSafeNormal2D().Rotation(), Params);
	UE_LOG(LogTemp, Display, TEXT("[TD set piece] %s: a Glim at %s, %.0f m from %s"), *GetName(), *From.ToCompactString(),
		FVector::Dist(From, To) / 100.f, Looter != nullptr ? *Looter->GetName() : TEXT("nobody"));
	if (Glim == nullptr)
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD set piece] the Glim could not be spawned"));
	}
}
