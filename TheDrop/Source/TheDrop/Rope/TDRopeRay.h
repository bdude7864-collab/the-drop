// THE DROP - what a rope can lie on and a foot can stand on.
// A ray on the visibility channel also meets the boxes that are only there for the player's gaze and hand: a spot where something can
// be done, a casualty, the capsule of a person. In 4.5 such a box stood round the bad bolt: the rope bent under it, and nobody who
// trusted that bolt ever got past it.
#pragma once

#include "Components/CapsuleComponent.h"
#include "Components/ShapeComponent.h"
#include "Engine/World.h"

namespace TDRopeRay
{
	inline bool IsOnlyForTheEye(const UPrimitiveComponent* What)
	{
		return What != nullptr && What->IsA<UShapeComponent>() && (What->IsA<UCapsuleComponent>() || What->GetCollisionResponseToChannel(ECC_Pawn) != ECR_Block);
	}

	// The first solid thing between two places.
	inline bool Meets(const UWorld* World, FHitResult& Hit, const FVector& From, const FVector& To, FCollisionQueryParams Q)
	{
		for (int32 I = 0; I < 12; ++I)
		{
			if (!World->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Q)) { return false; }
			if (!IsOnlyForTheEye(Hit.GetComponent())) { return true; }
			Q.AddIgnoredComponent(Hit.GetComponent());
		}
		return false;
	}
}
