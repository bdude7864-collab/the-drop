// THE DROP - mission 1.5 "Dead Air" in a level: the box Moss hands over, the place it wants, the key nobody works, and the light over the edge.
// What comes when is decided by Mission/TDMission15 (plain logic, tested without the engine); this actor tells it what has happened and does what it says.
// Placed by unreal/Python/td_ue_deadair.py. Console: TD_M15 step | goto <step> | auto [dead] [quit].
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission15.h"
#include "TDMissionAir.generated.h"

class ATDCharacter;
class ATDMissionSpot;
class ATDPerson;
class ATDRopeTestHarness;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UTDTalkComponent;

// A light stick that has been let go: the air holds it back, it knocks against what is in its way and lies there. Later something takes it.
UCLASS()
class THEDROP_API ATDLightStick : public AActor
{
	GENERATED_BODY()

public:
	ATDLightStick();

	void Drop(const FVector& Speed);
	void TakeAway(float Seconds, const FVector& Toward);
	void PutOut();
	bool HasLanded() const { return bLanded; }
	double GetDepthCm() const { return FromZ - GetActorLocation().Z; }
	float GetFellFor() const { return FellFor; }

	virtual void Tick(float DeltaSeconds) override;

	// Beside him, and a long way down: there the eye has got used to the dark, and a finger of light has to stay more than a pixel.
	UPROPERTY(EditAnywhere, Category="Light")
	float Lumens = 80.f;
	UPROPERTY(EditAnywhere, Category="Light")
	float LumensFar = 2600.f;
	UPROPERTY(EditAnywhere, Category="Light")
	float ScaleFar = 4.5f;

private:
	void Lie(const FVector& Normal);

	UPROPERTY(VisibleAnywhere, Category="Light")
	TObjectPtr<UStaticMeshComponent> Stick;

	UPROPERTY(VisibleAnywhere, Category="Light")
	TObjectPtr<UPointLightComponent> Glow;

	FVector Speed = FVector::ZeroVector;
	FVector Spin = FVector::ZeroVector;
	FVector Side = FVector::ForwardVector;
	double FromZ = 0.0;
	float FellFor = 0.f;
	float TakenFor = -1.f;
	float TakeSeconds = 0.f;
	float Dim = 1.f;
	int32 Knocks = 0;
	bool bFalls = false;
	bool bLanded = false;
	bool bOut = false;
};

UCLASS()
class THEDROP_API ATDMissionAir : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionAir();

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDPerson> Moss;

	// E there lets the light fall
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> LightSpot;

	// clip in and call it
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> RideUp;

	UPROPERTY(EditAnywhere, Category="Mission", meta=(Units="cm"))
	float LipZ = 0.f;

	UPROPERTY(EditAnywhere, Category="Mission")
	FBox Shelf = FBox(ForceInit);

	// where he has to be heard: an ear on the shelf
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector ShelfEar = FVector::ZeroVector;

	// where the bus went over
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector OverAt = FVector::ZeroVector;

	// where he comes to if he falls off the shelf
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector WallAt = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector OutOfWall = FVector(0.0, -1.0, 0.0);

	// which way it goes with the light
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector TakenTo = FVector(1.0, 0.0, 0.0);

	// a place on the ledge for TD_M15 auto to set the box on
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector LedgeAt = FVector::ZeroVector;

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	using EStep = TD::Mission::DeadAir::Step;

	void BindTo(ATDCharacter* Who);
	void HandleOutcome(FName Outcome, AActor* With);
	void HandleSpot(ATDMissionSpot* Spot);
	void Act(const TD::Mission::DeadAir::Cue& Cue, ATDCharacter* Who);
	void Give(ATDCharacter* Who);
	void LookForBoxes(const ATDCharacter* Who);
	void LetFall(ATDCharacter* Who);
	void TickSafety(float DeltaSeconds, ATDCharacter* Who);
	bool ComeTo(ATDCharacter* Who, const TCHAR* Why);
	bool IsUsingPad() const;

	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt) const;
	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = 0.f; }
	void AutoWalk(float DeltaSeconds, ATDCharacter* Who);
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	TD::Mission::DeadAir::Mission Logic;
	EStep LastStep = EStep::Case;
	bool bStarted = false;

	TWeakObjectPtr<ATDCharacter> BoundTo;
	TWeakObjectPtr<UTDTalkComponent> BoundTalk;
	TWeakObjectPtr<ATDRopeTestHarness> Harness;

	UPROPERTY(Transient)
	TObjectPtr<ATDLightStick> Light;

	bool bTold = false;
	bool bGiven = false;
	bool bCalled = false;
	float OnShelfFor = 0.f;
	bool bEverOnShelf = false;
	int32 Boxes = 0;
	float BoxHears = 0.f;
	float ShelfHears = 0.f;
	float LookIn = 0.f;
	FString LastPrompt;
	float HomeIn = 0.f;
	float HomeFor = 0.f;

	FVector SafePlace = FVector::ZeroVector;
	FRotator SafeFacing = FRotator::ZeroRotator;
	float SafeClock = 0.f;
	float DownClock = 0.f;
	bool bFading = false;

	bool bAuto = false;
	bool bQuits = false;
	bool bDeadFirst = false;       // TD_M15 auto dead: past the last word first, and only then the box
	TArray<FVector> Walk;          // where his feet still have to go
	double WalkBest = 1.0e9;
	float WalkStill = 0.f;
	int32 AutoStage = 0;
	int32 AutoShots = 0;
	float AutoWait = 0.f;
	float AutoClock = 0.f;
};
