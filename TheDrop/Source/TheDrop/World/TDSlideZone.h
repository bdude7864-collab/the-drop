// THE DROP - a slope of loose debris that can go (Layer 2: "reading slide risk: trickling gravel warns before a
// slide"). Stand on it and after a moment grit starts running down past you, a dry hiss and the click of small stones.
// Step off and it holds. Stay, and the slope goes: rubble pours down it with a rumble and carries you a few metres down
// and off your feet (the landing does the rest, as any landing does). Once it has gone it is settled for a while.
// The box is the slope; the actor's +X is the way it falls.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDSlideZone.generated.h"

class UBoxComponent;
class ULocalFogVolumeComponent;
class UMaterialInterface;
class USoundAttenuation;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDSlideZone : public AActor
{
	GENERATED_BODY()

public:
	ATDSlideZone();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, Category="Slide")
	TObjectPtr<UBoxComponent> Box;

	// The slope it covers, half size in cm, in the actor's frame (+X downhill).
	UPROPERTY(EditAnywhere, Category="Slide")
	FVector TriggerHalfExtent = FVector(450.f, 600.f, 300.f);

	// Seconds on the slope before the grit starts to run (a random time between the two).
	UPROPERTY(EditAnywhere, Category="Slide")
	FVector2D WarnAfter = FVector2D(0.8f, 2.4f);

	// Seconds the grit runs before the slope goes, if you are still on it.
	UPROPERTY(EditAnywhere, Category="Slide", meta=(ClampMin="0.5"))
	float SlideAfterWarn = 2.4f;

	// How fast the slide carries you down, cm/s.
	UPROPERTY(EditAnywhere, Category="Slide")
	float CarrySpeed = 520.f;

	// Seconds a slope that has gone stays settled.
	UPROPERTY(EditAnywhere, Category="Slide")
	float SettleSeconds = 60.f;

	// The warning, and the slide itself (the console's TD_Slide calls them).
	UFUNCTION(BlueprintCallable, Category="Slide")
	void Trickle();

	UFUNCTION(BlueprintCallable, Category="Slide")
	void Slide();

	FVector PlayerLocal() const;
	bool PlayerOn() const;

private:
	enum class EStage : uint8 { Quiet, Primed, Trickling, Settled };
	EStage Stage = EStage::Quiet;
	float StageTime = 0.f;
	float StageLength = 0.f;
	float NextGrit = 0.f;
	int32 Slides = 0;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> TrickleSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> SlideSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Attenuation;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMesh> StoneMesh;   // the engine cube, if the broken stones (SM_L2_Stone_01..) aren't there

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMesh>> StoneMeshes;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> StoneMaterial;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Stones;

	TArray<float> StoneBorn;

	// Dust: a local fog volume that billows up and settles (the slide's cloud, a wisp with the trickle).
	UPROPERTY(Transient)
	TArray<TObjectPtr<ULocalFogVolumeComponent>> Puffs;

	TArray<FVector4f> PuffLife;     // age, life, peak density, drift cm/s downhill

	FVector Downhill() const;
	// Stones loose at the top of the slope (or above where you stand), sent down it.
	void Spill(int32 Count, float MinCm, float MaxCm, float Speed, bool bAbovePlayer);
	void Enter(EStage Next, float Length, const TCHAR* Why);
	void Puff(const FVector& At, const FVector& Scale, float Peak, float Life, float Drift);
	void TickPuffs(float DeltaSeconds);
};
