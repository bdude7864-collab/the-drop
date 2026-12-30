// THE DROP - the pause menu. Esc (Start on a pad) pauses the world, muffles ambient sound, and lays this panel over
// the still picture in the style of STDHomeScreen (TDHomeStyle, UI/TDFonts): Resume, Settings (the shared
// STDSettingsPanel), Back to the last camp (asks once), and Quit to the home screen.
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class STDSettingsPanel;

// 0 = resume, 1 = back to the last camp, 2 = quit to the home screen.
DECLARE_DELEGATE_OneParam(FTDPauseAction, int32);

class STDPauseMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDPauseMenu) {}
		SLATE_ARGUMENT(FText, PlaceKicker)
		SLATE_ARGUMENT(bool, HasCamp)
		SLATE_EVENT(FTDPauseAction, OnAction)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	void Press(const FKey& Key);
	void OpenSettingsPage(int32 PageIndex);
	bool IsSettingsOpen() const { return bSettings; }

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	enum class EItem : uint8 { Resume, Settings, LastCamp, QuitHome };

	FText Label(EItem Item) const;
	FSlateColor ItemColor(int32 Index) const;
	EVisibility MarkVisibility(int32 Index) const;
	bool Enabled(int32 Index) const;
	void Move(int32 Dir);
	void Activate();

	TArray<EItem> Items;
	int32 Selected = 0;
	FText PlaceKicker;
	bool bHasCamp = false;
	bool bConfirmCamp = false;
	bool bSettings = false;
	double Time = 0.0;
	uint32 Seed = 0;
	FTDPauseAction OnAction;
	TSharedPtr<STDSettingsPanel> SettingsPanel;
};
