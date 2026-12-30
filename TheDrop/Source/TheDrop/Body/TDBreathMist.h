// THE DROP - breath that shows in the cold air: three soft wisps with every breath out, that drift off, spread and are gone. Whoever is frightened
// breathes faster and harder, and one sees it. Eli sees his own in the beam of his lamp (UTDNerveComponent), and that of the people near him
// (UTDHumanComponent). Materials: unreal/Python/td_ue_breath_mist.py. TD_Mist 0 switches it off.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TDBreathMist.generated.h"

class UMaterialInstanceDynamic;
class USkyLightComponent;
class UStaticMeshComponent;

UCLASS(ClassGroup = (TheDrop))
class THEDROP_API UTDBreathMist : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDBreathMist();

	// Where the mouth is, where it points and how frightened its owner is (0 to 1) at this moment. False: no breath to be seen.
	using FMouth = TFunction<bool(FVector& OutAt, FVector& OutForward, float& OutFear)>;

	// bInOwn: the breath of whoever is looking, a hand's breadth before his eyes and lit by his own lamp.
	void Start(FMouth InMouth, bool bInOwn);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	struct FWisp
	{
		FVector At = FVector::ZeroVector;
		FVector Speed = FVector::ZeroVector;
		float Age = 0.f;
		float Life = 0.f;        // 0: not there
		float Size = 0.f;
		float Strength = 0.f;
		float Roll = 0.f;
		float Spin = 0.f;
	};

	void Puff(const FVector& At, const FVector& Forward, float Fear, int32 Which);
	FLinearColor OwnLight(bool& bByLamp) const;

	static constexpr int32 Most = 6;
	FWisp Wisps[Most];

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Cards;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> Paints;

	mutable TWeakObjectPtr<USkyLightComponent> Sky;      // what lights his breath while his lamp is off
	FMouth Mouth;
	FVector LastMouth = FVector::ZeroVector;
	FVector Carry = FVector::ZeroVector;   // cm/s: how the mouth itself moves
	bool bOwn = false;
	bool bHasLast = false;
	float Phase = 0.f;                     // of one breath, 0 to 1; out during its first third
	int32 Given = 0;
};
