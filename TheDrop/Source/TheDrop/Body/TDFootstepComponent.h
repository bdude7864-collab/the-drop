// THE DROP - footsteps: a sound at the foot on every foot strike UTDHeadMotionComponent reports, louder the faster
// you go, quieter in a careful crouch, a heavier one when you land, never the same sample twice running and never
// quite the same pitch. Placeholder sounds for hard, gritty ground (tools/make_footstep_sounds.py) until there are
// recordings and surface types.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TDFootstepComponent.generated.h"

class USoundBase;

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDFootstepComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDFootstepComponent();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Footsteps")
	bool bFootstepSounds = true;

	// Walking steps (heel, then toe). Left empty, S_TD_Step_Walk_01.. in /Game/TheDrop/Audio/Footsteps are used.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Footsteps")
	TArray<TObjectPtr<USoundBase>> WalkSounds;

	// Jogging steps (a harder forefoot strike), also used for landings. Left empty, S_TD_Step_Jog_01.. are used.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Footsteps")
	TArray<TObjectPtr<USoundBase>> JogSounds;

	// Steps through water (World/TDWadeZone), played instead of the ground's while it's over your ankles. Left empty,
	// S_TD_Wade_01.. in /Game/TheDrop/Audio/Footsteps are used.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Footsteps")
	TArray<TObjectPtr<USoundBase>> WadeSounds;

	// Volume from a slow shuffle (QuietVolume) up to FullVolume at FullVolumeSpeed and faster.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Footsteps", meta=(ClampMin="0", ClampMax="2"))
	float QuietVolume = 0.2f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Footsteps", meta=(ClampMin="0", ClampMax="2"))
	float FullVolume = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Footsteps", meta=(ClampMin="0.1", ForceUnits="m/s"))
	float FullVolumeSpeed = 3.5f;

	// x the volume while crouched: feet placed with care.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Footsteps", meta=(ClampMin="0", ClampMax="1"))
	float CrouchVolume = 0.6f;

	// Landings at least this hard (m/s, downward) thump.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Footsteps", meta=(ClampMin="0", ForceUnits="m/s"))
	float LandingMinSpeed = 2.f;

	UFUNCTION(BlueprintPure, Category="Footsteps")
	int32 GetStepsPlayed() const { return StepsPlayed; }

	// Audio ducking multiplier (1 normal, ~0.25 during call-out listening).
	float VolumeScale = 1.f;

	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void HandleFootDown(bool bLeftFoot, float SpeedMetersPerSecond);

	UFUNCTION()
	void HandleLanded(const FHitResult& Hit);

	void LoadDefaultSounds();
	USoundBase* Pick(const TArray<TObjectPtr<USoundBase>>& Set, int32& Last) const;
	void PlayAtFoot(USoundBase* Sound, bool bLeftFoot, float Volume, float Pitch);

	int32 LastWalk = -1;
	int32 LastJog = -1;
	int32 LastWade = -1;
	int32 StepsPlayed = 0;
};
