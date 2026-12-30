#pragma once
#include "CoreMinimal.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundBase.h"
namespace EAttachLocation { enum Type { KeepRelativeOffset, KeepWorldPosition, SnapToTarget, SnapToTargetIncludingScale }; }
class USoundAttenuation; class USoundConcurrency;
class UGameplayStatics { public:
  static void PlaySoundAtLocation(const UObject*, USoundBase*, FVector, float = 1.f, float = 1.f) {}
  static UAudioComponent* SpawnSoundAttached(USoundBase*, USceneComponent*, FName = FName(), FVector = FVector(),
    EAttachLocation::Type = EAttachLocation::KeepRelativeOffset, bool = false, float = 1.f, float = 1.f, float = 0.f,
    USoundAttenuation* = nullptr, USoundConcurrency* = nullptr, bool = true) { return nullptr; } };
