// THE DROP - tips the view by the head's roll and landing nod, and by a tremor while something shakes you
// (UTDHeadMotionComponent on the view target). Only the view turns: the control rotation, where you aim and look, stays
// where you put it.
#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraModifier.h"
#include "TDHeadMotionModifier.generated.h"

UCLASS()
class THEDROP_API UTDHeadMotionModifier : public UCameraModifier
{
	GENERATED_BODY()

public:
	virtual bool ModifyCamera(float DeltaTime, struct FMinimalViewInfo& InOutPOV) override;
};
