// THE DROP - mission 1.1 in a level: runs TD::Mission::Bridge11 (Mission/TDMission11) on the player's rope state and
// acts on its cues: radio lines from DT_TD_Radio, help at the foot of the screen, and at the collapse a distant rumble,
// the bridge cables humming, a tremor, a push that swings Eli on his rope, and the power going in Low Bank across the
// river (Mission/TDCollapse has the timing). Placed in L_M1_Graybridge by unreal/Python/td_ue_graybridge.py.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission11.h"
#include "TDMissionBridge.generated.h"

class ATDMissionSpot;
class ATDNightLevel;
class ULightComponent;
class UMaterialInstanceDynamic;
class USoundBase;

UCLASS()
class THEDROP_API ATDMissionBridge : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionBridge();

	virtual void Tick(float DeltaSeconds) override;

	// the walkway's height in the level, cm
	UPROPERTY(EditAnywhere, Category="Mission")
	float DeckZCm = 3018.f;

	UPROPERTY(EditAnywhere, Category="Mission")
	TSoftObjectPtr<USoundBase> RumbleSound;

	UPROPERTY(EditAnywhere, Category="Mission")
	TSoftObjectPtr<USoundBase> CableHumSound;

	// The push the swaying bridge gives Eli on his rope at the collapse, N at its strongest: along the bridge and a
	// little away from the steel. A low head-motion setting takes it down with the tremor.
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector RopePush = FVector(43.0, -14.0, 0.0);

	// The crew van's amber light bar: lights and meshes tagged TD_Beacon flash twice every 1.2 s, as roadworks beacons do.
	UPROPERTY(EditAnywhere, Category="Mission")
	float BeaconIntensity = 900.f;

	// Whether Eli may sleep at a camp during this mission (false in 1.1 to 1.3, where people are waiting for him).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mission")
	bool bMaySleep = false;

	// Low Bank goes: the rumble, the tremor, the push and the blackout. The mission's own cue, or TD_M11 collapse.
	void Collapse();

	// The spot at the crew's van (SpotId Truck, or Van), nullptr if the level has none. It can be used once the mission
	// is over and Eli is off the rope, and takes him to mission 1.2 (ATDMissionSpot::OpenLevel).
	ATDMissionSpot* FindVan() const;

	// For TD_M11: the step the mission is at.
	FString GetStepText() const { return FString(UTF8_TO_TCHAR(TD::Mission::StepName(Logic.GetStep()))); }

protected:
	virtual void BeginPlay() override;

private:
	void Act(const TD::Mission::Cue& Cue, APawn* Pawn);
	void FindBeacons();
	// Everything tagged TD_Blackout in the level: lamps (lights) and what shines without one (their lit faces, a sign).
	void FindBlackout();
	void TickCollapse(float DeltaSeconds, APawn* Pawn);
	// 0: Low Bank is lit, 1: dark. The city's windows follow the scalar Blackout on MPC_TD_Weather.
	void SetBlackout(float Blackout);

	TD::Mission::Bridge11 Logic;
	// held by the reflection system: a mesh or a light that goes (streamed out, destroyed) can't leave a freed one here
	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> BeaconGlow;
	UPROPERTY(Transient)
	TArray<TObjectPtr<ULightComponent>> BeaconLights;
	bool bBeaconOn = false;
	bool bBeaconNoted = false;   // the first flash is logged once
	bool bLampSet = false;       // the head lamp has been switched on for the job
	bool bOver = false;          // all steps done; the van waits for him to unclip

	UPROPERTY(Transient)
	TArray<TObjectPtr<ULightComponent>> PowerLights;
	TArray<float> PowerLightsFull;   // their intensity with the power on
	UPROPERTY(Transient)
	TArray<TObjectPtr<AActor>> PowerActors;
	TWeakObjectPtr<ATDNightLevel> Night;
	float BlackoutNow = 0.f;
	double CollapseSeconds = -1.0;   // since Low Bank went; below 0 when nothing is going on
	FVector HungAt = FVector::ZeroVector;   // where Eli hung when it began, and how far he swung (for the log)
	double Swung = 0.0;
	TD::Mission::Step11 LastStep = TD::Mission::Step11::Start;
};
