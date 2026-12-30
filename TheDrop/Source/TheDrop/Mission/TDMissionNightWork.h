// THE DROP - mission 3.2 "Night Work" in its level: sixty metres of level, a drill that comes through the roof, and a shelf in the wall of the hole under the night shift's eyes. What it
// wants and says is in TDMission32, who sees him in TDWatched, the lamp's, the drill's and the camera's times in TDNightShift (all plain, tested).
// Frame: where the level comes out into the hole, on the shelf's floor. The shelf runs along a circle: s metres along it, y out into the hole (unreal/Setup/SPEC_M32_NightWork.md).
//   TD_M32 step | goto <step> | auto [quit] [caught]
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDMission32.h"
#include "Mission/TDMissionStage.h"
#include "Mission/TDNightShift.h"
#include "Mission/TDWatched.h"
#include "TDMissionNightWork.generated.h"

class ASpotLight;
class UMaterialInterface;
class UTDPictureTaken;

class UInstancedStaticMeshComponent;
UCLASS()
class THEDROP_API ATDMissionNightWork : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionNightWork();

	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="People") TObjectPtr<ATDPerson> Man;                            // of the night shift, on a rope
	UPROPERTY(EditAnywhere, Category="People") bool bManHangs = false;                              // his pose is one for hanging in a harness, with the rope 20 cm before him
	UPROPERTY(EditAnywhere, Category="Tape") TObjectPtr<ATDMissionSpot> TapeSpot;                     // the roll of black tape: a strip each time
	UPROPERTY(EditAnywhere, Category="Tape") TObjectPtr<ATDMissionSpot> MudSpot;
	UPROPERTY(EditAnywhere, Category="Level") TObjectPtr<AActor> Bit;                                 // origin at its tip, up along +z
	UPROPERTY(EditAnywhere, Category="Level") TObjectPtr<AActor> Slurry;
	UPROPERTY(EditAnywhere, Category="Level") TObjectPtr<AActor> Shine;                               // the light that falls through the hole it leaves
	UPROPERTY(EditAnywhere, Category="Level") FVector Under = FVector(0.0, -30.0, 0.0);               // where it comes through, on the floor
	UPROPERTY(EditAnywhere, Category="Level") double Roof = 2.1;
	UPROPERTY(EditAnywhere, Category="Shelf") double Bends = 60.0;                                    // m: the circle that the wall is part of
	UPROPERTY(EditAnywhere, Category="Shelf") double Reaches = 72.0;
	UPROPERTY(EditAnywhere, Category="Shelf") FVector2D Tub = FVector2D(15.2, 16.9);                  // from, to: along the shelf
	UPROPERTY(EditAnywhere, Category="Shelf") FVector2D Niche = FVector2D(48.6, 50.4);
	UPROPERTY(EditAnywhere, Category="Shelf") TArray<double> Loose = {8.0, 23.0, 30.0, 46.0, 55.0};   // where stones lie on the edge
	UPROPERTY(EditAnywhere, Category="Rim") TObjectPtr<ASpotLight> Lamp;                              // the one that turns
	UPROPERTY(EditAnywhere, Category="Rim") TObjectPtr<AActor> Eye;                                   // the camera with its propellers, its lamp attached
	UPROPERTY(EditAnywhere, Category="Rim") FVector RigAt = FVector(20.0, 60.0, 108.0);               // where the drill's noise comes from
	UPROPERTY(EditAnywhere, Category="Heading") TArray<TObjectPtr<AActor>> Numbers;                   // nine and ten
	UPROPERTY(EditAnywhere, Category="Heading") TObjectPtr<ATDMissionSpot> GaugeSpot;                 // a picture of it

	virtual void Tick(float DeltaSeconds) override;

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
	using EStep = TD::Mission::NightWork::Step;

	FVector On(double At, double From = 0.0, double Up = 0.0) const;    // a place on the shelf, in the actor's frame
	double AlongOf(const FVector& M) const;                             // and back: how far along
	double OutOf(const FVector& M) const;                               // how far from the wall's foot towards the hole
	double Faces(double At) const;                                      // yaw of somebody who looks along it
	void Act(const TD::Mission::NightWork::Cue& Cue, ATDCharacter* Who);
	void TickDrill(float DeltaSeconds, ATDCharacter* Who);
	void TickShift(float DeltaSeconds, ATDCharacter* Who);
	void TickMan(float DeltaSeconds);
	void SmearsHelmet();
	void Again(ATDCharacter* Who);
	double Cover(double At, double From, bool bLow) const;

	TD::Mission::NightWork::Mission Logic;
	TD::Mission::NightShift Shift;
	TD::Mission::Suspicion Rim, Camera;
	EStep LastStep = EStep::Tape;
	bool bStarted = false;

	int32 Bare = 5, Stones = 0;
	bool bMud = false, bDrills = false, bThrough = false, bGone = false, bWindow = false, bHeard = false, bEyeComes = false, bEyeOver = false, bManComes = false, bManHere = false, bManGoes = false, bManGone = false, bIn = false, bTags = false,
		bBox = false, bShot = false, bSeen = false, bLampOff = false;
	float DrillFor = 0.f, Adapts = 0.f, EyeFor = 0.f, ManFor = 0.f, Holds = 0.f;
	TArray<TWeakObjectPtr<class UMaterialInstanceDynamic>> SlurryLooks;
	double S = 0.0, Out = 0.0, LastS = 0.0, Speed = 0.0, EyeS = 0.0, EyeZ = 0.0, ManZ = 24.0;
	TSet<int32> Kicked;
	TArray<TPair<float, bool>> Falls;                                   // stones on their way: s left, and whether somebody will hear it

	UPROPERTY(Transient) TObjectPtr<UTDPictureTaken> Taken;
	bool bAutoCaught = false;

	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> ManRope;
};
