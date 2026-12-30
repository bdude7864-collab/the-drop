// THE DROP - the body of a person who moves. See TDBodyAnim.h.
#include "Cast/TDBodyAnim.h"

#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BoneContainer.h"
#include "BonePose.h"
#include "Cast/TDFooting.h"
#include "Components/SkeletalMeshComponent.h"
#include "HAL/IConsoleManager.h"

namespace
{
	constexpr int32 MostLoops = 4;

	TAutoConsoleVariable<int32> MovesOnTop(TEXT("TD.CastMovesOnTop"), 7, TEXT("What people do on top of their recorded loops, added up: 1 breath and shoulders, 2 the turn of the head, 4 feet that stay where they stand."));

	// Degrees at the most. The chest opens a little with a breath and the shoulders go along; more than this looks like a pump.
	constexpr float BreathOpens = 1.6f;
	constexpr float BreathLifts = 2.0f;
	constexpr float ShouldersLift = 7.f;

	// How the turn of the head is shared out, from the bottom of the neck up.
	const FName NeckBones[3] = {TEXT("neck_01"), TEXT("neck_02"), TEXT("head")};
	constexpr float NeckShare[3] = {0.20f, 0.30f, 0.50f};
	constexpr float OnceComes = 0.08f;       // s: a clip that is played once begins with a jolt
	constexpr float OnceGoes = 0.35f;
	constexpr double HipsSway = 0.075;       // of the way from one foot to the other
	constexpr double HipsSink = 1.0;         // cm
	// The recorded walk (AS_TD_..._Walk; unreal/Python/td_ue_retarget.py makes it and logs this): its cycles, and where the left foot comes down.
	constexpr int32 GaitCycles = 2;
	constexpr float GaitStart = 0.367f;

	struct FTDBodyProxy : public FAnimInstanceProxy
	{
		explicit FTDBodyProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

		virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override
		{
			FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
			UTDBodyAnim* Body = CastChecked<UTDBodyAnim>(InAnimInstance);
			Body->Advance(DeltaSeconds);
			Loops = Body->GetLoops();
			Once = Body->GetOnce();
			Gait = Body->GetGait();
			Clock = FMath::Fmod(Clock + DeltaSeconds, 1000.f);
			Look = Body->Look;
			Feels = Body->Feels;
			Held = Body->Held;
			Haste = Body->Haste;
			Stands = FMath::FInterpConstantTo(Stands, Body->bStands ? 1.f : 0.f, DeltaSeconds, 5.f);
			Passed += DeltaSeconds;
			InWorld = Body->GetSkelMeshComponent()->GetComponentTransform();
			Moves = MovesOnTop.GetValueOnGameThread();
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			float Sum = 0.f;
			for (const FTDBodyLoop& Loop : Loops)
			{
				const float Weight = FMath::SmoothStep(0.f, 1.f, Loop.Weight);
				if (Loop.Sequence == nullptr || Weight <= 0.f)
				{
					continue;
				}
				Sum += Weight;
				if (Weight >= Sum)
				{
					Sample(Loop, Output);
					continue;
				}
				FPoseContext Next(Output);
				FPoseContext Both(Output);
				Sample(Loop, Next);
				const FAnimationPoseData SoFarData(Output);
				const FAnimationPoseData NextData(Next);
				FAnimationPoseData BothData(Both);
				FAnimationRuntime::BlendTwoPosesTogether(SoFarData, NextData, 1.f - Weight / Sum, BothData);
				Output = Both;
			}
			if (Sum <= 0.f)
			{
				Output.ResetToRefPose();
			}
			if (Gait.Sequence != nullptr && Gait.Weight > 0.f)
			{
				LayOver(Gait, Gait.Weight, Output);
			}
			if (Once.Sequence != nullptr && Once.Weight > 0.f)
			{
				LayOver(Once, FMath::SmoothStep(0.f, 1.f, Once.Weight), Output);
			}
			if ((Moves & 4) != 0)
			{
				Stand(Output);
			}
			if ((Moves & 1) != 0)
			{
				Breathe(Output);
				Shake(Output);
			}
			if ((Moves & 2) != 0)
			{
				TurnHead(Output);
			}
			return true;
		}

		static FCompactPoseBoneIndex Find(const FBoneContainer& Bones, const TCHAR* Name)
		{
			const int32 Pose = Bones.GetPoseBoneIndexForBoneName(FName(Name));
			return Pose != INDEX_NONE ? Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Pose)) : FCompactPoseBoneIndex(INDEX_NONE);
		}

		static TD::Cast::LegPoint Point(const FVector& V) { return TD::Cast::LegPoint{V.X, V.Y, V.Z}; }
		static FVector Vector(const TD::Cast::LegPoint& P) { return FVector(P.X, P.Y, P.Z); }

		// The feet stay where they stand, whatever the loops and the one who turns this body make of them, and the legs bend to reach them.
		void Stand(FPoseContext& Output)
		{
			const float Since = Passed;
			Passed = 0.f;
			if (Stands <= 0.f)
			{
				Feet.Reset();
				return;
			}
			const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
			const FCompactPoseBoneIndex Pelvis = Find(Bones, TEXT("pelvis"));
			const FCompactPoseBoneIndex Legs[2][4] = {{Find(Bones, TEXT("thigh_l")), Find(Bones, TEXT("calf_l")), Find(Bones, TEXT("foot_l")), Find(Bones, TEXT("ball_l"))},
				{Find(Bones, TEXT("thigh_r")), Find(Bones, TEXT("calf_r")), Find(Bones, TEXT("foot_r")), Find(Bones, TEXT("ball_r"))}};
			for (int32 I = 0; I < 9; ++I)
			{
				if ((I == 8 ? Pelvis : Legs[I / 4][I % 4]) == INDEX_NONE)
				{
					return;
				}
			}
			// a pose of its own to look at: whatever is asked for in the one that is changed would no longer follow its parent
			FCSPose<FCompactPose> Loop;
			Loop.InitPose(Output.Pose);
			TD::Cast::Foot Want[2];
			FVector Ankles[2] = {FVector::ZeroVector, FVector::ZeroVector}, Toes[2] = {FVector::ZeroVector, FVector::ZeroVector};
			for (int32 S = 0; S < 2; ++S)
			{
				Ankles[S] = Loop.GetComponentSpaceTransform(Legs[S][2]).GetTranslation();
				Toes[S] = Loop.GetComponentSpaceTransform(Legs[S][3]).GetTranslation() - Ankles[S];
				const FVector At = InWorld.TransformPosition(Ankles[S]), Along = InWorld.TransformVectorNoScale(Toes[S]);
				Want[S].X = At.X;
				Want[S].Y = At.Y;
				Want[S].Z = At.Z;
				Want[S].Yaw = FMath::RadiansToDegrees(FMath::Atan2(Along.Y, Along.X));
			}
			Feet.Tick(Since, Want, Haste);

			FCSPose<FCompactPose> Whole;
			Whole.InitPose(Output.Pose);
			// while one foot is in the air the weight is over the other
			FTransform Hips = Whole.GetComponentSpaceTransform(Pelvis);
			FVector Across = Ankles[1] - Ankles[0];
			Across.Z = 0.0;
			const double LeftUp = Feet.GetAir(0), RightUp = Feet.GetAir(1);
			Hips.AddToTranslation((Across * (HipsSway * (LeftUp - RightUp)) - FVector::UpVector * (HipsSink * FMath::Max(LeftUp, RightUp))) * Stands);
			Whole.SetComponentSpaceTransform(Pelvis, Hips);
			for (int32 S = 0; S < 2; ++S)
			{
				const TD::Cast::Foot& At = Feet.Get(S);
				FTransform Thigh = Whole.GetComponentSpaceTransform(Legs[S][0]), Calf = Whole.GetComponentSpaceTransform(Legs[S][1]), Ankle = Whole.GetComponentSpaceTransform(Legs[S][2]);
				const FVector Goal = FMath::Lerp(Ankles[S], InWorld.InverseTransformPosition(FVector(At.X, At.Y, At.Z)), static_cast<double>(Stands));
				const double Turned = FMath::FindDeltaAngleDegrees(Want[S].Yaw, At.Yaw) * Stands;
				// the thigh goes half of the way that the foot has turned
				const FQuat Half(FVector::UpVector, FMath::DegreesToRadians(0.5 * Turned)), Round(FVector::UpVector, FMath::DegreesToRadians(Turned));
				const FVector Hip = Thigh.GetTranslation(), Knee = Hip + Half.RotateVector(Calf.GetTranslation() - Hip), Low = Hip + Half.RotateVector(Ankle.GetTranslation() - Hip);
				const TD::Cast::Leg Was{Point(Hip), Point(Knee), Point(Low)};
				const TD::Cast::LegPoint Ahead = Point(Half.RotateVector(FVector::RightVector));    // a MetaHuman faces +Y
				TD::Cast::LegPoint Bent, Bends;
				TD::Cast::BendLeg(Was, Was.Ankle, Ahead, Bent);
				const TD::Cast::Leg Now = TD::Cast::BendLeg(Was, Point(Goal), Ahead, Bends);
				const auto Swing = [&Bent, &Bends](const FVector& From, const FVector& To)
				{
					return FRotationMatrix::MakeFromXY(To, Vector(Bends)).ToQuat() * FRotationMatrix::MakeFromXY(From, Vector(Bent)).ToQuat().Inverse();
				};
				Thigh.SetRotation((Swing(Knee - Hip, Vector(Now.Knee) - Hip) * Half * Thigh.GetRotation()).GetNormalized());
				Calf.SetRotation((Swing(Low - Knee, Vector(Now.Ankle) - Vector(Now.Knee)) * Half * Calf.GetRotation()).GetNormalized());
				Calf.SetTranslation(Vector(Now.Knee));
				const FVector Side = FVector::CrossProduct(FVector::UpVector, Round.RotateVector(Toes[S])).GetSafeNormal();
				Ankle.SetRotation((FQuat(Side, FMath::DegreesToRadians(At.Toes * Stands)) * Round * Ankle.GetRotation()).GetNormalized());
				Ankle.SetTranslation(Vector(Now.Ankle));
				Whole.SetComponentSpaceTransform(Legs[S][0], Thigh);
				Whole.SetComponentSpaceTransform(Legs[S][1], Calf);
				Whole.SetComponentSpaceTransform(Legs[S][2], Ankle);
			}
			FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(Whole), Output.Pose);
		}

		// On top of the loop, from the chest outwards. A child follows as long as nobody has asked where it is before its parent moved.
		void Breathe(FPoseContext& Output) const
		{
			const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
			const FCompactPoseBoneIndex Low = Find(Bones, TEXT("spine_04")), High = Find(Bones, TEXT("spine_05")), Neck = Find(Bones, TEXT("neck_01"));
			const FCompactPoseBoneIndex Collar[2] = {Find(Bones, TEXT("clavicle_l")), Find(Bones, TEXT("clavicle_r"))};
			const FCompactPoseBoneIndex Arm[2] = {Find(Bones, TEXT("upperarm_l")), Find(Bones, TEXT("upperarm_r"))};
			for (const FCompactPoseBoneIndex& Bone : {Low, High, Neck, Collar[0], Collar[1], Arm[0], Arm[1]})
			{
				if (Bone == INDEX_NONE)
				{
					return;
				}
			}
			const FVector ToNeck = Output.Pose[Neck].GetTranslation(), ToArm[2] = {Output.Pose[Arm[0]].GetTranslation(), Output.Pose[Arm[1]].GetTranslation()};
			const FVector ToCollar[2] = {Output.Pose[Collar[0]].GetTranslation(), Output.Pose[Collar[1]].GetTranslation()};
			FCSPose<FCompactPose> Whole;
			Whole.InitPose(Output.Pose);
			FVector Up = FVector::UpVector, Side = FVector::ForwardVector;
			for (const FCompactPoseBoneIndex& Bone : {Low, High})
			{
				FTransform At = Whole.GetComponentSpaceTransform(Bone);
				if (Bone == Low)
				{
					// which way is sideways for this chest, however the body stands or lies
					const FTransform Top = Output.Pose[High] * At;
					Side = Top.TransformVector(ToCollar[0] - ToCollar[1]).GetSafeNormal();
				}
				// about the line from the right shoulder to the left one: back with a breath, forward with a word
				At.SetRotation((FQuat(Side, FMath::DegreesToRadians(0.5 * (BreathOpens * Feels.Breath - Feels.Lean))) * At.GetRotation()).GetNormalized());
				Whole.SetComponentSpaceTransform(Bone, At);
				Up = At.TransformVector(ToNeck).GetSafeNormal();
			}
			for (int32 I = 0; I < 2; ++I)
			{
				FTransform At = Whole.GetComponentSpaceTransform(Collar[I]);
				const FTransform FromCollar = Output.Pose[Arm[I]];
				const FQuat Hangs = At.GetRotation() * FromCollar.GetRotation();
				const FVector Axis = FVector::CrossProduct(At.TransformVector(ToArm[I]).GetSafeNormal(), Up).GetSafeNormal();
				At.SetRotation((FQuat(Axis, FMath::DegreesToRadians(ShouldersLift * Feels.Shoulders + BreathLifts * Feels.Breath)) * At.GetRotation()).GetNormalized());
				Whole.SetComponentSpaceTransform(Collar[I], At);
				// the shoulders go up, but the arms go on hanging, or holding what they hold
				FTransform Upper = FromCollar * At;
				Upper.SetRotation(Hangs.GetNormalized());
				Whole.SetComponentSpaceTransform(Arm[I], Upper);
			}
			FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(Whole), Output.Pose);
		}

		// Hands, arms and head tremble with fear: fast, small, and never all in step.
		void Shake(FPoseContext& Output) const
		{
			if (Feels.Tremble <= 0.01)
			{
				return;
			}
			struct FTDShaking
			{
				FName Bone;
				float Degrees;
				float Beats;
			};
			static const FTDShaking All[] = {{TEXT("spine_05"), 0.10f, 7.9f}, {TEXT("neck_02"), 0.28f, 8.7f}, {TEXT("lowerarm_l"), 0.45f, 8.3f}, {TEXT("lowerarm_r"), 0.45f, 9.1f},
				{TEXT("hand_l"), 1.00f, 9.6f}, {TEXT("hand_r"), 1.00f, 8.9f}};
			const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
			for (int32 I = 0; I < UE_ARRAY_COUNT(All); ++I)
			{
				const int32 Pose = Bones.GetPoseBoneIndexForBoneName(All[I].Bone);
				if (Pose == INDEX_NONE)
				{
					continue;
				}
				const FCompactPoseBoneIndex Bone = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Pose));
				const float T = Clock * UE_TWO_PI, Swells = 0.6f + 0.4f * FMath::Sin(T * (0.45f + 0.07f * I) + I);
				const float Angle = FMath::DegreesToRadians(All[I].Degrees * static_cast<float>(Feels.Tremble) * Swells);
				const FQuat Little = FQuat(FVector::RightVector, Angle * FMath::Sin(T * All[I].Beats + 1.7f * I)) * FQuat(FVector::UpVector, 0.7f * Angle * FMath::Sin(T * All[I].Beats * 0.83f + 2.3f * I));
				Output.Pose[Bone].SetRotation((Output.Pose[Bone].GetRotation() * Little).GetNormalized());
			}
		}

		void TurnHead(FPoseContext& Output) const
		{
			const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
			FCompactPoseBoneIndex Neck[3] = {FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE)};
			for (int32 I = 0; I < 3; ++I)
			{
				const int32 Pose = Bones.GetPoseBoneIndexForBoneName(NeckBones[I]);
				if (Pose == INDEX_NONE)
				{
					return;
				}
				Neck[I] = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Pose));
			}
			// how the head sits on a body that stands straight, and how the loop holds it now
			FQuat Rest = FQuat::Identity, Loop = FQuat::Identity;
			for (FCompactPoseBoneIndex Bone = Neck[2]; Bone != INDEX_NONE; Bone = Bones.GetParentBoneIndex(Bone))
			{
				Rest = Bones.GetRefPoseTransform(Bone).GetRotation() * Rest;
				Loop = Output.Pose[Bone].GetRotation() * Loop;
			}
			const FQuat Turn = UTDBodyAnim::Towards(Look.HeadYaw + Feels.HeadYaw, Look.HeadPitch + Feels.HeadPitch) * FQuat(FVector::RightVector, FMath::DegreesToRadians(-Feels.HeadRoll));
			FQuat Extra = FQuat::Slerp(Turn * Loop, Turn * Rest, Held).GetNormalized() * Loop.Inverse();
			Extra.EnforceShortestArcWith(FQuat::Identity);
			FCSPose<FCompactPose> Whole;
			Whole.InitPose(Output.Pose);
			for (int32 I = 0; I < 3; ++I)
			{
				FTransform At = Whole.GetComponentSpaceTransform(Neck[I]);
				At.SetRotation((FQuat::Slerp(FQuat::Identity, Extra, NeckShare[I]) * At.GetRotation()).GetNormalized());
				Whole.SetComponentSpaceTransform(Neck[I], At);
			}
			FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(Whole), Output.Pose);
		}

		static void Sample(const FTDBodyLoop& Loop, FPoseContext& Out)
		{
			FAnimationPoseData Data(Out);
			Loop.Sequence->GetAnimationPose(Data, FAnimExtractContext(static_cast<double>(Loop.Time)));
		}

		static void LayOver(const FTDBodyLoop& Clip, float Weight, FPoseContext& Output)
		{
			FPoseContext Now(Output);
			FPoseContext Both(Output);
			Sample(Clip, Now);
			const FAnimationPoseData BeneathData(Output);
			const FAnimationPoseData NowData(Now);
			FAnimationPoseData BothData(Both);
			FAnimationRuntime::BlendTwoPosesTogether(BeneathData, NowData, 1.f - Weight, BothData);
			Output = Both;
		}

		TArray<FTDBodyLoop> Loops;
		TD::Cast::GazePose Look;
		TD::Cast::FacePose Feels;
		double Held = 0.0;
		FTDBodyLoop Once;
		FTDBodyLoop Gait;
		float Clock = 0.f;
		TD::Cast::Footing Feet;
		FTransform InWorld = FTransform::Identity;
		float Stands = 0.f;      // how much the feet are held, 0 to 1
		float Haste = 0.f;
		float Passed = 0.f;      // s since the pose was worked out the last time
		int32 Moves = 7;
	};
}

void UTDBodyAnim::Play(UAnimSequence* Sequence, float Rate, float BlendSeconds, float StartAt)
{
	if (Sequence == nullptr)
	{
		return;
	}
	if (Loops.Num() > 0 && Loops.Last().Sequence == Sequence)
	{
		Loops.Last().Rate = Rate;
		return;
	}
	FTDBodyLoop New;
	New.Sequence = Sequence;
	New.Time = FMath::Clamp(StartAt, 0.f, 1.f) * Sequence->GetPlayLength();
	const int32 Leaving = Loops.IndexOfByPredicate([Sequence](const FTDBodyLoop& L) { return L.Sequence == Sequence; });
	if (Leaving != INDEX_NONE)
	{
		New = Loops[Leaving];
		Loops.RemoveAt(Leaving);
	}
	else
	{
		New.Weight = Loops.Num() > 0 && BlendSeconds > 0.f ? 0.f : 1.f;
	}
	New.Rate = Rate;
	if (BlendSeconds <= 0.f)
	{
		Loops.Reset();
		New.Weight = 1.f;
	}
	FadeSeconds = BlendSeconds;
	Loops.Add(New);
	if (Loops.Num() > MostLoops)
	{
		Loops.RemoveAt(0);
	}
}

void UTDBodyAnim::PlayOnce(UAnimSequence* Clip, float Most)
{
	if (Clip == nullptr)
	{
		return;
	}
	Once = FTDBodyLoop();
	Once.Sequence = Clip;
	Once.Weight = 0.f;
	OnceMost = FMath::Clamp(Most, 0.05f, 1.f);
	OnceLeaves = Clip->GetPlayLength() - OnceGoes;
}

void UTDBodyAnim::Advance(float DeltaSeconds)
{
	if (Once.Sequence != nullptr)
	{
		Once.Time += DeltaSeconds;
		const bool bLeaves = Once.Time >= OnceLeaves;
		Once.Weight = FMath::Clamp(Once.Weight + DeltaSeconds * OnceMost / (bLeaves ? -OnceGoes : OnceComes), 0.f, OnceMost);
		if (Once.Time >= Once.Sequence->GetPlayLength() || (bLeaves && Once.Weight <= 0.f))
		{
			Once = FTDBodyLoop();
		}
	}
	const float Step = DeltaSeconds / FMath::Max(FadeSeconds, 0.01f);
	for (int32 I = Loops.Num() - 1; I >= 0; --I)
	{
		FTDBodyLoop& Loop = Loops[I];
		const float Length = Loop.Sequence != nullptr ? Loop.Sequence->GetPlayLength() : 0.f;
		Loop.Time = Length > 0.f ? FMath::Fmod(Loop.Time + DeltaSeconds * Loop.Rate, Length) : 0.f;
		const bool bNow = I == Loops.Num() - 1;
		Loop.Weight = FMath::Clamp(Loop.Weight + (bNow ? Step : -Step), 0.f, 1.f);
	}
	// the one that plays now is last and stays
	for (int32 I = Loops.Num() - 2; I >= 0; --I)
	{
		if (Loops[I].Weight <= 0.f)
		{
			Loops.RemoveAt(I);
		}
	}
}

void UTDBodyAnim::Walk(UAnimSequence* Recording, float Phase, float Weight)
{
	Gait.Sequence = Recording;
	Gait.Weight = Recording != nullptr ? FMath::Clamp(Weight, 0.f, 1.f) : 0.f;
	if (Recording == nullptr)
	{
		return;
	}
	// whenever their cycle begins again the recording goes on with its next one, so that it never jumps
	GaitCycle = Phase < GaitPhase - 0.5f ? (GaitCycle + 1) % GaitCycles : GaitCycle;
	GaitPhase = Phase;
	Gait.Time = FMath::Frac(GaitStart + (GaitCycle + Phase) / GaitCycles) * Recording->GetPlayLength();
}

FQuat UTDBodyAnim::Towards(double Yaw, double Pitch)
{
	const FQuat Turn(FVector::UpVector, FMath::DegreesToRadians(Yaw));
	return FQuat(Turn.RotateVector(FVector::ForwardVector), FMath::DegreesToRadians(Pitch)) * Turn;
}

FAnimInstanceProxy* UTDBodyAnim::CreateAnimInstanceProxy()
{
	return new FTDBodyProxy(this);
}

void UTDBodyAnim::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete static_cast<FTDBodyProxy*>(InProxy);
}
