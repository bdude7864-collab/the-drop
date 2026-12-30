// THE DROP - jolts the view while a Glim has you (UTDJumpscareComponent on the view target): a violent, irregular shake
// of aim and position and a punch of the lens on impact. Only the view moves; nothing about your aim is kept.
#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraModifier.h"
#include "TDJumpscareModifier.generated.h"

UCLASS()
class THEDROP_API UTDJumpscareModifier : public UCameraModifier
{
	GENERATED_BODY()

public:
	virtual bool ModifyCamera(float DeltaTime, struct FMinimalViewInfo& InOutPOV) override;
};
