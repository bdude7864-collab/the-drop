#pragma once
#include "Components/ActorComponent.h"
class UAudioComponent : public USceneComponent { public:
  bool IsPlaying() const { return false; } void Play(float = 0.f) {} void Stop() {}
  void SetVolumeMultiplier(float) {} void SetPitchMultiplier(float) {} };
