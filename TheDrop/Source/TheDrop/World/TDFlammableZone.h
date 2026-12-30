// THE DROP - flammable mains gas zone (Mission 1.3 "Halloran Court"). Lighter than air, measured in % LEL (100 % = lower
// explosive limit where a spark from a switch or a live wire can flash-ignite it). No breathing blackout; read by
// UTDGasMonitorComponent alongside H2S.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDFlammableZone.generated.h"

class UBoxComponent;

UCLASS()
class THEDROP_API ATDFlammableZone : public AActor
{
	GENERATED_BODY()

public:
	ATDFlammableZone();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Gas")
	TObjectPtr<UBoxComponent> Box;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Gas")
	FName ZoneId;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Gas")
	FVector BoxHalf = FVector(175.f, 175.f, 135.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Gas")
	float StartLel = 12.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Gas")
	float RisePerMinute = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Gas")
	float FallPerMinute = 45.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Gas")
	float MaxLel = 160.f;

	// A side room gets this share of the level (or of FollowZone when FollowZone is set).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Gas")
	float RoomShare = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Gas")
	bool bLeaking = true;

	// When set, takes RoomShare times that zone's level instead of evolving its own.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Gas")
	FName FollowZone;

	UFUNCTION(BlueprintCallable, Category="Gas")
	void SetLeaking(bool bInLeaking);

	UFUNCTION(BlueprintPure, Category="Gas")
	float GetLel() const { return GetLelInternal(0); }

	// Sets this zone's level (or scales the followed source zone if called after a flash).
	void SetLel(float InLel);

	float LelAt(const FVector& At) const;

	// Highest % LEL across every ATDFlammableZone containing At.
	static float LelAtWorld(const UWorld* World, const FVector& At);

protected:
	virtual void BeginPlay() override;

private:
	float GetLelInternal(int32 Depth) const;
	ATDFlammableZone* FindFollowedZone() const;

	float CurrentLel = 12.f;
};
