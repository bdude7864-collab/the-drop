// THE DROP - the last thing somebody sees who has played everything there is: black, a few words, and any key goes on.
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class STDEndCard : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDEndCard) {}
		SLATE_ARGUMENT(FText, Kicker)
		SLATE_ARGUMENT(FText, Title)
		SLATE_ARGUMENT(FText, Words)
		SLATE_ARGUMENT(FText, Ask)
		SLATE_ARGUMENT(FText, Key)
		SLATE_EVENT(FSimpleDelegate, OnDone)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual void Tick(const FGeometry& Geometry, const double Now, const float DeltaTime) override;
	virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override { return Go(); }
	virtual FReply OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override { return Go(); }

private:
	// How far something has come up that starts to at From, 0 to 1.
	float Up(float From) const;
	FReply Go();

	TArray<TPair<TSharedPtr<SWidget>, float>> Lines;      // what comes up, and when
	FSimpleDelegate OnDone;
	double Start = 0.0;
	bool bGone = false;
};
