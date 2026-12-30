// THE DROP - one collectible paper: a row of DT_TD_Papers, imported from unreal/Data/TD_Papers.json so the writers
// edit text in one place (the same text as the voice-line doc). Sixteen papers tell the mystery in order, from the
// street to the lake.
#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "TDPaperTypes.generated.h"

class UTexture2D;
class USoundBase;

USTRUCT(BlueprintType)
struct FTDPaperRow : public FTableRowBase
{
	GENERATED_BODY()

	// Story order, 1 to 16: the journal lists papers this way whatever order they were found in.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paper")
	int32 Order = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paper")
	FText Title;

	// Where it lies ("Layer 3 · The mine office").
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paper")
	FText Where;

	// Who wrote it.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paper")
	FText Author;

	// Clean transcript shown beside the page.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paper", meta=(MultiLine="true"))
	FText Body;

	// The page itself (tools/make_papers.py).
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paper")
	TSoftObjectPtr<UTexture2D> Image;

	// Counts toward the ending (design doc: Endings).
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paper")
	bool bEvidence = false;

	// Loading-screen evidence card this unlocks ("Report1894"), if any.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paper")
	FString EvidenceCard;

	// How it sounds in the hand: New, Old (brittle 1890s paper), Bag (in a sealed bag) or Metal (a stamped plate).
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paper")
	FName Handling = TEXT("New");

	// The writer reading it aloud, once recorded (voice-line doc: Papers).
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paper")
	TSoftObjectPtr<USoundBase> Voice;
};

namespace TDPapers
{
	// The table, loaded on first use.
	THEDROP_API UDataTable* Table();
	THEDROP_API const FTDPaperRow* Find(FName Id);
}
