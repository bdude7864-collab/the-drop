// THE DROP - Eli's eyelids and the sleep blackout line. Draws a soft, dark, gently curved upper and lower lid edge
// during tired slow blinks and while falling asleep / waking at a camp, with the skipped-hours line ("Five hours.")
// standing at the foot of the black screen.
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class STextBlock;

class STDEyelidsOverlay : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDEyelidsOverlay) {}
	SLATE_END_ARGS()

	virtual ~STDEyelidsOverlay() override;
	void Construct(const FArguments& InArgs);

	void SetClosure(float InClosure01);
	void SetSleepLine(const FText& InLine, float InOpacity01);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	void ApplyFonts();

	float Closure = 0.f;
	float CaptionOpacity = 0.f;
	TSharedPtr<STextBlock> CaptionText;
	FDelegateHandle SettingsHandle;
};
