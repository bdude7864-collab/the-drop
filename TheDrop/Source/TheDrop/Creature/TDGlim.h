// THE DROP - a Glim in the world, driven by TDGlimBrain: it looks for white light (the player's lamp, a lure) with a
// line-of-sight test from its eyes, moves over the ground toward what it saw, and when it reaches a lit person
// the jumpscare plays. This is the grey-box stand-in for testing the behaviour (the scare head on a pale body,
// glowing faintly so you can see it in the dark); the real creature comes with its model and animation.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Creature/TDGlimBrain.h"
#include "TDGlim.generated.h"

class UAudioComponent;
class UCapsuleComponent;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDGlim : public AActor
{
	GENERATED_BODY()

public:
	ATDGlim();

	// A bullet passed through it: it bolts for its own ground (it never dies).
	void Shot();
	// The line of its body, tail to snout, for telling what a shot hits.
	void GetBodyAxis(FVector& OutTail, FVector& OutSnout) const;
	// The spill of its photophores (TD_GlimGlow): lumens, where the light sits from the body's middle and how big a
	// ball it shines from (cm).
	void SetGlow(float Lumens, const FVector& At, float Radius);

	UPROPERTY(VisibleAnywhere, Category="Glim")
	TObjectPtr<UCapsuleComponent> Body;

	UPROPERTY(VisibleAnywhere, Category="Glim")
	TObjectPtr<UStaticMeshComponent> Torso;

	UPROPERTY(VisibleAnywhere, Category="Glim")
	TObjectPtr<UStaticMeshComponent> Head;

	UPROPERTY(VisibleAnywhere, Category="Glim")
	TObjectPtr<UStaticMeshComponent> Shape;

	UPROPERTY(VisibleAnywhere, Category="Glim")
	TObjectPtr<class USkeletalMeshComponent> Rig;

	UPROPERTY()
	TObjectPtr<class UAnimSequence> Crawl;

	// The bounding charge and the standing idle (td_glim_rig.py --gait charge|idle); without them it crawls throughout.
	UPROPERTY()
	TObjectPtr<class UAnimSequence> Charge;

	UPROPERTY()
	TObjectPtr<class UAnimSequence> Idle;

	// The clip on the rig now.
	UPROPERTY()
	TObjectPtr<class UAnimSequence> Playing;

	// Native gait-blending anim instance on Rig (crossfades idle, crawl and charge in step over ~0.25 s).
	UPROPERTY(Transient)
	TObjectPtr<class UTDGlimAnimInstance> GlimAnim;

	// Its own faint glow: photophores you can see it by in the dark.
	UPROPERTY(VisibleAnywhere, Category="Glim")
	TObjectPtr<UPointLightComponent> Glow;

	TD::Creature::GlimState GetState() const { return Brain.GetState(); }

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void GatherLights(TArray<TD::Creature::GlimLight>& Out, TArray<AActor*>& Sources) const;
	bool CanSee(const FVector& Eyes, const FVector& Target, const AActor* Source) const;
	bool CanSeeGlow(const FVector& Eyes, const AActor* Light) const;
	void MoveToward(const FVector& Goal, float SpeedCmS, float DeltaSeconds);
	FVector NextWaypoint(const FVector& Goal);
	UAudioComponent* Voice(const TCHAR* Name, float Volume, float FalloffCm);

	TD::Creature::GlimBrain Brain;
	FVector Home = FVector::ZeroVector;
	TD::Creature::GlimState LastState = TD::Creature::GlimState::Roam;
	// its way round walls and crates, from the level's navmesh (none: it goes straight)
	TArray<FVector> PathPoints;
	int32 PathIndex = 0;
	float PathTime = -10.f;
	FVector PathGoal = FVector::ZeroVector;
	FString LastWay;
	// it breathes the whole time, quicker as it hunts (Audio/Creature, tools/make_glim_sounds.py)
	UPROPERTY()
	TObjectPtr<UAudioComponent> Breath;
	float LastHuntNote = 0.f;
	float GlowLumens = 6.f;   // the photophores' brightness, set by SetGlow (TD_GlimGlow)
	float LastChitter = -10.f;
};
