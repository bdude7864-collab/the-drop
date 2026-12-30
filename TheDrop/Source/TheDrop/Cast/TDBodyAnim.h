// THE DROP - the body of a person who moves: recorded loops, each faded in over the ones before it. The feet of somebody who stands
// stay where they are and step when they have to (TDFooting). On top of that the head turns to whoever they look at (shared between
// the two neck bones and the head), and there are the small things that go with a feeling and with words: breath, shoulders, a lean, a
// nod, a tremble. The face copies the head from here, and the collar goes along with it.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Cast/TDGaze.h"
#include "Cast/TDMood.h"
#include "TDBodyAnim.generated.h"

class UAnimSequence;

USTRUCT()
struct FTDBodyLoop
{
	GENERATED_BODY()

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> Sequence;

	float Time = 0.f;
	float Rate = 1.f;
	float Weight = 1.f;
};

UCLASS(Transient, NotBlueprintable)
class THEDROP_API UTDBodyAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	// Fades the loop in over BlendSeconds, StartAt (0 to 1) of the way into it. The loop that is playing only takes the new
	// rate, and one that is still fading out comes back from where it is.
	void Play(UAnimSequence* Sequence, float Rate, float BlendSeconds, float StartAt);

	// Plays a clip once over whatever the body does, which goes on beneath it. It is there at once and lets go towards its end, or
	// earlier: LeaveOnce says from how many seconds of the clip on the body has something better to do.
	void PlayOnce(UAnimSequence* Clip, float Most);
	void LeaveOnce(float From) { OnceLeaves = FMath::Min(OnceLeaves, From); }

	// They walk: Recording, somebody who walks on the spot, lies over the loops with Weight, 0 (they stand) to 1 (they stride out as far
	// as the one who was recorded). Phase, 0 to 1, is how far they are in their cycle of two steps; at 0 the left foot comes down.
	void Walk(UAnimSequence* Recording, float Phase, float Weight);

	void Advance(float DeltaSeconds);

	const TArray<FTDBodyLoop>& GetLoops() const { return Loops; }
	const FTDBodyLoop& GetOnce() const { return Once; }
	const FTDBodyLoop& GetGait() const { return Gait; }

	// Set on the game thread, used by the next evaluation.
	TD::Cast::GazePose Look;
	TD::Cast::FacePose Feels;
	// 0 to 1: how much the gaze has the head. The loops turn the head about by themselves; while somebody holds their eyes that has
	// to stop, or they would look past the one they look at.
	float Held = 0.f;
	// Whether the feet are to stay on the ground where they stand: not while the loop walks, kneels or lies. Haste, 0 to 1: how quickly
	// they step.
	bool bStands = false;
	float Haste = 0.f;

	// Which way the head turns: the MetaHuman looks along +Y in its own space, with +Z up and its right hand on the side of -X.
	static FQuat Towards(double Yaw, double Pitch);

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;

private:
	// The last one is what the body does now; the others are on their way out.
	UPROPERTY(Transient)
	TArray<FTDBodyLoop> Loops;

	UPROPERTY(Transient)
	FTDBodyLoop Once;

	UPROPERTY(Transient)
	FTDBodyLoop Gait;

	float GaitPhase = 0.f;
	int32 GaitCycle = 0;     // which of the recording's cycles they are in
	float OnceMost = 1.f;
	float OnceLeaves = 0.f;
	float FadeSeconds = 0.f;
};
