// THE DROP - mission 3.6 "Theo's Line" in its level (L_M3_TheosLine): crutches in a passage, five things to check on a man, a hand on a rope, a room shown to somebody who lies on his back in
// it, and a hundred and forty metres of hauling with five to one. What is said and when: Mission/TDMission36; the rope as a spring: Mission/TDYoyo; what a hand feels: Mission/TDFeel; the
// strokes: Rope/TDHaul. The level script (unreal/Python/td_ue_theosline.py) places it. Places are metres in the frame of 3.4: x out into the room, y along the wall, z up, the sill is 0.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDFeel.h"
#include "Mission/TDMission36.h"
#include "Mission/TDMissionStage.h"
#include "Mission/TDYoyo.h"
#include "Rope/TDHaul.h"
#include "TDMissionTheo.generated.h"

class ALight;
class UAnimSequence;
class UInstancedStaticMeshComponent;
class UTDCallOutComponent;

UCLASS()
class THEDROP_API ATDMissionTheo : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionTheo();

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Theo;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Ruiz;
	UPROPERTY(EditAnywhere, Category="Mission") TSoftObjectPtr<UAnimSequence> SitAnim;         // against a wall; hanging in his harness; on his back
	UPROPERTY(EditAnywhere, Category="Mission") TSoftObjectPtr<UAnimSequence> HangAnim;
	UPROPERTY(EditAnywhere, Category="Mission") TSoftObjectPtr<UAnimSequence> LieAnim;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Crutches;                  // lean at the wall once he sits
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ALight> HisLamp;                    // on his helmet, shines along +x of its own
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ALight>> Lot;               // everything the drone has, in the middle of the room
	UPROPERTY(EditAnywhere, Category="Mission") TArray<float> LotCandela;

	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> HandLine;                  // the bolt of the short rope he goes down on himself
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Bag;                       // under the rope on the sill
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Clamp;                     // what holds him
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> SecondClamp;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Block;                     // the pulleys at the bolt, and those that run
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Runner;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<AActor> Knot;

	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> SeeSpots;  // legs, waist, chest, helmet, ring
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> FeelSpot;          // the rope over the sill, held on to
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> BoltSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> BagSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> ClampSpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> PulleySpot;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDMissionSpot> PullSpot;          // held on to
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDMissionSpot>> PassSpots; // four at the knot

	UPROPERTY(EditAnywhere, Category="Mission") FVector RopeBolt = FVector(-0.50, 1.49, 1.38);
	UPROPERTY(EditAnywhere, Category="Mission") FVector Edge = FVector(0.04, 1.20, 0.05);      // where the rope runs over the sill
	UPROPERTY(EditAnywhere, Category="Mission") FVector Rebelay = FVector(-0.22, 1.10, -14.0);
	UPROPERTY(EditAnywhere, Category="Mission") FVector SitsAt = FVector(-2.6, -1.18, 0.0);
	UPROPERTY(EditAnywhere, Category="Mission") double SitsYaw = 90.0;
	UPROPERTY(EditAnywhere, Category="Mission") FVector InAt = FVector(-1.7, 0.7, 0.0);        // where he lies once he is in
	UPROPERTY(EditAnywhere, Category="Mission") FVector WaitsAt = FVector(-1.5, -0.1, 0.0);    // the player, at the beginning
	UPROPERTY(EditAnywhere, Category="Mission") FVector PullsAt = FVector(-4.9, 0.35, 0.0);
	UPROPERTY(EditAnywhere, Category="Mission") FVector BlockAt = FVector(-6.30, 1.45, 1.55); // the pulleys that stay; from here to the sill everything that pulls lies on one line
	UPROPERTY(EditAnywhere, Category="Mission") FVector HaulBolt = FVector(-6.32, 1.49, 1.57);
	UPROPERTY(EditAnywhere, Category="Mission") double FloorZ = -140.0;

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
	using EStep = TD::Mission::Line36::Step;
	enum class EIs : uint8 { Away, Sits, OnRope, Lies, Hauled, In };

	void Act(const TD::Mission::Line36::Cue& Cue, ATDCharacter* Who);
	void HandleCalled(FVector At);
	void OpenSpots(const ATDCharacter* Who);
	void TickTheo(float DeltaSeconds, ATDCharacter* Who);
	void TickHaul(float DeltaSeconds, ATDCharacter* Who);
	void TickRopes(const ATDCharacter* Who);
	void TickLean(const ATDCharacter* Who) const;
	void TickLot(float DeltaSeconds);
	void BeginHaul(double RopeM, double ForM);               // he hangs so far under the sill, and has so far to come
	void Poses(const TSoftObjectPtr<UAnimSequence>& Which, bool bSits);
	FVector TheoAt() const;
	TArray<FVector> OverRock(const FVector& From, const FVector& Next);
	TArray<FVector2D> Sill;                                                // the rock under the rope at the sill: m along it from Edge, and its height
	FVector SillWay = FVector::ZeroVector;
	FVector OnLine(double FromEdge) const { return Edge + (BlockAt - Edge).GetSafeNormal() * FromEdge; }      // m along the hauling rope, from the sill inwards
	void ShowRing(bool bShut);
	bool HoldsOn(const ATDCharacter* Who, const ATDMissionSpot* Spot) const;

	TD::Mission::Line36::Mission Logic;
	EStep LastStep = EStep::Meet;
	TD::Feel::WayDown Way;
	TD::Yoyo::Load Load;
	TD::Rope::Haul Haul;
	EIs Is = EIs::Away;
	TWeakObjectPtr<UTDCallOutComponent> BoundCall;

	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Line;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Tackle;

	bool bSeen[TD::Mission::Line36::Checks] = {};
	bool bCalled = false, bLit = false, bOut = false, bBack = false, bBag = false, bClamp = false, bPulleys = false, bHand = false, bNodding = false, bComesIn = false, bRingSet = false;
	float HisCandela = 0.f, HisShare = 1.f;      // of the lamp on his helmet: as it stands in the level, and what is left of it before rock
	int32 Wrong = 0, Passed = 0, Dark = 0;
	double HangsM = 140.0;                   // m under the sill when this part began
	double WasMoved = 0.0, Hauled = 0.0;
	float FeltFor = 0.f, LotFor = -1.f, SwingFor = -1.f, StepIn = 0.f, Comes = -14.f, DarkIn = -1.f, DownBy = 0.f;
};
