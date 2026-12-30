// THE DROP - rescue call-out and silent listening. See TDCallOutComponent.h.
#include "Mission/TDCallOutComponent.h"

#include "Body/TDFootstepComponent.h"
#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Engine/DataTable.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Mission/TDCallPoint.h"
#include "Mission/TDMission13.h"
#include "Radio/TDRadioComponent.h"
#include "Settings/TDSettings.h"
#include "Sound/AmbientSound.h"
#include "Sound/SoundBase.h"
#include "Styling/CoreStyle.h"
#include "Talk/TDTalkComponent.h"
#include "TDCharacter.h"
#include "UI/TDGameInstance.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"

namespace
{
	constexpr float CallPreDelayS = 1.2f;       // 1.2 s after shout before listening begins
	constexpr float ListenDurationS = 4.0f;     // 4 s of silent listening
	constexpr float DuckFadeInS = 0.5f;         // drop by 12 dB over 0.5 s
	constexpr float DuckFadeOutS = 1.0f;        // sound returns over 1.0 s
	constexpr float Minus12DbLinear = 0.2511886f; // 10^(-12 / 20)
	constexpr float PadHoldTriggerS = 0.45f;    // hold D-pad left
	bool bWarnedNoKnockSound = false;
}

UTDCallOutComponent::UTDCallOutComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UTDCallOutComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ApplyDuck(0.f);
	if (LineRoot.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(LineRoot.ToSharedRef());
	}
	LineRoot.Reset();
	LineFillBox.Reset();
	LineFill.Reset();
	Super::EndPlay(EndPlayReason);
}

void UTDCallOutComponent::EnsureLineWidget()
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	if (LineRoot.IsValid() || Pawn == nullptr || !Pawn->IsLocallyControlled() || GEngine == nullptr || GEngine->GameViewport == nullptr)
	{
		return;
	}
	SAssignNew(LineRoot, SBox)
		.HAlign(HAlign_Left)
		.VAlign(VAlign_Bottom)
		.Padding(FMargin(0.f, 0.f, 0.f, 18.f))
		.Visibility(EVisibility::Collapsed)
		[
			SAssignNew(LineFillBox, SBox)
			.HeightOverride(2.f)
			.WidthOverride(0.f)
			[
				SAssignNew(LineFill, SBorder)
				.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
				.BorderBackgroundColor(FLinearColor(0.89f, 0.42f, 0.13f, 0.88f))
			]
		];
	GEngine->GameViewport->AddViewportWidgetContent(LineRoot.ToSharedRef(), 18);
}

void UTDCallOutComponent::UpdateLineWidget(bool bVisible, float Progress01)
{
	EnsureLineWidget();
	if (!LineRoot.IsValid() || !LineFillBox.IsValid())
	{
		return;
	}
	LineRoot->SetVisibility(bVisible ? EVisibility::HitTestInvisible : EVisibility::Collapsed);
	if (bVisible && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		FVector2D ViewSize(1280.0, 720.0);
		GEngine->GameViewport->GetViewportSize(ViewSize);
		LineFillBox->SetWidthOverride(FMath::Max(2.f, static_cast<float>(ViewSize.X) * FMath::Clamp(Progress01, 0.f, 1.f)));
	}
}

bool UTDCallOutComponent::CallOut(bool bForce)
{
	ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	if (Who == nullptr || (!bCallEnabled && !bForce) || Phase != EPhase::Idle)
	{
		return false;
	}
	if (Who->Talk != nullptr && Who->Talk->IsTalking())
	{
		return false;
	}

	static const FName CallRows[3] = {TEXT("M13_Call_01"), TEXT("M13_Call_02"), TEXT("M13_Call_03")};
	const FName RowName = CallRows[NextCallIndex % 3];
	++NextCallIndex;

	FText ShoutLine = FText::FromString(TEXT("Rope rescue! Can anybody hear me?"));
	if (Who->Radio != nullptr)
	{
		if (const UDataTable* Table = Who->Radio->Lines.LoadSynchronous())
		{
			if (const FTDRadioLine* Row = Table->FindRow<FTDRadioLine>(RowName, TEXT("TDCallOut"), false))
			{
				ShoutLine = Row->Line;
				if (USoundBase* Voice = Row->Voice.LoadSynchronous())
				{
					if (UAudioComponent* AC = UGameplayStatics::CreateSound2D(this, Voice, 1.f, 1.f, 0.f, nullptr, false, true))
					{
						AC->SoundClassOverride = FTDSettings::GetVoiceSoundClass();
						AC->Play();
					}
				}
			}
		}
	}
	if (Who->Interaction != nullptr)
	{
		Who->Interaction->ShowToast(FText::Format(NSLOCTEXT("TDCallOut", "EliShout", "ELI: {0}"), ShoutLine), 2.4f);
	}

	Phase = EPhase::Calling;
	PhaseClock = 0.f;
	PendingAnswers.Reset();
	UE_LOG(LogTemp, Display, TEXT("[TD call] called out (%s) at %s"), *RowName.ToString(), *Who->GetActorLocation().ToCompactString());
	OnCalled.Broadcast(Who->GetActorLocation());
	return true;
}

void UTDCallOutComponent::BeginListening()
{
	Phase = EPhase::Listening;
	PhaseClock = 0.f;
	PendingAnswers.Reset();
	ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	UWorld* World = GetWorld();
	if (Who == nullptr || World == nullptr)
	{
		return;
	}
	const FVector At = Who->GetActorLocation();
	for (TActorIterator<ATDCallPoint> It(World); It; ++It)
	{
		ATDCallPoint* P = *It;
		if (P == nullptr || !P->bEnabled)
		{
			continue;
		}
		const double DistM = FVector::Dist(At, P->GetActorLocation()) / 100.0;
		if (DistM <= P->HearMetres)
		{
			FPendingAnswer A;
			A.Point = P;
			A.FireAtListenSeconds = FMath::FRandRange(1.0f, 1.8f);
			PendingAnswers.Add(A);
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD call] listening (4.0 s, %d point(s) within reach)"), PendingAnswers.Num());
}

void UTDCallOutComponent::FireAnswer(ATDCallPoint* Point)
{
	ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	UWorld* World = GetWorld();
	if (Who == nullptr || World == nullptr || Point == nullptr)
	{
		return;
	}

	const FVector Eye = Who->GetPawnViewLocation();
	const FVector Target = Point->GetActorLocation();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDCallTrace), false, Who);
	Q.AddIgnoredActor(Point);
	TArray<FHitResult> Hits;
	World->LineTraceMultiByChannel(Hits, Target, Eye, ECC_Visibility, Q);
	const int32 Floors = FMath::Clamp(Hits.Num(), 0, 6);

	if (Point->Answer != nullptr)
	{
		if (World->IsGameWorld())
		{
			const float Vol = 0.9f * FMath::Pow(0.68f, static_cast<float>(Floors));
			const float Pitch = FMath::Max(0.74f, 1.0f - 0.055f * static_cast<float>(Floors));
			UGameplayStatics::PlaySoundAtLocation(this, Point->Answer, Target, Vol, Pitch);
		}
	}
	else
	{
		if (USoundBase* Fallback = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Court/S_TD_Knock_Pipe.S_TD_Knock_Pipe"), nullptr, LOAD_NoWarn))
		{
			if (World->IsGameWorld())
			{
				const float Vol = 0.9f * FMath::Pow(0.68f, static_cast<float>(Floors));
				const float Pitch = FMath::Max(0.74f, 1.0f - 0.055f * static_cast<float>(Floors));
				UGameplayStatics::PlaySoundAtLocation(this, Fallback, Target, Vol, Pitch);
			}
		}
		else if (!bWarnedNoKnockSound)
		{
			bWarnedNoKnockSound = true;
			UE_LOG(LogTemp, Warning, TEXT("[TD call] ATDCallPoint %s has no Answer sound and S_TD_Knock_Pipe is missing: showing text only"), *Point->GetName());
		}
	}

	const FVector Look = Who->LookingAlong();
	const std::string Caption = TD::Mission::Court13::DescribeCallAnswer(
		{Eye.X / 100.0, Eye.Y / 100.0, Eye.Z / 100.0},
		{Look.X, Look.Y, 0.0},
		{Target.X / 100.0, Target.Y / 100.0, Target.Z / 100.0},
		Point->HearMetres,
		Floors);

	if (Who->Interaction != nullptr)
	{
		Who->Interaction->ShowToast(FText::FromString(UTF8_TO_TCHAR(Caption.c_str())), 4.8f);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD call] heard %s (%d obstacle(s)): %s"), *Point->CallId.ToString(), Floors, UTF8_TO_TCHAR(Caption.c_str()));
	OnHeard.Broadcast(Point);
}

void UTDCallOutComponent::ApplyDuck(float Duck01)
{
	const float Clamped = FMath::Clamp(Duck01, 0.f, 1.f);
	if (FMath::IsNearlyEqual(Clamped, DuckAmount, 0.002f) && Clamped > 0.f)
	{
		return;
	}
	DuckAmount = Clamped;
	const float Gain = FMath::Lerp(1.f, Minus12DbLinear, DuckAmount);

	UWorld* World = GetWorld();
	if (World != nullptr)
	{
		if (UTDGameInstance* GI = World->GetGameInstance<UTDGameInstance>())
		{
			GI->SetListeningDuck(Gain);
		}
		if (DuckAmount > 0.001f)
		{
			for (TActorIterator<AAmbientSound> It(World); It; ++It)
			{
				if (UAudioComponent* AC = It->GetAudioComponent())
				{
					if (!SavedAmbientVolumes.Contains(AC))
					{
						SavedAmbientVolumes.Add(AC, AC->VolumeMultiplier);
					}
					AC->SetVolumeMultiplier(SavedAmbientVolumes[AC] * Gain);
				}
			}
		}
		else
		{
			for (const TPair<TWeakObjectPtr<UAudioComponent>, float>& Pair : SavedAmbientVolumes)
			{
				if (UAudioComponent* AC = Pair.Key.Get())
				{
					AC->SetVolumeMultiplier(Pair.Value);
				}
			}
			SavedAmbientVolumes.Reset();
		}
	}
	if (ATDCharacter* Who = Cast<ATDCharacter>(GetOwner()))
	{
		if (Who->Footsteps != nullptr)
		{
			Who->Footsteps->VolumeScale = Gain;
		}
	}
}

void UTDCallOutComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const APlayerController* PC = Pawn != nullptr ? Cast<APlayerController>(Pawn->GetController()) : nullptr;

	if (bCallEnabled && PC != nullptr && Phase == EPhase::Idle)
	{
		if (PC->WasInputKeyJustPressed(EKeys::H))
		{
			CallOut(false);
		}
		else if (PC->IsInputKeyDown(EKeys::Gamepad_DPad_Left))
		{
			const float Before = PadHoldSeconds;
			PadHoldSeconds += DeltaTime;
			if (Before < PadHoldTriggerS && PadHoldSeconds >= PadHoldTriggerS)
			{
				CallOut(false);
			}
		}
		else
		{
			PadHoldSeconds = 0.f;
		}
	}
	else if (PC == nullptr || !PC->IsInputKeyDown(EKeys::Gamepad_DPad_Left))
	{
		PadHoldSeconds = 0.f;
	}

	if (Phase == EPhase::Calling)
	{
		PhaseClock += DeltaTime;
		if (PhaseClock >= CallPreDelayS)
		{
			BeginListening();
		}
	}
	else if (Phase == EPhase::Listening)
	{
		PhaseClock += DeltaTime;
		ApplyDuck(FMath::Clamp(PhaseClock / DuckFadeInS, 0.f, 1.f));
		UpdateLineWidget(true, PhaseClock / ListenDurationS);

		for (FPendingAnswer& A : PendingAnswers)
		{
			if (!A.bFired && PhaseClock >= A.FireAtListenSeconds)
			{
				A.bFired = true;
				if (ATDCallPoint* P = A.Point.Get())
				{
					FireAnswer(P);
				}
			}
		}

		if (PhaseClock >= ListenDurationS)
		{
			Phase = EPhase::Restoring;
			PhaseClock = 0.f;
			UpdateLineWidget(false, 0.f);
		}
	}
	else if (Phase == EPhase::Restoring)
	{
		PhaseClock += DeltaTime;
		const float Rem = 1.f - FMath::Clamp(PhaseClock / DuckFadeOutS, 0.f, 1.f);
		ApplyDuck(Rem);
		if (PhaseClock >= DuckFadeOutS)
		{
			ApplyDuck(0.f);
			Phase = EPhase::Idle;
			PhaseClock = 0.f;
		}
	}
}
