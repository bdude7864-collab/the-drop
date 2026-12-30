// THE DROP - a strip of wall that stones come down: pebbles first, then what they were the warning of. TD::Mission::Rockfall
// (Mission/TDRockfall) says when and in which lane; this lets them fall and be heard, and knows what one does to him. Rope teams
// shout "Below!" and get against the wall, under something.
// Console: TD_Rocks small|medium|large|pebbles lets one fall in his lane in the nearest zone; TD_Rocks alone says how things stand.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDRockfall.h"
#include "TDRockfallZone.generated.h"

class ATDCharacter;
class USoundAttenuation;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;
class UTDDustComponent;

UCLASS()
class THEDROP_API ATDRockfallZone : public AActor
{
	GENERATED_BODY()

public:
	ATDRockfallZone();

	// The actor stands at the wall in the middle of the strip. Across runs along the wall, OutOfWall away from it (unit vectors).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks")
	FVector Across = FVector(0.0, 1.0, 0.0);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks")
	FVector OutOfWall = FVector(1.0, 0.0, 0.0);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks", meta=(ClampMin="40", ForceUnits="cm"))
	float LaneWidth = 90.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks", meta=(ClampMin="3", ClampMax="9"))
	int32 Lanes = 5;

	// He is in it between these heights (world), as long as he is within Depth of the wall.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks")
	float TopZ = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks")
	float BottomZ = -5700.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks", meta=(ClampMin="100", ForceUnits="cm"))
	float Depth = 480.f;

	// Where the stones start (world); never more than 32 m above him.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks")
	float SourceZ = -300.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks", meta=(ClampMin="0", ClampMax="1"))
	float Unrest = 0.35f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks")
	bool bActive = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks")
	FName ZoneId;

	// About a metre across each; they are scaled to the size that falls. Empty: the broken limestone of the hole.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks")
	TArray<TSoftObjectPtr<UStaticMesh>> Pebbles;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks")
	TArray<TSoftObjectPtr<UStaticMesh>> Small;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks")
	TArray<TSoftObjectPtr<UStaticMesh>> Medium;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rocks")
	TArray<TSoftObjectPtr<UStaticMesh>> Large;

	void SetActive(bool bInActive);
	// Nothing new begins while somebody speaks.
	void SetHold(bool bInHold) { bHold = bInHold; }
	// One comes down whatever the dice say: pebbles at once, the stone after the warning. Lane -1: his own, and then it comes to where he is
	// now: whoever has moved an arm's length away by then is safe.
	void Fall(TD::Mission::RockSize Size, int32 Lane = -1);

	bool IsWarning() const { return Logic.IsWarning(); }
	int32 LaneOf(const FVector& At) const;       // -1: not in this strip
	bool IsSheltered(const FVector& At) const;   // something of the level is over this place
	int32 GetHits() const { return Hits; }
	int32 GetStonesFallen() const { return StonesFallen; }
	FString Describe() const;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	struct FStone
	{
		TWeakObjectPtr<UStaticMeshComponent> Body;
		FVector Speed = FVector::ZeroVector;      // cm/s
		FVector SpinAxis = FVector::UpVector;
		float Spin = 0.f;                         // deg/s
		float SizeCm = 5.f;
		TD::Mission::RockSize Kind = TD::Mission::RockSize::Small;
		float Age = 0.f;
		float TouchIn = 0.5f;                     // s until it touches the wall again
		int32 Touches = 0;
		bool bPassed = false;                     // it has hit him or gone by him
		bool bRests = false;
	};

	void Begin(const TD::Mission::RockfallDrop& Drop, const ATDCharacter* Who);
	void Add(TD::Mission::RockSize Kind, const FVector& At, float SizeCm, const FVector& Speed);
	bool Move(FStone& Stone, float Dt, ATDCharacter* Who);      // false: it is gone
	void PassHim(FStone& Stone, const FVector& From, const FVector& To, ATDCharacter* Who);
	void Knock(const FVector& At, float SizeCm, float Speed, bool bOnHelmet = false);
	double WallAt(double Along, double Z) const;                // cm out of the actor's plane where the wall is
	UStaticMesh* MeshFor(TD::Mission::RockSize Kind);
	void Jolt(ATDCharacter* Who, float Strength);
	void TickJolt(float DeltaSeconds, ATDCharacter* Who);

	TD::Mission::Rockfall Logic;
	TArray<FStone> Stones;
	bool bHold = false;
	float QuietFor = 0.f;        // s after a hit in which nothing new begins
	float ShelterIn = 0.f;
	bool bSheltered = false;
	int32 HisLane = -1;
	int32 Hits = 0;
	int32 StonesFallen = 0;
	FVector2D Aim = FVector2D::ZeroVector;      // along the wall and out of it, cm: where he was when the pebbles came
	bool bAimed = false;
	float JoltFor = 0.f;
	float JoltBy = 0.f;
	float JoltSide = 1.f;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Bodies;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMesh>> Broken;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USoundBase>> Knocks;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USoundBase>> Trickles;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> Whoosh;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Fade;

	UPROPERTY(VisibleAnywhere, Category="Rocks")
	TObjectPtr<UTDDustComponent> Dust;
};
