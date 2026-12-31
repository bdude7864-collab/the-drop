// THE DROP - the home screen (see STDHomeScreen.h).
#include "UI/STDHomeScreen.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/ConfigCacheIni.h"
#include "Rope/TDRopeTestHarness.h"
#include "UI/STDSettingsPanel.h"
#include "UI/TDFonts.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/SOverlay.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Text/STextBlock.h"
#include "Rendering/DrawElements.h"

#define LOCTEXT_NAMESPACE "TDHome"

namespace TDHomeStyle
{
	const FLinearColor Ink(0.86f, 0.84f, 0.80f);
	const FLinearColor Dim(0.58f, 0.57f, 0.55f);
	const FLinearColor Rope(0.89f, 0.42f, 0.13f);

	// Which game this is, for whoever reports a fault: the version of the project (ProjectVersion in DefaultGame.ini).
	FText BuildLine()
	{
		FString Version;
		if (GConfig != nullptr)
		{
			GConfig->GetString(TEXT("/Script/EngineSettings.GeneralProjectSettings"), TEXT("ProjectVersion"), Version, GGameIni);
		}
		return FText::FromString(Version.IsEmpty() ? FString(TEXT("EARLY BUILD")) : TEXT("EARLY BUILD   \u00B7   ") + Version);
	}

	float Hash(uint32 A, uint32 B)
	{
		uint32 H = A * 0x8DA6B343u ^ B * 0xD8163841u ^ 0x2F6B4E1Du;
		H ^= H >> 13;
		H *= 0x5BD1E995u;
		H ^= H >> 15;
		return float(H & 0xFFFFFFu) / float(0xFFFFFFu);
	}

	void Box(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, float X, float Y, float W, float H, const FLinearColor& C)
	{
		FSlateDrawElement::MakeBox(Out, Layer, G.ToPaintGeometry(FVector2f(W, H), FSlateLayoutTransform(1.f, FVector2f(X, Y))),
			FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, C);
	}
}

void STDHomeScreen::Construct(const FArguments& InArgs)
{
	using namespace TDHomeStyle;
	OnAction = InArgs._OnAction;
	OnFish = InArgs._OnFish;
	bHasProgress = InArgs._HasProgress;
	Items = { EItem::New, EItem::Continue, EItem::Settings, EItem::Credits, EItem::Quit };
	Selected = bHasProgress ? 1 : 0;   // straight back in if there's a save
	Seed = uint32(FMath::Rand()) ^ uint32(FPlatformTime::Cycles());
	ForceVolatile(true);

	// The list, in three groups: play (new game, continue), the rest (settings, credits), and quit on its own.
	TSharedRef<SVerticalBox> Menu = SNew(SVerticalBox);
	for (int32 i = 0; i < Items.Num(); ++i)
	{
		const float Gap = Items[i] == EItem::Settings ? 16.f : Items[i] == EItem::Quit ? 30.f : 0.f;
		Menu->AddSlot()
		.AutoHeight()
		.Padding(0.f, Gap, 0.f, 0.f)
		[
			SNew(SButton)
			.ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder"))
			.IsFocusable(false)
			.ContentPadding(FMargin(0.f, 8.f))
			.OnHovered_Lambda([this, i]() { if (Enabled(i) && Selected != i) { Selected = i; bConfirmNew = false; } })
			.OnClicked_Lambda([this, i]() { if (Enabled(i)) { Selected = i; Activate(); } return FReply::Handled(); })
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot()
				.AutoWidth()
				.VAlign(VAlign_Center)
				.Padding(0.f, 0.f, 16.f, 0.f)
				[
					SNew(SBox)
					.WidthOverride(22.f)
					.HeightOverride(2.f)
					[
						SNew(SImage)
						.Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
						.ColorAndOpacity(Rope)
						.Visibility(this, &STDHomeScreen::MarkVisibility, i)
					]
				]
				+ SHorizontalBox::Slot()
				.AutoWidth()
				.VAlign(VAlign_Center)
				[
					SNew(STextBlock)
					.Font(TDFonts::Mono(20.f, true, 240))
					.Text_Lambda([this, i]() { return Label(Items[i]); })
					.ColorAndOpacity(this, &STDHomeScreen::ItemColor, i)
					.ShadowOffset(FVector2D(1.f, 1.f))
					.ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.6f))
				]
			]
		];
	}

	const FText Credits = LOCTEXT("Credits",
		"PARKED CARS\n"
		"Generic passenger car pack, by Comrade1280\n"
		"Milano '95 and Carter '98, by Daniel Zhabotinsky\n"
		"from Sketchfab, Creative Commons Attribution 4.0\n\n"
		"TYPE\n"
		"Anton, Anonymous Pro and Crimson Text\n"
		"SIL Open Font License\n\n"
		"Made with Unreal Engine and Blender");

	const auto PanelHead = [](const FText& Text)
	{
		return SNew(STextBlock)
			.Font(TDFonts::Mono(13.f, true, 320))
			.Text(Text)
			.ColorAndOpacity(TDHomeStyle::Rope);
	};
	const FLinearColor PanelBack(0.006f, 0.006f, 0.007f, 0.82f);

	ChildSlot
	[
		SNew(SOverlay)
		// top left: the title on its rule, the line under it, the list
		+ SOverlay::Slot()
		.HAlign(HAlign_Left)
		.VAlign(VAlign_Top)
		.Padding(FMargin(112.f, 76.f, 0.f, 0.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot()
			.AutoHeight()
			[
				SNew(STextBlock)
				.Font(TDFonts::Title(116.f, 30))
				.Text(LOCTEXT("Title", "THE DROP"))
				.ColorAndOpacity_Lambda([this]() { return FSlateColor(FLinearColor(TDHomeStyle::Ink.R, TDHomeStyle::Ink.G, TDHomeStyle::Ink.B, Fade(0.f, 1.6f))); })
				.ShadowOffset(FVector2D(2.f, 2.f))
				.ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.55f))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Left)
			.Padding(4.f, 2.f, 0.f, 0.f)
			[
				// the rule under the title: it draws itself out from the left, like a rope paid out
				SNew(SBox)
				.HeightOverride(3.f)
				.WidthOverride_Lambda([this]() { return FOptionalSize(FMath::Max(1.f, 560.f * Fade(0.5f, 1.1f))); })
				[
					SNew(SImage)
					.Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
					.ColorAndOpacity(FLinearColor(TDHomeStyle::Rope.R, TDHomeStyle::Rope.G, TDHomeStyle::Rope.B, 0.9f))
				]
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(4.f, 14.f, 0.f, 0.f)
			[
				SNew(STextBlock)
				.Font(TDFonts::Body(26.f, true))
				.Text(LOCTEXT("Tagline", "Deeper is stranger."))
				.ColorAndOpacity_Lambda([this]() { return FSlateColor(FLinearColor(0.80f, 0.78f, 0.74f, Fade(0.9f, 1.4f))); })
				.ShadowOffset(FVector2D(1.f, 1.f))
				.ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.6f))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.f, 58.f, 0.f, 0.f)
			[
				SNew(SBorder)
				.BorderImage(FCoreStyle::Get().GetBrush("NoBorder"))
				.Padding(0.f)
				.ColorAndOpacity_Lambda([this]() { return FLinearColor(1.f, 1.f, 1.f, Fade(1.3f, 1.f)); })
				[
					Menu
				]
			]
		]
		// bottom left, on the same margin: how to drive it, and the build
		+ SOverlay::Slot()
		.HAlign(HAlign_Left)
		.VAlign(VAlign_Bottom)
		.Padding(FMargin(116.f, 0.f, 0.f, 40.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot()
			.AutoHeight()
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(11.f, false, 200))
				.Text_Lambda([]() { return ATDRopeTestHarness::WasPadLast() ? LOCTEXT("HintsPad", "D-PAD  CHOOSE      A  SELECT      B  BACK")
					: LOCTEXT("Hints", "UP / DOWN  CHOOSE      ENTER  SELECT      ESC  BACK"); })
				.ColorAndOpacity_Lambda([this]() { return FSlateColor(FLinearColor(TDHomeStyle::Dim.R, TDHomeStyle::Dim.G, TDHomeStyle::Dim.B, 0.8f * Fade(1.8f, 1.f))); })
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.f, 8.f, 0.f, 0.f)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(10.f, false, 200))
				.Text(TDHomeStyle::BuildLine())
				.ColorAndOpacity_Lambda([this]() { return FSlateColor(FLinearColor(0.5f, 0.49f, 0.47f, 0.7f * Fade(1.8f, 1.f))); })
			]
		]
		// top right: the shared Settings panel or Credits
		+ SOverlay::Slot()
		.HAlign(HAlign_Right)
		.VAlign(VAlign_Top)
		.Padding(FMargin(0.f, 44.f, 52.f, 0.f))
		[
			SNew(SBorder)
			.Visibility_Lambda([this]() { return bSettings ? EVisibility::Visible : EVisibility::Collapsed; })
			.BorderImage(FCoreStyle::Get().GetBrush("NoBorder"))
			.Padding(0.f)
			[
				SNew(SDPIScaler)
				.DPIScale(1.3f)         // readable at 1280 x 720 too
				[
					SAssignNew(SettingsPanel, STDSettingsPanel)
				]
			]
		]
		+ SOverlay::Slot()
		.HAlign(HAlign_Right)
		.VAlign(VAlign_Top)
		.Padding(FMargin(0.f, 96.f, 112.f, 0.f))
		[
			SNew(SBorder)
			.Visibility_Lambda([this]() { return bCredits ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(PanelBack)
			.Padding(FMargin(44.f, 38.f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(0.f, 0.f, 0.f, 18.f)
				[
					PanelHead(LOCTEXT("CreditsHead", "CREDITS"))
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					SNew(SBox)
					.WidthOverride(560.f)
					[
						SNew(STextBlock)
						.Font(TDFonts::Body(20.f))
						.LineHeightPercentage(1.18f)
						.AutoWrapText(true)
						.Text(Credits)
						.ColorAndOpacity(TDHomeStyle::Ink)
					]
				]
			]
		]
	];
}

float STDHomeScreen::Fade(float Delay, float Duration) const
{
	const float T = FMath::Clamp((float(Time) - Delay) / FMath::Max(Duration, 0.01f), 0.f, 1.f);
	return T * T * (3.f - 2.f * T);
}

FText STDHomeScreen::Label(EItem Item) const
{
	switch (Item)
	{
	case EItem::New:
		return bConfirmNew ? LOCTEXT("NewConfirm", "NEW GAME?  YOUR PAPERS GO.  AGAIN TO CONFIRM") : LOCTEXT("New", "NEW GAME");
	case EItem::Continue:
		return bHasProgress ? LOCTEXT("Continue", "CONTINUE") : LOCTEXT("ContinueNone", "CONTINUE   ·   NO SAVE YET");
	case EItem::Settings:
		return LOCTEXT("SettingsItem", "SETTINGS");
	case EItem::Credits:
		return LOCTEXT("CreditsItem", "CREDITS");
	default:
		return LOCTEXT("Quit", "QUIT");
	}
}

bool STDHomeScreen::Enabled(int32 Index) const
{
	return Items.IsValidIndex(Index) && (Items[Index] != EItem::Continue || bHasProgress);
}

FSlateColor STDHomeScreen::ItemColor(int32 Index) const
{
	if (!Enabled(Index))
	{
		return FSlateColor(FLinearColor(TDHomeStyle::Dim.R, TDHomeStyle::Dim.G, TDHomeStyle::Dim.B, 0.45f));
	}
	if (Index == Selected)
	{
		return FSlateColor(bConfirmNew && Items[Index] == EItem::New ? FLinearColor(0.95f, 0.55f, 0.25f) : TDHomeStyle::Rope);
	}
	return FSlateColor(FLinearColor(TDHomeStyle::Ink.R, TDHomeStyle::Ink.G, TDHomeStyle::Ink.B, 0.78f));
}

EVisibility STDHomeScreen::MarkVisibility(int32 Index) const
{
	return Index == Selected ? EVisibility::HitTestInvisible : EVisibility::Hidden;
}

void STDHomeScreen::Move(int32 Dir)
{
	for (int32 Tries = 0; Tries < Items.Num(); ++Tries)   // past what can't be chosen
	{
		Selected = (Selected + Dir + Items.Num()) % Items.Num();
		if (Enabled(Selected))
		{
			break;
		}
	}
	bConfirmNew = false;
	bSettings = false;
	bCredits = false;
}

void STDHomeScreen::OpenSettingsPage(int32 PageIndex)
{
	for (int32 I = 0; I < Items.Num(); ++I)
	{
		if (Items[I] == EItem::Settings)
		{
			Selected = I;
			break;
		}
	}
	bConfirmNew = false;
	bCredits = false;
	bSettings = true;
	if (SettingsPanel.IsValid())
	{
		SettingsPanel->SetPage(PageIndex);
	}
}

void STDHomeScreen::Activate()
{
	if (!Enabled(Selected))
	{
		return;
	}
	switch (Items[Selected])
	{
	case EItem::Continue:
		OnAction.ExecuteIfBound(0);
		break;
	case EItem::New:
		if (bHasProgress && !bConfirmNew)
		{
			bConfirmNew = true;
		}
		else
		{
			OnAction.ExecuteIfBound(1);
		}
		break;
	case EItem::Settings:
		bSettings = !bSettings;
		bCredits = false;
		if (bSettings && SettingsPanel.IsValid())
		{
			SettingsPanel->FocusFirstRow();
		}
		break;
	case EItem::Credits:
		bCredits = !bCredits;
		bSettings = false;
		break;
	default:
		OnAction.ExecuteIfBound(2);
		break;
	}
}

void STDHomeScreen::PokeFish()
{
	FishPoke = 1.f;
	OnFish.ExecuteIfBound();
}

bool STDHomeScreen::OverFish(const FGeometry& Geometry, const FVector2f& Local) const
{
	const FVector2f Size = Geometry.GetLocalSize();
	const float K = Size.Y / 1080.f;
	return Fade(1.6f, 1.2f) > 0.5f && FMath::Abs(Local.X - (Size.X - 196.f * K)) <= 104.f * K && FMath::Abs(Local.Y - (Size.Y - 150.f * K)) <= 64.f * K;
}

FReply STDHomeScreen::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	ATDRopeTestHarness::NotePressed(InKeyEvent.GetKey());
	Press(InKeyEvent.GetKey());
	return FReply::Handled();   // nothing reaches the game behind the menu
}

void STDHomeScreen::Press(const FKey& Key)
{
	if (bSettings && SettingsPanel.IsValid())
	{
		if (!SettingsPanel->Press(Key))
		{
			bSettings = false;
		}
		return;
	}
	const bool bOnSettings = Items.IsValidIndex(Selected) && Items[Selected] == EItem::Settings;
	if (Key == EKeys::Up || Key == EKeys::W || Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_LeftStick_Up)
	{
		Move(-1);
	}
	else if (Key == EKeys::Down || Key == EKeys::S || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::Gamepad_LeftStick_Down)
	{
		Move(1);
	}
	else if ((Key == EKeys::Right || Key == EKeys::D || Key == EKeys::Gamepad_DPad_Right || Key == EKeys::Gamepad_LeftStick_Right) && bOnSettings)
	{
		bSettings = true;
		bCredits = false;
		if (SettingsPanel.IsValid())
		{
			SettingsPanel->FocusFirstRow();
		}
	}
	else if (Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::E || Key == EKeys::Gamepad_FaceButton_Bottom)
	{
		Activate();
	}
	else if (Key == EKeys::Escape || Key == EKeys::BackSpace || Key == EKeys::Gamepad_FaceButton_Right)
	{
		bCredits = false;
		bSettings = false;
		bConfirmNew = false;
	}
}

FReply STDHomeScreen::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FVector2f Local = MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition());
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton && OverFish(MyGeometry, Local))
	{
		PokeFish();
	}
	return FReply::Handled();
}

FCursorReply STDHomeScreen::OnCursorQuery(const FGeometry& MyGeometry, const FPointerEvent& CursorEvent) const
{
	const FVector2f Local = MyGeometry.AbsoluteToLocal(CursorEvent.GetScreenSpacePosition());
	return OverFish(MyGeometry, Local) ? FCursorReply::Cursor(EMouseCursor::Hand) : FCursorReply::Unhandled();
}

void STDHomeScreen::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SCompoundWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
	// Loading takes a while: somebody who was at another window meanwhile comes back to a menu that never got the keyboard.
	if (!HasAnyUserFocusOrFocusedDescendants()) { FSlateApplication::Get().SetAllUserFocus(AsShared(), EFocusCause::SetDirectly); }
	Time += InDeltaTime;
	// the fish turns slowly, and fast for a moment after a poke
	FishPoke = FMath::Max(0.f, FishPoke - InDeltaTime / 1.6f);
	FishAngle = FMath::Fmod(FishAngle + InDeltaTime * (1.5f + 16.f * FishPoke * FishPoke), 2.f * PI);
}

// The fish, bottom right: a flat fish turning about its own upright, so its length swings from full to a sliver and
// back the other way round. Drawn in pixel rows in the menu's own colours (the body in the type's off-white, darker
// along the back, tail and fins in the rope's orange); it bobs a little. Poked, it swells, spins up, and FISH rises.
void STDHomeScreen::PaintFish(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, const FVector2f& Size) const
{
	using namespace TDHomeStyle;
	const float In = Fade(1.6f, 1.2f);
	if (In <= 0.f)
	{
		return;
	}
	const float K = Size.Y / 1080.f;
	const float Swell = FishPoke * FishPoke;
	const float S = 64.f * K * (1.f + 0.22f * Swell);                 // screen units per fish unit; it is 2.4 units long
	const FVector2f C(Size.X - 196.f * K, Size.Y - 150.f * K + 6.f * K * FMath::Sin(float(Time) * 1.7f));
	const float Cos = FMath::Cos(FishAngle);
	const float Turn = (Cos < 0.f ? -1.f : 1.f) * FMath::Max(FMath::Abs(Cos), 0.07f);   // edge on, still a sliver
	const float Row = FMath::Max(1.f, K);
	const float Rows = Row / S;
	const auto Span = [&](float Y, float X0, float X1, const FLinearColor& Colour)
	{
		const float A = C.X + X0 * Turn * S;
		const float B = C.X + X1 * Turn * S;
		Box(Out, Layer, Geometry, FMath::Min(A, B), C.Y + Y * S, FMath::Max(FMath::Abs(B - A), Row), Row + 0.5f, Colour);
	};
	const FLinearColor Body(Ink.R, Ink.G, Ink.B, 0.95f * In);
	const FLinearColor Back(0.50f, 0.53f, 0.54f, 0.95f * In);
	const FLinearColor Fin(Rope.R, Rope.G, Rope.B, 0.95f * In);
	for (float Y = -0.50f; Y <= 0.50f; Y += Rows)                      // the tail, with a shallow V in its end
	{
		const float Ay = FMath::Abs(Y);
		const float Inner = Ay <= 0.06f ? -0.72f : -0.72f - (Ay - 0.06f) / 0.44f * 0.62f;
		const float End = -1.34f + 0.16f * (1.f - Ay / 0.5f);
		if (Inner > End)
		{
			Span(Y, End, Inner, Fin);
		}
	}
	for (float Y = -0.74f; Y <= -0.30f; Y += Rows)                     // the fin on its back, swept aft
	{
		const float T = (Y + 0.74f) / 0.44f;
		Span(Y, FMath::Lerp(-0.10f, -0.42f, T), FMath::Lerp(0.00f, 0.50f, T), Fin);
	}
	for (float Y = 0.20f; Y <= 0.62f; Y += Rows)                       // the one under its belly
	{
		const float T = 1.f - (Y - 0.20f) / 0.42f;
		Span(Y, FMath::Lerp(-0.05f, -0.25f, T), FMath::Lerp(0.00f, 0.30f, T), Fin);
	}
	for (float Y = -0.42f; Y <= 0.42f; Y += Rows)                      // the body
	{
		const float Half = 0.90f * FMath::Sqrt(FMath::Max(0.f, 1.f - FMath::Square(Y / 0.42f)));
		Span(Y, 0.12f - Half, 0.12f + Half, Y < -0.13f ? Back : Body);
	}
	for (float Y = -0.24f; Y <= 0.24f; Y += Rows)                      // the gill
	{
		const float X = 0.42f - 0.09f * (1.f - FMath::Square(Y / 0.24f));
		Span(Y, X, X + 0.035f, FLinearColor(0.f, 0.f, 0.f, 0.30f * In));
	}
	for (float Y = -0.17f; Y <= -0.04f; Y += Rows)                     // the eye
	{
		Span(Y, 0.68f, 0.80f, FLinearColor(0.02f, 0.02f, 0.02f, In));
	}
	if (FishPoke > 0.f)
	{
		// the word, rising off it and fading (the type is fixed-width: about 15 units a letter at this size)
		const float Up = (1.f - FishPoke) * 34.f * K;
		const FSlateFontInfo Font = TDFonts::Mono(17.f, true, 300);
		FSlateDrawElement::MakeText(Out, Layer + 1,
			Geometry.ToPaintGeometry(FVector2f(140.f, 32.f), FSlateLayoutTransform(1.f, FVector2f(C.X - 31.f, C.Y - 84.f * K - Up))),
			FString(TEXT("FISH")), Font, ESlateDrawEffect::None, FLinearColor(Rope.R, Rope.G, Rope.B, FMath::Min(1.f, FishPoke * 1.6f)));
	}
}

int32 STDHomeScreen::OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out,
	int32 LayerId, const FWidgetStyle& Style, bool bParentEnabled) const
{
	using namespace TDHomeStyle;
	const FVector2f Size = G.GetLocalSize();
	const float In = Fade(0.f, 1.5f);
	// the street behind, a little darker everywhere, a lot darker under the words, and dark bars top and bottom
	Box(Out, LayerId, G, 0.f, 0.f, Size.X, Size.Y, FLinearColor(0.f, 0.f, 0.f, 0.14f + 0.6f * (1.f - In)));
	const float Reach = Size.X * 0.64f;
	TArray<FSlateGradientStop> Across;
	for (int32 i = 0; i <= 12; ++i)
	{
		const float U = float(i) / 12.f;
		const float S = 1.f - U * U * (3.f - 2.f * U);
		Across.Add(FSlateGradientStop(FVector2f(Reach * U, 0.f), FLinearColor(0.004f, 0.004f, 0.005f, 0.80f * FMath::Pow(S, 1.3f))));
	}
	FSlateDrawElement::MakeGradient(Out, LayerId, G.ToPaintGeometry(FVector2f(Reach, Size.Y), FSlateLayoutTransform()),
		Across, Orient_Vertical, ESlateDrawEffect::None);
	const float Bar = Size.Y * 0.12f;
	TArray<FSlateGradientStop> Down = { FSlateGradientStop(FVector2f(0.f, 0.f), FLinearColor(0.f, 0.f, 0.f, 0.42f)),
		FSlateGradientStop(FVector2f(0.f, Bar), FLinearColor(0.f, 0.f, 0.f, 0.f)) };
	TArray<FSlateGradientStop> Up = { FSlateGradientStop(FVector2f(0.f, 0.f), FLinearColor(0.f, 0.f, 0.f, 0.f)),
		FSlateGradientStop(FVector2f(0.f, Bar), FLinearColor(0.f, 0.f, 0.f, 0.42f)) };
	FSlateDrawElement::MakeGradient(Out, LayerId, G.ToPaintGeometry(FVector2f(Size.X, Bar), FSlateLayoutTransform()),
		Down, Orient_Horizontal, ESlateDrawEffect::None);
	FSlateDrawElement::MakeGradient(Out, LayerId, G.ToPaintGeometry(FVector2f(Size.X, Bar), FSlateLayoutTransform(1.f, FVector2f(0.f, Size.Y - Bar))),
		Up, Orient_Horizontal, ESlateDrawEffect::None);
	int32 Layer = SCompoundWidget::OnPaint(Args, G, Cull, Out, LayerId + 1, Style, bParentEnabled);
	PaintFish(Out, Layer + 1, G, Size);
	Layer += 2;
	// film grain, 24 times a second, the same as the loading screen
	const uint32 Frame = uint32(Time * 24.0) + Seed;
	const float Px = FMath::Max(1.f, Size.Y / 1080.f);
	for (uint32 i = 0; i < 900u; ++i)
	{
		const float X = Hash(Frame, i * 2u) * Size.X;
		const float Y = Hash(Frame, i * 2u + 1u) * Size.Y;
		const float A = 0.035f + 0.05f * Hash(Frame + 7u, i);
		const FLinearColor C = (i & 1u) ? FLinearColor(0.f, 0.f, 0.f, A * 1.5f) : FLinearColor(1.f, 0.97f, 0.9f, A);
		Box(Out, Layer + 1, G, X, Y, Px * (1.f + float(i % 3u == 0u)), Px, C);
	}
	return Layer + 1;
}

#undef LOCTEXT_NAMESPACE
