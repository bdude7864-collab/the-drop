// THE DROP - call-out answer point. See TDCallPoint.h.
#include "Mission/TDCallPoint.h"

#include "Components/SceneComponent.h"

ATDCallPoint::ATDCallPoint()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
}
