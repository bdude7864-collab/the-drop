// THE DROP - game instance. Owns the loading screen: every map load shows the destination's name and depth over one
// card, rendered by the movie player on its own thread while the map streams in. A card is the destination's key art
// with a rope-craft tip, a story document the player has found (evidence), or, once they have met a Glim, a half-seen
// shot of one with a survival line. Story progress (found evidence, met a Glim) is saved in the TD_Progress slot.
// Defaults live in the constructor; Config/DefaultGame.ini [/Script/TheDrop.TDGameInstance] can override them.
#pragma once

#include "CoreMinimal.h"
#include "Body/TDCold.h"
#include "Body/TDTired.h"
#include "Engine/GameInstance.h"
#include "Styling/SlateBrush.h"
#include "Containers/Ticker.h"
#include "TDGameInstance.generated.h"

class UTexture2D;
class USoundBase;
class UAudioComponent;
class UMaterialParameterCollection;
class UMaterialParameterCollectionInstance;
class ACameraActor;
class APlayerController;
class APawn;
class IInputProcessor;
class STDHomeScreen;
class STDPauseMenu;
class STDEndCard;
class ATDPerson;
struct FKey;
struct FStreamableHandle;

USTRUCT()
struct FTDLoadingSpot
{
	GENERATED_BODY()

	// Map asset name, e.g. L_HalloranCourt.
	UPROPERTY(EditAnywhere, Category="Loading Screen")
	FString Map;

	UPROPERTY(EditAnywhere, Category="Loading Screen")
	FString Place;

	UPROPERTY(EditAnywhere, Category="Loading Screen")
	FString Depth;

	// How far down the destination is (m). Deeper places make the loading screen colder, darker and less steady.
	UPROPERTY(EditAnywhere, Category="Loading Screen")
	float DepthMetres = 0.f;

	UPROPERTY(EditAnywhere, Category="Loading Screen")
	TSoftObjectPtr<UTexture2D> Image;

	// No picture at all, not even the default one: both show the hole, and mission 1.1 plays before it is there.
	UPROPERTY(EditAnywhere, Category="Loading Screen")
	bool bNoPicture = false;
};

// A loading-screen card that replaces the key art and tip: a found document or a creature glimpse.
USTRUCT()
struct FTDLoadingCard
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category="Loading Screen")
	FString Id;

	// Small line above the caption, e.g. "EVIDENCE  ·  A MINER'S DIARY, 1893".
	UPROPERTY(EditAnywhere, Category="Loading Screen")
	FString Kicker;

	UPROPERTY(EditAnywhere, Category="Loading Screen")
	FString Caption;

	UPROPERTY(EditAnywhere, Category="Loading Screen")
	TSoftObjectPtr<UTexture2D> Image;

	// Only once the player has met a Glim (creature lore).
	UPROPERTY(EditAnywhere, Category="Loading Screen")
	bool bAfterGlim = false;
};

UCLASS(Config=Game)
class THEDROP_API UTDGameInstance : public UGameInstance
{
	GENERATED_BODY()

public:
	UTDGameInstance();

	virtual void Init() override;
	virtual void Shutdown() override;

	// Shortest time the loading screen stays up (s), so the tip can be read even when a map loads in a blink.
	UPROPERTY(EditAnywhere, Config, Category="Loading Screen", meta=(ClampMin="0"))
	float MinimumLoadingScreenSeconds = 4.f;

	UPROPERTY(EditAnywhere, Config, Category="Loading Screen")
	TArray<FTDLoadingSpot> Spots;

	// Key art for maps with no spot of their own.
	UPROPERTY(EditAnywhere, Config, Category="Loading Screen")
	TSoftObjectPtr<UTexture2D> DefaultImage;

	UPROPERTY(EditAnywhere, Config, Category="Loading Screen")
	TArray<FString> Tips;

	// Tips that only make sense once the story is under way (Glims, looters, the water): shown from about a quarter in,
	// or once a Glim has been met.
	UPROPERTY(EditAnywhere, Config, Category="Loading Screen")
	TArray<FString> DeepTips;

	// Story documents; a card only shows once the player has found that document.
	UPROPERTY(EditAnywhere, Config, Category="Loading Screen")
	TArray<FTDLoadingCard> Evidence;

	// Half-seen Glims with a survival line; only after the first encounter.
	UPROPERTY(EditAnywhere, Config, Category="Loading Screen")
	TArray<FTDLoadingCard> Glimpses;

	// Share of map loads that show a creature glimpse / a found document instead of the key art and a tip.
	UPROPERTY(EditAnywhere, Config, Category="Loading Screen", meta=(ClampMin="0", ClampMax="1"))
	float GlimpseShare = 0.2f;

	UPROPERTY(EditAnywhere, Config, Category="Loading Screen", meta=(ClampMin="0", ClampMax="1"))
	float EvidenceShare = 0.35f;

	// Story progress, saved as it changes.
	UFUNCTION(BlueprintCallable, Category="Progress")
	void FindEvidence(const FString& Id);

	UFUNCTION(BlueprintCallable, Category="Progress")
	void MarkGlimMet();

	UFUNCTION(BlueprintPure, Category="Progress")
	bool HasFoundEvidence(const FString& Id) const { return FoundEvidence.Contains(Id); }

	UFUNCTION(BlueprintPure, Category="Progress")
	bool HasMetGlim() const { return bMetGlim; }

	// A paper picked up (a row of DT_TD_Papers, "P07"). Saved at once; true the first time it is found.
	UFUNCTION(BlueprintCallable, Category="Progress")
	bool FindPaper(FName Id);

	UFUNCTION(BlueprintPure, Category="Progress")
	bool HasFoundPaper(FName Id) const { return FoundPapers.Contains(Id); }

	// 0 at the start of the story, 1 with every paper and document found and a Glim met. Drives the loading screen.
	UFUNCTION(BlueprintPure, Category="Progress")
	float GetStoryProgress() const;

	const TArray<FName>& GetFoundPapers() const { return FoundPapers; }

	// Workbench upgrades: done for good, saved at once.
	UFUNCTION(BlueprintPure, Category="Progress")
	bool HasUpgrade(FName Id) const { return Upgrades.Contains(Id); }

	UFUNCTION(BlueprintCallable, Category="Progress")
	void AddUpgrade(FName Id);

	const TArray<FName>& GetUpgrades() const { return Upgrades; }

	// Camps: the last one you reached is where you come to after a Glim gets you. Saved at once.
	void ReachCamp(const class ATDCamp* Camp, APawn* Who);
	void SaveAtCamp(const class ATDCamp* Camp, APawn* Who);
	// Puts Who on their feet at the last camp when it's in this level and returns true; false: come to where you fell.
	bool WakeAtCamp(APawn* Who);
	bool HasCamp() const { return !CampLevel.IsEmpty(); }

	// The pistol: found once, yours for good. Saved at once.
	bool HasPistol() const { return bHasPistol; }
	void FindPistol();

	// The missions in a row (Mission/TDMissionRow has their order and levels). The last one whose level started; it is
	// saved, and Continue on the home screen goes there. None: no mission yet.
	UFUNCTION(BlueprintPure, Category="Progress")
	FName GetMission() const { return Mission; }

	// Fades to black in FadeSeconds and opens a level behind the loading screen: a map's short name or its whole path.
	// False, with a line in the log, when there is no such level: you stay where you are.
	UFUNCTION(BlueprintCallable, Category="Progress")
	bool TravelTo(const FString& Level, float FadeSeconds = 1.f);

	// A mission is over: on to the one after it, WaitSeconds from now (the last words over the radio), when its level is
	// there. Else it says so in the log and you stay.
	UFUNCTION(BlueprintCallable, Category="Progress")
	bool MissionDone(FName Id, float WaitSeconds = 0.f);

	// The last mission there is has been played: a few words on black, and then home. TD_End on the console.
	UFUNCTION(Exec)
	void TD_End();

	// What he has done that somebody will remember in a later mission: kept in the save, once each.
	void Remember(FName What);
	bool Remembers(FName What) const { return Remembered.Contains(What); }
	const TArray<FName>& GetRemembered() const { return Remembered; }           // in the order in which it happened
	// Something that is remembered as one of many ("Plan_1-|211..."): what stands after the first part, or nothing; and that is forgotten.
	FString RecallAfter(const TCHAR* First) const;
	void ForgetAfter(const TCHAR* First);

	// New game without the wipe: mission 1.1 from the start.
	bool OpenFirstMission();

	// Continue: the level of the last mission reached. False when there is none, or you are in it already.
	bool OpenLastMission();

	// Console: which mission you are at and which comes next; "new" is New game without the wipe, "continue" what
	// Continue does, "done" goes on as at the end of the mission, "M12" goes to that mission.
	UFUNCTION(Exec)
	void TD_Mission(const FString& What = TEXT(""));

	// Console, for scripted tests over several levels: runs a command so many seconds after that level has started ('+'
	// stands for a space): TD_In L_M1_TheEdge 8 TD_Shot
	UFUNCTION(Exec)
	void TD_In(const FString& Level, float Seconds, const FString& Command);

	// Console, for testing: TD_FindEvidence <Id|All>, TD_MeetGlim, TD_ResetProgress, TD_NextLoadingCard <Id|Tip>.
	UFUNCTION(Exec)
	void TD_FindEvidence(const FString& Id);

	UFUNCTION(Exec)
	void TD_MeetGlim();

	UFUNCTION(Exec)
	void TD_ResetProgress();

	UFUNCTION(Exec)
	void TD_NextLoadingCard(const FString& Id);

	// Quality preset: TD_Quality Low|Medium|High|Epic (saved), TD_Quality with nothing says which one is on.
	UFUNCTION(Exec)
	void TD_Quality(const FString& Preset);

	// Home screen: shown once a run, over the first map, with the street behind it (STDHomeScreen). -TDNoHome on the
	// command line skips it; TD_Home brings it back.
	UFUNCTION(Exec)
	void TD_Home();

	// Pokes the home screen's fish, as a click on it does (for scripted tests).
	UFUNCTION(Exec)
	void TD_HomeFish();

	// Presses a key on the home screen (for scripted tests): TD_HomeKey up | down | left | right | enter | esc | q | e | page0 | page1 | page2
	UFUNCTION(Exec)
	void TD_HomeKey(const FString& Key);

	// Pause menu: TD_Pause toggles, or open | resume | esc | start | up | down | left | right | enter | back | q | e | page0..2 | shot | status.
	UFUNCTION(Exec)
	void TD_Pause(const FString& Action = TEXT(""));

	// Player settings: TD_Set [name] [value], e.g. TD_Set brightness 2.35, TD_Set words large, TD_Set voices 80.
	UFUNCTION(Exec)
	void TD_Set(const FString& Name = TEXT(""), const FString& Value = TEXT(""));

	// Runs a console command Seconds of real wall-clock time from now (ticks even while paused; '+' stands for space).
	UFUNCTION(Exec)
	void TD_RealLater(float Seconds, const FString& Command);

	bool IsPauseOpen() const { return Pause.IsValid(); }
	bool CanOpenPauseFromInput() const;
	void OpenPauseMenu();
	void ClosePauseMenu(bool bRestoreGameInput = true);
	void PressPauseKey(const FKey& Key);

	// Moves the home screen's camera and Eli in front of it, to find the picture: TD_HomeStage x y z pitch yaw fov, Eli's x y yaw
	UFUNCTION(Exec)
	void TD_HomeStage(float X, float Y, float Z, float Pitch, float Yaw, float Fov, float EliX, float EliY, float EliYaw);

	// What the fish says when it's poked. unreal/Python/td_ue_home.py imports it from export/audio/S_TD_Fish.wav (a
	// synthesized stand-in until that file is replaced).
	UPROPERTY(EditAnywhere, Config, Category="Home Screen", meta=(AllowedClasses="/Script/Engine.SoundBase"))
	FSoftObjectPath HomeFishSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/UI/S_TD_Fish.S_TD_Fish"));

	// Weather. "damp": an overcast, wet day (MPC_TD_Weather wets the streets and pools water on flat ground; the sun
	// goes behind cloud, the light turns low, soft and cold, and the air thickens). "rain [0..1]": damp plus falling
	// rain (MPC scalar Rain, default 1, and open/sheltered rain loops). "dry" puts back the level's own. All ease over ~4 s.
	// "night [0..1]" only sets the scalar Night, at once: the night dome over the city, for testing it.
	UFUNCTION(Exec)
	void TD_Weather(const FString& Mode = TEXT(""), float Amount = -1.f);

	// How hard it rains, 0 to 1, and how far whoever watches is under a roof (1; only looked at while it rains).
	float GetRain() const { return WeatherCur.Rain; }
	float GetRainShelter() const { return RainShelterMix; }

	// How cold and how tired Eli was when he left the last level (Body/TDColdComponent and TDTiredComponent keep it here).
	TOptional<TD::Body::ColdSave> KeptCold;
	TOptional<TD::Body::TiredSave> KeptTired;

	// Sets MPC_TD_Weather values immediately without easing and drives the rain loops/shelter crossfade while leaving
	// the level's own lighting, fog and post-process untouched (used by ATDNightLevel).
	void SetWeatherImmediate(float InWetness, float InPuddles, float InGloom, float InRain, float InNight, float InBlackout = 0.f, bool bLeaveLightsAlone = true);

	// Where the city lies in this level: the middle of the hole and the city's yaw in degrees (MPC vector HoleCentre). The
	// windows measure their distance from it for Blackout, and the rain map and the puddles follow the streets with it.
	void SetWeatherPlace(const FVector& HoleCentre, float CityYaw);

	// The power in the streets round the hole: 0 on, 1 gone (MPC scalar Blackout). Set at once and kept by TD_Weather.
	void SetBlackout(float Blackout01);

	// 12 dB audio ducking during Mission 1.3 call-out silent listening (1.0 normal, ~0.25 ducked).
	void SetListeningDuck(float LinearGain);

	// Muffles rain and cave ambience into the distance while Eli sleeps at a camp (0 awake .. 1 deep sleep).
	void SetSleepAudioMuffle(float Muffle01);

	// Where the home screen's camera looks from (Unreal cm) and its lens: at eye height in the middle of Halloran Road, with
	// Eli in front of it and the road behind him. It drifts a little while the menu is up.
	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	FVector HomeCameraLocation = FVector(-600.0, 640.0, 160.0);

	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	FRotator HomeCameraRotation = FRotator(-1.0, -6.5, 0.0);

	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	float HomeCameraFov = 43.f;

	// How much the camera drifts: 1 is for a view of the whole street, close to a person it has to be far less.
	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	float HomeCameraDrift = 0.10f;

	// The lens is wide open and sharp on Eli (full frame, f-number). 0: everything is sharp.
	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	float HomeCameraFstop = 4.5f;

	// A soft light beside the camera, as a photographer would hold a white board there: this share of the sun's light reaches his face,
	// which would lie in the black shadow of his helmet otherwise. 0: none.
	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	float HomeFillShare = 0.12f;

	// Eli himself stands in the picture: his MetaHuman, his clothes, his helmet and how he stands. Without a MetaHuman set, nobody does.
	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	FSoftClassPath HomeEliHuman = FSoftClassPath(TEXT("/Game/TheDrop/Characters/MetaHumans/Built/Eli/BP_Eli.BP_Eli_C"));

	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	FSoftObjectPath HomeEliKit = FSoftObjectPath(TEXT("/Game/TheDrop/Characters/Eli/Kit/SKM_Eli_Kit.SKM_Eli_Kit"));

	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	FSoftObjectPath HomeEliHelmet = FSoftObjectPath(TEXT("/Game/TheDrop/Characters/Eli/Kit/SM_Eli_Helmet.SM_Eli_Helmet"));

	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	FSoftObjectPath HomeEliIdle = FSoftObjectPath(TEXT("/Game/TheDrop/Characters/Eli/Kit/AS_TD_Eli_Idle.AS_TD_Eli_Idle"));

	// Where he stands (the ground under it is found) and which way he faces.
	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	FVector HomeEliLocation = FVector(-332.0, 666.0, 10.0);

	UPROPERTY(EditAnywhere, Config, Category="Home Screen")
	float HomeEliYaw = 166.f;

	// The words of a first visit are over the picture: what has to be seen from its beginning waits until they are gone.
	bool IsWarmingUp() const { return Warm.IsValid(); }

private:
	// the level's own light and fog as they were before TD_Weather changed them: A is the intensity or the fog's
	// density, B the sun's angle or the distance the fog starts at
	struct FTDDryLight
	{
		float A = 0.f;
		float B = 0.f;
		FLinearColor Color = FLinearColor::White;
	};
	struct FTDWeatherValues
	{
		float Wetness = 0.f;
		float Puddles = 0.f;
		float Gloom = 0.f;
		float Rain = 0.f;
		float Night = 0.f;
		float Blackout = 0.f;
	};
	TMap<TWeakObjectPtr<UActorComponent>, FTDDryLight> WeatherDry;
	// TD_Weather's own unbound post-process volume (low key: darker, drained of colour); gone again when dry
	TWeakObjectPtr<class APostProcessVolume> WeatherPP;
	TWeakObjectPtr<UWorld> WeatherWorld;
	TWeakObjectPtr<UMaterialParameterCollection> WeatherMpc;
	FTDWeatherValues WeatherFrom;
	FTDWeatherValues WeatherCur;
	FTDWeatherValues WeatherTarget;
	float WeatherEaseElapsed = 0.f;
	bool bWeatherEasing = false;
	bool bWeatherLeaveLightsAlone = false;
	bool bWarnedNoRainParam = false;
	bool bWarnedNoNightParam = false;
	bool bWarnedNoBlackoutParam = false;
	bool bWarnedNoHoleParam = false;

	// Rain loops (/Game/TheDrop/Audio/Weather/S_TD_Rain_Open and S_TD_Rain_Under), crossfaded by a 40 m upward shelter trace.
	UPROPERTY(Transient)
	TObjectPtr<USoundBase> RainOpenSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> RainUnderSound;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> RainOpenAudio;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> RainUnderAudio;

	bool bTriedRainOpen = false;
	bool bTriedRainUnder = false;
	bool bRainSheltered = false;
	bool bRainShelterInit = false;
	float RainShelterMix = 0.f;      // 0 = open sky, 1 = under a roof; fades over ~0.5 s
	float RainTraceCountdown = 0.f;
	float RainListeningDuck = 1.f;
	float RainSleepDuck = 1.f;
	struct FSavedSleepAudio
	{
		float Volume = 1.f;
		float LowPassHz = 20000.f;
		bool bLowPass = false;
	};
	TMap<TWeakObjectPtr<UAudioComponent>, FSavedSleepAudio> SleepMuffledAudio;

	UMaterialParameterCollectionInstance* WeatherInstance(UWorld* World);
	void TickWeather(float DeltaTime);
	void ApplyWeather(UWorld* World);
	void UpdateRainSound(UWorld* World, float DeltaTime);
	void StopRainSound();

	void BeginLoadingScreen(const FString& MapName);
	void EndLoadingScreen(UWorld* LoadedWorld);
	// A level has started: remembers its mission, comes up out of the black, runs what TD_In has for it.
	void LevelStarted(UWorld* World);
	const FTDLoadingSpot* FindSpot(const FString& MapName) const;
	const FTDLoadingCard* PickCard();
	void LoadProgress();
	void SaveProgress() const;

	TSet<FString> FoundEvidence;
	TArray<FName> FoundPapers;
	TArray<FName> Upgrades;
	bool bMetGlim = false;
	FString CampLevel;
	FString CampName;
	FTransform CampWake;
	bool bHasPistol = false;
	FName Mission;
	TArray<FName> Remembered;
	bool bTravelling = false;   // on the way to another level: from the fade until that level has started
	struct FTDInLevel
	{
		FString Level;
		float Seconds = 0.f;
		FString Command;
	};
	TArray<FTDInLevel> InLevel;   // TD_In
	FString ForcedCard;
	FString LastCard;

	// Keeps the key art loaded while the brush points at it.
	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> LoadingImage;

	FSlateBrush LoadingBrush;

	// The last paper read, pinned to the corner of the loading screen.
	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> LoadingPaperImage;

	FSlateBrush LoadingPaperBrush;
	int32 LastTip = INDEX_NONE;
	bool bShowing = false;

	bool TickHome(float DeltaTime);
	void ShowHomeScreen();
	void PlaceHomeCamera();
	void EndHomeCamera();
	void CloseHomeScreen();
	void HomeAction(int32 Action);
	void HomeFish();

	TSharedPtr<STDHomeScreen> Home;
	TSharedPtr<STDPauseMenu> Pause;
	TSharedPtr<IInputProcessor> PauseInputProcessor;
	TWeakObjectPtr<APlayerController> SettingsAppliedPC;
	TWeakObjectPtr<APawn> SettingsAppliedPawn;
	struct FTDRealLaterCmd
	{
		double RunAt = 0.0;
		FString Command;
	};
	TArray<FTDRealLaterCmd> RealLater;
	bool bWakeAtCampOnLoad = false;
	bool bRainPausedMuffle = false;
	void PauseAction(int32 Action);
	void GoHome();          // to the home screen and the level it stands in
	void EndCardDone();
	TSharedPtr<STDEndCard> End;

	// The first time a level is drawn on a computer the graphics driver builds what its light needs, and for some seconds (eighteen on our laptop) nothing
	// moves. The picture stays out for three frames, a few words stand there instead, and they go when the frames come one after the other again.
	void WarmUp(const FString& Level);
	void TickWarmUp();
	void EndWarmUp();
	TSharedPtr<SWidget> Warm;
	FString WarmLevel;
	int32 WarmFrames = 0;
	int32 WarmCalm = 0;
	double WarmFrom = 0.0;
	double WarmLast = 0.0;
	void SetRainPausedMuffle(bool bMuffled);

	TWeakObjectPtr<ACameraActor> HomeCamera;
	TWeakObjectPtr<ATDPerson> HomeEli;
	TWeakObjectPtr<APawn> HomeHiddenPawn;
	TSharedPtr<FStreamableHandle> HomeEliLoading;
	FTSTicker::FDelegateHandle HomeTicker;
	double HomeTime = 0.0;
	double HomeCameraKillAt = -1.0;
	bool bHomeWanted = false;
	FDelegateHandle PreLoadHandle;
	FDelegateHandle PostLoadHandle;
};
