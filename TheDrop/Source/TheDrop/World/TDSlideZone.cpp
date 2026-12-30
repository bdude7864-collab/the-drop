// THE DROP - a slope of loose debris that can go. See TDSlideZone.h.
#include "World/TDSlideZone.h"

#include "Cast/TDFearSubsystem.h"
#include "Components/BoxComponent.h"
#include "Components/LocalFogVolumeComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Rope/TDRopeRay.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

namespace
{
	constexpr int32 MaxStones = 90;
	constexpr float StoneLife = 12.f;      // seconds a loose stone stays before it's tidied away
}

ATDSlideZone::ATDSlideZone()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.05f;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetBoxExtent(TriggerHalfExtent);
	Box->ShapeColor = FColor(200, 160, 90);
	RootComponent = Box;
}

void ATDSlideZone::BeginPlay()
{
	Super::BeginPlay();
	Box->SetBoxExtent(TriggerHalfExtent);
	// found by name at Play, so re-importing them never fights a rooted asset
	TrickleSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/L2/S_TD_L2_Trickle.S_TD_L2_Trickle"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	SlideSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Ambience/S_TD_Rockfall_03.S_TD_Rockfall_03"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	// broken limestone and concrete (blender/td_l2_stones.py), 1 m across, each with its own hull; the cube stands in without them
	for (int32 I = 1; I <= 8; ++I)
	{
		const FString Name = FString::Printf(TEXT("SM_L2_Stone_%02d"), I);
		if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Environment/L2/%s.%s"), *Name, *Name), nullptr, LOAD_Quiet | LOAD_NoWarn))
		{
			StoneMeshes.Add(M);
		}
	}
	StoneMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	StoneMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Environment/L2/Materials/M_L2_Debris.M_L2_Debris"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	Attenuation = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& S = Attenuation->Attenuation;
	S.bAttenuate = true;
	S.bSpatialize = true;
	S.AttenuationShape = EAttenuationShape::Sphere;
	S.AttenuationShapeExtents = FVector(300.0, 0.0, 0.0);
	S.FalloffDistance = 3500.f;
	S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	UE_LOG(LogTemp, Display, TEXT("[TD slide] %s on the slope at %s (box %s), falls toward %s; sounds %s/%s, stones %s"), *GetName(),
		*GetActorLocation().ToCompactString(), *TriggerHalfExtent.ToCompactString(), *Downhill().ToCompactString(),
		TrickleSound != nullptr ? TEXT("trickle") : TEXT("NO trickle"), SlideSound != nullptr ? TEXT("slide") : TEXT("NO slide"),
		StoneMeshes.Num() > 0 ? *FString::Printf(TEXT("%d broken"), StoneMeshes.Num()) : StoneMesh != nullptr ? TEXT("cubes") : TEXT("MISSING"));
}

FVector ATDSlideZone::PlayerLocal() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC != nullptr ? PC->GetPawn() : nullptr;
	return Pawn != nullptr ? GetActorTransform().InverseTransformPositionNoScale(Pawn->GetActorLocation()) : FVector(1e9);
}

bool ATDSlideZone::PlayerOn() const
{
	const FVector L = PlayerLocal();
	if (FMath::Abs(L.X) > TriggerHalfExtent.X || FMath::Abs(L.Y) > TriggerHalfExtent.Y || FMath::Abs(L.Z) > TriggerHalfExtent.Z)
	{
		return false;
	}
	// feet on the slope: not hanging on a rope over it
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const ACharacter* C = PC != nullptr ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
	return C != nullptr && C->GetCharacterMovement() != nullptr && C->GetCharacterMovement()->IsMovingOnGround();
}

FVector ATDSlideZone::Downhill() const
{
	FVector F = GetActorForwardVector();
	F.Z = 0.f;
	return F.GetSafeNormal();
}

void ATDSlideZone::Enter(EStage Next, float Length, const TCHAR* Why)
{
	Stage = Next;
	StageTime = 0.f;
	StageLength = Length;
	if (Why != nullptr)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD slide] %s: %s"), *GetName(), Why);
	}
}

void ATDSlideZone::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	StageTime += DeltaSeconds;
	// stones that have come to rest go after a while
	const float Now = GetWorld()->GetTimeSeconds();
	for (int32 I = Stones.Num() - 1; I >= 0; --I)
	{
		if (Now - StoneBorn[I] > StoneLife || Stones[I] == nullptr)
		{
			if (Stones[I] != nullptr)
			{
				Stones[I]->DestroyComponent();
			}
			Stones.RemoveAt(I);
			StoneBorn.RemoveAt(I);
		}
	}
	TickPuffs(DeltaSeconds);
	const bool bOn = PlayerOn();
	switch (Stage)
	{
	case EStage::Quiet:
		if (bOn)
		{
			Enter(EStage::Primed, FMath::FRandRange(WarnAfter.X, FMath::Max(WarnAfter.X, WarnAfter.Y)), TEXT("you're on the slope"));
		}
		break;
	case EStage::Primed:
		if (!bOn)
		{
			Enter(EStage::Quiet, 0.f, nullptr);
		}
		else if (StageTime >= StageLength)
		{
			Trickle();
		}
		break;
	case EStage::Trickling:
		NextGrit -= DeltaSeconds;
		if (NextGrit <= 0.f)
		{
			Spill(FMath::RandRange(1, 3), 3.f, 7.f, FMath::FRandRange(150.f, 260.f), true);
			NextGrit = FMath::FRandRange(0.15f, 0.32f);
		}
		if (StageTime >= StageLength)
		{
			if (bOn)
			{
				Slide();
			}
			else
			{
				Enter(EStage::Quiet, 0.f, TEXT("you stepped off while it ran; it holds"));
			}
		}
		break;
	case EStage::Settled:
		if (StageTime >= StageLength)
		{
			Enter(EStage::Quiet, 0.f, TEXT("settled; it could go again"));
		}
		break;
	}
}

void ATDSlideZone::Trickle()
{
	const FVector L = PlayerLocal();
	const bool bNear = FMath::Abs(L.X) < TriggerHalfExtent.X * 2.f && FMath::Abs(L.Y) < TriggerHalfExtent.Y * 2.f;
	// the sound comes from up the slope from you, where the grit starts
	const FVector Local = bNear ? FVector(FMath::Max(L.X - 350.f, -TriggerHalfExtent.X), L.Y, L.Z + 60.f) : FVector(-TriggerHalfExtent.X * 0.8f, 0.f, 0.f);
	const FVector Where = GetActorTransform().TransformPositionNoScale(Local);
	if (TrickleSound != nullptr)
	{
		UGameplayStatics::PlaySoundAtLocation(this, TrickleSound, Where, FRotator::ZeroRotator, 0.9f, FMath::FRandRange(0.92f, 1.08f), 0.f, Attenuation);
	}
	NextGrit = 0.f;
	Puff(Where - FVector(0, 0, 40.f), FVector(1.6f, 1.4f, 0.7f), 0.12f, SlideAfterWarn + 2.f, 40.f);   // a wisp of it off the grit
	Enter(EStage::Trickling, SlideAfterWarn, TEXT("grit running down past you: it's going to go"));
}

void ATDSlideZone::Slide()
{
	const FVector Top = GetActorTransform().TransformPositionNoScale(FVector(-TriggerHalfExtent.X * 0.7f, 0.f, 0.f));
	if (SlideSound != nullptr)
	{
		UGameplayStatics::PlaySoundAtLocation(this, SlideSound, Top, FRotator::ZeroRotator, 1.f, FMath::FRandRange(0.85f, 1.f), 0.f, Attenuation);
	}
	UTDFearSubsystem::ReportScare(this, Top, 0.9f, 2200.f);
	Spill(30, 10.f, 40.f, FMath::FRandRange(380.f, 650.f), false);
	// the cloud it throws up: billows over the whole slope, rolls on down it, and takes a while to settle
	Puff(GetActorLocation() + Downhill() * TriggerHalfExtent.X * 0.2f, FVector(TriggerHalfExtent.X / 100.f, TriggerHalfExtent.Y / 100.f * 0.8f, 2.2f),
		0.9f, 11.f, 70.f);
	Spill(14, 4.f, 10.f, 420.f, true);
	bool bCarried = false;
	if (PlayerOn())
	{
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		if (ACharacter* C = PC != nullptr ? Cast<ACharacter>(PC->GetPawn()) : nullptr)
		{
			C->LaunchCharacter(Downhill() * CarrySpeed + FVector(0.f, 0.f, 160.f), true, true);
			bCarried = true;
		}
	}
	++Slides;
	Enter(EStage::Settled, SettleSeconds, nullptr);
	UE_LOG(LogTemp, Display, TEXT("[TD slide] %s: the slope went (%d), %s; %d stones loose"), *GetName(), Slides,
		bCarried ? TEXT("you were carried down it") : TEXT("you weren't on it"), Stones.Num());
}

void ATDSlideZone::Spill(int32 Count, float MinCm, float MaxCm, float Speed, bool bAbovePlayer)
{
	if (StoneMesh == nullptr && StoneMeshes.Num() == 0)
	{
		return;
	}
	const FTransform T = GetActorTransform();
	const FVector L = PlayerLocal();
	const bool bNear = bAbovePlayer && FMath::Abs(L.Y) < TriggerHalfExtent.Y * 1.5f && FMath::Abs(L.X) < TriggerHalfExtent.X * 1.5f;
	const FVector Down = Downhill();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDSlideStone), false, this);
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		Q.AddIgnoredActor(PC->GetPawn());
	}
	for (int32 K = 0; K < Count; ++K)
	{
		while (Stones.Num() >= MaxStones)
		{
			if (Stones[0] != nullptr)
			{
				Stones[0]->DestroyComponent();
			}
			Stones.RemoveAt(0);
			StoneBorn.RemoveAt(0);
		}
		const FVector Local = bNear
			? FVector(FMath::Max(L.X - FMath::FRandRange(180.f, 320.f), -TriggerHalfExtent.X), L.Y + FMath::FRandRange(-140.f, 140.f), L.Z)
			: FVector(-TriggerHalfExtent.X * FMath::FRandRange(0.75f, 0.98f), FMath::FRandRange(-0.85f, 0.85f) * TriggerHalfExtent.Y, 0.f);
		FVector At = T.TransformPositionNoScale(Local);
		FHitResult Hit;
		if (TDRopeRay::Meets(GetWorld(), Hit, At + FVector(0, 0, 400.f), At - FVector(0, 0, 800.f), Q))
		{
			At = Hit.ImpactPoint;
		}
		const float Size = FMath::FRandRange(MinCm, MaxCm);
		At.Z += Size * 0.6f + 2.f;
		UStaticMeshComponent* S = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		const bool bBroken = StoneMeshes.Num() > 0;
		S->SetStaticMesh(bBroken ? StoneMeshes[FMath::RandRange(0, StoneMeshes.Num() - 1)].Get() : StoneMesh.Get());
		if (StoneMaterial != nullptr)
		{
			S->SetMaterial(0, StoneMaterial);
		}
		S->SetMobility(EComponentMobility::Movable);
		S->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);
		S->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);      // it pours past you; the slide's push is the launch
		S->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		S->SetCastShadow(Size > 6.f);
		S->SetWorldLocationAndRotation(At, FRotator(FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f)));
		// the broken stones have their own shapes and only vary a little; the cube has to be squashed into one
		S->SetWorldScale3D((bBroken ? FVector(FMath::FRandRange(0.85f, 1.15f), FMath::FRandRange(0.85f, 1.15f), FMath::FRandRange(0.8f, 1.1f))
		                            : FVector(FMath::FRandRange(0.7f, 1.3f), FMath::FRandRange(0.7f, 1.3f), FMath::FRandRange(0.45f, 0.9f))) * (Size / 100.f));
		S->RegisterComponent();
		S->SetSimulatePhysics(true);
		S->SetPhysicsLinearVelocity(Down * Speed * FMath::FRandRange(0.7f, 1.2f) + FVector(FMath::FRandRange(-60.f, 60.f), FMath::FRandRange(-60.f, 60.f), -40.f));
		S->SetPhysicsAngularVelocityInDegrees(FVector(FMath::FRandRange(-400.f, 400.f), FMath::FRandRange(-400.f, 400.f), FMath::FRandRange(-200.f, 200.f)));
		Stones.Add(S);
		StoneBorn.Add(GetWorld()->GetTimeSeconds());
	}
}

void ATDSlideZone::Puff(const FVector& At, const FVector& Scale, float Peak, float Life, float Drift)
{
	ULocalFogVolumeComponent* F = NewObject<ULocalFogVolumeComponent>(this, NAME_None, RF_Transient);
	F->SetMobility(EComponentMobility::Movable);
	F->SetWorldLocation(At);
	F->SetWorldScale3D(Scale);
	F->RegisterComponent();
	F->SetFogAlbedo(FLinearColor(0.74f, 0.71f, 0.65f));     // the collapse's limestone dust
	F->SetFogPhaseG(0.45f);                                    // dust throws light forward: it glows in a beam
	F->SetHeightFogFalloff(300.f);
	F->SetRadialFogExtinction(0.f);
	F->SetHeightFogExtinction(0.f);
	Puffs.Add(F);
	PuffLife.Add(FVector4f(0.f, Life, Peak, Drift));
}

void ATDSlideZone::TickPuffs(float DeltaSeconds)
{
	const FVector Down = Downhill();
	for (int32 I = Puffs.Num() - 1; I >= 0; --I)
	{
		ULocalFogVolumeComponent* F = Puffs[I];
		FVector4f& P = PuffLife[I];
		P.X += DeltaSeconds;
		if (F == nullptr || P.X >= P.Y)
		{
			if (F != nullptr)
			{
				F->DestroyComponent();
			}
			Puffs.RemoveAt(I);
			PuffLife.RemoveAt(I);
			continue;
		}
		// up fast, then thinning out as it settles; spreading and rolling on downhill as it goes
		const float Up = FMath::Clamp(P.X / 0.5f, 0.f, 1.f);
		const float Settle = FMath::Clamp(1.f - (P.X - 0.5f) / FMath::Max(P.Y - 0.5f, 0.1f), 0.f, 1.f);
		const float D = P.Z * Up * Settle * Settle;
		F->SetRadialFogExtinction(D);
		F->SetHeightFogExtinction(D * 0.5f);
		F->SetWorldLocation(F->GetComponentLocation() + Down * P.W * DeltaSeconds * Settle);
		F->SetWorldScale3D(F->GetComponentScale() * (1.f + 0.05f * DeltaSeconds));
	}
}
