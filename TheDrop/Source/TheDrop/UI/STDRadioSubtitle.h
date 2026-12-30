// THE DROP - the radio's words at the foot of the screen: who's speaking, then the line (UTDRadioComponent).
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class STextBlock;

class THEDROP_API STDRadioSubtitle : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDRadioSubtitle) {}
	SLATE_END_ARGS()

	virtual ~STDRadioSubtitle() override;
	void Construct(const FArguments& InArgs);
	void Show(const FText& Speaker, const FText& Line, bool bAloud = false);      // aloud: somebody who stands there, not the radio
	void Hide();

private:
	void ApplyFonts();

	TSharedPtr<STextBlock> Who;
	TSharedPtr<STextBlock> Words;
	FDelegateHandle SettingsHandle;
};
