// THE DROP - the reading screen: the page itself on the left, as big as it will go, the way you'd hold it up to your
// lamp; a clean transcript on the right so nothing hangs on handwriting or a water stain. The same screen is the
// journal: A / D leaf through every paper found so far, in story order.
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
#include "Styling/SlateBrush.h"

class SImage;
class STextBlock;
class SScrollBox;

struct FTDPaperView
{
	FText Kicker;      // "PAPER 07 / 16     EVIDENCE"
	FText Title;
	FText Where;
	FText Author;
	FText Body;
	TSharedPtr<FSlateBrush> Brush;   // the page; its texture is kept loaded by UTDPaperJournalComponent
};

DECLARE_DELEGATE(FTDPaperReaderClose);
DECLARE_DELEGATE_OneParam(FTDPaperReaderStep, int32);

class STDPaperReader : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDPaperReader) {}
		SLATE_EVENT(FTDPaperReaderClose, OnClose)
		SLATE_EVENT(FTDPaperReaderStep, OnStep)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	// Index and Count: where this paper sits among the ones found.
	void Show(const FTDPaperView& View, int32 Index, int32 Count);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;

private:
	FTDPaperReaderClose OnClose;
	FTDPaperReaderStep OnStep;
	TSharedPtr<SImage> Page;
	TSharedPtr<STextBlock> KickerText;
	TSharedPtr<STextBlock> TitleText;
	TSharedPtr<STextBlock> WhereText;
	TSharedPtr<STextBlock> BodyText;
	TSharedPtr<STextBlock> AuthorText;
	TSharedPtr<STextBlock> HintText;
	TSharedPtr<SScrollBox> Scroll;
	TSharedPtr<FSlateBrush> PageBrush;
};
