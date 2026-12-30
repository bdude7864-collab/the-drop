// THE DROP - plays a cutscene that a script has laid out in its level: shots of a camera (Scene/TDShots) and cues, which are things that
// happen at a moment of it: an animation starts, a sound, the lamps go out, a building sinks, the kitchen tilts (Scene/TDCutRoom).
// The player's own body stays out of the way until it is over; holding a key skips it. Made for "Low Bank, 2:14 a.m." between the
// missions 1.1 and 1.2 (unreal/Python/td_ue_cutscene.py).
//
//   TD_Cut            plays it again from the beginning
//   TD_Cut 12.5       from there on
//   TD_Cut hold 12.5  shows that moment and stands still (what moves by physics or animation does not follow)
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Scene/TDShots.h"
#include "TDCutscene.generated.h"

class ATDCutRoom;
class STDCutText;
class UAudioComponent;
class UCineCameraComponent;
class USoundBase;

USTRUCT(BlueprintType)
struct FTDCutKey
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Time = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") FVector At = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") FVector LookAt = FVector::ForwardVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Fov = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Roll = 0.f;
};

USTRUCT(BlueprintType)
struct FTDCutShot
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") FName Name;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Seconds = 5.f;
	// How unsteady the hand is that holds the camera, 0 to 1
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Hand = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float FadeIn = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float FadeOut = 0.f;
	// The lens: f-number, and how far away it is sharp (cm); 0: on what it looks at
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Aperture = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Focus = 0.f;
	// Stops lighter or darker than the level
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Exposure = 0.f;
	// How fast the eye gets used to other light during the shot (its first moments are always quick); 0.02: not at all, so that dark stays dark
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Eye = 6.f;
	// The camera stands in the kitchen: how much of its tilt it takes part in, 0 to 1
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float RoomShare = 0.f;
	// Nothing to see, only to hear
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") bool bBlack = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") TArray<FTDCutKey> Keys;
};

UENUM(BlueprintType)
enum class ETDCut : uint8
{
	Animate,     // skeletal meshes with the tag play Asset once (none: the clip they were given), Amount times as fast
	Sink,        // actors with the tag go down by Amount cm and lean by Where (pitch, yaw, roll) in Seconds, slowly at first
	LampsOut,    // the actors with the tag, which are lights and things that glow, go out one after the other, from Where outwards, all within Seconds
	Lights,      // the lights of the actors with the tag flicker and end at Amount times their brightness, in Seconds
	Glow,        // the scalar Glow in the materials of the actors with the tag: to Amount in Seconds, failing like power fails
	Blackout,    // the city's windows: to Amount (0 to 1) in Seconds
	Weather,     // the number of the weather that the tag names (Puddles, Wetness, Rain, Gloom): to Amount in Seconds
	Haze,        // the fog: Amount times as thick as the level has it, in Seconds
	Sky,         // the light of the sky: Amount times as strong as the level has it, at once (none for a closed room: it leaks in)
	Show,        // actors with the tag appear (Amount above 0) or disappear
	Sound,       // Asset, as loud as Amount, at Where or, without a place, everywhere; Seconds: how long it takes to come up
	Hush,        // every sound with the tag goes away in Seconds
	Jolt,        // the camera is shaken: Amount 0 to 1, for Seconds
	Words,       // Text at the foot of the picture for Seconds
	RoomTilt,    // the kitchen goes to Amount degrees in Seconds; Where.X above 0: it falls into the new place and stops hard
	RoomLoose,   // its things obey gravity from now on
	RoomShake,   // it trembles: Amount 0 to 1, reached in Seconds
	RoomDark     // its lights flicker and go out in Seconds
};

USTRUCT(BlueprintType)
struct FTDCutCue
{
	GENERATED_BODY()

	// Seconds after the beginning of the shot; the shot's name empty: of the cutscene
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") FName Shot;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Time = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") ETDCut Do = ETDCut::Sound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") FName Tag;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Amount = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") float Seconds = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") FVector Where = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") TObjectPtr<UObject> Asset;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut") FText Text;
};

UCLASS()
class THEDROP_API ATDCutscene : public AActor
{
	GENERATED_BODY()

public:
	ATDCutscene();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut")
	TArray<FTDCutShot> Shots;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut")
	TArray<FTDCutCue> Cues;

	// Plays by itself when the level starts, after so many seconds of black in which textures arrive
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut")
	bool bPlayAtStart = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut", meta = (Units = "s"))
	float BlackFirst = 1.6f;

	// What of the streamed city is not there in this story: everything whose middle lies in one of these boxes
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut")
	TArray<FBox> NotThere;

	// The level that comes after it; empty: it stays black
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cut")
	FString ThenOpen;

	void Play(float From, bool bHold);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	struct FSinking
	{
		TWeakObjectPtr<AActor> Actor;
		FTransform From;
		float Down = 0.f;
		FRotator Lean = FRotator::ZeroRotator;
		float Seconds = 1.f;
		float Age = 0.f;
	};
	struct FGoingOut
	{
		TWeakObjectPtr<AActor> Actor;
		float At = 0.f;              // seconds from now
		float Flicker = 0.f;
		float Seed = 0.f;
	};
	struct FDimming
	{
		TWeakObjectPtr<class ULightComponent> Light;
		TWeakObjectPtr<class UMaterialInstanceDynamic> Mat;
		float From = 0.f;
		float To = 0.f;
		float Seconds = 1.f;
		float Age = 0.f;
		float Seed = 0.f;
	};

	struct FTurning                      // a number of the weather on its way
	{
		FName Name;
		float From = 0.f;
		float To = 0.f;
		float Seconds = 1.f;
		float Age = 0.f;
		bool bFails = false;         // like power fails, not evenly
	};

	void Lay();
	void Clear();
	void TakePlayer(bool bTake);
	void Do(const FTDCutCue& Cue);
	void Work(float DeltaSeconds);
	void Show(const TD::Scene::CameraPose& Pose);
	void StandBehindBlack();
	void SkipKey(float DeltaSeconds);
	void End();
	float CueTime(const FTDCutCue& Cue) const;

	UPROPERTY(VisibleAnywhere, Category = "Cut")
	TObjectPtr<UCineCameraComponent> Camera;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAudioComponent>> Playing;

	TArray<FName> PlayingTags;
	TWeakObjectPtr<ATDCutRoom> Room;
	TD::Scene::Shots Reel;
	TArray<int32> Order;             // the cues, by their time
	int32 NextCue = 0;
	float Clock = 0.f;
	float SinceCut = 0.f;
	float Wait = -1.f;               // black before the first picture
	float Waited = 0.f;
	bool bThere = false;             // the camera has stood at the first picture behind the black: no cut when it begins
	bool bRunning = false;
	bool bHolding = false;
	bool bOver = false;
	bool bCleared = false;
	float Skip = 0.f;
	float SkipShown = 0.f;

	TArray<FSinking> Sinking;
	TArray<FGoingOut> GoingOut;
	TArray<FDimming> Dimming;
	TArray<FTurning> Turning;
	struct FFog
	{
		TWeakObjectPtr<class UExponentialHeightFogComponent> Fog;
		float Usual = 0.f;
	};
	TArray<FFog> Fogs;
	struct FSkyShine
	{
		TWeakObjectPtr<class USkyLightComponent> Light;
		float Usual = 0.f;
	};
	TArray<FSkyShine> Skies;
	float HazeFrom = 1.f;
	float HazeTo = 1.f;
	float HazeNow = 1.f;
	float HazeSeconds = 1.f;
	float HazeAge = -1.f;

	TSharedPtr<STDCutText> Words;
};
