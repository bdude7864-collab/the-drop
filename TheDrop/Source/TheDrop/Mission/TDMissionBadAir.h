// THE DROP - mission 2.5 "Bad Air" in a level: the door that knocks, the drift behind it, the air that lies in its dip, and the woman who knelt down in it. What it wants and says is in
// TDMission25 (plain, tested), how the air behaves in World/TDDamp, how he breathes in Body/TDLungs. The actor stands at the old street's zero, x along the boards; the drift's middle
// line is Way, a point every 25 cm (unreal/Setup/M25_Drift.json), and every place in it is given in metres along that line from the door.
//   TD_M25 step | goto <step> | auto [quit] [from <stage>] | air <level in m>
#pragma once

#include "CoreMinimal.h"
#include "Body/TDLungs.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission25.h"
#include "World/TDDamp.h"
#include "TDMissionBadAir.generated.h"

class ATDCharacter;
class ATDMissionSpot;
class ATDPerson;
class UAnimSequence;
class UAudioComponent;
class UMaterialInterface;
class UPointLightComponent;
class USoundAttenuation;
class USoundBase;
class USplineMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDMissionBadAir : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionBadAir();

	UPROPERTY(EditAnywhere, Category="Mission") TArray<FVector> Way;                               // m: s, q, u of the floor's middle, every 25 cm from the door on
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UAnimSequence> HerLie;                   // stretched out; the actor turns her on her side
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UAnimSequence> HerSit;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UAnimSequence> HerStand;

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Door;                            // in the wall in the yard; its pivot is the hinge
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> ReadSpots;       // the meter: high, low
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> WedgeSpot;               // out
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> ShutSpot;                // and in again
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> BoltSpots;       // two to look at; the third is what is written by it

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> PullSpot;                // goes with her

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Fan;                             // its blades hang on it
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> FanBlades;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> FanSpot;                 // in the yard
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> FanPlaceSpot;            // in good air
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> SwitchSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> DuctSpot;                // take its end
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> DuctEndSpot;             // lay it down in the dip
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> DuctEnd;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UStaticMesh> DuctFlat;                   // 2 m, along +y
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UStaticMesh> DuctFull;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UStaticMesh> DuctGoing;                  // full at its start, flat at its end: the length that is just filling
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UStaticMesh> DuctNeck;                   // from the fan's collar to where the first length begins; it stands like the fan
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UStaticMesh> DuctNeckFlat;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UStaticMesh> DuctEndFlat;                // DuctEnd's mesh while no air comes
	UPROPERTY(EditAnywhere, Category="Mission") float FanAt = 1.9f;                                 // m along the drift
	UPROPERTY(EditAnywhere, Category="Mission") float DuctTo = 25.2f;
	UPROPERTY(EditAnywhere, Category="Mission") float DuctSide = -0.56f;                            // m, left of the middle

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> FarDoor;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> FarDoorSpot;

	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> StubSpots;       // the last one stands lowest
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> Stubs;
	UPROPERTY(EditAnywhere, Category="Mission") FVector Wick = FVector(0.0, 6.0, 7.6);              // cm, in the stub's own space
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UMaterialInterface> FlameGlow;

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> BoxSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> BoxLid;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> WinzeSpot;
	UPROPERTY(EditAnywhere, Category="Mission") FVector WinzeAt = FVector::ZeroVector;

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	using EStep = TD::Mission::BadAir::Step;

	struct FFlame
	{
		bool bBurns = false;
		float Dies = 0.f;                                      // s that it still has, if there is nothing for it to burn on
		float Size = 0.f;
		float Lives = 0.f;                                     // s that it has burnt by itself
	};

	void BindTo(ATDCharacter* Who);
	void HandleSpot(ATDMissionSpot* Spot);
	void HandleHold(ATDMissionSpot* Spot, float Progress);
	void HandleHoldOff(ATDMissionSpot* Spot);
	void OpenSpots();
	void Act(const TD::Mission::BadAir::Cue& Cue, ATDCharacter* Who);
	void Shown(AActor* What, bool bThere) const;
	void Sound(const TCHAR* Path, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	USoundBase* Load(const TCHAR* Path);
	FVector Here(const FVector& Metres) const { return GetActorTransform().TransformPosition(Metres * 100.0); }
	// T metres into the drift, Right of its middle, Up over its floor; in metres, in the street's frame
	FVector Place(double T, double Right = 0.0, double Up = 0.0) const;
	FVector Forward(double T) const;                          // a unit vector in the same frame, along the drift
	double AlongOf(const FVector& Metres) const;               // below 0: in the yard
	double Over(double WorldZ) const;                          // m over the drift's deepest point
	void Lies(bool bFirst);
	void ResetDown(ATDCharacter* Who);
	void Goes(ATDCharacter* Who, double T, double YawAlong);
	void TickHer(float DeltaSeconds, ATDCharacter* Who);
	void TickPull(float DeltaSeconds, ATDCharacter* Who);
	void TickAir(float DeltaSeconds, ATDCharacter* Who);
	void TickFlames(float DeltaSeconds);
	void TickDoors(float DeltaSeconds);
	void TickFan(float DeltaSeconds);
	bool IsUsingPad() const;

	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = -Wait; AutoPlace = 0; }
	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	TD::Mission::BadAir::Mission Logic;
	TD::World::Damp Air;
	TD::Body::Lungs Lungs;
	EStep LastStep = EStep::Knock;
	bool bStarted = false, bMeter = true;
	double Deepest = 0.0;                                      // m, in the street's frame
	double At = -10.0;                                         // where he is

	int32 Read = 0, Looked = 0, Breaths = 0, Gasps = 0;
	bool bDoor = false, bFarDoor = false, bShut = false;
	float DoorA = 0.f, DoorTo = 0.f, FarA = 0.f, FarTo = 0.f, DoorWas = 0.f, FarWas = 0.f, Rattle = 0.f, KnockIn = 2.5f;
	int32 KnocksLeft = 0;

	TArray<double> HerWay;                                     // where she still goes to, m along the drift
	double HerT = 0.0;
	float HerLeft = 0.f, Asleep = 0.f, AsleepTo = 0.f;
	bool bSheLies = false, bSheIsUp = false, bSheReads = false, bSheFollows = false;
	bool bPulls = false, bWasPulling = false;
	float PullClock = 0.f, PullSeen = -1.f;
	double HimT = 0.0;

	bool bHasFan = false, bFanStands = false, bHasEnd = false, bDuct = false, bRuns = false, bOneWentOut = false, bLine = false, bBox = false, bWinze = false;
	float FanFor = 0.f, FanTurn = 0.f, Blown = 0.f, LidA = 0.f, StoneIn = -1.f;
	double Laid = 0.0;
	TArray<FFlame> Flames;
	float HomeIn = 0.f;
	FString LastPrompt;
	TWeakObjectPtr<ATDCharacter> BoundTo;
	TSet<TWeakObjectPtr<ATDMissionSpot>> Used;

	UPROPERTY(Transient) TArray<TObjectPtr<USplineMeshComponent>> FlatParts;
	UPROPERTY(Transient) TArray<TObjectPtr<USplineMeshComponent>> FullParts;
	UPROPERTY(Transient) TObjectPtr<USplineMeshComponent> Going;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Neck;
	UPROPERTY(Transient) TObjectPtr<UStaticMesh> DuctEndFull;
	int32 GoingAt = -1;
	USplineMeshComponent* Length(UStaticMesh* Of);
	void LayLength(USplineMeshComponent* P, int32 I, double Sway) const;
	void StandAt(AActor* What, double T) const;                // on the floor at the duct's side, +y down the drift
	void TickDuct(float DeltaSeconds);
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> FlameShapes;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> FlameLights;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundBase>> Heard;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Fade;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> FanSound;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> BreathSound;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> HeartSound;

	bool bAuto = false, bQuits = false;
	int32 AutoStage = 0, AutoShots = 0, AutoPlace = 0;
	float AutoWait = 0.f, AutoClock = 0.f, AutoStill = 0.f;
	double AutoBest = 0.0;
	FVector AutoGoal = FVector::ZeroVector;
};
