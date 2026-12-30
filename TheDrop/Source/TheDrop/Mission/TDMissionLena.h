// THE DROP - mission 3.3 "Finding Lena" in its level (L_M3_Cabin): the cabin at the end of Carrick's pipe, a channel that steams, net floats that really drift down it, a stopwatch, a slate, and
// Lena Ward, who has been standing in the reeds the whole time. What is said and when: Mission/TDMission33; the water and the watch: Mission/TDFloat; what she makes of him: Mission/TDTrust.
// The level script (unreal/Python/td_ue_cabin.py) places it and everything it needs. Places are metres in the actor's frame: x east, y north towards the river, z up.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDFloat.h"
#include "Mission/TDMission33.h"
#include "Mission/TDMissionStage.h"
#include "Mission/TDTrust.h"
#include "TDMissionLena.generated.h"

class AStaticMeshActor;
class UTDTalkComponent;

UCLASS()
class THEDROP_API ATDMissionLena : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionLena();

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	// ---- who
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Moss;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Lena;

	// ---- what moves
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Door;                // turns about its own origin
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Water;               // the top of the channel's water, at a depth of nought
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Drifting;            // the float under way
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> BucketFloats;    // three
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> NetFloats;       // three
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Watch;               // on its nail
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Label;               // on the fourteenth jar
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> VanLabel;            // in the van
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Helmet;              // on its nail
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> Steam;       // more of it with two pumps

	// ---- what he uses
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> KnockSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> DoorSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> JarSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> WatchSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> ThrowSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> FirstSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> SecondSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> StaffSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> WriteSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> NetSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> BucketSpot;

	// today's row on the slate: its material shows three chalk numbers (custom primitive data 0 to 2), and nothing while the first is 0
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	TObjectPtr<AStaticMeshActor> SlateToday;

	// ---- what he has to look at, and from how near (m): mug, jars, sign, helmet, plate, slate
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> LooksOf;

	// ---- places
	UPROPERTY(EditAnywhere, Category="Mission") FVector VanAt = FVector(-44.0, -33.0, 2.4);
	UPROPERTY(EditAnywhere, Category="Mission") FVector CabinAt = FVector(0.4, -8.6, 1.2);
	UPROPERTY(EditAnywhere, Category="Mission") FVector InsideFrom = FVector(-2.9, -6.9, 1.4);
	UPROPERTY(EditAnywhere, Category="Mission") FVector InsideTo = FVector(2.9, -3.1, 4.0);
	UPROPERTY(EditAnywhere, Category="Mission") FVector FirstPost = FVector(16.0, -17.5, 1.095);      // the channel's sole there, in its middle
	UPROPERTY(EditAnywhere, Category="Mission") FVector WallAt = FVector(16.0, -20.6, 1.3);
	UPROPERTY(EditAnywhere, Category="Mission") TArray<FVector> HerPlaces;                            // where she can be when he turns round
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerPost = FVector(14.4, -7.4, 1.3);           // at the second post, with the watch
	UPROPERTY(EditAnywhere, Category="Mission") FVector TableAt = FVector(-0.9, -6.2, 1.5);
	UPROPERTY(EditAnywhere, Category="Mission") FVector MapAt = FVector(-0.9, -5.0, 2.27);
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerTable = FVector(-0.9, -3.8, 1.5);
	UPROPERTY(EditAnywhere, Category="Mission") FVector NailAt = FVector(2.6, -6.4, 1.5);

protected:
	virtual void BeginPlay() override;
	virtual void Bound(ATDCharacter* Who) override;
	virtual void TickStage(float DeltaSeconds, ATDCharacter* Who) override;
	virtual void HandleSpot(ATDMissionSpot* Spot) override;
	virtual FString Tells() const override;
	virtual bool GoesTo(const FString& Step, ATDCharacter* Who) override;
	virtual int32 AutoFrom(const TArray<FString>& Words) override;
	virtual void TickAuto(float DeltaSeconds, ATDCharacter* Who) override;

private:
	using EStep = TD::Mission::Lena::Step;

	void Act(const TD::Mission::Lena::Cue& Cue, ATDCharacter* Who);
	void TickWater(float DeltaSeconds);
	void TickFloat(float DeltaSeconds, ATDCharacter* Who);
	void TickHer(float DeltaSeconds, ATDCharacter* Who);
	void TickIn(float DeltaSeconds, ATDCharacter* Who);
	void OpenSpots(const ATDCharacter* Who);
	void Look(float DeltaSeconds, const ATDCharacter* Who);
	void Throw(ATDCharacter* Who);
	void ShowFloats();
	void Appears(ATDCharacter* Who);
	void HandleOutcome(FName Outcome, AActor* With);
	void HandleEnded(AActor* With);
	bool OutOfSight(const ATDCharacter* Who, const FVector& Metres) const;
	FVector FloatAt(double Along, double Side) const;
	void Toast(const FString& Text, float Seconds) const;

	TD::Mission::Lena::Mission Logic;
	TD::Mission::Trust Trust;
	TD::Water::Channel Channel;
	TD::Water::Float Float;
	TD::Water::Times Runs;
	EStep LastStep = EStep::Van;

	TWeakObjectPtr<UTDTalkComponent> BoundTalk;

	double Way = 60.0;                       // m from the van to the cabin
	double Deep = 0.10, Pumps = 1.0;
	float Clock = 0.f;                       // s, for the watch
	float StartedAt = -1.f;                  // the watch runs since
	int32 Hands = 0, Net = 0, Bucket = 3, HungTimes = 0, OddTimes = 0, Dropped = 0;
	bool bUnderWay = false, bVoid = false, bWatch = false;
	bool bSeen[6] = {false, false, false, false, false, false};
	float SeenFor[6] = {0.f, 0.f, 0.f, 0.f, 0.f, 0.f};
	bool bKnocked = false, bFourteen = false, bDoorTried = false, bInside = false, bStaff = false, bLine = false, bTimedAgain = false, bAtTable = false, bCounted = false, bAsked = false;
	bool bPumpTwo = false, bHere = false, bWantsIn = false, bBoots = false;
	UPROPERTY(Transient) TMap<TObjectPtr<AActor>, FVector> SteamSize;
	float DoorNow = 0.f, DoorTo = 0.f, WantsFor = 0.f, InFor = -1.f, HerTime = 0.f;
	FString Next;                            // the talk that is still to come
	FString TalkNow;
	bool bAutoRude = false;
};
