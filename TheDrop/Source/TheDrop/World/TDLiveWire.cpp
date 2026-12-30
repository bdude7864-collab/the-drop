// THE DROP - torn live cables hanging from a ceiling. See TDLiveWire.h.
#include "World/TDLiveWire.h"

#include "Body/TDInjuryComponent.h"
#include "Cast/TDFearSubsystem.h"
#include "CollisionQueryParams.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Gear/TDHeadLampComponent.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Rope/TDRiggingComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeVisual.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "World/TDFlammableZone.h"

#define LOCTEXT_NAMESPACE "TDLiveWire"

namespace
{
	bool bWarnedNoArcSound = false;
	constexpr float ArcDurationS = 0.06f;     // 60 ms blue-white arc
	constexpr float GasFlashDurationS = 0.4f; // 0.4 s soft orange room flash
	constexpr double ShockCooldownS = 4.0;
	constexpr double GasFlashCooldownS = 60.0;
	constexpr float ShoveCm = 120.f;          // 1.2 m along SafeDir
}

ATDLiveWire::ATDLiveWire()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	ArcLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("ArcLight"));
	ArcLight->SetupAttachment(Root);
	ArcLight->SetMobility(EComponentMobility::Movable);
	ArcLight->SetIntensityUnits(ELightUnits::Candelas);
	ArcLight->SetIntensity(0.f);
	ArcLight->SetLightColor(FLinearColor(0.68f, 0.84f, 1.0f));
	ArcLight->SetAttenuationRadius(650.f);
	ArcLight->SetSourceRadius(2.5f);
	ArcLight->SetCastShadows(false);
	ArcLight->SetVisibility(false);

	FlashLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("FlashLight"));
	FlashLight->SetupAttachment(Root);
	FlashLight->SetMobility(EComponentMobility::Movable);
	FlashLight->SetIntensityUnits(ELightUnits::Candelas);
	FlashLight->SetIntensity(0.f);
	FlashLight->SetLightColor(FLinearColor(1.0f, 0.46f, 0.14f));
	FlashLight->SetAttenuationRadius(1400.f);
	FlashLight->SetSourceRadius(35.f);
	FlashLight->SetCastShadows(false);
	FlashLight->SetVisibility(false);
}

void ATDLiveWire::BeginPlay()
{
	Super::BeginPlay();
	for (int32 I = 1; I <= 3; ++I)
	{
		const FString Path = FString::Printf(TEXT("/Game/TheDrop/Audio/Court/S_TD_Arc_%02d.S_TD_Arc_%02d"), I, I);
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_NoWarn))
		{
			ArcSounds.Add(S);
		}
	}
	if (ArcSounds.Num() == 0 && !bWarnedNoArcSound)
	{
		bWarnedNoArcSound = true;
		UE_LOG(LogTemp, Warning, TEXT("[TD wire] missing /Game/TheDrop/Audio/Court/S_TD_Arc_01..03: running silently"));
	}
	ThumpSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Court/S_TD_Wood_Bang.S_TD_Wood_Bang"), nullptr, LOAD_NoWarn);

	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* GlowBase = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Environment/Edge/Materials/M_Edge_Amber.M_Edge_Amber"), nullptr, LOAD_NoWarn);
	if (Sphere != nullptr)
	{
		auto MakeParticles = [&](FName Name, const FLinearColor& Tint, float Glow) -> UInstancedStaticMeshComponent*
		{
			UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this, Name);
			C->SetupAttachment(Root);
			C->SetUsingAbsoluteLocation(true);
			C->SetUsingAbsoluteRotation(true);
			C->SetUsingAbsoluteScale(true);
			C->SetMobility(EComponentMobility::Movable);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCastShadow(false);
			C->SetCanEverAffectNavigation(false);
			C->SetStaticMesh(Sphere);
			if (GlowBase != nullptr)
			{
				if (UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(GlowBase, this))
				{
					Mid->SetScalarParameterValue(TEXT("Glow"), Glow);
					C->SetMaterial(0, Mid);
				}
			}
			else
			{
				(void)Tint;
			}
			C->RegisterComponent();
			C->SetWorldTransform(FTransform::Identity);
			return C;
		};
		SparksMesh = MakeParticles(TEXT("Sparks"), FLinearColor(1.f, 0.7f, 0.25f), 45.f);
		DustMesh = MakeParticles(TEXT("CeilingDust"), FLinearColor(0.6f, 0.58f, 0.55f), 0.1f);
	}

	// Stand-in hanging cable tails when no level mesh is attached to this actor.
	TInlineComponentArray<UStaticMeshComponent*> ExistingMeshes(this);
	if (ExistingMeshes.Num() == 0)
	{
		CableStandIn = TDRopeVisual::Make(this, TEXT("CableTails"));
		if (CableStandIn != nullptr)
		{
			const FVector Top = GetActorLocation() + FVector(0.0, 0.0, 75.0);
			TArray<FTransform> Segs;
			for (int32 K = 0; K < 3; ++K)
			{
				const double Ang = K * 2.1;
				TArray<FVector> Strand;
				for (int32 S = 0; S <= 6; ++S)
				{
					const double T = S / 6.0;
					Strand.Add(Top + FVector(FMath::Cos(Ang) * 5.0 * T, FMath::Sin(Ang) * 5.0 * T, -75.0 * T));
				}
				TDRopeVisual::AddRope(Strand, 1.3, Segs);
			}
			TDRopeVisual::Show(CableStandIn, Segs);
		}
	}

	NextPopIn = FMath::FRandRange(FMath::Min(PopMin, PopMax) * 0.5f, FMath::Max(PopMin, PopMax));
}

void ATDLiveWire::SetLive(bool bInLive)
{
	bLive = bInLive;
	if (!bLive)
	{
		SecondArcIn = -1.f;
		ArcLightLeft = 0.f;
		if (ArcLight != nullptr)
		{
			ArcLight->SetIntensity(0.f);
			ArcLight->SetVisibility(false);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD wire] %s is dead and safe"), *GetName());
	}
}

bool ATDLiveWire::AllowFlashNow(double Now)
{
	FlashTimes.RemoveAll([Now](double T) { return Now - T >= 1.0; });
	if (FlashTimes.Num() >= 3)
	{
		return false;   // photosensitive safety: never more than 3 flashes in any second
	}
	FlashTimes.Add(Now);
	return true;
}

ATDFlammableZone* ATDLiveWire::FindZone() const
{
	if (GetWorld() == nullptr)
	{
		return nullptr;
	}
	ATDFlammableZone* Best = nullptr;
	float BestLel = 0.f;
	for (TActorIterator<ATDFlammableZone> It(GetWorld()); It; ++It)
	{
		if (!ZoneId.IsNone() && It->ZoneId == ZoneId)
		{
			return *It;
		}
		const float L = It->LelAt(GetActorLocation());
		if (L > BestLel)
		{
			BestLel = L;
			Best = *It;
		}
	}
	return Best;
}

void ATDLiveWire::FireArc()
{
	if (!bLive || GetWorld() == nullptr)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (AllowFlashNow(Now) && ArcLight != nullptr)
	{
		ArcLightLeft = ArcDurationS;
		ArcLight->SetIntensity(3000.f);
		ArcLight->SetVisibility(true);
	}
	if (ArcSounds.Num() > 0 && GetWorld()->IsGameWorld())
	{
		USoundBase* S = ArcSounds[FMath::RandRange(0, ArcSounds.Num() - 1)];
		UGameplayStatics::PlaySoundAtLocation(this, S, GetActorLocation(), 0.85f, FMath::FRandRange(0.95f, 1.06f));
	}
	UTDFearSubsystem::ReportScare(this, GetActorLocation(), 0.4f, 500.f);
	const int32 Count = FMath::RandRange(6, 14);
	const FVector Origin = GetActorLocation();
	for (int32 I = 0; I < Count; ++I)
	{
		FParticle P;
		P.Pos = Origin + FVector(FMath::FRandRange(-3.f, 3.f), FMath::FRandRange(-3.f, 3.f), FMath::FRandRange(-2.f, 2.f));
		P.Vel = FVector(FMath::FRandRange(-130.f, 130.f), FMath::FRandRange(-130.f, 130.f), FMath::FRandRange(-40.f, 95.f));
		P.MaxLife = FMath::FRandRange(0.38f, 0.72f);
		P.Life = P.MaxLife;
		P.SizeCm = FMath::FRandRange(0.9f, 1.6f);
		Sparks.Add(P);
	}
}

void ATDLiveWire::TriggerPop()
{
	if (!bLive || GetWorld() == nullptr)
	{
		return;
	}
	FireArc();
	if (FMath::FRand() < 0.55f)
	{
		SecondArcIn = FMath::FRandRange(0.09f, 0.18f);
	}
	ATDFlammableZone* Zone = FindZone();
	const float Lel = Zone != nullptr ? Zone->GetLel() : ATDFlammableZone::LelAtWorld(GetWorld(), GetActorLocation());
	const double Now = GetWorld()->GetTimeSeconds();
	if (Lel >= 100.f && Now - LastGasFlashAt >= GasFlashCooldownS)
	{
		TriggerGasFlash(Zone);
	}
}

void ATDLiveWire::TriggerGasFlash(ATDFlammableZone* Zone)
{
	if (GetWorld() == nullptr)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	LastGasFlashAt = Now;
	if (AllowFlashNow(Now) && FlashLight != nullptr)
	{
		FlashLightLeft = GasFlashDurationS;
		FlashLight->SetIntensity(4800.f);
		FlashLight->SetVisibility(true);
	}
	if (ThumpSound != nullptr && GetWorld()->IsGameWorld())
	{
		UGameplayStatics::PlaySoundAtLocation(this, ThumpSound, GetActorLocation(), 1.1f, 0.52f);
	}
	UTDFearSubsystem::ReportScare(this, GetActorLocation(), 0.95f, 1600.f);
	const FVector Origin = GetActorLocation();
	for (int32 I = 0; I < 20; ++I)
	{
		FParticle D;
		D.Pos = Origin + FVector(FMath::FRandRange(-180.f, 180.f), FMath::FRandRange(-180.f, 180.f), FMath::FRandRange(20.f, 75.f));
		D.Vel = FVector(FMath::FRandRange(-25.f, 25.f), FMath::FRandRange(-25.f, 25.f), FMath::FRandRange(-65.f, -20.f));
		D.MaxLife = FMath::FRandRange(1.2f, 2.2f);
		D.Life = D.MaxLife;
		D.SizeCm = FMath::FRandRange(1.4f, 2.8f);
		D.bBounced = true;
		Dust.Add(D);
	}
	if (Zone != nullptr)
	{
		Zone->SetLel(30.f);
	}
	if (ATDCharacter* Who = Cast<ATDCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0)))
	{
		if (FVector::Dist(Who->GetActorLocation(), Origin) < 900.f)
		{
			if (Who->HeadLamp != nullptr)
			{
				Who->HeadLamp->Flicker(0.65f);
			}
			if (Who->Injury != nullptr)
			{
				Who->Injury->Shocked(100.f);
			}
			if (Who->Interaction != nullptr)
			{
				Who->Interaction->ShowToast(LOCTEXT("GasFlash", "Gas flash! Shut that cock before it builds up again."), 4.f);
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD wire] gas ignited at >= 100 %% LEL: flashed and dropped to 30 %%"));
}

bool ATDLiveWire::TryShock(ATDCharacter* Who)
{
	if (!bLive || Who == nullptr || GetWorld() == nullptr)
	{
		return false;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now - LastShockAt < ShockCooldownS)
	{
		return false;
	}
	LastShockAt = Now;
	TriggerPop();

	// Both hands off whatever they are doing.
	if (Who->Interaction != nullptr)
	{
		Who->Interaction->StopHold(true);
		Who->Interaction->ShowToast(LOCTEXT("Shocked", "Live mains cable! Kill the fuse board first."), 3.5f);
	}
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn())
	{
		Who->Rope->SetFeed(0.f);
	}

	// Always shoved 1.2 m along SafeDir (into the room, never toward the torn edge).
	FVector Dir = SafeDir.GetSafeNormal2D();
	if (Dir.IsNearlyZero())
	{
		Dir = (Who->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		if (Dir.IsNearlyZero())
		{
			Dir = FVector(0.f, 1.f, 0.f);
		}
	}
	if (Who->Rope == nullptr || !Who->Rope->IsClippedIn())
	{
		if (UCharacterMovementComponent* Move = Who->GetCharacterMovement())
		{
			Move->StopMovementImmediately();
		}
		Who->SetActorLocation(Who->GetActorLocation() + Dir * ShoveCm, true);
	}
	else
	{
		Who->Rope->SetExternalForce(Dir * 180.f);
	}

	if (Who->Injury != nullptr)
	{
		Who->Injury->Shocked(230.f);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD wire] shocked player: shoved %.0f cm along %s"), ShoveCm, *Dir.ToCompactString());
	return true;
}

void ATDLiveWire::TickParticles(float DeltaSeconds, TArray<FParticle>& List, UInstancedStaticMeshComponent* Mesh, double FloorZ)
{
	TArray<FTransform> Pieces;
	Pieces.Reserve(List.Num());
	for (int32 I = List.Num() - 1; I >= 0; --I)
	{
		FParticle& P = List[I];
		P.Life -= DeltaSeconds;
		if (P.Life <= 0.f)
		{
			List.RemoveAtSwap(I);
			continue;
		}
		P.Vel.Z -= (Mesh == SparksMesh ? 880.f : 60.f) * DeltaSeconds;
		P.Pos += P.Vel * DeltaSeconds;
		if (P.Pos.Z <= FloorZ)
		{
			if (!P.bBounced)
			{
				P.Pos.Z = FloorZ + 0.5;
				P.Vel.Z = FMath::Abs(P.Vel.Z) * 0.35f;
				P.Vel.X *= 0.5f;
				P.Vel.Y *= 0.5f;
				P.bBounced = true;
			}
			else
			{
				List.RemoveAtSwap(I);
				continue;
			}
		}
		const double S = (P.SizeCm / 100.0) * FMath::Clamp(P.Life / FMath::Max(0.05f, P.MaxLife), 0.25f, 1.f);
		Pieces.Add(FTransform(FQuat::Identity, P.Pos, FVector(S, S, S)));
	}
	TDRopeVisual::Show(Mesh, Pieces);
}

void ATDLiveWire::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UWorld* World = GetWorld();
	if (World == nullptr)
	{
		return;
	}

	if (ArcLightLeft > 0.f)
	{
		ArcLightLeft -= DeltaSeconds;
		if (ArcLightLeft <= 0.f && ArcLight != nullptr)
		{
			ArcLight->SetIntensity(0.f);
			ArcLight->SetVisibility(false);
		}
	}
	if (FlashLightLeft > 0.f)
	{
		FlashLightLeft -= DeltaSeconds;
		if (FlashLight != nullptr)
		{
			const float A = FMath::Clamp(FlashLightLeft / GasFlashDurationS, 0.f, 1.f);
			FlashLight->SetIntensity(4800.f * A);
			if (FlashLightLeft <= 0.f)
			{
				FlashLight->SetVisibility(false);
			}
		}
	}

	if (bLive)
	{
		if (SecondArcIn > 0.f)
		{
			SecondArcIn -= DeltaSeconds;
			if (SecondArcIn <= 0.f)
			{
				SecondArcIn = -1.f;
				FireArc();
			}
		}
		NextPopIn -= DeltaSeconds;
		if (NextPopIn <= 0.f)
		{
			NextPopIn = FMath::FRandRange(FMath::Min(PopMin, PopMax), FMath::Max(PopMin, PopMax));
			TriggerPop();
		}

		if (ATDCharacter* Who = Cast<ATDCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0)))
		{
			const UCapsuleComponent* Cap = Who->GetCapsuleComponent();
			const float Half = Cap != nullptr ? Cap->GetScaledCapsuleHalfHeight() : 88.f;
			const float Rad = Cap != nullptr ? Cap->GetScaledCapsuleRadius() : 34.f;
			const FVector Center = Who->GetActorLocation();
			const FVector Closest = FMath::ClosestPointOnSegment(GetActorLocation(), Center - FVector(0.f, 0.f, Half), Center + FVector(0.f, 0.f, Half));
			if (FVector::Dist(GetActorLocation(), Closest) <= Reach + Rad)
			{
				TryShock(Who);
			}
		}
	}

	double FloorZ = GetActorLocation().Z - 140.0;
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDWireFloor), false, this);
	if (World->LineTraceSingleByChannel(Hit, GetActorLocation(), GetActorLocation() - FVector(0.0, 0.0, 320.0), ECC_Visibility, Q))
	{
		FloorZ = Hit.ImpactPoint.Z;
	}
	if (Sparks.Num() > 0 || (SparksMesh != nullptr && SparksMesh->GetInstanceCount() > 0))
	{
		TickParticles(DeltaSeconds, Sparks, SparksMesh, FloorZ);
	}
	if (Dust.Num() > 0 || (DustMesh != nullptr && DustMesh->GetInstanceCount() > 0))
	{
		TickParticles(DeltaSeconds, Dust, DustMesh, FloorZ);
	}
}

#undef LOCTEXT_NAMESPACE
