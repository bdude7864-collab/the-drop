#include "Gear/TDDroppedMagazine.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	constexpr float MagazineLifeSeconds = 240.f;
	constexpr float MagazineMassKg = 0.085f;      // empty, sheet steel
	constexpr int32 MagazineSounds = 3;           // it is heard on the first few bounces only

	// The box round the steel, in the pistol's frame (blender/rope_gear/pistol.py): it leans with the grip.
	FTransform MagazineBox()
	{
		return FTransform(FRotator(-14.f, 0.f, 0.f), FVector(-2.18f, 0.f, -2.5f));
	}
}

ATDDroppedMagazine::ATDDroppedMagazine()
{
	PrimaryActorTick.bCanEverTick = false;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	SetRootComponent(Box);
	Box->SetBoxExtent(FVector(1.7f, 1.1f, 4.7f));
	Box->SetCollisionProfileName(TEXT("PhysicsActor"));
	Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);        // never trips anyone, never hits the hands
	Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);  // a shot does not stop at it
	Box->BodyInstance.bUseCCD = true;
	Box->SetNotifyRigidBodyCollision(true);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Magazine"));
	Body->SetupAttachment(Box);
	Body->SetRelativeTransform(MagazineBox().Inverse());
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetLightingChannels(true, true, false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Steel(TEXT("/Game/TheDrop/Gear/Pistol/SM_TD_Pistol_Mag.SM_TD_Pistol_Mag"));
	if (Steel.Succeeded())
	{
		Body->SetStaticMesh(Steel.Object);
	}
	static ConstructorHelpers::FObjectFinder<USoundBase> Sound(TEXT("/Game/TheDrop/Audio/Pistol/S_TD_Pistol_MagDrop.S_TD_Pistol_MagDrop"));
	Clatter = Sound.Succeeded() ? Sound.Object : nullptr;
	InitialLifeSpan = MagazineLifeSeconds;
}

void ATDDroppedMagazine::Drop(const FTransform& Magazine, const FVector& Velocity)
{
	SetActorTransform(MagazineBox() * FTransform(Magazine.GetRotation(), Magazine.GetLocation()));
	Box->SetSimulatePhysics(true);
	Box->SetMassOverrideInKg(NAME_None, MagazineMassKg, true);
	Box->SetPhysicsLinearVelocity(Velocity);
	Box->SetPhysicsAngularVelocityInDegrees(FVector(FMath::FRandRange(-60.f, 60.f), FMath::FRandRange(-220.f, -90.f), FMath::FRandRange(-60.f, 60.f)));
	Box->OnComponentHit.AddDynamic(this, &ATDDroppedMagazine::Landed);
}

void ATDDroppedMagazine::Landed(UPrimitiveComponent* HitComp, AActor* Other, UPrimitiveComponent* OtherComp, FVector Impulse, const FHitResult& Hit)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (Bounces >= MagazineSounds || Now - LastSound < 0.09f || Impulse.Size() < MagazineMassKg * 60.f)
	{
		return;
	}
	++Bounces;
	LastSound = Now;
	if (Clatter != nullptr)
	{
		UGameplayStatics::PlaySoundAtLocation(this, Clatter, Hit.ImpactPoint, 0.9f / Bounces, 1.f + 0.07f * Bounces);
	}
	if (Bounces == 1)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD pistol] the empty magazine landed at %s"), *Hit.ImpactPoint.ToString());
	}
}
