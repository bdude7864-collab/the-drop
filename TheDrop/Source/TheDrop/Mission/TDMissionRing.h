// THE DROP - mission 3.5 "Bathtub Ring" in its level (L_M3_BathtubRing): a cord that Moss's drone lays over a flake, a ledge or through a hole, a tape hooked on white lines, a core out of a
// ring that took eleven hundred years, and a call that nobody made. What is said and when: Mission/TDMission35; the cord: Mission/TDPilot; the lines: Mission/TDRings. The level script
// (unreal/Python/td_ue_ring35.py) places it. Places are metres in the actor's frame: it stands at the foot of a rib of flowstone, x into the rock, y to the right, z up.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDMission35.h"
#include "Mission/TDMissionStage.h"
#include "Mission/TDRings.h"
#include "TDMissionRing.generated.h"

class ALight;
class UInstancedStaticMeshComponent;

UCLASS()
class THEDROP_API ATDMissionRing : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionRing();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Lena;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Drone;                     // its rotors are attached to it
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ALight> DroneLamp;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Flake;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Eye;                       // the anchor in the hole, once the rope is through it
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> CoreHole;                  // the round hole in the ring, and the rod out of it in the box
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> CoreRod;

	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> SendSpots; // flake, ledge, hole
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> PullSpot;          // the cord in his hand, held on to
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> LineSpots; // six, from below
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> PhotoSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> DrillSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> BoxSpot;

	UPROPERTY(EditAnywhere, Category="Mission") TArray<FVector> HoldAt;                        // where the cord lies over each of the three
	UPROPERTY(EditAnywhere, Category="Mission") TArray<float> LineAt;                          // m over the floor
	UPROPERTY(EditAnywhere, Category="Mission") FVector CampAt = FVector(-80.0, 0.0, 0.0);
	UPROPERTY(EditAnywhere, Category="Mission") FVector FarWall = FVector(-60.0, -160.0, 30.0);

protected:
	virtual void BeginPlay() override;
	virtual void Bound(ATDCharacter* Who) override;
	virtual void TickStage(float DeltaSeconds, ATDCharacter* Who) override;
	virtual void HandleSpot(ATDMissionSpot* Spot) override;
	virtual FString Tells() const override;
	virtual bool GoesTo(const FString& Step, ATDCharacter* Who) override;
	virtual int32 AutoFrom(const TArray<FString>& Words) override;
	virtual void TickAuto(float DeltaSeconds, ATDCharacter* Who) override;

private:
	using EStep = TD::Mission::Ring35::Step;

	void Act(const TD::Mission::Ring35::Cue& Cue, ATDCharacter* Who);
	void TickDrone(float DeltaSeconds);
	void TickCord(float DeltaSeconds, ATDCharacter* Who);
	void OpenSpots(const ATDCharacter* Who);
	void ReadsLine(int32 Line, const ATDCharacter* Who);
	void TickCore(float DeltaSeconds, ATDCharacter* Who);
	void PutsCore(ATDCharacter* Who);
	void BringsTape(double At, bool bLast, const ATDCharacter* Who);
	void TickTape(float DeltaSeconds, ATDCharacter* Who);
	void Toast(const FString& Text, float Seconds);
	void HangRope(bool bShows);

	TD::Mission::Ring35::Mission Logic;
	EStep LastStep = EStep::Camp;
	TD::Cord::Pilot Pilot;
	TD::Rings::Tape Tape;
	TD::Cord::CordState LastCord = TD::Cord::CordState::Bag;

	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Cord;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Rope;
	FTransform FlakeHome;

	int32 Target = -1, Reads = 0, LineNear = -1;
	float FlyFor = 0.f, Held = 0.f, Shakes = 0.f, EyeZ = 0.f, DrillFor = 0.f, CoreFor = -1.f;
	double CoreZ = 0.0;                     // m, how high he hung when he drew it
	FTransform CoreHome;                    // where it lies in its box
	// the tape measure that one sees: its blade from the hook on a line to the case at his belt or in his hand
	UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> TapeBlade;
	UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> TapeCase;
	FVector TapeHook = FVector::ZeroVector, TapeNext = FVector::ZeroVector;
	FQuat TapeTurn = FQuat::Identity;
	float TapeFor = -1.f;                   // how long he has been at it with his hand; below 0 the case hangs at his belt
	double TapeZ = 0.0;
	bool bTapeOut = false, bTapeLast = false;
	TArray<FVector> Loops;                                                          // the cord on the ground, once it has come down
	bool bLoose = false, bGood = false, bPhoto = false, bCore = false, bBoxed = false, bRope = false, bFree = false, bWasOnRope = false, bGathered = false;
};
