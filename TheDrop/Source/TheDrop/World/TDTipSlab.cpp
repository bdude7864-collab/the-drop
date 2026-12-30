// THE DROP - a slab that tips. See TDTipSlab.h.
#include "World/TDTipSlab.h"

#include "Cast/TDFearSubsystem.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"
#include "World/TDDustComponent.h"

ATDTipSlab::ATDTipSlab()
{
	PrimaryActorTick.bCanEverTick = true;
	Ridge = CreateDefaultSubobject<USceneComponent>(TEXT("Ridge"));
	Ridge->SetMobility(EComponentMobility::Movable);
	RootComponent = Ridge;
	Slab = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Slab"));
	Slab->SetupAttachment(Ridge);
	Slab->SetMobility(EComponentMobility::Movable);
	Slab->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	Dust = CreateDefaultSubobject<UTDDustComponent>(TEXT("Dust"));
	// the stand-in until SlabMesh is set: a block of the street's paving cut to size
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Slab->SetStaticMesh(Cube.Object);
	}
}

void ATDTipSlab::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Slab->SetRelativeLocation(FVector(SlabSize.X * 0.5f - BackLength, 0.f, SlabSize.Z * 0.5f));
	if (SlabMesh != nullptr)
	{
		Slab->SetStaticMesh(SlabMesh);   // full size, its own materials
		Slab->SetRelativeScale3D(FVector::OneVector);
		Slab->EmptyOverrideMaterials();
		return;
	}
	Slab->SetRelativeScale3D(SlabSize / 100.f);
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/City/Materials/M_City_Paving.M_City_Paving"), nullptr, LOAD_Quiet | LOAD_NoWarn))
	{
		Slab->SetMaterial(0, M);
	}
}

void ATDTipSlab::BeginPlay()
{
	Super::BeginPlay();
	RestPitch = GetActorRotation().Pitch;
	// found by name at Play, so re-importing them never fights a rooted asset
	GrindSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/L2/S_TD_L2_Trickle.S_TD_L2_Trickle"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	DropSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Ambience/S_TD_Rockfall_03.S_TD_Rockfall_03"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	Attenuation = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& S = Attenuation->Attenuation;
	S.bAttenuate = true;
	S.bSpatialize = true;
	S.AttenuationShape = EAttenuationShape::Sphere;
	S.AttenuationShapeExtents = FVector(200.f, 0.f, 0.f);
	S.FalloffDistance = 3000.f;
	S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	UE_LOG(LogTemp, Display, TEXT("[TD tip] %s on its ridge at %s, pitch %.1f, drops %.1f deg; sounds %s/%s"), *GetName(),
		*GetActorLocation().ToCompactString(), RestPitch, TipDegrees, GrindSound != nullptr ? TEXT("grind") : TEXT("NO grind"),
		DropSound != nullptr ? TEXT("drop") : TEXT("NO drop"));
}

bool ATDTipSlab::PlayerOut() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const ACharacter* C = PC != nullptr ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
	if (C == nullptr || C->GetMovementBaseObject() != Slab.Get() || C->GetCapsuleComponent() == nullptr)
	{
		return false;   // not standing on it
	}
	const FVector Feet = C->GetActorLocation() - FVector(0.f, 0.f, C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	return GetActorTransform().InverseTransformPosition(Feet).X > 30.f;   // out past the ridge
}

void ATDTipSlab::SetTilt(float Degrees)
{
	const FRotator R = GetActorRotation();
	SetActorRotation(FRotator(RestPitch - Degrees, R.Yaw, R.Roll));
}

void ATDTipSlab::Tip()
{
	if (Stage == EStage::Tipping || Stage == EStage::Down)
	{
		return;
	}
	Stage = EStage::Tipping;
	StageTime = 0.f;
	UTDFearSubsystem::ReportScare(this, Slab->GetComponentLocation(), 0.9f, 900.f);
	if (Grinding == nullptr && GrindSound != nullptr)
	{
		Grinding = UGameplayStatics::SpawnSoundAttached(GrindSound, Slab, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, 1.f, 0.7f, 0.f, Attenuation);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD tip] %s goes"), *GetName());
}

void ATDTipSlab::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	StageTime += DeltaSeconds;
	switch (Stage)
	{
	case EStage::Still:
		if (PlayerOut())
		{
			Stage = EStage::Grinding;
			StageTime = 0.f;
			if (GrindSound != nullptr)
			{
				Grinding = UGameplayStatics::SpawnSoundAttached(GrindSound, Slab, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, 0.8f, 0.75f, 0.f, Attenuation);
			}
			UE_LOG(LogTemp, Display, TEXT("[TD tip] %s: you're out on the end; it shifts"), *GetName());
		}
		break;
	case EStage::Grinding:
		// it settles a little under you, grit running off its edges
		SetTilt(FMath::Min(StageTime / GrindSeconds, 1.f) * 1.2f + 0.25f * FMath::Sin(StageTime * 31.f));
		if (!PlayerOut())
		{
			Stage = EStage::Still;
			SetTilt(0.f);
			if (Grinding != nullptr)
			{
				Grinding->FadeOut(0.4f, 0.f);
				Grinding = nullptr;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD tip] %s: you stepped back; it holds"), *GetName());
		}
		else if (StageTime >= GrindSeconds)
		{
			Tip();
		}
		break;
	case EStage::Tipping:
	{
		// it falls, gathering speed, until the end meets the rubble
		const float A = FMath::Clamp(StageTime / 0.5f, 0.f, 1.f);
		SetTilt(1.2f + (TipDegrees - 1.2f) * A * A);
		if (A >= 1.f)
		{
			Stage = EStage::Down;
			StageTime = 0.f;
			if (DropSound != nullptr)
			{
				const FVector End = GetActorTransform().TransformPosition(FVector(SlabSize.X - BackLength, 0.f, 0.f));
				UGameplayStatics::PlaySoundAtLocation(this, DropSound, End, 0.8f, 1.15f, 0.f, Attenuation);
			}
			if (Grinding != nullptr)
			{
				Grinding->FadeOut(1.2f, 0.f);
				Grinding = nullptr;
			}
			// the collapse's limestone dust, knocked up off the rubble where the end lands
			const double Half = 0.6 * SlabSize.Y / 100.0;
			Dust->Puff(GetActorTransform().TransformPosition(FVector(SlabSize.X - BackLength - 40.f, 0.f, 30.f)), FVector(Half, Half, 0.8), 0.7f, 6.f, GetActorForwardVector().GetSafeNormal2D() * 45.0);
			UE_LOG(LogTemp, Display, TEXT("[TD tip] %s: down, %.1f deg"), *GetName(), TipDegrees);
		}
		break;
	}
	case EStage::Down:
	{
		// a small rebound off the rubble, then still for good
		SetTilt(StageTime < 0.35f ? TipDegrees - 1.0f * FMath::Sin(StageTime / 0.35f * PI) * (1.f - StageTime / 0.35f) : TipDegrees);
		if (StageTime >= 0.35f)
		{
			SetActorTickEnabled(false);
		}
		break;
	}
	}
}
