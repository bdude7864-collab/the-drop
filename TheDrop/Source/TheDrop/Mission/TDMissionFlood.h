// THE DROP - mission 2.6 "Flood Pulse" in a level: the pump house at the foot of the winze, the water that comes into it, the one place that stays dry, and nine hours there. What it
// wants and says, how high the water stands and who can stand in it is in TDMission26 (plain, tested). The actor stands in the middle of the pump house's floor, unturned: every place
// is given in metres from there, x along the room, y across it (see unreal/Setup/SPEC_M26_FloodPulse.md).
//   TD_M26 step | goto <step> [scene] | auto [quit] [from <stage>] | level <m>
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission26.h"
#include "TDMissionFlood.generated.h"

class ATDCharacter;
class ATDMissionSpot;
class ATDPerson;
class ATDWadeZone;
class SWidget;
class STextBlock;
class UAnimSequence;
class UAudioComponent;
class UBoxComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UMaterialParameterCollection;
class UPointLightComponent;
class USoundAttenuation;
class USoundBase;
class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDMissionFlood : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionFlood();

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UAnimSequence> HerStand;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UAnimSequence> HerSit;

	// what the water has left
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> LinesSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> PacketSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> ScratchSpot;

	// getting out of its way
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> Bags;                    // the camp, the rope
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> BagSpots;        // the same two, by the rope
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> HandSpot;                // at the ladder: up it goes
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> LadderSpot;              // goes with him
	UPROPERTY(EditAnywhere, Category="Mission") FVector Ladder = FVector(-0.15, 3.30, 0.0);         // its foot; he hangs on its -y side

	// up there
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> TogetherSpot;            // into the foil bag, or back to back
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> FoilBag;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> PipeSpot;                // the bags on the pipe
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> ChalkSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Chalk;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> StubSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> TinSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Tin;                             // with the stub under it
	UPROPERTY(EditAnywhere, Category="Mission") FVector Wick = FVector(0.0, 0.0, 4.6);              // cm, in the tin's own space
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UMaterialInterface> FlameGlow;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> AnswerSpot;              // stands before his eyes while somebody waits for an answer

	// the water, and what it does
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Water;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UMaterialInterface> WaterPaint;          // for what runs along the level; parameters Rough, White
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UMaterialInterface> FallPaint;           // for what comes down the shaft; parameter Amount
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDWadeZone> Wade;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<UMaterialParameterCollection> Lines;     // HighZ, LevelZ, Mud
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<AActor>> Floats;                  // a barrel, timber
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Gantry;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> GantryGone;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Shut;                            // the east heading, before
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Open;                            // and after
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> OpeningSpot;

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

protected:
	virtual void BeginPlay() override;

private:
	using EStep = TD::Mission::FloodPulse::Step;
	using EScene = TD::Mission::FloodPulse::Scene;
	enum class EDark : uint8 { No, Going, Black, Coming };        // between two hours

	void BindTo(ATDCharacter* Who);
	void HandleSpot(ATDMissionSpot* Spot);
	void HandleClimb(ATDMissionSpot* Spot, float Progress);
	void HandleClimbOff(ATDMissionSpot* Spot);
	void OpenSpots(ATDCharacter* Who);
	void Act(const TD::Mission::FloodPulse::Cue& Cue, ATDCharacter* Who);
	void Shown(AActor* What, bool bThere) const;
	void Sound(const TCHAR* Path, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	USoundBase* Load(const TCHAR* Path);
	FVector Here(double X, double Y, double Z) const { return GetActorLocation() + FVector(X, Y, Z) * 100.0; }
	FVector Local(const FVector& World) const { return (World - GetActorLocation()) / 100.0; }
	double FloorAt(double X) const;                            // m, of the level and the room
	void Goes(ATDCharacter* Who, const FVector& Metres, const FVector& LooksAt) const;
	void SheIs(const FVector& Metres, double Yaw, bool bSits);
	void HourComes(int32 Hour, ATDCharacter* Who);             // black, a line of text, and everybody sits where that hour finds them
	void SetHour(int32 Hour, ATDCharacter* Who);
	void NightOver();
	void GetsUp(ATDCharacter* Who);
	void Swept(ATDCharacter* Who);
	void Again(ATDCharacter* Who);
	void Fade(float From, float To, float Seconds, bool bHold);
	void Card(const FString& Text);
	double LevelNow(float DeltaSeconds);
	void TickWater(float DeltaSeconds, ATDCharacter* Who);
	void TickStream();
	void TickClimb(float DeltaSeconds, ATDCharacter* Who);
	void TickHer(float DeltaSeconds, ATDCharacter* Who);
	void TickBags(float DeltaSeconds);
	void TickFloats(float DeltaSeconds);
	void TickFlame(float DeltaSeconds);
	void TickNoise(float DeltaSeconds, ATDCharacter* Who);
	void TickDark(float DeltaSeconds, ATDCharacter* Who);
	void Chill(ATDCharacter* Who, float CoreC, float Seconds);
	bool IsUsingPad() const;
	bool IsLampOn(const ATDCharacter* Who) const;

	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = -Wait; AutoPlace = 0; }
	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	TD::Mission::FloodPulse::Mission Logic;
	EStep LastStep = EStep::Foot;
	EScene LastScene = EScene::Lamps;
	bool bStarted = false;
	FVector Him = FVector::ZeroVector;                         // his feet, m

	double Level = -1.0, Highest = -1.0, FixedLevel = -100.0;
	double FloodClock = -1.0, HourNow = 0.0, FrontAt = -100.0;
	bool bTongue = false;                                        // the water out of the level has a mesh of its own
	float Rough = 0.f, Mud = 0.f, Lost = 0.f;
	int32 Times = 0;                                           // how often it has taken him
	bool bSwept = false, bNightOver = false;

	int32 Carries = INDEX_NONE, Handed = 0;
	TArray<float> BagUp;                                       // 0 on the floor, 1 up there; below 0: not on the line
	TArray<bool> BagThere;
	bool bBagHigh = false;

	bool bClimbs = false, bOnLadder = false, bUp = false, bHeIsUp = false;
	float ClimbT = 0.f, ClimbClock = 0.f, LetGo = 0.f;

	bool bSheGoes = false, bSheIsUp = false, bSheFollows = false;
	float SheFor = 0.f, SheUp = 0.f;

	bool bLines = false, bPacket = false, bScratch = false, bGantryGone = false, bTogether = false, bChalk = false, bCandle = false, bHot = false, bAnswers = false, bAsked = false, bOpening = false;
	float FlameSize = 0.f, CoreGoal = 0.f, Heats = -1.f;

	EDark Darkness = EDark::No;
	float DarkFor = 0.f, CardFor = 0.f, HomeIn = 0.f, SleepsFor = -1.f;
	int32 NextHour = 0;
	FString LastPrompt;
	TWeakObjectPtr<ATDCharacter> BoundTo;
	TSet<TWeakObjectPtr<ATDMissionSpot>> Used;
	TArray<FVector> FloatAt;                                   // phase, how far out, how high it swims

	TSharedPtr<SWidget> CardWidget;
	TSharedPtr<STextBlock> CardText;

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> FlameShape;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> FlameLight;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> LineShape;
	UPROPERTY(Transient) TObjectPtr<UBoxComponent> Guard;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Stream;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Apron;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Roller;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Fall;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> FallLook;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> WaterLook;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundBase>> Heard;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Fades;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAudioComponent>> Loops;
	void Loop(FName Name, const FVector& At, float Volume, float Pitch = 1.f);

	bool bAuto = false, bQuits = false, bSlow = false;
	int32 AutoStage = 0, AutoShots = 0, AutoPlace = 0;
	float AutoWait = 0.f, AutoClock = 0.f, AutoStill = 0.f;
	FVector AutoGoal = FVector::ZeroVector;
	double AutoBest = 0.0;
};
