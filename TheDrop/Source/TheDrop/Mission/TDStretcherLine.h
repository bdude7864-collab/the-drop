// THE DROP - the guide line from Ana's flat (2A) down to the rope team at the rim, and the rescue stretcher on it
// (Mission 1.3 "Halloran Court", SPEC_M13_HalloranCourt.md section 4).
// States: Hidden -> Line -> Coming (empty stretcher hauled up at 1.3 m/s) -> Waiting -> Lowering -> Landed.
// Lowering: hold E (pad: right trigger, analog speed) up to 0.7 m/s (2 s ramp-up, stops < 0.5 s when let go), hangs
// level under two pulleys with a damped pendulum swing, knocks corners at Rubs if > 0.35 m/s (stops 3 s + M13_Ana_Slower),
// shows "Lowering 0.4 m/s, 6 m to go" and broadcasts OnLanded at the rim.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission13.h"
#include "TDStretcherLine.generated.h"

class UInstancedStaticMeshComponent;
class USceneComponent;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class ETDStretcherState : uint8
{
	Hidden,
	Line,
	Coming,
	Waiting,
	Lowering,
	Landed
};

DECLARE_MULTICAST_DELEGATE(FTDStretcherLanded);
DECLARE_MULTICAST_DELEGATE(FTDStretcherKnocked);

UCLASS()
class THEDROP_API ATDStretcherLine : public AActor
{
	GENERATED_BODY()

public:
	ATDStretcherLine();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Stretcher")
	FVector FlatEnd = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Stretcher")
	FVector RimEnd = FVector(6226.f, -690.f, 95.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Stretcher", meta=(ClampMin="0", Units="cm"))
	float SagCm = 40.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Stretcher")
	TSoftObjectPtr<UStaticMesh> Empty;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Stretcher")
	TSoftObjectPtr<UStaticMesh> Loaded;

	// 0..1 positions along the line where it brushes a building corner (knock if faster than 0.35 m/s).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Stretcher")
	TArray<float> Rubs;

	void SetState(ETDStretcherState NewState);
	ETDStretcherState GetState() const { return State; }

	void SetLoadedVisual(bool bInLoaded);
	bool IsLoadedVisual() const { return bLoadedVisual; }

	// Anchor legs tying FlatEnd back to the two slung anchors in the flat.
	void SetAnchorPoints(const FVector& InA, const FVector& InB);

	// Scripted brake control for TD_M13 auto (Throttle01 in [0..1] for Seconds).
	void ScriptLower(float Throttle01, float Seconds);

	float GetProgress01() const { return static_cast<float>(Physics.Progress01); }
	float GetSpeedMps() const { return static_cast<float>(Physics.SpeedMps); }
	bool HasPassedHalfway() const { return Physics.bHalfwayPassed; }
	double LineLengthMetres() const { return FMath::Max(0.5, FVector::Dist(FlatEnd, RimEnd) / 100.0); }

	FTDStretcherLanded OnLanded;
	FTDStretcherKnocked OnKnocked;

protected:
	virtual void BeginPlay() override;

private:
	FVector LinePointAt(double U, double ExtraLoadU = -1.0) const;
	void RefreshStretcherMesh();
	void BuildStandInBasket();
	void Draw();

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Carriage;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> StretcherMesh;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> StandInFrame;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> StandInLoadedFill;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> Ropes;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> KnockSound;

	ETDStretcherState State = ETDStretcherState::Hidden;
	TD::Mission::Court13::StretcherState Physics;
	FVector AnchorA = FVector::ZeroVector;
	FVector AnchorB = FVector::ZeroVector;
	bool bHasAnchors = false;
	bool bLoadedVisual = false;
	float ComingElapsed = 0.f;
	float HudTimer = 0.f;
	float ScriptThrottle = 0.f;
	float ScriptSecondsLeft = 0.f;
};
