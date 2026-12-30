// THE DROP - rigging on the rope: rebelays and deviations, done step by step the way a caver does them.
// Wraps TD::Rig::Procedure (TDRigging.h, engine-agnostic and unit-tested) and applies its rope changes to the
// owner's UTDRopeComponent. While a procedure runs the hands are busy: descender locked, no ascending, no pushing off,
// and until the weight goes onto the bolt (or the rope into the deviation) the climber holds on there instead of
// swinging back under the rope.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TDRigging.h"
#include "TDRiggingComponent.generated.h"

class UTDRopeComponent;

UENUM(BlueprintType)
enum class ETDRigTask : uint8
{
	None,
	Rebelay,
	Deviation,
	RebelayUp,
	DeviationUp,
	ChangeToUp,
	ChangeToDown,
	LipUp,
	KnotDown,
	KnotUp
};

// Same order as TD::Rig::Step (checked by a static_assert in the .cpp).
UENUM(BlueprintType)
enum class ETDRigStep : uint8
{
	None,
	ClipCowstail,
	TieKnot,
	ClipKnot,
	TransferDescender,
	UnclipCowstail,
	ClipSling,
	ClipRope,
	MoveJammerAbove,
	MoveCrollAbove,
	UnclipFromDeviation,
	ReclipBelow,
	FitCroll,
	FitJammer,
	RemoveDescender,
	FitDescender,
	SitOnDescender,
	RemoveJammer,
	FeetOnLip,
	JammerOverLip,
	StandOverLip,
	AscendersAbove,
	WeightOnCroll,
	DescenderUnder,
	DownOntoIt,
	AscendersOff,
	JammerOverKnot,
	CrollOverKnot
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FTDRigStepSignature, ETDRigTask, Task, ETDRigStep, Step);

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDRiggingComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDRiggingComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// --- Step timings (s), a competent caver's while hanging on the rope ---
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.2"))
	float ClipCowstailSeconds = 2.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.2"))
	float TieKnotSeconds = 10.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.2"))
	float ClipKnotSeconds = 4.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.2"))
	float TransferDescenderSeconds = 8.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.2"))
	float UnclipCowstailSeconds = 2.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.2"))
	float ClipSlingSeconds = 3.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.2"))
	float ClipRopeSeconds = 3.f;

	// Going up past a rebelay: hand ascender above the knot, then stand up and move the chest ascender across.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.2"))
	float MoveJammerAboveSeconds = 4.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.2"))
	float MoveCrollAboveSeconds = 8.f;

	// Going up past a deviation: unclip the rope, clip it back in below you.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.2"))
	float UnclipFromDeviationSeconds = 3.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.2"))
	float ReclipBelowSeconds = 3.f;

	// --- Reach and gear ---
	// Harness (body centre) to bolt: an arm's length plus a lean.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Reach", meta=(ClampMin="50", ClampMax="200"))
	float ReachCm = 110.f;

	// A bolt lower than this below the harness: descend a little first.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Reach", meta=(ClampMin="0", ClampMax="150"))
	float MaxBoltBelowHarnessCm = 30.f;

	// A bolt higher than this above the harness is out of reach overhead.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Reach", meta=(ClampMin="20", ClampMax="200"))
	float MaxBoltAboveHarnessCm = 100.f;

	// Hang still (descender locked, no swing) before starting.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Reach", meta=(ClampMin="5"))
	float MaxStartSpeedCmPerSec = 30.f;

	// Deviation sling plus karabiner.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rigging|Gear", meta=(ClampMin="10", ClampMax="150"))
	float SlingLengthCm = 60.f;

	// Multiplies every step's time: above 1 when hurt, cold or exhausted (set by the body each frame).
	UPROPERTY(VisibleInstanceOnly, BlueprintReadWrite, Category="Rigging|Timing", meta=(ClampMin="0.5", ClampMax="4"))
	float TimeScale = 1.f;

	// --- Actions (each returns false if refused; GetLastProblemText says why) ---
	UFUNCTION(BlueprintCallable, Category="Rigging")
	bool BeginRebelay(FVector BoltWorld);

	UFUNCTION(BlueprintCallable, Category="Rigging")
	bool BeginDeviation(FVector BoltWorld);

	// On the way up: pass the rebelay knot just above (cowstail, hand ascender, chest ascender, cowstail off).
	UFUNCTION(BlueprintCallable, Category="Rigging")
	bool BeginRebelayUp();

	// On the way up: pass the deviation within reach above (unclip the rope, clip it back in below).
	UFUNCTION(BlueprintCallable, Category="Rigging")
	bool BeginDeviationUp();

	// On the way up, on the ascenders: get over the lip the rope bends round just above you, still on the rope.
	UFUNCTION(BlueprintCallable, Category="Rigging")
	bool BeginLipUp();

	// Past the knot that joins two ropes, whichever way you are going.
	UFUNCTION(BlueprintCallable, Category="Rigging")
	bool BeginKnot();

	// Changeover where you hang: onto the ascenders to climb (true) or onto the descender to go down (false).
	// Three timed steps either way, one per key press like the rest of the rigging.
	UFUNCTION(BlueprintCallable, Category="Rigging")
	bool BeginChangeover(bool bToAscent);

	// Starts the next step once the current one has finished.
	UFUNCTION(BlueprintCallable, Category="Rigging")
	bool AdvanceStep();

	// Backs out; refused once the descender is being moved to the rope below a rebelay knot.
	UFUNCTION(BlueprintCallable, Category="Rigging")
	bool CancelRigging();

	// --- State ---
	UFUNCTION(BlueprintPure, Category="Rigging")
	bool IsRigging() const { return Procedure.IsActive(); }

	UFUNCTION(BlueprintPure, Category="Rigging")
	bool IsStepRunning() const { return Procedure.IsStepRunning(); }

	UFUNCTION(BlueprintPure, Category="Rigging")
	bool CanCancel() const { return Procedure.CanCancel(); }

	UFUNCTION(BlueprintPure, Category="Rigging")
	ETDRigTask GetTask() const;

	UFUNCTION(BlueprintPure, Category="Rigging")
	ETDRigStep GetStep() const;

	UFUNCTION(BlueprintPure, Category="Rigging")
	ETDRigStep GetNextStep() const;

	UFUNCTION(BlueprintPure, Category="Rigging")
	int32 GetStepNumber() const { return Procedure.GetStepNumber(); }

	UFUNCTION(BlueprintPure, Category="Rigging")
	int32 GetStepCount() const { return Procedure.GetStepCount(); }

	UFUNCTION(BlueprintPure, Category="Rigging")
	float GetStepElapsedSeconds() const { return static_cast<float>(Procedure.GetStepElapsed()); }

	UFUNCTION(BlueprintPure, Category="Rigging")
	float GetStepDurationSeconds() const { return static_cast<float>(Procedure.GetStepDuration()); }

	// The steel in the rock that this is about; on the way up the knot there, or the deviation.
	FVector GetBoltWorld() const;
	// How a karabiner lies in it (TDRopeVisual::EyeNear); nothing if that is not known.
	FVector GetBoltAcross() const;

	UFUNCTION(BlueprintPure, Category="Rigging")
	ETDRigTask GetLastCompletedTask() const;

	// Player-facing instruction for a step ("Tie a figure-8 on a bight below you").
	UFUNCTION(BlueprintPure, Category="Rigging")
	static FString GetStepText(ETDRigStep Step);

	// Why the last request was refused or the procedure abandoned; empty if nothing went wrong.
	UFUNCTION(BlueprintPure, Category="Rigging")
	FString GetLastProblemText() const;

	// For hands/animation/audio: a step starts, a step finishes.
	UPROPERTY(BlueprintAssignable, Category="Rigging")
	FTDRigStepSignature OnStepStarted;

	UPROPERTY(BlueprintAssignable, Category="Rigging")
	FTDRigStepSignature OnStepFinished;

private:
	UTDRopeComponent* FindRope() const;
	void PushSettings();
	bool Begin(TD::Rig::Task Task, const FVector& BoltWorld);
	// Where the hanger actually is: the bolt's marker can sit inside the rock, but the hanger stands on its face.
	FVector OnRockFace(const FVector& BoltWorld) const;
	bool KnowsSteel() const;
	bool BeginUp(TD::Rig::Task Kind);
	bool Started(UTDRopeComponent* Rope);
	bool Note(TD::Rig::Refusal Result);

	FVector Steel = FVector::ZeroVector, Across = FVector::ZeroVector;      // of the bolt he last began to work at
	TD::Rig::Procedure Procedure;
	TD::Rig::Refusal LastProblem = TD::Rig::Refusal::None;
};
