// THE DROP - the numbers of somebody else's survey in a level (missions 2.7 and 2.8): lets each dot shine for the lamp on his head as such a dot does (TDStations), and knows which
// number he stands at and which one his lamp has found. A tag is an actor whose +X looks out of the rock; its mesh takes the brightness of the dot, cd/m2, as custom primitive data 1.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Mission/TDStations.h"
#include "TDNumberDots.generated.h"

class ATDCharacter;

UCLASS(ClassGroup=(TheDrop))
class THEDROP_API UTDNumberDots : public UActorComponent
{
	GENERATED_BODY()

public:
	void Begin(const TArray<TObjectPtr<AActor>>& InTags, int32 InOnTheWay, AActor* NotInTheWay);
	// Next: the one he is looking for (1 is the first); 0: the one after the last. bCounts: whatever lights up beyond the way is counted now.
	void Look(float DeltaSeconds, const ATDCharacter* Who, int32 Next, bool bCounts);

	int32 GetStood() const { return Stood; }          // the highest number he has stood at
	int32 GetFound() const { return FMath::Max(Found, Stood); }
	int32 GetLit() const { return Lit.Num(); }
	void Set(int32 InStood, int32 InFound) { Stood = InStood; Found = InFound; Finder.Reset(); }

	static constexpr double LampOverEyes = 0.11;       // m
	static constexpr double LampCandela = 1800.0;      // in the middle of the beam

private:
	UPROPERTY(Transient) TArray<TObjectPtr<AActor>> Dots;
	TWeakObjectPtr<AActor> Ignores;
	TD::Mission::StationFinder Finder;
	TArray<float> Glow;                               // cd/m2, as they were set last
	TArray<bool> Seen;                                // nothing in the way, at the last look
	TSet<int32> Lit;
	int32 OnTheWay = 0, Stood = 0, Found = 0, LookAt = 0;
};
