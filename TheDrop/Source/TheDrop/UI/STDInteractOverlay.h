// THE DROP - the interact prompt and the pickup line, drawn a little under the centre of the screen. There is no other
// HUD: no health bar, no ammo counter, no minimap (design doc: Interface).
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Layout/SBorder.h"

class STextBlock;

class STDInteractOverlay : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDInteractOverlay) {}
	SLATE_END_ARGS()

	virtual ~STDInteractOverlay() override;
	void Construct(const FArguments& InArgs);

	void SetPrompt(const FText& Key, const FText& Verb, const FText& Name);
	void ClearPrompt();
	void SetHoldProgress(float Progress01);
	void SetToast(const FText& Text);
	void SetToastOpacity(float Opacity);

private:
	void ApplyFonts();

	TSharedPtr<SBorder> PromptBox;      // a soft dark backing so the words read on bright concrete too
	TSharedPtr<SBorder> KeyCapBox;
	TSharedPtr<STextBlock> KeyText;
	TSharedPtr<STextBlock> VerbText;
	TSharedPtr<STextBlock> NameText;
	TSharedPtr<SBorder> HoldTrack;
	TSharedPtr<SBorder> ToastBox;       // the same backing behind a notice
	TSharedPtr<STextBlock> ToastText;
	FDelegateHandle SettingsHandle;
	float HoldProgress = 0.f;
};
