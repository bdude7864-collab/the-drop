// THE DROP - what happens when a Glim catches you. Its face rushes the lens out of the dark with the jaw wide, the eyes
// flaring in your lamp and the light organs strobing, a shriek, the view jolting, then black. No gore: the horror is
// the speed, the face and the sound. Then you come round (later: at the last camp).
// The Glim's AI calls Play(); the console has TD_Jumpscare (on the character) to try it and to stage review stills.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TDJumpscareComponent.generated.h"

class UCameraComponent;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FTDJumpscareFinished);

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDJumpscareComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDJumpscareComponent();

	// Starts the catch after Delay seconds. bHoldForReview keeps the face at the lens for a while instead of cutting to
	// black (for screenshots and tuning), then ends.
	UFUNCTION(BlueprintCallable, Category="Jumpscare")
	void Play(float Delay = 0.f, bool bHoldForReview = false);

	// Set by whatever caught you (ATDGlim): during the black you come to at your last camp (UTDGameInstance::WakeAtCamp).
	bool bWakeAtCampAfter = false;

	UFUNCTION(BlueprintPure, Category="Jumpscare")
	bool IsPlaying() const { return State != EState::Idle; }

	// 0..1, read by UTDJumpscareModifier to jolt the view.
	float GetShake() const { return Shake; }
	double GetShakeTime() const { return ShakeTime; }

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Jumpscare")
	FSoftObjectPath HeadMesh = FSoftObjectPath(TEXT("/Game/TheDrop/Creatures/Glim/SM_TD_Glim_ScareHead.SM_TD_Glim_ScareHead"));

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Jumpscare")
	FSoftObjectPath Shriek = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Horror/S_TD_Glim_Jumpscare.S_TD_Glim_Jumpscare"));

	// From the edge of the lamp light to the lens (s): fast enough that you can't react, slow enough to register.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Jumpscare", meta=(ClampMin="0.01", Units="s"))
	float RushTime = 0.17f;

	// The face held in yours before the cut (s).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Jumpscare", meta=(ClampMin="0", Units="s"))
	float HoldTime = 0.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Jumpscare", meta=(ClampMin="0", Units="s"))
	float FadeTime = 0.08f;

	// Black before you come round (s).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Jumpscare", meta=(ClampMin="0", Units="s"))
	float BlackTime = 1.8f;

	// Where the head starts and stops, in front of the eye (cm), measured to the creature's eyes.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Jumpscare", meta=(ClampMin="0", Units="cm"))
	float StartDistance = 280.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Jumpscare", meta=(ClampMin="0", Units="cm"))
	float EndDistance = 34.f;

	// Lines the head mesh up with the view (its snout runs along +Y): turned to face the lens, snout tipped down so the
	// open jaw comes at you, a little below centre.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Jumpscare")
	FRotator HeadRotation = FRotator(0.f, 90.f, -24.f);   // yaw 90 turns the snout (mesh +Y) to the lens; roll -24 aims the open gape at it

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Jumpscare", meta=(Units="cm"))
	float HeadDrop = -3.f;

	// Restart the level after the black instead of fading back in (until camps can respawn you).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Jumpscare")
	bool bRestartLevelAfter = false;

	UPROPERTY(BlueprintAssignable, Category="Jumpscare")
	FTDJumpscareFinished OnFinished;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	enum class EState : uint8 { Idle, Waiting, Rushing, Holding, Black };

	void BeginRush();
	void Finish();
	void PlaceHead(float Distance, float Jitter, float Wobble);
	void SetGlow(float Eyes, float Organs);
	class APlayerController* GetPlayer() const;

	EState State = EState::Idle;
	float StateTime = 0.f;
	float WaitTime = 0.f;
	bool bReview = false;
	float Shake = 0.f;
	double ShakeTime = 0.0;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Head;

	UPROPERTY(Transient)
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> Materials;
};
