// THE DROP - Eli's gas detector, and what the gas does to him. See TDGasMonitorComponent.h.
#include "Body/TDGasMonitorComponent.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "UI/TDGameInstance.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Text/STextBlock.h"
#include "Mission/TDMission13.h"
#include "World/TDFlammableZone.h"
#include "World/TDGasZone.h"

#define LOCTEXT_NAMESPACE "TDGas"

namespace
{
	const float EyeHeight = 70.f;       // the mouth, above the capsule's centre (cm)
	const float ChestHeight = 25.f;     // the detector on the chest strap
	const float GoingSeconds = 3.f;     // the view closing to black
	const float OutSeconds = 2.5f;      // black
	const float WakingSeconds = 3.f;    // opening again at the camp
}

UTDGasMonitorComponent::UTDGasMonitorComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickInterval = 0.f;
}

void UTDGasMonitorComponent::BeginPlay()
{
	Super::BeginPlay();
	Beep = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/L2/S_TD_GasAlarm.S_TD_GasAlarm"), nullptr, LOAD_Quiet | LOAD_NoWarn);
}

void UTDGasMonitorComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		if (Readout.IsValid())
		{
			GEngine->GameViewport->RemoveViewportWidgetContent(Readout.ToSharedRef());
		}
		if (Black.IsValid())
		{
			GEngine->GameViewport->RemoveViewportWidgetContent(Black.ToSharedRef());
		}
	}
	Readout.Reset();
	Black.Reset();
	Super::EndPlay(Reason);
}

float UTDGasMonitorComponent::GetSpeedMultiplier() const
{
	// dizzy and heavy-legged: down to 70 % at 300 ppm, more as the dose builds
	const float FromGas = FMath::GetMappedRangeValueClamped(FVector2D(150.f, 300.f), FVector2D(1.f, 0.78f), Ppm);
	const float FromDose = FMath::GetMappedRangeValueClamped(FVector2D(0.5f, 1.f), FVector2D(1.f, 0.85f), Dose / BlackoutDose);
	return FromGas * FromDose * (1.f - 0.45f * Dim);
}

void UTDGasMonitorComponent::ClearAfterSleep()
{
	Dose = 0.f;
	NumbFor = 0.f;
	bNumbed = false;
	if (Eyes > 0.f)
	{
		Eyes = 0.f;
		ApplyEyes(0.f);
	}
}

void UTDGasMonitorComponent::Toast(const FText& Text, float Seconds)
{
	if (UTDInteractionComponent* Interaction = GetOwner()->FindComponentByClass<UTDInteractionComponent>())
	{
		Interaction->ShowToast(Text, Seconds);
	}
}

void UTDGasMonitorComponent::ShowReadout(bool bShow)
{
	if (GEngine == nullptr || GEngine->GameViewport == nullptr)
	{
		return;
	}
	if (bShow && !Readout.IsValid())
	{
		SAssignNew(Readout, SBox)
			.HAlign(HAlign_Left)
			.VAlign(VAlign_Bottom)
			.Padding(FMargin(48.f, 0.f, 0.f, 120.f))
			[
				SAssignNew(ReadoutText, STextBlock)
				.Font(TDFonts::Mono(15.f))
				.ShadowOffset(FVector2D(1.f, 1.f))
				.ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.8f))
			];
		GEngine->GameViewport->AddViewportWidgetContent(Readout.ToSharedRef(), 20);
	}
	else if (!bShow && Readout.IsValid())
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Readout.ToSharedRef());
		Readout.Reset();
		ReadoutText.Reset();
	}
}

void UTDGasMonitorComponent::ApplyEyes(float Strength)
{
	UCameraComponent* Eye = GetOwner()->FindComponentByClass<UCameraComponent>();
	if (Eye == nullptr)
	{
		return;
	}
	FPostProcessSettings& P = Eye->PostProcessSettings;
	if (!bBaseSaved)
	{
		BaseVignette = P.bOverride_VignetteIntensity ? P.VignetteIntensity : 0.4f;
		bBaseSaved = true;
	}
	const bool bOn = Strength > 0.001f;
	P.bOverride_VignetteIntensity = true;
	P.VignetteIntensity = BaseVignette + 1.1f * Strength;
	P.bOverride_ColorSaturation = bOn;
	P.ColorSaturation = FVector4(1.f, 1.f, 1.f, 1.f - 0.45f * Strength);
	P.bOverride_SceneFringeIntensity = bOn;
	P.SceneFringeIntensity = 3.f * Strength;
}

void UTDGasMonitorComponent::SetDeadAir(float OxygenAtMeter, bool bMeter, float InDim)
{
	OxygenThere = OxygenAtMeter;
	bOxygen = bMeter;
	Dim = InDim;
	DeadFor = 0.5f;
}

void UTDGasMonitorComponent::FaintNow(const FText& Why, TFunction<void()> Then)
{
	if (Out != EOut::Awake) { return; }
	Out = EOut::Going;
	OutTime = 0.f;
	WhileOut = MoveTemp(Then);
	if (!Why.IsEmpty()) { Toast(Why, 2.5f); }
	if (const APawn* Body = Cast<APawn>(GetOwner()))
	{
		if (APlayerController* PC = Cast<APlayerController>(Body->GetController())) { PC->SetIgnoreMoveInput(true); }
	}
}

void UTDGasMonitorComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	ACharacter* Body = Cast<ACharacter>(GetOwner());
	if (Body == nullptr || !Body->IsPlayerControlled())
	{
		return;
	}
	const FVector At = Body->GetActorLocation();
	Ppm = ATDGasZone::PpmAtWorld(GetWorld(), At + FVector(0.f, 0.f, EyeHeight));
	const float Read = ATDGasZone::PpmAtWorld(GetWorld(), At + FVector(0.f, 0.f, ChestHeight));
	Lel = FMath::Max(ATDFlammableZone::LelAtWorld(GetWorld(), At + FVector(0.f, 0.f, ChestHeight)),
		ATDFlammableZone::LelAtWorld(GetWorld(), At));
	const float Now = GetWorld()->GetTimeSeconds();

	if (Out != EOut::Awake)
	{
		TickBlackout(DeltaTime);
		return;
	}

	// what you breathe; it clears slowly once you're out of it
	Dose = Ppm > 1.f ? Dose + Ppm * DeltaTime / 60.f : FMath::Max(0.f, Dose - 8.f * DeltaTime);
	if (Ppm < 2.f && Read < 2.f && Body->GetCharacterMovement() != nullptr && Body->GetCharacterMovement()->IsMovingOnGround())
	{
		LastClean = At;
		bHaveClean = true;
	}

	// the nose: rotten eggs, until the gas numbs it
	if (Ppm > 0.3f && !bNumbed && Now - LastWhiff > 60.f)
	{
		LastWhiff = Now;
		Toast(LOCTEXT("Whiff", "Rotten eggs. Sewer gas, lying somewhere low."), 3.5f);
		UE_LOG(LogTemp, Log, TEXT("[TD gas] a whiff: %.1f ppm"), Ppm);
	}
	NumbFor = Ppm > 100.f ? NumbFor + DeltaTime : 0.f;
	if (NumbFor > 1.5f && !bNumbed)
	{
		bNumbed = true;
		Toast(LOCTEXT("Numb", "The smell's gone. The gas has numbed it."), 4.f);
		UE_LOG(LogTemp, Log, TEXT("[TD gas] can't smell it any more: %.0f ppm"), Ppm);
	}
	if (Ppm < 5.f && Dose < 1.f)
	{
		bNumbed = false;
	}

	// dead air
	DeadFor -= DeltaTime;
	if (DeadFor <= 0.f) { OxygenThere = 20.9f; bOxygen = false; Dim = 0.f; }
	Oxygen = FMath::FInterpTo(Oxygen, OxygenThere, DeltaTime, 0.42f);
	ShowsFor -= DeltaTime;
	const int32 DeadAlarm = !bOxygen ? 0 : Oxygen < 18.f ? 2 : Oxygen < 19.5f ? 1 : 0;

	// the detector (H2S in ppm, plus flammable mains gas in % LEL at 10 % / 20 % with no body effects)
	const int32 H2SAlarm = Read >= AlarmHigh ? 2 : Read >= AlarmLow ? 1 : 0;
	const int32 LelAlarm = TD::Mission::Court13::FlammableAlarmLevel(Lel);
	const int32 NewAlarm = FMath::Max3(H2SAlarm, LelAlarm, DeadAlarm);
	if (NewAlarm != Alarm)
	{
		UE_LOG(LogTemp, Log, TEXT("[TD gas] detector %s: %.0f ppm, LEL %.0f %%, oxygen %.1f %%"), NewAlarm == 2 ? TEXT("A2") : NewAlarm == 1 ? TEXT("A1") : TEXT("clear"), Read, Lel, Oxygen);
		Alarm = NewAlarm;
		BeepTimer = 0.f;
	}
	if (Alarm > 0)
	{
		BeepTimer -= DeltaTime;
		if (BeepTimer <= 0.f)
		{
			if (Beep != nullptr)
			{
				UGameplayStatics::PlaySound2D(this, Beep, Alarm == 2 ? 0.9f : 0.65f, Alarm == 2 ? 1.06f : 1.f);
			}
			BeepTimer = Alarm == 2 ? 0.32f : 1.f;
		}
	}
	const bool bShowH2S = Read >= 1.f;
	const bool bShowLel = Lel >= 0.5f;
	const bool bShowDead = bOxygen && (Oxygen < 20.4f || ShowsFor > 0.f);
	ShowReadout(bShowH2S || bShowLel || bShowDead);
	if (ReadoutText.IsValid())
	{
		const bool bFlash = Alarm == 2 && FMath::Fmod(Now, 0.64f) < 0.32f;
		const FText H2SLine = bShowH2S
			? FText::Format(LOCTEXT("Reading", "H2S  {0} ppm{1}"), FText::AsNumber(FMath::RoundToInt(Read)),
				H2SAlarm == 2 ? LOCTEXT("A2", "   ALARM") : H2SAlarm == 1 ? LOCTEXT("A1", "   LOW ALARM") : FText::GetEmpty())
			: FText::GetEmpty();
		const FText LelLine = bShowLel
			? FText::Format(LOCTEXT("LelReading", "LEL {0} %"), FText::AsNumber(FMath::RoundToInt(Lel)))
			: FText::GetEmpty();
		if (bShowDead)
		{
			FNumberFormattingOptions One;
			One.MinimumFractionalDigits = One.MaximumFractionalDigits = 1;
			ReadoutText->SetText(FText::Format(LOCTEXT("OxygenReading", "O2  {0} %{1}"), FText::AsNumber(Oxygen, &One),
				DeadAlarm == 2 ? LOCTEXT("A2Oxygen", "   ALARM") : DeadAlarm == 1 ? LOCTEXT("A1Oxygen", "   LOW ALARM") : FText::GetEmpty()));
		}
		else ReadoutText->SetText((bShowH2S && bShowLel)
			? FText::Format(LOCTEXT("BothReadings", "{0}\n{1}"), H2SLine, LelLine)
			: (bShowH2S ? H2SLine : LelLine));
		ReadoutText->SetColorAndOpacity(Alarm == 0 ? FLinearColor(0.82f, 0.82f, 0.78f, 0.85f)
			: bFlash ? FLinearColor(0.95f, 0.2f, 0.12f, 1.f) : FLinearColor(0.95f, 0.72f, 0.2f, 1.f));
	}

	// the eyes, and the dark coming in as the dose builds
	const double FromSmell = FMath::Max<double>(FMath::GetMappedRangeValueClamped(FVector2D(40.f, 300.f), FVector2D(0.f, 0.55f), Ppm),
		FMath::GetMappedRangeValueClamped(FVector2D(0.3f, 1.f), FVector2D(0.f, 0.9f), Dose / BlackoutDose));
	const float Target = static_cast<float>(FMath::Max<double>(FromSmell, 1.15 * Dim));
	Eyes = FMath::FInterpTo(Eyes, Target, DeltaTime, Dim > 0.f ? 4.f : 1.5f);
	ApplyEyes(Eyes);

	if (Dose >= BlackoutDose)
	{
		Out = EOut::Going;
		OutTime = 0.f;
		Toast(LOCTEXT("Going", "Your legs go."), 2.5f);
		UE_LOG(LogTemp, Log, TEXT("[TD gas] blacking out: dose %.0f ppm-min at %.0f ppm"), Dose, Ppm);
		if (APlayerController* PC = Cast<APlayerController>(Body->GetController()))
		{
			PC->SetIgnoreMoveInput(true);
		}
	}
}

void UTDGasMonitorComponent::TickBlackout(float DeltaTime)
{
	ACharacter* Body = Cast<ACharacter>(GetOwner());
	OutTime += DeltaTime;
	if (!Black.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		SAssignNew(Black, SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.f));
		GEngine->GameViewport->AddViewportWidgetContent(Black.ToSharedRef(), 90);
	}
	float A = 1.f;
	if (Out == EOut::Going)
	{
		A = FMath::Clamp(OutTime / GoingSeconds, 0.f, 1.f);
		ApplyEyes(FMath::Max(Eyes, A));
		if (OutTime >= GoingSeconds)
		{
			Out = EOut::Out;
			OutTime = 0.f;
			// off the gas: the last camp, or failing that the last clean air you stood in
			UTDGameInstance* GI = Cast<UTDGameInstance>(UGameplayStatics::GetGameInstance(this));
			const bool bOwn = static_cast<bool>(WhileOut);
			if (bOwn) { WhileOut(); }
			const bool bCamp = !bOwn && GI != nullptr && GI->WakeAtCamp(Body);
			if (!bOwn && !bCamp && bHaveClean)
			{
				Body->SetActorLocation(LastClean, false, nullptr, ETeleportType::TeleportPhysics);
			}
			Dose = 0.f;
			bNumbed = false;
			Alarm = 0;
			ShowReadout(false);
			UE_LOG(LogTemp, Log, TEXT("[TD gas] out cold; came to at %s"), bCamp ? TEXT("the camp") : TEXT("the last clean air"));
		}
	}
	else if (Out == EOut::Out)
	{
		if (OutTime >= OutSeconds)
		{
			Out = EOut::Waking;
			OutTime = 0.f;
			if (!WhileOut) { Toast(LOCTEXT("Waking", "You come to. Your head is splitting."), 4.f); }
			WhileOut = nullptr;
		}
	}
	else if (Out == EOut::Waking)
	{
		A = 1.f - FMath::Clamp(OutTime / WakingSeconds, 0.f, 1.f);
		Eyes = FMath::Min(Eyes, A);
		ApplyEyes(Eyes);
		if (OutTime >= WakingSeconds)
		{
			Out = EOut::Awake;
			if (APlayerController* PC = Cast<APlayerController>(Body->GetController()))
			{
				PC->SetIgnoreMoveInput(false);
			}
			if (Black.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
			{
				GEngine->GameViewport->RemoveViewportWidgetContent(Black.ToSharedRef());
			}
			Black.Reset();
			return;
		}
	}
	if (Black.IsValid())
	{
		Black->SetBorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, A));
	}
}

#undef LOCTEXT_NAMESPACE
