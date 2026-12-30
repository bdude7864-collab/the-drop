// THE DROP - mission 1.2 "The Edge" in a level: runs TD::Mission::Edge12::Mission (Mission/TDMission12) on what the player
// has done, switches the spots on in their turn, draws the anchor's two legs and its master point (Mission/TDMasterPoint),
// and says the lines. Placed in L_M1_TheEdge by unreal/Python/td_ue_edge.py; what it does is in
// unreal/Setup/SPEC_M12_TheEdge.md.
// Console: TD_M12 step (where it is), TD_M12 auto (plays itself through the real functions, a TD_Shot at each stage).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission12.h"
#include "TDMissionEdge.generated.h"

class ATDAnchorSpot;
class ATDCharacter;
class ATDMasterPoint;
class ATDMissionSpot;
class ATDPerson;
class ATDRopeTestHarness;
class UTDTalkComponent;

UCLASS()
class THEDROP_API ATDMissionEdge : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionEdge();

	virtual void Tick(float DeltaSeconds) override;

	// The officer in charge, Watch Manager Ruiz.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDPerson> Captain;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDMissionSpot> Kit;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<ATDMissionSpot> Roller;

	// the clean stretch of edge the rope goes over (world)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	FVector LipFrom = FVector(6112.f, -873.f, -21.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	FVector LipTo = FVector(6396.f, -763.f, -19.f);

	// How high over the ground the master point is held while it is tied and leaned on. With nobody pulling on it, it
	// lies on the ground; with somebody on the rope it hangs where the straight legs carry it.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission", meta=(Units="cm"))
	float MasterHeightCm = 55.f;

	// Whether Eli may sleep at a camp during this mission (false in 1.1 to 1.3, where people are waiting for him).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	bool bMaySleep = false;

	// Console, see above.
	void Command(const FString& What, bool bAndQuit = false);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	using EStep = TD::Mission::Edge12::Step;

	void Act(const TD::Mission::Edge12::Cue& Cue, ATDCharacter* Who);
	void Enter(EStep Step, ATDCharacter* Who);
	void SayGo(ATDCharacter* Who);
	void BindTo(ATDCharacter* Who);
	void HandleOutcome(FName Outcome, AActor* With);
	void HandleTalkEnded(AActor* With);
	void HandleSpotUsed(ATDMissionSpot* Spot);
	int32 CountSlung(TArray<ATDAnchorSpot*>& Out) const;
	bool IsUsingPad() const;
	bool IsBusy(const ATDCharacter* Who) const;
	double LipZ() const { return 0.5 * (LipFrom.Z + LipTo.Z); }

	// both ends in hand
	void TickMaster(float DeltaSeconds, ATDCharacter* Who);
	bool TryTie(ATDCharacter* Who, bool bScripted);
	FVector PlaceInFront(const ATDCharacter* Who) const;     // on the ground where the point would be
	double GroundAt(const FVector& At, double Fallback) const;

	// falling: he comes to on the last safe ground he stood on, and the mission goes on
	void TickSafety(float DeltaSeconds, ATDCharacter* Who);
	bool ComeTo(ATDCharacter* Who, const TCHAR* Why);

	// TD_M12 auto
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);
	bool AutoStand(ATDCharacter* Who, const FVector& Target, double Distance, const FVector& Prefer);
	void AutoFace(ATDCharacter* Who, const FVector& Target) const;
	void AutoShot(const TCHAR* What);
	void AutoUse(ATDCharacter* Who, AActor* Target, const TCHAR* What);
	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; }

	TD::Mission::Edge12::Mission Logic;
	EStep LastStep = EStep::Arrive;

	UPROPERTY(Transient)
	TObjectPtr<ATDMasterPoint> Master;

	UPROPERTY(Transient)
	TArray<TObjectPtr<ATDAnchorSpot>> Anchors;

	TWeakObjectPtr<ATDRopeTestHarness> Harness;
	TWeakObjectPtr<UTDTalkComponent> BoundTalk;
	TWeakObjectPtr<ATDCharacter> BoundTo;

	bool bStarted = false;
	bool bKitOffered = false;
	bool bGoTalk = false;        // her word has begun, face to face
	bool bGoRadio = false;       // or over the radio
	bool bGoSaid = false;
	float GoClock = 0.f;
	FString LastPrompt;

	TD::Mission::MasterCheck Check;
	TD::Mission::Reason LastWhy = TD::Mission::Reason::None;
	float LineIn = 0.f;
	FVector FistA = FVector::ZeroVector;
	FVector FistB = FVector::ZeroVector;

	FVector SafePlace = FVector::ZeroVector;
	FRotator SafeFacing = FRotator::ZeroRotator;
	float SafeClock = 0.f;
	float DownClock = 0.f;
	bool bFading = false;

	bool bAuto = false, bQuits = false;           // the second: the scripted run ends the game with itself, instead of going on into 1.3
	int32 AutoStage = 0;
	int32 AutoShots = 0;
	float AutoWait = 0.f;
	float AutoStageClock = 0.f;
};
