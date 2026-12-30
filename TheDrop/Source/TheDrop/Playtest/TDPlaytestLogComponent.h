#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Rope/TDRiggingComponent.h"
#include "TDPlaytestLogComponent.generated.h"

// The playtest log: one CSV per session in Saved/Playtest, to tune the tower from what testers actually did.
// Rope work (clipping in and out, catches, wear, the rope end), every rigging step with its time, falls and injuries,
// a position sample every few seconds, and F8 marks from the tester ("something felt wrong here").
// A summary row on the way out. -TDNoPlaytestLog on the command line turns it off.
UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDPlaytestLogComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDPlaytestLogComponent();

	UPROPERTY(EditAnywhere, Category="Playtest")
	bool bEnabled = true;

	// Seconds between position samples.
	UPROPERTY(EditAnywhere, Category="Playtest", meta=(ClampMin="1"))
	float SampleSeconds = 5.f;

	// Body impacts slower than this are not logged (m/s).
	UPROPERTY(EditAnywhere, Category="Playtest", meta=(ClampMin="0"))
	float MinImpactMps = 1.5f;

	// Adds a row: what happened, a detail, and where the player is.
	UFUNCTION(BlueprintCallable, Category="Playtest")
	void Mark(const FString& Event, const FString& Detail);

	UFUNCTION(BlueprintPure, Category="Playtest")
	FString GetLogPath() const { return LogPath; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	UFUNCTION()
	void HandleStepStarted(ETDRigTask Task, ETDRigStep Step);
	UFUNCTION()
	void HandleStepFinished(ETDRigTask Task, ETDRigStep Step);
	UFUNCTION()
	void HandleRopeCaught(float PeakForceNewtons, float FallFactor);
	UFUNCTION()
	void HandleRopeDamage(int32 ContactIndex, float Damage01);
	UFUNCTION()
	void HandleBodyImpact(float SpeedMetersPerSecond, FVector Normal);
	UFUNCTION()
	void HandleRopeEnd(bool bKnotHeld);
	UFUNCTION()
	void HandleInjured(ETDInjurySeverity Severity, ETDInjuryCause Cause, float Measure);

	void Flush();

	FString LogPath;
	TArray<FString> Pending;
	double StartSeconds = 0.0;
	double NextSample = 0.0;
	double StepStartSeconds = 0.0;
	double StartZ = 0.0;
	double MaxDropM = 0.0;
	bool bWasClipped = false;
	int32 Marks = 0;
	int32 Catches = 0;
	int32 Impacts = 0;
	int32 Injuries = 0;
	int32 StepsDone = 0;
	TMap<int32, int32> WearBandLogged; // rope contact -> last quarter of wear logged
};
