// THE DROP - what every mission's actor needs, once: the player and where he stands in the mission's frame, sounds, lines, help texts, black and white cards, spots that open and shut, and
// an automatic player that looks, walks and uses things. A mission derives from it and says only what is its own. Used from mission 3.2 on. Places are metres in the actor's frame.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMissionSpot.h"      // UsedUp needs the whole class: the packaged game compiles every file by itself
#include "TDMissionStage.generated.h"

class ATDCharacter;
class ATDPerson;
class ATDRopeTestHarness;
class STextBlock;
class SWidget;
class UAudioComponent;
class USoundAttenuation;
class USoundBase;

class UDecalComponent;
class UMaterialInterface;
class UTDHeadMotionComponent;
UCLASS(Abstract)
class THEDROP_API ATDMissionStage : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionStage();

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	// The console: step | goto <step> | auto [words]
	void Command(const TArray<FString>& Args);

	UPROPERTY(EditAnywhere, Category="Mission") FString NextPlace;      // the level in which the same mission goes on; empty: what comes next is the next mission of the row

protected:
	virtual void BeginPlay() override;

	// ---- what the mission itself does
	virtual void Bound(ATDCharacter* /*Who*/) {}                                       // there is a player, or another one than before
	virtual void TickStage(float /*DeltaSeconds*/, ATDCharacter* /*Who*/) {}
	virtual void HandleSpot(ATDMissionSpot* /*Spot*/) {}
	virtual FString Tells() const { return FString(); }                               // for "step"
	virtual bool GoesTo(const FString& /*Step*/, ATDCharacter* /*Who*/) { return false; }
	virtual int32 AutoFrom(const TArray<FString>& /*Words*/) { return 0; }             // the stage at which the automatic player begins
	virtual void TickAuto(float /*DeltaSeconds*/, ATDCharacter* /*Who*/) {}

	// ---- its name: "3.2" for the log, "m32" for the automatic player's lines, "M32" in the row of missions, and the folder and prefix of its sounds
	FString Number, Short, Id, Sounds;

	void OwnSpots(const TArray<ATDMissionSpot*>& All);                                 // shut, and HandleSpot hears of them
	void Open(ATDMissionSpot* Spot, bool bWanted);                                     // as long as it has not been used up and nothing is black
	void UsedUp(ATDMissionSpot* Spot) { Used.Add(Spot); }
	void Shown(AActor* What, bool bThere) const;

	USoundBase* Load(const FString& Name);
	void Sound(const TCHAR* Name, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	void Loop(FName Name, const FVector& At, float Volume, float Pitch = 1.f);
	void Underfoot(ATDCharacter* Who, int32 Count);          // what the ground sounds like here: Step_1 to Step_<Count> of the mission's own sounds

	FVector Here(const FVector& M) const { return GetActorTransform().TransformPosition(M * 100.0); }
	FVector Local(const FVector& World) const { return GetActorTransform().InverseTransformPosition(World) / 100.0; }
	void Goes(ATDCharacter* Who, const FVector& Metres, const FVector& LooksAt) const;
	void Stands(ATDPerson* Which, const FVector& Metres, double Yaw) const;
	FVector Grounded(const FVector& Metres, double Up = 0.5, double Down = 1.0) const;      // the same place on the ground that is really there

	// ---- boots in the gypsum of the great room
	void LeavesPrints(ATDCharacter* Who, double Floor);                                // from now on, wherever he is no higher than a step over Floor (m)
	void Print(const FVector& At, double Yaw, bool bLeftFoot);                         // At in metres, Yaw in degrees of the world
	void Walked(const FVector& From, const FVector& To);                               // somebody has come this way while it was dark
	UFUNCTION() void HandleFootDown(bool bLeftFoot, float Speed);

	void Says(ATDCharacter* Who, const FString& Line, bool bRadio);                    // of the radio table
	void Prompts(ATDCharacter* Who, const FString& Keys, const FString& Pad);
	bool IsSpoken(const ATDCharacter* Who) const;
	bool IsBusy(const ATDCharacter* Who) const;                                        // his hands, or somebody else's toast
	void Fade(float From, float To, float Seconds, bool bHold);
	void Card(const FString& Text);
	void Ends(ATDCharacter* Who, const FString& Text, float After = 7.f);              // black, a card, and the next mission
	bool IsUsingPad() const;
	ATDRopeTestHarness* Harness() const;

	// ---- the automatic player
	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = -Wait; AutoPlace = 0; }
	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& World) const;
	bool AutoUntil(bool bThere, float Longest);
	bool AutoUse(ATDCharacter* Who, AActor* Target, const TCHAR* What);
	bool AutoWalk(ATDCharacter* Who, const FVector& Metres, double NearCm, float Longest, float Pace = 1.f);
	void AutoDo(ATDCharacter* Who, ATDMissionSpot* Spot, bool bDone, const TCHAR* What, float After);
	void AutoEnds(ATDCharacter* Who, const TCHAR* At);

	FVector Him = FVector::ZeroVector;                                                 // his feet
	TWeakObjectPtr<ATDCharacter> BoundTo;
	FString LastPrompt;
	float DarkFor = -1.f;                                                              // black for so long; the mission counts it down
	float HomeIn = 0.f;

	bool bAuto = false, bQuits = false, bKeys = false;                                // bKeys: the script uses things by the key a player would press
	int32 AutoStage = 0, AutoShots = 0, AutoPlace = 0;
	float AutoWait = 0.f, AutoClock = 0.f;

private:
	TSet<TWeakObjectPtr<ATDMissionSpot>> Used;
	mutable TSet<TWeakObjectPtr<AActor>> WentWith;                                     // hidden because what they hang on is
	TSharedPtr<SWidget> CardWidget;
	TSharedPtr<STextBlock> CardText;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundBase>> Heard;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Fades;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAudioComponent>> Loops;
	TWeakObjectPtr<UTDHeadMotionComponent> BoundFeet;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> PrintLeft;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> PrintRight;
	UPROPERTY(Transient) TArray<TObjectPtr<UDecalComponent>> Prints;
	int32 PrintNext = 0;
	double PrintsTo = -1.0e6;
	float AutoStill = 0.f, SnapIn = 0.f;
	bool bAutoGave = false;
	float AutoSince = 0.f;                                   // when he set out for AutoGoal
	FVector AutoGoal = FVector::ZeroVector;
	double AutoBest = 0.0;
};
