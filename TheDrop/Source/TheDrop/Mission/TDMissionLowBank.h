// THE DROP - mission 2.4 "Old Low Bank" in a level: the ginnel, the pit yard, the inspector's book, the tally board, the chapel. What happens when is in TDMission24, what can
// be read by which light in TDRelief; this actor has the things, the spots, the lantern and the light on the paper. Its own place and direction are the old street's: x along
// the boards, y away from the houses, z up.
#pragma once

#include <initializer_list>
#include <vector>

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission24.h"
#include "Mission/TDTally.h"
#include "TDMissionLowBank.generated.h"

class ATDCharacter;
class UTDPictureTaken;
class ATDMissionSpot;
class ATDPerson;
class UInstancedStaticMeshComponent;
class UAnimSequence;
class USoundAttenuation;
class USoundBase;

// Something one can read: where it is used, what lies there, and which way it faces.
USTRUCT()
struct FTDReadable
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> Spot;
	UPROPERTY(EditAnywhere, Category="Mission") FVector At = FVector::ZeroVector;           // the middle of what is written
	UPROPERTY(EditAnywhere, Category="Mission") FVector Faces = FVector::UpVector;
	UPROPERTY(EditAnywhere, Category="Mission") FVector Reader = FVector::ForwardVector;    // level, towards whoever reads it the right way up
	UPROPERTY(EditAnywhere, Category="Mission") bool bPressed = false;                      // no ink: relief
	UPROPERTY(EditAnywhere, Category="Mission") bool bWet = false;                          // throws a lamp back like a mirror
};

UCLASS()
class THEDROP_API ATDMissionLowBank : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionLowBank();

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> BoardSpots;     // nailed over the ginnel's mouth, from the top
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> BoardThings;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> MouthShut;                      // stops him until the last board is off
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> DoorSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Door;
	UPROPERTY(EditAnywhere, Category="Mission") float DoorTurns = 98.f;

	// In the order of TD::Mission::Evidence::Item: pages, last page, pad, plan, tally board, rail
	UPROPERTY(EditAnywhere, Category="Mission") TArray<FTDReadable> Papers;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> TurnSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> ReportFirst;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> ReportLast;

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> ChalkSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> EnoughSpot;
	UPROPERTY(EditAnywhere, Category="Mission") FVector ChalkAt = FVector::ZeroVector;            // the first stroke's middle, on the wall
	UPROPERTY(EditAnywhere, Category="Mission") FVector ChalkRight = FVector::RightVector;         // along the wall, as one reads
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UStaticMesh> ChalkShape;                 // a cube of 100 cm
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UMaterialInterface> ChalkLook;

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Lantern;                        // its light hangs on it
	UPROPERTY(EditAnywhere, Category="Mission") float LanternCandela = 64.f;
	UPROPERTY(EditAnywhere, Category="Mission") float LanternUp = 13.f;                             // cm from its foot to its light
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> LanternSpots;   // office: two; chapel: two; the last one is the hook
	UPROPERTY(EditAnywhere, Category="Mission") TArray<FVector> LanternPlaces;

	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> PartSpots;      // bags, stove, lantern
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> PartThings;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> KeySpot;
	UPROPERTY(EditAnywhere, Category="Mission") FVector KnockAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerRail = FVector::ZeroVector;            // where she stands to read the names
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerCamp = FVector::ZeroVector;

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	using EStep = TD::Mission::LowBank::Step;
	using ERoom = TD::Mission::LowBank::Room;
	using EItem = TD::Mission::Evidence::Item;

	struct FFalls
	{
		TWeakObjectPtr<AActor> What;
		double Down = 0.0;
		float Spin = 0.f;
	};

	void BindTo(ATDCharacter* Who);
	void HandleSpot(ATDMissionSpot* Spot);
	void HandleHold(ATDMissionSpot* Spot, float Progress);
	void HandleHoldOff(ATDMissionSpot* Spot);
	void OpenSpots(const ATDCharacter* Who);
	void Picture(int32 I, ATDCharacter* Who);
	std::vector<TD::Mission::Relief::Light> LightsOn(const FTDReadable& What, const ATDCharacter* Who) const;
	void PutLantern(int32 I);
	void Strike(int32 Index);
	void TickThings(float DeltaSeconds);
	void Act(const TD::Mission::LowBank::Cue& Cue, ATDCharacter* Who);
	void Shown(AActor* What, bool bThere) const;
	void Sound(const TCHAR* Path, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	FVector Here(double Along, double Across, double Up = 0.0) const { return GetActorTransform().TransformPosition(FVector(Along, Across, Up) * 100.0); }
	bool IsLampOn(const ATDCharacter* Who) const;
	bool IsUsingPad() const;
	ERoom RoomAt(const FVector& Local) const;

	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = -Wait; AutoPlace = 0; }
	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	UPROPERTY(VisibleAnywhere, Category="Mission") TObjectPtr<UInstancedStaticMeshComponent> Strokes;
	UPROPERTY(VisibleAnywhere, Category="Mission") TObjectPtr<UTDPictureTaken> Taken;

	TD::Mission::LowBank::Mission Logic;
	TD::Mission::Evidence::Set Has;
	TD::Mission::Tally::Chalk Wall;
	EStep LastStep = EStep::Air;
	bool bStarted = false, bTurned = false, bDoor = false;
	int32 Off = 0, Shots = 0, Counts = 0, Rubbed = 0, Keys = 0, LanternAt = -1;
	TD::Mission::Relief::Why LastHow = TD::Mission::Relief::Why::Fine;
	EItem LastOf = EItem::Pages;
	TD::Mission::Relief::Hold Steady;
	FRotator LookWas = FRotator::ZeroRotator;
	FVector StoodAt = FVector::ZeroVector;
	bool bHolds = false;
	float DoorFor = -1.f, DoorWas = 0.f, HomeIn = 0.f, Flicker = 0.f;
	TArray<FFalls> Falling;
	FString LastPrompt;
	TWeakObjectPtr<ATDCharacter> BoundTo;
	TSet<TWeakObjectPtr<ATDMissionSpot>> Used;

	UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundBase>> Heard;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Fade;

	bool bAuto = false, bQuits = false;
	int32 AutoStage = 0, AutoShots = 0, AutoPlace = 0, AutoMark = 0;
	float AutoWait = 0.f, AutoClock = 0.f, AutoStill = 0.f;
	double AutoBest = 0.0;
	FVector AutoGoal = FVector::ZeroVector;
};
