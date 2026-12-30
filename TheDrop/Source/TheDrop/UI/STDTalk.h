// THE DROP - a conversation at the foot of the screen: who's speaking, the line, and what Eli can say back, numbered
// (UTDTalkComponent). Also the "[E] Talk" prompt when someone's willing.
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class STextBlock;
class SVerticalBox;

class THEDROP_API STDTalk : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDTalk) {}
	SLATE_END_ARGS()

	virtual ~STDTalk() override;
	void Construct(const FArguments& InArgs);
	void ShowLine(const FText& Speaker, const FText& Line, const TArray<FText>& Choices);
	void ShowPrompt(const FText& Prompt);
	void Hide();

private:
	void ApplyFonts();

	TSharedPtr<STextBlock> Who;
	TSharedPtr<STextBlock> Words;
	TSharedPtr<SVerticalBox> Picks;
	TArray<TWeakPtr<STextBlock>> PickTexts;
	FDelegateHandle SettingsHandle;
};
