// THE DROP - mission 5.1 "First Official Line" in its level (L_M5_FirstLine): five things to check on a lad, two ropes down to where bus 41 was, his rope in both hands from below, six moves to
// watch, and something that climbs up after them. What is said and when: Mission/TDMission51; how he comes down, what goes wrong and what climbs: Mission/TDPupil. The level script
// (unreal/Python/td_ue_firstline.py) places it. Places are metres in a frame of its own: the middle of the lip is 0, x goes out into the hole, y along the edge to the right, z up.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDMission51.h"
#include "Mission/TDMissionStage.h"
#include "Rope/TDRopeSolver.h"
#include "TDMissionPupil.generated.h"

class ALight;
class UAnimSequence;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

// The evening at one time of the day. The sun goes down behind whoever looks into the hole: what it lights is the other side.
USTRUCT(BlueprintType)
struct FTDEvening
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category="Evening") float Hour = 16.5f;
	UPROPERTY(EditAnywhere, Category="Evening") float SunUp = 30.f;           // degrees
	UPROPERTY(EditAnywhere, Category="Evening") float SunAt = 100.f;          // yaw of the place in the sky where it stands
	UPROPERTY(EditAnywhere, Category="Evening") float Lux = 7.f;
	UPROPERTY(EditAnywhere, Category="Evening") float Kelvin = 5400.f;
	UPROPERTY(EditAnywhere, Category="Evening") float Sky = 2.6f;
	UPROPERTY(EditAnywhere, Category="Evening") FLinearColor Mist = FLinearColor(0.5f, 0.52f, 0.55f);
	UPROPERTY(EditAnywhere, Category="Evening") FLinearColor Glow = FLinearColor(0.9f, 0.77f, 0.6f);
	UPROPERTY(EditAnywhere, Category="Evening") float Bias = 0.f;             // of the exposure
	UPROPERTY(EditAnywhere, Category="Evening") float Lamps = 0.f;            // how much of the lamps at the edge there is, 0 to 1
	UPROPERTY(EditAnywhere, Category="Evening") float Moon = 0.f;             // lux
	UPROPERTY(EditAnywhere, Category="Evening") float Eye = 0.5f;             // how far the eye opens (EV): in the shade of a day much farther than at night,
	UPROPERTY(EditAnywhere, Category="Evening") float EyeByLamp = 2.6f;       // and with his white lamp on
};

UCLASS()
class THEDROP_API ATDMissionPupil : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionPupil();

	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	// ---- who is there
	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<ATDPerson> Callum;
	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<ATDPerson> Theo;
	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<ATDPerson> Lena;
	UPROPERTY(EditAnywhere, Category="People") TArray<TObjectPtr<AActor>> Gone;              // who and what is not there any more when it is dark: Lena, the others
	UPROPERTY(EditAnywhere, Category="People") TSoftObjectPtr<UAnimSequence> StandLoop;
	UPROPERTY(EditAnywhere, Category="People") TSoftObjectPtr<UAnimSequence> RopeLoop;       // down the rope, a hand over the descender and one under it
	UPROPERTY(EditAnywhere, Category="People") TSoftObjectPtr<UAnimSequence> FrozenLoop;     // both arms round it
	UPROPERTY(EditAnywhere, Category="People") TSoftObjectPtr<UAnimSequence> ClimbLoop;
	UPROPERTY(EditAnywhere, Category="People") TSoftObjectPtr<UAnimSequence> SitLoop;        // on the ground
	UPROPERTY(EditAnywhere, Category="People") TSoftObjectPtr<UAnimSequence> WorkLoop;       // at the bolt
	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<UStaticMesh> Clipboard;               // in Lena's hands
	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<AActor> FormLater;                  // and on Theo's knees, once she has gone for chips
	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<UStaticMesh> HeldAscender;            // in Callum's right hand while he climbs
	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<ALight> HisLamp;                   // on his helmet, shines along +x of its own
	UPROPERTY(EditAnywhere, Category="People") double RingUp = 1.08;                         // m over the floor of his loops that the rope begins, and how far before him
	UPROPERTY(EditAnywhere, Category="People") double RingOut = 0.26;

	// ---- places
	UPROPERTY(EditAnywhere, Category="Places") FVector StartsAt = FVector(-5.2, 0.6, 0.0);
	UPROPERTY(EditAnywhere, Category="Places") FVector WaitsAt = FVector(-2.4, -1.3, 0.0);   // Callum, while he is checked
	UPROPERTY(EditAnywhere, Category="Places") double WaitsYaw = 180.0;
	UPROPERTY(EditAnywhere, Category="Places") FVector TiedAt = FVector(-1.6, -1.25, 0.1);   // the bolt of his rope
	UPROPERTY(EditAnywhere, Category="Places") FVector OverAt = FVector(0.05, -1.25, 0.05);  // where it goes over the edge
	UPROPERTY(EditAnywhere, Category="Places") FVector Foot = FVector(0.1, -1.25, -56.6);    // on the shelf under it
	UPROPERTY(EditAnywhere, Category="Places") FVector MyFoot = FVector(0.1, 0.0, -56.6);    // on the shelf under Eli's own
	UPROPERTY(EditAnywhere, Category="Places") FVector SeatAt = FVector(3.0, -3.0, -57.5);   // where the back seat was
	UPROPERTY(EditAnywhere, Category="Places") double SeatYaw = 0.0;
	UPROPERTY(EditAnywhere, Category="Places") FVector BoltAt = FVector(-0.9, -1.6, -55.2);  // in the wall beside the foot of his rope
	UPROPERTY(EditAnywhere, Category="Places") FVector BoltOut = FVector(1.0, 0.0, 0.0);
	UPROPERTY(EditAnywhere, Category="Places") FVector RestsAt = FVector(-2.0, -1.5, 0.0);   // up again
	UPROPERTY(EditAnywhere, Category="Places") double RestsYaw = 180.0;
	UPROPERTY(EditAnywhere, Category="Places") double ShelfOut = 9.0;                        // m from the wall to its edge

	// ---- what one can do
	UPROPERTY(EditAnywhere, Category="Spots") TArray<TObjectPtr<ATDMissionSpot>> SeeSpots;   // legs, waist, chest, helmet, descender
	UPROPERTY(EditAnywhere, Category="Spots") TObjectPtr<ATDMissionSpot> RopeSpot;           // his rope, at its foot
	UPROPERTY(EditAnywhere, Category="Spots") TObjectPtr<ATDMissionSpot> TightSpot;          // held on to; goes with the eyes: whoever holds a rope looks at the one who hangs on it
	UPROPERTY(EditAnywhere, Category="Spots") TObjectPtr<ATDMissionSpot> StopSpot;
	UPROPERTY(EditAnywhere, Category="Spots") TObjectPtr<ATDMissionSpot> DoItSpot;
	UPROPERTY(EditAnywhere, Category="Spots") TObjectPtr<ATDMissionSpot> LineSpot;           // his own rope, at the foot

	// ---- what hangs on his rope while he changes over
	UPROPERTY(EditAnywhere, Category="Gear") TObjectPtr<AActor> Descender;
	UPROPERTY(EditAnywhere, Category="Gear") TObjectPtr<AActor> ChestAscender;
	UPROPERTY(EditAnywhere, Category="Gear") TObjectPtr<AActor> HandAscender;
	UPROPERTY(EditAnywhere, Category="Gear") TObjectPtr<AActor> TailHook;

	// ---- the evening
	UPROPERTY(EditAnywhere, Category="Evening") TArray<FTDEvening> Evening;
	UPROPERTY(EditAnywhere, Category="Evening") TObjectPtr<AActor> Sun;
	UPROPERTY(EditAnywhere, Category="Evening") TObjectPtr<AActor> SkyLamp;
	UPROPERTY(EditAnywhere, Category="Evening") TObjectPtr<AActor> Air;
	UPROPERTY(EditAnywhere, Category="Evening") TObjectPtr<AActor> Eye;
	UPROPERTY(EditAnywhere, Category="Evening") TObjectPtr<AActor> Moon;
	UPROPERTY(EditAnywhere, Category="Evening") TArray<TObjectPtr<ALight>> EdgeLamps;
	UPROPERTY(EditAnywhere, Category="Evening") TArray<float> EdgeCandela;

	// ---- what climbs after them
	UPROPERTY(EditAnywhere, Category="Light") TObjectPtr<AActor> Star;                       // a small glowing ball
	UPROPERTY(EditAnywhere, Category="Light") TObjectPtr<AActor> Body;                       // what carries it, as far as one sees of it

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
	using EStep = TD::Mission::First51::Step;
	enum class EIs : uint8 { Edge, OnRope, Walks, Sits, Returns, Works, Climbs, Up };

	void Act(const TD::Mission::First51::Cue& Cue, ATDCharacter* Who);
	void OpenSpots(ATDCharacter* Who);
	void TickCallum(float DeltaSeconds, ATDCharacter* Who);
	void TickHold(float DeltaSeconds, ATDCharacter* Who);
	void TickLight(float DeltaSeconds, ATDCharacter* Who);
	void TickRopes(float DeltaSeconds, ATDCharacter* Who);
	void TickGear(ATDCharacter* Who);
	void TickMine(float DeltaSeconds, ATDCharacter* Who);
	void TickEvening(float DeltaSeconds, const ATDCharacter* Who, bool bAtOnce = false);
	void TickSounds(float DeltaSeconds, const ATDCharacter* Who);
	void TickSafety(float DeltaSeconds, ATDCharacter* Who);
	void Black();                                                                            // for a second and a half; what happens in it is Turned
	void Turned(ATDCharacter* Who);
	void Poses(const TSoftObjectPtr<UAnimSequence>& Which, bool bSits, float Seconds = 0.f);
	void Is_(EIs Now);
	void Glides(const FVector& Metres, double Yaw, float Seconds);                           // the last step to a place, and round to where he looks there
	void ShowFault(bool bWrong);
	void LampOfHis(float DeltaSeconds);
	void FeelWall();                                                                         // where the rock is along his rope
	double OutAt(double Z) const;                                                            // how far out he hangs at that height
	void Taut(const FVector& From, const FVector& To, TArray<FVector>& Out) const;            // the rope between them, over whatever rock is in its way
	void Dress();                                                                            // what somebody holds, once the people are dressed
	void Wears(FName Slot, bool bThere, const TCHAR* Own);
	FVector RingAt() const;                                                                  // where his harness is on the rope
	FVector HeadAt() const;
	double HisTurn() const;
	bool HoldsOn(const ATDCharacter* Who, const ATDMissionSpot* Spot) const;
	FVector MyKnot() const;                                                                  // where his own rope is tied, world

	TD::Mission::First51::Mission Logic;
	TD::Mission::First51::Input In;
	EStep LastStep = EStep::Meet;
	TD::Pupil::Belay Way;
	TD::Pupil::Watch Moves;
	TD::Pupil::Climber Light;
	EIs Is = EIs::Edge;
	TWeakObjectPtr<UAnimSequence> Posed;

	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Line;                      // his rope
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Mine;                      // Eli's, while he is not on it
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Tails;                     // what goes from his harness to the bolt and to the ascender
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Shine;                             // the light's own light

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> HeldForm;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> HeldGrip;
	TArray<FVector> Wall;                                 // z, the rock's x there at its most, and right behind the rope
	TArray<double> Outs;                                 // and how far out that keeps him
	bool bOwnDescender = true, bOwnAscender = true, bFaultSet = false;

	// what he has done
	bool bHands = false, bTight = false, bWord = false, bBeside = false, bInFace = false, bMoves = false, bClimbs = false, bRigs = false, bParked = false, bEverDown = false;
	FVector HoldsFrom = FVector::ZeroVector;            // where he stood when he took hold of it
	FVector GlideFrom = FVector::ZeroVector, GlideTo = FVector::ZeroVector;                  // world
	double GlideYaw0 = 0.0, GlideYaw1 = 0.0;
	float GlideIn = 0.f, GlideFor = 0.f, GetsUpIn = -1.f;
	float RightIn = -1.f, PullNow = 0.f, HumNow = 0.f, HearsFor = 0.f;
	TD::Pupil::News Stopped = TD::Pupil::News::None;
	TD::Pupil::Act StoppedAt;
	float StopIn = 0.f;

	// what is on his rope just now
	bool bTail = false, bDescender = true, bChest = false, bHand = false, bSafety = false;
	float GateFor = 0.f;

	// the climb
	double Up = 0.0, ClimbAt = 0.0;
	float RedIn = 0.f, NoWhiteFor = 0.f;
	bool bHisLamp = false, bHisRed = false;

	// the light
	float StarBob = 0.f, SkitterIn = 0.f, GlareNow = 0.f;

	// his own rope, while it hangs there without him
	TD::Rope::RopeSolver Parked;
	float ParkIn = 0.f;

	// what comes out of the dark
	float DarkIn = -1.f;
	int32 Dark = 0;
	enum class ETurn : uint8 { None, Again, Back } Turn = ETurn::None;
	float TugsFor = -1.f;
	int32 Tugged = 0;
	bool bLeft = false;                                  // Lena has gone for chips

	// the day
	float Hour = 16.5f, WantsHour = 16.5f, SunIn = 0.f;
	float DayBias = 0.f, EyeNow = 99.f;

	// falling
	FVector Safe = FVector::ZeroVector;
	FRotator SafeLook = FRotator::ZeroRotator;
	float SafeIn = 0.f, FallsFor = 0.f;

	int32 Placed = 0;                                    // a script puts him down there: how far that is
	float PlaceIn = 0.f;
};
