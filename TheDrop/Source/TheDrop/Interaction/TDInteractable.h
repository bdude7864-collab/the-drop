// THE DROP - anything Eli can use with the interact key (E): papers to read, cans and bags to search, and later
// workbenches and teammates to talk to. UTDInteractionComponent finds what he is looking at and shows the prompt.
#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "TDInteractable.generated.h"

class ATDCharacter;

UINTERFACE(MinimalAPI, meta=(CannotImplementInterfaceInBlueprint))
class UTDInteractable : public UInterface
{
	GENERATED_BODY()
};

class THEDROP_API ITDInteractable
{
	GENERATED_BODY()

public:
	// The verb next to the key ("Read", "Search"). Empty means there is nothing to do with it right now.
	virtual FText GetInteractVerb() const { return FText::GetEmpty(); }

	// What it is ("Notice to residents", "Ammo can").
	virtual FText GetInteractName() const { return FText::GetEmpty(); }

	// True when an item with no verb still shows its label on look-at (e.g. a checked bad anchor showing its verdict).
	virtual bool ShowLabelWithoutVerb() const { return false; }

	// Hold-to-use duration in seconds; <= 0 means an immediate tap on E.
	virtual float GetInteractHoldSeconds() const { return 0.f; }

	// Held as long as he likes, and he may walk while he does: it never ends by itself, and the bar shows GetHoldsOnShare (a collar that is wound,
	// a stretcher that goes along). GetInteractHoldSeconds only has to be over 0.
	virtual bool HoldsOn() const { return false; }
	virtual float GetHoldsOnShare() const { return 0.f; }

	// Hands pose while holding E: true uses Rig (both hands up at the bolt/sling), false uses Work (hands busy in front).
	virtual bool InteractUsesRigPose() const { return false; }

	// Called when E goes down on a holdable target; return false to refuse before starting the hold (e.g. duplicate group toast).
	virtual bool CanBeginInteractHold(ATDCharacter* Who) { return true; }

	// Live 0..1 progress each frame while E is held.
	virtual void OnInteractHoldProgress(ATDCharacter* Who, float Progress01) {}

	// Called if the player lets go of E or moves more than 60 cm before the hold completes.
	virtual void OnInteractHoldCancelled(ATDCharacter* Who) {}

	virtual void Interact(ATDCharacter* Who) {}
};
