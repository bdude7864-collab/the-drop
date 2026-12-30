// THE DROP - mission 1.8 "Cordon" in a level: runs TD::Mission::Cordon (Mission/TDMission18) on the player's rope, on what he looks at and on the talks, and
// acts on its cues. His own four anchors come out of the wall with the spanner, beside the lowest of them an old bolt lies under mud, somebody pulls on the rope
// when the third is half out, and far down beside the old bolts a light stick is out and now and then is not. Placed in L_M1_Cordon by
// unreal/Python/td_ue_cordon.py.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission18.h"
#include "Rope/TDRopeSolver.h"
#include "TDMissionCordon.generated.h"

class ACameraActor;
class ATDCharacter;
class ATDMissionSpot;
class ATDPerson;
class ATDRopeTestHarness;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class APostProcessVolume;
class UExponentialHeightFogComponent;
class USkyLightComponent;
class UStaticMeshComponent;
class USoundAttenuation;
class USoundBase;
class UTDTalkComponent;

UCLASS()
class THEDROP_API ATDMissionCordon : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionCordon();

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDPerson> Captain;

	// Mr Lyle from the council
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDPerson> Council;

	// Owen Carrick: not there before his lorry is
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDPerson> Boss;

	// What else comes with him: the lorry, his men
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> WithBoss;

	// His own anchors from the lowest to the highest: where he takes them out, and of each the hanger with its nut and the karabiner with its sling
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<ATDMissionSpot>> TakeOut;

	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> Hangers;

	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> Karabiners;

	// the karabiner back into the third of them, while somebody pulls
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> ClipBack;

	// The old bolt beside the lowest, its three pieces of dried mud and the place to wipe
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> Wipe;

	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> Mud;

	// The tag's lettered face and the way it looks, and the same of the eye's upper edge, where it is worn bright: he holds his face close to both
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector TagAt = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector TagOut = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector EyeAt = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector EyeOut = FVector::ZeroVector;

	// from where the rope hangs along the shelf to the lowest anchor (his feet), for TD_M18 auto
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<FVector> Way;

	// and from there to the place from which one looks down
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<FVector> WayOut;

	// the shelf's outer corner, from where one looks down along the wall beside it (his feet)
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector EndAt = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector SecondAt = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector ThirdAt = FVector::ZeroVector;

	// The light stick on its hitch, and the hand on it
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> Stick;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> TakeStick;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> PickUp;

	// Where his rope hangs down on to the shelf: whoever has let go of it there takes it up again
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> Line;

	// The gate's two leaves, open; they swing shut by so many degrees
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> GateLeft;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> GateRight;

	UPROPERTY(EditAnywhere, Category="Mission", meta=(Units="deg"))
	float GateSwing = 95.f;

	// the middle of the gate, and the way out through it
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector GateAt = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector GateOut = FVector(-1.0, 0.0, 0.0);

	UPROPERTY(EditAnywhere, Category="Mission", meta=(Units="cm"))
	float LipZ = 0.f;

	UPROPERTY(EditAnywhere, Category="Mission")
	FBox Shelf = FBox(ForceInit);

	// where he comes to if he falls off the shelf
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector WallAt = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector OutOfWall = FVector(0.0, -1.0, 0.0);

	// How thick the mist is down where the daylight does not reach (fog density); above it is as the level has it.
	UPROPERTY(EditAnywhere, Category="Mission")
	float DeepMist = 0.012f;

	// How far the eye closes down there (exposure bias), where only his lamp lights the rock: with the morning's it burns the pale stone out.
	UPROPERTY(EditAnywhere, Category="Mission")
	float DeepBias = -0.95f;

	// How bright the stick is when it is at its best, lumens.
	UPROPERTY(EditAnywhere, Category="Mission")
	float StickLumens = 60.f;

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	using EStep = TD::Mission::Cordon::Step;

	void BindTo(ATDCharacter* Who);
	void HandleOutcome(FName Outcome, AActor* With);
	void HandleSpot(ATDMissionSpot* Spot);
	void HandleHold(ATDMissionSpot* Spot, float Progress);
	void HandleHoldOff(ATDMissionSpot* Spot);
	void Act(const TD::Mission::Cordon::Cue& Cue, ATDCharacter* Who);
	void ShowParty(bool bThere);
	void OpenSpots();
	void TickEyes(float DeltaSeconds, const ATDCharacter* Who);
	bool Sees(const ATDCharacter* Who, const FVector& At, double Reach, double Degrees) const;
	void TickPull(float DeltaSeconds, ATDCharacter* Who);
	void TickStick(float DeltaSeconds);
	void TickThings(float DeltaSeconds);
	void TickLine(float DeltaSeconds, ATDCharacter* Who);
	void TickMist(const ATDCharacter* Who);
	void LookClose(ATDCharacter* Who, const FVector& At, const FVector& Facing, float Cm, float Seconds);
	void TickClose(float DeltaSeconds, ATDCharacter* Who);
	FVector RopeAnchor() const;
	void TickSafety(float DeltaSeconds, ATDCharacter* Who);
	bool ComeTo(ATDCharacter* Who, const TCHAR* Why);
	bool IsUsingPad() const;
	void Sound(const TCHAR* What, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	void Sound2D(const TCHAR* What, float Loud = 1.f);

	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt) const;
	bool AutoClimb(ATDCharacter* Who, const FVector& LookAt, float ToZ);
	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = 0.f; }
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	TD::Mission::Cordon::Mission Logic;
	EStep LastStep = EStep::List;
	bool bStarted = false;

	TWeakObjectPtr<ATDCharacter> BoundTo;
	TWeakObjectPtr<UTDTalkComponent> BoundTalk;
	TWeakObjectPtr<ATDRopeTestHarness> Harness;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<USoundBase>> Sounds;
	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Fade;
	UPROPERTY(VisibleAnywhere, Category="Mission")
	TObjectPtr<UPointLightComponent> StickGlow;
	// the rope while he is off it
	UPROPERTY(VisibleAnywhere, Category="Mission")
	TObjectPtr<UStaticMeshComponent> Hangs;
	UPROPERTY(Transient)
	TObjectPtr<USkyLightComponent> Sky;
	UPROPERTY(Transient)
	TObjectPtr<UExponentialHeightFogComponent> Air;
	UPROPERTY(Transient)
	TObjectPtr<APostProcessVolume> Exposure;
	float DayBias = 0.f;
	float SkyMist = -1.f;
	float AirThick = 0.f;
	float MistNow = -1.f;
	TD::Rope::RopeSolver Parked;      // as it hung when he last had it, with every edge it lies over
	bool bParked = false;
	float ParkIn = 0.f;
	FVector FootAt = FVector::ZeroVector;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> StickSkin;
	TArray<float> StickFull;

	bool bListed = false, bPaper = false, bHalf = false, bBack = false, bPicked = false, bHasStick = false, bUp = false, bEverDown = false;
	int32 Out = 0;
	int32 MudOff = 0;
	int32 NutTold = 0;             // clicks of the spanner in this hold
	bool bKaraOff = false;
	float TagFor = 0.f, SecondFor = 0.f, ThirdFor = 0.f, UpFor = 0.f;
	TD::Mission::Cordon::Choice Chosen = TD::Mission::Cordon::Choice::None;

	float Pull = 0.f;              // how hard somebody pulls, 0 to 1
	float PullClock = 0.f;
	int32 KnocksLeft = 0;
	float KnockIn = 0.f;
	int32 RingsLeft = 0;
	float RingIn = 0.f;
	float GateFor = -1.f;
	FQuat GateLeftFrom = FQuat::Identity, GateRightFrom = FQuat::Identity;
	bool bEvening = false;
	double StickClock = 0.0;

	FString LastPrompt;
	float HomeIn = 0.f;
	float HomeFor = 0.f;

	FVector SafePlace = FVector::ZeroVector;
	FRotator SafeFacing = FRotator::ZeroRotator;
	float SafeClock = 0.f;
	float DownClock = 0.f;
	bool bFading = false;

	UPROPERTY(Transient)
	TObjectPtr<ACameraActor> Close;
	float CloseFor = 0.f;

	bool bAuto = false;
	bool bQuits = false;
	int32 AutoStage = 0;
	int32 AutoShots = 0;
	int32 ShotStage = -1;
	int32 AutoPlace = 0;           // which of the pictures on the way down, or which place on the shelf, is next
	float AutoWait = 0.f;
	float AutoClock = 0.f;
	FVector AutoGoal = FVector::ZeroVector;      // where the script player walks to, how near he has come, and for how long no nearer
	double AutoBest = 0.0;
	float AutoStill = 0.f;
};
