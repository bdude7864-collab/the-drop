// THE DROP - bus 41 on its shelf of rubble. See TDBusShift.h.
#include "World/TDBusShift.h"

#include "Body/TDHeadMotionComponent.h"
#include "Cast/TDFearSubsystem.h"
#include "Components/AudioComponent.h"
#include "Components/LightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "World/TDDustComponent.h"

namespace
{
	const FName BusTag(TEXT("TD_Bus41"));
	const FName BusLightTag(TEXT("TD_BusLight"));
	const FName BusSignTag(TEXT("TD_StoppingSign"));
	const FName BusHangsTag(TEXT("TD_HangsFree"));
	const FName BusSignSlot(TEXT("M_Fire_LensStop"));

	constexpr float BusSinkPerCm = 0.030f;       // degrees the nose goes down with each cm of slide
	constexpr float BusHoldSeconds = 0.4f;
	constexpr float BusSlideSeconds = 4.2f;      // from the slab's giving to the moment it hangs over the lip
	constexpr float BusGravity = 981.f;

	FAutoConsoleCommandWithWorldAndArgs BusCommand(TEXT("TD_Bus"), TEXT("TD_Bus shift [strength] | bell | go | back | weight <0-1>: bus 41 on its shelf."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDBusShift> It(World); World != nullptr && It; ++It)
			{
				const FString What = Args.Num() > 0 ? Args[0].ToLower() : FString();
				const float Number = Args.Num() > 1 ? FCString::Atof(*Args[1]) : -1.f;
				if (What == TEXT("shift")) { It->Shift(Number >= 0.f ? Number : 0.5f); }
				else if (What == TEXT("bell")) { It->Bell(); }
				else if (What == TEXT("go")) { It->Go(); }
				else if (What == TEXT("back")) { It->Restore(); }
				else if (What == TEXT("weight")) { It->SetWeightBack(Number); }
				UE_LOG(LogTemp, Display, TEXT("[TD bus] slid %.1f cm, %s"), It->GetSlide(), It->IsGone() ? TEXT("gone") : It->IsGoing() ? TEXT("going") : TEXT("on its shelf"));
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD bus] no bus in this level"));
		}));
}

ATDBusShift::ATDBusShift()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;      // before he walks on it
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Dust = CreateDefaultSubobject<UTDDustComponent>(TEXT("Dust"));
}

void ATDBusShift::BeginPlay()
{
	Super::BeginPlay();
	Start = Now = FTransform(GetActorRotation(), GetActorLocation());
	Slope = SlideDir.GetSafeNormal(UE_SMALL_NUMBER, GetActorForwardVector());
	SideAxis = FVector(GetActorRightVector().X, GetActorRightVector().Y, 0.0).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	Fade = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& S = Fade->Attenuation;
	S.bAttenuate = true;
	S.bSpatialize = true;
	S.AttenuationShape = EAttenuationShape::Sphere;
	S.AttenuationShapeExtents = FVector(700.0, 0.0, 0.0);
	S.FalloffDistance = 6500.f;
	S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	Gather();
}

void ATDBusShift::Gather()
{
	Parts.Reset();
	Lights.Reset();
	int32 Fixed = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* A = *It;
		if (A == this || !A->ActorHasTag(BusTag) || A->GetRootComponent() == nullptr)
		{
			continue;
		}
		if (A->GetRootComponent()->Mobility != EComponentMobility::Movable)
		{
			A->GetRootComponent()->SetMobility(EComponentMobility::Movable);
			++Fixed;
		}
		FPart& Part = Parts.AddDefaulted_GetRef();
		Part.Actor = A;
		Part.Off = A->GetActorTransform().GetRelativeTransform(Start);
		Part.bHangs = A->ActorHasTag(BusHangsTag);
		if (A->ActorHasTag(BusLightTag))
		{
			TArray<ULightComponent*> Burning;
			A->GetComponents(Burning);
			for (ULightComponent* L : Burning) { Lights.Add({L, L->Intensity}); }
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD bus] %d things go with the bus (%d had to be made movable), %d lights; it slides toward %s"), Parts.Num(), Fixed, Lights.Num(), *Slope.ToCompactString());
}

bool ATDBusShift::IsInside(const FVector& At) const
{
	const FVector P = Now.InverseTransformPositionNoScale(At);
	return P.X > RoomFrom.X && P.X < RoomTo.X && P.Y > RoomFrom.Y && P.Y < RoomTo.Y && P.Z > RoomFrom.Z && P.Z < RoomTo.Z;
}

// The bus as it stands, from how far it has slid and how far its nose has gone down about the place where the tail rests.
void ATDBusShift::MoveAll()
{
	const FQuat Down(SideAxis, FMath::DegreesToRadians(Sink + Tipped));
	const FVector About = Pivot.IsNearlyZero() ? Start.GetLocation() : Pivot;
	const FVector Moved = Slope * Slide;
	if (Phase != EPhase::Falling)
	{
		Now = FTransform(Down * Start.GetRotation(), About + Moved + Down.RotateVector(Start.GetLocation() - About));
	}
	const FQuat Hang(Now.GetRotation().GetAxisY(), FMath::DegreesToRadians(Swing));
	for (const FPart& Part : Parts)
	{
		if (AActor* A = Part.Actor.Get())
		{
			FTransform To = Part.Off * Now;
			if (Part.bHangs) { To.SetRotation(Hang * To.GetRotation()); }
			A->SetActorTransform(To, false, nullptr, ETeleportType::None);
		}
	}
}

void ATDBusShift::Say(const TCHAR* Name, const FVector& At, float Loud, float Pitch)
{
	if (USoundBase* S = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/Bus/%s.%s"), Name, Name), nullptr, LOAD_Quiet | LOAD_NoWarn))
	{
		UGameplayStatics::PlaySoundAtLocation(this, S, At, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fade);
	}
}

void ATDBusShift::Shift(float Strength)
{
	if (Phase != EPhase::Resting && Phase != EPhase::Shifting)
	{
		return;
	}
	const float K = FMath::Clamp(Strength, 0.f, 1.f);
	FromSlide = Slide;
	ToSlide = FMath::Min(MaxSlideCm, Slide + FMath::Lerp(3.f, 14.f, K) * FMath::FRandRange(0.85f, 1.1f));
	FromSink = Sink;
	ToSink = Sink + (ToSlide - FromSlide) * BusSinkPerCm;
	ShiftFor = 0.f;
	ShiftLong = FMath::Lerp(0.8f, 1.6f, K);
	ShiftHard = K;
	Phase = EPhase::Shifting;
	Flicker = FMath::Max(Flicker, ShiftLong + 0.5f);
	SwingSpeed += FMath::Lerp(25.f, 70.f, K) * (FMath::RandBool() ? 1.f : -1.f);
	HoldOn = BusHoldSeconds;
	static const TCHAR* Groans[] = {TEXT("S_TD_Bus_Groan_01"), TEXT("S_TD_Bus_Groan_02"), TEXT("S_TD_Bus_Groan_03")};
	Say(Groans[FMath::RandHelper(3)], Now.TransformPositionNoScale(FVector(-250.0, 0.0, 60.0)), FMath::Lerp(0.55f, 1.f, K), FMath::FRandRange(0.94f, 1.05f));
	const FVector Tail = Pivot.IsNearlyZero() ? Now.GetLocation() : Pivot;
	Dust->Puff(Tail + Slope * 60.0 + FVector(0.0, 0.0, 55.0), FVector(1.7, 1.7, 1.0) * FMath::Lerp(0.7f, 1.2f, K), FMath::Lerp(0.2f, 0.6f, K), 7.f, Slope * 35.0 + FVector(0.0, 0.0, 8.0));
	Say(TEXT("S_TD_Rock_Trickle_02"), Tail, FMath::Lerp(0.4f, 0.9f, K), 0.85f);
	UTDFearSubsystem::ReportScare(this, Now.TransformPositionNoScale(FVector(0.0, 0.0, 150.0)), FMath::Lerp(0.4f, 0.85f, K), 1100.f);
	UE_LOG(LogTemp, Display, TEXT("[TD bus] it gives (%.2f): %.1f cm to %.1f of %.0f"), K, ToSlide - FromSlide, ToSlide, MaxSlideCm);
}

void ATDBusShift::Nudge(AActor* What, const FVector& By, float Seconds)
{
	for (FPart& Part : Parts)
	{
		if (Part.Actor.Get() == What)
		{
			Part.By = By;
			Part.ByFor = FMath::Max(Seconds, 0.02f);
		}
	}
}

void ATDBusShift::SetWeightBack(float Share)
{
	const float Was = WeightBack;
	WeightBack = FMath::Clamp(Share, 0.f, 1.f);
	if (Was >= 0.4f && WeightBack < 0.4f)
	{
		NextSelf = FMath::FRandRange(25.f, 45.f);
	}
}

void ATDBusShift::SetStoppingSign(bool bOn)
{
	UMaterialInterface* Lit = LoadObject<UMaterialInterface>(nullptr, bOn ? TEXT("/Game/TheDrop/Props/FireEngine/Materials/M_Fire_LensBusSign_On.M_Fire_LensBusSign_On")
		: TEXT("/Game/TheDrop/Props/FireEngine/Materials/M_Fire_LensStop.M_Fire_LensStop"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	for (const FPart& Part : Parts)
	{
		AActor* A = Part.Actor.Get();
		UStaticMeshComponent* C = A != nullptr && A->ActorHasTag(BusSignTag) ? A->FindComponentByClass<UStaticMeshComponent>() : nullptr;
		const int32 Slot = C != nullptr ? C->GetMaterialIndex(BusSignSlot) : INDEX_NONE;
		if (Slot != INDEX_NONE && Lit != nullptr) { C->SetMaterial(Slot, Lit); }
		else if (C != nullptr) { UE_LOG(LogTemp, Warning, TEXT("[TD bus] the sign cannot light up: slot %d, material %s"), Slot, *GetNameSafe(Lit)); }
	}
}

void ATDBusShift::Bell()
{
	Say(TEXT("S_TD_Bus_Bell"), Now.TransformPositionNoScale(FVector(430.0, 0.0, 215.0)), 1.f);
	SetStoppingSign(true);
	UE_LOG(LogTemp, Display, TEXT("[TD bus] the bell: Stopping"));
}

void ATDBusShift::Go()
{
	if (Phase == EPhase::Sliding || Phase == EPhase::Falling || Phase == EPhase::Gone)
	{
		return;
	}
	Phase = EPhase::Sliding;
	GoFor = 0.f;
	FromSlide = Slide;
	Tipped = 0.f;
	Turning = 0.f;
	Flicker = 1.6f;
	Say(TEXT("S_TD_Bus_Groan_03"), Pivot.IsNearlyZero() ? Now.GetLocation() : Pivot, 1.f, 0.8f);
	if (USoundBase* Loop = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Bus/S_TD_Haul_Scrape.S_TD_Haul_Scrape"), nullptr, LOAD_Quiet | LOAD_NoWarn))
	{
		Grinding = UGameplayStatics::SpawnSoundAtLocation(this, Loop, Now.GetLocation(), FRotator::ZeroRotator, 1.f, 0.55f, 0.f, Fade);
	}
	DustAt = Slide;
	Dust->Puff((Pivot.IsNearlyZero() ? Now.GetLocation() : Pivot) + FVector(0.0, 0.0, 80.0), FVector(2.8, 2.8, 1.7), 0.9f, 12.f, Slope * 50.0 + FVector(0.0, 0.0, 12.0));
	UTDFearSubsystem::ReportScare(this, Now.GetLocation(), 1.f, 2600.f);
	UE_LOG(LogTemp, Display, TEXT("[TD bus] the slab lets go"));
}

void ATDBusShift::Restore()
{
	Phase = EPhase::Resting;
	Slide = Sink = Tipped = Swing = SwingSpeed = Flicker = HoldOn = 0.f;
	EchoIn = DustIn = -1.f;
	Late = 0;
	for (const FPart& Part : Parts)
	{
		if (AActor* A = Part.Actor.Get())
		{
			A->SetActorHiddenInGame(false);
			A->SetActorEnableCollision(true);
		}
	}
	for (const FBurning& B : Lights) { if (ULightComponent* L = B.Light.Get()) { L->SetVisibility(true); L->SetIntensity(B.Full); } }
	SetStoppingSign(false);
	MoveAll();
}

void ATDBusShift::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ATDCharacter* Who = Cast<ATDCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
	const float Dt = FMath::Min(DeltaSeconds, 0.05f);
	if (Phase == EPhase::Resting && WeightBack < 0.4f)
	{
		NextSelf -= DeltaSeconds;
		if (NextSelf <= 0.f)
		{
			NextSelf = FMath::FRandRange(25.f, 60.f);
			Shift(FMath::FRandRange(0.08f, 0.38f));
		}
	}
	bool bNudged = false;
	for (FPart& Part : Parts)
	{
		if (Part.ByFor > 0.f)
		{
			const float Share = FMath::Min(1.f, Dt / Part.ByFor);
			Part.Off.AddToTranslation(Part.By * Share);
			Part.By *= 1.f - Share;
			Part.ByFor = Share >= 1.f ? 0.f : Part.ByFor - Dt;
			bNudged = true;
		}
	}
	if (bNudged && Phase == EPhase::Resting) { MoveAll(); }
	if (Phase == EPhase::Shifting) { TickShift(Dt, Who); }
	else if (Phase == EPhase::Sliding || Phase == EPhase::Falling) { TickGo(Dt, Who); }
	if (!FMath::IsNearlyZero(Swing, 0.02f) || !FMath::IsNearlyZero(SwingSpeed, 0.05f))
	{
		SwingSpeed += (-38.f * Swing - 0.9f * SwingSpeed) * Dt;
		Swing += SwingSpeed * Dt;
		if (Phase == EPhase::Resting) { MoveAll(); }
	}
	TickLights(DeltaSeconds);
	TickHold(DeltaSeconds, Who);
	if (Phase == EPhase::Gone)
	{
		// what comes up out of the dark afterwards
		if (EchoIn > 0.f && (EchoIn -= DeltaSeconds) <= 0.f)
		{
			const FVector Below = Lip - FVector(0.0, 0.0, FallDepth);
			Say(TEXT("S_TD_Bus_Crash"), Below + FVector(0.0, 0.0, 0.6 * FallDepth), 1.f);      // heard up here, not only down there
			UTDFearSubsystem::ReportScare(this, Lip, 0.9f, 3000.f);
			DustIn = 5.f;
			UE_LOG(LogTemp, Display, TEXT("[TD bus] it has hit the bottom"));
			OnGone.Broadcast();
		}
		if (DustIn > 0.f && (DustIn -= DeltaSeconds) <= 0.f)
		{
			Dust->Puff(Lip + Slope.GetSafeNormal2D() * 350.0 - FVector(0.0, 0.0, 700.0), FVector(9.0, 9.0, 8.0), 0.35f, 26.f, FVector(0.0, 0.0, 70.0));
			if (++Late < 4)
			{
				Say(TEXT("S_TD_Rock_Trickle_03"), Lip + SideAxis * FMath::FRandRange(-400.0, 400.0), 0.7f, FMath::FRandRange(0.8f, 1.05f));
				DustIn = FMath::FRandRange(3.f, 6.f);
			}
		}
	}
}

void ATDBusShift::TickShift(float Dt, ATDCharacter* Who)
{
	ShiftFor += Dt;
	const float U = FMath::Clamp(ShiftFor / ShiftLong, 0.f, 1.f);
	// it starts with a jerk, runs, and stops hard against whatever holds it next
	const float E = U < 0.12f ? 2.2f * U : FMath::Lerp(0.264f, 1.f, FMath::InterpEaseIn(0.f, 1.f, (U - 0.12f) / 0.88f, 1.25f));
	const float Rattle = (1.f - U) * FMath::Lerp(0.15f, 0.5f, ShiftHard) * FMath::Sin(ShiftFor * 71.f) * FMath::Sin(ShiftFor * 23.f + 0.7f);
	Slide = FMath::Lerp(FromSlide, ToSlide, FMath::Clamp(E, 0.f, 1.f)) + Rattle;
	Sink = FMath::Lerp(FromSink, ToSink, FMath::Clamp(E, 0.f, 1.f)) + 0.12f * Rattle;
	if (U >= 1.f)
	{
		Slide = ToSlide;
		Sink = ToSink;
		Phase = EPhase::Resting;
	}
	MoveAll();
	Lean = Who != nullptr && IsInside(Who->GetActorLocation()) ? FMath::Lerp(1.2f, 4.0f, ShiftHard) * FMath::Sin(UE_PI * FMath::Clamp(ShiftFor / (ShiftLong + 0.3f), 0.f, 1.f)) : 0.f;
}

void ATDBusShift::TickHold(float DeltaSeconds, ATDCharacter* Who)
{
	APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
	const bool bIn = Who != nullptr && IsInside(Who->GetActorLocation());
	const bool bMust = HoldOn > 0.f && bIn && Phase != EPhase::Gone;
	HoldOn = FMath::Max(0.f, HoldOn - DeltaSeconds);
	if (PC != nullptr && bMust != bHolding)
	{
		bHolding = bMust;
		PC->SetIgnoreMoveInput(bMust);
		if (bMust) { Who->GetCharacterMovement()->StopMovementImmediately(); }
	}
	if (Who != nullptr && Who->HeadMotion != nullptr && (Lean > 0.02f || ShiftFor > 0.f))
	{
		if (Phase == EPhase::Resting)
		{
			Lean = FMath::FInterpTo(Lean, 0.f, DeltaSeconds, 5.f);
			if (Lean <= 0.03f) { Lean = 0.f; ShiftFor = 0.f; }
		}
		const float T = GetWorld()->GetTimeSeconds();
		const float K = bIn ? Lean : 0.f;
		Who->HeadMotion->SetTremor(FRotator(-0.8f * K, 0.25f * K * FMath::Sin(T * 13.f), 0.9f * K * FMath::Sin(T * 5.f + 0.6f)), FVector2D(0.5f * K * FMath::Sin(T * 17.f), 0.4f * K * FMath::Sin(T * 21.f)));
	}
}

void ATDBusShift::TickLights(float DeltaSeconds)
{
	if (Flicker <= 0.f)
	{
		return;
	}
	Flicker -= DeltaSeconds;
	const float T = GetWorld()->GetTimeSeconds();
	// old tubes on a loose battery lead: they go out for moments, and one after the other come back
	for (int32 I = 0; I < Lights.Num(); ++I)
	{
		if (ULightComponent* L = Lights[I].Light.Get())
		{
			const float N = FMath::PerlinNoise1D(T * 9.f + 13.7f * I) + 0.6f * FMath::PerlinNoise1D(T * 23.f + 5.1f * I);
			const float K = Flicker <= 0.f ? 1.f : N > 0.12f ? 1.f : N > -0.15f ? 0.45f : 0.06f;
			L->SetIntensity(Lights[I].Full * K);
		}
	}
}

// Nobody is dragged along: whoever is too near is thrown clear, up the slope or to the side.
void ATDBusShift::PushClear(ATDCharacter* Who, float DeltaSeconds)
{
	if (Who == nullptr || Who->GetCharacterMovement() == nullptr)
	{
		return;
	}
	const FVector P = Now.InverseTransformPositionNoScale(Who->GetActorLocation());
	const bool bNear = P.X > -620.0 - 200.0 && P.X < 620.0 + 200.0 && FMath::Abs(P.Y) < 135.0 + 200.0 && P.Z > -150.0 && P.Z < 420.0;
	if (!bNear)
	{
		return;
	}
	const FVector Up = -FVector(Slope.X, Slope.Y, 0.0).GetSafeNormal();
	const FVector Aside = SideAxis * (P.Y >= 0.0 ? 1.0 : -1.0);
	Who->GetCharacterMovement()->AddImpulse((P.X < -500.0 ? Up : (Aside + Up * 0.6).GetSafeNormal()) * 900.0 * DeltaSeconds + FVector(0.0, 0.0, 120.0 * DeltaSeconds), true);
}

void ATDBusShift::TickGo(float Dt, ATDCharacter* Who)
{
	GoFor += Dt;
	if (Phase == EPhase::Sliding)
	{
		PushClear(Who, Dt);
		// down its bed, faster and faster; when its middle has passed the lip the nose goes down
		const float Ahead = static_cast<float>((Lip - Start.GetLocation()) | Slope);       // cm from its middle to the lip, along the slope
		const float Way = FMath::Max(Ahead + 260.f - FromSlide, 300.f);
		const float U = FMath::Clamp(GoFor / BusSlideSeconds, 0.f, 1.f);
		const float Before = Slide;
		Slide = FromSlide + Way * FMath::Pow(U, 2.3f) + 0.8f * (1.f - U) * FMath::Sin(GoFor * 47.f);
		// it ploughs through the rubble: what its wheels and its belly throw up stays hanging over its track
		if (Slide - DustAt > 130.f)
		{
			DustAt = Slide;
			Dust->Puff(Now.TransformPositionNoScale(FVector(FMath::FRandRange(-480.0, -250.0), FMath::FRandRange(-90.0, 90.0), 40.0)), FVector(2.0, 2.0, 1.5) * FMath::FRandRange(0.85, 1.25), 0.7f, 10.f, Slope * 65.0 + FVector(0.0, 0.0, 18.0));
		}
		const float Past = Slide - (Ahead - 120.f);
		if (Past > 0.f)
		{
			Turning = FMath::Min(Turning + 26.f * Dt, 34.f);
			Tipped += Turning * Dt;
			// about the lip now, not about the tail: the tail comes up
			const FQuat Down(SideAxis, FMath::DegreesToRadians(Turning * Dt));
			const FVector Step = Slope * (Slide - Before);
			Now = FTransform(Down * Now.GetRotation(), Lip + Step + Down.RotateVector(Now.GetLocation() - Lip));
			const EPhase Was = Phase;
			Phase = EPhase::Falling;       // MoveAll leaves Now alone
			MoveAll();
			Phase = Was;
		}
		else
		{
			MoveAll();
		}
		if (U >= 1.f)
		{
			Phase = EPhase::Falling;
			FallFor = 0.f;
			FallSpeed = Slope * (Way * 2.3 / BusSlideSeconds);
			Dust->Puff(Lip + FVector(0.0, 0.0, 90.0), FVector(4.0, 4.0, 2.2), 0.9f, 12.f, Slope * 60.0 + FVector(0.0, 0.0, 20.0));
			if (Grinding != nullptr) { Grinding->FadeOut(0.5f, 0.f); }
			Say(TEXT("S_TD_Rock_Trickle_01"), Lip, 1.f, 0.7f);
			UE_LOG(LogTemp, Display, TEXT("[TD bus] over the lip after %.1f s, %.1f m/s"), GoFor, FallSpeed.Size() / 100.0);
		}
		return;
	}
	FallFor += Dt;
	FallSpeed.Z -= BusGravity * Dt;
	const FQuat Down = FQuat(SideAxis, FMath::DegreesToRadians(Turning * Dt)) * FQuat(Slope, FMath::DegreesToRadians(7.f * Dt));
	Now = FTransform(Down * Now.GetRotation(), Now.GetLocation() + FallSpeed * Dt);
	MoveAll();
	if (Now.GetLocation().Z < Lip.Z - FallDepth || FallFor > 6.f)
	{
		End();
	}
}

void ATDBusShift::End()
{
	Phase = EPhase::Gone;
	for (const FPart& Part : Parts)
	{
		if (AActor* A = Part.Actor.Get())
		{
			A->SetActorHiddenInGame(true);
			A->SetActorEnableCollision(false);
		}
	}
	for (const FBurning& B : Lights) { if (ULightComponent* L = B.Light.Get()) { L->SetVisibility(false); } }
	Flicker = 0.f;
	// the sound needs its time to come up
	EchoIn = FMath::Max(0.05f, FallDepth / 34000.f);
	UE_LOG(LogTemp, Display, TEXT("[TD bus] it fell for %.1f s"), FallFor);
}
