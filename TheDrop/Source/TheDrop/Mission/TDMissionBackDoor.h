// THE DROP - mission 3.1 "The Back Door" in its level: the crypt, a hundred and eighteen metres of shaft, the landing. What it wants and says is in TDMission31, the stone in TDDropStone,
// what a hammer and a drill tell in TDSounding, the wind in TDShaftBreath (all plain, tested). The rope, the point and the rebelay are the ones of the earlier missions.
// Places are metres in the actor's own frame: the middle of the shaft's mouth on the crypt floor, x to the altar, y to the south, z up (unreal/Setup/SPEC_M31_TheBackDoor.md).
//   TD_M31 step | goto <step> | auto [quit] [clean] [stay]
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission31.h"
#include "Mission/TDShaftBreath.h"
#include "Rope/TDSounding.h"
#include "TDMissionBackDoor.generated.h"

class ATDAnchorSpot;
class ATDCharacter;
class ATDMasterPoint;
class ATDMissionSpot;
class ATDPerson;
class ATDRopeTestHarness;
class STextBlock;
class SWidget;
class UAnimSequence;
class UAudioComponent;
class UDecalComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class USoundAttenuation;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDMissionBackDoor : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionBackDoor();

	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<ATDPerson> Ruiz;
	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<ATDPerson> Moss;
	UPROPERTY(EditAnywhere, Category="People") FVector RuizChecks = FVector(-1.7, 0.75, 0.0);

	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<AActor> PlateA;                            // the halves turn about their own origin, on the hinge
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<AActor> PlateB;
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<AActor> Bar;
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<AActor> Paper;                             // the strip that stands up: origin at its foot
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<AActor> Carpet;
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<AActor> TombSling;
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<ATDMissionSpot> RingSpot;
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<ATDMissionSpot> StoneSpot;
	UPROPERTY(EditAnywhere, Category="Crypt") TArray<TObjectPtr<ATDMissionSpot>> KnockSpots;        // beam, ring, cracked pillar, pillar, tomb
	UPROPERTY(EditAnywhere, Category="Crypt") TArray<TObjectPtr<ATDMissionSpot>> SlingSpots;        // the same five
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<ATDAnchorSpot> PillarAnchor;
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<ATDAnchorSpot> TombAnchor;
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<ATDMissionSpot> PointSpot;
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<ATDMissionSpot> PadSpot;
	UPROPERTY(EditAnywhere, Category="Crypt") FVector Point = FVector(-1.35, -0.45, 0.0);
	UPROPERTY(EditAnywhere, Category="Crypt") FVector Lip = FVector(-0.74, -0.25, 0.14);

	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<ATDMissionSpot> AcrossSpot;
	UPROPERTY(EditAnywhere, Category="Shaft") TArray<TObjectPtr<ATDMissionSpot>> TapSpots;          // hollow, good, shaken under the lining; good, shaken in the refuge
	UPROPERTY(EditAnywhere, Category="Shaft") TArray<TObjectPtr<ATDMissionSpot>> WorkSpots;         // the same five: drill, then the bolt
	UPROPERTY(EditAnywhere, Category="Shaft") TArray<TObjectPtr<AActor>> Bolts;                     // the same five: forward is out of the rock
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<AActor> Soot;                              // over her nought
	UPROPERTY(EditAnywhere, Category="Shaft") TArray<TObjectPtr<AActor>> Beams;                     // the loose ones, from the top
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<ATDMissionSpot> StandSpot;                 // on one of them
	UPROPERTY(EditAnywhere, Category="Shaft") int32 StandsOn = 2;
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<ATDMissionSpot> HoleSpot;
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<ATDMissionSpot> OverSpot;
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<ATDMissionSpot> OutSpot;
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<ATDMissionSpot> BoardSpot;
	UPROPERTY(EditAnywhere, Category="Shaft") FVector Across = FVector(0.80, 0.12, -18.3);          // his feet, when he holds on under the lining
	UPROPERTY(EditAnywhere, Category="Shaft") FVector InHole = FVector(2.42, 0.0, -73.0);

	UPROPERTY(EditAnywhere, Category="Tools") TObjectPtr<AActor> Hammer;                            // origin in the fist, the striking face to +x, 22 cm up
	UPROPERTY(EditAnywhere, Category="Tools") TObjectPtr<AActor> Drill;                             // origin at the tip of the bit, which points to +x
	UPROPERTY(EditAnywhere, Category="Tools") TObjectPtr<UStaticMesh> Tissue;                       // origin at its foot, 14 cm up
	UPROPERTY(EditAnywhere, Category="Tools") TObjectPtr<UMaterialInterface> DustPaint;             // a decal: Colour, Amount, Grain
	UPROPERTY(EditAnywhere, Category="Tools") TObjectPtr<UStaticMesh> GrainMesh;
	UPROPERTY(EditAnywhere, Category="Tools") TObjectPtr<UMaterialInterface> GrainPaint;            // colour from the instance

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

protected:
	virtual void BeginPlay() override;

private:
	using EStep = TD::Mission::BackDoor::Step;
	using EWind = TD::Mission::ShaftBreath::Phase;

	struct FHole                                                  // one place in the rock
	{
		TD::Rope::Drilling Bit;
		TD::Rope::Stuff Of = TD::Rope::Stuff::Rock;
		bool bTapped = false, bBegun = false, bBolt = false, bOut = false;
	};
	struct FGrain
	{
		FVector At, V;
		float Left = 0.f, Size = 0.1f;
		FLinearColor Colour;
	};

	void BindTo(ATDCharacter* Who);
	void HandleSpot(ATDMissionSpot* Spot);
	void OpenSpots(const ATDCharacter* Who);
	void Act(const TD::Mission::BackDoor::Cue& Cue, ATDCharacter* Who);
	void Shown(AActor* What, bool bThere) const;
	void Sound(const TCHAR* Path, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	void Loop(FName Name, const FVector& At, float Volume, float Pitch = 1.f);
	USoundBase* Load(const TCHAR* Path);
	FVector Here(const FVector& M) const { return GetActorTransform().TransformPosition(M * 100.0); }
	FVector Local(const FVector& World) const { return GetActorTransform().InverseTransformPosition(World) / 100.0; }
	void Goes(ATDCharacter* Who, const FVector& Metres, const FVector& LooksAt) const;
	void Fade(float From, float To, float Seconds, bool bHold);
	void Card(const FString& Text);
	bool IsUsingPad() const;
	ATDRopeTestHarness* Harness() const;

	void Knock(const FVector& At, const FVector& From, TD::Rope::Stuff On, TFunction<void()> Then);      // Then: when it has hit
	void Bend(UStaticMeshComponent* Which, double Exposed, double Yaw) const;
	void TickPlate(float DeltaSeconds);
	void TickStone(float DeltaSeconds, ATDCharacter* Who);
	void TickTools(float DeltaSeconds, ATDCharacter* Who);
	void TickHoles(float DeltaSeconds, ATDCharacter* Who);
	void TickRope(float DeltaSeconds, ATDCharacter* Who);
	void TickBeams(float DeltaSeconds, ATDCharacter* Who);
	void TickWind(float DeltaSeconds, ATDCharacter* Who);
	void TickGrains(float DeltaSeconds);
	void Throw(const FVector& At, const FVector& Out, const TD::Rope::Dust& Of, int32 Count);
	void SwingTo(ATDCharacter* Who, const FVector& Feet, float Seconds);
	void LetsGo(ATDCharacter* Who);
	void OnRopeAt(ATDCharacter* Who, const FVector& Feet, const FVector& Anchor, const FVector& LooksAt);
	FVector EyeOf(int32 Hole) const;                              // of the hanger of that bolt, world
	void Drop(int32 Beam);
	void Rig();

	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = -Wait; AutoPlace = 0; }
	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	TD::Mission::BackDoor::Mission Logic;
	TD::Mission::ShaftBreath Breath;
	TArray<int32> Blows;                                          // which of the beams the breath's own list means
	EStep LastStep = EStep::Crypt;
	bool bStarted = false;
	FVector Him = FVector::ZeroVector;                            // his feet, m
	FString LastPrompt;
	TWeakObjectPtr<ATDCharacter> BoundTo;
	TSet<TWeakObjectPtr<ATDMissionSpot>> Used;

	bool bPlate = false, bCounting = false, bLanded = false, bCount = false, bPoint = false, bPad = false, bChecks = false, bChecked = false, bAcross = false, bSecond = false, bInHole = false, bStruck = false, bFell = false,
		bBoard = false, bWasRope = false;
	float Opens = 0.f, StoneFor = 0.f, CheckFor = 0.f, WipeFor = -1.f;
	int32 Counts = 0, Knocked = 0, Tied = 0, Refused = 0, Pulled = 0, Leaned = 0, Passed = 0, Drilled = -1;
	TArray<FHole> Holes;
	double Battery = 60.0;

	bool bSwings = false, bHolds = false;
	FVector SwingFrom = FVector::ZeroVector, SwingGoal = FVector::ZeroVector;
	float SwingFor = 0.f, SwingTakes = 1.f, PullsAway = 0.f;
	bool bPalm = false;                          // his left hand lies on the wall
	float PalmIn = 0.f;
	FVector PalmFrom = FVector::ZeroVector;      // where he was when he laid it there
	void LaysHand(float DeltaSeconds, ATDCharacter* Who);

	TArray<FVector> BeamHome;
	TArray<float> BeamFalls;                                      // s since he leaned on it; negative: it lies there
	float LastPast = 99.f;

	float HammerFor = -1.f;
	FVector HammerAt = FVector::ZeroVector, HammerFrom = FVector::ZeroVector, HammerInto = FVector::ForwardVector;
	TD::Rope::Stuff HammerOn = {};
	TFunction<void()> HammerThen;
	int32 HammerBlows = 0;
	void Swings(float DeltaSeconds, ATDCharacter* Who);
	TArray<FGrain> Grains;

	float DarkFor = -1.f, HomeIn = 0.f;
	TSharedPtr<SWidget> CardWidget;
	TSharedPtr<STextBlock> CardText;

	UPROPERTY(Transient) TObjectPtr<ATDMasterPoint> Master;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Strip;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Crumbs;
	UPROPERTY(Transient) TArray<TObjectPtr<UDecalComponent>> Streaks;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> StreakPaint;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundBase>> Heard;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Fades;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAudioComponent>> Loops;

	bool bAuto = false, bQuits = false, bAutoClean = false, bAutoStays = false;
	int32 AutoStage = 0, AutoShots = 0, AutoPlace = 0;
	float AutoWait = 0.f, AutoClock = 0.f, AutoStill = 0.f, SnapIn = 0.f;
	FVector AutoGoal = FVector::ZeroVector;
	double AutoBest = 0.0;
};
