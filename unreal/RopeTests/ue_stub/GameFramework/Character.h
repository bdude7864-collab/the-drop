#pragma once
#include "Components/ActorComponent.h"
#include "CollisionQueryParams.h"
class UCharacterMovementComponent;
class AActor : public UObject { public: template <typename T> T* FindComponentByClass() const { return nullptr; } USceneComponent* GetRootComponent() const { return nullptr; } FVector GetActorLocation() const { return FVector(); } FRotator GetActorRotation() const { return FRotator(); } FVector GetActorForwardVector() const { return FVector(1, 0, 0); } bool TeleportTo(const FVector&, const FRotator&, bool = false, bool = false) { return true; } FVector GetVelocity() const { return FVector(); }
  bool SetActorLocation(const FVector&, bool = false, FHitResult* = nullptr, ETeleportType = ETeleportType::None) { return true; } };
class APawn : public AActor { public: FVector GetPendingMovementInputVector() const { return FVector(); } FVector GetLastMovementInputVector() const { return FVector(); } };
class UCapsuleComponent;
class ACharacter : public APawn { public: UCharacterMovementComponent* GetCharacterMovement() const { return nullptr; } UCapsuleComponent* GetCapsuleComponent() const { return nullptr; } };
