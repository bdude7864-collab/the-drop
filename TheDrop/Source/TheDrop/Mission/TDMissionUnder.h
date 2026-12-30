// THE DROP - mission 2.3 "Under the Pavement" in a level: Eli drops a stone into the crack, ties a rope to two things that hold, opens the road and goes down through it
// onto the boards of an older street. What happens when is decided by Mission/TDMission23 (tested offline); this actor tells it what he does and shows what follows.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission23.h"
#include "TDMissionUnder.generated.h"

class ATDCharacter;
class ATDMissionSpot;
class ATDPerson;
class ATDRopeTestHarness;
class UBoxComponent;
class UInstancedStaticMeshComponent;
class USoundAttenuation;
class USoundBase;

UCLASS()
class THEDROP_API ATDMissionUnder : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionUnder();

	// Above: the middle of the opening on the road, and where the two ropes meet over it
	UPROPERTY(EditAnywhere, Category="Mission") FVector OpenAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission") FVector AnchorAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> StoneSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Stone;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> RopeSpots;     // 20, 30, 50 m
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> RopeThings;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> TieSpots;      // lamp post, beam's end, car
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> TieRopes;              // what one sees once it is tied there
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> BeamEnd;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Car;
	UPROPERTY(EditAnywhere, Category="Mission") FVector CarRolls = FVector::ZeroVector;           // how far it comes along
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> BrickSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Brick;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> SlabSpots;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> SlabThings;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> ClipSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Guard;                         // nobody walks into the hole without a rope
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> WipeSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> BeamMud;

	// Below: the boards under the opening (their top), and which way they run
	UPROPERTY(EditAnywhere, Category="Boards") FVector BoardsAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Boards") float BoardsYaw = 0.f;
	UPROPERTY(EditAnywhere, Category="Boards") int32 BoardsBehind = 24;                           // that lie behind that place
	UPROPERTY(EditAnywhere, Category="Boards") int32 BoardsAhead = 200;
	UPROPERTY(EditAnywhere, Category="Boards") TArray<TObjectPtr<UStaticMesh>> WholeBoards;
	UPROPERTY(EditAnywhere, Category="Boards") TArray<TObjectPtr<UStaticMesh>> RottenBoards;
	UPROPERTY(EditAnywhere, Category="Boards") TObjectPtr<UStaticMesh> BoardHole;                 // one a foot has gone through, at +45 cm
	UPROPERTY(EditAnywhere, Category="Boards") FVector BoardScale = FVector::OneVector;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> SignSpots;     // shop, street, notice
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> SignMuds;

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> LampSpot;            // the old street lamp takes their lantern
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> LampThings;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerEdge = FVector::ZeroVector;            // where she kneels and reads the layers
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerFoot = FVector::ZeroVector;            // on the boards

	// For the script player: ways between places, separated by zero vectors
	UPROPERTY(EditAnywhere, Category="Mission") TArray<FVector> Way;

	void Command(const TArray<FString>& Args);

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	using EStep = TD::Mission::Under::Step;

	struct FFalls
	{
		TWeakObjectPtr<AActor> What;
		FTransform From;
		FVector Middle = FVector::ZeroVector;
		FVector Turns = FVector::ZeroVector;      // degrees a second
		float For = 0.f;
	};

	void BindTo(ATDCharacter* Who);
	void HandleSpot(ATDMissionSpot* Spot);
	void UseTie(int32 I);
	void NameTie(int32 I) const;
	void OpenSpots(const ATDCharacter* Who);
	void Drop(AActor* What, float Spin);
	void TickFalling(float DeltaSeconds);
	void TickBoards(ATDCharacter* Who, float DeltaSeconds);
	void TickOver(ATDCharacter* Who, float DeltaSeconds);
	void TickHer(const ATDCharacter* Who, float DeltaSeconds);
	void PitAway();
	void Act(const TD::Mission::Under::Cue& Cue, ATDCharacter* Who);
	void Shown(AActor* What, bool bThere) const;
	void Sound(const TCHAR* Path, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	bool IsUsingPad() const;
	void LayBoards();
	FTransform BoardAt(int32 Board) const;
	FVector OnBoards(double Along, double Across) const;      // metres, on their top

	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = 0.f; AutoPlace = 0; }
	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	UPROPERTY(VisibleAnywhere, Category="Boards") TArray<TObjectPtr<UInstancedStaticMeshComponent>> Laid;
	UPROPERTY(VisibleAnywhere, Category="Boards") TObjectPtr<UBoxComponent> Ground;

	TD::Mission::Under::Mission Logic;
	TD::Mission::Knock::Set Ties{TD::Mission::Under::Things()};
	TD::Mission::Boards::Walk Boards;
	EStep LastStep = EStep::Morning;
	bool bStarted = false, bBeamHit = false, bBeamGone = false, bCarRolled = false, bWiped = false, bComes = false, bDown = false, bWasClipped = false, bLamp = false;
	bool bRead[TD::Mission::Under::Signs] = {false, false, false};
	int32 Stones = 0, RopeTaken = -1, Opened = 0, Through = 0;
	float StuckFor = 0.f, ComesFor = 0.f, HomeIn = 0.f, CarFor = -1.f;
	float OverFor = -1.f;                                     // s since he sat down on the edge, or began to climb out
	bool bOut = false;
	int32 Overs = 0;
	float PitIn = 0.f;                                        // s until he looks again whether the pit's walls have streamed in
	int32 PitGone = 0;
	bool bDarkEye = false;
	FVector OverFrom = FVector::ZeroVector, OverTo = FVector::ZeroVector, RoadAt = FVector::ZeroVector;
	double Walked = 0.0;
	FVector StepWas = FVector::ZeroVector, CarWas = FVector::ZeroVector;
	TMap<int32, FIntPoint> WhichBoard;                        // board: component, instance
	TArray<FFalls> Falling;
	FString LastPrompt;
	TWeakObjectPtr<ATDCharacter> BoundTo;
	TSet<TWeakObjectPtr<ATDMissionSpot>> Used;

	UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundBase>> Heard;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Fade;

	bool bAuto = false, bQuits = false, bAutoShort = false;   // short: first the rope that does not reach
	int32 AutoStage = 0, AutoShots = 0, AutoPlace = 0;
	float AutoWait = 0.f, AutoClock = 0.f, AutoStill = 0.f;
	double AutoBest = 0.0;
	FVector AutoGoal = FVector::ZeroVector;
};
