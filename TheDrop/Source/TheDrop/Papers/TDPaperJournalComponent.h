// THE DROP - the papers Eli has found and the screen he reads them on. Picking one up opens it at once; J opens the
// journal at the newest one, and A / D leaf through the rest in story order. The game pauses while reading, the page
// sounds play through the pause, and a quiet music bed and the writer's voice play if they exist.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TDPaperJournalComponent.generated.h"

class STDPaperReader;
class UAudioComponent;
class UTexture2D;
struct FTDPaperRow;

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDPaperJournalComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDPaperJournalComponent();

	// Picked up off the floor: saved straight away, then shown.
	void Collect(FName PaperId);

	// The journal, at PaperId or at the most recently found paper.
	void Open(FName PaperId = NAME_None);
	void Close();
	void ToggleJournal();
	bool IsOpen() const { return Reader.IsValid(); }

	// Pickup sounds by handling (FTDPaperRow::Handling), then the rest. Missing assets are skipped quietly, so the music
	// can be dropped in later (voice-line doc: Sounds and music to make).
	UPROPERTY(EditAnywhere, Category="Papers|Sound")
	TMap<FName, FSoftObjectPath> PickupSounds;

	UPROPERTY(EditAnywhere, Category="Papers|Sound")
	FSoftObjectPath PutAwaySound;

	UPROPERTY(EditAnywhere, Category="Papers|Sound")
	FSoftObjectPath PageSound;

	UPROPERTY(EditAnywhere, Category="Papers|Sound")
	FSoftObjectPath FoundSting;

	UPROPERTY(EditAnywhere, Category="Papers|Sound")
	FSoftObjectPath ReadingBed;

	// Read each paper aloud when a recording exists.
	UPROPERTY(EditAnywhere, Category="Papers|Sound")
	bool bReadAloud = true;

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void BuildList();
	void ShowIndex(int32 Index);
	void Step(int32 Direction);
	void Play(const FSoftObjectPath& Sound, float Volume = 1.f) const;
	UAudioComponent* Start(const FSoftObjectPath& Sound, float Volume, float FadeIn, bool bIsVoice = false);

	TSharedPtr<STDPaperReader> Reader;
	TArray<FName> List;          // found papers, story order
	int32 Current = 0;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> Pages;   // keeps shown pages loaded while their brushes point at them

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Bed;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> VoiceLine;
};
