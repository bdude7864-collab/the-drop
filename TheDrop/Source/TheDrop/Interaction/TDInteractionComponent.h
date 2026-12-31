// THE DROP - what Eli is looking at and can use. A short sweep from the eyes finds the nearest interactable within arm's
// reach; the only HUD text in the game is its prompt under the centre of the screen ("E  Read  Notice to residents") and
// a line after picking things up ("Cloth +1   Parts +4").
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TDInteractionComponent.generated.h"

class STDInteractOverlay;

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDInteractionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDInteractionComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// The interact key: use whatever has the focus (or begin/release a hold-to-use interaction).
	void InteractPressed();
	void InteractReleased();

	// Starts or continues a scripted hold on Target (for automated mission runs) through the same hold-to-use path.
	bool StartInteractOn(AActor* Target, bool bScriptedHold = false);
	void StopHold(bool bCancelled);
	bool IsHoldingInteract() const { return HoldTarget.IsValid(); }
	float GetHoldProgress() const { return HoldDuration > 0.f ? FMath::Clamp(HoldElapsed / HoldDuration, 0.f, 1.f) : 0.f; }

	// A line under the prompt for a few seconds, then it fades.
	void ShowToast(const FText& Text, float Seconds = 2.6f);
	// The prompt and the notice make way for a menu, and come back as they were.
	void SetScreenShown(bool bShown);
	// The line that is up now, empty when none is: help texts wait for somebody else's to be read.
	FText GetToast() const { return ToastLeft > 0.f ? ShownToast : FText::GetEmpty(); }

	AActor* GetFocus() const { return Focus.Get(); }
	// For the scripted runs: what keeps the prompt of Target from coming up, seen from here.
	FString WhyNot(AActor* Target) const;

	// Something he does with his hands needs keys that mean something else at other times (hauling: R and Q, a band: 1 to 3). Whoever needs
	// them says so every tick; the pistol, the pack and the rope leave them alone meanwhile.
	void TakeKeys(float Seconds = 0.25f) { KeysTakenFor = FMath::Max(KeysTakenFor, Seconds); }
	bool AreKeysTaken() const { return KeysTakenFor > 0.f; }

	// Arm's length from the eyes, and how fat the aim is so a sheet on the floor is easy to point at.
	UPROPERTY(EditAnywhere, Category="Interaction", meta=(ClampMin="50", ForceUnits="cm"))
	float Reach = 180.f;

	UPROPERTY(EditAnywhere, Category="Interaction", meta=(ClampMin="0", ForceUnits="cm"))
	float AimRadius = 7.f;

	// When nothing is under the aim: anything usable this close to the eyes and inside this cone of the view still
	// gets the prompt (nearest the centre first), so a sheet by your boots doesn't need pixel aim.
	UPROPERTY(EditAnywhere, Category="Interaction", meta=(ClampMin="0", ForceUnits="cm"))
	float AssistReach = 240.f;

	UPROPERTY(EditAnywhere, Category="Interaction", meta=(ClampMin="0", ClampMax="89", ForceUnits="deg"))
	float AssistCone = 32.f;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	AActor* FindFocus() const;
	mutable TArray<TWeakObjectPtr<AActor>> Known;      // everything in the world that can be used, looked up twice a second
	mutable double KnownAt = -10.0;
	void EnsureOverlay();
	void ShowPrompt(AActor* Target);
	void ApplyHoldHands(bool bActive, bool bRigPose);

	// Optional fallback handler when E is pressed with no world target in focus (e.g. tying or load-testing a master point in hand).
	TFunction<bool()> FallbackPressHandler;
	TFunction<void()> FallbackReleaseHandler;

public:
	void SetFallbackInteract(TFunction<bool()> OnPress, TFunction<void()> OnRelease = nullptr)
	{
		FallbackPressHandler = MoveTemp(OnPress);
		FallbackReleaseHandler = MoveTemp(OnRelease);
	}
	void ClearFallbackInteract()
	{
		FallbackPressHandler = nullptr;
		FallbackReleaseHandler = nullptr;
	}
	void SetPromptProgress(float Progress01);

private:
	TWeakObjectPtr<AActor> Focus;
	TWeakObjectPtr<AActor> HoldTarget;
	FVector HoldStartLocation = FVector::ZeroVector;
	float HoldElapsed = 0.f;
	float HoldDuration = 0.f;
	bool bHoldUsesRig = false;
	bool bInteractDown = false;
	bool bScriptedHoldActive = false;
	bool bFallbackHolding = false;
	TSharedPtr<STDInteractOverlay> Overlay;
	FText ShownVerb;
	FText ShownName;
	bool bShownForPad = false;     // the key beside it is the pad's X, not E
	FText ShownToast;
	float ToastLeft = 0.f;
	float KeysTakenFor = 0.f;
	float ToastTotal = 0.f;
};
