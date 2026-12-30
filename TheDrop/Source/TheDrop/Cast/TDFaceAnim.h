// THE DROP - the face of a MetaHuman that stands in the world: it goes along with the body and looks where it is told.
//
// The head is turned by the body (TDBodyAnim): the MetaHuman's own rig of the face takes neck and head from there once more after
// this, and would undo it here. Eyes, lids, the mouth while somebody talks and what they feel move through the face's own control
// curves (TDFaceCurves), which that rig turns into skin and joints.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Cast/TDGaze.h"
#include "Cast/TDMood.h"
#include "Cast/TDSpeech.h"
#include "TDFaceAnim.generated.h"

UCLASS(Transient, NotBlueprintable)
class THEDROP_API UTDFaceAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	// Set on the game thread, used by the next evaluation.
	TD::Cast::GazePose Look;
	TD::Cast::MouthPose Mouth;
	TD::Cast::FacePose Feels;
	float Held = 0.f;      // as in TDBodyAnim

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;
};
