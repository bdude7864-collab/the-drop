// THE DROP - a looter in the world, driven by TDLooterBrain: a person with a head torch who hears you and sees any
// lamp, comes to look, tells you to clear off, fires one warning shot into the air and runs if he's cornered or shown
// the pistol. Nobody is hurt (design doc: Looters). He is a MetaHuman in his own clothes (Cast/TDHumanComponent, unreal/Python/
// td_ue_people.py); nobody speaks for him yet.
// TD_Looter 12 puts one 12 m ahead.
#pragma once

#include "CoreMinimal.h"
#include "Cast/TDMoodType.h"
#include "GameFramework/Actor.h"
#include "Creature/TDLooterBrain.h"
#include "TDLooter.generated.h"

class UCapsuleComponent;
class UMaterialInstanceDynamic;
class UAnimSequence;
class UPointLightComponent;
class USkeletalMesh;
class USpotLightComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UTDHumanComponent;

UCLASS()
class THEDROP_API ATDLooter : public AActor
{
	GENERATED_BODY()

public:
	ATDLooter();

	UPROPERTY(VisibleAnywhere, Category="Looter")
	TObjectPtr<UCapsuleComponent> Body;

	UPROPERTY(VisibleAnywhere, Category="Looter")
	TObjectPtr<UStaticMeshComponent> Torso;

	UPROPERTY(VisibleAnywhere, Category="Looter")
	TObjectPtr<UStaticMeshComponent> Head;

	// His body. Where his MetaHuman isn't built the grey box above shows.
	UPROPERTY(VisibleAnywhere, Category="Looter")
	TObjectPtr<UTDHumanComponent> Human;

	UPROPERTY(EditAnywhere, Category="Looter|Looks")
	TSoftClassPtr<AActor> HumanClass;

	UPROPERTY(EditAnywhere, Category="Looter|Looks")
	TSoftObjectPtr<USkeletalMesh> Kit;

	UPROPERTY(EditAnywhere, Category="Looter|Looks")
	TSoftObjectPtr<UStaticMesh> Headgear;

	// What he does with his body: Work, Idle, Walk, Run, Hold (the gun low, facing you), Shoot (the gun up) and Limp (dragged off).
	UPROPERTY(EditAnywhere, Category="Looter|Looks")
	TMap<FName, TSoftObjectPtr<UAnimSequence>> Loops;

	// What is on his face: over his work, while he looks for what he heard, and as soon as he faces you or runs from you.
	UPROPERTY(EditAnywhere, Category="Looter|Looks")
	FTDRestingMood MoodAtWork = {ETDMood::Tired, 0.4f, ETDMood::Stern, 0.25f};

	UPROPERTY(EditAnywhere, Category="Looter|Looks")
	FTDRestingMood MoodLooking = {ETDMood::Worried, 0.55f, ETDMood::Stern, 0.2f};

	UPROPERTY(EditAnywhere, Category="Looter|Looks")
	FTDRestingMood MoodFacing = {ETDMood::Afraid, 0.8f, ETDMood::Stern, 0.15f};     // over the mask there are only his eyes to tell

	// How fast the recorded walk and run cover the ground. The loops run faster or slower than that, so that his feet don't slide.
	UPROPERTY(EditAnywhere, Category="Looter|Looks", meta=(ClampMin="10", ForceUnits="cm/s"))
	float WalkSpeedOfLoop = 289.f;

	UPROPERTY(EditAnywhere, Category="Looter|Looks", meta=(ClampMin="10", ForceUnits="cm/s"))
	float RunSpeedOfLoop = 578.f;

	// His pistol: in his hand while he faces you, in his pocket otherwise.
	UPROPERTY(VisibleAnywhere, Category="Looter")
	TObjectPtr<UStaticMeshComponent> Gun;

	UPROPERTY(VisibleAnywhere, Category="Looter")
	TObjectPtr<UStaticMeshComponent> GunSlide;

	// What he works with. He holds on to it until he needs his hands, then he lets it fall.
	UPROPERTY(VisibleAnywhere, Category="Looter")
	TObjectPtr<UStaticMeshComponent> Saw;

	UPROPERTY(VisibleAnywhere, Category="Looter")
	TObjectPtr<UStaticMeshComponent> Pipe;

	// his head torch: white, so it is also what a Glim would come for
	UPROPERTY(VisibleAnywhere, Category="Looter")
	TObjectPtr<USpotLightComponent> Torch;

	// the warning shot's flash, above his head
	UPROPERTY(VisibleAnywhere, Category="Looter")
	TObjectPtr<UPointLightComponent> Flash;

	// The line a conversation with him starts at (the talk table, Talk/TDTalkComponent). None: he won't talk.
	UPROPERTY(EditAnywhere, Category="Looter")
	FName TalkFirst = TEXT("Looter_Meet");

	// How close you have to be for him to hear you out.
	UPROPERTY(EditAnywhere, Category="Looter", meta=(ClampMin="100", ForceUnits="cm"))
	float TalkRange = 1000.f;

	virtual void Tick(float DeltaSeconds) override;

	// His torch, if it's on: where it is and how bright (a Glim comes for it as for any white light).
	bool GetTorch(FVector& OutWhere, float& OutLumens) const;
	// The warning shot's flash while it lasts.
	bool GetFlash(FVector& OutWhere) const;

	// Off: Glims come to his torch and stay by it, but never take him (a looter a level needs later on).
	UPROPERTY(EditAnywhere, Category="Looter")
	bool bGlimsTakeHim = true;

	// A Glim has got to him (design doc: the Layer 2 set piece). He goes down and is dragged off behind it, his
	// torch gutters out, and once he's somewhere you can't see he is gone. Nothing is shown: no blood, no body left.
	void Taken(AActor* By);
	bool IsTaken() const { return bTaken; }
	bool CanBeTaken() const { return bGlimsTakeHim && !bTaken; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void Sense(TArray<TD::Creature::LooterLight>& Lights, TArray<TD::Creature::LooterNoise>& Noises, TD::Creature::LooterSense& Out) const;
	bool CanSee(const FVector& Eyes, const FVector& Target, const AActor* Source) const;
	bool InView(const FVector& Target) const;
	void MoveToward(const FVector& Goal, float SpeedCmS, float DeltaSeconds);
	FVector NextWaypoint(const FVector& Goal);
	void Settle();
	void Happened(TD::Creature::LooterEvent Event);
	void TalkOutcome(FName Outcome, AActor* With);
	void Dragged(float DeltaSeconds);
	void Act(const TD::Creature::LooterMove& Move, float DeltaSeconds);
	void Fire();
	void TakeTools(bool bInHand);

	TD::Creature::LooterBrain Brain;
	TD::Creature::LooterState LastState = TD::Creature::LooterState::Work;
	TArray<FVector> PathPoints;
	int32 PathIndex = 0;
	float PathTime = -10.f;
	FVector PathGoal = FVector::ZeroVector;
	float FlashLeft = 0.f;
	// the talk component his outcome handler is bound to (the player's; a new pawn gets bound afresh)
	TWeakObjectPtr<class UTDTalkComponent> BoundTalk;
	bool bTaken = false;
	TWeakObjectPtr<AActor> TakenBy;
	float TakenFor = 0.f;
	float HiddenFor = 0.f;   // s out of the player's sight while being dragged

	FName Doing;             // the loop he's in
	float ArmUp = 0.f;       // s his arm still stays up after a shot
	float ShotIn = 0.f;      // s until the shot: his arm has to get there first
	bool bToolsInHand = false;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<UAnimSequence>> Moves;
	// the lit face of the lamp on his head, so it dies with the torch
	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> LampGlow;
};
