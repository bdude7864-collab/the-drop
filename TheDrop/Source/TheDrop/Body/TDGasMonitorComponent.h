// THE DROP - Eli's gas detector, and what the gas does to him (Layer 2: "gas detection"). A single-gas H2S monitor
// clipped to the chest strap, the kind rope-access crews wear for confined spaces: it reads parts per million and
// alarms at 10 ppm (A1: a beep a second) and 15 ppm (A2: fast double beeps), with the reading in the corner of your
// eye. The body: rotten eggs from the first whiff; from about 50 ppm the eyes sting and the view closes in; from about
// 100 ppm the smell goes, because the gas has numbed it, and only the detector says it's there; from 150 ppm you're
// dizzy and slow. Breathe enough of it (the dose is in ppm-minutes) and you black out, and come to at your last camp
// with a splitting head. Rated T: no fits, just the dark.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TDGasMonitorComponent.generated.h"

class SBorder;
class SBox;
class STextBlock;
class USoundBase;

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDGasMonitorComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDGasMonitorComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UPROPERTY(EditAnywhere, Category="Gas")
	float AlarmLow = 10.f;

	UPROPERTY(EditAnywhere, Category="Gas")
	float AlarmHigh = 15.f;

	// Breathed in, ppm-minutes, before you black out (300 ppm: 50 s).
	UPROPERTY(EditAnywhere, Category="Gas", meta=(ClampMin="10"))
	float BlackoutDose = 250.f;

	float GetPpm() const { return Ppm; }
	float GetLel() const { return Lel; }
	float GetDose() const { return Dose; }
	void SetDose(float InDose) { Dose = FMath::Max(InDose, 0.f); }
	void ClearAfterSleep();

	// Dead air: how much oxygen (per cent) there is at the meter, whether he has one with him, and how far what he has breathed closes the picture in (0 to 1).
	// A mission that has such air tells it every frame (mission 2.5); half a second without a word and it is over. A2 comes at 18 per cent, A1 at 19.5.
	void SetDeadAir(float OxygenAtMeter, bool bMeter, float InDim);
	// The meter shows its reading for so long although nothing is wrong: he holds it somewhere.
	void ShowOxygen(float Seconds) { ShowsFor = Seconds; }
	float GetOxygen() const { return Oxygen; }
	// His legs go. While it is dark, Then puts everything back to where it goes on.
	void FaintNow(const FText& Why, TFunction<void()> Then);
	bool IsOut() const { return Out != EOut::Awake; }

	// How much of your pace the gas leaves you (dizzy past 150 ppm).
	float GetSpeedMultiplier() const;

private:
	enum class EOut : uint8 { Awake, Going, Out, Waking };

	void ShowReadout(bool bShow);
	void Toast(const FText& Text, float Seconds);
	void ApplyEyes(float Strength);
	void TickBlackout(float DeltaTime);

	float Oxygen = 20.9f;                    // what it shows: the cell takes its time
	float OxygenThere = 20.9f;
	float Dim = 0.f;
	float DeadFor = 0.f;                     // s until it is over if nobody says anything
	float ShowsFor = 0.f;
	bool bOxygen = false;
	TFunction<void()> WhileOut;
	float Ppm = 0.f;
	float Lel = 0.f;
	float Dose = 0.f;
	float Eyes = 0.f;
	float BeepTimer = 0.f;
	float NumbFor = 0.f;
	float LastWhiff = -1000.f;
	bool bNumbed = false;
	int32 Alarm = 0;
	EOut Out = EOut::Awake;
	float OutTime = 0.f;
	FVector LastClean = FVector::ZeroVector;
	bool bHaveClean = false;

	float BaseVignette = 0.4f;
	bool bBaseSaved = false;

	TSharedPtr<SBox> Readout;
	TSharedPtr<STextBlock> ReadoutText;
	TSharedPtr<SBorder> Black;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> Beep;
};
