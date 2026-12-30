#pragma once
#include "Components/ActorComponent.h"
#include "CollisionQueryParams.h"
class UCapsuleComponent : public USceneComponent { public:
  float GetUnscaledCapsuleRadius() const { return 34.f; } float GetScaledCapsuleHalfHeight() const { return 96.f; } float GetShapeScale() const { return 1.f; }
  void SetCapsuleRadius(float, bool = true) {} ECollisionChannel GetCollisionObjectType() const { return ECC_Pawn; }
  void InitSweepCollisionParams(FCollisionQueryParams&, FCollisionResponseParams&) const {} };
