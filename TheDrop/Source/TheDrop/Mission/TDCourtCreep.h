// THE DROP - structural creep of the hanging Halloran Court block (Mission 1.3, SPEC_M13_HalloranCourt.md section 5).
// Creep(Strength): groan (S_TD_Block_Groan_01..02), slow camera sway of 3..5 s scaled by the head-motion setting,
// dust drifting through the head-lamp beam, and every actor tagged TD_HangsFree swinging 3..6 degrees from its top and
// dying out over ~8 s. Between the mission's calls, creeps on its own with strength < 0.3 every 40..90 s.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDCourtCreep.generated.h"

class UInstancedStaticMeshComponent;
class USceneComponent;
class USoundBase;

UCLASS()
class THEDROP_API ATDCourtCreep : public AActor
{
	GENERATED_BODY()

public:
	ATDCourtCreep();

	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintCallable, Category="Court")
	void Creep(float Strength = 0.6f);

	bool IsCreeping() const { return CreepElapsed >= 0.f; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	struct FHanging
	{
		TWeakObjectPtr<AActor> Actor;
		FRotator BaseRot = FRotator::ZeroRotator;
		float Phase = 0.f;
		float AxisYaw = 0.f;
	};
	struct FDustMote
	{
		FVector Pos = FVector::ZeroVector;
		FVector Vel = FVector::ZeroVector;
		float Life = 0.f;
		float MaxLife = 3.f;
	};

	void CacheHangingActors();
	void ClearTremor();

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> DustMesh;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USoundBase>> GroanSounds;

	TArray<FHanging> Hanging;
	TArray<FDustMote> Motes;

	float CreepElapsed = -1.f;
	float SwayDuration = 4.f;
	float SwingDuration = 8.f;
	float ActiveStrength = 0.f;
	float AutoCreepIn = 55.f;
	int32 GroanIndex = 0;
};
