// THE DROP - Unreal bridge for player settings. See TDSettings.h.
#include "Settings/TDSettings.h"

#include "AudioDevice.h"
#include "Body/TDHeadMotionComponent.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedActionKeyMapping.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "InputAction.h"
#include "InputCoreTypes.h"
#include "InputMappingContext.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"
#include "Settings/TDQuality.h"
#include "Sound/AmbientSound.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundMix.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/UObjectGlobals.h"

namespace
{
	const TCHAR* SettingsSection = TEXT("/Script/TheDrop.TDSettings");
	constexpr float DefaultMouseAxisSens = 0.07f;
	constexpr float DefaultPadAxisSens = 1.0f;
	constexpr float DefaultPadDeadZone = 0.25f;

	struct FSavedAmbientMuffle
	{
		float Volume = 1.f;
		float LowPassHz = 20000.f;
		bool bLowPassEnabled = false;
		bool bWasUISound = false;
	};

	struct FTDSettingsRuntime
	{
		TD::Settings::Values Values;
		bool bLoaded = false;
		bool bSyncingQuality = false;
		bool bPausedMuffle = false;
		bool bMixPushed = false;
		FTDSettingsChanged Changed;

		TStrongObjectPtr<USoundClass> VoiceClass;
		TStrongObjectPtr<USoundMix> Mix;
		TWeakObjectPtr<USoundClass> EngineMasterClass;
		TWeakObjectPtr<USoundClass> EngineSfxClass;
		TWeakObjectPtr<USoundClass> EngineMusicClass;
		TMap<TWeakObjectPtr<UAudioComponent>, FSavedAmbientMuffle> MuffledAmbients;
	};

	FTDSettingsRuntime& State()
	{
		static FTDSettingsRuntime S;
		return S;
	}

	void SaveToConfig(const TD::Settings::Values& V)
	{
		if (GConfig == nullptr)
		{
			return;
		}
		for (int32 I = 0; I < TD::Settings::NumFields; ++I)
		{
			const TD::Settings::Field F = static_cast<TD::Settings::Field>(I);
			const FString Key = UTF8_TO_TCHAR(TD::Settings::FieldKey(F));
			FString Val;
			if (F == TD::Settings::Field::InvertY)
			{
				Val = V.bInvertY ? TEXT("True") : TEXT("False");
			}
			else if (TD::Settings::IsSlider(F))
			{
				const double Raw = F == TD::Settings::Field::Brightness ? V.Brightness
					: F == TD::Settings::Field::MasterVolume ? V.MasterVolume
					: F == TD::Settings::Field::VoiceVolume ? V.VoiceVolume
					: F == TD::Settings::Field::EffectsVolume ? V.EffectsVolume
					: F == TD::Settings::Field::MouseLook ? V.MouseLook
					: F == TD::Settings::Field::PadLook ? V.PadLook
					: V.HeadMotion;
				Val = FString::Printf(TEXT("%.2f"), Raw);
			}
			else
			{
				Val = UTF8_TO_TCHAR(TD::Settings::FormatValue(V, F).c_str());
			}
			GConfig->SetString(SettingsSection, *Key, *Val, GGameUserSettingsIni);
		}
		GConfig->Flush(false, GGameUserSettingsIni);
	}

	void LoadFromConfig(TD::Settings::Values& Out)
	{
		Out = TD::Settings::Values{};
		Out.Quality = static_cast<int>(UTDQuality::Current());
		if (GConfig == nullptr)
		{
			return;
		}
		std::string IniBlock;
		for (int32 I = 0; I < TD::Settings::NumFields; ++I)
		{
			const TD::Settings::Field F = static_cast<TD::Settings::Field>(I);
			const FString Key = UTF8_TO_TCHAR(TD::Settings::FieldKey(F));
			FString Saved;
			if (GConfig->GetString(SettingsSection, *Key, Saved, GGameUserSettingsIni))
			{
				IniBlock += TD::Settings::FieldKey(F);
				IniBlock += "=";
				IniBlock += TCHAR_TO_UTF8(*Saved);
				IniBlock += "\n";
			}
		}
		if (!IniBlock.empty())
		{
			TD::Settings::Deserialize(IniBlock, Out);
		}
		if (UGameUserSettings* GUS = UGameUserSettings::GetGameUserSettings())
		{
			FString SavedWin;
			if (!GConfig->GetString(SettingsSection, TEXT("WindowMode"), SavedWin, GGameUserSettingsIni))
			{
				const EWindowMode::Type CurWin = GUS->GetFullscreenMode();
				Out.WindowMode = CurWin == EWindowMode::Fullscreen ? 0 : CurWin == EWindowMode::Windowed ? 2 : 1;
			}
		}
		TD::Settings::Clamp(Out);
	}

	void EnsureAudioObjects()
	{
		FTDSettingsRuntime& S = State();
		if (!S.VoiceClass.IsValid())
		{
			USoundClass* VC = NewObject<USoundClass>(GetTransientPackage(), TEXT("TDVoiceSoundClass"));
			if (VC != nullptr)
			{
				VC->Properties.Volume = 1.f;
				VC->Properties.Pitch = 1.f;
				VC->ParentClass = nullptr;
				S.VoiceClass.Reset(VC);
				if (GEngine != nullptr)
				{
					if (FAudioDevice* Audio = GEngine->GetMainAudioDeviceRaw())
					{
						Audio->RegisterSoundClass(VC);
					}
				}
			}
		}
		if (!S.Mix.IsValid())
		{
			USoundMix* Mix = NewObject<USoundMix>(GetTransientPackage(), TEXT("TDSettingsSoundMix"));
			if (Mix != nullptr)
			{
				Mix->InitialDelay = 0.f;
				Mix->FadeInTime = 0.05f;
				Mix->Duration = -1.f;
				Mix->FadeOutTime = 0.05f;
				S.Mix.Reset(Mix);
			}
		}
		if (!S.EngineMasterClass.IsValid())
		{
			S.EngineMasterClass = LoadObject<USoundClass>(nullptr, TEXT("/Engine/EngineSounds/Master.Master"), nullptr, LOAD_NoWarn);
		}
		if (!S.EngineSfxClass.IsValid())
		{
			S.EngineSfxClass = LoadObject<USoundClass>(nullptr, TEXT("/Engine/EngineSounds/SFX.SFX"), nullptr, LOAD_NoWarn);
		}
		if (!S.EngineMusicClass.IsValid())
		{
			S.EngineMusicClass = LoadObject<USoundClass>(nullptr, TEXT("/Engine/EngineSounds/Music.Music"), nullptr, LOAD_NoWarn);
		}
	}

	void ApplyAudioSettings()
	{
		if (GEngine == nullptr)
		{
			return;
		}
		EnsureAudioObjects();
		FTDSettingsRuntime& S = State();
		FAudioDevice* Audio = GEngine->GetMainAudioDeviceRaw();
		if (Audio == nullptr)
		{
			return;
		}

		Audio->SetTransientPrimaryVolume(static_cast<float>(S.Values.MasterVolume));
		if (USoundMix* Mix = S.Mix.Get())
		{
			if (!S.bMixPushed)
			{
				Audio->PushSoundMixModifier(Mix);
				S.bMixPushed = true;
			}
			const float SfxVol = static_cast<float>(S.Values.EffectsVolume) * (S.bPausedMuffle ? 0.38f : 1.f);
			const float VoiceVol = static_cast<float>(S.Values.VoiceVolume);
			const float MusicVol = S.bPausedMuffle ? 0.45f : 1.f;
			if (USoundClass* Master = S.EngineMasterClass.Get())
			{
				Audio->SetSoundMixClassOverride(Mix, Master, SfxVol, 1.f, 0.06f, true);
			}
			if (USoundClass* Sfx = S.EngineSfxClass.Get())
			{
				Audio->SetSoundMixClassOverride(Mix, Sfx, 1.f, 1.f, 0.06f, true);
			}
			if (USoundClass* Music = S.EngineMusicClass.Get())
			{
				const float UnscaledMusic = SfxVol > 0.001f ? FMath::Clamp(MusicVol / SfxVol, 0.f, 4.f) : MusicVol;
				Audio->SetSoundMixClassOverride(Mix, Music, UnscaledMusic, 1.f, 0.06f, true);
			}
			if (USoundClass* Voice = S.VoiceClass.Get())
			{
				Audio->RegisterSoundClass(Voice);
				Audio->SetSoundMixClassOverride(Mix, Voice, VoiceVol, 1.f, 0.06f, true);
			}
		}
	}

	void ApplyBrightness()
	{
		if (GEngine != nullptr)
		{
			GEngine->DisplayGamma = static_cast<float>(State().Values.Brightness);
		}
	}

	void ApplyWindowMode(bool bSave)
	{
		UGameUserSettings* GUS = UGameUserSettings::GetGameUserSettings();
		if (GUS == nullptr)
		{
			return;
		}
		const int ModeIdx = State().Values.WindowMode;
		const EWindowMode::Type Mode = ModeIdx == 0 ? EWindowMode::Fullscreen
			: ModeIdx == 2 ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen;
		if (GUS->GetFullscreenMode() != Mode)
		{
			GUS->SetFullscreenMode(Mode);
			// The whole screen, or a window that lies on it with its frame: one as big as the screen hangs over its edge with the lowest line of the menu.
			const FIntPoint Desk = GUS->GetDesktopResolution();
			const FIntPoint Is = GUS->GetScreenResolution();
			if (Desk.X > 0 && Desk.Y > 0)
			{
				const bool bTooBig = Is.X > Desk.X * 0.9f || Is.Y > Desk.Y * 0.85f;
				GUS->SetScreenResolution(Mode != EWindowMode::Windowed ? Desk : bTooBig ? FIntPoint(Desk.X * 4 / 5 / 2 * 2, Desk.Y * 4 / 5 / 2 * 2) : Is);
			}
			GUS->ApplyResolutionSettings(false);
		}
		if (bSave)
		{
			GUS->SaveSettings();
		}
	}

	FString FriendlyKeyLabel(const FKey& Key)
	{
		const FName N = Key.GetFName();
		if (N == EKeys::LeftShift.GetFName()) { return TEXT("Left Shift"); }
		if (N == EKeys::RightShift.GetFName()) { return TEXT("Right Shift"); }
		if (N == EKeys::LeftControl.GetFName()) { return TEXT("Left Ctrl"); }
		if (N == EKeys::RightControl.GetFName()) { return TEXT("Right Ctrl"); }
		if (N == EKeys::SpaceBar.GetFName()) { return TEXT("Space"); }
		if (N == EKeys::LeftMouseButton.GetFName()) { return TEXT("Left click"); }
		if (N == EKeys::RightMouseButton.GetFName()) { return TEXT("Right click"); }
		if (N == EKeys::Mouse2D.GetFName()) { return TEXT("Mouse"); }
		if (N == EKeys::Escape.GetFName()) { return TEXT("Esc"); }
		if (N == EKeys::BackSpace.GetFName()) { return TEXT("Backspace"); }
		if (N == EKeys::Gamepad_Left2D.GetFName()) { return TEXT("Left stick"); }
		if (N == EKeys::Gamepad_Right2D.GetFName()) { return TEXT("Right stick"); }
		if (N == EKeys::Gamepad_LeftThumbstick.GetFName()) { return TEXT("L3"); }
		if (N == EKeys::Gamepad_RightThumbstick.GetFName()) { return TEXT("R3"); }
		if (N == EKeys::Gamepad_FaceButton_Bottom.GetFName()) { return TEXT("A"); }
		if (N == EKeys::Gamepad_FaceButton_Right.GetFName()) { return TEXT("B"); }
		if (N == EKeys::Gamepad_FaceButton_Left.GetFName()) { return TEXT("X"); }
		if (N == EKeys::Gamepad_FaceButton_Top.GetFName()) { return TEXT("Y"); }
		if (N == EKeys::Gamepad_LeftShoulder.GetFName()) { return TEXT("LB"); }
		if (N == EKeys::Gamepad_RightShoulder.GetFName()) { return TEXT("RB"); }
		if (N == EKeys::Gamepad_LeftTrigger.GetFName()) { return TEXT("LT"); }
		if (N == EKeys::Gamepad_RightTrigger.GetFName()) { return TEXT("RT"); }
		if (N == EKeys::Gamepad_Special_Left.GetFName()) { return TEXT("View"); }
		if (N == EKeys::Gamepad_Special_Right.GetFName()) { return TEXT("Start"); }
		if (N == EKeys::Gamepad_DPad_Up.GetFName()) { return TEXT("D-pad up"); }
		if (N == EKeys::Gamepad_DPad_Down.GetFName()) { return TEXT("D-pad down"); }
		if (N == EKeys::Gamepad_DPad_Left.GetFName()) { return TEXT("D-pad left"); }
		if (N == EKeys::Gamepad_DPad_Right.GetFName()) { return TEXT("D-pad right"); }
		return Key.GetDisplayName(false).ToString();
	}
} // namespace

void FTDSettings::Startup()
{
	FTDSettingsRuntime& S = State();
	if (!IsRunningDedicatedServer() && !GIsEditor)
	{
		UTDQuality::ApplyStartup();
	}
	LoadFromConfig(S.Values);
	S.bLoaded = true;

	if (!IsRunningDedicatedServer())
	{
		if (!GIsEditor)
		{
			S.bSyncingQuality = true;
			UTDQuality::Apply(static_cast<ETDQuality>(S.Values.Quality), false);
			S.bSyncingQuality = false;
			const bool bCmdWindowed = FParse::Param(FCommandLine::Get(), TEXT("windowed"))
				|| FParse::Param(FCommandLine::Get(), TEXT("fullscreen"));
			if (!bCmdWindowed)
			{
				ApplyWindowMode(false);
			}
		}
		ApplyBrightness();
		ApplyAudioSettings();
	}
	S.Changed.Broadcast();
}

void FTDSettings::Shutdown()
{
	FTDSettingsRuntime& S = State();
	S.MuffledAmbients.Reset();
	S.bPausedMuffle = false;
	if (GEngine != nullptr)
	{
		if (FAudioDevice* Audio = GEngine->GetMainAudioDeviceRaw())
		{
			if (S.bMixPushed && S.Mix.IsValid())
			{
				Audio->PopSoundMixModifier(S.Mix.Get());
			}
			if (S.VoiceClass.IsValid())
			{
				Audio->UnregisterSoundClass(S.VoiceClass.Get());
			}
		}
	}
	S.bMixPushed = false;
	S.Mix.Reset();
	S.VoiceClass.Reset();
}

const TD::Settings::Values& FTDSettings::Get()
{
	FTDSettingsRuntime& S = State();
	if (!S.bLoaded)
	{
		LoadFromConfig(S.Values);
		S.bLoaded = true;
	}
	return S.Values;
}

void FTDSettings::Set(const TD::Settings::Values& NewValues, UWorld* World, bool bSave, bool bApplyWindow)
{
	FTDSettingsRuntime& S = State();
	if (!S.bLoaded)
	{
		LoadFromConfig(S.Values);
		S.bLoaded = true;
	}
	const TD::Settings::Values Prev = S.Values;
	S.Values = TD::Settings::Clamped(NewValues);

	if (S.Values.Quality != Prev.Quality && !S.bSyncingQuality)
	{
		S.bSyncingQuality = true;
		UTDQuality::Apply(static_cast<ETDQuality>(S.Values.Quality), bSave);
		S.bSyncingQuality = false;
	}
	ApplyBrightness();
	ApplyAudioSettings();
	if (bApplyWindow && !IsRunningDedicatedServer())
	{
		ApplyWindowMode(bSave);
	}
	if (World != nullptr)
	{
		if (APlayerController* PC = World->GetFirstPlayerController())
		{
			ApplyToPlayer(PC);
		}
	}
	if (bSave)
	{
		SaveToConfig(S.Values);
	}
	S.Changed.Broadcast();
}

void FTDSettings::StepField(TD::Settings::Field Which, int32 Dir, UWorld* World)
{
	TD::Settings::Values Next = Get();
	TD::Settings::Step(Next, Which, Dir);
	Set(Next, World, true, Which == TD::Settings::Field::WindowMode);
}

void FTDSettings::SetFieldChoice(TD::Settings::Field Which, int32 ChoiceIndex, UWorld* World)
{
	TD::Settings::Values Next = Get();
	switch (Which)
	{
	case TD::Settings::Field::Quality: Next.Quality = ChoiceIndex; break;
	case TD::Settings::Field::WindowMode: Next.WindowMode = ChoiceIndex; break;
	case TD::Settings::Field::InvertY: Next.bInvertY = ChoiceIndex != 0; break;
	case TD::Settings::Field::WordSize: Next.WordSize = ChoiceIndex; break;
	default: break;
	}
	Set(Next, World, true, Which == TD::Settings::Field::WindowMode);
}

void FTDSettings::SetFieldNormalized(TD::Settings::Field Which, float T01, UWorld* World)
{
	TD::Settings::Values Next = Get();
	TD::Settings::SetNormalized01(Next, Which, static_cast<double>(T01));
	Set(Next, World, true, Which == TD::Settings::Field::WindowMode);
}

void FTDSettings::SyncQuality(int32 QualityIndex, bool bSave)
{
	FTDSettingsRuntime& S = State();
	if (S.bSyncingQuality)
	{
		return;
	}
	if (!S.bLoaded)
	{
		LoadFromConfig(S.Values);
		S.bLoaded = true;
	}
	const int32 Clamped = FMath::Clamp(QualityIndex, 0, 3);
	if (S.Values.Quality != Clamped)
	{
		S.Values.Quality = Clamped;
		if (bSave)
		{
			SaveToConfig(S.Values);
		}
		S.Changed.Broadcast();
	}
}

bool FTDSettings::ApplyConsoleSet(const FString& Name, const FString& Value, UWorld* World, FString& OutSummary)
{
	const TD::Settings::Values& Cur = Get();
	if (Name.TrimStartAndEnd().IsEmpty())
	{
		TArray<FString> Parts;
		for (int32 I = 0; I < TD::Settings::NumFields; ++I)
		{
			const TD::Settings::Field F = static_cast<TD::Settings::Field>(I);
			Parts.Add(FString::Printf(TEXT("%s=%s"),
				UTF8_TO_TCHAR(TD::Settings::FieldKey(F)),
				UTF8_TO_TCHAR(TD::Settings::FormatValue(Cur, F).c_str())));
		}
		OutSummary = FString::Join(Parts, TEXT(", "));
		return true;
	}

	TD::Settings::Field Which = TD::Settings::Field::Quality;
	if (!TD::Settings::ParseField(TCHAR_TO_UTF8(*Name), Which))
	{
		OutSummary = FString::Printf(TEXT("unknown setting '%s' (use quality|window|brightness|volume|voices|effects|mouse|pad|invert|head|words)"), *Name);
		return false;
	}

	if (Value.TrimStartAndEnd().IsEmpty())
	{
		OutSummary = FString::Printf(TEXT("%s=%s"),
			UTF8_TO_TCHAR(TD::Settings::FieldKey(Which)),
			UTF8_TO_TCHAR(TD::Settings::FormatValue(Cur, Which).c_str()));
		return true;
	}

	TD::Settings::Values Next = Cur;
	if (!TD::Settings::SetFromText(Next, Which, TCHAR_TO_UTF8(*Value)))
	{
		OutSummary = FString::Printf(TEXT("invalid value '%s' for %s"), *Value, UTF8_TO_TCHAR(TD::Settings::FieldKey(Which)));
		return false;
	}

	Set(Next, World, true, Which == TD::Settings::Field::WindowMode);
	OutSummary = FString::Printf(TEXT("%s -> %s"),
		UTF8_TO_TCHAR(TD::Settings::FieldKey(Which)),
		UTF8_TO_TCHAR(TD::Settings::FormatValue(Get(), Which).c_str()));
	return true;
}

void FTDSettings::ApplyToPlayer(APlayerController* PC)
{
	if (PC == nullptr)
	{
		return;
	}
	const TD::Settings::Values& V = Get();
	if (UPlayerInput* Input = PC->PlayerInput)
	{
		FInputAxisProperties MouseProps;
		MouseProps.DeadZone = 0.f;
		MouseProps.Exponent = 1.f;
		MouseProps.Sensitivity = DefaultMouseAxisSens * static_cast<float>(V.MouseLook);
		MouseProps.bInvert = false;
		Input->SetAxisProperties(EKeys::Mouse2D, MouseProps);
		Input->SetAxisProperties(EKeys::MouseX, MouseProps);
		Input->SetAxisProperties(EKeys::MouseY, MouseProps);

		FInputAxisProperties PadProps;
		PadProps.DeadZone = DefaultPadDeadZone;
		PadProps.Exponent = 1.f;
		PadProps.Sensitivity = DefaultPadAxisSens * static_cast<float>(V.PadLook);
		PadProps.bInvert = false;
		Input->SetAxisProperties(EKeys::Gamepad_Right2D, PadProps);
		Input->SetAxisProperties(EKeys::Gamepad_RightX, PadProps);
		Input->SetAxisProperties(EKeys::Gamepad_RightY, PadProps);
	}

	PRAGMA_DISABLE_DEPRECATION_WARNINGS
	const float CurPitch = FMath::Abs(PC->GetDeprecatedInputPitchScale());
	const float BasePitch = CurPitch > 0.001f ? CurPitch : 1.0f;
	PC->SetDeprecatedInputPitchScale(V.bInvertY ? -BasePitch : BasePitch);
	PRAGMA_ENABLE_DEPRECATION_WARNINGS

	if (APawn* Pawn = PC->GetPawn())
	{
		if (UTDHeadMotionComponent* Head = Pawn->FindComponentByClass<UTDHeadMotionComponent>())
		{
			Head->bHeadMotion = V.HeadMotion > 0.001;
			Head->HeadMotionScale = static_cast<float>(V.HeadMotion);
		}
	}
}

void FTDSettings::SetPausedAudioMuffle(bool bPaused, UWorld* World)
{
	FTDSettingsRuntime& S = State();
	if (S.bPausedMuffle == bPaused && !bPaused)
	{
		return;
	}
	S.bPausedMuffle = bPaused;

	if (bPaused && World != nullptr)
	{
		for (TActorIterator<AAmbientSound> It(World); It; ++It)
		{
			UAudioComponent* AC = It->GetAudioComponent();
			if (AC == nullptr || !AC->IsPlaying())
			{
				continue;
			}
			if (!S.MuffledAmbients.Contains(AC))
			{
				FSavedAmbientMuffle Orig;
				Orig.Volume = AC->VolumeMultiplier;
				Orig.bLowPassEnabled = AC->bEnableLowPassFilter;
				Orig.LowPassHz = AC->LowPassFilterFrequency;
				Orig.bWasUISound = AC->bIsUISound;
				S.MuffledAmbients.Add(AC, Orig);
			}
			const FSavedAmbientMuffle& Orig = S.MuffledAmbients[AC];
			AC->SetUISound(true);
			AC->SetLowPassFilterEnabled(true);
			AC->SetLowPassFilterFrequency(480.f);
			AC->SetVolumeMultiplier(Orig.Volume * 0.38f);
		}
	}
	else if (!bPaused)
	{
		for (const TPair<TWeakObjectPtr<UAudioComponent>, FSavedAmbientMuffle>& Pair : S.MuffledAmbients)
		{
			if (UAudioComponent* AC = Pair.Key.Get())
			{
				AC->SetVolumeMultiplier(Pair.Value.Volume);
				AC->SetLowPassFilterFrequency(Pair.Value.LowPassHz);
				AC->SetLowPassFilterEnabled(Pair.Value.bLowPassEnabled);
				AC->SetUISound(Pair.Value.bWasUISound);
			}
		}
		S.MuffledAmbients.Reset();
	}

	ApplyAudioSettings();
}

float FTDSettings::GetWordSizeScale()
{
	return static_cast<float>(TD::Settings::WordSizeScale(Get().WordSize));
}

USoundClass* FTDSettings::GetVoiceSoundClass()
{
	EnsureAudioObjects();
	return State().VoiceClass.Get();
}

FTDSettingsChanged& FTDSettings::OnChanged()
{
	return State().Changed;
}

void FTDSettings::GatherControls(TArray<FTDControlRow>& OutRows)
{
	OutRows.Reset();
	TMap<FName, TArray<FKey>> KeyMap;
	TMap<FName, TArray<FKey>> PadMap;

	auto ReadContext = [&KeyMap, &PadMap](const TCHAR* Path)
	{
		if (const UInputMappingContext* Imc = LoadObject<UInputMappingContext>(nullptr, Path, nullptr, LOAD_NoWarn))
		{
			Imc->ForEachKeyMapping([&KeyMap, &PadMap](const FEnhancedActionKeyMapping& M)
			{
				if (M.Action == nullptr || !M.Key.IsValid())
				{
					return;
				}
				TArray<FKey>& Bucket = M.Key.IsGamepadKey() ? PadMap.FindOrAdd(M.Action->GetFName()) : KeyMap.FindOrAdd(M.Action->GetFName());
				Bucket.AddUnique(M.Key);
			});
		}
	};
	ReadContext(TEXT("/Game/Input/IMC_Default.IMC_Default"));
	ReadContext(TEXT("/Game/Input/IMC_MouseLook.IMC_MouseLook"));

	auto JoinKeys = [](const TMap<FName, TArray<FKey>>& Map, FName Action, const TCHAR* Fallback) -> FString
	{
		const TArray<FKey>* Found = Map.Find(Action);
		if (Found == nullptr || Found->Num() == 0)
		{
			return Fallback;
		}
		if (Action == TEXT("IA_Move") && Found->Contains(EKeys::W) && Found->Contains(EKeys::A)
			&& Found->Contains(EKeys::S) && Found->Contains(EKeys::D))
		{
			return TEXT("W A S D");
		}
		TArray<FString> Parts;
		for (const FKey& K : *Found)
		{
			Parts.AddUnique(FriendlyKeyLabel(K));
		}
		return FString::Join(Parts, TEXT(" / "));
	};

	const FString LookKey = JoinKeys(KeyMap, TEXT("IA_MouseLook"), *JoinKeys(KeyMap, TEXT("IA_Look"), TEXT("Mouse")));
	const FString LookPad = JoinKeys(PadMap, TEXT("IA_Look"), TEXT("Right stick"));
	const FString InteractKey = JoinKeys(KeyMap, TEXT("IA_Interact"), TEXT("E"));
	const FString InteractPad = JoinKeys(PadMap, TEXT("IA_Interact"), TEXT("X"));
	const FString JournalKey = JoinKeys(KeyMap, TEXT("IA_Journal"), TEXT("J"));
	const FString JournalPad = JoinKeys(PadMap, TEXT("IA_Journal"), TEXT("View"));

	OutRows.Add({TEXT("Move"), JoinKeys(KeyMap, TEXT("IA_Move"), TEXT("W A S D")), JoinKeys(PadMap, TEXT("IA_Move"), TEXT("Left stick"))});
	OutRows.Add({TEXT("Look"), LookKey, LookPad});
	OutRows.Add({TEXT("Jump / Mantle"), JoinKeys(KeyMap, TEXT("IA_Jump"), TEXT("Space")), JoinKeys(PadMap, TEXT("IA_Jump"), TEXT("A"))});
	OutRows.Add({TEXT("Crouch"), JoinKeys(KeyMap, TEXT("IA_Crouch"), TEXT("C / Left Ctrl")), JoinKeys(PadMap, TEXT("IA_Crouch"), TEXT("R3"))});
	OutRows.Add({TEXT("Jog"), JoinKeys(KeyMap, TEXT("IA_Jog"), TEXT("Left Shift")), JoinKeys(PadMap, TEXT("IA_Jog"), TEXT("L3"))});
	OutRows.Add({TEXT("Use / Talk"), InteractKey, InteractPad});
	OutRows.Add({TEXT("Clip in / Unclip"), TEXT("R / X"), FString::Printf(TEXT("Hold %s"), *InteractPad)});
	OutRows.Add({TEXT("Brake / Descend"), FString::Printf(TEXT("%s (Shift fast)"), *InteractKey), TEXT("LT")});
	OutRows.Add({TEXT("Climb / Change over"), TEXT("F"), TEXT("RT")});
	OutRows.Add({TEXT("Rebelay, knot / Deviation"), TEXT("B / V"), TEXT("RB / B")});
	OutRows.Add({TEXT("Head lamp"), TEXT("L"), TEXT("D-pad up")});
	OutRows.Add({TEXT("Look closely"), TEXT("Hold right click"), TEXT("Hold LT (off the rope)")});
	OutRows.Add({TEXT("Backpack / Papers"), FString::Printf(TEXT("Tab / %s"), *JournalKey), FString::Printf(TEXT("Y / %s"), *JournalPad)});
	OutRows.Add({TEXT("Flare / Lure / Rescue"), TEXT("G / T / Q"), TEXT("D-pad L / R / Down")});
	OutRows.Add({TEXT("Relay / Call out"), TEXT("Z / H"), TEXT("LB / Hold D-pad L")});
	OutRows.Add({TEXT("Pistol / Fire / Reload"), TEXT("1 / Left click / Y"), TEXT("LT / RT / RB")});
	OutRows.Add({TEXT("Pause"), TEXT("Esc"), TEXT("Start")});
}
