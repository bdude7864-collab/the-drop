// THE DROP - mission 2.7 "The River" in a level: a gap, a passage with numbers on its walls, a pitch into the noise, a river to cross on a line, a camp round the corner, and a wall
// that lights up. What it wants and says is in TDMission27, the line in TDLineAcross and TDCrossing, the dots in TDStations, the whistle in TDWhistle (plain, tested). The actor stands
// on the water straight under the pitch, unturned: x downstream, y to the far bank, z up, in metres (see unreal/Setup/SPEC_M27_TheRiver.md). The passage behind the gap has a place of its
// own in the level, Part1 metres away.
//   TD_M27 step | goto <step> | auto [quit] [tight] [slack] [from <stage>] | rope <m>
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission27.h"
#include "Mission/TDWhistle.h"
#include "Rope/TDCrossing.h"
#include "TDMissionRiver.generated.h"

class ATDCharacter;
class ATDMissionSpot;
class ATDPerson;
class UTDNumberDots;
class SWidget;
class STextBlock;
class UAnimSequence;
class UAudioComponent;
class UBoxComponent;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UPointLightComponent;
class USoundAttenuation;
class USoundBase;
class UStaticMesh;

UCLASS()
class THEDROP_API ATDMissionRiver : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionRiver();

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UAnimSequence> HerStand;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UAnimSequence> HerSit;
	UPROPERTY(EditAnywhere, Category="Mission") FVector Part1 = FVector(-220.0, 0.0, 119.0);        // from here to the origin of 2.6's frame (the pump house's floor)

	// the numbers, in the order in which one finds them: four in the passage, then 23 and so on; the last ones are only seen from the camp
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> Numbers;
	UPROPERTY(EditAnywhere, Category="Mission") int32 TagsOnTheWay = 10;

	// the pitch
	UPROPERTY(EditAnywhere, Category="Mission") FVector Lip = FVector(0.0, 0.0, 53.0);
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> PitchHead;                       // where the two loops of its rope meet, over the edge: what he clips in to
	UPROPERTY(EditAnywhere, Category="Mission") TArray<FVector> PitchEyes;                          // where they lie in the karabiners of the two bolts (the world's own cm)
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> RibBolt;                         // an anchor of the kind "deviation": the rope keys know what to do with it
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerPlace = FVector(-4.2, -4.4, 0.9);

	// this bank
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> TwigsSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> StaffSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Staff;

	// the line
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> ThrowSpot;               // held: the longer, the farther
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> HaulSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> LetSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> BagSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> OnSpot;                  // he clips on
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Spike;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Stump;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> Bags;
	UPROPERTY(EditAnywhere, Category="Mission") FVector NearAnchor = FVector(-5.0, -1.6, 3.3);
	UPROPERTY(EditAnywhere, Category="Mission") FVector SpikeAt = FVector(-5.0, 10.4, 3.1);
	UPROPERTY(EditAnywhere, Category="Mission") FVector StumpAt = FVector(-5.0, 10.4, 2.65);
	UPROPERTY(EditAnywhere, Category="Mission") FVector GoodAt = FVector(-3.4, 12.6, 2.9);           // between the bolt and the thread
	UPROPERTY(EditAnywhere, Category="Mission") FVector Landing = FVector(-4.7, 10.9, 1.4);
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UMaterialInterface> RopePaint;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Knot;                            // the end that is thrown: knot, krab and a bag of stones; the rope leaves along +X
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Wheel;                           // the pulley; it rolls along +X

	// the other bank
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> TurnSpot;                // a bolt that turns
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> BoltSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> ThreadSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> MoveSpot;                // the line, onto what holds
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> LooseBolt;

	// the camp
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> CampSpots;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> CampThings;              // one for each spot
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> ReadSpot;
	UPROPERTY(EditAnywhere, Category="Mission") FVector HerCampPlace = FVector(10.2, 17.2, 6.0);
	UPROPERTY(EditAnywhere, Category="Mission") FVector Window = FVector(13.85, 14.75, 6.0);

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

protected:
	virtual void BeginPlay() override;

private:
	using EStep = TD::Mission::River::Step;
	enum class ELine : uint8 { None, Flying, Back, Lies };        // the loop: not thrown, on its way, being pulled in again, behind the spike
	struct FRider { AActor* What = nullptr; float At = 0.f, Speed = 0.f, Load = 0.25f, Hangs = 0.72f; bool bBack = false; };     // a bag, or she, on the line

	void BindTo(ATDCharacter* Who);
	void HandleSpot(ATDMissionSpot* Spot);
	void HandleHeld(ATDMissionSpot* Spot, float Progress);
	void HandleLetGo(ATDMissionSpot* Spot);
	void OpenSpots(ATDCharacter* Who);
	void Act(const TD::Mission::River::Cue& Cue, ATDCharacter* Who);
	void Shown(AActor* What, bool bThere) const;
	void Sound(const TCHAR* Path, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	void Loop(FName Name, const FVector& At, float Volume, float Pitch = 1.f);
	USoundBase* Load(const TCHAR* Path);
	FVector Here(const FVector& M) const { return GetActorLocation() + M * 100.0; }
	FVector Local(const FVector& World) const { return (World - GetActorLocation()) / 100.0; }
	void Goes(ATDCharacter* Who, const FVector& Metres, const FVector& LooksAt) const;
	void SheIs(const FVector& Metres, double Yaw, bool bSits);
	void HerAt(const FVector& Metres, double Yaw, bool bSits) const;      // only moves her
	void SheAlong();                                              // goes with him from now on
	void AnHourLater(ATDCharacter* Who);
	void Fade(float From, float To, float Seconds, bool bHold);
	void Card(const FString& Text);
	void Blow(int32 Blasts, const FVector& From, bool bFar);

	TD::Rope::LineAcross TheLine() const;
	FVector FarAnchor() const { return bMoved ? GoodAt : bBroken ? StumpAt : SpikeAt; }
	double Bears() const { return bMoved ? 9.0 : bBroken ? 4.0 : 2.3; }
	FVector OnLine(double Along, double Load) const;              // m: where the rope is, with that load on it there
	void Fall(ATDCharacter* Who, const TCHAR* Why);
	void LightLantern();
	void Bank(ATDCharacter* Who);                                 // out of the water, on this side

	void TickWhistle(float DeltaSeconds, ATDCharacter* Who);
	void TickPitch(ATDCharacter* Who);
	void TickHer(float DeltaSeconds);
	void TickThrow(float DeltaSeconds, ATDCharacter* Who);
	void TickOver(float DeltaSeconds, ATDCharacter* Who);
	void TickRiders(float DeltaSeconds);
	void TickNoise(ATDCharacter* Who);
	void DrawRopes(const ATDCharacter* Who);
	void DrawPitch(const ATDCharacter* Who, TArray<FTransform>& Out);
	bool IsUsingPad() const;

	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = -Wait; AutoPlace = 0; }
	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void AutoWhistle(int32 Blasts);
	double AutoAim(const ATDCharacter* Who, float WithCharge) const;      // how steeply he has to throw, degrees
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	TD::Mission::River::Mission Logic;
	EStep LastStep = EStep::Gap;
	bool bStarted = false;
	FVector Him = FVector::ZeroVector, HimIn1 = FVector::ZeroVector;     // his feet, m, in this frame and in that of the passage
	bool bPart2 = false;
	float EyeEV = 1.f;                                              // how far his eyes have opened: the gallery is wide and black
	FString LastPrompt;
	TWeakObjectPtr<ATDCharacter> BoundTo;
	TSet<TWeakObjectPtr<ATDMissionSpot>> Used;

	// whistle
	TD::Mission::Whistle Pipe;
	int32 Signal = 0, Replies = 0;
	float ReplyIn = -1.f;

	// pitch, bank
	FVector PitchEdge = FVector::ZeroVector;      // where the rope of the pitch lies on the rock
	bool bBolt = false, bRiver = false, bOffRope = false, bWasRope = false, bSheComes = false, bSheIsDown = false, bTwigs = false, bStaff = false;
	float SheClock = 0.f;

	// line
	ELine Line = ELine::None;
	double LineLength = 12.40;
	float Charge = 0.f, StrokeIn = 0.f, BackFor = 0.f;
	bool bHauls = false, bLets = false, bMoved = false, bBroken = false;
	FVector LoopAt = FVector::ZeroVector, LoopV = FVector::ZeroVector;    // world, cm
	int32 Missed = 0, Tried = 0;
	TArray<FRider> Riders;
	int32 BagsOver = 0;
	bool bSheIsOver = false;

	// over
	TD::Rope::Crossing Over;
	bool bOnLine = false, bOver = false, bFalls = false, bStuck = false, bOnBank = false;
	float StuckFor = 0.f, FallFor = 0.f, Sway = 0.f;

	bool bTurned = false, bBoltGood = false, bThread = false, bRead = false;
	int32 Camp = 0;

	float DarkFor = -1.f, HomeIn = 0.f;
	bool bLater = false;
	TSharedPtr<SWidget> CardWidget;
	TSharedPtr<STextBlock> CardText;

	UPROPERTY(Transient) TObjectPtr<UTDNumberDots> Dots;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Ropes;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> LanternLight;
	FVector LampHook = FVector::ZeroVector;                              // where the lantern's cord goes up to
	UPROPERTY(Transient) TObjectPtr<UBoxComponent> Edge;         // nobody walks into the river
	UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundBase>> Heard;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Fades;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAudioComponent>> Loops;

	bool bAuto = false, bQuits = false;
	int32 AutoWrong = 0;                                         // 1: hauls it too tight first, 2: leaves it slack first
	int32 AutoStage = 0, AutoShots = 0, AutoPlace = 0;
	float AutoWait = 0.f, AutoClock = 0.f, AutoStill = 0.f;
	FVector AutoGoal = FVector::ZeroVector;
	double AutoBest = 0.0;
};
