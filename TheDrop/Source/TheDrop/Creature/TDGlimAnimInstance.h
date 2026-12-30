// THE DROP - native anim instance for the Glim's three gaits (idle, crawl, charge). Crossfades pose transitions over
// ~0.25 s on the anim worker thread via FTDGlimAnimInstanceProxy, keeps crawl and charge phase-locked on one shared
// locomotion cycle so the feet and spine sway stay in step, and matches play rate to ground speed. No Blueprint or
// BlendSpace assets needed.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "TDGlimAnimInstance.generated.h"

class UAnimSequence;
class UTDGlimAnimInstance;

enum class ETDGlimGait : uint8
{
	Idle = 0,
	Crawl = 1,
	Charge = 2
};

USTRUCT()
struct FTDGlimAnimInstanceProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FTDGlimAnimInstanceProxy() = default;
	explicit FTDGlimAnimInstanceProxy(UAnimInstance* InAnimInstance) : FAnimInstanceProxy(InAnimInstance) {}

	virtual void InitializeObjects(UAnimInstance* InAnimInstance) override;
	virtual void ClearObjects() override;
	virtual bool Evaluate(FPoseContext& Output) override;

private:
	const UAnimSequence* Sequences[3] = {nullptr, nullptr, nullptr};
	float Times[3] = {0.f, 0.f, 0.f};
	float Weights[3] = {0.f, 1.f, 0.f};
};

UCLASS(Transient)
class THEDROP_API UTDGlimAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	// Crossfade duration between gaits (0.2..0.3 s).
	UPROPERTY(EditAnywhere, Category="Glim", meta=(ClampMin="0.05", ClampMax="1.0"))
	float BlendSeconds = 0.25f;

	void SetClips(UAnimSequence* InIdle, UAnimSequence* InCrawl, UAnimSequence* InCharge);
	void SetMotion(ETDGlimGait Desired, float InSpeedMps, bool bSnap = false);

	ETDGlimGait GetTargetGait() const { return TargetGait; }
	float GetLocoPhase() const { return LocoPhase; }
	float GetCurrentPlayRate() const { return CurrentPlayRate; }

	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return &Proxy; }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override {}

private:
	friend struct FTDGlimAnimInstanceProxy;

	FTDGlimAnimInstanceProxy Proxy{this};

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> Clips[3];

	ETDGlimGait TargetGait = ETDGlimGait::Crawl;
	float SpeedMps = 0.f;
	float Weights[3] = {0.f, 1.f, 0.f};
	float Times[3] = {0.f, 0.f, 0.f};
	// Shared normalized cycle [0, 1) for Crawl and Charge (both author thigh_l stance start at t = 0 and spine/body dip
	// on 2*pi*t / 4*pi*t in blender/td_glim_rig.py, so matching normalized cycle keeps the limbs and trunk in step).
	float LocoPhase = 0.375f;
	float CurrentPlayRate = 0.f;
};
