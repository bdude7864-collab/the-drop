// THE DROP - looking closely. See TDLookCloserComponent.h.
#include "Body/TDLookCloserComponent.h"

#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDPistolComponent.h"
#include "InputCoreTypes.h"
#include "Rope/TDRopeComponent.h"
#include "TDCharacter.h"

UTDLookCloserComponent::UTDLookCloserComponent() { PrimaryComponentTick.bCanEverTick = true; }

void UTDLookCloserComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	const APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
	if (Camera == nullptr && Who != nullptr) { Camera = Who->FindComponentByClass<UCameraComponent>(); }
	if (Camera == nullptr) { return; }
	Asked -= DeltaTime;
	// on the pad the left trigger has other work on the rope, and draws the pistol of whoever has one
	const bool bPadFree = Who != nullptr && (Who->Rope == nullptr || !Who->Rope->IsClippedIn()) && (Who->Pistol == nullptr || !Who->Pistol->HasPistol());
	const bool bHolds = PC != nullptr && !PC->bShowMouseCursor && (PC->IsInputKeyDown(EKeys::RightMouseButton) || (bPadFree && PC->IsInputKeyDown(EKeys::Gamepad_LeftTrigger)));
	const bool bWants = (bHolds || Asked > 0.f) && Who->GetVelocity().Size() < StillCmS;
	const float Was = How;
	How = FMath::FInterpTo(How, bWants ? 1.f : 0.f, DeltaTime, bHolds ? 6.f : bWants ? 2.f : 7.f);
	if (!bWants && How < 0.002f) { How = 0.f; }
	if (Was == 0.f && How > 0.f) { Wide = Camera->FieldOfView; }       // whatever it is now: a setting may have changed it
	if (Was != How) { Camera->SetFieldOfView(FMath::Lerp(Wide, Wide * Narrowest, How)); }
}
