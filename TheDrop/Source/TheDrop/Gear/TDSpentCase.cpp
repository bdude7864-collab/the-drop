#include "Gear/TDSpentCase.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	constexpr float CaseLifeSeconds = 30.f;
	constexpr float CaseMassKg = 0.004f;          // a fired 9 mm case weighs about 4 g
	constexpr int32 CaseTinks = 3;                // it rings on the first few bounces only
}

ATDSpentCase::ATDSpentCase()
{
	PrimaryActorTick.bCanEverTick = false;
	Hull = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Hull"));
	SetRootComponent(Hull);
	Hull->SetCapsuleSize(0.5f, 0.96f);
	Hull->SetCollisionProfileName(TEXT("PhysicsActor"));
	Hull->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);         // never trips anyone, never hits the hands
	Hull->BodyInstance.bUseCCD = true;                                 // small and fast: it would go through the floor
	Hull->SetNotifyRigidBodyCollision(true);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Case"));
	Body->SetupAttachment(Hull);
	Body->SetRelativeRotation(FRotator(90.f, 0.f, 0.f));               // the brass lies along X, the capsule along Z
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Brass(TEXT("/Game/TheDrop/Gear/Pistol/SM_TD_Pistol_Case.SM_TD_Pistol_Case"));
	if (Brass.Succeeded())
	{
		Body->SetStaticMesh(Brass.Object);
	}
	// stand-in: the pistol's dry click, pitched up; a recorded brass tink comes with the sound phase
	static ConstructorHelpers::FObjectFinder<USoundBase> TinkSound(TEXT("/Game/TheDrop/Audio/Pistol/S_TD_Pistol_Dry.S_TD_Pistol_Dry"));
	Tink = TinkSound.Succeeded() ? TinkSound.Object : nullptr;
	InitialLifeSpan = CaseLifeSeconds;
}

void ATDSpentCase::Eject(const FVector& Where, const FVector& Velocity)
{
	SetActorLocationAndRotation(Where, FRotator(FMath::FRandRange(-30.f, 30.f), FMath::FRandRange(0.f, 360.f), 90.f));
	Hull->SetSimulatePhysics(true);
	Hull->SetMassOverrideInKg(NAME_None, CaseMassKg, true);
	Hull->SetPhysicsLinearVelocity(Velocity);
	Hull->SetPhysicsAngularVelocityInDegrees(FVector(FMath::FRandRange(-900.f, 900.f), FMath::FRandRange(600.f, 1500.f), FMath::FRandRange(-300.f, 300.f)));
	Hull->OnComponentHit.AddDynamic(this, &ATDSpentCase::Landed);
}

void ATDSpentCase::Landed(UPrimitiveComponent* HitComp, AActor* Other, UPrimitiveComponent* OtherComp, FVector Impulse, const FHitResult& Hit)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (Bounces >= CaseTinks || Now - LastTink < 0.08f || Hull->GetPhysicsLinearVelocity().SizeSquared() < 40.f * 40.f)
	{
		return;
	}
	++Bounces;
	LastTink = Now;
	if (Tink != nullptr)
	{
		UGameplayStatics::PlaySoundAtLocation(this, Tink, Hit.ImpactPoint, 0.35f / Bounces, 2.4f + 0.2f * Bounces);
	}
	if (Bounces == 1)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD pistol] a case landed at %s"), *Hit.ImpactPoint.ToString());
	}
}
