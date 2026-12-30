// THE DROP - the body under the eyes. See TDHeadMotionComponent.h.
#include "Body/TDHeadMotionComponent.h"

#include "Body/TDHeadMotionModifier.h"
#include "TDCharacter.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Rope/TDRopeComponent.h"

UTDHeadMotionComponent::UTDHeadMotionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;   // after the movement component has moved the body this frame
}

void UTDHeadMotionComponent::BeginPlay()
{
	Super::BeginPlay();
	if (ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		Character->LandedDelegate.AddUniqueDynamic(this, &UTDHeadMotionComponent::HandleLanded);
	}
}

void UTDHeadMotionComponent::HandleLanded(const FHitResult& Hit)
{
	if (const ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		Motion.Land(FMath::Max(0.0, -Character->GetVelocity().Z) / 100.0);
	}
}

void UTDHeadMotionComponent::SetTremor(const FRotator& ViewDegrees, const FVector2D& EyesRightUpCm)
{
	TremorView = ViewDegrees;
	TremorEyes = EyesRightUpCm;
}

void UTDHeadMotionComponent::FindRig()
{
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	Camera = Character != nullptr ? Character->FindComponentByClass<UCameraComponent>() : nullptr;
	if (Camera == nullptr)
	{
		return;
	}
	USceneComponent* Parent = Camera->GetAttachParent();
	Rig = (Parent != nullptr && Parent != Character->GetRootComponent()) ? Parent : static_cast<USceneComponent*>(Camera.Get());
	RigBaseLocation = Rig->GetRelativeLocation();

	const UCapsuleComponent* Capsule = Character->GetCapsuleComponent();
	const double Soles = Character->GetActorLocation().Z - (Capsule != nullptr ? Capsule->GetScaledCapsuleHalfHeight() : 0.0);
	StandingEyeHeight = static_cast<float>(Camera->GetComponentLocation().Z - Soles);
}

void UTDHeadMotionComponent::AddViewModifier()
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	APlayerController* Player = Pawn != nullptr ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	if (Player == nullptr || Player->PlayerCameraManager == nullptr)
	{
		return;   // not possessed yet: try again next frame
	}
	if (Player->PlayerCameraManager->FindCameraModifierByClass(UTDHeadMotionModifier::StaticClass()) == nullptr)
	{
		Player->PlayerCameraManager->AddNewCameraModifier(UTDHeadMotionModifier::StaticClass());
	}
	bViewModifierAdded = true;
}

void UTDHeadMotionComponent::LeanBack(float DeltaTime, bool bHanging)
{
	float Want = bHanging ? RopeLeanBackCm : 0.f;
	if (Want > 0.f)
	{
		// not into a wall behind the head
		const USceneComponent* Parent = Rig->GetAttachParent();
		const FVector From = Parent != nullptr ? Parent->GetComponentTransform().TransformPosition(RigBaseLocation) : Rig->GetComponentLocation();
		const FVector Back = -GetOwner()->GetActorForwardVector().GetSafeNormal2D();
		FCollisionQueryParams Params(SCENE_QUERY_STAT(TDLeanBack), false, GetOwner());
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByChannel(Hit, From, From + Back * (Want + 12.f), ECC_Visibility, Params))
		{
			Want = FMath::Max(0.f, FMath::Min(Want, static_cast<float>(Hit.Distance) - 12.f));
		}
	}
	LeanBackCm = FMath::FInterpTo(LeanBackCm, Want, DeltaTime, 3.f);
}

void UTDHeadMotionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	ACharacter* Character = Cast<ACharacter>(GetOwner());
	if (Character == nullptr)
	{
		return;
	}
	if (Rig == nullptr)
	{
		FindRig();   // the first frame: the Blueprint's camera and arms are set up by now
		if (Rig == nullptr)
		{
			return;
		}
	}
	if (!bViewModifierAdded)
	{
		AddViewModifier();
	}

	const UCharacterMovementComponent* Move = Character->GetCharacterMovement();
	const ATDCharacter* Body = Cast<ATDCharacter>(Character);
	const bool bOnGround = Move != nullptr && Move->IsMovingOnGround() && !(Body != nullptr && Body->IsMantling());
	const TD::Body::Gait::Mode GaitMode = Character->bIsCrouched ? TD::Body::Gait::Mode::Crouch
		: (Body != nullptr && Body->IsJogging() ? TD::Body::Gait::Mode::Jog : TD::Body::Gait::Mode::Walk);
	const double Speed = Character->GetVelocity().Size2D() / 100.0;

	// Crouched, the eyes settle at CrouchedEyeHeight, never closer than 12 cm to the top of the crouched capsule.
	double Drop = 0.0;
	if (Character->bIsCrouched && Move != nullptr)
	{
		const double Eye = FMath::Min(static_cast<double>(CrouchedEyeHeight), 2.0 * Move->GetCrouchedHalfHeight() - 12.0);
		Drop = FMath::Min(0.0, Eye - StandingEyeHeight);
	}
	Motion.SetCrouchDrop(Drop);

	const int32 Strikes = Motion.Step(DeltaTime, Speed, GaitMode, bOnGround);
	for (int32 I = 0; I < Strikes; ++I)
	{
		OnFootDown.Broadcast(Motion.LastFootLeft(), static_cast<float>(Speed));
	}

	const double Scale = GetMotionScale();
	const double Up = Motion.CrouchUp() + Scale * (Motion.GaitUp() + Motion.LandUp() + TremorEyes.Y);
	const double Side = Scale * (Motion.Right() + TremorEyes.X);
	ViewRoll = static_cast<float>(Scale * (Motion.Roll() + TremorView.Roll));
	ViewPitch = static_cast<float>(Scale * (Motion.Pitch() + TremorView.Pitch));
	ViewYaw = static_cast<float>(Scale * TremorView.Yaw);

	// The offset is in the world (straight up, and the body's right); the rig's location is in its parent's frame.
	LeanBack(DeltaTime, !bOnGround && Body != nullptr && Body->Rope != nullptr && Body->Rope->IsClippedIn() && Body->Rope->GetTensionNewtons() > 150.f);
	LeanOut = FMath::VInterpTo(LeanOut, LeanOutTo, DeltaTime, 3.2f);
	const FVector Offset = FVector::UpVector * Up + Character->GetActorRightVector() * Side - Character->GetActorForwardVector().GetSafeNormal2D() * LeanBackCm + LeanOut;
	const USceneComponent* Parent = Rig->GetAttachParent();
	const FVector Local = Parent != nullptr ? Parent->GetSocketTransform(Rig->GetAttachSocketName()).InverseTransformVector(Offset) : Offset;
	Rig->SetRelativeLocation(RigBaseLocation + Local);
}
