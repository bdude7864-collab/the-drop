// THE DROP - sounds that happen on their own now and then: one of a set of one-shots, at a random point inside the
// box, after a random wait, at a random volume and pitch, never the same one twice running. For what a loop can't do
// without the player hearing it come round again: rock falls into the hole, distant thunder, drips in a cave.
// Heard in 3D with a natural fall-off, duller with distance (air takes the highs).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDRandomSoundEmitter.generated.h"

class UBoxComponent;
class USoundAttenuation;
class USoundBase;

UCLASS()
class THEDROP_API ATDRandomSoundEmitter : public AActor
{
	GENERATED_BODY()

public:
	ATDRandomSoundEmitter();

	// Where the sounds come from: a random point inside this box each time.
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Sound")
	TObjectPtr<UBoxComponent> Area;

	// The one-shots. Left empty, SoundPath_01, SoundPath_02 ... are loaded at Play.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sound")
	TArray<TObjectPtr<USoundBase>> Sounds;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sound")
	FString SoundPath = TEXT("/Game/TheDrop/Audio/Ambience/S_TD_Rockfall");

	// Seconds between sounds: a random wait in this range each time.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sound", meta=(ClampMin="0.5", Units="s"))
	float MinInterval = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sound", meta=(ClampMin="0.5", Units="s"))
	float MaxInterval = 90.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sound", meta=(ClampMin="0", ClampMax="4"))
	float MinVolume = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sound", meta=(ClampMin="0", ClampMax="4"))
	float MaxVolume = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sound", meta=(ClampMin="0.25", ClampMax="4"))
	float MinPitch = 0.85f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sound", meta=(ClampMin="0.25", ClampMax="4"))
	float MaxPitch = 1.1f;

	// Full volume within InnerRadius of the sound, fading naturally to nothing at FalloffDistance beyond it.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sound", meta=(ClampMin="0", Units="cm"))
	float InnerRadius = 800.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sound", meta=(ClampMin="100", Units="cm"))
	float FalloffDistance = 30000.f;

	// Play one now (and start a new wait).
	UFUNCTION(BlueprintCallable, Category="Sound")
	void PlayOne();

	UFUNCTION(BlueprintPure, Category="Sound")
	int32 GetPlayed() const { return Played; }

	UFUNCTION(BlueprintPure, Category="Sound")
	int32 GetSoundCount() const { return Sounds.Num(); }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void ScheduleNext();

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Attenuation;

	FTimerHandle Timer;
	int32 Last = -1;
	int32 Played = 0;
};
