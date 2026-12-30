#pragma once
#include "Components/ActorComponent.h"
class UStaticMesh; class UMaterialInterface;
namespace EComponentMobility { enum Type { Static, Stationary, Movable }; }
namespace ECollisionEnabled { enum Type { NoCollision, QueryOnly, PhysicsOnly, QueryAndPhysics }; }
class UStaticMeshComponent : public USceneComponent { public:
  void SetupAttachment(USceneComponent*) {} void SetUsingAbsoluteLocation(bool) {} void SetUsingAbsoluteRotation(bool) {}
  void SetUsingAbsoluteScale(bool) {} void SetMobility(EComponentMobility::Type) {} void SetCollisionEnabled(ECollisionEnabled::Type) {}
  bool SetStaticMesh(UStaticMesh*) { return true; } void SetMaterial(int32, UMaterialInterface*) {} void RegisterComponent() {}
  void SetVisibility(bool) {} void SetWorldScale3D(FVector) {} void SetWorldLocationAndRotation(FVector, const FQuat&) {} };
class UInstancedStaticMeshComponent : public USceneComponent { public:
  void SetupAttachment(USceneComponent*) {} void SetUsingAbsoluteLocation(bool) {} void SetUsingAbsoluteRotation(bool) {}
  void SetUsingAbsoluteScale(bool) {} void SetMobility(EComponentMobility::Type) {} void SetCollisionEnabled(ECollisionEnabled::Type) {}
  void SetCanEverAffectNavigation(bool) {} bool SetStaticMesh(UStaticMesh*) { return true; } void SetMaterial(int32, UMaterialInterface*) {}
  void RegisterComponent() {} void SetWorldTransform(const FTransform&) {}
  int32 GetInstanceCount() const { return 0; } void ClearInstances() {}
  TArray<int32> AddInstances(const TArray<FTransform>&, bool, bool = false, bool = true) { return TArray<int32>(); }
  bool BatchUpdateInstancesTransforms(int32, const TArray<FTransform>&, bool = false, bool = false, bool = false) { return true; } };
