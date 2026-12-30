#include "Mission/TDMissionBridge.h"

#include "Body/TDHeadMotionComponent.h"
#include "Cast/TDFearSubsystem.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Mission/TDCollapse.h"
#include "Mission/TDMissionSpot.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundBase.h"
#include "UI/TDGameInstance.h"
#include "World/TDNightLevel.h"

ATDMissionBridge::ATDMissionBridge()
{
	PrimaryActorTick.bCanEverTick = true;
	RumbleSound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Graybridge/S_TD_GB_Rumble.S_TD_GB_Rumble")));
	CableHumSound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Graybridge/S_TD_GB_CableHum.S_TD_GB_CableHum")));
}

void ATDMissionBridge::BeginPlay()
{
	Super::BeginPlay();
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It)
	{
		It->bShowReadout = false;
	}
	FindBeacons();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.1 the bridge job: %d beacon light(s), %d beacon lens(es)"), BeaconLights.Num(), BeaconGlow.Num());
}

void ATDMissionBridge::FindBeacons()
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(TEXT("TD_Beacon")))
		{
			continue;
		}
		if (ULightComponent* Light = It->FindComponentByClass<ULightComponent>())
		{
			BeaconLights.Add(Light);
		}
		else if (UStaticMeshComponent* Mesh = It->FindComponentByClass<UStaticMeshComponent>())
		{
			if (UMaterialInstanceDynamic* Mid = Mesh->CreateDynamicMaterialInstance(0))
			{
				BeaconGlow.Add(Mid);
			}
		}
	}
}

void ATDMissionBridge::FindBlackout()
{
	PowerLights.Reset();
	PowerLightsFull.Reset();
	PowerActors.Reset();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(TEXT("TD_Blackout")))
		{
			continue;
		}
		TInlineComponentArray<ULightComponent*> Lights(*It);
		for (ULightComponent* Light : Lights)
		{
			PowerLights.Add(Light);
			PowerLightsFull.Add(Light->Intensity);
		}
		if (Lights.Num() == 0)
		{
			PowerActors.Add(*It);
		}
	}
	for (TActorIterator<ATDNightLevel> It(GetWorld()); It; ++It)
	{
		Night = *It;
		break;
	}
}

void ATDMissionBridge::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// the van's light bar: two quick flashes, then dark, every 1.2 s
	const float Phase = FMath::Fmod(GetWorld()->GetTimeSeconds(), 1.2f);
	const bool bFlash = Phase < 0.07f || (Phase > 0.16f && Phase < 0.23f);
	if (bFlash != bBeaconOn)
	{
		bBeaconOn = bFlash;
		if (bFlash && !bBeaconNoted)
		{
			bBeaconNoted = true;
			UE_LOG(LogTemp, Display, TEXT("[TD mission] the van's beacon flashes: %d light(s) at %.0f, %d lens(es)"), BeaconLights.Num(), BeaconIntensity, BeaconGlow.Num());
		}
		for (ULightComponent* Light : BeaconLights)
		{
			if (IsValid(Light))
			{
				Light->SetIntensity(bFlash ? BeaconIntensity : 0.f);
			}
		}
		for (UMaterialInstanceDynamic* Mid : BeaconGlow)
		{
			if (IsValid(Mid))
			{
				Mid->SetScalarParameterValue(TEXT("Glow"), bFlash ? 60.f : 0.3f);
			}
		}
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* Pawn = PC != nullptr ? PC->GetPawn() : nullptr;
	if (CollapseSeconds >= 0.0)
	{
		TickCollapse(DeltaSeconds, Pawn);
	}
	if (Pawn == nullptr)
	{
		return;
	}
	if (!bLampSet)
	{
		// Eli is checking bolts by lamplight: the job starts with the head lamp on white
		bLampSet = true;
		if (UTDHeadLampComponent* Lamp = Pawn->FindComponentByClass<UTDHeadLampComponent>())
		{
			Lamp->SetMode(TD::Gear::LampMode::White);
			UE_LOG(LogTemp, Display, TEXT("[TD mission] head lamp on white for the bolts"));
		}
	}
	const UTDRopeComponent* Rope = Pawn->FindComponentByClass<UTDRopeComponent>();
	TD::Mission::Input11 In;
	In.bOnRope = Rope != nullptr && Rope->IsClippedIn();
	In.bOnAscenders = In.bOnRope && Rope->IsOnAscenders();
	// the walkway is at Tuning11::DeckZ (30 m): measure from the level's deck
	In.HarnessZ = 30.0 + (Pawn->GetActorLocation().Z - DeckZCm) / 100.0;
	for (const TD::Mission::Cue& Cue : Logic.Tick(DeltaSeconds, In))
	{
		Act(Cue, Pawn);
	}
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.1 step: %s (harness %.1f m)"), UTF8_TO_TCHAR(TD::Mission::StepName(LastStep)), In.HarnessZ);
	}
	if (bOver && !In.bOnRope)
	{
		bOver = false;
		if (ATDMissionSpot* Van = FindVan())
		{
			Van->SetEnabled(true);
			UE_LOG(LogTemp, Display, TEXT("[TD mission] off the rope: the van waits (%s)"), *Van->OpenLevel);
		}
		else
		{
			UE_LOG(LogTemp, Display, TEXT("[TD mission] off the rope; no van to get into in this level"));
		}
	}
}

ATDMissionSpot* ATDMissionBridge::FindVan() const
{
	for (TActorIterator<ATDMissionSpot> It(GetWorld()); It; ++It)
	{
		if (It->SpotId == FName(TEXT("Truck")) || It->SpotId == FName(TEXT("Van")))
		{
			return *It;
		}
	}
	return nullptr;
}

void ATDMissionBridge::Collapse()
{
	if (USoundBase* Rumble = RumbleSound.LoadSynchronous())
	{
		UGameplayStatics::PlaySound2D(this, Rumble, 1.f);
	}
	if (USoundBase* Hum = CableHumSound.LoadSynchronous())
	{
		UGameplayStatics::PlaySound2D(this, Hum, 0.8f);
	}
	SetBlackout(0.f);   // TD_M11 collapse a second time: the lamps are found lit
	FindBlackout();
	CollapseSeconds = 0.0;
	Swung = 0.0;
	const APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0);
	HungAt = Pawn != nullptr ? Pawn->GetActorLocation() : FVector::ZeroVector;
	UTDFearSubsystem::ReportScare(this, HungAt, 1.f, 0.f);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2:14 a.m.: the rumble, the cables; Low Bank's power goes (%d lamps, %d lit things)"),
		PowerLights.Num(), PowerActors.Num());
}

void ATDMissionBridge::TickCollapse(float DeltaSeconds, APawn* Pawn)
{
	CollapseSeconds += DeltaSeconds;
	const TD::Mission::CollapseNow Now = TD::Mission::CollapseAt(CollapseSeconds);
	SetBlackout(static_cast<float>(Now.Blackout));
	if (Pawn != nullptr)
	{
		UTDHeadMotionComponent* Head = Pawn->FindComponentByClass<UTDHeadMotionComponent>();
		if (Head != nullptr)
		{
			Head->SetTremor(FRotator(Now.Pitch, Now.Yaw, Now.Roll), FVector2D(Now.Right, Now.Up));
		}
		if (UTDRopeComponent* Rope = Pawn->FindComponentByClass<UTDRopeComponent>())
		{
			// swinging moves the view too: whoever turned the head motion down gets less of it, never more than this
			const float Share = Head != nullptr ? FMath::Min(1.f, Head->GetMotionScale()) : 1.f;
			Rope->SetExternalForce(RopePush * (Now.Push * Share));
		}
		Swung = FMath::Max(Swung, FVector::Dist2D(Pawn->GetActorLocation(), HungAt));
	}
	if (CollapseSeconds >= TD::Mission::CollapseEnd())
	{
		CollapseSeconds = -1.0;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] the bridge is still again: Eli swung %.0f cm"), Swung);
	}
}

void ATDMissionBridge::SetBlackout(float Blackout)
{
	if (Blackout == BlackoutNow)
	{
		return;
	}
	BlackoutNow = Blackout;
	if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
	{
		Game->SetBlackout(Blackout);   // the city's windows
	}
	if (ATDNightLevel* Mine = Night.Get())
	{
		Mine->Blackout = Blackout;     // or they would come back when the night sets its weather again
	}
	for (int32 I = 0; I < PowerLights.Num(); ++I)
	{
		if (IsValid(PowerLights[I]))
		{
			PowerLights[I]->SetIntensity(PowerLightsFull[I] * (1.f - Blackout));
			PowerLights[I]->SetVisibility(Blackout < 1.f);
		}
	}
	for (AActor* Lit : PowerActors)
	{
		if (IsValid(Lit))
		{
			Lit->SetActorHiddenInGame(Blackout > 0.5f);
		}
	}
	if (Blackout >= 1.f)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD mission] Low Bank is dark"));
	}
}

void ATDMissionBridge::Act(const TD::Mission::Cue& Cue, APawn* Pawn)
{
	using TD::Mission::CueKind;
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case CueKind::Radio:
		if (UTDRadioComponent* Radio = Pawn->FindComponentByClass<UTDRadioComponent>())
		{
			const bool bOk = Radio->Say(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] radio %s%s"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case CueKind::Prompt:
	{
		// worded for what the player last used: the rope harness knows
		bool bPad = false;
		for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It)
		{
			bPad = It->IsUsingPad();
			break;
		}
		const FString Shown = bPad && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (UTDInteractionComponent* Hud = Pawn->FindComponentByClass<UTDInteractionComponent>())
		{
			Hud->ShowToast(FText::FromString(Shown), 6.f);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *Shown);
		break;
	}
	case CueKind::Collapse:
		Collapse();
		break;
	case CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.1 done"));
		bOver = true;
		break;
	}
}
