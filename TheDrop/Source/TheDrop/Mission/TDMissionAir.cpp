// THE DROP - mission 1.5 in a level. See TDMissionAir.h.
#include "Mission/TDMissionAir.h"

#include "Body/TDInjuryComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Inventory/TDCraftingComponent.h"
#include "Inventory/TDInventoryComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Radio/TDRadioComponent.h"
#include "Radio/TDRadioStations.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeRay.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UI/TDGameInstance.h"
#include "UObject/ConstructorHelpers.h"
#include "UnrealClient.h"

#define LOCTEXT_NAMESPACE "TDMissionAir"

namespace
{
	namespace A15 = TD::Mission::DeadAir;

	FAutoConsoleCommandWithWorldAndArgs CommandM15(TEXT("TD_M15"), TEXT("Mission 1.5: TD_M15 step | goto <step> | auto [dead] [quit] [from <stage>]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionAir> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m15] no mission 1.5 in this level"));
		}));

	constexpr double StickTerminal = 2300.0;     // cm/s: 25 g with the face of a finger falls no faster
	constexpr double StickHalf = 0.9;            // cm, lying
}

// ------------------------------------------------------------------ the light
ATDLightStick::ATDLightStick()
{
	PrimaryActorTick.bCanEverTick = true;
	Stick = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Stick"));
	RootComponent = Stick;
	Stick->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Stick->SetCastShadow(false);
	Stick->SetCanEverAffectNavigation(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Built(TEXT("/Game/TheDrop/Props/Rescue/SM_Light_Stick.SM_Light_Stick"));
	if (Built.Succeeded()) { Stick->SetStaticMesh(Built.Object); }
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Stick);
	Glow->SetRelativeLocation(FVector(0.f, 0.f, 6.f));
	Glow->SetIntensityUnits(ELightUnits::Lumens);
	Glow->SetLightColor(FLinearColor(0.28f, 1.f, 0.10f));
	Glow->SetAttenuationRadius(1100.f);
	Glow->SetSourceRadius(0.8f);
	Glow->SetSourceLength(11.f);
	Glow->SetCastShadows(true);
}

void ATDLightStick::Drop(const FVector& InSpeed)
{
	Speed = InSpeed;
	Spin = FVector(290.0, 60.0, 35.0);
	FromZ = GetActorLocation().Z;
	bFalls = true;
	Glow->SetIntensity(Lumens);
	SetActorTickInterval(0.f);
}

void ATDLightStick::Lie(const FVector& Normal)
{
	const FVector Long = FVector::VectorPlaneProject(GetActorUpVector(), Normal).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	SetActorRotation(FRotationMatrix::MakeFromZX(Long, Normal).ToQuat());
}

void ATDLightStick::TakeAway(float Seconds, const FVector& Toward)
{
	TakeSeconds = Seconds;
	TakenFor = 0.f;
	Side = Toward.GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector);
}

void ATDLightStick::PutOut()
{
	bOut = true;
}

void ATDLightStick::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDLightStick), true, this);
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController()) { Q.AddIgnoredActor(PC->GetPawn()); }
	if (bFalls)
	{
		FellFor += DeltaSeconds;
		// small steps, so a slow frame does not carry it through a ledge
		const int32 Steps = FMath::Clamp(FMath::CeilToInt32(DeltaSeconds / 0.008f), 1, 40);
		const double Dt = DeltaSeconds / Steps;
		for (int32 I = 0; I < Steps && bFalls; ++I)
		{
			const double Drag = 981.0 / (StickTerminal * StickTerminal);
			Speed += (FVector(0.0, 0.0, -981.0) - Speed * Speed.Size() * Drag) * Dt;
			const FVector At = GetActorLocation(), To = At + Speed * Dt;
			AddActorWorldRotation(FRotator(Spin.X * Dt, Spin.Y * Dt, Spin.Z * Dt).Quaternion());
			FHitResult Hit;
			if (!GetWorld()->LineTraceSingleByChannel(Hit, At, To, ECC_Visibility, Q))
			{
				SetActorLocation(To);
				continue;
			}
			++Knocks;
			SetActorLocation(Hit.ImpactPoint + Hit.ImpactNormal * (StickHalf + 0.4));
			const double Into = FVector::DotProduct(Speed, Hit.ImpactNormal);
			Speed = (Speed - Hit.ImpactNormal * Into) * 0.62 - Hit.ImpactNormal * Into * (Hit.ImpactNormal.Z > 0.6 ? 0.24 : 0.4);
			Spin = FVector(-Spin.Y * 1.7, Spin.X * 0.6, Spin.Z + 90.0) * 0.8;
			if ((Hit.ImpactNormal.Z > 0.5 && Speed.SizeSquared() < FMath::Square(110.0)) || Knocks > 14)
			{
				bFalls = false;
				bLanded = true;
				Lie(Hit.ImpactNormal);
				UE_LOG(LogTemp, Display, TEXT("[TD m15] the light lies at %s: %.1f m down in %.1f s, %d knocks"), *GetActorLocation().ToCompactString(), GetDepthCm() / 100.0, FellFor, Knocks);
			}
		}
	}
	if (TakenFor >= 0.f && !bFalls)
	{
		TakenFor += DeltaSeconds;
		// two short tugs, then it goes steadily: nothing that rolls moves like that
		const double T = TakenFor;
		const double Pace = T < 0.25 ? 70.0 : T < 0.55 ? 0.0 : T < 0.85 ? 110.0 : T < 1.05 ? 0.0 : FMath::Min(290.0, 60.0 + 260.0 * (T - 1.05));
		if (!bOut || Dim > 0.02f)
		{
			const FVector Next = GetActorLocation() + Side * Pace * DeltaSeconds;
			FHitResult Hit;
			if (TDRopeRay::Meets(GetWorld(), Hit, Next + FVector(0.0, 0.0, 70.0), Next - FVector(0.0, 0.0, 160.0), Q))
			{
				const double Lift = T > 1.05 ? FMath::Min(26.0, 60.0 * (T - 1.05)) : 0.0;      // it is off the ground by then
				SetActorLocation(FVector(Next.X, Next.Y, FMath::FInterpTo(GetActorLocation().Z, Hit.ImpactPoint.Z + StickHalf + Lift, DeltaSeconds, 9.f)));
			}
			else { SetActorLocation(Next); }
		}
	}
	if (bOut && Dim > 0.f)
	{
		Dim = FMath::Max(0.f, Dim - DeltaSeconds / 0.16f);
		if (Dim <= 0.f) { Stick->SetVisibility(false); Glow->SetVisibility(false); }
	}
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC != nullptr && PC->PlayerCameraManager != nullptr)
	{
		const double Away = FMath::Clamp((FVector::Dist(PC->PlayerCameraManager->GetCameraLocation(), GetActorLocation()) - 700.0) / 7000.0, 0.0, 1.0);
		Glow->SetIntensity(FMath::Lerp(Lumens, LumensFar, static_cast<float>(Away)) * Dim);
		Glow->SetAttenuationRadius(FMath::Lerp(900.f, 2400.f, static_cast<float>(Away)));
		SetActorScale3D(FVector(FMath::Lerp(1.0, static_cast<double>(ScaleFar), Away)));
	}
}

// ------------------------------------------------------------------ the mission
ATDMissionAir::ATDMissionAir()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ATDMissionAir::BeginPlay()
{
	Super::BeginPlay();
	for (ATDMissionSpot* Spot : {LightSpot.Get(), RideUp.Get()})
	{
		if (Spot != nullptr)
		{
			Spot->SetEnabled(false);
			Spot->OnUsed.AddUObject(this, &ATDMissionAir::HandleSpot);
		}
	}
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It)
	{
		Harness = *It;
		It->bShowReadout = false;
		It->ClipReachCm = 260.f;
		break;
	}
	int32 Masts = 0;
	for (TActorIterator<ATDRadioBase> It(GetWorld()); It; ++It) { ++Masts; }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.5 dead air: Moss %s, light %s, ride %s, masts %d, rope harness %s"), *GetNameSafe(Moss), *GetNameSafe(LightSpot), *GetNameSafe(RideUp), Masts, Harness.IsValid() ? TEXT("yes") : TEXT("NO"));
}

void ATDMissionAir::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UTDTalkComponent* Talk = BoundTalk.Get()) { Talk->OnOutcome.RemoveAll(this); }
	if (ATDCharacter* Who = BoundTo.Get())
	{
		if (Who->Injury != nullptr) { Who->Injury->ComeTo = nullptr; }
	}
	Super::EndPlay(EndPlayReason);
}

void ATDMissionAir::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	if (UTDTalkComponent* Old = BoundTalk.Get()) { Old->OnOutcome.RemoveAll(this); }
	BoundTalk = Who->Talk.Get();
	if (Who->Talk != nullptr) { Who->Talk->OnOutcome.AddUObject(this, &ATDMissionAir::HandleOutcome); }
	SafePlace = Who->GetActorLocation();
	SafeFacing = Who->GetControlRotation();
	if (Who->Injury != nullptr)
	{
		TWeakObjectPtr<ATDMissionAir> Self(this);
		TWeakObjectPtr<ATDCharacter> Body(Who);
		Who->Injury->ComeTo = [Self, Body]() { return Self.IsValid() && Body.IsValid() && Self->ComeTo(Body.Get(), TEXT("a fatal fall")); };
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.5 begins with the player at %s"), *Who->GetActorLocation().ToCompactString());
}

bool ATDMissionAir::IsUsingPad() const
{
	return Harness.IsValid() && Harness->IsUsingPad();
}

void ATDMissionAir::HandleOutcome(FName Outcome, AActor* /*With*/)
{
	if (Outcome == FName(TEXT("M15_Go")))
	{
		bTold = true;
		if (BoundTo.IsValid()) { Give(BoundTo.Get()); }
	}
}

// The box, once.
void ATDMissionAir::Give(ATDCharacter* Who)
{
	if (bGiven) { return; }
	bGiven = true;
	if (UTDInventoryComponent* Pack = Who->FindComponentByClass<UTDInventoryComponent>())
	{
		if (Pack->Count(ETDItem::RadioRelay) == 0) { Pack->Add(ETDItem::RadioRelay, 1); }
	}
	if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(LOCTEXT("GotBox", "Radio relay, in your pack"), 4.f); }
}

void ATDMissionAir::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] spot used: %s"), *Spot->SpotId.ToString());
	if (Spot == LightSpot && Who != nullptr) { LetFall(Who); }
	if (Spot == RideUp) { bCalled = true; }
	Spot->SetEnabled(false);
}

void ATDMissionAir::LetFall(ATDCharacter* Who)
{
	const FVector Eye = Who->GetPawnViewLocation();
	const FVector Out = OutOfWall.GetSafeNormal2D();
	FVector From = Eye + Out * 62.0 - FVector(0.0, 0.0, 34.0);
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDLetFall), true, Who);
	if (GetWorld()->LineTraceSingleByChannel(Hit, Eye, From, ECC_Visibility, Q)) { From = FMath::Lerp(Eye, Hit.ImpactPoint, 0.8); }
	FActorSpawnParameters Spawn;
	Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Light = GetWorld()->SpawnActor<ATDLightStick>(From, FRotator(20.f, 0.f, 70.f), Spawn);
	if (Light != nullptr) { Light->Drop(Out * 860.0 + FVector(0.0, 0.0, 300.0)); }      // tossed well out, or the edge he stands on would hide it
}

void ATDMissionAir::LookForBoxes(const ATDCharacter* Who)
{
	Boxes = 0;
	BoxHears = ShelfHears = 0.f;
	if (Who->Radio == nullptr) { return; }
	for (TActorIterator<ATDRadioRelay> It(GetWorld()); It; ++It)
	{
		++Boxes;
		BoxHears = FMath::Max(BoxHears, Who->Radio->GetSignalAt(It->GetAntenna()));
	}
	if (Boxes > 0) { ShelfHears = Who->Radio->GetSignalAt(ShelfEar); }
}

void ATDMissionAir::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr) { return; }
	BindTo(Who);
	const FVector At = Who->GetActorLocation();
	const UCharacterMovementComponent* Move = Who->GetCharacterMovement();
	const bool bDead = Who->Injury != nullptr && Who->Injury->IsDead();
	bool bFeet = Move != nullptr && Move->IsMovingOnGround();
	if (!bFeet && !bDead && Who->Rope != nullptr && Who->Rope->IsClippedIn() && Shelf.IsInsideOrOn(At))
	{
		// with the rope still on he stands there as well once the ground is under his boots
		FCollisionQueryParams Q(SCENE_QUERY_STAT(TDAirFeet), false, Who);
		FHitResult Hit;
		bFeet = GetWorld()->SweepSingleByChannel(Hit, At, At - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 14.0), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(14.f), Q) && Hit.ImpactNormal.Z > 0.5;
	}
	OnShelfFor = !bDead && Shelf.IsInsideOrOn(At) && bFeet ? OnShelfFor + DeltaSeconds : 0.f;
	bEverOnShelf |= OnShelfFor > 0.4f;
	if ((LookIn -= DeltaSeconds) <= 0.f)
	{
		LookIn = 0.25f;
		LookForBoxes(Who);
	}

	A15::Input In;
	In.bTold = bTold;
	In.bOnRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	In.bWeighted = Who->Rope != nullptr && Who->Rope->IsWeighted();
	In.BelowLip = (LipZ - At.Z) / 100.0;
	In.Signal = Who->Radio != nullptr ? Who->Radio->GetSignal() : 1.0;
	In.Boxes = Boxes;
	In.BoxHears = BoxHears;
	In.ShelfHears = ShelfHears;
	In.bOnShelf = OnShelfFor > 0.4f;
	In.ToLip = FVector::Dist2D(At, OverAt) / 100.0;
	In.bDropped = Light != nullptr;
	In.bLanded = Light != nullptr && Light->HasLanded();
	In.bCalled = bCalled;
	In.bRadio = Who->Radio != nullptr && Who->Radio->IsTalking() && In.Signal >= 0.25;
	const FString Up = Who->Interaction != nullptr ? Who->Interaction->GetToast().ToString() : FString();
	In.bBusy = (Who->Talk != nullptr && Who->Talk->IsTalking()) || (Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract()) || (!Up.IsEmpty() && Up != LastPrompt);
	In.bDark = Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() == TD::Gear::LampMode::Off;
	const std::vector<A15::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.5 step: %s; %.1f m down, signal %.2f, boxes %d, it hears %.2f, the shelf %.2f"), UTF8_TO_TCHAR(A15::StepName(LastStep)), In.BelowLip, In.Signal, Boxes, BoxHears, ShelfHears);
		if (LastStep > EStep::Case) { Give(Who); }
	}
	for (const A15::Cue& Cue : Cues) { Act(Cue, Who); }
	if (LightSpot != nullptr) { LightSpot->SetEnabled(LastStep == EStep::Light && Light == nullptr); }
	if (RideUp != nullptr) { RideUp->SetEnabled(LastStep == EStep::Up && !bCalled); }

	const bool bTalks = Who->Radio != nullptr && Who->Radio->IsTalking();
	HomeFor += HomeIn > 0.f ? DeltaSeconds : 0.f;
	if (HomeIn > 0.f && (!bTalks || HomeFor > 12.f) && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits)
			{
				UE_LOG(LogTemp, Display, TEXT("[TD m15] auto: does not go on to the next mission"));
				if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 2.f, FLinearColor::Black, true, false); }
			}
			else if (!Game->MissionDone(TEXT("M15"), 0.f)) { Game->TD_End(); }
		}
	}
	TickSafety(DeltaSeconds, Who);
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionAir::Act(const A15::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A15::CueKind::Radio:
	case A15::CueKind::Say:
		if (Who->Radio != nullptr)
		{
			const bool bOk = Cue.Kind == A15::CueKind::Say ? Who->Radio->SayAloud(FName(*Text)) : Who->Radio->Say(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), Cue.Kind == A15::CueKind::Say ? TEXT("aloud") : TEXT("radio"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A15::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A15::CueKind::Clicks:
		if (Who->Radio != nullptr) { Who->Radio->WorkKey(FMath::RoundToInt32(Cue.Number)); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] somebody works the key, %d times"), FMath::RoundToInt32(Cue.Number));
		break;
	case A15::CueKind::LightLands:
		break;
	case A15::CueKind::LightMoves:
		if (Light != nullptr) { Light->TakeAway(static_cast<float>(Cue.Number), TakenTo); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] the light moves"));
		break;
	case A15::CueKind::LightOut:
		if (Light != nullptr) { Light->PutOut(); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] the light is out"));
		break;
	case A15::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.5 done"));
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.5f, FLinearColor::Black, true, true); }
		}
		HomeIn = 2.5f;
		break;
	}
}

// ------------------------------------------------------------------ falling
void ATDMissionAir::TickSafety(float DeltaSeconds, ATDCharacter* Who)
{
	const UCharacterMovementComponent* Move = Who->GetCharacterMovement();
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const FVector At = Who->GetActorLocation();
	SafeClock -= DeltaSeconds;
	if (SafeClock <= 0.f && !bEverOnShelf)
	{
		SafeClock = 0.5f;
		if (Move != nullptr && Move->IsMovingOnGround() && !bRope && At.Z > LipZ - 60.0 && FVector::DotProduct(At - LedgeAt, OutOfWall.GetSafeNormal2D()) < -330.0)
		{
			SafePlace = At;
			SafeFacing = Who->GetControlRotation();
		}
	}
	const bool bDead = Who->Injury != nullptr && Who->Injury->IsDead();
	// past the shelf: from there is no way back. On a ledge in the wall he may stand without the rope: it hangs beside him
	const bool bLost = !bRope && LastStep != EStep::Done && !bDead && At.Z < Shelf.Min.Z - 250.0;
	DownClock = bLost ? DownClock + DeltaSeconds : 0.f;
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if ((DownClock > 0.4f || bDead) && !bFading && PC != nullptr && PC->PlayerCameraManager != nullptr)
	{
		bFading = true;
		PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.1f, FLinearColor::Black, true, true);
	}
	if (DownClock > 1.8f && ComeTo(Who, TEXT("a fall")))
	{
		DownClock = 0.f;
		if (Who->Injury != nullptr) { Who->Injury->Heal(); }
	}
}

bool ATDMissionAir::ComeTo(ATDCharacter* Who, const TCHAR* Why)
{
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
	const FVector Wake = bEverOnShelf ? WallAt + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 6.0) : SafePlace + FVector(0.0, 0.0, 4.0);
	const double Yaw = bEverOnShelf ? OutOfWall.Rotation().Yaw : SafeFacing.Yaw;
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->TeleportTo(Wake, FRotator(0.0, Yaw, 0.0), false, true);
	Who->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
	{
		PC->SetControlRotation(FRotator(-6.0, Yaw, 0.0));
		if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.8f, FLinearColor::Black, true, false); }
	}
	bFading = false;
	if (Who->Interaction != nullptr)
	{
		Who->Interaction->ShowToast(bEverOnShelf ? LOCTEXT("CameToShelf", "The wall is at your back. Keep it there") : LOCTEXT("CameTo", "Moss has you by the collar. Not without the rope"), 6.f);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.5: came to at %s after %s; still at: %s"), *Wake.ToCompactString(), Why, UTF8_TO_TCHAR(A15::StepName(LastStep)));
	return true;
}

// ------------------------------------------------------------------ TD_M15
void ATDMissionAir::Command(const TArray<FString>& Args)
{
	const FString What = Args.Num() > 0 ? Args[0].ToLower() : FString();
	ATDCharacter* Who = BoundTo.Get();
	if (What == TEXT("auto"))
	{
		bAuto = true;
		bQuits = Args.Contains(TEXT("quit"));
		bDeadFirst = Args.Contains(TEXT("dead"));
		const int32 First = Args.Find(TEXT("from"));
		AutoStage = First != INDEX_NONE && Args.IsValidIndex(First + 1) ? FCString::Atoi(*Args[First + 1]) : 0;
		if (AutoStage > 4 && Who != nullptr && Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); }
		AutoWait = 3.5f;
		AutoClock = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m15] auto: on"));
		return;
	}
	if (What == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep Step = A15::StepFromName(TCHAR_TO_UTF8(*Args[1].ToLower()));
		bTold = Step > EStep::Case;
		if (bTold) { Give(Who); if (Moss != nullptr) { Moss->TalkFirst = NAME_None; } }
		if (Step > EStep::Set)
		{
			if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
			bEverOnShelf = true;
			if (Boxes == 0) { GetWorld()->SpawnActor<ATDRadioRelay>(LedgeAt + FVector(0.0, 0.0, 12.5), FRotator::ZeroRotator); }
			if (UTDInventoryComponent* Pack = Who->FindComponentByClass<UTDInventoryComponent>()) { Pack->Consume(ETDItem::RadioRelay, 1); }
			AutoAt(Who, Step > EStep::Below ? OverAt : WallAt, Step > EStep::Below ? OverAt + OutOfWall * 300.0 : ShelfEar);
		}
		const std::vector<A15::Cue> Cues = Logic.GoTo(Step);
		LastStep = Logic.GetStep();
		for (const A15::Cue& Cue : Cues) { if (Cue.Kind != A15::CueKind::Done) { Act(Cue, Who); } }
	}
	UE_LOG(LogTemp, Display, TEXT("[TD m15] step: %s; boxes %d, hears %.2f, shelf %.2f, signal %.2f"), UTF8_TO_TCHAR(A15::StepName(Logic.GetStep())), Boxes, BoxHears, ShelfHears,
		Who != nullptr && Who->Radio != nullptr ? Who->Radio->GetSignal() : -1.f);
}

void ATDMissionAir::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m15] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionAir::AutoLook(ATDCharacter* Who, const FVector& At) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((At - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionAir::AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt) const
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->SetActorLocation(Feet + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 12.0), false, nullptr, ETeleportType::TeleportPhysics);
	AutoLook(Who, LookAt);
}

void ATDMissionAir::AutoWalk(float DeltaSeconds, ATDCharacter* Who)
{
	const FVector To = Walk[0], Here = Who->GetActorLocation();
	const double Left = FVector::Dist2D(Here, To);
	const auto Next = [this]() { Walk.RemoveAt(0); WalkBest = 1.0e9; WalkStill = 0.f; };
	if (Left < 45.0)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m15] feet: at %s, signal %.2f"), *Here.ToCompactString(), Who->Radio != nullptr ? Who->Radio->GetSignal() : -1.f);
		Next();
		return;
	}
	Who->AddMovementInput((To - Here).GetSafeNormal2D(), 1.f);
	if (Left > 80.0) { AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 70.0)); }
	WalkStill = Left < WalkBest - 4.0 ? 0.f : WalkStill + DeltaSeconds;
	WalkBest = FMath::Min(WalkBest, Left);
	if (WalkStill > 1.2f && WalkStill - DeltaSeconds <= 1.2f) { Who->Jump(); }
	if (WalkStill > 5.f)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m15] feet: STUCK at %s, %.0f cm from %s"), *Here.ToCompactString(), Left, *To.ToCompactString());
		AutoShot(TEXT("stuck"));
		Who->SetActorLocation(To + FVector(0.0, 0.0, 100.0), false, nullptr, ETeleportType::TeleportPhysics);
		Next();
	}
}

// The whole mission by itself, through the functions the keys use.
void ATDMissionAir::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	if (Walk.Num() > 0) { AutoWalk(DeltaSeconds, Who); return; }
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f || Who->Interaction == nullptr) { return; }
	if (Who->Talk != nullptr && Who->Talk->IsTalking())
	{
		Who->Talk->Pick(0);
		AutoWait = 0.7f;
		return;
	}
	const FVector Out = OutOfWall.GetSafeNormal2D();
	const auto Use = [this, Who](AActor* Target, const TCHAR* What)
	{
		const bool bSeen = Who->Interaction->GetFocus() == Target;
		const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m15] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
	};
	switch (AutoStage)
	{
	case 0:
		if (Moss != nullptr)
		{
			const FVector Way = (Who->GetActorLocation() - Moss->GetActorLocation()).GetSafeNormal2D();
			AutoAt(Who, Moss->GetActorLocation() + Way * 150.0 - FVector(0.0, 0.0, 90.0), Moss->GetActorLocation() + FVector(0.0, 0.0, 62.0));
		}
		AutoNext(1.8f);
		break;
	case 1: AutoShot(TEXT("Moss")); AutoNext(0.3f); break;
	case 2: Use(Moss, TEXT("talk to Moss")); AutoNext(1.4f); break;
	case 3:
		if (LastStep == EStep::Case && AutoClock < 50.f) { AutoWait = 0.5f; break; }
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(TEXT("TD_Anchor")))
			{
				const FVector Point = It->GetActorLocation();
				AutoAt(Who, FVector(Point.X + 60.0, Point.Y + 60.0, Point.Z - 10.0), Point);
				break;
			}
		}
		AutoNext(1.4f);
		break;
	case 4:
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("clip"), 0.f); }
		if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); }
		AutoNext(1.6f);
		break;
	case 5:
	{
		const FVector Over = FVector(LedgeAt.X, LedgeAt.Y, 0.0) + Out * 170.0;
		AutoLook(Who, FVector(Over.X, Over.Y, Who->GetPawnViewLocation().Z - 60.0));
		Who->TD_Walk(static_cast<float>(FVector::Dist2D(Who->GetActorLocation(), Over) / 100.0), 0.f);
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 120.f); }
		AutoNext(1.f);
		break;
	}
	case 6:       // down to the ledge beside the rope; or past it, until nothing gets through and somebody has worked the key
	{
		const double Below = (LipZ - Who->GetActorLocation().Z) / 100.0;
		if (Below > 2.0) { AutoLook(Who, Who->GetPawnViewLocation() - Out * 180.0 - FVector(0.0, 0.0, 60.0)); }
		const bool bThere = bDeadFirst ? LastStep >= EStep::Set : Who->GetActorLocation().Z < LedgeAt.Z + 88.0;
		if (!bThere && AutoClock < 150.f) { AutoWait = 0.05f; break; }
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 0.1f); }
		UE_LOG(LogTemp, Display, TEXT("[TD m15] auto: hangs at %.1f m after %.0f s, %s, signal %.2f"), Below, AutoClock, *Who->GetActorLocation().ToCompactString(), Who->Radio != nullptr ? Who->Radio->GetSignal() : -1.f);
		AutoNext(bDeadFirst ? 15.f : 4.f);
		break;
	}
	case 7:
		AutoShot(bDeadFirst ? TEXT("dead air") : TEXT("beside the ledge"));
		if (bDeadFirst)
		{
			if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
			GetWorld()->SpawnActor<ATDRadioRelay>(LedgeAt + FVector(0.0, 0.0, 12.5), FRotator::ZeroRotator);
			if (Who->Inventory != nullptr) { Who->Inventory->Consume(ETDItem::RadioRelay, 1); }
			AutoAt(Who, WallAt, OverAt + FVector(0.0, 0.0, 90.0));
		}
		else if (Who->Crafting != nullptr) { Who->Crafting->SetRelay(); }
		AutoNext(1.6f);
		break;
	case 8:
		for (TActorIterator<ATDRadioRelay> It(GetWorld()); It; ++It) { AutoLook(Who, It->GetActorLocation() + FVector(0.0, 0.0, 14.0)); break; }
		AutoNext(1.2f);
		break;
	case 9: AutoShot(TEXT("the box on the ledge")); AutoNext(6.f); break;
	case 10:
		if (Who->Radio != nullptr && Who->Radio->IsTalking() && AutoClock < 25.f) { AutoWait = 0.3f; break; }
		if (Who->Rope != nullptr && Who->Rope->IsClippedIn() && Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 60.f); }
		AutoNext(1.f);
		break;
	case 11:
	{
		const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
		if (bRope && OnShelfFor < 0.6f && AutoClock < 70.f) { AutoWait = 0.1f; break; }
		if (bRope && Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 4.f); }
		AutoLook(Who, ShelfEar);
		AutoNext(4.6f);
		break;
	}
	case 12:
		AutoShot(TEXT("the shelf without the bus"));
		if (Who->Rope != nullptr && Who->Rope->IsClippedIn() && Harness.IsValid()) { Harness->ScriptRope(TEXT("out"), 0.f); }
		AutoNext(1.f);
		break;
	case 13:      // out from under the wall, on his own feet
		Walk = {FMath::Lerp(Who->GetActorLocation(), ShelfEar, 0.55), ShelfEar};
		WalkBest = 1.0e9;
		WalkStill = 0.f;
		AutoNext(1.f);
		break;
	case 14:
		if (LastStep < EStep::Lip && AutoClock < 40.f) { AutoWait = 0.5f; break; }
		AutoShot(TEXT("heard again"));
		AutoNext(9.f);
		break;
	case 15:
		Walk = {OverAt - Out * 200.0, OverAt + Out * 12.0};
		WalkBest = 1.0e9;
		WalkStill = 0.f;
		AutoNext(1.f);
		break;
	case 16: AutoLook(Who, OverAt + Out * 160.0 - FVector(0.0, 0.0, 200.0)); AutoNext(3.f); break;
	case 17:
		if (LastStep < EStep::Light && AutoClock < 30.f) { AutoWait = 0.5f; break; }
		AutoShot(TEXT("where it went over"));
		if (LightSpot != nullptr) { AutoLook(Who, LightSpot->GetActorLocation()); }
		AutoNext(4.f);
		break;
	case 18: Use(LightSpot, TEXT("let a light fall")); AutoNext(1.2f); break;
	case 19:      // his eyes stay on it
		if (Light != nullptr) { AutoLook(Who, Light->GetActorLocation()); }
		if (AutoClock > 0.6f && AutoClock - DeltaSeconds <= 0.6f) { AutoShot(TEXT("it falls")); }
		if (AutoClock > 2.2f && AutoClock - DeltaSeconds <= 2.2f) { AutoShot(TEXT("still falling")); }
		if (Light != nullptr && !Light->HasLanded() && AutoClock < 20.f) { break; }
		AutoNext(1.f);
		break;
	case 20: AutoShot(TEXT("it lies there")); AutoNext(0.1f); break;
	case 21:
		if (LastStep == EStep::Count && AutoClock < 40.f)
		{
			if (Light != nullptr) { AutoLook(Who, Light->GetActorLocation()); }
			const int32 Tenths = FMath::FloorToInt32(AutoClock / 1.5f), Before = FMath::FloorToInt32((AutoClock - DeltaSeconds) / 1.5f);
			if (Tenths != Before && AutoShots < 24) { AutoShot(TEXT("watching it")); }
			break;
		}
		AutoNext(1.f);
		break;
	case 22: Walk = {FMath::Lerp(Who->GetActorLocation(), RideUp != nullptr ? RideUp->GetActorLocation() : WallAt, 0.5), (RideUp != nullptr ? RideUp->GetActorLocation() : WallAt) + Out * 70.0}; WalkBest = 1.0e9; WalkStill = 0.f; AutoNext(1.f); break;
	case 23: AutoLook(Who, RideUp != nullptr ? RideUp->GetActorLocation() : ShelfEar); AutoNext(1.5f); break;
	case 24: AutoShot(TEXT("the rope up")); Use(RideUp, TEXT("call it")); AutoNext(7.f); break;
	default:
		UE_LOG(LogTemp, Display, TEXT("[TD m15] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A15::StepName(LastStep)), AutoShots);
		bAuto = false;
		if (APlayerController* PC = bQuits ? Cast<APlayerController>(Who->GetController()) : nullptr) { PC->ConsoleCommand(TEXT("quit")); }
		break;
	}
}

#undef LOCTEXT_NAMESPACE
