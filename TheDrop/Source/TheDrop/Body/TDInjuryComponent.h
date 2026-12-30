// THE DROP - the body: injuries from landings, swinging into rock and rope catches (TDInjury.h), and what they do to
// you. Sits on the character next to the rope component. A fatal injury ends the run and restarts the level.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Body/TDInjury.h"
#include "TDInjuryComponent.generated.h"

UENUM(BlueprintType)
enum class ETDInjurySeverity : uint8
{
	None,
	Jolt,
	Minor,
	Serious,
	Critical,
	Fatal
};

UENUM(BlueprintType)
enum class ETDInjuryCause : uint8
{
	Landing,
	SwingIntoRock,
	RopeCatch,
	GlassCut,
	Glim,
	Shock,
	Rock
};

// Measure: impact speed in m/s, or the rope's peak force in N.
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FTDInjuredSignature, ETDInjurySeverity, Severity, ETDInjuryCause, Cause, float, Measure);

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDInjuryComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDInjuryComponent();

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// How hard the ground is where physical materials don't say yet (1 rock or concrete, 0.8 packed soil, 0.6 deep mud).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Body", meta=(ClampMin="0.3", ClampMax="1.5"))
	float DefaultSurfaceHardness = 1.f;

	// Seconds between a fatal injury and the level restarting.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Body", meta=(ClampMin="1"))
	float RestartDelaySeconds = 5.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Body")
	bool bShowReadout = false;

	UFUNCTION(BlueprintPure, Category="Body")
	ETDInjurySeverity GetWorstInjury() const { return static_cast<ETDInjurySeverity>(Condition.GetWorst()); }

	UFUNCTION(BlueprintPure, Category="Body")
	bool IsDead() const { return Condition.IsDead(); }

	// Right after a hit the hands are no use for a moment: no braking changes, climbing or rigging.
	UFUNCTION(BlueprintPure, Category="Body")
	bool IsWinded() const;
	void ClearWinded() { WindedUntil = -1.f; }

	UFUNCTION(BlueprintPure, Category="Body")
	float GetMoveSpeedMultiplier() const { return static_cast<float>(Condition.GetEffects().MoveSpeed); }

	UFUNCTION(BlueprintPure, Category="Body")
	float GetClimbRateMultiplier() const { return static_cast<float>(Condition.GetEffects().ClimbRate); }

	UFUNCTION(BlueprintPure, Category="Body")
	float GetRigTimeMultiplier() const { return static_cast<float>(Condition.GetEffects().RigTime); }

	UFUNCTION(BlueprintCallable, Category="Body")
	void Heal();

	// A mission that goes on after a death (Mission/TDMissionEdge) sets this: asked when the level would start over. It
	// puts the body somewhere safe and returns true, and the injuries are gone; false, or not set: he comes to where he
	// last had firm ground on every side of him, and only without such a place does the level restart.
	TFunction<bool()> ComeTo;

	// A med kit on the worst untreated injury (UTDCraftingComponent uses up the kit).
	TD::Body::Treatment Treat();
	const TD::Body::Condition& GetCondition() const { return Condition; }

	// Cuts from going through a window pane at this speed (ATDBreakableGlass calls it when a body breaks one).
	UFUNCTION(BlueprintCallable, Category="Body")
	void CutByGlass(float SpeedIntoGlassMps);

	// A Glim reached you: it knocks you down and drags at you (no gore; ATDGlim calls it on a strike).
	UFUNCTION(BlueprintCallable, Category="Body")
	void TakenByGlim(float ChargeSpeedMps);

	// Electrical shock or mains-gas flash to the hands (ATDLiveWire calls it; minor injury, never kills).
	UFUNCTION(BlueprintCallable, Category="Body")
	void Shocked(float Measure = 230.f);

	// A stone from above on the shoulder (ATDRockfallZone calls it; minor, never kills). The speed is the stone's, m/s.
	UFUNCTION(BlueprintCallable, Category="Body")
	void HitByRock(float SpeedMps);

	UPROPERTY(BlueprintAssignable, Category="Body")
	FTDInjuredSignature OnInjured;

private:
	UFUNCTION()
	void HandleLanded(const FHitResult& Hit);

	UFUNCTION()
	void HandleRopeCaught(float PeakForceNewtons, float FallFactor);

	UFUNCTION()
	void HandleRopeImpact(float SpeedMetersPerSecond, FVector Normal);

	void Took(TD::Body::Severity Severity, TD::Body::Cause Cause, float Measure, const TCHAR* Unit);
	void MindsTheGround(float DeltaTime, ACharacter* He);      // remembers where he stood safely, and ends a fall that has no end
	bool ComesToGround(ACharacter* He);

	TD::Body::Condition Condition;
	float WindedUntil = -1.f;
	float DiedAt = -1.f;
	FVector SafePlace = FVector::ZeroVector;                   // the last one with ground all round it
	double SafeYaw = 0.0;
	float LooksIn = 0.f, FallsFor = 0.f;
	bool bSafePlace = false;
	FString LastHit;
	float LastHitTime = -100.f;
	float LastGlassCut = -100.f;
};
