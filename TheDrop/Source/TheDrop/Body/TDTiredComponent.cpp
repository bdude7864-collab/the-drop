// THE DROP - see TDTiredComponent.h.
#include "Body/TDTiredComponent.h"

#include "Body/TDColdComponent.h"
#include "Body/TDGasMonitorComponent.h"
#include "Body/TDHeadMotionComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Body/TDNerveComponent.h"
#include "Camp/TDCamp.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PostProcessComponent.h"
#include "Creature/TDGlim.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "Gear/TDPistolComponent.h"
#include "Interaction/TDInteractionComponent.h"
#include "Inventory/TDCraftingComponent.h"
#include "Inventory/TDThrownLight.h"
#include "Inventory/TDWorkbenchActor.h"
#include "Playtest/TDPlaytestLogComponent.h"
#include "Rope/TDRiggingComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Settings/TDSettings.h"
#include "TDCharacter.h"
#include "UI/STDEyelidsOverlay.h"
#include "UI/TDGameInstance.h"
#include "UObject/UnrealType.h"
#include "World/TDFlammableZone.h"

#define LOCTEXT_NAMESPACE "TDTired"

UTDTiredComponent::UTDTiredComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UTDTiredComponent::BeginPlay()
{
	Super::BeginPlay();
	Chill = GetOwner() != nullptr ? GetOwner()->FindComponentByClass<UTDColdComponent>() : nullptr;
	// From one mission into the next he stays as he was; the first one begins a fresh night.
	const UTDGameInstance* Game = GetWorld() != nullptr ? GetWorld()->GetGameInstance<UTDGameInstance>() : nullptr;
	if (Game != nullptr && Game->KeptTired.IsSet() && !GetWorld()->GetMapName().Contains(TEXT("Graybridge")))
	{
		Tired.Load(Game->KeptTired.GetValue());
		UE_LOG(LogTemp, Display, TEXT("[TD tired] as before: %s"), *Describe());
	}
}

void UTDTiredComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (bSleeping)
	{
		if (!bSleepTimeApplied && SleepHoursPending > 0.0)
		{
			bSleepTimeApplied = true;
			ApplySkippedSleepHours(SleepHoursPending);
		}
		FinishSleep();
	}
	TearDownVisuals();

	const ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	UTDGameInstance* Game = GetWorld() != nullptr ? GetWorld()->GetGameInstance<UTDGameInstance>() : nullptr;
	if (Game != nullptr && Who != nullptr && (EndPlayReason == EEndPlayReason::LevelTransition || EndPlayReason == EEndPlayReason::Destroyed))
	{
		Game->KeptTired = Tired.Save();
	}
	Super::EndPlay(EndPlayReason);
}

void UTDTiredComponent::EnsureVisuals()
{
	AActor* Owner = GetOwner();
	const APawn* Pawn = Cast<APawn>(Owner);
	if (Pawn == nullptr || !Pawn->IsLocallyControlled())
	{
		return;
	}
	if (!EyelidsOverlay.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		SAssignNew(EyelidsOverlay, STDEyelidsOverlay);
		// ZOrder 4 sits just beneath STDInteractOverlay (5) so prompts never blur or hide during a blink.
		GEngine->GameViewport->AddViewportWidgetContent(EyelidsOverlay.ToSharedRef(), 4);
	}
	if (BlurPostProcess == nullptr && Owner != nullptr && Owner->GetRootComponent() != nullptr)
	{
		BlurPostProcess = NewObject<UPostProcessComponent>(Owner, TEXT("TDTiredEyesDOF"));
		BlurPostProcess->SetupAttachment(Owner->GetRootComponent());
		BlurPostProcess->bUnbound = true;
		BlurPostProcess->Priority = 200.f;
		BlurPostProcess->BlendWeight = 0.f;
		FPostProcessSettings& S = BlurPostProcess->Settings;
		S.bOverride_DepthOfFieldEnabled = true;
		S.DepthOfFieldEnabled = false;
		S.bOverride_DepthOfFieldFocalDistance = true;
		S.DepthOfFieldFocalDistance = 200.f;
		S.bOverride_DepthOfFieldFstop = true;
		S.DepthOfFieldFstop = 16.f;
		S.bOverride_DepthOfFieldSensorWidth = true;
		S.DepthOfFieldSensorWidth = 120.f;
		BlurPostProcess->RegisterComponent();
	}
}

void UTDTiredComponent::TearDownVisuals()
{
	if (EyelidsOverlay.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(EyelidsOverlay.ToSharedRef());
	}
	EyelidsOverlay.Reset();
	if (BlurPostProcess != nullptr)
	{
		BlurPostProcess->BlendWeight = 0.f;
	}
}

bool UTDTiredComponent::DoesMissionAllowSleep() const
{
	const UWorld* World = GetWorld();
	if (World == nullptr)
	{
		return false;
	}
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* Actor = *It;
		if (Actor == nullptr)
		{
			continue;
		}
		if (const FBoolProperty* Prop = FindFProperty<FBoolProperty>(Actor->GetClass(), TEXT("bMaySleep")))
		{
			if (!Prop->GetPropertyValue_InContainer(Actor))
			{
				return false;
			}
		}
	}
	return true;
}

TD::Body::SleepSituation UTDTiredComponent::GatherSleepSituation() const
{
	TD::Body::SleepSituation Sit;
	Sit.AwakeHours = Tired.GetAwakeHours();
	Sit.Sleepiness = Tired.GetSleepiness();

	const ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	const UWorld* World = GetWorld();
	if (Who == nullptr || World == nullptr)
	{
		Sit.bSafeOnFeet = false;
		return Sit;
	}

	const bool bAlive = Who->Injury == nullptr || !Who->Injury->IsDead();
	const bool bOnRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const bool bFalling = Who->GetCharacterMovement() != nullptr && Who->GetCharacterMovement()->IsFalling();
	Sit.bSafeOnFeet = !bSleeping && bAlive && !bOnRope && !bFalling && !Who->IsMantling();
	Sit.bMissionAllows = DoesMissionAllowSleep();
	Sit.Fear = Who->Nerves != nullptr ? static_cast<double>(Who->Nerves->GetLevel()) : 0.0;

	double NearestMetres = 1e9;
	const FVector MyLoc = Who->GetActorLocation();
	for (TActorIterator<ATDGlim> It(World); It; ++It)
	{
		// Undisturbed Glims drift in Roam; white light or a shot wakes them (Drawn, Hunt, Search, Strike, Recoil, Withdraw).
		if (It->GetState() != TD::Creature::GlimState::Roam)
		{
			const double Metres = FVector::Dist(It->GetActorLocation(), MyLoc) / 100.0;
			if (Metres < NearestMetres)
			{
				NearestMetres = Metres;
			}
		}
	}
	Sit.NearestAwakeGlimMetres = NearestMetres;
	return Sit;
}

bool UTDTiredComponent::CanSleep(TD::Body::SleepRefusal* OutWhy) const
{
	return TD::Body::MaySleep(GatherSleepSituation(), OutWhy);
}

bool UTDTiredComponent::StartSleep(const ATDCamp* AtCamp)
{
	TD::Body::SleepRefusal Why = TD::Body::SleepRefusal::None;
	if (!CanSleep(&Why))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD sleep] refused: %s (%s)"), UTF8_TO_TCHAR(TD::Body::SleepRefusalText(Why)), *Describe());
		return false;
	}
	ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	UWorld* World = GetWorld();
	if (Who == nullptr || World == nullptr)
	{
		return false;
	}

	EnsureVisuals();
	SleepHoursPending = TD::Body::SleepHoursFor(Tired.GetAwakeHours(), Tired.GetSleepiness());
	SleepCaption = FText::FromString(UTF8_TO_TCHAR(TD::Body::FormatSleepHoursLine(SleepHoursPending).c_str()));
	SleepElapsed = 0.f;
	bSleeping = true;
	bSleepTimeApplied = false;
	SleepCamp = AtCamp;

	if (Who->Crafting != nullptr && Who->Crafting->IsOpen())
	{
		Who->Crafting->Close();
	}
	for (TActorIterator<ATDWorkbench> It(World); It; ++It)
	{
		if (It->IsOpen())
		{
			It->Close();
		}
	}
	if (Who->Interaction != nullptr)
	{
		Who->Interaction->StopHold(true);
		Who->Interaction->SetScreenShown(false);
	}
	if (Who->GetCharacterMovement() != nullptr)
	{
		Who->GetCharacterMovement()->StopMovementImmediately();
	}
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
	{
		PC->SetIgnoreMoveInput(true);
		PC->SetIgnoreLookInput(true);
	}
	if (Who->HeadLamp != nullptr)
	{
		Who->HeadLamp->SetSuppressedForSleep(true);
	}
	if (Who->PlaytestLog != nullptr)
	{
		Who->PlaytestLog->Mark(TEXT("sleep_start"), SleepCaption.ToString());
	}

	UE_LOG(LogTemp, Display, TEXT("[TD sleep] sleeping %.1f h (%s); before: %s"),
		SleepHoursPending, *SleepCaption.ToString(), *Describe());
	return true;
}

bool UTDTiredComponent::TrySleepFromConsole()
{
	const ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	const UWorld* World = GetWorld();
	const ATDCamp* NearestCamp = nullptr;
	if (Who != nullptr && World != nullptr)
	{
		float BestDist = 600.f;
		for (TActorIterator<ATDCamp> It(World); It; ++It)
		{
			const float D = static_cast<float>(FVector::Dist(It->GetActorLocation(), Who->GetActorLocation()));
			if (D < BestDist)
			{
				BestDist = D;
				NearestCamp = *It;
			}
		}
	}
	return StartSleep(NearestCamp);
}

void UTDTiredComponent::TriggerBlinkNow()
{
	const ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	const float Scale = (Who != nullptr && Who->HeadMotion != nullptr)
		? Who->HeadMotion->GetMotionScale()
		: static_cast<float>(FTDSettings::Get().HeadMotion);
	Eyes.TriggerBlinkNow(Tired.GetBlur() * Scale);
}

void UTDTiredComponent::ApplySkippedSleepHours(double Hours)
{
	ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	UWorld* World = GetWorld();

	Tired.Pass(Hours, true);
	if (Tired.GetSleepiness() <= 0.01)
	{
		// Clear stale pre-sleep drowsiness remarks; keep hunger or thirst if sleep crossed a threshold.
		TD::Body::TiredNews Pending = TD::Body::TiredNews::Spent;
		TArray<TD::Body::TiredNews> Kept;
		while (Tired.TakeNews(Pending))
		{
			if (Pending != TD::Body::TiredNews::Sleepy && Pending != TD::Body::TiredNews::Spent)
			{
				Kept.Add(Pending);
			}
		}
		for (TD::Body::TiredNews K : Kept)
		{
			if (K == TD::Body::TiredNews::Thirsty)
			{
				Speak(LOCTEXT("ThirstyWake", "ELI: Mouth's dry. Kettle's right here."), TEXT("thirsty"));
			}
			else if (K == TD::Body::TiredNews::Hungry)
			{
				Speak(LOCTEXT("HungryWake", "ELI: Could use something hot before I go on."), TEXT("hungry"));
			}
		}
	}
	Eyes.Reset();

	if (Chill != nullptr)
	{
		Chill->PassAtCamp(Hours);
	}
	if (Who != nullptr)
	{
		if (Who->Gas != nullptr)
		{
			Who->Gas->ClearAfterSleep();
		}
		if (Who->Nerves != nullptr)
		{
			Who->Nerves->CalmAfterSleep();
		}
		if (Who->Injury != nullptr)
		{
			Who->Injury->ClearWinded();
		}
	}

	const float SkippedSeconds = static_cast<float>(Hours * 3600.0);
	if (World != nullptr && SkippedSeconds > 0.f)
	{
		TArray<ATDThrownLight*> Lights;
		ATDThrownLight::GetLights(World, Lights);
		for (ATDThrownLight* L : Lights)
		{
			if (L != nullptr)
			{
				L->Tick(SkippedSeconds);
			}
		}
		for (TActorIterator<ATDFlammableZone> It(World); It; ++It)
		{
			if (It->FollowZone.IsNone())
			{
				It->Tick(SkippedSeconds);
			}
		}
	}

	if (UTDGameInstance* GI = World != nullptr ? World->GetGameInstance<UTDGameInstance>() : nullptr)
	{
		const ATDCamp* Camp = SleepCamp.Get();
		if (Camp == nullptr && Who != nullptr)
		{
			float BestDist = 600.f;
			for (TActorIterator<ATDCamp> It(World); It; ++It)
			{
				const float D = static_cast<float>(FVector::Dist(It->GetActorLocation(), Who->GetActorLocation()));
				if (D < BestDist)
				{
					BestDist = D;
					Camp = *It;
				}
			}
		}
		GI->KeptTired = Tired.Save();
		GI->SaveAtCamp(Camp, Who);
	}

	UE_LOG(LogTemp, Display, TEXT("[TD sleep] woke after %.1f h: %s"), Hours, *Describe());
}

void UTDTiredComponent::FinishSleep()
{
	bSleeping = false;
	LastLidClosure = 0.f;
	if (EyelidsOverlay.IsValid())
	{
		EyelidsOverlay->SetClosure(0.f);
		EyelidsOverlay->SetSleepLine(FText::GetEmpty(), 0.f);
	}
	UWorld* World = GetWorld();
	if (UTDGameInstance* GI = World != nullptr ? World->GetGameInstance<UTDGameInstance>() : nullptr)
	{
		GI->SetSleepAudioMuffle(0.f);
	}
	ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	if (Who != nullptr)
	{
		if (Who->Nerves != nullptr)
		{
			Who->Nerves->SetSleepBreath(0.f, false);
		}
		if (Who->HeadLamp != nullptr)
		{
			Who->HeadLamp->SetSuppressedForSleep(false);
		}
		if (Who->Interaction != nullptr)
		{
			Who->Interaction->SetScreenShown(true);
		}
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			PC->SetIgnoreMoveInput(false);
			PC->SetIgnoreLookInput(false);
		}
	}
}

void UTDTiredComponent::TickSleep(float DeltaTime)
{
	EnsureVisuals();
	SleepElapsed += FMath::Max(0.f, DeltaTime);

	const float Closure = static_cast<float>(TD::Body::SleepLidClosureAt(SleepElapsed));
	const float CaptionOpacity = static_cast<float>(TD::Body::SleepCaptionOpacityAt(SleepElapsed));
	const float Muffle = static_cast<float>(TD::Body::SleepMuffleAt(SleepElapsed));
	LastLidClosure = Closure;

	if (EyelidsOverlay.IsValid())
	{
		EyelidsOverlay->SetClosure(Closure);
		EyelidsOverlay->SetSleepLine(SleepCaption, CaptionOpacity);
	}
	if (UTDGameInstance* GI = GetWorld() != nullptr ? GetWorld()->GetGameInstance<UTDGameInstance>() : nullptr)
	{
		GI->SetSleepAudioMuffle(Muffle);
	}
	if (ATDCharacter* Who = Cast<ATDCharacter>(GetOwner()))
	{
		if (Who->Nerves != nullptr)
		{
			const float BreathSlow = SleepElapsed < 4.3f ? FMath::Clamp(SleepElapsed / 4.3f, 0.f, 1.f) : 0.f;
			Who->Nerves->SetSleepBreath(BreathSlow, Closure > 0.35f);
		}
	}

	// Apply skipped hours halfway through the 3 s blackout so DoF blur clears before his eyes open.
	if (!bSleepTimeApplied && SleepElapsed >= static_cast<float>(TD::Body::SleepCloseSeconds + TD::Body::SleepBlackSeconds * 0.5))
	{
		bSleepTimeApplied = true;
		ApplySkippedSleepHours(SleepHoursPending);
	}

	// Soften the world slightly as heavy lids close and open.
	if (BlurPostProcess != nullptr)
	{
		const float DrowsyBlur = FMath::Max(static_cast<float>(Tired.GetBlur()), 0.45f * FMath::Sin(Closure * PI));
		if (DrowsyBlur > 0.01f && Closure < 0.995f)
		{
			BlurPostProcess->BlendWeight = 1.f;
			BlurPostProcess->Settings.DepthOfFieldEnabled = true;
			BlurPostProcess->Settings.DepthOfFieldFocalDistance = 180.f;
			BlurPostProcess->Settings.DepthOfFieldSensorWidth = 120.f;
			BlurPostProcess->Settings.DepthOfFieldFstop = FMath::Clamp(19.2f / FMath::Max(13.5f * DrowsyBlur, 0.4f), 1.2f, 32.f);
		}
		else
		{
			BlurPostProcess->BlendWeight = 0.f;
			BlurPostProcess->Settings.DepthOfFieldEnabled = false;
		}
	}

	if (SleepElapsed >= static_cast<float>(TD::Body::SleepTotalSeconds))
	{
		FinishSleep();
	}
}

void UTDTiredComponent::TickEyes(float DeltaTime)
{
	const ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	const UWorld* World = GetWorld();
	if (Who == nullptr || World == nullptr)
	{
		return;
	}
	EnsureVisuals();

	const APlayerController* PC = Cast<APlayerController>(Who->GetController());
	const bool bFirstPersonView = PC != nullptr && PC->PlayerCameraManager != nullptr && PC->GetViewTarget() == Who;
	if (!bFirstPersonView)
	{
		LastEffectiveBlur = 0.f;
		LastLidClosure = 0.f;
		if (EyelidsOverlay.IsValid())
		{
			EyelidsOverlay->SetClosure(0.f);
			EyelidsOverlay->SetSleepLine(FText::GetEmpty(), 0.f);
		}
		if (BlurPostProcess != nullptr)
		{
			BlurPostProcess->BlendWeight = 0.f;
			BlurPostProcess->Settings.DepthOfFieldEnabled = false;
		}
		return;
	}

	const float MotionScale = Who->HeadMotion != nullptr
		? Who->HeadMotion->GetMotionScale()
		: static_cast<float>(FTDSettings::Get().HeadMotion);

	const bool bOffRopeFalling = (Who->GetCharacterMovement() != nullptr && Who->GetCharacterMovement()->IsFalling())
		&& (Who->Rope == nullptr || !Who->Rope->IsClippedIn());
	const bool bRopeSlackFalling = Who->Rope != nullptr && Who->Rope->IsClippedIn()
		&& Who->Rope->GetSolver().IsSlack() && Who->Rope->GetSolver().GetVelocity().Z < -1.0;

	TD::Body::EyeInput In;
	In.RawBlur = Tired.GetBlur();
	In.MotionScale = MotionScale;
	In.bFalling = bOffRopeFalling || bRopeSlackFalling;
	In.bClimbingEdge = Who->IsMantling()
		|| (Who->Rigging != nullptr && Who->Rigging->IsRigging() && Who->Rigging->GetTask() == ETDRigTask::LipUp);
	In.bAiming = Who->Pistol != nullptr && Who->Pistol->IsDrawn();

	const TD::Body::EyeOutput Out = Eyes.Tick(DeltaTime, In);
	LastEffectiveBlur = static_cast<float>(Out.EffectiveBlur);
	LastLidClosure = static_cast<float>(Out.LidClosure);

	if (EyelidsOverlay.IsValid())
	{
		EyelidsOverlay->SetClosure(LastLidClosure);
		EyelidsOverlay->SetSleepLine(FText::GetEmpty(), 0.f);
	}

	if (BlurPostProcess != nullptr)
	{
		if (LastEffectiveBlur <= 0.005f)
		{
			BlurPostProcess->BlendWeight = 0.f;
			BlurPostProcess->Settings.DepthOfFieldEnabled = false;
		}
		else
		{
			// Keep close work (hands, rope, bolts, anchors within ~2.2 m) in sharp focus while distant shapes go soft.
			FocusTraceLeft -= DeltaTime;
			if (FocusTraceLeft <= 0.f)
			{
				FocusTraceLeft = 0.2f;
				const FVector Start = PC->PlayerCameraManager->GetCameraLocation();
				const FVector Dir = PC->PlayerCameraManager->GetCameraRotation().Vector();
				FCollisionQueryParams Params(SCENE_QUERY_STAT(TDTiredFocus), false, Who);
				FHitResult Hit;
				if (World->LineTraceSingleByChannel(Hit, Start, Start + Dir * 220.f, ECC_Visibility, Params))
				{
					TargetFocusCm = FMath::Clamp(Hit.Distance, 85.f, 220.f);
				}
				else
				{
					TargetFocusCm = 200.f;
				}
			}
			FocusDistanceCm = FMath::FInterpTo(FocusDistanceCm, TargetFocusCm, DeltaTime, 8.f);

			const float CurvedBlur = FMath::Pow(FMath::Clamp(LastEffectiveBlur, 0.f, 1.f), 0.45f);
			const float DesiredCoC1280 = 12.6f * CurvedBlur + (Out.bBlinking ? 2.5f * LastLidClosure : 0.f);
			constexpr float SensorMm = 120.f;
			const float FocusMm = FMath::Max(FocusDistanceCm * 10.f, 500.f);
			const float Fstop = FMath::Clamp((1280.f * 0.25f * SensorMm) / (FocusMm * FMath::Max(DesiredCoC1280, 0.35f)), 1.2f, 32.0f);

			BlurPostProcess->BlendWeight = 1.f;
			BlurPostProcess->Settings.DepthOfFieldEnabled = true;
			BlurPostProcess->Settings.DepthOfFieldSensorWidth = SensorMm;
			BlurPostProcess->Settings.DepthOfFieldFocalDistance = FocusDistanceCm;
			BlurPostProcess->Settings.DepthOfFieldFstop = Fstop;
		}
	}
}

void UTDTiredComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (bSleeping)
	{
		TickSleep(DeltaTime);
		return;
	}

	const ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	if (Who == nullptr || Chill == nullptr)
	{
		return;
	}
	TD::Body::TiredWork Work;
	Work.Effort = Chill->GetEffort();
	Work.LoadKg = LoadKg;
	Work.bSitting = Work.Effort < 0.04 && Who->bIsCrouched;
	Tired.Tick(DeltaTime, Work);

	const bool bCamp = Chill->IsAtCamp();
	if (bCamp)
	{
		if (!bAtCamp && FMath::Max(Tired.GetThirst(), Tired.GetHunger()) > 0.3)
		{
			Speak(LOCTEXT("Tea", "ELI: Tea first. Then down."), TEXT("tea"));
		}
		const double Share = DeltaTime / FMath::Max(MealSeconds, 1.f);
		Tired.Eat(Share);
		Tired.Drink(Share);
	}
	bAtCamp = bCamp;

	TD::Body::TiredNews News = TD::Body::TiredNews::Spent;
	if (Tired.TakeNews(News))
	{
		switch (News)
		{
		case TD::Body::TiredNews::Spent: Speak(LOCTEXT("Spent", "ELI: Give me a second."), TEXT("spent")); break;
		case TD::Body::TiredNews::Thirsty: Speak(LOCTEXT("Thirsty", "ELI: I need something to drink."), TEXT("thirsty")); break;
		case TD::Body::TiredNews::Hungry: Speak(LOCTEXT("Hungry", "ELI: Should have eaten something."), TEXT("hungry")); break;
		default: Speak(LOCTEXT("Sleepy", "ELI: Can't keep my eyes open."), TEXT("sleepy")); break;
		}
	}

	TickEyes(DeltaTime);
}

void UTDTiredComponent::Speak(const FText& Line, const TCHAR* Mark) const
{
	const ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	UE_LOG(LogTemp, Display, TEXT("[TD tired] %s: %s"), Mark, *Describe());
	if (Who != nullptr && Who->Interaction != nullptr)
	{
		Who->Interaction->ShowToast(Line, 3.5f);
	}
	if (Who != nullptr && Who->PlaytestLog != nullptr)
	{
		Who->PlaytestLog->Mark(TEXT("tired"), Mark);
	}
}

void UTDTiredComponent::Set(float Breath, float AwakeHours, float Hunger, float Thirst)
{
	TD::Body::TiredSave To;
	To.Breath = Breath;
	To.AwakeHours = AwakeHours;
	To.Hunger = Hunger;
	To.Thirst = Thirst;
	Tired.Load(To);
}

FString UTDTiredComponent::Describe() const
{
	return FString::Printf(TEXT("breath %.2f of %.2f%s, breathes %.2f, climbs at %.0f %%, hands take %.2f times as long, blur %.2f (scaled %.2f); awake %.1f h, sleepiness %.2f, hunger %.2f, thirst %.2f"),
		Tired.GetBreath(), Tired.GetMost(), Tired.IsSpent() ? TEXT(" (spent)") : TEXT(""), Tired.GetBreathing(), 100.0 * Tired.GetClimbSpeed(),
		Tired.GetHandTime(), Tired.GetBlur(), LastEffectiveBlur, Tired.GetAwakeHours(), Tired.GetSleepiness(), Tired.GetHunger(), Tired.GetThirst());
}

#undef LOCTEXT_NAMESPACE
