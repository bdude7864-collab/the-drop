// THE DROP - native anim instance for the Glim's gaits. See TDGlimAnimInstance.h.
#include "Creature/TDGlimAnimInstance.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimationAsset.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"

namespace
{
	// Ground covered per loop cycle (blender/td_glim_rig.py): crawl 0.5 m stride / 0.75 duty = 0.667 m;
	// charge 0.8 m stride / 0.45 duty = 1.78 m.
	constexpr float GlimCrawlMetersPerCycle = 0.667f;
	constexpr float GlimChargeMetersPerCycle = 1.78f;
	constexpr float GlimNeutralPhase = 0.375f;   // mid-stance for thigh_l: feet closest to rest under the hips
}

void FTDGlimAnimInstanceProxy::InitializeObjects(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::InitializeObjects(InAnimInstance);
	if (const UTDGlimAnimInstance* Glim = Cast<UTDGlimAnimInstance>(InAnimInstance))
	{
		for (int32 I = 0; I < 3; ++I)
		{
			Sequences[I] = Glim->Clips[I].Get();
			Times[I] = Glim->Times[I];
			Weights[I] = Glim->Weights[I];
		}
	}
}

void FTDGlimAnimInstanceProxy::ClearObjects()
{
	for (int32 I = 0; I < 3; ++I)
	{
		Sequences[I] = nullptr;
	}
	FAnimInstanceProxy::ClearObjects();
}

bool FTDGlimAnimInstanceProxy::Evaluate(FPoseContext& Output)
{
	int32 Active[3] = {0, 0, 0};
	float ActiveWeights[3] = {0.f, 0.f, 0.f};
	int32 Count = 0;
	for (int32 I = 0; I < 3; ++I)
	{
		if (Sequences[I] != nullptr && !Sequences[I]->HasAnyFlags(RF_BeginDestroyed) && Weights[I] > 0.001f)
		{
			const float W = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(Weights[I], 0.f, 1.f));
			if (W > 0.0005f)
			{
				Active[Count] = I;
				ActiveWeights[Count] = W;
				++Count;
			}
		}
	}

	if (Count == 0)
	{
		for (int32 I = 0; I < 3; ++I)
		{
			if (Sequences[I] != nullptr && !Sequences[I]->HasAnyFlags(RF_BeginDestroyed))
			{
				FAnimationPoseData OutData(Output);
				FAnimExtractContext Ctx(static_cast<double>(Times[I]), false, FDeltaTimeRecord(), true);
				Sequences[I]->GetAnimationPose(OutData, Ctx);
				return true;
			}
		}
		Output.ResetToRefPose();
		return true;
	}

	FAnimationPoseData OutData(Output);
	{
		const int32 First = Active[0];
		FAnimExtractContext Ctx(static_cast<double>(Times[First]), false, FDeltaTimeRecord(), true);
		Sequences[First]->GetAnimationPose(OutData, Ctx);
	}

	float RunningWeight = ActiveWeights[0];
	for (int32 K = 1; K < Count; ++K)
	{
		const int32 Idx = Active[K];
		const float NextW = ActiveWeights[K];
		RunningWeight += NextW;
		const float WeightOfExisting = RunningWeight > 0.f ? (RunningWeight - NextW) / RunningWeight : 1.f;

		FCompactPose TempPose;
		FBlendedCurve TempCurve;
		UE::Anim::FStackAttributeContainer TempAttr;
		TempPose.SetBoneContainer(&Output.Pose.GetBoneContainer());
		TempCurve.InitFrom(Output.Curve);
		FAnimationPoseData TempData(TempPose, TempCurve, TempAttr);
		FAnimExtractContext Ctx(static_cast<double>(Times[Idx]), false, FDeltaTimeRecord(), true);
		Sequences[Idx]->GetAnimationPose(TempData, Ctx);

		FAnimationRuntime::BlendTwoPosesTogetherInPlace(OutData, TempData, WeightOfExisting);
	}
	return true;
}

void UTDGlimAnimInstance::SetClips(UAnimSequence* InIdle, UAnimSequence* InCrawl, UAnimSequence* InCharge)
{
	Clips[0] = InIdle;
	Clips[1] = InCrawl;
	Clips[2] = InCharge;
	LocoPhase = GlimNeutralPhase;
	Times[0] = 0.f;
	Times[1] = (InCrawl != nullptr && InCrawl->GetPlayLength() > 0.f) ? LocoPhase * InCrawl->GetPlayLength() : 0.f;
	Times[2] = (InCharge != nullptr && InCharge->GetPlayLength() > 0.f) ? LocoPhase * InCharge->GetPlayLength() : 0.f;
	const ETDGlimGait Start = InIdle != nullptr ? ETDGlimGait::Idle : ETDGlimGait::Crawl;
	SetMotion(Start, 0.f, true);
}

void UTDGlimAnimInstance::SetMotion(ETDGlimGait Desired, float InSpeedMps, bool bSnap)
{
	if (Desired == ETDGlimGait::Charge && Clips[2] == nullptr)
	{
		Desired = ETDGlimGait::Crawl;
	}
	if (Desired == ETDGlimGait::Idle && Clips[0] == nullptr)
	{
		Desired = ETDGlimGait::Crawl;
	}
	TargetGait = Desired;
	SpeedMps = FMath::Max(0.f, InSpeedMps);
	if (bSnap)
	{
		const int32 Tgt = static_cast<int32>(TargetGait);
		for (int32 I = 0; I < 3; ++I)
		{
			Weights[I] = (I == Tgt) ? 1.f : 0.f;
		}
	}
}

void UTDGlimAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	if (DeltaSeconds <= 0.f)
	{
		return;
	}

	const bool bWasIdleOnly = (Weights[1] + Weights[2]) <= 0.001f;
	const int32 Tgt = static_cast<int32>(TargetGait);
	if (BlendSeconds <= 0.001f)
	{
		for (int32 I = 0; I < 3; ++I)
		{
			Weights[I] = (I == Tgt) ? 1.f : 0.f;
		}
	}
	else if (Weights[Tgt] < 1.f)
	{
		const float OldOther = 1.f - Weights[Tgt];
		const float NewTgt = FMath::Min(1.f, Weights[Tgt] + DeltaSeconds / BlendSeconds);
		const float NewOther = 1.f - NewTgt;
		const float Scale = OldOther > 1e-5f ? (NewOther / OldOther) : 0.f;
		for (int32 I = 0; I < 3; ++I)
		{
			Weights[I] = (I == Tgt) ? NewTgt : (Weights[I] * Scale);
		}
	}

	// Standing breath advances at 1x while visible.
	if (Clips[0] != nullptr && Clips[0]->GetPlayLength() > 0.f && Weights[0] > 0.001f)
	{
		Times[0] = FMath::Fmod(Times[0] + DeltaSeconds, Clips[0]->GetPlayLength());
	}

	// Crawl and Charge share LocoPhase so feet, spine sway and body dip never step out of phase across transitions.
	const float CrawlW = Clips[1] != nullptr ? Weights[1] : 0.f;
	const float ChargeW = Clips[2] != nullptr ? Weights[2] : 0.f;
	const float LocoW = CrawlW + ChargeW;
	if (LocoW > 0.001f)
	{
		if (bWasIdleOnly)
		{
			LocoPhase = GlimNeutralPhase;
		}
		const float ChargeShare = ChargeW / LocoW;
		const float CrawlLen = (Clips[1] != nullptr && Clips[1]->GetPlayLength() > 0.f) ? Clips[1]->GetPlayLength() : 0.5f;
		const float ChargeLen = (Clips[2] != nullptr && Clips[2]->GetPlayLength() > 0.f) ? Clips[2]->GetPlayLength() : CrawlLen;
		const float RefLen = FMath::Lerp(CrawlLen, ChargeLen, ChargeShare);
		const float StrideM = FMath::Lerp(GlimCrawlMetersPerCycle, GlimChargeMetersPerCycle, ChargeShare);
		const float LoopSpeed = StrideM / FMath::Max(RefLen, 0.01f);
		CurrentPlayRate = FMath::Clamp(SpeedMps / FMath::Max(LoopSpeed, 0.01f), 0.f, 3.f);
		const float CyclesPerSec = RefLen > 0.f ? (CurrentPlayRate / RefLen) : 0.f;
		LocoPhase = FMath::Fmod(LocoPhase + CyclesPerSec * DeltaSeconds, 1.f);
		if (LocoPhase < 0.f)
		{
			LocoPhase += 1.f;
		}
		if (Clips[1] != nullptr && Clips[1]->GetPlayLength() > 0.f)
		{
			Times[1] = LocoPhase * Clips[1]->GetPlayLength();
		}
		if (Clips[2] != nullptr && Clips[2]->GetPlayLength() > 0.f)
		{
			Times[2] = LocoPhase * Clips[2]->GetPlayLength();
		}
	}
	else
	{
		CurrentPlayRate = 1.f;
	}
}
