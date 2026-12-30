// THE DROP - what there is to be afraid of in this world, for everybody in it: the Glims, and the loud things that happened lately. How
// much of it frightens whom is worked out in TDFear.
//
// Whatever goes off, breaks or groans tells it with one line: UTDFearSubsystem::ReportScare(this, Where, 0.5f, 1500.f);
// TD_Fear 0.7 holds everybody at that level, TD_Fear off lets go of them, TD_Fear startle makes them start.
#pragma once

#include "CoreMinimal.h"
#include "Cast/TDFear.h"
#include "Subsystems/WorldSubsystem.h"
#include "TDFearSubsystem.generated.h"

class ATDGlim;

UCLASS()
class THEDROP_API UTDFearSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	// 0 to 1: how much there is to be afraid of for somebody whose eyes are at Where. OutThreat is the place it comes from; it stays as
	// it is when there is nothing. Who does not frighten themselves. The level a person feels follows this (TD::Cast::Fear).
	float FearAt(const FVector& Where, const AActor* Who, FVector& OutThreat);

	// Something loud or terrible happened. Strength 0 to 1, Radius in cm: less and less up to there; 0: the same everywhere.
	static void ReportScare(const UObject* From, const FVector& Where, float Strength, float Radius);
	// Somebody fired a gun.
	static void ReportShot(const UObject* From, const FVector& Where);

	// From the console: the level everybody is held at, below 0 for nobody, and how often they were made to start.
	float GetHeld() const { return Held; }
	int32 GetStartles() const { return Startles; }
	void Hold(float Level) { Held = Level; }
	void StartleAll() { ++Startles; }

private:
	struct FScare
	{
		FVector Where = FVector::ZeroVector;
		float Strength = 0.f;
		float Radius = 0.f;
		double At = 0.0;                            // s, the world's time
		bool bShot = false;
		TWeakObjectPtr<const AActor> By;
	};

	// What somebody makes of the Glim that frightens them most: looking takes a trace, so it is not done in every frame.
	struct FSeen
	{
		double At = -10.0;
		double ClearAt = -10.0;                     // when nothing was between them the last time
		TD::Cast::FearInput In;
		TWeakObjectPtr<ATDGlim> Glim;
	};

	void Add(const UObject* From, const FScare& Scare);
	const FSeen& Look(const FVector& Where, const AActor* Who, double Now);

	TArray<FScare> Scares;
	TArray<TWeakObjectPtr<ATDGlim>> Glims;
	double GlimsAt = -10.0;
	TMap<TWeakObjectPtr<const AActor>, FSeen> Seen;
	float Held = -1.f;
	int32 Startles = 0;
};
