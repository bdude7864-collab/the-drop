// THE DROP - turning emergency beacons. See TDEmergencyLights.h.
#include "World/TDEmergencyLights.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/LightComponent.h"
#include "Components/LocalLightComponent.h"
#include "Components/MeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"

ATDEmergencyLights::ATDEmergencyLights()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	LensSlots = {
		TEXT("M_Fire_LensRed"),
		TEXT("M_Fire_LensBlue"),
		TEXT("M_Fire_LensWhite"),
		TEXT("M_Fire_LensAmber"),
	};
}

void ATDEmergencyLights::BeginPlay()
{
	Super::BeginPlay();
	LevelAddedHandle = FWorldDelegates::LevelAddedToWorld.AddUObject(this, &ATDEmergencyLights::HandleLevelAdded);
	RefreshActors();
}

void ATDEmergencyLights::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	FWorldDelegates::LevelAddedToWorld.Remove(LevelAddedHandle);
	LevelAddedHandle.Reset();
	Super::EndPlay(EndPlayReason);
}

void ATDEmergencyLights::HandleLevelAdded(ULevel* InLevel, UWorld* InWorld)
{
	if (InWorld == GetWorld() && HasActorBegunPlay())
	{
		RefreshActors();
	}
}

void ATDEmergencyLights::SetSteady(bool bInSteady)
{
	bSteady = bInSteady;
	bAppliedSteady = false;
}

void ATDEmergencyLights::RefreshActors()
{
	UWorld* World = GetWorld();
	if (World == nullptr)
	{
		return;
	}
	Beacons.Reset();
	int32 TotalLights = 0;
	int32 TotalLenses = 0;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* A = *It;
		if (!IsValid(A) || !A->ActorHasTag(TEXT("TD_Emergency")))
		{
			continue;
		}
		FBeaconActor Entry;
		Entry.Actor = A;
		const uint32 Hash = GetTypeHash(A->GetName());
		Entry.StartAngleDeg = static_cast<float>(Hash & 0xFFFFu) / 65535.f * 360.f;
		const float SignedUnit = static_cast<float>((Hash >> 16) & 0xFFFFu) / 32767.5f - 1.f;
		Entry.SpeedScale = 1.f + SignedUnit * 0.06f;

		TInlineComponentArray<ULightComponent*> FoundLights(A);
		for (ULightComponent* L : FoundLights)
		{
			if (L != nullptr)
			{
				L->SetMobility(EComponentMobility::Movable);
				FBeaconLight BL;
				BL.Light = L;
				BL.InitialWorldRot = L->GetComponentRotation();
				Entry.Lights.Add(BL);
				++TotalLights;
			}
		}

		TInlineComponentArray<UMeshComponent*> Meshes(A);
		for (UMeshComponent* M : Meshes)
		{
			if (M == nullptr)
			{
				continue;
			}
			for (const FName& SlotName : LensSlots)
			{
				const int32 Idx = M->GetMaterialIndex(SlotName);
				if (Idx != INDEX_NONE)
				{
					if (UMaterialInstanceDynamic* Mid = M->CreateDynamicMaterialInstance(Idx))
					{
						Entry.Lenses.Add(Mid);
						++TotalLenses;
					}
				}
			}
		}

		if (Entry.Lights.Num() > 0 || Entry.Lenses.Num() > 0)
		{
			Beacons.Add(MoveTemp(Entry));
		}
	}
	bAppliedSteady = false;
	UE_LOG(LogTemp, Display, TEXT("[TD beacons] %d emergency actor(s), %d turning light(s), %d lens(es)"), Beacons.Num(), TotalLights, TotalLenses);
}

/** Turning a lamp costs the render thread a fifteenth of a millisecond, and a street full of engines has eighteen: only those whose light he sees, and the far ones not in every frame. */
bool ATDEmergencyLights::IsWorthTurning(const ULightComponent& L, const FVector& Eye, const FVector& Ahead, uint32 Frame)
{
	const FVector To = L.GetComponentLocation() - Eye;
	const double Cm = To.Size();
	const ULocalLightComponent* Local = Cast<ULocalLightComponent>(&L);
	const double Reach = Local != nullptr ? Local->AttenuationRadius : 2000.0;
	if (Cm > Reach)
	{
		constexpr double HalfViewDeg = 62.0;      // to the corner of a wide picture
		const double Off = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(To / Cm, Ahead), -1.0, 1.0)));
		if (Off - FMath::RadiansToDegrees(FMath::Asin(Reach / Cm)) > HalfViewDeg) { return false; }
	}
	return Frame % (Cm > 6000.0 ? 3u : Cm > 2200.0 ? 2u : 1u) == 0;
}

void ATDEmergencyLights::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UWorld* World = GetWorld();
	if (World == nullptr || Beacons.Num() == 0)
	{
		return;
	}

	if (bSteady)
	{
		if (!bAppliedSteady)
		{
			bAppliedSteady = true;
			for (FBeaconActor& B : Beacons)
			{
				for (FBeaconLight& BL : B.Lights)
				{
					if (ULightComponent* L = BL.Light.Get())
					{
						L->SetWorldRotation(BL.InitialWorldRot);
					}
				}
				for (UMaterialInstanceDynamic* Mid : B.Lenses)
				{
					if (IsValid(Mid))
					{
						Mid->SetScalarParameterValue(TEXT("Glow"), GlowPeak);
					}
				}
			}
		}
		return;
	}
	bAppliedSteady = false;

	const APlayerController* PC = World->GetFirstPlayerController();
	FVector EyeAt = FVector::ZeroVector;
	FRotator EyeLook = FRotator::ZeroRotator;
	if (PC != nullptr) { PC->GetPlayerViewPoint(EyeAt, EyeLook); }
	const FVector Ahead = EyeLook.Vector();
	const FVector CamLoc = (PC != nullptr && PC->PlayerCameraManager != nullptr)
		? PC->PlayerCameraManager->GetCameraLocation()
		: (PC != nullptr && PC->GetPawn() != nullptr ? PC->GetPawn()->GetPawnViewLocation() : GetActorLocation());

	// Cap below 175 rpm (< 3 rev/s even with +6 % per-actor variation: 169 * 1.06 = 179.1 rpm = 2.985 Hz).
	const float SafeRpm = FMath::Clamp(Rpm, 0.f, 169.f);
	const float TimeSec = World->GetTimeSeconds();
	++Turn;
	int32 Nth = 0;

	for (FBeaconActor& B : Beacons)
	{
		AActor* OwnerActor = B.Actor.Get();
		if (OwnerActor == nullptr)
		{
			continue;
		}
		const float TurnDeg = B.StartAngleDeg + TimeSec * SafeRpm * B.SpeedScale * 6.f;   // 360 deg / 60 s = 6 deg/s per rpm
		float BestCos = -1.f;

		for (FBeaconLight& BL : B.Lights)
		{
			if (ULightComponent* L = BL.Light.Get())
			{
				const FRotator NewRot(BL.InitialWorldRot.Pitch, BL.InitialWorldRot.Yaw + TurnDeg, BL.InitialWorldRot.Roll);
				if (IsWorthTurning(*L, CamLoc, Ahead, Turn + Nth++)) { L->SetWorldRotation(NewRot); }
				const FVector ToCam = (CamLoc - L->GetComponentLocation()).GetSafeNormal();
				BestCos = FMath::Max(BestCos, static_cast<float>(FVector::DotProduct(NewRot.Vector(), ToCam)));
			}
		}

		if (B.Lights.Num() == 0)
		{
			const FVector Dir = FRotator(0.f, OwnerActor->GetActorRotation().Yaw + TurnDeg, 0.f).Vector();
			const FVector ToCam = (CamLoc - OwnerActor->GetActorLocation()).GetSafeNormal();
			BestCos = static_cast<float>(FVector::DotProduct(Dir, ToCam));
		}

		const float Facing = FMath::Pow(FMath::Max(0.f, BestCos), 6.f);
		const float Glow = GlowIdle + (GlowPeak - GlowIdle) * Facing;
		for (UMaterialInstanceDynamic* Mid : B.Lenses)
		{
			if (IsValid(Mid))
			{
				Mid->SetScalarParameterValue(TEXT("Glow"), Glow);
			}
		}
	}
}
