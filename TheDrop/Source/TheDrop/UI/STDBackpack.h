// THE DROP - the backpack: what Eli carries, what he can make from it, what hurts. A panel down the right side
// with the world still visible and still running to the left; crafting takes real seconds and you're on your knees
// doing it. Keys: 1-4 make, H treat, C fresh lamp cell, Tab close (pad: up/down, A make, X treat, B close).
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class SBox;
class STextBlock;
class SVerticalBox;

struct FTDBackpackRecipe
{
	FText Name;        // "Med kit"
	FText Count;       // "1/2"
	FText Needs;       // "2 CLOTH  ·  1 ALCOHOL  ·  5 S"
	FText Use;
	bool bCanMake = false;
};

struct FTDBackpackView
{
	TArray<FText> Resources;           // "CLOTH  2/3"
	TArray<FTDBackpackRecipe> Recipes;
	FText Body;                        // the injuries, in words
	FText Treat;                       // what H would do now
	bool bCanTreat = false;
	FText Lamp;                        // "LAMP WHITE  ·  63 %  ·  9 MIN ON WHITE"
	FText Swap;                        // what C would do now
	bool bCanSwap = false;
	FText Note;                        // the last thing that happened ("Made a lure", "Not enough to make it")
};

DECLARE_DELEGATE_OneParam(FTDBackpackKey, const FKey&);

class STDBackpack : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDBackpack) {}
		SLATE_EVENT(FTDBackpackKey, OnKey)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	void Show(const FTDBackpackView& View, int32 Selected);
	// The work under way: Label empty and Progress < 0 hide the bar.
	void SetWork(const FText& Label, float Progress);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

private:
	FTDBackpackKey OnKey;
	TSharedPtr<SVerticalBox> ResourceBox;
	TSharedPtr<SVerticalBox> RecipeBox;
	TSharedPtr<STextBlock> BodyText;
	TSharedPtr<STextBlock> TreatText;
	TSharedPtr<STextBlock> LampText;
	TSharedPtr<STextBlock> SwapText;
	TSharedPtr<STextBlock> NoteText;
	TSharedPtr<STextBlock> WorkText;
	TSharedPtr<SBox> WorkFill;
	TSharedPtr<SVerticalBox> WorkRow;
};
