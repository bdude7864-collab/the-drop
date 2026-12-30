#include "Radio/TDRadioComponent.h"

#include "Cast/TDHumanComponent.h"
#include "Components/AudioComponent.h"
#include "EngineUtils.h"
#include "Math/RandomStream.h"
#include "Radio/TDRadioSignal.h"
#include "Radio/TDRadioStations.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Playtest/TDPlaytestLogComponent.h"
#include "UI/STDRadioSubtitle.h"
#include "Rope/TDRopeRay.h"
#include "Settings/TDSettings.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

namespace
{
constexpr float RadioKeyInSeconds = 0.35f;    // the click and hiss before the voice
constexpr float RadioKeyOutSeconds = 0.45f;   // and after, then a beat before the next line
constexpr float RadioReadSeconds = 1.6f;      // a reading time for a line with no recording: this plus ...
constexpr float RadioReadPerChar = 0.055f;    // ... this per letter
}

UTDRadioComponent::UTDRadioComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	Lines = TSoftObjectPtr<UDataTable>(FSoftObjectPath(TEXT("/Game/TheDrop/Radio/DT_TD_Radio.DT_TD_Radio")));
	KeySound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Radio/S_TD_Radio_Key.S_TD_Radio_Key")));
	StaticSound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Radio/S_TD_Radio_Static.S_TD_Radio_Static")));
}

bool UTDRadioComponent::Say(FName LineId)
{
	const UDataTable* Table = Lines.LoadSynchronous();
	const FTDRadioLine* Row = Table != nullptr ? Table->FindRow<FTDRadioLine>(LineId, TEXT("radio"), false) : nullptr;
	if (Row == nullptr)
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD radio] no line %s in %s"), *LineId.ToString(), *Lines.ToString());
		return false;
	}
	Queue.Add(*Row);
	SetComponentTickEnabled(true);
	return true;
}

bool UTDRadioComponent::SayAloud(FName LineId)
{
	const UDataTable* Table = Lines.LoadSynchronous();
	const FTDRadioLine* Row = Table != nullptr ? Table->FindRow<FTDRadioLine>(LineId, TEXT("radio"), false) : nullptr;
	if (Row == nullptr)
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD radio] no line %s in %s"), *LineId.ToString(), *Lines.ToString());
		return false;
	}
	FTDRadioLine Aloud = *Row;
	Aloud.bAloud = true;
	Queue.Insert(Aloud, 0);
	SignalCheck = 0.f;
	SetComponentTickEnabled(true);
	return true;
}

void UTDRadioComponent::WorkKey(int32 Times, float Every)
{
	for (int32 I = 0; I < Times; ++I)
	{
		FTimerHandle Handle;
		GetWorld()->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [this]() { Key(); }), 0.01f + Every * I, false);
	}
}

void UTDRadioComponent::SayText(const FText& Speaker, const FText& Line, USoundBase* Voice, float Seconds)
{
	FTDRadioLine Row;
	Row.Speaker = Speaker;
	Row.Line = Line;
	Row.Voice = Voice;
	Row.Seconds = Seconds;
	Queue.Add(Row);
	SetComponentTickEnabled(true);
}

void UTDRadioComponent::Key()
{
	if (USoundBase* Click = KeySound.LoadSynchronous())
	{
		UGameplayStatics::PlaySound2D(this, Click, 0.7f);
	}
}

void UTDRadioComponent::ShowWords(bool bShow)
{
	if (bShow && !Words.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		SAssignNew(Words, STDRadioSubtitle);
		GEngine->GameViewport->AddViewportWidgetContent(Words.ToSharedRef(), 30);
	}
	if (Words.IsValid())
	{
		if (bShow)
		{
			Words->Show(Current.Speaker, Current.Line, Current.bAloud);
		}
		else
		{
			Words->Hide();
		}
	}
}

float UTDRadioComponent::GetSignal() const
{
	return GetSignalAt(GetOwner()->GetActorLocation() + FVector(0.f, 0.f, 60.f));
}

float UTDRadioComponent::GetSignalAt(const FVector& Ear) const
{
	UWorld* World = GetWorld();
	const ATDRadioBase* Base = nullptr;
	for (TActorIterator<ATDRadioBase> It(World); It; ++It)
	{
		Base = *It;
		break;
	}
	if (World == nullptr || Base == nullptr)
	{
		return 1.f;
	}
	TArray<const ATDRadioRelay*> Found;
	for (TActorIterator<ATDRadioRelay> It(World); It; ++It)
	{
		Found.Add(*It);
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDRadioSight), false, GetOwner());
	Params.AddIgnoredActor(Base);
	for (const ATDRadioRelay* R : Found)
	{
		Params.AddIgnoredActor(R);
	}
	auto Clear = [World, &Params](const FVector& A, const FVector& B)
	{
		FHitResult Hit;
		if (!TDRopeRay::Meets(World, Hit, A, B, Params))
		{
			return true;
		}
		// it bends over the edge of the ledge it stands on, but not round a corner further off
		return Hit.Distance < 130.f && !TDRopeRay::Meets(World, Hit, A + FVector(0.f, 0.f, 60.f), B, Params);
	};
	auto Metres = [](const FVector& V) { return TD::Radio::Point{V.X / 100.0, V.Y / 100.0, V.Z / 100.0}; };
	const int32 N = Found.Num();
	TArray<TD::Radio::Relay> Relays;
	TArray<bool> Sees;
	Sees.Init(true, N * N);
	for (int32 I = 0; I < N; ++I)
	{
		const FVector At = Found[I]->GetAntenna();
		Relays.Add({Metres(At), Clear(At, Ear)});
		for (int32 J = 0; J < I; ++J)
		{
			Sees[I * N + J] = Sees[J * N + I] = Clear(At, Found[J]->GetAntenna());
		}
	}
	const TD::Radio::Spec Spec;
	return static_cast<float>(TD::Radio::Strength(Spec, Metres(Base->GetAntenna()), Metres(Ear), Relays.GetData(), N, Sees.GetData()));
}

FText UTDRadioComponent::Garble(const FText& Line, float Signal)
{
	// a weak signal drops words: from 70 % down, the weaker, the more, the same words every time for the same line
	const float Lose = FMath::Clamp((0.7f - Signal) / 0.45f, 0.f, 1.f) * 0.6f;
	if (Lose <= 0.f)
	{
		return Line;
	}
	TArray<FString> Words;
	Line.ToString().ParseIntoArrayWS(Words);
	FRandomStream Dice(static_cast<int32>(GetTypeHash(Line.ToString())));
	FString Out;
	bool bLastLost = false;
	for (const FString& Word : Words)
	{
		const bool bLost = Dice.FRand() < Lose;
		if (bLost && bLastLost)
		{
			continue;
		}
		Out += Out.IsEmpty() ? TEXT("") : TEXT(" ");
		Out += bLost ? FString(TEXT("…")) : Word;
		bLastLost = bLost;
	}
	return FText::FromString(Out);
}

void UTDRadioComponent::Begin(float Signal)
{
	Current = Queue[0];
	Queue.RemoveAt(0);
	CurrentSignal = Signal;
	Phase = EPhase::KeyIn;
	PhaseLeft = RadioKeyInSeconds;
	if (!Current.bAloud)
	{
		Current.Line = Garble(Current.Line, Signal);
		Key();
	}
	UE_LOG(LogTemp, Display, TEXT("[TD radio] %s (signal %.0f %%): %s"), *Current.Speaker.ToString(), Signal * 100.f, *Current.Line.ToString());
	if (UTDPlaytestLogComponent* Log = GetOwner()->FindComponentByClass<UTDPlaytestLogComponent>())
	{
		Log->Mark(TEXT("radio"), Current.Speaker.ToString());
	}
}

void UTDRadioComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (Phase == EPhase::Idle)
	{
		if (Queue.Num() == 0)
		{
			SetComponentTickEnabled(false);
			return;
		}
		SignalCheck -= DeltaTime;
		if (SignalCheck > 0.f)
		{
			return;
		}
		SignalCheck = 0.5f;
		const float Signal = Queue[0].bAloud ? 1.f : GetSignal();
		if (Signal < 0.25f)
		{
			// out of reach: the lines wait until there's signal again
			if (!bToldWaiting)
			{
				UE_LOG(LogTemp, Display, TEXT("[TD radio] no signal here (%.0f %%): %d line(s) waiting"), Signal * 100.f, Queue.Num());
				bToldWaiting = true;
			}
			return;
		}
		bToldWaiting = false;
		Begin(Signal);
	}
	PhaseLeft -= DeltaTime;
	if (PhaseLeft > 0.f)
	{
		return;
	}
	switch (Phase)
	{
	case EPhase::KeyIn:
	{
		// the voice through the radio's little speaker
		float Length = Current.Seconds;
		if (USoundBase* Voice = Current.Voice.LoadSynchronous())
		{
			VoiceAudio = UGameplayStatics::CreateSound2D(this, Voice, 1.f, 1.f, 0.f, nullptr, false, false);
			if (VoiceAudio != nullptr)
			{
				VoiceAudio->SoundClassOverride = FTDSettings::GetVoiceSoundClass();
				VoiceAudio->SetHighPassFilterEnabled(!Current.bAloud);
				VoiceAudio->SetHighPassFilterFrequency(LowCut);
				VoiceAudio->SetLowPassFilterEnabled(!Current.bAloud);
				VoiceAudio->SetLowPassFilterFrequency(HighCut);
				VoiceAudio->SetVolumeMultiplier(FMath::Max(0.35f, CurrentSignal));
				VoiceAudio->Play();
			}
			if (Length <= 0.f)
			{
				Length = Voice->GetDuration();
			}
		}
		if (Length <= 0.f || Length > 60.f)
		{
			Length = RadioReadSeconds + RadioReadPerChar * Current.Line.ToString().Len();
		}
		// the open channel under it, for as long as the key is down
		if (USoundBase* Hiss = Current.bAloud ? nullptr : StaticSound.LoadSynchronous())
		{
			const float Level = FMath::Lerp(StaticAtNoSignal, StaticAtFullSignal, FMath::Clamp(CurrentSignal, 0.f, 1.f));
			StaticAudio = UGameplayStatics::CreateSound2D(this, Hiss, Level, 1.f, 0.f, nullptr, false, false);
			if (StaticAudio != nullptr)
			{
				StaticAudio->Play();
				UE_LOG(LogTemp, Display, TEXT("[TD radio] static under the voice at %.2f"), Level);
			}
		}
		ShowWords(true);
		// whoever says it may be standing here, by any part of their name ("Owen Carrick" is BP_Carrick): then one sees them say it
		TArray<FString> Parts;
		Current.Speaker.ToString().ParseIntoArrayWS(Parts);
		for (const FString& Part : Parts)
		{
			if (Part.Len() > 2 && UTDHumanComponent::SayAs(GetWorld(), Part, Current.Line.ToString(), Length)) { break; }
		}
		Phase = EPhase::Talking;
		PhaseLeft = Length;
		break;
	}
	case EPhase::Talking:
		if (StaticAudio != nullptr)
		{
			StaticAudio->Stop();
			StaticAudio = nullptr;
		}
		if (!Current.bAloud) { Key(); }
		ShowWords(false);
		Phase = EPhase::KeyOut;
		PhaseLeft = RadioKeyOutSeconds;
		break;
	default:
		Phase = EPhase::Idle;
		break;
	}
}

void UTDRadioComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Words.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Words.ToSharedRef());
	}
	Words.Reset();
	if (StaticAudio != nullptr)
	{
		StaticAudio->Stop();
		StaticAudio = nullptr;
	}
	Super::EndPlay(Reason);
}
