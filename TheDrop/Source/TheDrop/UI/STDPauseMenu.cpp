// THE DROP - the pause menu (see STDPauseMenu.h).
#include "UI/STDPauseMenu.h"

#include "Misc/App.h"
#include "Rendering/DrawElements.h"
#include "Rope/TDRopeTestHarness.h"
#include "Styling/CoreStyle.h"
#include "UI/STDSettingsPanel.h"
#include "UI/TDFonts.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "TDPause"

namespace TDPauseStyle
{
	const FLinearColor Ink(0.86f, 0.84f, 0.80f);
	const FLinearColor Dim(0.58f, 0.57f, 0.55f);
	const FLinearColor Rope(0.89f, 0.42f, 0.13f);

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

void STDPauseMenu::Construct(const FArguments& InArgs)
{
	using namespace TDPauseStyle;
	PlaceKicker = InArgs._PlaceKicker;
	bHasCamp = InArgs._HasCamp;
	OnAction = InArgs._OnAction;
	Items = { EItem::Resume, EItem::Settings, EItem::LastCamp, EItem::QuitHome };
	Selected = 0;
	Seed = uint32(FMath::Rand()) ^ uint32(FPlatformTime::Cycles());
	ForceVolatile(true);

	TSharedRef<SVerticalBox> Menu = SNew(SVerticalBox);
	for (int32 i = 0; i < Items.Num(); ++i)
	{
		const float Gap = Items[i] == EItem::QuitHome ? 24.f : 0.f;
		Menu->AddSlot()
		.AutoHeight()
		.Padding(0.f, Gap, 0.f, 0.f)
		[
			SNew(SButton)
			.ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder"))
			.IsFocusable(false)
			.ContentPadding(FMargin(0.f, 7.f))
			.OnHovered_Lambda([this, i]()
			{
				if (Enabled(i) && Selected != i)
				{
					Selected = i;
					bConfirmCamp = false;
				}
			})
			.OnClicked_Lambda([this, i]()
			{
				if (Enabled(i))
				{
					Selected = i;
					Activate();
				}
				return FReply::Handled();
			})
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot()
				.AutoWidth()
				.VAlign(VAlign_Center)
				.Padding(0.f, 0.f, 14.f, 0.f)
				[
					SNew(SBox)
					.WidthOverride(20.f)
					.HeightOverride(2.f)
					[
						SNew(SImage)
						.Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
						.ColorAndOpacity(Rope)
						.Visibility(this, &STDPauseMenu::MarkVisibility, i)
					]
				]
				+ SHorizontalBox::Slot()
				.AutoWidth()
				.VAlign(VAlign_Center)
				[
					SNew(STextBlock)
					.Font(TDFonts::Mono(18.f, true, 200))
					.Text_Lambda([this, i]() { return Label(Items[i]); })
					.ColorAndOpacity(this, &STDPauseMenu::ItemColor, i)
					.ShadowOffset(FVector2D(1.f, 1.f))
					.ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.65f))
				]
			]
		];
	}

	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		.HAlign(HAlign_Left)
		.VAlign(VAlign_Top)
		.Padding(FMargin(84.f, 58.f, 0.f, 0.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(4.f, 0.f, 0.f, 4.f)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(10.5f, true, 240))
				.Text(PlaceKicker)
				.Visibility(PlaceKicker.IsEmpty() ? EVisibility::Collapsed : EVisibility::HitTestInvisible)
				.ColorAndOpacity(FLinearColor(Dim.R, Dim.G, Dim.B, 0.85f))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			[
				SNew(STextBlock)
				.Font(TDFonts::Title(72.f, 28))
				.Text(LOCTEXT("PausedTitle", "PAUSED"))
				.ColorAndOpacity(Ink)
				.ShadowOffset(FVector2D(2.f, 2.f))
				.ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.55f))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Left)
			.Padding(4.f, 2.f, 0.f, 0.f)
			[
				SNew(SBox)
				.WidthOverride(290.f)
				.HeightOverride(3.f)
				[
					SNew(SImage)
					.Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
					.ColorAndOpacity(FLinearColor(Rope.R, Rope.G, Rope.B, 0.9f))
				]
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.f, 36.f, 0.f, 0.f)
			[
				Menu
			]
		]
		+ SOverlay::Slot()
		.HAlign(HAlign_Left)
		.VAlign(VAlign_Bottom)
		.Padding(FMargin(88.f, 0.f, 0.f, 34.f))
		[
			SNew(STextBlock)
			.Font(TDFonts::Mono(12.5f, false, 160))
			.Text_Lambda([this]()
			{
				return bSettings
					? LOCTEXT("HintsSettings", "UP / DOWN  CHOOSE      LEFT / RIGHT  ADJUST      Q / E  PAGE      ESC / B  BACK")
					: LOCTEXT("HintsPause", "UP / DOWN  CHOOSE      ENTER / A  SELECT      ESC / START  RESUME");
			})
			.ColorAndOpacity(FLinearColor(Dim.R, Dim.G, Dim.B, 0.80f))
		]
		+ SOverlay::Slot()
		.HAlign(HAlign_Right)
		.VAlign(VAlign_Top)
		.Padding(FMargin(0.f, 44.f, 52.f, 0.f))
		[
			SNew(SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("NoBorder"))
			.Padding(0.f)
			.Visibility_Lambda([this]() { return bSettings ? EVisibility::Visible : EVisibility::Collapsed; })
			[
				SNew(SDPIScaler)
				.DPIScale(1.3f)         // readable at 1280 x 720 too
				[
					SAssignNew(SettingsPanel, STDSettingsPanel)
				]
			]
		]
	];
}

FText STDPauseMenu::Label(EItem Item) const
{
	switch (Item)
	{
	case EItem::Resume:
		return LOCTEXT("Resume", "RESUME");
	case EItem::Settings:
		return LOCTEXT("Settings", "SETTINGS");
	case EItem::LastCamp:
		if (!bHasCamp)
		{
			return LOCTEXT("NoCamp", "BACK TO THE LAST CAMP   \u00B7   NO CAMP YET");
		}
		return bConfirmCamp
			? LOCTEXT("CampConfirm", "BACK TO CAMP?  AGAIN TO CONFIRM")
			: LOCTEXT("LastCamp", "BACK TO THE LAST CAMP");
	default:
		return LOCTEXT("QuitHome", "QUIT TO THE HOME SCREEN");
	}
}

bool STDPauseMenu::Enabled(int32 Index) const
{
	return Items.IsValidIndex(Index) && (Items[Index] != EItem::LastCamp || bHasCamp);
}

FSlateColor STDPauseMenu::ItemColor(int32 Index) const
{
	if (!Enabled(Index))
	{
		return FSlateColor(FLinearColor(TDPauseStyle::Dim.R, TDPauseStyle::Dim.G, TDPauseStyle::Dim.B, 0.45f));
	}
	if (Index == Selected)
	{
		if (bConfirmCamp && Items[Index] == EItem::LastCamp)
		{
			return FSlateColor(FLinearColor(0.95f, 0.55f, 0.25f));
		}
		return FSlateColor(TDPauseStyle::Rope);
	}
	return FSlateColor(FLinearColor(TDPauseStyle::Ink.R, TDPauseStyle::Ink.G, TDPauseStyle::Ink.B, 0.78f));
}

EVisibility STDPauseMenu::MarkVisibility(int32 Index) const
{
	return Index == Selected ? EVisibility::HitTestInvisible : EVisibility::Hidden;
}

void STDPauseMenu::Move(int32 Dir)
{
	for (int32 Tries = 0; Tries < Items.Num(); ++Tries)
	{
		Selected = (Selected + Dir + Items.Num()) % Items.Num();
		if (Enabled(Selected))
		{
			break;
		}
	}
	bConfirmCamp = false;
	bSettings = false;
}

void STDPauseMenu::Activate()
{
	if (!Enabled(Selected))
	{
		return;
	}
	switch (Items[Selected])
	{
	case EItem::Resume:
		OnAction.ExecuteIfBound(0);
		break;
	case EItem::Settings:
		bConfirmCamp = false;
		bSettings = !bSettings;
		if (bSettings && SettingsPanel.IsValid())
		{
			SettingsPanel->FocusFirstRow();
		}
		break;
	case EItem::LastCamp:
		if (!bConfirmCamp)
		{
			bConfirmCamp = true;
			bSettings = false;
		}
		else
		{
			OnAction.ExecuteIfBound(1);
		}
		break;
	default:
		bConfirmCamp = false;
		OnAction.ExecuteIfBound(2);
		break;
	}
}

void STDPauseMenu::OpenSettingsPage(int32 PageIndex)
{
	Selected = 1;
	bConfirmCamp = false;
	bSettings = true;
	if (SettingsPanel.IsValid())
	{
		SettingsPanel->SetPage(PageIndex);
	}
}

void STDPauseMenu::Press(const FKey& Key)
{
	if (Key == EKeys::Gamepad_Special_Right)
	{
		OnAction.ExecuteIfBound(0);
		return;
	}
	if (bSettings && SettingsPanel.IsValid())
	{
		if (!SettingsPanel->Press(Key))
		{
			bSettings = false;
		}
		return;
	}
	if (Key == EKeys::Up || Key == EKeys::W || Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_LeftStick_Up)
	{
		Move(-1);
	}
	else if (Key == EKeys::Down || Key == EKeys::S || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::Gamepad_LeftStick_Down)
	{
		Move(1);
	}
	else if ((Key == EKeys::Right || Key == EKeys::D || Key == EKeys::Gamepad_DPad_Right || Key == EKeys::Gamepad_LeftStick_Right)
		&& Items.IsValidIndex(Selected) && Items[Selected] == EItem::Settings)
	{
		bSettings = true;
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
		if (bConfirmCamp)
		{
			bConfirmCamp = false;
		}
		else
		{
			OnAction.ExecuteIfBound(0);
		}
	}
}

FReply STDPauseMenu::OnKeyDown(const FGeometry&, const FKeyEvent& InKeyEvent)
{
	if (!InKeyEvent.IsRepeat())
	{
		ATDRopeTestHarness::NotePressed(InKeyEvent.GetKey());
		Press(InKeyEvent.GetKey());
	}
	return FReply::Handled();
}

FReply STDPauseMenu::OnMouseButtonDown(const FGeometry&, const FPointerEvent&)
{
	return FReply::Handled();
}

void STDPauseMenu::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SCompoundWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
	const float RealDt = InDeltaTime > 0.f ? InDeltaTime : static_cast<float>(FApp::GetDeltaTime());
	Time += RealDt;
}

int32 STDPauseMenu::OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull,
	FSlateWindowElementList& Out, int32 LayerId, const FWidgetStyle& Style, bool bParentEnabled) const
{
	using namespace TDPauseStyle;
	const FVector2f Size = G.GetLocalSize();
	Box(Out, LayerId, G, 0.f, 0.f, Size.X, Size.Y, FLinearColor(0.003f, 0.003f, 0.004f, 0.44f));

	const float Reach = Size.X * 0.62f;
	TArray<FSlateGradientStop> Across;
	for (int32 i = 0; i <= 12; ++i)
	{
		const float U = float(i) / 12.f;
		const float S = 1.f - U * U * (3.f - 2.f * U);
		Across.Add(FSlateGradientStop(FVector2f(Reach * U, 0.f), FLinearColor(0.004f, 0.004f, 0.005f, 0.82f * FMath::Pow(S, 1.3f))));
	}
	FSlateDrawElement::MakeGradient(Out, LayerId, G.ToPaintGeometry(FVector2f(Reach, Size.Y), FSlateLayoutTransform()),
		Across, Orient_Vertical, ESlateDrawEffect::None);

	const float Bar = Size.Y * 0.10f;
	TArray<FSlateGradientStop> Down = {
		FSlateGradientStop(FVector2f(0.f, 0.f), FLinearColor(0.f, 0.f, 0.f, 0.42f)),
		FSlateGradientStop(FVector2f(0.f, Bar), FLinearColor(0.f, 0.f, 0.f, 0.f))
	};
	TArray<FSlateGradientStop> Up = {
		FSlateGradientStop(FVector2f(0.f, 0.f), FLinearColor(0.f, 0.f, 0.f, 0.f)),
		FSlateGradientStop(FVector2f(0.f, Bar), FLinearColor(0.f, 0.f, 0.f, 0.42f))
	};
	FSlateDrawElement::MakeGradient(Out, LayerId, G.ToPaintGeometry(FVector2f(Size.X, Bar), FSlateLayoutTransform()),
		Down, Orient_Horizontal, ESlateDrawEffect::None);
	FSlateDrawElement::MakeGradient(Out, LayerId, G.ToPaintGeometry(FVector2f(Size.X, Bar), FSlateLayoutTransform(1.f, FVector2f(0.f, Size.Y - Bar))),
		Up, Orient_Horizontal, ESlateDrawEffect::None);

	const int32 Layer = SCompoundWidget::OnPaint(Args, G, Cull, Out, LayerId + 1, Style, bParentEnabled);
	const uint32 Frame = uint32(Time * 24.0) + Seed;
	const float Px = FMath::Max(1.f, Size.Y / 1080.f);
	for (uint32 i = 0; i < 650u; ++i)
	{
		const float X = Hash(Frame, i * 2u) * Size.X;
		const float Y = Hash(Frame, i * 2u + 1u) * Size.Y;
		const float A = 0.025f + 0.04f * Hash(Frame + 7u, i);
		const FLinearColor C = (i & 1u) ? FLinearColor(0.f, 0.f, 0.f, A * 1.4f) : FLinearColor(1.f, 0.97f, 0.9f, A);
		Box(Out, Layer + 1, G, X, Y, Px * (1.f + float(i % 3u == 0u)), Px, C);
	}
	return Layer + 1;
}

#undef LOCTEXT_NAMESPACE
