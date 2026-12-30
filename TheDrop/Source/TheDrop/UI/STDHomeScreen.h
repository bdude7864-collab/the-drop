// THE DROP - the home screen. The live street behind it (a slow camera drifting over Halloran Road toward the
// hanging block and the hole, set up by UTDGameInstance), darkened on the left where the words sit. Top left: the
// title on a rope-coloured rule and one line in a person's hand. Under it the list: New game (asks twice when it
// would wipe a save), Continue (dim until there is a save), Settings (quality), Credits, and Quit set apart.
// Settings and Credits open a panel top right. Bottom right a fish turns; poke it and it says so (OnFish plays the
// sound). Keys, pad or mouse; nothing reaches the game behind it.
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

// What the player chose: 0 continue, 1 new game, 2 quit.
DECLARE_DELEGATE_OneParam(FTDHomeAction, int32);

class STDSettingsPanel;

class STDHomeScreen : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDHomeScreen) {}
		SLATE_ARGUMENT(bool, HasProgress)
		SLATE_EVENT(FTDHomeAction, OnAction)
		SLATE_EVENT(FSimpleDelegate, OnFish)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	// The fish, poked (a click on it, or TD_HomeFish): it spins up, the word FISH rises off it, and OnFish is called.
	void PokeFish();
	// A key or pad button, as OnKeyDown takes it (TD_HomeKey presses them for scripted tests).
	void Press(const FKey& Key);
	void OpenSettingsPage(int32 PageIndex);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FCursorReply OnCursorQuery(const FGeometry& MyGeometry, const FPointerEvent& CursorEvent) const override;
	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	enum class EItem : uint8 { New, Continue, Settings, Credits, Quit };

	FText Label(EItem Item) const;
	FSlateColor ItemColor(int32 Index) const;
	EVisibility MarkVisibility(int32 Index) const;
	bool Enabled(int32 Index) const;
	void Move(int32 Dir);
	void Activate();
	float Fade(float Delay, float Duration) const;
	bool OverFish(const FGeometry& Geometry, const FVector2f& Local) const;
	void PaintFish(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, const FVector2f& Size) const;

	TArray<EItem> Items;
	int32 Selected = 0;
	bool bHasProgress = false;
	bool bConfirmNew = false;
	bool bCredits = false;
	bool bSettings = false;
	double Time = 0.0;
	uint32 Seed = 0;
	float FishAngle = 0.f;   // rad: its turn about its own upright
	float FishPoke = 0.f;    // 1 when just poked, falling to 0: the spin-up, the swell and the word
	FTDHomeAction OnAction;
	FSimpleDelegate OnFish;
	TSharedPtr<STDSettingsPanel> SettingsPanel;
};
