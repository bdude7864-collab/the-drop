// THE DROP - rescue call-out and silent listening on the player (Mission 1.3 "Halloran Court").
// Key H, pad: hold D-pad left. Free on the rope and on foot, not while talking.
// Calling shouts one of M13_Call_01..03; 1.2 s later a 4 s listening window drops rain, radio static, ambient sounds,
// footsteps and gear by 12 dB over 0.5 s while a thin line runs across the foot of the screen, then brings sound back
// over 1 s. Enabled ATDCallPoints within HearMetres answer 1..1.8 s into the listening window.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TDCallOutComponent.generated.h"

class AAmbientSound;
class ATDCallPoint;
class SBorder;
class SBox;
class USoundBase;

DECLARE_MULTICAST_DELEGATE_OneParam(FTDCallOutCalled, FVector /*At*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FTDCallOutHeard, ATDCallPoint* /*Point*/);

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDCallOutComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDCallOutComponent();

	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Call")
	bool bCallEnabled = false;

	void SetCallEnabled(bool bInEnabled) { bCallEnabled = bInEnabled; }
	bool IsCallingOrListening() const { return Phase != EPhase::Idle; }
	bool IsListening() const { return Phase == EPhase::Listening; }

	// Triggers a call-out as pressing H does; returns false if talking, already calling, or disabled (unless bForce).
	bool CallOut(bool bForce = false);

	FTDCallOutCalled OnCalled;
	FTDCallOutHeard OnHeard;

private:
	enum class EPhase : uint8
	{
		Idle,
		Calling,
		Listening,
		Restoring
	};

	struct FPendingAnswer
	{
		TWeakObjectPtr<ATDCallPoint> Point;
		float FireAtListenSeconds = 1.3f;
		bool bFired = false;
	};

	void BeginListening();
	void FireAnswer(ATDCallPoint* Point);
	void ApplyDuck(float Duck01);   // 0 = normal, 1 = -12 dB
	void EnsureLineWidget();
	void UpdateLineWidget(bool bVisible, float Progress01);

	EPhase Phase = EPhase::Idle;
	float PhaseClock = 0.f;
	float DuckAmount = 0.f;
	float PadHoldSeconds = 0.f;
	int32 NextCallIndex = 0;

	TArray<FPendingAnswer> PendingAnswers;
	TMap<TWeakObjectPtr<class UAudioComponent>, float> SavedAmbientVolumes;

	TSharedPtr<SBox> LineRoot;
	TSharedPtr<SBox> LineFillBox;
	TSharedPtr<SBorder> LineFill;
};
