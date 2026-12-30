// THE DROP - mission 2.2 "The Street Below" in a level: Eli comes down the last pitch to Dalton Street, holds the staff for Dr Shah in the dark, finds a place for the
// night and sets up Camp 1. What happens when is decided by Mission/TDMission22 (tested offline); this actor tells it what he does and shows what follows.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission22.h"
#include "TDMissionBelow.generated.h"

class ATDCharacter;
class ATDMissionSpot;
class ATDPerson;
class ATDRopeTestHarness;
class ATDWadeZone;
class UAnimSequence;
class ULightComponent;
class USoundAttenuation;
class USoundBase;

// A place where he may put the bag down.
USTRUCT()
struct FTDCampPlace
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> Spot;
	UPROPERTY(EditAnywhere, Category="Mission") FVector At = FVector::ZeroVector;      // where the bag stands then
	UPROPERTY(EditAnywhere, Category="Mission") float Loose = 0.f;                      // see TD::Mission::Camp::Site
	UPROPERTY(EditAnywhere, Category="Mission") float Line = -1.f;
	UPROPERTY(EditAnywhere, Category="Mission") int32 Ways = 2;
	UPROPERTY(EditAnywhere, Category="Mission") float Wind = 0.f;
};

UCLASS()
class THEDROP_API ATDMissionBelow : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionBelow();

	// The rope: where it is tied, 33 m over the street, and where he hangs on it when it begins (his feet)
	UPROPERTY(EditAnywhere, Category="Mission") FVector AnchorAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission") FVector HangAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission") FVector StreetAlong = FVector::ForwardVector;

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerFoot = FVector::ZeroVector;       // where she comes down
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerLevel = FVector::ZeroVector;      // where she stands behind the instrument
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerCamp = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Instrument;
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerSeat = FVector::ZeroVector;       // by the lantern, once the camp stands
	UPROPERTY(EditAnywhere, Category="Mission") TSoftObjectPtr<UAnimSequence> StandLoop;
	UPROPERTY(EditAnywhere, Category="Mission") TSoftObjectPtr<UAnimSequence> LevelLoop;     // bent over the eyepiece
	UPROPERTY(EditAnywhere, Category="Mission") TSoftObjectPtr<UAnimSequence> SitLoop;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TSoftObjectPtr<UStaticMesh>> HerNotes;     // left hand, right hand: only while she reads
	UPROPERTY(EditAnywhere, Category="Mission") TSoftObjectPtr<UStaticMesh> HerMug;

	// Three places for the staff, the staff itself, and the dot of light on it
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> Holds;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Staff;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Dot;
	UPROPERTY(EditAnywhere, Category="Mission") FVector DripAt = FVector::ZeroVector;        // what stops dripping
	UPROPERTY(EditAnywhere, Category="Mission") FVector NoiseAt = FVector::ZeroVector;       // what is no water

	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> Lost;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> LostThings;

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> TakeBag;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> KitBag;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<FTDCampPlace> Places;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDWadeZone> Water;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> WaterPlanes;

	// Tarpaulin, stove, sleeping bags, relay: what is used, and what stands there afterwards
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> PartSpots;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> PartThings;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> CampLight;        // on with the first part that stands

	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> WhiteLights;
	UPROPERTY(EditAnywhere, Category="Mission") FVector LightsAt = FVector::ZeroVector;

	// For the script player: ways between places, separated by zero vectors. To the three stations, to the bag, to the places, to the camp.
	UPROPERTY(EditAnywhere, Category="Mission") TArray<FVector> Way;

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	using EStep = TD::Mission::Below::Step;

	void BindTo(ATDCharacter* Who);
	void PackAsPlanned();
	void HandleSpot(ATDMissionSpot* Spot);
	void HandleHold(ATDMissionSpot* Spot, float Progress);
	void HandleHoldOff(ATDMissionSpot* Spot);
	void OpenSpots();
	void TickHer(const ATDCharacter* Who, float DeltaSeconds);
	void TickStaff(const ATDCharacter* Who, float DeltaSeconds);
	void TickWater(float DeltaSeconds);
	void Act(const TD::Mission::Below::Cue& Cue, ATDCharacter* Who);
	void Shown(AActor* What, bool bThere) const;
	void Sound(const TCHAR* Path, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	bool IsLampOn(const ATDCharacter* Who) const;
	bool IsUsingPad() const;

	void Reads(bool bNow);
	UStaticMeshComponent* Give(const TSoftObjectPtr<UStaticMesh>& What) const;
	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = 0.f; }
	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	TD::Mission::Below::Mission Logic;
	TD::Mission::Below::Packs Have;
	EStep LastStep = EStep::Hang;
	bool bStarted = false, bHung = false, bPriya = false, bDripStopped = false, bLightsOn = false, bReads = false, bToSeat = false, bSeated = false, bMug = false;
	int32 Holding = -1, StaffAt = -1, Found = 0, BagAt = -1;
	bool bHasBag = false;
	bool bSetUp[TD::Mission::Below::Parts] = {false, false, false, false};
	float SeatedFor = 0.f, DownFor = 0.f, DripIn = 0.f, Rise = 0.f, RiseTo = 0.f, WaterWas = 0.f, HomeIn = 0.f;
	TD::Mission::Camp::Site SiteNow;
	FString LastPrompt;
	TWeakObjectPtr<ATDCharacter> BoundTo;
	TSet<TWeakObjectPtr<ATDMissionSpot>> Used;

	UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundBase>> Heard;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> InHerHands;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Fade;

	bool bAuto = false, bQuits = false;
	bool bAutoPut = false;   // the script is putting the bag down, not picking it up
	int32 AutoStage = 0, AutoShots = 0, AutoPlace = 0;
	float AutoWait = 0.f, AutoClock = 0.f, AutoStill = 0.f;
	double AutoBest = 0.0;
	FVector AutoGoal = FVector::ZeroVector;
};
