// THE DROP - a bundle of torn live cables hanging from a ceiling (Mission 1.3 "Halloran Court").
// Pops intermittently (1-2 arcs within 0.2 s, 3000 cd blue-white for 60 ms, 6-14 falling/bouncing sparks, never > 3
// flashes in any second). Touching it while live jolts both hands off what they hold, shoves 1.2 m back along SafeDir
// (always into the room), gives a minor Shock injury, and cannot shock again for 4 s. Popping at >= 100 % LEL ignites
// a non-lethal 0.4 s orange gas flash (thump, ceiling dust, head-lamp flicker, minor injury, gas drops to 30 %, 60 s cooldown).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDLiveWire.generated.h"

class ATDCharacter;
class ATDFlammableZone;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class USceneComponent;
class USoundBase;

UCLASS()
class THEDROP_API ATDLiveWire : public AActor
{
	GENERATED_BODY()

public:
	ATDLiveWire();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wire")
	bool bLive = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wire", meta=(ClampMin="0.4"))
	float PopMin = 2.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wire", meta=(ClampMin="0.5"))
	float PopMax = 9.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wire", meta=(ClampMin="5", Units="cm"))
	float Reach = 45.f;

	// Direction it throws the player: always into the room, never over the torn edge.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wire")
	FVector SafeDir = FVector(0.f, 1.f, 0.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wire")
	FName ZoneId;

	UFUNCTION(BlueprintCallable, Category="Wire")
	void SetLive(bool bInLive);

	// Triggers a pop right now (when live); used by the timer, touch shocks and tests.
	void TriggerPop();

	// Shocks Who if live and outside the 4 s shock cooldown; returns true when a shock happened.
	bool TryShock(ATDCharacter* Who);

protected:
	virtual void BeginPlay() override;

private:
	struct FParticle
	{
		FVector Pos = FVector::ZeroVector;
		FVector Vel = FVector::ZeroVector;
		float Life = 0.f;
		float MaxLife = 0.5f;
		float SizeCm = 1.2f;
		bool bBounced = false;
	};

	void FireArc();
	void TriggerGasFlash(ATDFlammableZone* Zone);
	bool AllowFlashNow(double Now);
	ATDFlammableZone* FindZone() const;
	void TickParticles(float DeltaSeconds, TArray<FParticle>& List, UInstancedStaticMeshComponent* Mesh, double FloorZ);

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(Transient)
	TObjectPtr<UPointLightComponent> ArcLight;

	UPROPERTY(Transient)
	TObjectPtr<UPointLightComponent> FlashLight;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> CableStandIn;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> SparksMesh;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> DustMesh;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USoundBase>> ArcSounds;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> ThumpSound;

	TArray<FParticle> Sparks;
	TArray<FParticle> Dust;
	TArray<double> FlashTimes;

	float NextPopIn = 1.5f;
	float SecondArcIn = -1.f;
	float ArcLightLeft = 0.f;
	float FlashLightLeft = 0.f;
	double LastShockAt = -100.0;
	double LastGasFlashAt = -100.0;
};
