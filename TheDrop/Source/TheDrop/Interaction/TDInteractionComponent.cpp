// THE DROP - interaction focus, prompt and pickup line.
#include "Interaction/TDInteractionComponent.h"

#include "Interaction/TDInteractable.h"
#include "Body/TDHandsComponent.h"
#include "Mission/TDPerson.h"
#include "Papers/TDPaperJournalComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "TDCharacter.h"
#include "UI/STDInteractOverlay.h"
#include "CollisionQueryParams.h"
#include "Components/PrimitiveComponent.h"
#include "EngineUtils.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"

#define LOCTEXT_NAMESPACE "TDInteraction"

UTDInteractionComponent::UTDInteractionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;   // after the camera has moved this frame
}

void UTDInteractionComponent::BeginPlay()
{
	Super::BeginPlay();
}

void UTDInteractionComponent::EnsureOverlay()
{
	// The default pawn is possessed after its BeginPlay, so this waits for the first tick with a local controller.
	const APawn* Pawn = Cast<APawn>(GetOwner());
	if (!Overlay.IsValid() && Pawn != nullptr && Pawn->IsLocallyControlled() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		SAssignNew(Overlay, STDInteractOverlay);
		GEngine->GameViewport->AddViewportWidgetContent(Overlay.ToSharedRef(), 5);
	}
}

void UTDInteractionComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	StopHold(true);
	if (Overlay.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Overlay.ToSharedRef());
	}
	Overlay.Reset();
	Super::EndPlay(EndPlayReason);
}

// Something on a person (a strap, a ring) lies within his body or just behind the front of it: a hand goes round there, so he himself is not in the way of it.
static bool IsOnHim(const FHitResult& Block, const FVector& Thing)
{
	const AActor* Who = Block.GetActor();
	if (Who != nullptr && Who->GetParentActor() != nullptr) { Who = Who->GetParentActor(); }
	return Cast<ATDPerson>(Who) != nullptr && FVector::Dist(Block.ImpactPoint, Thing) < 35.0;
}

// It has something that a look stops at: what is switched off has no collision, and what looks go through is not meant to be found.
static bool CanBeSeen(const AActor& Thing)
{
	for (const UActorComponent* C : Thing.GetComponents())
	{
		const UPrimitiveComponent* P = Cast<UPrimitiveComponent>(C);
		if (P != nullptr && P->IsRegistered() && P->IsQueryCollisionEnabled() && P->GetCollisionResponseToChannel(ECC_Visibility) != ECR_Ignore) { return true; }
	}
	return false;
}

AActor* UTDInteractionComponent::FindFocus() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const APlayerController* PC = Pawn != nullptr ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	if (PC == nullptr || PC->PlayerCameraManager == nullptr)
	{
		return nullptr;
	}
	const FVector Start = PC->PlayerCameraManager->GetCameraLocation();
	const FVector End = Start + PC->PlayerCameraManager->GetCameraRotation().Vector() * Reach;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDInteract), false, GetOwner());
	FHitResult Hit;
	if (GetWorld()->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, ECC_Visibility,
		FCollisionShape::MakeSphere(AimRadius), Params))
	{
		AActor* Actor = Hit.GetActor();
		const ITDInteractable* Usable = Cast<ITDInteractable>(Actor);
		if (Usable != nullptr && (!Usable->GetInteractVerb().IsEmpty()
			|| (Usable->ShowLabelWithoutVerb() && !Usable->GetInteractName().IsEmpty())))
		{
			return Actor;
		}
	}

	// Assist: the usable thing nearest the centre of view within reach, if nothing solid is in between.
	const FVector Forward = PC->PlayerCameraManager->GetCameraRotation().Vector();
	const float MinCos = FMath::Cos(FMath::DegreesToRadians(AssistCone));
	// Whatever can be used is known by name. Asking the physics for all that touches a sphere this large took two milliseconds of every frame in the bus, for every triangle of it was asked.
	const double Now = GetWorld()->GetRealTimeSeconds();
	if (Now - KnownAt > 0.5 || Now < KnownAt)
	{
		KnownAt = Now;
		Known.Reset();
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (Cast<ITDInteractable>(*It) != nullptr) { Known.Add(*It); }
		}
	}
	AActor* Best = nullptr;
	float BestCos = MinCos;
	for (const TWeakObjectPtr<AActor>& K : Known)
	{
		AActor* Actor = K.Get();
		if (Actor == nullptr || Actor == GetOwner() || FVector::DistSquared(Actor->GetActorLocation(), Start) > FMath::Square(2000.0))
		{
			continue;
		}
		const FBox Box = Actor->GetComponentsBoundingBox(false);
		if (!Box.IsValid || FVector::DistSquared(Box.GetCenter(), Start) > FMath::Square(static_cast<double>(AssistReach)))
		{
			continue;
		}
		const ITDInteractable* Usable = Cast<ITDInteractable>(Actor);
		if (Usable == nullptr || Usable->GetInteractVerb().IsEmpty() || !CanBeSeen(*Actor))
		{
			continue;
		}
		const FVector Target = Box.GetCenter();
		const FVector To = Target - Start;
		const float Dist = To.Size();
		const float Cos = Dist > 1.f ? FVector::DotProduct(To / Dist, Forward) : 1.f;
		if (Dist > AssistReach || Cos <= BestCos)
		{
			continue;
		}
		FHitResult Block;
		if (GetWorld()->LineTraceSingleByChannel(Block, Start, Target, ECC_Visibility, Params) && Block.GetActor() != Actor && !IsOnHim(Block, Target))
		{
			continue;   // a wall or a beam in the way
		}
		Best = Actor;
		BestCos = Cos;
	}
	return Best;
}

FString UTDInteractionComponent::WhyNot(AActor* Target) const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const APlayerController* PC = Pawn != nullptr ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	const ITDInteractable* Usable = Cast<ITDInteractable>(Target);
	if (PC == nullptr || PC->PlayerCameraManager == nullptr || Usable == nullptr)
	{
		return TEXT("there is nothing to use");
	}
	const auto Named = [Target](const FHitResult& Hit) { return Hit.GetActor() == nullptr ? FString(TEXT("nothing")) : Hit.GetActor() == Target ? FString(TEXT("itself")) : Hit.GetActor()->GetActorNameOrLabel(); };
	const FVector At = Target->GetComponentsBoundingBox(false).GetCenter();
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(TDInteract), false, GetOwner());
	const auto Look = [this, &At, &Params](const FVector& Start, const FVector& Ahead, FHitResult& Middle, FHitResult& Between)
	{
		GetWorld()->SweepSingleByChannel(Middle, Start, Start + Ahead * Reach, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(AimRadius), Params);
		GetWorld()->LineTraceSingleByChannel(Between, Start, At, ECC_Visibility, Params);
	};
	const FVector Start = PC->PlayerCameraManager->GetCameraLocation();
	const FVector Ahead = PC->PlayerCameraManager->GetCameraRotation().Vector();
	FHitResult Middle, Between, Facing, Clear;
	Look(Start, Ahead, Middle, Between);
	// a script stands somewhere and looks there in the same moment, before the camera has followed: what would he see who had turned to it?
	const FVector Eyes = Pawn->GetPawnViewLocation();
	Look(Eyes, (At - Eyes).GetSafeNormal(), Facing, Clear);
	const double Far = FVector::Dist(Eyes, At);
	const bool bWould = Facing.GetActor() == Target || (Far < AssistReach && (Clear.GetActor() == nullptr || Clear.GetActor() == Target || IsOnHim(Clear, At)));
	return FString::Printf(TEXT("%.0f cm away, %.0f degrees off the middle, in the middle %s, between them %s; turned to it from %.0f cm: %s%s"), FVector::Dist(Start, At),
		FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct((At - Start).GetSafeNormal(), Ahead), -1.0, 1.0))), *Named(Middle), *Named(Between), Far,
		bWould ? TEXT("up") : *FString::Printf(TEXT("NOT UP EITHER, %s and %s in the way"), *Named(Facing), *Named(Clear)), Usable->GetInteractVerb().IsEmpty() ? TEXT(", it has no verb now") : TEXT(""));
}

void UTDInteractionComponent::ShowPrompt(AActor* Target)
{
	if (!Overlay.IsValid())
	{
		return;
	}
	const ITDInteractable* Usable = Cast<ITDInteractable>(Target);
	if (Usable == nullptr)
	{
		Overlay->ClearPrompt();
		ShownVerb = FText::GetEmpty();
		return;
	}
	const FText Verb = Usable->GetInteractVerb();
	const FText Name = Usable->GetInteractName();
	if (Verb.IsEmpty() && (!Usable->ShowLabelWithoutVerb() || Name.IsEmpty()))
	{
		Overlay->ClearPrompt();
		ShownVerb = FText::GetEmpty();
		ShownName = FText::GetEmpty();
		return;
	}
	const bool bPad = ATDRopeTestHarness::WasPadLast();
	if (!Verb.EqualTo(ShownVerb) || !Name.EqualTo(ShownName) || bPad != bShownForPad)
	{
		bShownForPad = bPad;
		Overlay->SetPrompt(Verb.IsEmpty() ? FText::GetEmpty() : bPad ? LOCTEXT("KeyPad", "X") : LOCTEXT("Key", "E"), Verb, Name);
		ShownVerb = Verb;
		ShownName = Name;
	}
}

void UTDInteractionComponent::ApplyHoldHands(bool bActive, bool bRigPose)
{
	ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	if (Who != nullptr && Who->Hands != nullptr)
	{
		if (bRigPose)
		{
			Who->Hands->bRiggingSpot = bActive;
			Who->Hands->RigSpot = bActive ? HoldTarget.Get() : nullptr;
		}
		else
		{
			Who->Hands->bWorking = bActive;
		}
	}
}

void UTDInteractionComponent::SetPromptProgress(float Progress01)
{
	if (Overlay.IsValid())
	{
		Overlay->SetHoldProgress(Progress01);
	}
}

void UTDInteractionComponent::StopHold(bool bCancelled)
{
	AActor* Active = HoldTarget.Get();
	if (Active != nullptr)
	{
		ApplyHoldHands(false, bHoldUsesRig);
		if (bCancelled)
		{
			if (ITDInteractable* Usable = Cast<ITDInteractable>(Active))
			{
				Usable->OnInteractHoldCancelled(Cast<ATDCharacter>(GetOwner()));
			}
		}
	}
	HoldTarget.Reset();
	HoldElapsed = 0.f;
	HoldDuration = 0.f;
	bHoldUsesRig = false;
	bScriptedHoldActive = false;
	if (Overlay.IsValid())
	{
		Overlay->SetHoldProgress(0.f);
	}
}

void UTDInteractionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	EnsureOverlay();
	KeysTakenFor = FMath::Max(0.f, KeysTakenFor - DeltaTime);

	ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	if (HoldTarget.IsValid())
	{
		AActor* Active = HoldTarget.Get();
		ITDInteractable* Usable = Cast<ITDInteractable>(Active);
		const bool bOn = Usable != nullptr && Usable->HoldsOn();
		const bool bMovedTooFar = Who != nullptr && (bOn ? FVector::Dist(Who->GetActorLocation(), Active->GetActorLocation()) > 330.f : FVector::Dist(Who->GetActorLocation(), HoldStartLocation) > 110.f);      // the last step of a run is no change of mind
		const bool bStillHeld = bInteractDown || bScriptedHoldActive;
		if (!bStillHeld || bMovedTooFar || Usable == nullptr || Usable->GetInteractVerb().IsEmpty())
		{
			if (bScriptedHoldActive)
			{
				UE_LOG(LogTemp, Display, TEXT("[TD use] the hold on %s breaks after %.1f of %.1f s: %s, %.0f cm from where it began"), *GetNameSafe(Active), HoldElapsed, HoldDuration,
					bMovedTooFar ? TEXT("he has moved") : Usable == nullptr ? TEXT("nothing to use") : TEXT("it has no verb any more"), Who != nullptr ? FVector::Dist(Who->GetActorLocation(), HoldStartLocation) : 0.0);
			}
			StopHold(true);
		}
		else
		{
			Focus = Active;
			ShowPrompt(Active);
			HoldElapsed += DeltaTime;
			const float Progress = bOn ? FMath::Clamp(Usable->GetHoldsOnShare(), 0.01f, 1.f) : HoldDuration > 0.f ? FMath::Clamp(HoldElapsed / HoldDuration, 0.f, 1.f) : 1.f;
			Usable->OnInteractHoldProgress(Who, Progress);
			if (Overlay.IsValid())
			{
				Overlay->SetHoldProgress(Progress);
			}
			if (!bOn && HoldElapsed >= HoldDuration)
			{
				StopHold(false);
				Usable->Interact(Who);
				Focus = nullptr;
				ShownVerb = FText::GetEmpty();
				ShownName = FText::GetEmpty();
				if (Overlay.IsValid())
				{
					Overlay->ClearPrompt();
				}
			}
		}
	}
	else
	{
		const UTDPaperJournalComponent* Journal = GetOwner()->FindComponentByClass<UTDPaperJournalComponent>();
		const bool bReading = Journal != nullptr && Journal->IsOpen();
		AActor* NewFocus = bReading ? nullptr : FindFocus();
		if (NewFocus != Focus.Get() || NewFocus != nullptr)
		{
			Focus = NewFocus;
			ShowPrompt(NewFocus);
		}
	}

	if (ToastLeft > 0.f && Overlay.IsValid())
	{
		ToastLeft = FMath::Max(0.f, ToastLeft - DeltaTime);
		Overlay->SetToastOpacity(FMath::Clamp(ToastLeft / 0.6f, 0.f, 1.f));   // the last 0.6 s fade out
	}
}

bool UTDInteractionComponent::StartInteractOn(AActor* Target, bool bScriptedHold)
{
	ITDInteractable* Usable = Cast<ITDInteractable>(Target);
	ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	if (Usable == nullptr || Who == nullptr || Usable->GetInteractVerb().IsEmpty())
	{
		return false;
	}
	const float HoldSec = Usable->GetInteractHoldSeconds();
	if (HoldSec <= 0.f)
	{
		Usable->Interact(Who);
		Focus = nullptr;
		ShownVerb = FText::GetEmpty();
		ShownName = FText::GetEmpty();
		if (Overlay.IsValid())
		{
			Overlay->ClearPrompt();
		}
		return true;
	}
	if (!Usable->CanBeginInteractHold(Who))
	{
		return false;
	}
	StopHold(true);
	HoldTarget = Target;
	HoldStartLocation = Who->GetActorLocation();
	HoldElapsed = 0.f;
	HoldDuration = HoldSec;
	bHoldUsesRig = Usable->InteractUsesRigPose();
	bScriptedHoldActive = bScriptedHold;
	ApplyHoldHands(true, bHoldUsesRig);
	ShowPrompt(Target);
	if (Overlay.IsValid())
	{
		Overlay->SetHoldProgress(0.01f);
	}
	return true;
}

void UTDInteractionComponent::InteractPressed()
{
	bInteractDown = true;
	AActor* Target = Focus.Get();
	if (Target != nullptr && StartInteractOn(Target, false))
	{
		return;
	}
	if (FallbackPressHandler && FallbackPressHandler())
	{
		bFallbackHolding = true;
	}
}

void UTDInteractionComponent::InteractReleased()
{
	bInteractDown = false;
	if (HoldTarget.IsValid() && !bScriptedHoldActive)
	{
		StopHold(true);
	}
	if (bFallbackHolding)
	{
		bFallbackHolding = false;
		if (FallbackReleaseHandler)
		{
			FallbackReleaseHandler();
		}
	}
}

void UTDInteractionComponent::SetScreenShown(bool bShown)
{
	if (Overlay.IsValid())
	{
		Overlay->SetVisibility(bShown ? EVisibility::HitTestInvisible : EVisibility::Collapsed);
	}
}

void UTDInteractionComponent::ShowToast(const FText& Text, float Seconds)
{
	if (Overlay.IsValid())
	{
		Overlay->SetToast(Text);
		Overlay->SetToastOpacity(1.f);
	}
	ShownToast = Text;
	ToastLeft = ToastTotal = FMath::Max(0.6f, Seconds);
}

#undef LOCTEXT_NAMESPACE
