#pragma once
#include "CoreMinimal.h"
class AActor;
enum ECollisionChannel { ECC_WorldStatic, ECC_Visibility, ECC_Pawn };
enum class ETeleportType { None };
struct FHitResult { float Time = 1.f; FVector ImpactPoint, ImpactNormal, Normal; uint8 bStartPenetrating : 1; FHitResult() : bStartPenetrating(0) {} bool IsValidBlockingHit() const { return false; } };
struct FCollisionQueryParams { FCollisionQueryParams(FName, const TStatId&, bool, const AActor*) {} };
struct FCollisionObjectQueryParams { explicit FCollisionObjectQueryParams(ECollisionChannel) {} };
#define SCENE_QUERY_STAT(Name) FName(#Name), TStatId()
struct FCollisionResponseParams {};
struct FCollisionShape { static FCollisionShape MakeCapsule(float, float) { return FCollisionShape(); } };
