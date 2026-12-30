#pragma once
#include "CollisionQueryParams.h"
class UWorld { public: bool IsGameWorld() const { return false; }
  double GetTimeSeconds() const { return 0.0; }
  bool LineTraceSingleByObjectType(FHitResult&, const FVector&, const FVector&, const FCollisionObjectQueryParams&, const FCollisionQueryParams&) const { return false; }
  bool FindTeleportSpot(const AActor*, FVector&, FRotator) const { return false; }
  bool LineTraceSingleByChannel(FHitResult&, const FVector&, const FVector&, ECollisionChannel, const FCollisionQueryParams&) const { return false; }
  bool OverlapBlockingTestByChannel(const FVector&, const FQuat&, ECollisionChannel, const FCollisionShape&, const FCollisionQueryParams&, const FCollisionResponseParams&) const { return false; } };
