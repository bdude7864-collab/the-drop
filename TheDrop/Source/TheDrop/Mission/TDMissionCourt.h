// THE DROP - mission 1.3 "Halloran Court" in a level (SPEC_M13_HalloranCourt.md section 6).
// Placed in L_M1_TheCourt by unreal/Python/td_ue_court.py, or spawned on demand in L_M0_RopeLab for testing before the
// level asset exists.
// Console: TD_M13 step | goto <step> | auto
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission13.h"
#include "TDMissionCourt.generated.h"

class AAmbientSound;
class ATDAnchorSpot;
class ATDCallPoint;
class ATDCharacter;
class ATDCourtCreep;
class ATDFlammableZone;
class ATDLiveWire;
class ATDMissionSpot;
class ATDPerson;
class ATDRopeTestHarness;
class ATDStretcherLine;
class USoundBase;
class UTDCallOutComponent;
class UTDTalkComponent;

UCLASS()
class THEDROP_API ATDMissionCourt : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionCourt();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDPerson> Ana;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDMissionSpot> GasCock;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDMissionSpot> FuseBoard;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDMissionSpot> Block;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDMissionSpot> Wardrobe;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDMissionSpot> PullClear;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDMissionSpot> ThrowLine;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDMissionSpot> StrapIn;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDMissionSpot> RideOut;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDFlammableZone> Kitchen;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDLiveWire> Wire;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDStretcherLine> Line;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDCourtCreep> Creep;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<AActor> WardrobeActor;

	// World Z of the torn edges, floor 0 to 5.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TArray<float> FloorZ;

	// World Y of the torn edges, floor 0 to 5, where the player is told to clip on. Empty: the flat's own edge on every floor.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TArray<float> FloorEdgeY;

	// How far "Pull clear" moves Ana: away from the drop, and up onto the open floor.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	FVector PulledClearBy = FVector(0.0, 50.0, 9.0);

	// Ana's flat (2A) bounding box in world space.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	FBox Flat = FBox(ForceInit);

	// Whether Eli may sleep at a camp during this mission (false in 1.1 to 1.3, where people are waiting for him).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	bool bMaySleep = false;

	void Command(const TArray<FString>& Args);

	// Spawns a complete Mission 1.3 vertical test rig in L_M0_RopeLab when no ATDMissionCourt exists in the world.
	static ATDMissionCourt* SpawnTestRig(UWorld* World);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	using EStep = TD::Mission::Court13::Step;

	void DiscoverActors();
	void BindTo(ATDCharacter* Who);
	void Act(const TD::Mission::Court13::Cue& Cue, ATDCharacter* Who);
	void SyncWorldForStep(EStep Step, ATDCharacter* Who);
	void GotoStep(EStep Target, ATDCharacter* Who);

	void HandleOutcome(FName Outcome, AActor* With);
	void HandleSpotUsed(ATDMissionSpot* Spot);
	void HandleWardrobeProgress(ATDMissionSpot* Spot, float Progress01);
	void HandleWardrobeCancelled(ATDMissionSpot* Spot);
	void HandlePullProgress(ATDMissionSpot* Spot, float Progress01);
	bool CheckCanSwitchFuseBoard(ATDCharacter* Who);
	void HandleCalled(FVector At);
	void HandleHeard(ATDCallPoint* Point);
	void HandleStretcherKnocked();
	void HandleStretcherLanded();

	int32 CountSlung(TArray<ATDAnchorSpot*>& Out) const;
	bool IsUsingPad() const;
	bool IsBusy(const ATDCharacter* Who) const;
	float RoofEdgeZ() const;
	FVector AnaPlace() const;
	void TickDummyWatch(float DeltaSeconds, ATDCharacter* Who);
	void TickEdgeWarning(ATDCharacter* Who);
	void TickHissFade(float DeltaSeconds);
	void TickSafety(float DeltaSeconds, ATDCharacter* Who);
	bool ComeTo(ATDCharacter* Who, const TCHAR* Why);

	// TD_M13 auto
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);
	void AutoFace(ATDCharacter* Who, const FVector& Target) const;
	void AutoMoveTo(ATDCharacter* Who, const FVector& StandAt, const FVector& LookAt) const;
	bool AutoStandBy(ATDCharacter* Who, const AActor* At, float Away = 95.f) const;
	bool AutoOverEdge(ATDCharacter* Who) const;
	void AutoShot(const TCHAR* What);
	void AutoUse(ATDCharacter* Who, AActor* Target, const TCHAR* What);
	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoStageClock = 0.f; }
	bool AutoNotYet(bool bDone, float MostSeconds, const TCHAR* What);

	TD::Mission::Court13::Mission Logic;
	EStep LastStep = EStep::Roof;

	UPROPERTY(Transient)
	TArray<TObjectPtr<ATDAnchorSpot>> Anchors;

	UPROPERTY(Transient)
	TObjectPtr<ATDCallPoint> AnaCallPoint;

	UPROPERTY(Transient)
	TObjectPtr<AActor> DummyActor;

	UPROPERTY(Transient)
	TObjectPtr<AActor> RoofAnchor;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> WoodBangSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> KnockPipeSound;

	TWeakObjectPtr<ATDRopeTestHarness> Harness;
	TWeakObjectPtr<UTDTalkComponent> BoundTalk;
	TWeakObjectPtr<UTDCallOutComponent> BoundCall;
	TWeakObjectPtr<ATDCharacter> BoundTo;

	struct FHissSource
	{
		TWeakObjectPtr<class UAudioComponent> Comp;
		float BaseVolume = 0.5f;
	};
	TArray<FHissSource> HissSources;
	float HissFadeElapsed = -1.f;

	FVector WardrobeBaseLoc = FVector::ZeroVector;
	FVector AnaBaseLoc = FVector::ZeroVector;
	float PulledShare = 0.f;          // how far Eli has pulled her: letting go leaves her there
	float WardrobeRestCm = 0.f;       // where the wardrobe lies when nobody holds it: 3 cm up once it has slipped onto the block
	FVector SafeRoofPlace = FVector::ZeroVector;
	FVector SafeFlatPlace = FVector::ZeroVector;
	bool bHaveWardrobeBase = false;
	bool bHaveAnaBase = false;
	bool bEverEnteredFlat = false;

	bool bStarted = false;
	bool bHeardKnocks = false;
	bool bHeardFirstCall = false;
	bool bCalledAny = false;
	bool bCalledFloor5 = false;
	bool bCalledFloor3 = false;
	bool bPendingFloor5Radio = false;
	bool bPendingFloor3Radio = false;
	bool bDummySeen = false;
	float DummyLookClock = 0.f;

	bool bCockShut = false;
	bool bPowerOff = false;
	bool bAnaTalked = false;
	bool bBlockSet = false;
	bool bWardrobeUp = false;
	bool bPulledClear = false;
	bool bLinePulledIn = false;
	bool bSentStretcherComing = false;
	bool bStrappedIn = false;
	bool bStretcherLanded = false;
	bool bRodeOut = false;

	TSet<int32> EdgeWarnedFloors;
	FString LastPrompt;
	float DownClock = 0.f;
	bool bFading = false;

	bool bAuto = false, bQuits = false;           // the second: the scripted run ends the game with itself, instead of going on into 1.4
	int32 AutoStage = 0;
	int32 AutoShots = 0;
	int32 AutoLogged = -1;            // the stage that is in the log already
	float AutoWait = 0.f;
	float AutoStageClock = 0.f;       // since the stage began
};
