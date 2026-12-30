// THE DROP - bus 41 on its shelf of rubble. It is not at rest: it gives by centimetres, and in the end it goes.
// The actor stands where the bus's own origin is, turned as the bus is. Everything with the tag TD_Bus41 belongs to it (the shell, the
// seats, the lights, the people, the spots, the sounds) and moves with it as one body; whoever stands in it goes along.
// Console: TD_Bus shift [strength] | bell | go | back (as it lay at the start) | weight <0-1>.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDBusShift.generated.h"

class ATDCharacter;
class UAudioComponent;
class ULightComponent;
class USoundAttenuation;
class USoundBase;
class UTDDustComponent;

DECLARE_MULTICAST_DELEGATE(FTDBusGone);

UCLASS()
class THEDROP_API ATDBusShift : public AActor
{
	GENERATED_BODY()

public:
	ATDBusShift();

	// Where the tail rests (world), and which way it slides (unit vector, down the slope).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Bus")
	FVector Pivot = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Bus")
	FVector SlideDir = FVector(1.0, 0.0, -0.4);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Bus", meta=(ClampMin="0", ForceUnits="cm"))
	float MaxSlideCm = 85.f;

	// Where the shelf ends under the bus (world).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Bus")
	FVector Lip = FVector::ZeroVector;

	// How far under the lip it ends (cm).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Bus", meta=(ClampMin="200", ForceUnits="cm"))
	float FallDepth = 3300.f;

	// Half the room inside, round the bus's origin (cm: along it, across it, up): whoever is in there goes along and has to hold on.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Bus")
	FVector RoomFrom = FVector(-570.0, -125.0, 20.0);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Bus")
	FVector RoomTo = FVector(570.0, 125.0, 275.0);

	// It gives: a groan, 3 to 14 cm down the slope, the nose a little lower, the lights flicker. Strength 0 to 1.
	void Shift(float Strength);
	// How much weight is still at the back. Under 0.4 it gives by itself now and then.
	void SetWeightBack(float Share);
	// The bell, and the sign over the gangway: Stopping.
	void Bell();
	// The slab lets go.
	void Go();
	// One thing of the bus moves in it (a seat jumps back on its rail): By in the bus's own frame, cm.
	void Nudge(AActor* What, const FVector& By, float Seconds);
	// As it lay at the start.
	void Restore();

	bool IsGoing() const { return Phase == EPhase::Sliding || Phase == EPhase::Falling; }
	bool IsGone() const { return Phase == EPhase::Gone; }
	float GetSlide() const { return Slide; }
	bool IsInside(const FVector& At) const;
	// The bus as it stands now: its origin, its turn.
	FTransform GetBus() const { return Now; }
	// As it was placed in the level.
	FTransform GetPlaced() const { return HasActorBegunPlay() ? Start : FTransform(GetActorRotation(), GetActorLocation()); }

	FTDBusGone OnGone;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	enum class EPhase : uint8 { Resting, Shifting, Sliding, Falling, Gone };

	struct FPart
	{
		TWeakObjectPtr<AActor> Actor;
		FTransform Off;                  // from the bus
		bool bHangs = false;             // TD_HangsFree: it swings
		FVector By = FVector::ZeroVector;      // what is left of a nudge
		float ByFor = 0.f;
	};
	struct FBurning
	{
		TWeakObjectPtr<ULightComponent> Light;
		float Full = 0.f;
	};

	void Gather();
	void MoveAll();
	void TickShift(float DeltaSeconds, ATDCharacter* Who);
	void TickGo(float DeltaSeconds, ATDCharacter* Who);
	void TickLights(float DeltaSeconds);
	void TickHold(float DeltaSeconds, ATDCharacter* Who);
	void PushClear(ATDCharacter* Who, float DeltaSeconds);
	void SetStoppingSign(bool bOn);
	void Say(const TCHAR* Name, const FVector& At, float Loud, float Pitch = 1.f);
	void End();

	EPhase Phase = EPhase::Resting;
	TArray<FPart> Parts;
	TArray<FBurning> Lights;
	FTransform Start;                    // the bus as it was placed
	FTransform Now;
	FVector Slope = FVector::ForwardVector;
	FVector SideAxis = FVector::RightVector;   // of the bus, level: the nose goes down about it

	float Slide = 0.f;                   // cm since the start
	float Sink = 0.f;                    // degrees the nose has gone down since the start
	float FromSlide = 0.f, ToSlide = 0.f, FromSink = 0.f, ToSink = 0.f;
	float ShiftFor = 0.f, ShiftLong = 1.f, ShiftHard = 0.f;
	float WeightBack = 1.f;
	float NextSelf = 40.f;
	float Flicker = 0.f;                 // s the lights still flicker
	float HoldOn = 0.f;                  // s in which he cannot walk
	bool bHolding = false;
	float Lean = 0.f;
	float Swing = 0.f, SwingSpeed = 0.f;

	float GoFor = 0.f;
	float FallFor = 0.f;
	FVector FallSpeed = FVector::ZeroVector;
	float Turning = 0.f;                 // deg/s the nose goes down with
	float Tipped = 0.f;                  // degrees more than Sink
	float EchoIn = -1.f;
	float DustAt = 0.f;      // how far it had slid when it last threw up a cloud
	float DustIn = -1.f;
	int32 Late = 0;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Fade;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Grinding;

	UPROPERTY(VisibleAnywhere, Category="Bus")
	TObjectPtr<UTDDustComponent> Dust;
};
