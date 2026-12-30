#pragma once

#include "CoreMinimal.h"
#include "Gear/TDPistolMoves.h"

// How Eli's hands lie on the pistol and on its magazine. The numbers come from a fit of his real gloves to the real gun
// (blender/eli_arms/pistol_grips.py): nothing of a hand is inside the gun or the other hand, and what should touch does.
// Everything is in camera space: +X ahead, +Y right, +Z up, cm.
namespace TDPistolGrips
{
	// The angles are those of the hands component: [index, middle, ring, little finger, thumb][joint][flex, spread, twist].
	struct FHandPose
	{
		FVector Wrist = FVector::ZeroVector;
		FQuat Frame = FQuat::Identity;     // X from the wrist to the knuckles, Y to the thumb's side
		float Angles[5][3][3] = {};
	};

	// Gun: where the pistol is under the camera (its origin is the middle of the grip).
	FHandPose LeftHand(const TD::Gear::PistolPicture& P, const FTransform& Gun);
	FHandPose RightHand(const TD::Gear::PistolPicture& P, const FTransform& Gun);

	// The magazine, as it goes in and out of the well or in the left hand.
	FTransform Magazine(const TD::Gear::PistolPicture& P, const FTransform& Gun);
}
