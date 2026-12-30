// THE DROP - injury component. See TDInjuryComponent.h and TDInjury.h.
#include "Body/TDInjuryComponent.h"

#include "Interaction/TDInteractionComponent.h"
#include "Rope/TDRopeComponent.h"
#include "TDCharacter.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"

static_assert(static_cast<uint8>(ETDInjurySeverity::Fatal) == static_cast<uint8>(TD::Body::Severity::Fatal), "ETDInjurySeverity must match TD::Body::Severity");
static_assert(static_cast<uint8>(ETDInjuryCause::GlassCut) == static_cast<uint8>(TD::Body::Cause::GlassCut), "ETDInjuryCause must match TD::Body::Cause");
static_assert(static_cast<uint8>(ETDInjuryCause::Glim) == static_cast<uint8>(TD::Body::Cause::Glim), "ETDInjuryCause must match TD::Body::Cause");
static_assert(static_cast<uint8>(ETDInjuryCause::Shock) == static_cast<uint8>(TD::Body::Cause::Shock), "ETDInjuryCause must match TD::Body::Cause");
static_assert(static_cast<uint8>(ETDInjuryCause::Rock) == static_cast<uint8>(TD::Body::Cause::Rock), "ETDInjuryCause must match TD::Body::Cause");

UTDInjuryComponent::UTDInjuryComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
}

void UTDInjuryComponent::BeginPlay()
{
	Super::BeginPlay();
	if (ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		Character->LandedDelegate.AddDynamic(this, &UTDInjuryComponent::HandleLanded);
	}
	if (UTDRopeComponent* Rope = GetOwner() != nullptr ? GetOwner()->FindComponentByClass<UTDRopeComponent>() : nullptr)
	{
		Rope->OnRopeCaught.AddDynamic(this, &UTDInjuryComponent::HandleRopeCaught);
		Rope->OnBodyImpact.AddDynamic(this, &UTDInjuryComponent::HandleRopeImpact);
	}
}

bool UTDInjuryComponent::IsWinded() const
{
	const UWorld* World = GetWorld();
	return World != nullptr && World->GetTimeSeconds() < WindedUntil;
}

void UTDInjuryComponent::HandleLanded(const FHitResult& Hit)
{
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	if (Character == nullptr)
	{
		return;
	}
	// Feet first: the vertical speed at touchdown (the character still has its falling velocity here).
	const float Speed = FMath::Max(0.f, -Character->GetVelocity().Z) / 100.f;
	Took(Condition.Land(Speed, DefaultSurfaceHardness), TD::Body::Cause::Landing, Speed, TEXT("m/s"));
}

void UTDInjuryComponent::HandleRopeCaught(float PeakForceNewtons, float /*FallFactor*/)
{
	Took(Condition.Catch(PeakForceNewtons), TD::Body::Cause::RopeCatch, PeakForceNewtons / 1000.f, TEXT("kN"));
}

void UTDInjuryComponent::HandleRopeImpact(float SpeedMetersPerSecond, FVector /*Normal*/)
{
	Took(Condition.SwingInto(SpeedMetersPerSecond), TD::Body::Cause::SwingIntoRock, SpeedMetersPerSecond, TEXT("m/s"));
}

void UTDInjuryComponent::CutByGlass(float SpeedIntoGlassMps)
{
	// Going through both sashes of a window (or both leaves of a door) at once is one set of cuts, not two.
	const UWorld* World = GetWorld();
	const float Now = World != nullptr ? World->GetTimeSeconds() : 0.f;
	if (Now - LastGlassCut < 0.5f)
	{
		return;
	}
	LastGlassCut = Now;
	Took(Condition.CutBy(SpeedIntoGlassMps), TD::Body::Cause::GlassCut, SpeedIntoGlassMps, TEXT("m/s"));
}

void UTDInjuryComponent::TakenByGlim(float ChargeSpeedMps)
{
	Took(Condition.Add(TD::Body::Severity::Serious, TD::Body::Cause::Glim), TD::Body::Cause::Glim, ChargeSpeedMps, TEXT("m/s"));
}

void UTDInjuryComponent::Shocked(float Measure)
{
	Took(Condition.Add(TD::Body::Severity::Minor, TD::Body::Cause::Shock), TD::Body::Cause::Shock, Measure, TEXT("V"));
}

void UTDInjuryComponent::HitByRock(float SpeedMps)
{
	Took(Condition.Add(TD::Body::Severity::Minor, TD::Body::Cause::Rock), TD::Body::Cause::Rock, SpeedMps, TEXT("m/s"));
}

void UTDInjuryComponent::Took(TD::Body::Severity Severity, TD::Body::Cause Cause, float Measure, const TCHAR* Unit)
{
	if (Severity == TD::Body::Severity::None)
	{
		return;
	}
	UWorld* World = GetWorld();
	const float Now = World != nullptr ? World->GetTimeSeconds() : 0.f;
	const TD::Body::Effects Effects = Condition.GetEffects();
	WindedUntil = FMath::Max(WindedUntil, Now + static_cast<float>(Effects.WindedSeconds));
	LastHit = FString::Printf(TEXT("%s: %s (%.1f %s)"), *FString(TD::Body::SeverityLabel(Severity)).ToUpper(),
		*FString(TD::Body::CauseLabel(Cause)), Measure, Unit);
	LastHitTime = Now;
	UE_LOG(LogTemp, Display, TEXT("[TD body] %s | worst %s, %d lasting"), *LastHit, *FString(TD::Body::SeverityLabel(Condition.GetWorst())),
		Condition.GetInjuryCount());
	OnInjured.Broadcast(static_cast<ETDInjurySeverity>(Severity), static_cast<ETDInjuryCause>(Cause), Measure);

	if (Effects.bDead && DiedAt < 0.f)
	{
		DiedAt = Now;
		if (APawn* Pawn = Cast<APawn>(GetOwner()))
		{
			if (APlayerController* PC = Cast<APlayerController>(Pawn->GetController()))
			{
				Pawn->DisableInput(PC);
				if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.1f, FLinearColor::Black, true, true); }
			}
		}
		if (UTDRopeComponent* Rope = GetOwner()->FindComponentByClass<UTDRopeComponent>())
		{
			Rope->SetFeed(0.f);   // a body on the rope stays where the descender holds it
		}
	}
}

void UTDInjuryComponent::MindsTheGround(float DeltaTime, ACharacter* He)
{
	const UCharacterMovementComponent* Move = He->GetCharacterMovement();
	const UWorld* World = GetWorld();
	const FVector At = He->GetActorLocation();
	const FCollisionQueryParams Not(SCENE_QUERY_STAT(TDFirmGround), false, He);
	// Beyond a ledge in the dark a level may have nothing at all. Nobody lands there, so nobody would be hurt: he would fall for ever.
	FallsFor = Move->MovementMode == MOVE_Falling && He->GetVelocity().Z < -1200.0 ? FallsFor + DeltaTime : 0.f;
	if (FallsFor > 0.3f && !World->LineTraceTestByChannel(At, At - FVector(0.0, 0.0, 40000.0), ECC_Pawn, Not))
	{
		FallsFor = 0.f;
		Took(Condition.Land(60.0, 1.0), TD::Body::Cause::Landing, static_cast<float>(-He->GetVelocity().Z / 100.0), TEXT("m/s, and no ground under him"));
		if (DiedAt >= 0.f) { DiedAt -= 0.5f * RestartDelaySeconds; }
		return;
	}
	if ((LooksIn -= DeltaTime) > 0.f) { return; }
	LooksIn = 0.25f;
	const UPrimitiveComponent* On = Cast<UPrimitiveComponent>(He->GetMovementBaseObject());
	const UTDRopeComponent* Rope = He->FindComponentByClass<UTDRopeComponent>();
	if (Move->MovementMode != MOVE_Walking || On == nullptr || On->IsSimulatingPhysics() || (Rope != nullptr && Rope->IsClippedIn())) { return; }
	const FVector Feet = At - FVector(0.0, 0.0, He->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	for (int32 I = 0; I < 8; ++I)
	{
		const FVector Knee = Feet + FVector(0.0, 0.0, 55.0), Out = Knee + FRotator(0.0, 45.0 * I, 0.0).Vector() * 65.0;
		if (!World->LineTraceTestByChannel(Knee, Out, ECC_Pawn, Not) && !World->LineTraceTestByChannel(Out, Out - FVector(0.0, 0.0, 150.0), ECC_Pawn, Not)) { return; }
	}
	SafePlace = At;
	SafeYaw = He->GetControlRotation().Yaw;
	bSafePlace = true;
}

bool UTDInjuryComponent::ComesToGround(ACharacter* He)
{
	if (!bSafePlace) { return false; }
	if (UTDRopeComponent* Rope = He->FindComponentByClass<UTDRopeComponent>()) { if (Rope->IsClippedIn()) { Rope->ClipOut(); } }
	He->GetCharacterMovement()->StopMovementImmediately();
	He->TeleportTo(SafePlace + FVector(0.0, 0.0, 4.0), FRotator(0.0, SafeYaw, 0.0), false, true);
	He->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	if (APlayerController* PC = Cast<APlayerController>(He->GetController()))
	{
		PC->SetControlRotation(FRotator(-6.0, SafeYaw, 0.0));
	}
	if (UTDInteractionComponent* Hud = He->FindComponentByClass<UTDInteractionComponent>()) { Hud->ShowToast(NSLOCTEXT("TDBody", "FirmGround", "Back where you last had firm ground under you"), 5.f); }
	UE_LOG(LogTemp, Display, TEXT("[TD body] came to at %s, his last firm ground"), *SafePlace.ToCompactString());
	return true;
}

TD::Body::Treatment UTDInjuryComponent::Treat()
{
	const TD::Body::Treatment T = Condition.Treat();
	if (T.bDone)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD body] treated the %s: %s -> %s | worst %s, %d lasting"),
			*FString(TD::Body::InjuryLabel(T.Was, T.From)), *FString(TD::Body::SeverityLabel(T.Was)),
			*FString(TD::Body::SeverityLabel(T.Now)), *FString(TD::Body::SeverityLabel(Condition.GetWorst())),
			Condition.GetInjuryCount());
	}
	return T;
}

void UTDInjuryComponent::Heal()
{
	Condition.Reset();
	WindedUntil = -1.f;
	DiedAt = -1.f;
}

void UTDInjuryComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	UWorld* World = GetWorld();
	if (World == nullptr)
	{
		return;
	}
	const float Now = World->GetTimeSeconds();
	ACharacter* He = Cast<ACharacter>(GetOwner());
	if (He != nullptr && DiedAt < 0.f && !Condition.IsDead() && He->IsPlayerControlled()) { MindsTheGround(DeltaTime, He); }

	if (DiedAt >= 0.f && Now - DiedAt > RestartDelaySeconds)
	{
		DiedAt = -1.f;
		APlayerController* PC = World->GetFirstPlayerController();
		if ((ComeTo && ComeTo()) || (He != nullptr && ComesToGround(He)))
		{
			Heal();
			// Took() let the picture and the sound go and held them: they come back whoever it was that brought him here
			if (PC != nullptr && PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.8f, FLinearColor::Black, true, false); }
			if (ATDCharacter* Eli = Cast<ATDCharacter>(He)) { Eli->LetsGoOfKeys(); }
			if (APawn* Pawn = Cast<APawn>(GetOwner()))
			{
				Pawn->EnableInput(PC);
			}
			UE_LOG(LogTemp, Display, TEXT("[TD body] came to: the mission goes on"));
		}
		else if (PC != nullptr)
		{
			PC->ConsoleCommand(TEXT("RestartLevel"));
		}
		return;
	}

	if (bShowReadout && GEngine != nullptr)
	{
		const uint64 Key = static_cast<uint64>(GetUniqueID()) * 4 + 7;
		if (Condition.IsDead())
		{
			GEngine->AddOnScreenDebugMessage(Key, 0.f, FColor::Red, FString::Printf(TEXT("DEAD  %s    restarting in %.0f s"),
				*LastHit, FMath::Max(0.f, RestartDelaySeconds - (Now - DiedAt))));
			return;
		}
		if (Condition.GetWorst() != TD::Body::Severity::None || IsWinded())
		{
			const TD::Body::Effects E = Condition.GetEffects();
			FString Line = FString::Printf(TEXT("BODY  %s, %d lasting    walk %.0f%%  climb %.0f%%  rigging %.0f%% slower"),
				*FString(TD::Body::SeverityLabel(Condition.GetWorst())), Condition.GetInjuryCount(),
				E.MoveSpeed * 100.0, E.ClimbRate * 100.0, (E.RigTime - 1.0) * 100.0);
			if (IsWinded())
			{
				Line += FString::Printf(TEXT("    winded %.1f s"), WindedUntil - Now);
			}
			GEngine->AddOnScreenDebugMessage(Key, 0.f, FColor::Orange, Line);
		}
		if (Now - LastHitTime < 5.f)
		{
			GEngine->AddOnScreenDebugMessage(Key + 1, 0.f, FColor::Red, LastHit);
		}
	}
}
