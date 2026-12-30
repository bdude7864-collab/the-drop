#pragma once
#include "CoreMinimal.h"
class UWorld;
inline void DrawDebugLine(const UWorld*, const FVector&, const FVector&, const FColor&, bool = false, float = -1.f, uint8 = 0, float = 0.f) {}
inline void DrawDebugPoint(const UWorld*, const FVector&, float, const FColor&, bool = false, float = -1.f, uint8 = 0) {}
