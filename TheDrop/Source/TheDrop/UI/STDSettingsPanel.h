// THE DROP - shared settings panel used on both the home screen (STDHomeScreen) and the pause menu (STDPauseMenu).
// Styled in TDHomeStyle with the three fonts from UI/TDFonts, sized to fit cleanly at 1280x720 with mouse, keys and pad.
#pragma once

#include "CoreMinimal.h"
#include "Settings/TDSettings.h"
#include "Widgets/SCompoundWidget.h"

class SScrollBox;
class UWorld;

class STDSettingsPanel : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDSettingsPanel) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	// Resets row focus to the first setting on the active page when the panel opens.
	void FocusFirstRow();

	// Switches directly to page 0 (Picture & Sound), 1 (Play) or 2 (Controls).
	void SetPage(int32 NewPage);
	int32 GetPage() const { return Page; }

	// Handles keyboard and pad navigation. Returns false when Esc / Backspace / Pad B asks the parent menu to close Settings.
	bool Press(const FKey& Key);

private:
	UWorld* ResolveWorld() const;
	int32 RowsOnPage() const;
	bool FieldForRow(int32 InPage, int32 InRow, TD::Settings::Field& OutField) const;
	void RefreshControls();

	TSharedRef<SWidget> BuildTabBar();
	TSharedRef<SWidget> BuildPictureSoundPage();
	TSharedRef<SWidget> BuildPlayPage();
	TSharedRef<SWidget> BuildControlsPage();
	TSharedRef<SWidget> BuildChoiceRow(int32 InPage, int32 InRow, TD::Settings::Field Which, const TArray<FText>& Choices);
	TSharedRef<SWidget> BuildSliderRow(int32 InPage, int32 InRow, TD::Settings::Field Which);

	int32 Page = 0;        // 0 Picture & Sound, 1 Play, 2 Controls
	int32 SelectedRow = 1; // 0 = page tab bar, 1..N = setting rows on current page (or scroll focus on Controls)
	TArray<FTDControlRow> ControlRows;
	TSharedPtr<SScrollBox> ControlsScroll;
};
