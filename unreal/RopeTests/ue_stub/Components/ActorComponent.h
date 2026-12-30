#pragma once
#include "CoreMinimal.h"
class UWorld; class AActor;
enum ELevelTick { LEVELTICK_All };
enum ETickingGroup { TG_PrePhysics };
namespace EEndPlayReason { enum Type { Destroyed }; }
struct FTickFunction { bool bCanEverTick = false; bool bStartWithTickEnabled = false; ETickingGroup TickGroup = TG_PrePhysics;
  void AddPrerequisite(UObject*, FTickFunction&) {} };
struct FActorComponentTickFunction : FTickFunction {};
class UActorComponent : public UObject { public:
  FActorComponentTickFunction PrimaryComponentTick;
  UWorld* GetWorld() const { return nullptr; } AActor* GetOwner() const { return nullptr; }
  virtual void BeginPlay() {} virtual void EndPlay(const EEndPlayReason::Type) {}
  virtual void TickComponent(float, ELevelTick, FActorComponentTickFunction*) {} };
class USceneComponent : public UActorComponent { public: FVector GetComponentLocation() const { return FVector(); } FQuat GetComponentQuat() const { return FQuat(); } };
