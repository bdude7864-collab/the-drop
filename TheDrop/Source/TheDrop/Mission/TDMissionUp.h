// THE DROP - mission 4.5 "The Way Back Up" in the game. One class for its three levels: the white floor of the great room, which goes under while Lena is on the rope; the street under the street,
// which has become a river; and the edge, with nine metres of rope too few. What happens when is TDMission45, the clock and the water in the street are TDWayUp.
// Console: TD_M45 step | goto <step> | auto [drill|sling|risk] [quit]
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDMission45.h"
#include "Mission/TDMissionStage.h"
#include "TDMissionUp.generated.h"

class ALight;
class ATDWadeZone;
class UAnimSequence;
class USkeletalMesh;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDMissionUp : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionUp();

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	// Which of the three this level is: 0 the white floor, 1 the street, 2 the edge. Places are metres in the actor's frame: 0 the middle of the sill, the room towards +x; 1 the foot of the rope in
	// the street, x along the houses, y away from them; 2 the edge over the last bolt, x out into the hole.
	UPROPERTY(EditAnywhere, Category="Mission") int32 Which = 0;

	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<ATDPerson> Lena;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> LoopClimbs;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> LoopHangs;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> LoopStands;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> LoopSits;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> LoopHolds;               // something out to somebody
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<USkeletalMesh> KitClimbs;               // the ascender in her hand; right only in LoopClimbs
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<USkeletalMesh> KitStands;               // and hanging at her side
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<AActor> Star;                           // her lamp, once she is too far away to be more than that

	// ---- the water
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<AActor> Water;                         // on the white floor; in the street
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<ATDWadeZone> Wade;
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<AActor> Gulp;                          // what comes down the steps: a sheet along the flight, that rises
	UPROPERTY(EditAnywhere, Category="Water") TArray<TObjectPtr<AActor>> Falls;                 // over the sill; down the steps
	UPROPERTY(EditAnywhere, Category="Water") TArray<TObjectPtr<AActor>> Spray;                 // where it lands

	// ---- the white floor
	UPROPERTY(EditAnywhere, Category="Floor") TObjectPtr<AActor> SillBolt;
	UPROPERTY(EditAnywhere, Category="Floor") TObjectPtr<AActor> Bolt;                          // the one that turns
	UPROPERTY(EditAnywhere, Category="Floor") TObjectPtr<AActor> NewBolt;
	UPROPERTY(EditAnywhere, Category="Floor") TObjectPtr<AActor> Sling;
	UPROPERTY(EditAnywhere, Category="Floor") TObjectPtr<ATDMissionSpot> BoltSpot;
	UPROPERTY(EditAnywhere, Category="Floor") float FloorAt = -140.f;                           // m
	UPROPERTY(EditAnywhere, Category="Floor") TObjectPtr<UMaterialInterface> RopeLook;

	// ---- the street
	UPROPERTY(EditAnywhere, Category="Street") TObjectPtr<AActor> YardWater;
	UPROPERTY(EditAnywhere, Category="Street") TObjectPtr<ATDWadeZone> YardWade;
	UPROPERTY(EditAnywhere, Category="Street") TArray<TObjectPtr<AActor>> Afloat;               // comes down the street, again and again
	UPROPERTY(EditAnywhere, Category="Street") float YardAt = -4.6f;                            // m
	UPROPERTY(EditAnywhere, Category="Street") float MouthAt = 26.15f;                          // m along the houses: where the ginnel leaves the street
	UPROPERTY(EditAnywhere, Category="Street") FVector HarmoniumAt = FVector(28.95, -39.3, -3.8);

	// ---- the edge
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<AActor> LastBolt;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<AActor> HerBolt;                        // the other half of it: she hangs beside him
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<AActor> Hook;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ATDMissionSpot> HookHers;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ATDMissionSpot> HookHis;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ATDPerson> Ruiz;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ATDPerson> Hana;
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<ATDPerson>> Crew;                // each keeps the hook off the wall with a line of his own
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<UAnimSequence> CrewStands;              // when there is nothing more to hold
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ALight> AnchorLamp;                     // "I'll leave it switched on"
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<ALight>> Blues;
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<AActor>> Held;                   // Core, Slate, Card: what she holds out
	UPROPERTY(EditAnywhere, Category="Edge") FVector CableFrom = FVector(0.55, 0.35, 3.1);      // the pulley over the edge
	UPROPERTY(EditAnywhere, Category="Edge") FVector StandsAt = FVector(-2.2, -0.5, 0.0);       // where they put him down
	UPROPERTY(EditAnywhere, Category="Edge") FVector SheStandsAt = FVector(-2.7, 0.9, 0.0);
	UPROPERTY(EditAnywhere, Category="Edge") FVector WallAt = FVector(60.0, 0.0, -4.0);         // what answers him: the other side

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
	using EStep = TD::Mission::Up45::Step;

	void Act(const TD::Mission::Up45::Cue& Cue, ATDCharacter* Who);
	void Begins(ATDCharacter* Who, EStep At);                                                  // puts everybody where that step finds them
	void Packs();                                                                              // what he took along in 4.4
	void TickFloor(float DeltaSeconds, ATDCharacter* Who);
	void TickBolt(float DeltaSeconds, ATDCharacter* Who);
	void TickStreet(float DeltaSeconds, ATDCharacter* Who);
	void TickEdge(float DeltaSeconds, ATDCharacter* Who);
	void TickLamp(float DeltaSeconds, ATDCharacter* Who);
	void TickHands(ATDCharacter* Who);
	void TickSounds(float DeltaSeconds, const ATDCharacter* Who);
	void HangsUnderBolt(ATDCharacter* Who);
	void HangsAtLast(ATDCharacter* Who);
	void LiftsHim(ATDCharacter* Who, const FVector& Feet) const;
	void Poses(UAnimSequence* Loop, float Rate = 1.f, double Phase = -1.0);
	void Slings();
	void Taglines(float DeltaSeconds, const ATDCharacter* Who, const FVector& HookAt, bool bHook);
	void SheIs(const FVector& Feet, double Yaw);                                               // yaw in the actor's frame
	void DrawsRope(const TArray<FVector>& Metres);                                             // nothing: no rope
	void Black(float Seconds, const FString& Text);
	void HandleCalled(FVector At);
	FVector EyeOf(const AActor* InBolt) const;                                                 // m, where a rope goes through it
	double HerHeight(double Seconds) const;                                                    // m over the floor
	void Rumble(float Strength, float Seconds) const;
	void ReadHold(ATDCharacter* Who, bool bWanted);

	TD::Mission::Up45::Mission Logic;
	TD::Mission::Up45::Input In;
	TD::WayUp::Wader Legs;
	EStep LastStep = EStep::Wait;

	float ClimbsFor = -1.f, FallsFor = -1.f, TurnsFor = -1.f, GoneFor = -1.f, StreetFor = 0.f, RisesFor = -1.f, SurgeIn = 7.f, Surge = 0.f, DimFor = -1.f, StepIn = 0.f, SplashIn = 0.f, KnockIn = 5.f;
	float EchoIn = -1.f, HookFor = -1.f, HoistFor = -1.f, LampFor = -1.f, Shakes = 0.f, Bob = 0.f, NextIn = -1.f, StoneFor = -1.f, SweptFor = -1.f, GritIn = 0.f, DrillFor = 0.f;
	int32 EchoOf = 0, CutTo = 0, Mending = 0, HeldNow = -1;
	double UpFrom = 0.0, RopeAt = 0.0;
	bool bMayClimb = false, bBlackNow = false, bDown = false, bPressed = false, bAutoHolds = false, bHers = false, bHis = false, bOut = false, bLit = true, bSheUp = false, bWasRope = false, bWasClipped = false;
	FVector GoneAt = FVector::ZeroVector, GoneBy = FVector::ZeroVector, HangsAt = FVector::ZeroVector, SheHangs = FVector::ZeroVector;
	FRotator BoltWas = FRotator::ZeroRotator;
	TArray<FVector> FloatsAt;
	TArray<FQuat> FloatsLie;       // how each of them lies in the water, as the level has it: a chair floats on its side and a pram up to its springs
	double FloatsOver = 0.42;      // the height of the water they were placed on
	TArray<TWeakObjectPtr<UMaterialInstanceDynamic>> FallLooks;
	FVector GulpAt = FVector::ZeroVector;                               // where it lies while it is not there
	FQuat GulpLies = FQuat::Identity;
	TWeakObjectPtr<UAnimSequence> Posed;
	TWeakObjectPtr<class UTDCallOutComponent> BoundCall;

	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Line;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> SlingLine;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> TagLine;
	float OutFor = 0.f;
	bool bLetGo = false;
};
