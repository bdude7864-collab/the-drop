// THE DROP - mission 2.1 "Permit" in a level: runs TD::Mission::Permit (Mission/TDMission21) in the half-collapsed car park and acts on its cues. Four plugs light it
// bay by bay, five ropes go through his hands and on to their pegs, a mast is turned into the wind, a box gets a shelf, and at the table (ATDPlanTable) he plans the way
// down. Placed in L_M2_Permit by unreal/Python/td_ue_permit.py.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission21.h"
#include "TDMissionPermit.generated.h"

class ACameraActor;
class ATDCharacter;
class ATDMissionSpot;
class ATDPerson;
class ATDPlanTable;
class ULightComponent;
class UMaterialInstanceDynamic;
class USoundAttenuation;
class USoundBase;
class UTDTalkComponent;

UCLASS()
class THEDROP_API ATDMissionPermit : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionPermit();

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDPerson> Priya;

	// Where she goes once they have met: up the ramp, and to where she stands on the deck
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<FVector> PriyaWay;

	// Her way round the table to the edge, in the evening. She looks out from there. Empty: she stays where she is.
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<FVector> PriyaOut;

	// Moss: by the van until the table is ready, then beside it
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDPerson> Moss;

	// What he brings: the stove with its flame, the kettle, the biscuits
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> WithMoss;

	// Strip lights and other lamps, and the bay of each (0 to 3; 4: the bulbs over the table, 5: the lamp over the shelf). A static mesh with a material parameter
	// "Glow" and any lights on the same actor.
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> Lamps;

	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<int32> LampBay;

	// which of them only tries
	UPROPERTY(EditAnywhere, Category="Mission")
	int32 BadLamp = INDEX_NONE;

	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<ATDMissionSpot>> Plugs;

	// Five ropes as Mission/TDPlan has them (20, 40, 60, 100, his own): the hand on each, the coil on the floor and the coil on its peg
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<ATDMissionSpot>> Ropes;

	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> Coils;

	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> OnPegs;

	UPROPERTY(EditAnywhere, Category="Mission")
	int32 BadRope = 2;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> CutRope;

	// The mast: lying on the deck, clamped to the parapet, and turned
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> TakeMast;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> SetMast;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> TurnMast;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> MastLies;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> MastStands;

	UPROPERTY(EditAnywhere, Category="Mission", meta=(Units="deg"))
	float WindYaw = 0.f;

	// The box from mission 1.7
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> PutBox;

	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> Box;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDPlanTable> Table;

	// On the wall, if he shows her the tag
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> Proof;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> Seat;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector SeatEye = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector SeatLook = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> Kettle;

	// over its spout, once it sings
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> Steam;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> ClipIn;

	// Deck C's floor, the middle of the line of cones and the way out over the hole
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector EdgeAt = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector EdgeOut = FVector(1.0, 0.0, 0.0);

	// Where water drips from the ceiling
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<FVector> Drips;

	// For TD_M21 auto (his feet), one way after the other with a zero between them: up to the deck, to the edge, to the plugs, to the ropes, to the mast, to the shelf, to the
	// table, to the seat, to where he clips in, and first of all to her.
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<FVector> Way;

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	using EStep = TD::Mission::Permit::Step;

	// A lamp and what makes it one
	struct FLamp
	{
		TArray<TWeakObjectPtr<UMaterialInstanceDynamic>> Skin;
		TArray<TWeakObjectPtr<ULightComponent>> Light;
		TArray<float> SkinFull, LightFull;
		float Since = -1.f;        // s since it was switched on
		float Wait = 0.f;
		int32 Tries = 0;
		bool bBulb = false;
		float Now = -1.f;
	};

	void BindTo(ATDCharacter* Who);
	void HandleOutcome(FName Outcome, AActor* With);
	void HandleSpot(ATDMissionSpot* Spot);
	void HandleHold(ATDMissionSpot* Spot, float Progress);
	void HandleHoldOff(ATDMissionSpot* Spot);
	void HandleAsked(int32 Faults);
	void Act(const TD::Mission::Permit::Cue& Cue, ATDCharacter* Who);
	void Light(int32 Bay, bool bAtOnce);
	void OpenSpots();
	void TickLamps(float DeltaSeconds);
	void TickPriya(const ATDCharacter* Who);
	void TickMoss(float DeltaSeconds, const ATDCharacter* Who);
	void TickMast(ATDCharacter* Who, float DeltaSeconds);
	void TickSeat(ATDCharacter* Who);
	void TickDusk(float DeltaSeconds);
	bool IsUsingPad() const;
	double MastOff() const;
	void Shown(AActor* What, bool bThere) const;
	void Sound(const TCHAR* What, const FVector& At, float Loud = 1.f, float Pitch = 1.f);

	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt) const;
	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = 0.f; }
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	TD::Mission::Permit::Mission Logic;
	EStep LastStep = EStep::Meet;
	bool bStarted = false;

	TWeakObjectPtr<ATDCharacter> BoundTo;
	TWeakObjectPtr<UTDTalkComponent> BoundTalk;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<USoundBase>> Sounds;
	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Fade;
	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> KeepSkins;
	TArray<FLamp> Glows;
	float BadIn = 0.f;             // s until the third tube tries again

	bool bMet = false, bUp = false, bFlaw = false, bCut = false, bHasMast = false, bMast = false, bBox = false, bAsked = false, bSat = false, bOnRope = false, bMossUp = false, bLampOut = false, bLooksOut = false;
	TArray<int32> PlugOrder;       // which plug he put in first, second ..
	int32 Plugged = 0, Checked = 0, Hung = 0, Faults = 1;
	TD::Mission::Permit::Tag Tag = TD::Mission::Permit::Tag::Unknown;
	TSet<TWeakObjectPtr<ATDMissionSpot>> Used;
	TWeakObjectPtr<ATDMissionSpot> Holding;
	int32 PriyaNext = 0, OutNext = 0;
	float MossFor = 0.f;
	float ReadIn = 0.f;
	float VaneIn = 0.f;
	float DripIn = 2.f;
	float Day = 1.f;
	TArray<TPair<TWeakObjectPtr<ULightComponent>, float>> Dusk;

	UPROPERTY(Transient)
	TObjectPtr<ACameraActor> SeatView;
	bool bSeatView = false;

	FString LastPrompt;
	float HomeIn = 0.f;

	bool bAuto = false;
	bool bQuits = false;
	int32 AutoStage = 0;
	int32 AutoShots = 0;
	int32 ShotStage = -1;
	int32 AutoPlace = 0;
	float AutoWait = 0.f;
	float AutoClock = 0.f;
	FVector AutoGoal = FVector::ZeroVector;
	double AutoBest = 0.0;
	float AutoStill = 0.f;
};
