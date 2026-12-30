// THE DROP - the view's roll, landing nod and tremor. See TDHeadMotionModifier.h.
#include "Body/TDHeadMotionModifier.h"

#include "Body/TDHeadMotionComponent.h"
#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/Actor.h"

bool UTDHeadMotionModifier::ModifyCamera(float DeltaTime, FMinimalViewInfo& InOutPOV)
{
	Super::ModifyCamera(DeltaTime, InOutPOV);
	const AActor* Target = CameraOwner != nullptr ? CameraOwner->GetViewTarget() : nullptr;
	const UTDHeadMotionComponent* Head = Target != nullptr ? Target->FindComponentByClass<UTDHeadMotionComponent>() : nullptr;
	if (Head != nullptr)
	{
		InOutPOV.Rotation.Roll += Head->GetViewRoll() * Alpha;
		InOutPOV.Rotation.Pitch += Head->GetViewPitch() * Alpha;
		InOutPOV.Rotation.Yaw += Head->GetViewYaw() * Alpha;
	}
	return false;   // later modifiers still run
}
