// THE DROP - the catch. See TDJumpscareComponent.h.
#include "Creature/TDJumpscareComponent.h"

#include "Creature/TDJumpscareModifier.h"
#include "UI/TDGameInstance.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"

UTDJumpscareComponent::UTDJumpscareComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

APlayerController* UTDJumpscareComponent::GetPlayer() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	return Pawn != nullptr ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
}

void UTDJumpscareComponent::Play(float Delay, bool bHoldForReview)
{
	if (State != EState::Idle)
	{
		Finish();
	}
	Camera = GetOwner() != nullptr ? GetOwner()->FindComponentByClass<UCameraComponent>() : nullptr;
	UStaticMesh* Mesh = Cast<UStaticMesh>(HeadMesh.TryLoad());
	if (Camera == nullptr || Mesh == nullptr)
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD jumpscare] can't play: %s"), Camera == nullptr ? TEXT("no camera") : TEXT("no head mesh"));
		return;
	}
	Head = NewObject<UStaticMeshComponent>(GetOwner(), TEXT("TD_JumpscareHead"));
	Head->SetStaticMesh(Mesh);
	Head->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Head->SetCastShadow(false);
	Head->SetVisibility(false);
	Head->RegisterComponent();
	Head->AttachToComponent(Camera, FAttachmentTransformRules::KeepRelativeTransform);
	Materials.Reset();
	for (int32 i = 0; i < Head->GetNumMaterials(); ++i)
	{
		Materials.Add(Head->CreateAndSetMaterialInstanceDynamic(i));
	}
	bReview = bHoldForReview;
	WaitTime = FMath::Max(0.f, Delay);
	State = EState::Waiting;
	StateTime = 0.f;
	SetComponentTickEnabled(true);
	if (APlayerController* Player = GetPlayer())
	{
		if (Player->PlayerCameraManager != nullptr &&
			Player->PlayerCameraManager->FindCameraModifierByClass(UTDJumpscareModifier::StaticClass()) == nullptr)
		{
			Player->PlayerCameraManager->AddNewCameraModifier(UTDJumpscareModifier::StaticClass());
		}
	}
	if (UTDGameInstance* Game = Cast<UTDGameInstance>(UGameplayStatics::GetGameInstance(this)))
	{
		Game->MarkGlimMet();   // being caught counts as meeting one: the loading screen may show glimpses from now on
	}
	UE_LOG(LogTemp, Display, TEXT("[TD jumpscare] armed: %.1f s%s"), WaitTime, bReview ? TEXT(", review hold") : TEXT(""));
}

void UTDJumpscareComponent::BeginRush()
{
	State = EState::Rushing;
	StateTime = 0.f;
	Head->SetVisibility(true);
	PlaceHead(StartDistance, 0.f, 0.f);
	if (APlayerController* Player = GetPlayer())
	{
		Player->SetIgnoreMoveInput(true);
		Player->SetIgnoreLookInput(true);
	}
	if (USoundBase* Sound = Cast<USoundBase>(Shriek.TryLoad()))
	{
		UGameplayStatics::PlaySound2D(this, Sound, 1.f);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD jumpscare] rush"));
}

void UTDJumpscareComponent::PlaceHead(float Distance, float Jitter, float Wobble)
{
	const double T = ShakeTime;
	const FVector Offset(
		FMath::Sin(T * 61.0) * Jitter * 0.5,
		FMath::Sin(T * 47.0 + 1.3) * Jitter + FMath::Sin(T * 113.0) * Jitter * 0.4,
		FMath::Sin(T * 53.0 + 2.1) * Jitter - HeadDrop);
	Head->SetRelativeLocation(FVector(Distance, 0.0, 0.0) + Offset);
	const FRotator Shiver(FMath::Sin(T * 29.0) * Wobble, FMath::Sin(T * 37.0 + 0.8) * Wobble, FMath::Sin(T * 23.0 + 1.9) * Wobble * 1.5);
	Head->SetRelativeRotation((FQuat(Shiver) * FQuat(HeadRotation)).Rotator());
}

void UTDJumpscareComponent::SetGlow(float Eyes, float Organs)
{
	for (UMaterialInstanceDynamic* Material : Materials)
	{
		if (Material != nullptr)
		{
			Material->SetScalarParameterValue(TEXT("EyeGlow"), Eyes);
			Material->SetScalarParameterValue(TEXT("PhotoGlow"), Organs);
		}
	}
}

void UTDJumpscareComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	StateTime += DeltaTime;
	ShakeTime += DeltaTime;
	switch (State)
	{
	case EState::Waiting:
		if (StateTime >= WaitTime)
		{
			BeginRush();
		}
		break;
	case EState::Rushing:
	{
		const float A = FMath::Clamp(StateTime / RushTime, 0.f, 1.f);
		const float E = A * A * (1.5f - 0.5f * A);                 // accelerating, a touch of brake at the end
		PlaceHead(FMath::Lerp(StartDistance, EndDistance, E), 1.5f * A, 3.f * A);
		Shake = A * A;
		SetGlow(FMath::Lerp(4.f, 30.f, A), (FMath::Fmod(StateTime * 18.f, 1.f) < 0.5f) ? 22.f : 3.f);
		if (A >= 1.f)
		{
			State = EState::Holding;
			StateTime = 0.f;
		}
		break;
	}
	case EState::Holding:
	{
		const float Hold = bReview ? 8.f : HoldTime;
		const float Calm = bReview ? 0.15f : 1.f;
		PlaceHead(EndDistance + 3.f * FMath::Sin(StateTime * 9.f), 2.2f * Calm, 5.f * Calm);
		Shake = bReview ? 0.f : FMath::Lerp(1.f, 0.55f, FMath::Clamp(StateTime / FMath::Max(Hold, 0.01f), 0.f, 1.f));
		SetGlow(30.f, (FMath::Fmod(StateTime * 14.f, 1.f) < 0.5f) ? 22.f : 2.f);
		if (StateTime >= Hold)
		{
			if (bReview)
			{
				Finish();
				break;
			}
			State = EState::Black;
			StateTime = 0.f;
			if (APlayerController* Player = GetPlayer())
			{
				if (Player->PlayerCameraManager != nullptr)
				{
					Player->PlayerCameraManager->StartCameraFade(0.f, 1.f, FadeTime, FLinearColor::Black, false, true);
				}
			}
		}
		break;
	}
	case EState::Black:
		Shake = FMath::Max(0.f, Shake - DeltaTime * 4.f);
		if (StateTime > FadeTime && Head != nullptr && Head->IsVisible())
		{
			Head->SetVisibility(false);
		}
		if (StateTime >= FadeTime + BlackTime)
		{
			if (bRestartLevelAfter)
			{
				UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this)));
				return;
			}
			if (bWakeAtCampAfter)
			{
				bWakeAtCampAfter = false;
				UTDGameInstance* GI = GetWorld()->GetGameInstance<UTDGameInstance>();
				APlayerController* Caught = GetPlayer();
				if (GI != nullptr && Caught != nullptr)
				{
					GI->WakeAtCamp(Caught->GetPawn());
				}
			}
			if (APlayerController* Player = GetPlayer())
			{
				if (Player->PlayerCameraManager != nullptr)
				{
					Player->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.9f, FLinearColor::Black, false, false);
				}
			}
			Finish();
		}
		break;
	default:
		break;
	}
}

void UTDJumpscareComponent::Finish()
{
	if (Head != nullptr)
	{
		Head->DestroyComponent();
		Head = nullptr;
	}
	Materials.Reset();
	if (APlayerController* Player = GetPlayer())
	{
		Player->ResetIgnoreMoveInput();
		Player->ResetIgnoreLookInput();
	}
	Shake = 0.f;
	State = EState::Idle;
	SetComponentTickEnabled(false);
	OnFinished.Broadcast();
	UE_LOG(LogTemp, Display, TEXT("[TD jumpscare] finished"));
}
