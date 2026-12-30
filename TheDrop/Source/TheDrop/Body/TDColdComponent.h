// THE DROP - Eli and the cold, in the world: the rain on him, the water he stands in, how hard he works and a camp to get warm at go into
// TD::Body::Cold. What comes out of it shows on him and not on a bar: his hands shiver (TDNerveComponent), what he does with them takes longer
// (backpack, lamp cell, climbing), and now and then he says something about it. TD_Cold prints it, TD_Cold 35.4 1 makes him that cold and wet.
#pragma once

#include "CoreMinimal.h"
#include "Body/TDCold.h"
#include "Components/ActorComponent.h"
#include "TDColdComponent.generated.h"

UCLASS(ClassGroup = (TheDrop), meta = (BlueprintSpawnableComponent))
class THEDROP_API UTDColdComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDColdComponent();

	// How much his hands shake with cold at this moment, 0 to 1. It comes in waves.
	float GetShake() const { return static_cast<float>(Cold.GetShake()); }

	// How many times as long everything takes that he does with his hands: 1 warm, 2.75 at worst.
	float GetHandTime() const { return static_cast<float>(Cold.GetHandTime()); }

	// How fast he works on the rope: 1 warm, 0.55 at worst.
	float GetRopeSpeed() const { return static_cast<float>(Cold.GetRopeSpeed()); }

	// How hard he works at the moment, 0 to 1, and whether he is at a camp (TDTiredComponent goes by them too).
	float GetEffort() const { return static_cast<float>(Place.Effort); }
	bool IsAtCamp() const { return Place.bStove; }

	// degrees Celsius, and his clothes: 0 dry, 1 soaked
	float GetCore() const { return static_cast<float>(Cold.GetCore()); }
	float GetWet() const { return static_cast<float>(Cold.GetWet()); }

	void Set(float CoreC, float Wet);
	void WarmUp();
	void PassAtCamp(double Hours);
	FString Describe() const;

	// The night of the collapse, in the open. Under a roof there is no wind.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "The Drop")
	float AirC = 9.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "The Drop")
	float WindKmh = 8.f;

	// This near to a camp he gets warm.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "The Drop")
	float CampCm = 300.f;

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	TD::Body::ColdPlace LookRound(float Seconds);
	void Speak(TD::Body::ColdStage Stage) const;

	TD::Body::Cold Cold;
	TD::Body::ColdPlace Place;
	FVector LastAt = FVector::ZeroVector;
	bool bHasLast = false;
	float LookIn = 0.f;
};
