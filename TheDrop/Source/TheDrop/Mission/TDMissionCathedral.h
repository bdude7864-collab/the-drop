// THE DROP - mission 3.4 "The Cathedral" in its level (L_M3_Cathedral): the window at the end of Lena's map, an echo that comes back late, Moss's drone as the only light in a room without
// walls, two ropes tied to each other, a hundred and forty metres of nothing with a knot in the middle, and twelve seconds in which the room is there. What is said and when:
// Mission/TDMission34; the shout: Mission/TDEcho; the knot: Rope/TDRigging. The level script (unreal/Python/td_ue_cathedral.py) places it. Places are metres in the actor's frame: x out into
// the room, y along its wall, z up; the origin is the middle of the window's sill.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDEcho.h"
#include "Mission/TDMission34.h"
#include "Mission/TDMissionStage.h"
#include "TDMissionCathedral.generated.h"

class ALight;
class UDecalComponent;
class UMaterialInterface;
class UTDCallOutComponent;
class UTDHeadMotionComponent;

UCLASS()
class THEDROP_API ATDMissionCathedral : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionCathedral();

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	// ---- who
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Lena;

	// ---- what he looks at
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Candle;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> WindowStar;           // the lamp of whoever looks down after him; from far below it is all that is left of the window
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> TagPlate;

	// ---- Moss's drone and its lamp (the lamp shines along +x of its own)
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Drone;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ALight> DroneLamp;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ALight>> Lot;               // everything it has, in the middle of the room
	UPROPERTY(EditAnywhere, Category="Mission") TArray<float> LotCandela;

	// ---- what he uses
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> SendSpots; // up, across, down
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> TieSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> KnockSpots; // the bolt that turns, the good one
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> AnchorSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> PillarSpot;         // drill and set the last bolt
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> LampSpots;  // three poles at Camp 4

	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> OldBolts;           // the one that turns, the good one
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> PillarBolt;                 // its eye points out of the rock along +x of its own
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Coils;                      // two ropes on the floor; tied, they are one heap
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> TiedCoils;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> CampThings;         // stand there once the others are down
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ALight>> CampLamps;

	// ---- places
	UPROPERTY(EditAnywhere, Category="Mission") double FloorZ = -140.0;
	UPROPERTY(EditAnywhere, Category="Mission") FVector CampAt = FVector(8.0, 4.0, -140.0);
	UPROPERTY(EditAnywhere, Category="Mission") FVector Column = FVector(118.0, 34.0, -20.0);
	UPROPERTY(EditAnywhere, Category="Mission") FVector Middle = FVector(95.0, 0.0, -40.0);
	UPROPERTY(EditAnywhere, Category="Mission") double FirstRopeM = 85.0;
	UPROPERTY(EditAnywhere, Category="Mission") double SecondRopeM = 75.0;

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
	using EStep = TD::Mission::Cathedral::Step;

	void Act(const TD::Mission::Cathedral::Cue& Cue, ATDCharacter* Who);
	void HandleCalled(FVector At);
	void TickEcho(float DeltaSeconds, ATDCharacter* Who);
	void TickDrone(float DeltaSeconds);
	void TickRope(float DeltaSeconds, ATDCharacter* Who);
	void TickCamp(float DeltaSeconds, ATDCharacter* Who);
	void OpenSpots(const ATDCharacter* Who);
	void Send(int32 Way);

	TD::Mission::Cathedral::Mission Logic;
	EStep LastStep = EStep::Camp;
	TD::Mission::Count Count;
	TArray<FVector2D> Back;                  // echoes still on their way: s, how loud
	TWeakObjectPtr<UTDCallOutComponent> BoundCall;

	int32 Shouts = 0, Knocked = 0, Lamps = 0, Sent = -1;
	bool bCandle = false, bTag = false, bCounted = false, bMissed = false, bTied = false, bAnchor = false, bPillar = false, bRebelay = false, bPast = false, bFree = false, bFeet = false, bShown = false, bWasOnRope = false;
	bool bBolt[2] = {false, false};
	int32 Way = -1;                          // where the drone is flying to
	float WayFor = 0.f, OthersFor = -1.f, LotFor = -1.f, DropFor = -1.f, Turns = 0.f;
	float CandleFor = 0.f, TagFor = 0.f, DrillFor = 0.f;
	float StarIn = 0.f;                       // s until the window is looked for again
	bool bDrop = false, bOthers = false;
	bool bAutoRams = false;
};
