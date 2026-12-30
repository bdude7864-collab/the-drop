// THE DROP - conversations: optional talk with the people you meet (a looter you'd rather not fight, later your
// team). The lines live in a table, /Game/TheDrop/Talk/DT_TD_Talk (unreal/Talk/TD_Talk_Lines.csv), each pointing at
// the next; a line with choices waits, you pick with 1-3, Eli says it, and it goes where that leads. A line can carry
// an outcome ("LooterTruce") that whoever you're talking to acts on. Walk off and it stops. How it runs is plain
// C++ in Talk/TDTalk, tested offline.
#pragma once

#include "CoreMinimal.h"
#include "Cast/TDMoodType.h"
#include "Components/ActorComponent.h"
#include "Engine/DataTable.h"
#include "Talk/TDTalk.h"
#include "TDTalkComponent.generated.h"

class STDTalk;
class UDataTable;
class USoundBase;

USTRUCT(BlueprintType)
struct FTDTalkLine : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	FText Speaker;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	FText Line;

	// the recorded line (none yet: the words show for a reading time)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	TSoftObjectPtr<USoundBase> Voice;

	// how long the line is up; 0: the recording's length, or a reading time
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk", meta=(Units="s"))
	float Seconds = 0.f;

	// the line after this one, when there are no choices; none: the conversation ends
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	FName Next;

	// what Eli can say, and where each leads (none: it ends). In [brackets]: something he does, not says.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	FText Choice1;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	FName Next1;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	FText Choice2;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	FName Next2;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	FText Choice3;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	FName Next3;

	// told to whoever you're talking to when this line comes up (LooterTruce ...)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	FName Outcome;

	// what the speaker's face shows while they say it, on top of what they feel anyway
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk")
	ETDMood Mood = ETDMood::Unset;

	// how much of it, 0 to 1; 0: as much as people let others see
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Talk", meta=(ClampMin="0", ClampMax="1"))
	float Strength = 0.f;
};

DECLARE_MULTICAST_DELEGATE_TwoParams(FTDTalkOutcome, FName /*Outcome*/, AActor* /*With*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FTDTalkEnded, AActor* /*With*/);

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDTalkComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDTalkComponent();

	UPROPERTY(EditAnywhere, Category="Talk")
	TSoftObjectPtr<UDataTable> Lines;

	// further than this from who you're talking to and it stops
	UPROPERTY(EditAnywhere, Category="Talk", meta=(ClampMin="100", ForceUnits="cm"))
	float WalkAwayRange = 1200.f;

	// Someone is willing to talk, starting at this line: call it each tick they are. "[E] Talk" shows, and E begins.
	void Offer(AActor* With, FName First);
	bool Begin(FName First, AActor* With);
	void Stop();
	// Pick a choice, 0-based (the 1-3 keys, TD_Say).
	bool Pick(int32 Index);

	bool IsTalking() const { return Runner.IsTalking(); }
	AActor* GetWith() const { return With.Get(); }

	FTDTalkOutcome OnOutcome;
	FTDTalkEnded OnEnded;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void EnsureWidget();
	void ShowCurrent();
	void Heard(TD::Talk::Event Event);

	TD::Talk::Runner Runner;
	TArray<TD::Talk::Line> Nodes;
	TArray<FName> Names;
	TArray<FTDTalkLine> Rows;
	TWeakObjectPtr<AActor> With;
	TWeakObjectPtr<AActor> OfferedBy;
	FName OfferedFirst;
	float OfferLeft = 0.f;
	bool bPromptUp = false;
	TSharedPtr<STDTalk> Widget;
};
