// THE DROP - mission 1.6 "Aftershock" in a level: the front of Halloran Court comes down with Theo Mercer inside, and Eli gets him out.
// What comes when is decided by Mission/TDMission16 (plain logic, tested without the engine); this actor tells it what has happened and does what it says.
// The hollow Theo lies in is a place of its own under the street; the crawl between the two is a pair of ATDSqueeze.
// Placed by unreal/Python/td_ue_aftershock.py. Console: TD_M16 step | goto <step> | auto [quit] [from <stage>].
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission16.h"
#include "TDMissionAftershock.generated.h"

class ATDCallPoint;
class ATDCharacter;
class ATDMissionSpot;
class ATDPerson;
class ATDSqueeze;
class USoundAttenuation;
class USoundBase;
class UStaticMesh;
class UTDCallOutComponent;
class UTDDustComponent;
class UTDTalkComponent;

UCLASS()
class THEDROP_API ATDMissionAftershock : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionAftershock();

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDPerson> Theo;

	// The gap under the balcony, and where it comes out in the hollow.
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDSqueeze> GapOut;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDSqueeze> GapIn;

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDCallPoint> Knocker;

	// In the order they are used.
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> Stand;       // stand the prop up
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> Collar;      // held as long as he winds
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> PullClear;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> Splint;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> Strap;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> Call;        // on the stretcher: held as long as they are to pull
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> Lift;        // over the door frame

	// What the prop takes the weight of, and what comes down behind them.
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> Slab;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> Prop;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> Sled;

	UPROPERTY(EditAnywhere, Category="Mission")
	FVector DoorAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission")
	FBox Hollow = FBox(ForceInit);

	// The balconies of the front that come down (static mesh actors of L_HalloranCourt with this mesh in this box, lowest first) and how they lie then.
	UPROPERTY(EditAnywhere, Category="Mission")
	TSoftObjectPtr<UStaticMesh> Balcony;
	UPROPERTY(EditAnywhere, Category="Mission")
	FBox Balconies = FBox(ForceInit);
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<FTransform> BalconyEnds;

	// Where Theo is slid to when he is pulled clear; how he lies on the stretcher (its frame); the stretcher's way out over the floor and where on it it
	// catches; and where it stands outside at the end.
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector ClearBy = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission")
	FTransform OnSled;
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<FVector> Way;
	UPROPERTY(EditAnywhere, Category="Mission", meta=(Units="cm"))
	float CatchesAt = 400.f;
	UPROPERTY(EditAnywhere, Category="Mission")
	FTransform SledOutside;

	// Where he stands at the start: the level's rope point is not used, and whoever falls comes to there.
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector SafeAt = FVector::ZeroVector;

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	using EStep = TD::Mission::Aftershock::Step;

	// Something of the front on its way down.
	struct FFalling
	{
		TWeakObjectPtr<AActor> Piece;
		FTransform From;
		FTransform To;
		float Wait = 0.f;
		float Seconds = 1.f;
		float Weight = 1.f;       // of the thump, 0 to 1
		bool bDown = false;
	};
	struct FShake
	{
		float Strength = 0.f, Rise = 0.f, Hold = 0.f, Fade = 0.f, Age = 0.f;
	};

	void BindTo(ATDCharacter* Who);
	void HandleOutcome(FName Outcome, AActor* With);
	void HandleSpot(ATDMissionSpot* Spot);
	void HandleHold(ATDMissionSpot* Spot, float Progress01);
	void HandleHeard(ATDCallPoint* Point);
	void HandleCrawl(bool bThrough, bool bOutwards);
	void Act(const TD::Mission::Aftershock::Cue& Cue, ATDCharacter* Who);
	void Shake(float Strength, float Rise, float Hold, float Fade);
	void TickShake(float DeltaSeconds, ATDCharacter* Who);
	void Blow();
	void TickFalling(float DeltaSeconds);
	void ShowTagged(FName Tag, bool bShown);
	void TickProp(float DeltaSeconds, ATDCharacter* Who);
	void TickSled(float DeltaSeconds, ATDCharacter* Who);
	void PlaceSled(double AtCm);
	FVector OnWay(double AtCm, FVector* OutAlong = nullptr) const;
	double WayLength() const;
	void LayOnSled();
	void CarryOut();
	void Sound(USoundBase* What, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	bool ComeTo(ATDCharacter* Who);
	bool IsUsingPad() const;

	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt) const;
	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = 0.f; }
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	UPROPERTY(VisibleAnywhere, Category="Mission")
	TObjectPtr<UTDDustComponent> Dust;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<USoundBase>> Sounds;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Fade;

	TD::Mission::Aftershock::Mission Logic;
	TD::Mission::Aftershock::SteelProp Steel;
	TD::Mission::Aftershock::Drag Pull;
	EStep LastStep = EStep::Front;
	bool bStarted = false;

	TWeakObjectPtr<ATDCharacter> BoundTo;
	TWeakObjectPtr<UTDTalkComponent> BoundTalk;
	TWeakObjectPtr<UTDCallOutComponent> BoundCall;

	TArray<FFalling> Falling;
	TArray<FShake> Shakes;
	float ShakeClock = 0.f;
	bool bBlown = false;
	float BlownFor = 0.f;

	bool bHeard = false, bInside = false, bAsked = false, bStood = false, bClear = false, bSplinted = false, bStrapped = false, bOut = false, bEnded = false, bCarried = false;
	int32 Creaks = 0, Kicks = 0;
	float WindFor = 0.f, CallFor = 0.f, PullShare = 0.f, CrawlFor = 0.f;
	double SledComes = -1.0;           // cm it still has to come in from the gap; below 0: it is not on its way
	FVector SlabBase = FVector::ZeroVector, TheoBase = FVector::ZeroVector;
	double SlabDown = 0.0, SlabGoes = 0.0;
	FString LastPrompt;
	float HomeIn = 0.f;
	float KnockIn = 0.f;
	int32 KnocksLeft = 0;
	int32 PullBegun = 0;

	bool bAuto = false, bQuits = false;
	int32 AutoStage = 0, AutoShots = 0, ShotStage = -1;
	bool bOver = false;
	FVector WalkedFrom = FVector::ZeroVector;
	float WalkedAt = 0.f;
	float AutoWait = 0.f, AutoClock = 0.f;
};
