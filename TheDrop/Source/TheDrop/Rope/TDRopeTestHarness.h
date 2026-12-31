// THE DROP - M0 rope test harness. Drop one into a level (the import script puts one in L_M0_RopeLab):
// it gives the player pawn a UTDRopeComponent and drives it from the keyboard, so rope v1 can be
// tested before the real input actions and Blueprints exist.
//   R          clip in to the nearest TD_Anchor
//   E          hold: release the brake (descend)      Shift+E: run it fast
//   F          hold: ascend (frog strokes)
//   X          unclip (only with your weight off the rope: a loaded descender can't be taken off)
//   B          rig a rebelay at the nearest rebelay bolt, then B again for each next step (UTDRiggingComponent);
//              climbing up with a rebelay knot just above, B passes it instead
//   V          rig a deviation at the nearest deviation bolt, then V again for the next step; climbing up to one, V passes it
//   Backspace  back out of the rigging (until the descender is being moved)
//   WASD       push off / walk along the wall / pump a swing (handled by the rope component; not while rigging)
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDRopeTestHarness.generated.h"

class APawn;
struct FKey;
class UTDRopeComponent;
class UTDRiggingComponent;

UCLASS()
class THEDROP_API ATDRopeTestHarness : public AActor
{
	GENERATED_BODY()

public:
	ATDRopeTestHarness();

	virtual void Tick(float DeltaSeconds) override;

	// Scripted rope input for tests (TD_Rope on the character): "clip" clips in like R, "down" feeds rope like holding
	// E for Seconds, "up" holds F for Seconds and presses it twice a second (changeover steps, then the climb), "lip"
	// presses B twice a second for Seconds (getting over an edge or past a knot), "out" takes the descender off like X.
	// Returns false for an unknown mode.
	bool ScriptRope(const FString& Mode, float Seconds);

	UPROPERTY(EditAnywhere, Category="Rope Test", meta=(ClampMin="5", ClampMax="80"))
	float AscendStrokeCm = 40.f;

	// Seconds between strokes while F is held (0.35 s ~ 1.1 m/s, a fit caver on a frog rig).
	UPROPERTY(EditAnywhere, Category="Rope Test", meta=(ClampMin="0.1", ClampMax="3"))
	float AscendStrokeInterval = 0.35f;

	// Descender feed while E is held (0 = locked, 1 = free-running).
	UPROPERTY(EditAnywhere, Category="Rope Test", meta=(ClampMin="0", ClampMax="1"))
	float ControlledFeed = 0.85f;

	// Extra rope paid out on clip-in so the rope starts slightly slack.
	UPROPERTY(EditAnywhere, Category="Rope Test", meta=(ClampMin="0"))
	float SlackOnClipInCm = 30.f;

	// Start the level already on rope: on the first tick the player is clipped in to the nearest anchor with the rope
	// just taut (mission 1.1 opens with Eli hanging under the Graybridge deck).
	UPROPERTY(EditAnywhere, Category="Rope Test")
	bool bClipInAtStart = false;

	// What the player last used, for prompts written for a pad or for keys (mission prompts ask this).
	bool IsUsingPad() const { return bPadPrompts; }

	// The menus say what was pressed in them: whoever chose New Game with a pad reads the pad's buttons from the first prompt on.
	static void NotePressed(const FKey& Key);
	static bool WasPadLast() { return bPadPrompts; }

	UPROPERTY(EditAnywhere, Category="Rope Test")
	FName AnchorTag = TEXT("TD_Anchor");

	// How far off an anchor can be clipped in to, cm. 0: any distance (the rope lab).
	UPROPERTY(EditAnywhere, Category="Rope Test", meta=(ClampMin="0"))
	float ClipReachCm = 0.f;

	UPROPERTY(EditAnywhere, Category="Rope Test")
	bool bShowReadout = false;

	// How far to look for a rebelay or deviation bolt. Whether it is actually within reach (an arm's length) is the
	// rigging component's call, so a bolt just out of reach says so instead of "no bolt".
	UPROPERTY(EditAnywhere, Category="Rope Test", meta=(ClampMin="50"))
	float BoltSearchRadiusCm = 300.f;

	// How far the rope's hanging point (hanger and karabiner) sits off the surface the bolt is in.
	UPROPERTY(EditAnywhere, Category="Rope Test")
	float BoltEyeCm = 14.f;

private:
	UTDRopeComponent* FindOrAddRope(APawn* Pawn);
	UTDRiggingComponent* FindOrAddRigging(APawn* Pawn);
	void Say(const FString& Message);
	bool FindNearestAnchor(const FVector& From, FVector& OutAnchor) const;
	// Nearest anchor carrying both AnchorTag and Type (the anchor's kind from the rope lab export) within MaxDistCm.
	bool FindAnchorOfType(const FVector& From, FName Type, float MaxDistCm, FVector& OutAnchor) const;

	UPROPERTY(Transient)
	TObjectPtr<UTDRopeComponent> Rope;

	UPROPERTY(Transient)
	TObjectPtr<UTDRiggingComponent> Rigging;

	float AscendCooldown = 0.f;
	// pad: how long X has been held (held 0.5 s it clips in or out; a tap is still Interact), and whether the
	// pad was the last thing used, for the prompts
	float ClipHold = 0.f;
	inline static bool bPadPrompts = false;   // one for the whole game: a new level brings a new harness, but not another player
	bool bPadFeedLatched = false;   // LT held through a changeover: no feed until it's released
	bool bEUses = false;            // E has taken hold of something: it doesn't let the rope run until it's released
	bool bXUses = false;            // the same for the pad's X, which clips in and out
	int32 StartSlackTicks = 0;      // ticks until the start rope is re-measured along its real path
	// TD_Rope's queued presses, used up on the next tick, and the time left on a scripted feed
	bool bStartClipDone = false;
	bool bScriptClip = false;
	bool bScriptOut = false;
	float ScriptFeedSeconds = 0.f;
	float ScriptUpSeconds = 0.f;
	float ScriptLipSeconds = 0.f;
	float ScriptPulse = 0.f;
	bool bWasRigging = false;
	bool bWasAtJoint = false;
	FString LastAction;
	float LastActionTime = -100.f;
};
