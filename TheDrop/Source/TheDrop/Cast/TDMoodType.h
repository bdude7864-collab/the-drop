// THE DROP - the moods a line or a person can have, for the editor and the talk table. How each of them looks is in TDMood.
#pragma once

#include "CoreMinimal.h"
#include "TDMoodType.generated.h"

UENUM(BlueprintType)
enum class ETDMood : uint8
{
	Unset UMETA(DisplayName="As they are"),
	Calm,
	Stern,
	Worried,
	Pain,
	Afraid,
	Tired,
	Relieved
};

// What is on somebody's face while they do not talk: one mood, and if need be a second one under it.
USTRUCT(BlueprintType)
struct FTDRestingMood
{
	GENERATED_BODY()

	// Unset: what suits who they are (the list is in TDHumanComponent.cpp).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mood")
	ETDMood Mood = ETDMood::Unset;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mood", meta=(ClampMin="0", ClampMax="1"))
	float Strength = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mood")
	ETDMood Under = ETDMood::Unset;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mood", meta=(ClampMin="0", ClampMax="1"))
	float UnderStrength = 0.f;
};
