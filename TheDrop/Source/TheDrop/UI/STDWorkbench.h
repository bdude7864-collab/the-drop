// THE DROP - the workbench screen: parts in hand, and the upgrades for the lamp, the rope kit and the pistol, each in
// order. The same panel as the backpack, down the right, the camp still around you. Keys: 1-8 work on that upgrade,
// up/down and Enter (pad: up/down, A), Tab or E to step away (pad B).
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class SBox;
class STextBlock;
class SVerticalBox;

struct FTDBenchRow
{
	FText Group;     // "LAMP": shown where a kit starts
	FText Name;
	FText Cost;      // "12 PARTS  ·  8 S"
	FText Effect;
	FText Status;    // "DONE", "NEEDS THE ONE BEFORE", ...
	bool bCanDo = false;
	bool bDone = false;
};

struct FTDBenchView
{
	FText Parts;     // "PARTS  25"
	TArray<FTDBenchRow> Rows;
	FText Note;
};

DECLARE_DELEGATE_OneParam(FTDBenchKey, const FKey&);

class STDWorkbench : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDWorkbench) {}
		SLATE_EVENT(FTDBenchKey, OnKey)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	void Show(const FTDBenchView& View, int32 Selected);
	void SetWork(const FText& WorkLabel, float Progress);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

private:
	FTDBenchKey OnKey;
	TSharedPtr<STextBlock> PartsText;
	TSharedPtr<SVerticalBox> RowBox;
	TSharedPtr<STextBlock> NoteText;
	TSharedPtr<STextBlock> WorkText;
	TSharedPtr<SBox> WorkFill;
	TSharedPtr<SVerticalBox> WorkRow;
};
