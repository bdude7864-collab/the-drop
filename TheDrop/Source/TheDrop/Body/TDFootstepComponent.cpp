// THE DROP - footsteps. See TDFootstepComponent.h.
#include "Body/TDFootstepComponent.h"

#include "Body/TDHeadMotionComponent.h"
#include "TDCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

UTDFootstepComponent::UTDFootstepComponent()
{
	PrimaryComponentTick.bCanEverTick = false;   // driven by foot strikes and landings
}

void UTDFootstepComponent::BeginPlay()
{
	Super::BeginPlay();
	LoadDefaultSounds();
	AActor* Owner = GetOwner();
	if (UTDHeadMotionComponent* Head = Owner != nullptr ? Owner->FindComponentByClass<UTDHeadMotionComponent>() : nullptr)
	{
		Head->OnFootDown.AddUniqueDynamic(this, &UTDFootstepComponent::HandleFootDown);
	}
	if (ACharacter* Character = Cast<ACharacter>(Owner))
	{
		Character->LandedDelegate.AddUniqueDynamic(this, &UTDFootstepComponent::HandleLanded);
	}
}

void UTDFootstepComponent::LoadDefaultSounds()
{
	// Found lazily by name rather than in the constructor, so re-importing the sounds never fights a rooted asset.
	auto Fill = [](TArray<TObjectPtr<USoundBase>>& Set, const TCHAR* Prefix)
	{
		if (Set.Num() > 0)
		{
			return;
		}
		for (int32 I = 1; I <= 12; ++I)
		{
			const FString Name = FString::Printf(TEXT("%s_%02d"), Prefix, I);
			const FString Path = FString::Printf(TEXT("/Game/TheDrop/Audio/Footsteps/%s.%s"), *Name, *Name);
			if (USoundBase* Sound = LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn))
			{
				Set.Add(Sound);
			}
		}
	};
	Fill(WalkSounds, TEXT("S_TD_Step_Walk"));
	Fill(JogSounds, TEXT("S_TD_Step_Jog"));
	Fill(WadeSounds, TEXT("S_TD_Wade"));
}

USoundBase* UTDFootstepComponent::Pick(const TArray<TObjectPtr<USoundBase>>& Set, int32& Last) const
{
	if (Set.Num() == 0)
	{
		return nullptr;
	}
	int32 Index = FMath::RandRange(0, Set.Num() - 1);
	if (Set.Num() > 1 && Index == Last)
	{
		Index = (Last + 1 + FMath::RandRange(0, Set.Num() - 2)) % Set.Num();   // anything but the last one
	}
	Last = Index;
	return Set[Index];
}

void UTDFootstepComponent::PlayAtFoot(USoundBase* Sound, bool bLeftFoot, float Volume, float Pitch)
{
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	const UWorld* World = GetWorld();
	if (Sound == nullptr || Character == nullptr || World == nullptr || !World->IsGameWorld())
	{
		return;
	}
	const UCapsuleComponent* Capsule = Character->GetCapsuleComponent();
	const FVector Foot = Character->GetActorLocation()
		- FVector(0.0, 0.0, Capsule != nullptr ? Capsule->GetScaledCapsuleHalfHeight() : 90.0)
		+ Character->GetActorRightVector() * (bLeftFoot ? -10.0 : 10.0);
	UGameplayStatics::PlaySoundAtLocation(this, Sound, Foot, Volume * VolumeScale, Pitch);
	++StepsPlayed;
}

void UTDFootstepComponent::HandleFootDown(bool bLeftFoot, float SpeedMetersPerSecond)
{
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	if (!bFootstepSounds || Character == nullptr)
	{
		return;
	}
	const ATDCharacter* Body = Cast<ATDCharacter>(Character);
	const float Wade = Body != nullptr ? Body->GetWadeDepth() : 0.f;
	if (Wade > 8.f && WadeSounds.Num() > 0)
	{
		// heavier and lower the deeper it is
		const float Deep = FMath::Clamp(Wade / 110.f, 0.f, 1.f);
		PlayAtFoot(Pick(WadeSounds, LastWade), bLeftFoot, FMath::Lerp(0.55f, 1.f, Deep) * FullVolume,
			FMath::Lerp(1.08f, 0.82f, Deep) * FMath::FRandRange(0.95f, 1.05f));
		return;
	}
	const bool bJog = Body != nullptr && Body->IsJogging() && !Character->bIsCrouched;
	USoundBase* Sound = (bJog && JogSounds.Num() > 0) ? Pick(JogSounds, LastJog) : Pick(WalkSounds, LastWalk);
	const float Alpha = FMath::Clamp(SpeedMetersPerSecond / FMath::Max(FullVolumeSpeed, 0.1f), 0.f, 1.f);
	float Volume = FMath::Lerp(QuietVolume, FullVolume, Alpha);
	if (Character->bIsCrouched)
	{
		Volume *= CrouchVolume;
	}
	PlayAtFoot(Sound, bLeftFoot, Volume, FMath::FRandRange(0.94f, 1.06f));
}

void UTDFootstepComponent::HandleLanded(const FHitResult& Hit)
{
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	if (!bFootstepSounds || Character == nullptr)
	{
		return;
	}
	const float Speed = FMath::Max(0.f, static_cast<float>(-Character->GetVelocity().Z)) / 100.f;
	if (Speed < LandingMinSpeed)
	{
		return;
	}
	// Both feet, the weight behind them: louder and a little lower the harder you come down.
	const float Volume = FMath::Clamp(0.55f + 0.12f * (Speed - LandingMinSpeed), 0.55f, 1.3f);
	const float Pitch = FMath::Clamp(0.97f - 0.015f * (Speed - LandingMinSpeed), 0.85f, 0.97f);
	PlayAtFoot(Pick(JogSounds.Num() > 0 ? JogSounds : WalkSounds, JogSounds.Num() > 0 ? LastJog : LastWalk), false, Volume, Pitch);
}
