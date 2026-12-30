// THE DROP - the body under the eyes: the bob and sway of each step, the knees taking a landing, and the eyes going
// down when you crouch. Runs TD::Body::Gait::HeadMotion (TDGait.h) and moves the first-person rig by its offsets:
// the camera's parent, so the arms come along, or the camera itself if it hangs straight off the capsule. The view's
// roll and landing nod go through UTDHeadMotionModifier, so where you aim never moves.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Body/TDGait.h"
#include "TDHeadMotionComponent.generated.h"

class UCameraComponent;
class USceneComponent;

// A foot hits the ground: which one, and how fast you're going (m/s). For footstep sounds.
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FTDFootDownSignature, bool, bLeftFoot, float, SpeedMetersPerSecond);

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDHeadMotionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDHeadMotionComponent();

	// Bob, sway, roll and the landing dip and nod. Off still lowers the eyes in a crouch: that's posture, not motion.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Head")
	bool bHeadMotion = true;

	// x the motion above. 1 is the tuned share of a real head's travel (TD::Body::Gait::Tuning); lower it for
	// players who feel it.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Head", meta=(ClampMin="0", ClampMax="2"))
	float HeadMotionScale = 1.f;

	// Eye height above the soles in a crouch: a low, careful crouch-walk. Kept 12 cm under the crouched capsule's top.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Head", meta=(ClampMin="40", Units="cm"))
	float CrouchedEyeHeight = 105.f;

	// Hanging on the rope you sit back in the harness: your eyes are this much farther from the rope than on foot.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Head", meta=(ClampMin="0", ClampMax="24", Units="cm"))
	float RopeLeanBackCm = 17.f;

	UPROPERTY(BlueprintAssignable, Category="Head")
	FTDFootDownSignature OnFootDown;

	// How far the eyes are from standing eye height right now (cm, negative is down).
	UFUNCTION(BlueprintPure, Category="Head")
	float GetEyeOffset() const { return static_cast<float>(Motion.Up()); }

	// Degrees added to the view by UTDHeadMotionModifier.
	float GetViewRoll() const { return ViewRoll; }
	float GetViewPitch() const { return ViewPitch; }
	float GetViewYaw() const { return ViewYaw; }

	// What you stand on or hang from is shaking (the bridge when Low Bank goes): degrees added to the view and cm the
	// eyes move to the right and up. It stays until it is set again, and goes through the head-motion setting like the
	// rest, so whoever feels it can turn it down.
	void SetTremor(const FRotator& ViewDegrees, const FVector2D& EyesRightUpCm);

	// He leans out over an edge to see what hangs below it: where his eyes go, in cm of the world, until it is set to nothing again. They take about a second to get there.
	void SetLeanOut(const FVector& WorldCm) { LeanOutTo = WorldCm; }

	// The head-motion setting: 0 with it off, else HeadMotionScale.
	float GetMotionScale() const { return bHeadMotion ? FMath::Max(0.f, HeadMotionScale) : 0.f; }

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	UFUNCTION()
	void HandleLanded(const FHitResult& Hit);

	void FindRig();
	void LeanBack(float DeltaTime, bool bHanging);
	void AddViewModifier();

	TD::Body::Gait::HeadMotion Motion;

	UPROPERTY(Transient)
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Rig;

	FVector RigBaseLocation = FVector::ZeroVector;
	float StandingEyeHeight = 0.f;
	float LeanBackCm = 0.f;   // now
	float ViewRoll = 0.f;
	float ViewPitch = 0.f;
	float ViewYaw = 0.f;
	FVector LeanOutTo = FVector::ZeroVector, LeanOut = FVector::ZeroVector;
	FRotator TremorView = FRotator::ZeroRotator;
	FVector2D TremorEyes = FVector2D::ZeroVector;
	bool bViewModifierAdded = false;
};
