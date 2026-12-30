// THE DROP - the radio on Eli's chest strap (radio v1).
//
// Much of the game happens over the radio (design doc: Moss at the base, ~4,000 lines). A line is said by name from
// the line table (DT_TD_Radio, rows FTDRadioLine; source unreal/Radio/TD_Radio_Lines.csv) or as plain text: the key
// clicks and hisses, the voice plays through a narrow radio band (lines are recorded clean; the radio sound is added
// here), the words show at the foot of the screen with who's speaking, and the key clicks off. Lines queue and never
// talk over each other. Placed ATDRadioTrigger volumes say lines when you walk in. Coverage (where the radio dies,
// relays) is not in v1.
// Console: TD_Radio <LineId>.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/DataTable.h"
#include "TDRadioComponent.generated.h"

class STDRadioSubtitle;
class UAudioComponent;
class USoundBase;

USTRUCT(BlueprintType)
struct FTDRadioLine : public FTableRowBase
{
	GENERATED_BODY()

	// who's speaking: MOSS, RUIZ, THEO ...
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Radio")
	FText Speaker;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Radio")
	FText Line;

	// the recorded line, clean (none yet: the words show for a reading time)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Radio")
	TSoftObjectPtr<USoundBase> Voice;

	// how long the words stay up; 0: the recording's length, or a reading time
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Radio", meta=(Units="s"))
	float Seconds = 0.f;

	// said aloud, not into the radio: no key, no hiss, and no signal needed
	bool bAloud = false;
};

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDRadioComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDRadioComponent();

	// Queues the line with this row name from the line table; false if there's no such line.
	UFUNCTION(BlueprintCallable, Category="Radio")
	bool Say(FName LineId);

	// Queues a line that isn't in the table.
	UFUNCTION(BlueprintCallable, Category="Radio")
	void SayText(const FText& Speaker, const FText& Line, USoundBase* Voice = nullptr, float Seconds = 0.f);

	// Says the line aloud, to nobody: at once, before whatever waits for a signal.
	bool SayAloud(FName LineId);

	// The key alone, by itself or by somebody else: a click and a burst of static, as often as that.
	void WorkKey(int32 Times, float Every = 0.42f);

	UFUNCTION(BlueprintPure, Category="Radio")
	bool IsTalking() const { return Phase != EPhase::Idle || Queue.Num() > 0; }

	// 0 (nothing gets through) to 1 (clear), here and now, from the level's radio base and the relays set down
	// (Radio/TDRadioSignal.h); 1 where the level has no base. Lines wait while it's under a quarter; a weak signal
	// loses words.
	UFUNCTION(BlueprintPure, Category="Radio")
	float GetSignal() const;

	// The same for an ear anywhere in the level (the aerial of a relay, a place he has not been to yet).
	float GetSignalAt(const FVector& Ear) const;

	UPROPERTY(EditAnywhere, Category="Radio")
	TSoftObjectPtr<UDataTable> Lines;

	// the key going down and coming up: a click and a burst of static
	UPROPERTY(EditAnywhere, Category="Radio")
	TSoftObjectPtr<USoundBase> KeySound;

	// The open channel under a voice (a loop): a quiet bed on a good signal, loud when the signal is weak.
	UPROPERTY(EditAnywhere, Category="Radio")
	TSoftObjectPtr<USoundBase> StaticSound;

	UPROPERTY(EditAnywhere, Category="Radio", meta=(ClampMin="0.0", ClampMax="1.0"))
	float StaticAtFullSignal = 0.1f;

	UPROPERTY(EditAnywhere, Category="Radio", meta=(ClampMin="0.0", ClampMax="1.0"))
	float StaticAtNoSignal = 0.6f;

	// a small radio speaker: nothing below about 350 Hz or above 3.2 kHz
	UPROPERTY(EditAnywhere, Category="Radio", meta=(Units="Hz"))
	float LowCut = 350.f;

	UPROPERTY(EditAnywhere, Category="Radio", meta=(Units="Hz"))
	float HighCut = 3200.f;

protected:
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	enum class EPhase : uint8 { Idle, KeyIn, Talking, KeyOut };

	void Begin(float Signal);
	static FText Garble(const FText& Line, float Signal);
	void Key();
	void ShowWords(bool bShow);

	TArray<FTDRadioLine> Queue;
	FTDRadioLine Current;
	EPhase Phase = EPhase::Idle;
	float PhaseLeft = 0.f;
	float CurrentSignal = 1.f;
	float SignalCheck = 0.f;
	bool bToldWaiting = false;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> VoiceAudio;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> StaticAudio;

	TSharedPtr<STDRadioSubtitle> Words;
};
