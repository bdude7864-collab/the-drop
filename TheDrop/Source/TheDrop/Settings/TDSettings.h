// THE DROP - Unreal bridge for player settings (Settings/TDSettingsData.h).
// Saved in GameUserSettings.ini [/Script/TheDrop.TDSettings] alongside UTDQuality, applied live to the renderer,
// window, audio device, player input, head motion and bottom-of-screen text widgets, and queried for bound controls.
#pragma once

#include "CoreMinimal.h"
#include "Settings/TDSettingsData.h"

class APlayerController;
class USoundClass;
class UWorld;

struct FTDControlRow
{
	FString Action;
	FString Keys;
	FString Pad;
};

DECLARE_MULTICAST_DELEGATE(FTDSettingsChanged);

class THEDROP_API FTDSettings
{
public:
	// Loads GameUserSettings.ini and applies startup settings once from UTDGameInstance::Init().
	static void Startup();
	static void Shutdown();

	static const TD::Settings::Values& Get();

	// Applies new values immediately, optionally saving to GameUserSettings.ini and resizing/switching window mode.
	static void Set(const TD::Settings::Values& NewValues, UWorld* World, bool bSave = true, bool bApplyWindow = false);

	static void StepField(TD::Settings::Field Which, int32 Dir, UWorld* World);
	static void SetFieldChoice(TD::Settings::Field Which, int32 ChoiceIndex, UWorld* World);
	static void SetFieldNormalized(TD::Settings::Field Which, float T01, UWorld* World);

	// Keeps TDSettings::Quality in step when TD_Quality or UTDQuality::Apply is called directly.
	static void SyncQuality(int32 QualityIndex, bool bSave);

	// Console helper for TD_Set <name> <value>. With Value empty, formats the named (or all) settings into OutSummary.
	static bool ApplyConsoleSet(const FString& Name, const FString& Value, UWorld* World, FString& OutSummary);

	// Applies mouse/pad look sensitivity, invert-Y and head movement to the active local player controller & pawn.
	static void ApplyToPlayer(APlayerController* PC);

	// Muffles ambient audio and attenuates the mix while the pause menu is up; restores everything on resume.
	static void SetPausedAudioMuffle(bool bPaused, UWorld* World);

	// Scale for subtitles, conversation lines and bottom prompts (Small / Normal / Large).
	static float GetWordSizeScale();

	// Dedicated root SoundClass for spoken voices so VoiceVolume and EffectsVolume scale independently under MasterVolume.
	static USoundClass* GetVoiceSoundClass();

	// Fired whenever any setting changes so open HUD / subtitle widgets refresh live.
	static FTDSettingsChanged& OnChanged();

	// Reads active key and pad bindings from IMC_Default / IMC_MouseLook plus C++ gear/rope bindings.
	static void GatherControls(TArray<FTDControlRow>& OutRows);
};
