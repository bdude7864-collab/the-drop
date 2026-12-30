#pragma once
#include "CoreMinimal.h"
namespace ConstructorHelpers {
template <typename T> struct FObjectFinder { T* Object = nullptr; explicit FObjectFinder(const char*) {} bool Succeeded() const { return Object != nullptr; } };
}
