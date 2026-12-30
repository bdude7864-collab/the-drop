// THE DROP - dust that something throws up: clouds that come up fast, roll, spread, drift and settle. They lie in the volume fog, so a lamp's beam shows in them.
// Where there is none (shadows on Low and Medium), local fog volumes stand in for them: smooth, and drawn only from 10 m on.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TDDustComponent.generated.h"

class UMaterialInterface;
class USceneComponent;
class UStaticMesh;

UCLASS(ClassGroup=(TheDrop))
class THEDROP_API UTDDustComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDDustComponent();

	// At: the middle. SizeM: metres from there each way. Peak: how thick it gets, 0.1 a wisp, 1 a wall of it. Life: s until it is gone. Drift: cm/s.
	void Puff(const FVector& At, const FVector& SizeM, float Peak, float Life, const FVector& Drift = FVector::ZeroVector);

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	struct FCloud
	{
		FVector Size = FVector::OneVector;      // m from the middle each way, as it began
		FVector Drift = FVector::ZeroVector;
		float Age = 0.f;
		float Life = 1.f;
		float Rise = 0.5f;      // s until it is at its thickest and as large as it was meant to be
		float Peak = 0.f;
	};

	bool HasVolumeFog() const;

	// held here, or the engine throws them out as soon as no cloud hangs in the air, and the next stone that falls waits for the disk
	UPROPERTY(Transient)
	TObjectPtr<UStaticMesh> Round;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> Skin;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USceneComponent>> Clouds;      // a ball with the dust's material, or a local fog volume

	TArray<FCloud> State;      // one for each of Clouds
};
