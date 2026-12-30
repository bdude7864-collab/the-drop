// THE DROP - the map table of the Rim Base, seen from straight above: a photograph of an old door with a printed field plan taped to it
// (blender/permit/td_plan_table.py, tools/make_plan_sheet.py), and on it, in pencil, what the player decides (Mission/TDPlanDesk). The row he is at is marked with a
// highlighter. Whoever finds something wrong with it says so on the empty part of the sheet.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDPlanDesk.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SCompoundWidget.h"

class SBorder;
class SCanvas;
class STextBlock;
class UTexture2D;

DECLARE_DELEGATE_OneParam(FTDPlanKey, const FKey&);

class STDPlanTable : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDPlanTable) : _Picture(nullptr) {}
		SLATE_ARGUMENT(UTexture2D*, Picture)      // whoever opens the screen keeps it loaded
		SLATE_EVENT(FTDPlanKey, OnKey)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	void Show(const TD::Mission::Plan::Desk& Desk, bool bPad);
	// What somebody says about it; nobody: it goes away.
	void Say(const FText& Who, const FText& Line);
	// Their names under it: his, and then those of the others.
	void Sign(int32 Names) { Signed = Names; }

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

private:
	void Mark(double X, double Y, double W, double H, const FLinearColor& Colour);
	void Write(const FString& Text, double X, double BaseLine, float Px, bool bRight = false, double Most = 0.0, const FLinearColor* Colour = nullptr, float Turn = 0.f, bool bOther = false);

	FTDPlanKey OnKey;
	FSlateBrush Photo;
	TSharedPtr<SCanvas> Page;
	TSharedPtr<SBorder> Speech;
	TSharedPtr<STextBlock> SpeechWho;
	TSharedPtr<STextBlock> SpeechLine;
	TSharedPtr<STextBlock> Keys;
	int32 Signed = 0;
};
