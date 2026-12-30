// THE DROP - see TDNerveComponent.h.
#include "Body/TDNerveComponent.h"

#include "Body/TDBreathMist.h"
#include "Body/TDColdComponent.h"
#include "Body/TDTiredComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Cast/TDFearSubsystem.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
// The shaking of frightened hands: 6 to 10 shakes a second, never quite regular, and it comes in waves. -1 to 1.
float Shiver(float T, float Phase)
{
	const float W = 2.f * PI * T;
	const float Quick = FMath::Sin(6.3f * W + Phase) + 0.8f * FMath::Sin(7.9f * W + 2.1f * Phase) + 0.6f * FMath::Sin(9.7f * W + 3.7f * Phase);
	return Quick / 2.4f * (0.62f + 0.38f * FMath::Sin(0.43f * W + 0.6f * Phase));
}

constexpr float JoltUp = 0.06f;      // s until the jerk is at its peak
constexpr float JoltDown = 0.17f;    // s in which it falls to a third
constexpr float GuardHeld = 0.55f;   // s the hand stays up after a fright
constexpr float GuardFrom = 0.74f;   // the level from which it stays up by itself
}

UTDNerveComponent::UTDNerveComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

void UTDNerveComponent::BeginPlay()
{
	Super::BeginPlay();
	const APawn* Pawn = Cast<APawn>(GetOwner());
	Chill = Pawn != nullptr ? Pawn->FindComponentByClass<UTDColdComponent>() : nullptr;
	Tired = Pawn != nullptr ? Pawn->FindComponentByClass<UTDTiredComponent>() : nullptr;
	if (Pawn != nullptr && Pawn->IsLocallyControlled() && Mist == nullptr)
	{
		Mist = NewObject<UTDBreathMist>(GetOwner(), NAME_None, RF_Transient);
		Mist->RegisterComponent();
		Mist->Start([Self = TWeakObjectPtr<UTDNerveComponent>(this)](FVector& At, FVector& Forward, float& Scared)
		{
			const APawn* Who = Self.IsValid() ? Cast<APawn>(Self->GetOwner()) : nullptr;
			const APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
			if (PC == nullptr || PC->PlayerCameraManager == nullptr || PC->GetViewTarget() != Who || Self->bSleepEyesClosed || Self->bMouthpiece)
			{
				return false;                              // somebody else's eyes: a cutscene, or asleep
			}
			const FRotator Look = PC->PlayerCameraManager->GetCameraRotation();
			const FVector Up = FRotationMatrix(Look).GetUnitAxis(EAxis::Z);
			Forward = (Look.Vector() - 0.20 * Up).GetSafeNormal();
			At = PC->PlayerCameraManager->GetCameraLocation() + 9.0 * Look.Vector() - 8.5 * Up;
			Scared = FMath::Max(Self->GetLevel(), Self->Tired != nullptr ? Self->Tired->GetBreathing() : 0.f);      // or out of breath
			return true;
		}, true);
	}
	USoundBase* Sound = Pawn != nullptr && Pawn->IsLocallyControlled() ? BreathSound.LoadSynchronous() : nullptr;
	if (Sound != nullptr)
	{
		Breath = UGameplayStatics::CreateSound2D(this, Sound, 1.f, 1.f, 0.f, nullptr, false, false);
	}
	if (const UTDFearSubsystem* World = GetWorld() != nullptr ? GetWorld()->GetSubsystem<UTDFearSubsystem>() : nullptr)
	{
		SeenStartles = World->GetStartles();
	}
}

void UTDNerveComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	UTDFearSubsystem* World = GetWorld() != nullptr ? GetWorld()->GetSubsystem<UTDFearSubsystem>() : nullptr;
	const APawn* Pawn = Cast<APawn>(GetOwner());
	if (World == nullptr || Pawn == nullptr)
	{
		return;
	}
	FVector Threat = FVector::ZeroVector;
	if (World->GetHeld() >= 0.f)
	{
		Fear.Hold(World->GetHeld());
	}
	else
	{
		Fear.Tick(DeltaTime, World->FearAt(Pawn->GetPawnViewLocation(), Pawn, Threat));
	}
	if (World->GetStartles() != SeenStartles)
	{
		SeenStartles = World->GetStartles();
		Fear.Startle(1.0);
	}
	const double Start = Fear.TakeStartle();
	if (Start > 0.0)
	{
		JoltAge = 0.f;
		JoltSize = static_cast<float>(FMath::Clamp(Start, 0.35, 1.0));
	}
	JoltAge = FMath::Min(JoltAge + DeltaTime, 10.f);
	const float Rise = FMath::Clamp(JoltAge / JoltUp, 0.f, 1.f);
	Jolt = JoltSize * Rise * Rise * (3.f - 2.f * Rise) * FMath::Exp(-FMath::Max(0.f, JoltAge - JoltUp) / JoltDown);

	const float Up = JoltAge < GuardHeld ? FMath::Min(1.f, 1.25f * JoltSize) : 0.75f * FMath::Clamp((GetLevel() - GuardFrom) / (1.f - GuardFrom) * 2.f, 0.f, 1.f);
	Guard = FMath::Lerp(Guard, Up, 1.f - FMath::Exp(-(Up > Guard ? 20.f : 2.6f) * DeltaTime));

	// a little fear hardly shows in the hands, a lot of it cannot be hidden
	Clock = FMath::Fmod(Clock + DeltaTime, 1000.f);
	const float Level = GetLevel();
	const float Size = 1.6f * (Level * FMath::Sqrt(Level) + 0.6f * Jolt);
	const float Cold = Chill != nullptr ? 1.9f * Chill->GetShake() : 0.f;     // slower than fear, and more of it in the wrists
	for (int32 I = 0; I < 2; ++I)
	{
		const float P = 1.7f + 11.3f * I;
		const float Slow = 0.72f * Clock;
		Shake[I] = Size * FVector(0.06f * Shiver(Clock, P), 0.13f * Shiver(Clock, P + 2.3f), 0.15f * Shiver(Clock, P + 4.1f))
			+ Cold * FVector(0.05f * Shiver(Slow, P + 1.1f), 0.12f * Shiver(Slow, P + 3.2f), 0.16f * Shiver(Slow, P + 5.3f));
		ShakeTurn[I] = FRotator(1.05f * Shiver(Clock, P + 5.9f), 0.85f * Shiver(Clock, P + 7.7f), 1.20f * Shiver(Clock, P + 9.2f)) * Size
			+ FRotator(1.30f * Shiver(Slow, P + 6.4f), 0.90f * Shiver(Slow, P + 8.3f), 1.50f * Shiver(Slow, P + 0.6f)) * Cold;
	}

	if (Breath != nullptr)
	{
		if (SleepBreath > 0.001f)
		{
			// Falling asleep: his breathing slows down and softens into deep rest.
			const float Wave = FMath::Sin(SleepBreath * PI);
			const float Vol = FMath::Max(BreathVolume * 0.42f * Wave, 0.002f);
			if (!Breath->IsPlaying())
			{
				Breath->Play();
			}
			Breath->SetVolumeMultiplier(Vol);
			Breath->SetPitchMultiplier(FMath::Lerp(0.92f, 0.72f, FMath::Clamp(SleepBreath, 0.f, 1.f)));
		}
		else
		{
			const float Hard = FMath::Max(Level, Tired != nullptr ? 0.85f * Tired->GetBreathing() : 0.f);             // hard work is heard as fear is
			const float Loud = bMouthpiece ? 0.f : FMath::Clamp((Hard - BreathFrom.X) / FMath::Max(BreathFrom.Y - BreathFrom.X, 0.01), 0.0, 1.0);
			if (Loud > 0.f && !Breath->IsPlaying())
			{
				Breath->Play();
			}
			if (Breath->IsPlaying())
			{
				Breath->SetVolumeMultiplier(FMath::Max(BreathVolume * Loud, 0.001f));
				Breath->SetPitchMultiplier(0.90f + 0.18f * Loud);
				if (Loud <= 0.f)
				{
					Breath->FadeOut(0.8f, 0.f);
				}
			}
		}
	}
}

void UTDNerveComponent::SetSleepBreath(float SleepProgress01, bool bEyesClosed)
{
	SleepBreath = FMath::Clamp(SleepProgress01, 0.f, 1.f);
	bSleepEyesClosed = bEyesClosed;
	if (SleepBreath <= 0.001f && Breath != nullptr && Breath->IsPlaying() && GetLevel() < BreathFrom.X
		&& (Tired == nullptr || 0.85f * Tired->GetBreathing() < BreathFrom.X))
	{
		Breath->FadeOut(0.6f, 0.f);
	}
}

void UTDNerveComponent::CalmAfterSleep()
{
	Fear = TD::Cast::Fear{};
	Jolt = 0.f;
	JoltAge = 10.f;
	JoltSize = 0.f;
	Guard = 0.f;
}
