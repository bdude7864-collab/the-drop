// THE DROP - Eli's strength, sleep and eyes in the world: how hard he works goes into TD::Body::Tired, and what comes out shows on him and not on a
// bar. He breathes hard and one sees and hears it, climbs slower, can't run any more until he has his breath back, and over the hours he gets thirsty,
// hungry and sleepy. At a camp there is tea, food, and (when tired, calm, safe from awake Glims and allowed by the mission) Sleep at the kit bag.
// Worn out, his eyelids blink slowly and far-away things go soft (scaled by the head-movement setting).
#pragma once

#include "CoreMinimal.h"
#include "Body/TDSleep.h"
#include "Body/TDTired.h"
#include "Components/ActorComponent.h"
#include "TDTiredComponent.generated.h"

class ATDCamp;
class STDEyelidsOverlay;
class UPostProcessComponent;
class UTDColdComponent;

UCLASS(ClassGroup = (TheDrop), meta = (BlueprintSpawnableComponent))
class THEDROP_API UTDTiredComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDTiredComponent();

	// How hard he breathes, 0 to 1.
	float GetBreathing() const { return static_cast<float>(Tired.GetBreathing()); }

	// He has to get his breath back before he can run again.
	bool IsSpent() const { return Tired.IsSpent(); }

	// How fast he climbs (1 rested), how many times as long his hands take (1 awake), and how blurred he sees (0..1).
	float GetClimbSpeed() const { return static_cast<float>(Tired.GetClimbSpeed()); }
	float GetHandTime() const { return static_cast<float>(Tired.GetHandTime()); }
	float GetBlur() const { return static_cast<float>(Tired.GetBlur()); }
	float GetEffectiveBlur() const { return LastEffectiveBlur; }
	float GetLidClosure() const { return LastLidClosure; }

	// Camp sleep checks and execution (Camp/TDCamp kit bag hold 1.5 s, or console TD_Sleep).
	bool CanSleep(TD::Body::SleepRefusal* OutWhy = nullptr) const;
	bool StartSleep(const ATDCamp* AtCamp = nullptr);
	bool TrySleepFromConsole();
	bool IsSleeping() const { return bSleeping; }
	void TriggerBlinkNow();

	void Set(float Breath, float AwakeHours, float Hunger, float Thirst);
	FString Describe() const;

	// Rope, metalwork, rescue kit.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "The Drop")
	float LoadKg = 12.f;

	// s at a camp until a full meal is eaten and a full bottle drunk.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "The Drop")
	float MealSeconds = 90.f;

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	TD::Body::SleepSituation GatherSleepSituation() const;
	bool DoesMissionAllowSleep() const;
	void EnsureVisuals();
	void TearDownVisuals();
	void TickSleep(float DeltaTime);
	void ApplySkippedSleepHours(double Hours);
	void FinishSleep();
	void TickEyes(float DeltaTime);
	void Speak(const FText& Line, const TCHAR* Mark) const;

	TD::Body::Tired Tired;
	TD::Body::TiredEyes Eyes;
	bool bAtCamp = false;

	bool bSleeping = false;
	bool bSleepTimeApplied = false;
	float SleepElapsed = 0.f;
	double SleepHoursPending = 0.0;
	FText SleepCaption;
	TWeakObjectPtr<const ATDCamp> SleepCamp;

	float FocusDistanceCm = 200.f;
	float TargetFocusCm = 200.f;
	float FocusTraceLeft = 0.f;
	float LastEffectiveBlur = 0.f;
	float LastLidClosure = 0.f;

	TSharedPtr<STDEyelidsOverlay> EyelidsOverlay;

	UPROPERTY(Transient)
	TObjectPtr<UPostProcessComponent> BlurPostProcess;

	UPROPERTY(Transient)
	TObjectPtr<UTDColdComponent> Chill;
};
