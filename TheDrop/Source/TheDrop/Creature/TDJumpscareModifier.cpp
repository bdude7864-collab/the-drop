// THE DROP - the jolt. See TDJumpscareModifier.h.
#include "Creature/TDJumpscareModifier.h"

#include "Creature/TDJumpscareComponent.h"
#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/Actor.h"

bool UTDJumpscareModifier::ModifyCamera(float DeltaTime, FMinimalViewInfo& InOutPOV)
{
	Super::ModifyCamera(DeltaTime, InOutPOV);
	const AActor* Target = CameraOwner != nullptr ? CameraOwner->GetViewTarget() : nullptr;
	const UTDJumpscareComponent* Scare = Target != nullptr ? Target->FindComponentByClass<UTDJumpscareComponent>() : nullptr;
	if (Scare == nullptr || Scare->GetShake() <= 0.f)
	{
		return false;
	}
	const double T = Scare->GetShakeTime();
	const float S = Scare->GetShake() * Alpha;
	// Sums of unrelated sines: smooth enough to read as a body hitting you, never periodic enough to read as a wobble.
	auto N = [T](double F, double P) { return static_cast<float>(FMath::Sin(T * F + P) * 0.6 + FMath::Sin(T * F * 2.31 + P * 1.7) * 0.4); };
	InOutPOV.Rotation.Pitch += S * 2.4f * N(47.0, 0.3);
	InOutPOV.Rotation.Yaw += S * 2.4f * N(53.0, 1.1);
	InOutPOV.Rotation.Roll += S * 4.0f * N(41.0, 2.0);
	InOutPOV.Location += FVector(N(37.0, 0.7), N(43.0, 1.9), N(39.0, 2.6)) * S * 1.4f;
	InOutPOV.FOV += S * 5.f;
	return false;
}
