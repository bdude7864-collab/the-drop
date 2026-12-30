// THE DROP - still water you wade into. See TDWadeZone.h.
#include "World/TDWadeZone.h"

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/TDInteractionComponent.h"
#include "Rope/TDRopeRay.h"
#include "TDCharacter.h"

#define LOCTEXT_NAMESPACE "TDWade"

namespace
{
	// depth at the feet (cm) -> pace: ankle, knee, thigh, waist, chest
	const float Depths[] = { 0.f, 20.f, 50.f, 80.f, 100.f, 125.f };
	const float Paces[] = { 1.f, 0.9f, 0.72f, 0.52f, 0.42f, 0.32f };
	const TCHAR* const BandNames[] = { TEXT("dry"), TEXT("ankle deep"), TEXT("knee deep"), TEXT("thigh deep"), TEXT("waist deep"), TEXT("chest deep") };

	int32 BandOf(float DepthCm)
	{
		return DepthCm <= 0.f ? 0 : DepthCm < 25.f ? 1 : DepthCm < 60.f ? 2 : DepthCm < 85.f ? 3 : DepthCm < 110.f ? 4 : 5;
	}
}

ATDWadeZone::ATDWadeZone()
{
	PrimaryActorTick.bCanEverTick = true;   // every frame: turning you back has to happen before you've gone far
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetBoxExtent(TriggerHalfExtent);
	Box->ShapeColor = FColor(70, 120, 160);
	RootComponent = Box;
}

void ATDWadeZone::BeginPlay()
{
	Super::BeginPlay();
	Box->SetBoxExtent(TriggerHalfExtent);
	if (RippleMaterial == nullptr)
	{
		RippleMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Environment/L2/Materials/M_L2_Ripple.M_L2_Ripple"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	}
	RipplePlane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	if (RippleMaterial == nullptr || RipplePlane == nullptr)
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD wade] %s: no ripples (material %s, plane %s)"), *GetName(), RippleMaterial ? TEXT("ok") : TEXT("missing"), RipplePlane ? TEXT("ok") : TEXT("missing"));
	}
}

void ATDWadeZone::Ripple(const FVector& At, float Size)
{
	if (RippleMaterial == nullptr || RipplePlane == nullptr)
	{
		return;
	}
	int32 Slot = RippleAge.IndexOfByPredicate([](float A) { return A >= 1.f; });
	if (Slot == INDEX_NONE)
	{
		if (RippleMeshes.Num() >= 12)
		{
			return;
		}
		UStaticMeshComponent* M = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		M->SetStaticMesh(RipplePlane);
		M->SetMobility(EComponentMobility::Movable);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetCastShadow(false);
		M->RegisterComponent();
		UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(RippleMaterial, this);
		M->SetMaterial(0, Mid);
		RippleMeshes.Add(M);
		RippleMids.Add(Mid);
		RippleAge.Add(1.f);
		Slot = RippleMeshes.Num() - 1;
	}
	RippleMeshes[Slot]->SetWorldLocation(FVector(At.X, At.Y, SurfaceZ + 0.6f));
	RippleMeshes[Slot]->SetWorldScale3D(FVector(Size, Size, 1.f));
	RippleMeshes[Slot]->SetVisibility(true);
	RippleAge[Slot] = 0.f;
	RippleMids[Slot]->SetScalarParameterValue(TEXT("Age"), 0.f);
	if (!bLoggedRipple)
	{
		bLoggedRipple = true;
		UE_LOG(LogTemp, Log, TEXT("[TD wade] first ripple at %s, %.0f cm across"), *RippleMeshes[Slot]->GetComponentLocation().ToCompactString(), Size * 100.f);
	}
}

void ATDWadeZone::TickRipples(float DeltaSeconds)
{
	for (int32 I = 0; I < RippleAge.Num(); ++I)
	{
		if (RippleAge[I] >= 1.f)
		{
			continue;
		}
		RippleAge[I] = FMath::Min(1.f, RippleAge[I] + DeltaSeconds / 2.4f);
		RippleMids[I]->SetScalarParameterValue(TEXT("Age"), RippleAge[I]);
		if (RippleAge[I] >= 1.f)
		{
			RippleMeshes[I]->SetVisibility(false);
		}
	}
}

float ATDWadeZone::SpeedAtDepth(float DepthCm)
{
	if (DepthCm <= 0.f)
	{
		return 1.f;
	}
	const int32 N = UE_ARRAY_COUNT(Depths);
	for (int32 I = 1; I < N; ++I)
	{
		if (DepthCm <= Depths[I])
		{
			const float A = (DepthCm - Depths[I - 1]) / (Depths[I] - Depths[I - 1]);
			return FMath::Lerp(Paces[I - 1], Paces[I], A);
		}
	}
	return Paces[N - 1];
}

float ATDWadeZone::GetDepthAt(const FVector& Floor) const
{
	const FVector L = GetActorTransform().InverseTransformPosition(Floor);
	const bool bOver = FMath::Abs(L.X) <= TriggerHalfExtent.X && FMath::Abs(L.Y) <= TriggerHalfExtent.Y && FMath::Abs(L.Z) <= TriggerHalfExtent.Z;
	return bOver ? FMath::Max(SurfaceZ - static_cast<float>(Floor.Z), 0.f) : 0.f;
}

void ATDWadeZone::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	TickRipples(DeltaSeconds);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* C = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (C == nullptr || C->GetCharacterMovement() == nullptr || C->GetCapsuleComponent() == nullptr)
	{
		return;
	}
	const UCharacterMovementComponent* Move = C->GetCharacterMovement();
	const FVector Feet = C->GetActorLocation() - FVector(0.f, 0.f, C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const float Depth = bLetsHimBe ? 0.f : GetDepthAt(Feet);

	if (Depth > MaxDepth)
	{
		TurnBack(C);
		return;
	}
	if (Move->IsMovingOnGround())
	{
		LastSafe = C->GetActorLocation();
		bHaveSafe = true;
	}
	if (Depth <= 0.f)
	{
		if (bIn)
		{
			Leave(C);
		}
		return;
	}
	if (!bIn)
	{
		Ripple(Feet, 2.6f);   // the first step in
	}
	bIn = true;
	C->SetWading(Depth, SpeedAtDepth(Depth));
	// rings off your legs as you push through, closer together the faster you go
	const float Speed = Move->Velocity.Size2D();
	RippleTimer -= DeltaSeconds;
	if (Speed > 25.f && RippleTimer <= 0.f)
	{
		Ripple(Feet, FMath::GetMappedRangeValueClamped(FVector2D(10.f, 110.f), FVector2D(1.8f, 3.2f), Depth));
		RippleTimer = FMath::Clamp(0.62f - Speed / 700.f, 0.3f, 0.6f);
	}
	if (Depth > 70.f && C->bIsCrouched)
	{
		C->UnCrouch();   // you'd have your face in it
	}
	const int32 Now = BandOf(Depth);
	if (Now != Band)
	{
		Band = Now;
		UE_LOG(LogTemp, Log, TEXT("[TD wade] %s (%.0f cm): pace %.0f%%"), BandNames[Now], Depth, SpeedAtDepth(Depth) * 100.f);
	}
}

void ATDWadeZone::Leave(ATDCharacter* C)
{
	bIn = false;
	Band = 0;
	C->SetWading(0.f, 1.f);
	UE_LOG(LogTemp, Log, TEXT("[TD wade] out of the water"));
}

void ATDWadeZone::TurnBack(ATDCharacter* C)
{
	UCharacterMovementComponent* Move = C->GetCharacterMovement();
	FVector To = LastSafe;
	if (!bHaveSafe)
	{
		// nowhere you stood before (put down in it): the nearest floor that's shallow enough, looking outward
		const float Half = C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		FCollisionQueryParams Q(SCENE_QUERY_STAT(TDWadeShore), false, C);
		bool bFound = false;
		for (float R = 200.f; R <= 4000.f && !bFound; R += 200.f)
		{
			for (int32 K = 0; K < 16 && !bFound; ++K)
			{
				const FVector Dir = FRotator(0.f, K * 22.5f, 0.f).Vector();
				const FVector At = C->GetActorLocation() + Dir * R;
				FHitResult Hit;
				if (TDRopeRay::Meets(GetWorld(), Hit, FVector(At.X, At.Y, SurfaceZ + 400.f), FVector(At.X, At.Y, SurfaceZ - MaxDepth), Q)
					&& SurfaceZ - Hit.ImpactPoint.Z < MaxDepth - 20.f)
				{
					To = Hit.ImpactPoint + FVector(0.f, 0.f, Half + 2.f);
					bFound = true;
				}
			}
		}
		if (!bFound)
		{
			return;
		}
	}
	C->SetActorLocation(To, false, nullptr, ETeleportType::TeleportPhysics);
	Move->Velocity = FVector(0.f, 0.f, FMath::Min(Move->Velocity.Z, 0.f));
	LastSafe = To;
	bHaveSafe = true;
	const float T = GetWorld()->GetTimeSeconds();
	if (T - LastToast > 4.f)
	{
		LastToast = T;
		UE_LOG(LogTemp, Log, TEXT("[TD wade] too deep: turned back"));
		if (UTDInteractionComponent* Interaction = C->FindComponentByClass<UTDInteractionComponent>())
		{
			Interaction->ShowToast(LOCTEXT("TooDeep", "Too deep. The floor drops away under the water."), 3.f);
		}
	}
}

#undef LOCTEXT_NAMESPACE
