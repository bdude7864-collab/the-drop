// THE DROP - mission 2.8 "Lena's Notes" in its three levels: 1 the pool under the river, 2 the foot of the haul line under the street, 3 the edge at night. One actor, Place says which
// of them it stands in. What it wants and says is in TDMission28; the slings in TDTraverse, the line in TDFallingLine, the hiding place in TDHiding, what a picture shows in TDRelief
// (all plain, tested). Places are metres in the actor's own frame (unreal/Setup/SPEC_M28_LenasNotes.md).
//   TD_M28 step | goto <step> | auto [quit] [both] [stay] [hide <1-4>]
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission28.h"
#include "Rope/TDTraverse.h"
#include "TDMissionNotes.generated.h"

class ATDCharacter;
class ATDMissionSpot;
class ATDPerson;
class SWidget;
class STextBlock;
class UAnimSequence;
class UAudioComponent;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class USoundAttenuation;
class USoundBase;
class UTDNumberDots;
class UTDPictureTaken;
class UTDTalkComponent;

UCLASS()
class THEDROP_API ATDMissionNotes : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionNotes();

	UPROPERTY(EditAnywhere, Category="Mission", meta=(ClampMin="1", ClampMax="3")) int32 Place = 1;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UAnimSequence> HerStand;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UAnimSequence> HerSit;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UMaterialInterface> RopePaint;
	UPROPERTY(EditAnywhere, Category="Mission") FString NextLevel;                                 // the place after this one

	// 1: the pool
	UPROPERTY(EditAnywhere, Category="Pool") TObjectPtr<UStaticMesh> Krab;                          // at the end of a sling: it hangs down from where the sling lies in it
	UPROPERTY(EditAnywhere, Category="Pool") TArray<TObjectPtr<AActor>> Numbers;                    // 57 to 61
	UPROPERTY(EditAnywhere, Category="Pool") TObjectPtr<ATDMissionSpot> StaffSpot;
	UPROPERTY(EditAnywhere, Category="Pool") TObjectPtr<ATDMissionSpot> SlingSpot;                  // goes along from bolt to bolt
	UPROPERTY(EditAnywhere, Category="Pool") TObjectPtr<ATDMissionSpot> BothSpot;                   // the quick way
	UPROPERTY(EditAnywhere, Category="Pool") TObjectPtr<ATDMissionSpot> CrackSpot;
	UPROPERTY(EditAnywhere, Category="Pool") TObjectPtr<ATDMissionSpot> PageSpot;
	UPROPERTY(EditAnywhere, Category="Pool") TObjectPtr<ATDMissionSpot> PictureSpot;
	UPROPERTY(EditAnywhere, Category="Pool") TObjectPtr<AActor> DryBag;
	UPROPERTY(EditAnywhere, Category="Pool") TArray<TObjectPtr<AActor>> Pages;                      // shut, and open at each of the three
	UPROPERTY(EditAnywhere, Category="Pool") FVector Shelf = FVector(14.6, 1.75, 3.05);             // where the book lies while he reads
	UPROPERTY(EditAnywhere, Category="Pool") double FirstBolt = 0.3;
	UPROPERTY(EditAnywhere, Category="Pool") double BoltEvery = 1.5;
	UPROPERTY(EditAnywhere, Category="Pool") int32 BoltCount = 9;
	UPROPERTY(EditAnywhere, Category="Pool") double WallEnd = 13.0;

	// 2: the haul line
	UPROPERTY(EditAnywhere, Category="Line") TObjectPtr<ATDMissionSpot> BoxSpot;
	UPROPERTY(EditAnywhere, Category="Line") TObjectPtr<ATDMissionSpot> PullSpot;
	UPROPERTY(EditAnywhere, Category="Line") TObjectPtr<ATDMissionSpot> EndSpot;
	UPROPERTY(EditAnywhere, Category="Line") TObjectPtr<AActor> Box;
	UPROPERTY(EditAnywhere, Category="Line") TObjectPtr<AActor> Heap;
	UPROPERTY(EditAnywhere, Category="Line") TObjectPtr<AActor> Burst;                              // the bag that came down with it
	UPROPERTY(EditAnywhere, Category="Line") TObjectPtr<AActor> CutEnd;
	UPROPERTY(EditAnywhere, Category="Line") FVector HerShelter = FVector(-6.5, 2.0, 0.0);
	UPROPERTY(EditAnywhere, Category="Line") double LineLong = 90.0;

	// 3: the edge
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<ATDMissionSpot>> HideSpots;          // helmet, sock, case, crack
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ATDMissionSpot> UpSpot;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<AActor> InTheCrack;                         // book and number
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ATDPerson> Lyle;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ATDPerson> Carrick;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ATDPerson> Guard;
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<AActor>> Lamps;                      // round the hole, in the order in which they go out
	UPROPERTY(EditAnywhere, Category="Edge") FVector OnDeck = FVector(-1.6, 0.0, 5.0);
	UPROPERTY(EditAnywhere, Category="Edge") FVector HerOnDeck = FVector(-1.9, 1.3, 5.0);
	UPROPERTY(EditAnywhere, Category="Edge") FVector Outside = FVector(-22.0, 6.0, 5.0);

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

protected:
	virtual void BeginPlay() override;

private:
	using EStep = TD::Mission::Notes::Step;

	void BindTo(ATDCharacter* Who);
	void HandleSpot(ATDMissionSpot* Spot);
	void HandleOutcome(FName Outcome, AActor* With);
	void OpenSpots(const ATDCharacter* Who);
	void Act(const TD::Mission::Notes::Cue& Cue, ATDCharacter* Who);
	void Shown(AActor* What, bool bThere) const;
	void Sound(const TCHAR* Path, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	void Loop(FName Name, const FVector& At, float Volume, float Pitch = 1.f);
	USoundBase* Load(const TCHAR* Path);
	FVector Here(const FVector& M) const { return GetActorTransform().TransformPosition(M * 100.0); }
	FVector Local(const FVector& World) const { return GetActorTransform().InverseTransformPosition(World) / 100.0; }
	FVector Along() const { return GetActorForwardVector(); }
	void Goes(ATDCharacter* Who, const FVector& Metres, const FVector& LooksAt) const;
	void SheIs(const FVector& Metres, double Yaw, bool bSits);
	void SheAlong();
	void Fade(float From, float To, float Seconds, bool bHold);
	void Card(const FString& Text);
	void Remember(const TCHAR* What) const;

	double FootAt(double X) const;                                // height of the foothold, m
	FVector BoltAt(int32 I) const;
	void TickWall(float DeltaSeconds, ATDCharacter* Who);
	void TickBook(float DeltaSeconds, ATDCharacter* Who);
	void Picture(const ATDCharacter* Who);
	void Turn(int32 To);
	void TickLine(float DeltaSeconds, ATDCharacter* Who);
	void TickEdge(float DeltaSeconds, ATDCharacter* Who);
	void TickNoise(const ATDCharacter* Who);
	void DrawRopes(const ATDCharacter* Who);
	bool IsUsingPad() const;

	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = -Wait; AutoPlace = 0; }
	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	TD::Mission::Notes::Mission Logic;
	EStep LastStep = EStep::Follow;
	bool bStarted = false;
	FVector Him = FVector::ZeroVector;                            // his feet, m
	FString LastPrompt;
	TWeakObjectPtr<ATDCharacter> BoundTo;
	TWeakObjectPtr<UTDTalkComponent> BoundTalk;
	TSet<TWeakObjectPtr<ATDMissionSpot>> Used;

	// 1
	TD::Rope::Traverse Wall;
	bool bStaff = false, bOnWall = false, bAcross = false, bBothOff = false, bWasBoth = false, bFell = false, bBackAtStart = false, bYellow = false, bBook = false;
	int32 Held = 0, Page = 0, Glare = 0, Shot = 0;
	float HangFor = 0.f, SeenFor = 0.f, Leans = 0.f;
	TSet<int32> ShotOf;

	// 2
	bool bHung = false, bFalls = false, bLanded = false, bStruck = false, bEnd = false, bDead = false;
	int32 Pulls = 0;
	float FallFor = 0.f, Tugs = 0.f;

	// 3
	bool bUp = false, bTalkOver = false, bTaken = false, bGate = false;
	int32 Hid = 0, LampsOut = 0;
	float SearchIn = -1.f, UnderFor = 0.f;

	float DarkFor = -1.f, LeaveIn = -1.f, HomeIn = 0.f;
	TSharedPtr<SWidget> CardWidget;
	TSharedPtr<STextBlock> CardText;

	UPROPERTY(Transient) TObjectPtr<UTDNumberDots> Dots;
	UPROPERTY(Transient) TObjectPtr<UTDPictureTaken> Taken;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Ropes;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Krabs;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundBase>> Heard;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Fades;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAudioComponent>> Loops;

	bool bAuto = false, bQuits = false, bAutoBoth = false, bAutoStays = false, bAutoSnaps = false;
	int32 AutoStage = 0, AutoShots = 0, AutoPlace = 0, AutoHides = 2;
	float AutoWait = 0.f, AutoClock = 0.f, AutoStill = 0.f, SnapIn = 0.f;
	FVector AutoGoal = FVector::ZeroVector;
	double AutoBest = 0.0;
};
