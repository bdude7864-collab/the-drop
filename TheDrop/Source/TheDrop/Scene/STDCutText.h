// THE DROP - the few words over a cutscene: place and time at the lower left, and how to skip it at the lower right.
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class SBox;
class STextBlock;

class THEDROP_API STDCutText : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDCutText) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	// The first line is the place, the second the time. They come up, stay and go within Seconds.
	void Say(const FText& Text, float Seconds);
	void SetSkip(bool bShown, float Share);

	virtual void Tick(const FGeometry& Geometry, const double Now, const float DeltaSeconds) override;

private:
	TSharedPtr<STextBlock> Place;
	TSharedPtr<STextBlock> Time;
	TSharedPtr<STextBlock> Skip;
	TSharedPtr<SBox> Bar;
	float Age = 0.f;
	float Lasts = 0.f;
};
