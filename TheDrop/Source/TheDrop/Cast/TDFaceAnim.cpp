// THE DROP - the face of a MetaHuman that stands in the world. See TDFaceAnim.h.
#include "Cast/TDFaceAnim.h"

#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "AnimNodes/AnimNode_CopyPoseFromMesh.h"
#include "BoneContainer.h"
#include "Cast/TDBodyAnim.h"
#include "Cast/TDFaceCurves.h"

namespace
{
	struct FTDFaceProxy : public FAnimInstanceProxy
	{
		explicit FTDFaceProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance)
		{
			Body.bUseAttachedParent = true;
			Body.bCopyCurves = true;
		}

		virtual void Initialize(UAnimInstance* InAnimInstance) override
		{
			FAnimInstanceProxy::Initialize(InAnimInstance);
			Body.Initialize_AnyThread(FAnimationInitializeContext(this));
		}

		virtual void CacheBones() override
		{
			if (bBoneCachesInvalidated)
			{
				Body.CacheBones_AnyThread(FAnimationCacheBonesContext(this));
				bBoneCachesInvalidated = false;
			}
		}

		virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override
		{
			FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
			const UTDFaceAnim* Face = CastChecked<UTDFaceAnim>(InAnimInstance);
			Look = Face->Look;
			Mouth = Face->Mouth;
			Feels = Face->Feels;
			Held = Face->Held;
			Body.PreUpdate(InAnimInstance);
		}

		virtual void UpdateAnimationNode(const FAnimationUpdateContext& InContext) override
		{
			Body.Update_AnyThread(InContext);
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			Body.Evaluate_AnyThread(Output);

			// The eyes stay on what they look at, whatever the head does under them.
			TD::Cast::GazePose Eyes = Look;
			const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
			const int32 Pose = Bones.GetPoseBoneIndexForBoneName(FName(TEXT("head")));
			if (Pose != INDEX_NONE && Held > 0.0)
			{
				FQuat Rest = FQuat::Identity, Head = FQuat::Identity;
				for (FCompactPoseBoneIndex Bone = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Pose)); Bone != INDEX_NONE; Bone = Bones.GetParentBoneIndex(Bone))
				{
					Rest = Bones.GetRefPoseTransform(Bone).GetRotation() * Rest;
					Head = Output.Pose[Bone].GetRotation() * Head;
				}
				const FVector Ahead = UTDBodyAnim::Towards(Look.HeadYaw + Look.EyeYaw, Look.HeadPitch + Look.EyePitch).RotateVector(FVector::RightVector);
				const FVector Sight = (Head * Rest.Inverse()).UnrotateVector(Ahead);
				Eyes.EyeYaw = FMath::Lerp(Look.EyeYaw, FMath::RadiansToDegrees(FMath::Atan2(-Sight.X, Sight.Y)), Held);
				Eyes.EyePitch = FMath::Lerp(Look.EyePitch, FMath::RadiansToDegrees(FMath::Atan2(Sight.Z, FMath::Max(Sight.Size2D(), 0.01))), Held);
			}
			float Values[TD::Cast::MaxFaceCurves] = {};
			TD::Cast::MixFace(Eyes, Mouth, Feels, Values);
			const TArray<FName>& Names = CurveNamesOfFace();
			for (int32 I = 0; I < Names.Num(); ++I)
			{
				Output.Curve.Set(Names[I], Values[I]);
			}
			return true;
		}

		static const TArray<FName>& CurveNamesOfFace()
		{
			static const TArray<FName> Names = []()
			{
				TArray<FName> All;
				for (int32 I = 0; I < TD::Cast::NumFaceCurves(); ++I)
				{
					All.Add(FName(FString(TEXT("CTRL_expressions_")) + UTF8_TO_TCHAR(TD::Cast::FaceCurveName(I))));
				}
				return All;
			}();
			return Names;
		}

		FAnimNode_CopyPoseFromMesh Body;
		TD::Cast::GazePose Look;
		TD::Cast::MouthPose Mouth;
		TD::Cast::FacePose Feels;
		double Held = 0.0;
	};
}

FAnimInstanceProxy* UTDFaceAnim::CreateAnimInstanceProxy()
{
	return new FTDFaceProxy(this);
}

void UTDFaceAnim::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete static_cast<FTDFaceProxy*>(InProxy);
}
