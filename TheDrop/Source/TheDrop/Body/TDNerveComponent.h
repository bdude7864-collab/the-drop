// THE DROP - Eli's nerves: how frightened he is himself, and what you see and hear of it in the first person. His hands shake, and the gun
// in them, in waves; he jerks when something goes off close by; and he breathes fast through his mouth. What there is to be afraid of
// comes from UTDFearSubsystem, how it rises and calms from TD::Cast::Fear, the same as for everybody else.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Cast/TDFear.h"
#include "TDNerveComponent.generated.h"

class UAudioComponent;
class USoundBase;
class UTDColdComponent;
class UTDBreathMist;
class UTDTiredComponent;

UCLASS(ClassGroup = (TheDrop), meta = (BlueprintSpawnableComponent))
class THEDROP_API UTDNerveComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDNerveComponent();

	// 0 calm, 1 beside himself.
	float GetLevel() const { return static_cast<float>(Fear.Get()); }

	// The shaking of a hand, in camera space (cm): 0 the right hand or what both hands hold, 1 the left one.
	FVector GetShake(int32 Which) const { return Shake[Which == 1 ? 1 : 0]; }
	FRotator GetShakeTurn(int32 Which) const { return ShakeTurn[Which == 1 ? 1 : 0]; }

	// A fright: how far the jerk has gone, 1 at its peak, over after about half a second.
	float GetJolt() const { return Jolt; }

	// How far an empty hand has gone up in front of him, 0 to 1: at once when something makes him jump, and as long as he is terrified.
	float GetGuard() const { return Guard; }

	// With a mouthpiece between his teeth nobody hears or sees it: whoever has put it there makes the sound of his breath (mission 4.2).
	bool bMouthpiece = false;

	// Slows Eli's audible breathing down and hides breath wisps while he sleeps at camp; calms nerves on waking.
	void SetSleepBreath(float SleepProgress01, bool bEyesClosed);
	void CalmAfterSleep();

	UPROPERTY(EditAnywhere, Category = "The Drop")
	TSoftObjectPtr<USoundBase> BreathSound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Body/S_TD_Eli_BreathScared.S_TD_Eli_BreathScared")));

	// From this level on he can be heard, and at the second one as loud as he gets.
	UPROPERTY(EditAnywhere, Category = "The Drop")
	FVector2D BreathFrom = FVector2D(0.28, 0.85);

	UPROPERTY(EditAnywhere, Category = "The Drop", meta = (ClampMin = "0", ClampMax = "1"))
	float BreathVolume = 0.55f;

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	TD::Cast::Fear Fear;
	FVector Shake[2] = {FVector::ZeroVector, FVector::ZeroVector};
	FRotator ShakeTurn[2] = {FRotator::ZeroRotator, FRotator::ZeroRotator};
	float Jolt = 0.f;
	float JoltAge = 10.f;
	float JoltSize = 0.f;
	float Guard = 0.f;
	float Clock = 0.f;
	int32 SeenStartles = 0;
	float SleepBreath = 0.f;
	bool bSleepEyesClosed = false;

	UPROPERTY(Transient)
	TObjectPtr<UTDColdComponent> Chill;

	UPROPERTY(Transient)
	TObjectPtr<UTDBreathMist> Mist;

	UPROPERTY(Transient)
	TObjectPtr<UTDTiredComponent> Tired;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Breath;
};
