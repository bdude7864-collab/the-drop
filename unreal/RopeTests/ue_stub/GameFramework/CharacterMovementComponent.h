#pragma once
#include "GameFramework/Character.h"
enum EMovementMode { MOVE_None, MOVE_Walking, MOVE_Falling, MOVE_Custom };
class UMovementComponent : public UActorComponent { public:
  TObjectPtr<USceneComponent> UpdatedComponent; FVector Velocity;
  bool SafeMoveUpdatedComponent(const FVector&, const FQuat&, bool, FHitResult&, ETeleportType = ETeleportType::None) { return true; }
  virtual float SlideAlongSurface(const FVector&, float, const FVector&, FHitResult&, bool = false) { return 0.f; }
  virtual void UpdateComponentVelocity() {} };
class UCharacterMovementComponent : public UMovementComponent { public:
  virtual void SetMovementMode(EMovementMode, uint8 = 0) {}
protected:
  virtual float SlideAlongSurface(const FVector&, float, const FVector&, FHitResult&, bool) override { return 0.f; } };
