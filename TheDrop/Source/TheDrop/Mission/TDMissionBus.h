// THE DROP - mission 1.4 "Bus 41" in a level: runs TD::Mission::Bus41::Mission (Mission/TDMission14) on what the player has done and works the
// bus (World/TDBusShift), the stones (World/TDRockfallZone), the haul (Rope/TDHaulRig) and the three passengers (Mission/TDCasualty). Placed in
// L_M1_Bus41 by unreal/Python/td_ue_bus41.py; what it does is in unreal/Setup/SPEC_M14_Bus41.md.
// Console: TD_M14 step (where it is) | goto <word over down shelf look rig free haul1 joyce callum bell up> | auto (plays itself through the
// real functions, a picture at each stage).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission14.h"
#include "TDMissionBus.generated.h"

class ATDBusShift;
class ATDCasualty;
class ATDCharacter;
class ATDHaulRig;
class ATDMissionSpot;
class ATDPerson;
class ATDRockfallZone;
class ATDRopeTestHarness;
class ATDSqueeze;
class UAudioComponent;
class UTDTalkComponent;

UCLASS()
class THEDROP_API ATDMissionBus : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionBus();

	// the foot of the piece of road that leads up to the slab under the back window (for TD_M14 auto feet)
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector StepFoot = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="People")
	TObjectPtr<ATDPerson> Captain;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="People")
	TObjectPtr<ATDCasualty> CallumState;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="People")
	TObjectPtr<ATDCasualty> JoyceState;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="People")
	TObjectPtr<ATDCasualty> GarethState;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDHaulRig> Rig;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDRockfallZone> WallZone;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDRockfallZone> ShelfZone;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDBusShift> Bus;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDSqueeze> BackWindow;

	// The driver's seat: it jumps back when its lever gives.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<AActor> DriverSeat;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spots")
	TObjectPtr<ATDMissionSpot> FreeSeat;

	// The empty stretcher at the wall: he takes it in.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spots")
	TObjectPtr<ATDMissionSpot> Carry;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spots")
	TObjectPtr<ATDMissionSpot> StrapGareth;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spots")
	TObjectPtr<ATDMissionSpot> StrapJoyce;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spots")
	TObjectPtr<ATDMissionSpot> Winch;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Spots")
	TObjectPtr<ATDMissionSpot> RideUp;

	// Where he stands on the shelf (world), and the height of the edge.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Places")
	FBox Shelf = FBox(FVector(-1.0), FVector(1.0));

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Places")
	float LipZ = -20.f;

	// The ways of the stretcher (see ATDHaulRig::Line), what is in it and where it gets caught.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Places")
	TArray<FVector> LineGareth;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Places")
	TArray<FVector> LineJoyce;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Places")
	int32 GarethInBus = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Places")
	int32 JoyceInBus = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Places")
	TArray<float> SnagsGareth;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Places")
	float KgGareth = 98.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Places")
	float KgJoyce = 71.f;

	// Where his feet are when he has brought the stretcher in, in the bus's own frame (cm); he looks forward and down.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Places")
	FVector BesideGareth = FVector(125.0, 0.0, 38.0);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Places")
	FVector BesideJoyce = FVector(-75.0, 0.0, 38.0);

	// Whether Eli may sleep at a camp during this mission: three people wait for him.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	bool bMaySleep = false;

	// Console, see above.
	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	using EStep = TD::Mission::Bus41::Step;

	void Act(const TD::Mission::Bus41::Cue& Cue, ATDCharacter* Who);
	void Enter(EStep Step);
	void SyncSpots();
	void BindTo(ATDCharacter* Who);
	void HandleOutcome(FName Outcome, AActor* With);
	void HandleTalkEnded(AActor* With);
	void HandleSpot(ATDMissionSpot* Spot);
	void HandleBand(ATDCasualty* On, int32 Band);
	void HandleRig(ATDHaulRig* On);          // rigged, arrived
	void HandleUp(ATDHaulRig* On);
	void HandleGone() { bBusGone = true; }
	ATDPerson* PersonOf(const ATDCasualty* State) const;
	void Say(const TCHAR* Row) const;
	void SayTalk(const FString& Row, ATDCharacter* Who);
	void Hide(ATDPerson* Whom);
	bool IsUsingPad() const;
	bool IsBusy(const ATDCharacter* Who) const;
	FVector InBus(const FVector& At) const;  // cm in its frame

	// black, something happens, and back
	void Cut(float In, float Hold, float Out, TFunction<void()> Middle, const TCHAR* Sound = nullptr);
	void TickCut(float DeltaSeconds, ATDCharacter* Who);
	void PutBeside(const FVector& Feet, const FVector& LookAt);

	void TickSafety(float DeltaSeconds, ATDCharacter* Who);
	bool ComeTo(ATDCharacter* Who, const TCHAR* Why);

	void GoTo(EStep Step, ATDCharacter* Who);
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);
	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	bool AutoUse(ATDCharacter* Who, AActor* Target, const TCHAR* What);
	void AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt);
	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = 0.f; }
	// TD_M14 auto feet: he walks there on his own feet, through the back window where it lies between; where he gets stuck the log says so
	void AutoWay(ATDCharacter* Who, const FVector& Feet);
	void AutoWalk(float DeltaSeconds, ATDCharacter* Who);

	TD::Mission::Bus41::Mission Logic;
	EStep LastStep = EStep::Word;
	bool bStarted = false;

	TWeakObjectPtr<ATDRopeTestHarness> Harness;
	TWeakObjectPtr<UTDTalkComponent> BoundTalk;
	TWeakObjectPtr<ATDCharacter> BoundTo;
	FString LastPrompt;

	bool bGoSaid = false;
	bool bPaneOut = false;
	bool bSeatFree = false;
	bool bGarethIn = false;
	bool bGarethUp = false;
	bool bJoyceTalked = false;
	bool bJoyceIn = false;
	bool bJoyceUp = false;
	bool bCallumUp = false;
	bool bBusGone = false;
	bool bCalled = false;
	bool bEverOnShelf = false;
	bool bHelps = false;             // Callum pulls with his good arm
	float OnShelfFor = 0.f;
	float ToldIn = -1.f;             // s until Ruiz says what is wrong with a band
	FName ToldRow;
	float HomeIn = -1.f;             // s until the home screen
	float HomeFor = 0.f;

	FVector SafePlace = FVector::ZeroVector;
	FRotator SafeFacing = FRotator::ZeroRotator;
	float SafeClock = 0.f;
	float DownClock = 0.f;
	bool bFading = false;

	int32 CutPhase = 0;              // 0 none, 1 going black, 2 black, 3 coming back
	float CutFor = 0.f;
	float CutIn = 0.f, CutHold = 0.f, CutOut = 0.f;
	TFunction<void()> CutMiddle;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> CutSound;

	bool bAuto = false;
	bool bQuits = false;             // TD_M14 auto quit: the game closes when it is through
	bool bOnFeet = false;
	struct FAutoLeg { FVector At = FVector::ZeroVector; bool bThenWindow = false; };
	TArray<FAutoLeg> Legs;
	FVector LegsLook = FVector::ZeroVector;
	double LegBest = 1.0e9;
	float LegStill = 0.f;
	float LegsFor = 0.f;
	float LegClimb = -1.f;           // how long he has been in the window, or -1
	bool bLegWasIn = false;
	int32 AutoStage = 0;
	TWeakObjectPtr<AActor> AutoLooked;
	int32 AutoShots = 0;
	float AutoWait = 0.f;
	float AutoClock = 0.f;
	float AutoHaulShot = 0.f;
};
