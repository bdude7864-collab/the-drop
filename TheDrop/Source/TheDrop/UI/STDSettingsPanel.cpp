// THE DROP - shared settings panel (see STDSettingsPanel.h).
#include "UI/STDSettingsPanel.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/Layout/SWidgetSwitcher.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "TDSettings"

namespace TDSettingsStyle
{
	const FLinearColor Ink(0.86f, 0.84f, 0.80f);
	const FLinearColor Dim(0.58f, 0.57f, 0.55f);
	const FLinearColor Rope(0.89f, 0.42f, 0.13f);
	const FLinearColor PanelBack(0.006f, 0.006f, 0.007f, 0.88f);
	const FLinearColor TrackBack(0.055f, 0.054f, 0.052f, 0.95f);

	void PaintBox(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, float X, float Y, float W, float H, const FLinearColor& C)
	{
		FSlateDrawElement::MakeBox(Out, Layer,
			G.ToPaintGeometry(FVector2f(FMath::Max(0.f, W), FMath::Max(0.f, H)), FSlateLayoutTransform(1.f, FVector2f(X, Y))),
			FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, C);
	}
}

namespace
{
	// Interactive horizontal slider bar that supports clicking and dragging with the mouse.
	class STDSliderTrack : public SLeafWidget
	{
	public:
		DECLARE_DELEGATE_OneParam(FOnValueScrubbed, float);

		SLATE_BEGIN_ARGS(STDSliderTrack) {}
			SLATE_ATTRIBUTE(float, NormalizedValue)
			SLATE_ATTRIBUTE(bool, Highlighted)
			SLATE_EVENT(FOnValueScrubbed, OnScrubbed)
			SLATE_EVENT(FSimpleDelegate, OnRowHovered)
		SLATE_END_ARGS()

		void Construct(const FArguments& InArgs)
		{
			NormalizedValue = InArgs._NormalizedValue;
			Highlighted = InArgs._Highlighted;
			OnScrubbed = InArgs._OnScrubbed;
			OnRowHovered = InArgs._OnRowHovered;
		}

		virtual FVector2D ComputeDesiredSize(float) const override
		{
			return FVector2D(136.0, 18.0);
		}

		virtual void OnMouseEnter(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override
		{
			SLeafWidget::OnMouseEnter(MyGeometry, MouseEvent);
			OnRowHovered.ExecuteIfBound();
		}

		virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override
		{
			if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
			{
				bDragging = true;
				OnRowHovered.ExecuteIfBound();
				ScrubAt(MyGeometry, MouseEvent);
				return FReply::Handled().CaptureMouse(SharedThis(this));
			}
			return FReply::Unhandled();
		}

		virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override
		{
			if (bDragging && HasMouseCapture())
			{
				ScrubAt(MyGeometry, MouseEvent);
				return FReply::Handled();
			}
			return FReply::Unhandled();
		}

		virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override
		{
			if (bDragging && MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
			{
				bDragging = false;
				ScrubAt(MyGeometry, MouseEvent);
				return FReply::Handled().ReleaseMouseCapture();
			}
			return FReply::Unhandled();
		}

		virtual FCursorReply OnCursorQuery(const FGeometry&, const FPointerEvent&) const override
		{
			return FCursorReply::Cursor(EMouseCursor::Hand);
		}

		virtual int32 OnPaint(const FPaintArgs&, const FGeometry& AllottedGeometry, const FSlateRect&,
			FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle&, bool) const override
		{
			using namespace TDSettingsStyle;
			const FVector2f Size = AllottedGeometry.GetLocalSize();
			const float T = FMath::Clamp(NormalizedValue.Get(0.f), 0.f, 1.f);
			const bool bHot = Highlighted.Get(false);
			const float TrackH = 4.f;
			const float TrackY = (Size.Y - TrackH) * 0.5f;
			PaintBox(OutDrawElements, LayerId, AllottedGeometry, 0.f, TrackY, Size.X, TrackH, TrackBack);
			const FLinearColor Fill = bHot ? Rope : FLinearColor(Ink.R, Ink.G, Ink.B, 0.72f);
			PaintBox(OutDrawElements, LayerId + 1, AllottedGeometry, 0.f, TrackY, Size.X * T, TrackH, Fill);
			const float PipX = FMath::Clamp(Size.X * T - 2.f, 0.f, FMath::Max(0.f, Size.X - 4.f));
			PaintBox(OutDrawElements, LayerId + 2, AllottedGeometry, PipX, TrackY - 3.f, 4.f, TrackH + 6.f,
				bHot ? Ink : FLinearColor(Ink.R, Ink.G, Ink.B, 0.85f));
			return LayerId + 2;
		}

	private:
		void ScrubAt(const FGeometry& Geometry, const FPointerEvent& Event)
		{
			const FVector2f Local = Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition());
			const float Width = FMath::Max(1.f, Geometry.GetLocalSize().X);
			OnScrubbed.ExecuteIfBound(FMath::Clamp(Local.X / Width, 0.f, 1.f));
		}

		TAttribute<float> NormalizedValue;
		TAttribute<bool> Highlighted;
		FOnValueScrubbed OnScrubbed;
		FSimpleDelegate OnRowHovered;
		bool bDragging = false;
	};

	// Small three-step dark calibration picture for display gamma: Barely seen / Clear / Bright.
	class STDBrightnessTestCard : public SLeafWidget
	{
	public:
		SLATE_BEGIN_ARGS(STDBrightnessTestCard) {}
		SLATE_END_ARGS()

		void Construct(const FArguments&) {}

		virtual FVector2D ComputeDesiredSize(float) const override
		{
			return FVector2D(472.0, 44.0);
		}

		virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&,
			FSlateWindowElementList& Out, int32 LayerId, const FWidgetStyle&, bool) const override
		{
			using namespace TDSettingsStyle;
			const FVector2f Size = G.GetLocalSize();
			const float Gamma = static_cast<float>(FMath::Clamp(FTDSettings::Get().Brightness, 1.80, 2.60));
			// Curves physical dark targets by 2.2/Gamma so the test strip shows the exact dark-tone separation
			// even if the OS compositor or capture tool reads pre-LUT backbuffer values.
			const auto Tone = [Gamma](float BaseLinear) -> FLinearColor
			{
				const float Curved = FMath::Pow(FMath::Max(BaseLinear, 0.0001f), 2.20f / Gamma);
				return FLinearColor(Curved, Curved, Curved, 1.f);
			};

			// Outer hairline and deep black ground
			PaintBox(Out, LayerId, G, 0.f, 0.f, Size.X, Size.Y, FLinearColor(0.08f, 0.08f, 0.08f, 0.9f));
			PaintBox(Out, LayerId + 1, G, 1.f, 1.f, Size.X - 2.f, Size.Y - 2.f, FLinearColor(0.0006f, 0.0006f, 0.0007f, 1.f));

			const float Gap = 8.f;
			const float CellW = (Size.X - Gap * 4.f) / 3.f;
			const float CellH = Size.Y - 12.f;
			const float Marks[3] = { 0.0032f, 0.0150f, 0.0580f };
			const TCHAR* Labels[3] = { TEXT("BARELY SEEN"), TEXT("CLEAR"), TEXT("BRIGHT") };
			const FSlateFontInfo SmallFont = TDFonts::Mono(9.f, false, 160);

			for (int32 I = 0; I < 3; ++I)
			{
				const float X = Gap + float(I) * (CellW + Gap);
				const float Y = 6.f;
				const FLinearColor MarkCol = Tone(Marks[I]);
				// Subtle swatch card + inner rigging cross mark on the left, label on the right
				PaintBox(Out, LayerId + 2, G, X, Y, 34.f, CellH, MarkCol);
				PaintBox(Out, LayerId + 3, G, X + 16.f, Y + 5.f, 2.f, CellH - 10.f, FLinearColor(0.0005f, 0.0005f, 0.0006f, 0.65f));
				PaintBox(Out, LayerId + 3, G, X + 8.f, Y + CellH * 0.5f - 1.f, 18.f, 2.f, FLinearColor(0.0005f, 0.0005f, 0.0006f, 0.65f));

				FSlateDrawElement::MakeText(Out, LayerId + 3,
					G.ToPaintGeometry(FVector2f(CellW - 40.f, 16.f), FSlateLayoutTransform(1.f, FVector2f(X + 42.f, Y + (CellH - 12.f) * 0.5f))),
					FString(Labels[I]), SmallFont, ESlateDrawEffect::None,
					FLinearColor(Dim.R, Dim.G, Dim.B, I == 0 ? 0.68f : 0.85f));
			}
			return LayerId + 3;
		}
	};
}

void STDSettingsPanel::Construct(const FArguments&)
{
	using namespace TDSettingsStyle;
	RefreshControls();

	ChildSlot
	[
		SNew(SBorder)
		.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
		.BorderBackgroundColor(PanelBack)
		.Padding(FMargin(22.f, 16.f))
		[
			SNew(SBox)
			.WidthOverride(536.f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(0.f, 0.f, 0.f, 10.f)
				[
					BuildTabBar()
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(0.f, 0.f, 0.f, 10.f)
				[
					SNew(SBox)
					.HeightOverride(1.f)
					[
						SNew(SImage)
						.Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
						.ColorAndOpacity(FLinearColor(Ink.R, Ink.G, Ink.B, 0.14f))
					]
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					SNew(SWidgetSwitcher)
					.WidgetIndex_Lambda([this]() { return Page; })
					+ SWidgetSwitcher::Slot()
					[
						BuildPictureSoundPage()
					]
					+ SWidgetSwitcher::Slot()
					[
						BuildPlayPage()
					]
					+ SWidgetSwitcher::Slot()
					[
						BuildControlsPage()
					]
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(0.f, 10.f, 0.f, 0.f)
				[
					SNew(STextBlock)
					.Font(TDFonts::Mono(9.5f, false, 150))
					.Text_Lambda([this]()
					{
						return Page == 2
							? LOCTEXT("ControlsFoot", "Q / E  PAGE      UP / DOWN  SCROLL      ESC / B  BACK")
							: LOCTEXT("SettingsFoot", "LEFT / RIGHT  ADJUST      Q / E  PAGE      KEPT FOR NEXT TIME");
					})
					.ColorAndOpacity(FLinearColor(Dim.R, Dim.G, Dim.B, 0.72f))
				]
			]
		]
	];
}

UWorld* STDSettingsPanel::ResolveWorld() const
{
	if (GEngine == nullptr)
	{
		return nullptr;
	}
	for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
	{
		if ((Ctx.WorldType == EWorldType::Game || Ctx.WorldType == EWorldType::PIE) && Ctx.World() != nullptr)
		{
			return Ctx.World();
		}
	}
	return nullptr;
}

void STDSettingsPanel::FocusFirstRow()
{
	SelectedRow = Page == 2 ? 0 : 1;
	RefreshControls();
}

void STDSettingsPanel::SetPage(int32 NewPage)
{
	Page = (NewPage % 3 + 3) % 3;
	if (Page == 2)
	{
		RefreshControls();
		SelectedRow = 0;
		if (ControlsScroll.IsValid())
		{
			ControlsScroll->ScrollToStart();
		}
	}
	else
	{
		SelectedRow = FMath::Clamp(SelectedRow, 0, RowsOnPage());
		if (SelectedRow == 0)
		{
			SelectedRow = 1;
		}
	}
}

int32 STDSettingsPanel::RowsOnPage() const
{
	return Page == 0 ? 6 : Page == 1 ? 5 : 0;
}

bool STDSettingsPanel::FieldForRow(int32 InPage, int32 InRow, TD::Settings::Field& OutField) const
{
	if (InPage == 0)
	{
		switch (InRow)
		{
		case 1: OutField = TD::Settings::Field::Quality; return true;
		case 2: OutField = TD::Settings::Field::WindowMode; return true;
		case 3: OutField = TD::Settings::Field::Brightness; return true;
		case 4: OutField = TD::Settings::Field::MasterVolume; return true;
		case 5: OutField = TD::Settings::Field::VoiceVolume; return true;
		case 6: OutField = TD::Settings::Field::EffectsVolume; return true;
		default: return false;
		}
	}
	if (InPage == 1)
	{
		switch (InRow)
		{
		case 1: OutField = TD::Settings::Field::MouseLook; return true;
		case 2: OutField = TD::Settings::Field::PadLook; return true;
		case 3: OutField = TD::Settings::Field::InvertY; return true;
		case 4: OutField = TD::Settings::Field::HeadMotion; return true;
		case 5: OutField = TD::Settings::Field::WordSize; return true;
		default: return false;
		}
	}
	return false;
}

void STDSettingsPanel::RefreshControls()
{
	FTDSettings::GatherControls(ControlRows);
}

TSharedRef<SWidget> STDSettingsPanel::BuildTabBar()
{
	using namespace TDSettingsStyle;
	const FText TabTitles[3] = {
		LOCTEXT("TabPicSound", "PICTURE & SOUND"),
		LOCTEXT("TabPlay", "PLAY"),
		LOCTEXT("TabControls", "CONTROLS")
	};

	TSharedRef<SHorizontalBox> Tabs = SNew(SHorizontalBox);
	for (int32 T = 0; T < 3; ++T)
	{
		Tabs->AddSlot()
		.AutoWidth()
		.Padding(0.f, 0.f, T < 2 ? 20.f : 0.f, 0.f)
		[
			SNew(SButton)
			.ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder"))
			.IsFocusable(false)
			.ContentPadding(FMargin(0.f, 3.f))
			.OnHovered_Lambda([this]() { SelectedRow = 0; })
			.OnClicked_Lambda([this, T]() { SetPage(T); return FReply::Handled(); })
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					SNew(STextBlock)
					.Font(TDFonts::Mono(12.f, true, 220))
					.Text(TabTitles[T])
					.ColorAndOpacity_Lambda([this, T]()
					{
						if (Page == T)
						{
							return FSlateColor(Rope);
						}
						return FSlateColor(FLinearColor(Ink.R, Ink.G, Ink.B, SelectedRow == 0 ? 0.72f : 0.50f));
					})
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(0.f, 3.f, 0.f, 0.f)
				[
					SNew(SBox)
					.HeightOverride(2.f)
					[
						SNew(SImage)
						.Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
						.ColorAndOpacity_Lambda([this, T]()
						{
							return Page == T ? Rope : FLinearColor(0.f, 0.f, 0.f, 0.f);
						})
					]
				]
			]
		];
	}

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 6.f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(10.5f, true, 300))
				.Text(LOCTEXT("SettingsKicker", "SETTINGS"))
				.ColorAndOpacity(Dim)
			]
			+ SHorizontalBox::Slot()
			.FillWidth(1.f)
			[
				SNew(SSpacer)
			]
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(9.5f, false, 180))
				.Text(LOCTEXT("PageKeys", "[Q / LB]   [E / RB]"))
				.ColorAndOpacity(FLinearColor(Dim.R, Dim.G, Dim.B, 0.65f))
			]
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			Tabs
		];
}

TSharedRef<SWidget> STDSettingsPanel::BuildChoiceRow(int32 InPage, int32 InRow, TD::Settings::Field Which, const TArray<FText>& Choices)
{
	using namespace TDSettingsStyle;
	TSharedRef<SHorizontalBox> Chips = SNew(SHorizontalBox);
	for (int32 C = 0; C < Choices.Num(); ++C)
	{
		Chips->AddSlot()
		.AutoWidth()
		.Padding(C == 0 ? 0.f : 12.f, 0.f, 0.f, 0.f)
		[
			SNew(SButton)
			.ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder"))
			.IsFocusable(false)
			.ContentPadding(FMargin(2.f, 3.f))
			.OnHovered_Lambda([this, InPage, InRow]() { if (Page == InPage) { SelectedRow = InRow; } })
			.OnClicked_Lambda([this, InPage, InRow, Which, C]()
			{
				if (Page == InPage)
				{
					SelectedRow = InRow;
				}
				FTDSettings::SetFieldChoice(Which, C, ResolveWorld());
				return FReply::Handled();
			})
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(11.5f, true, 140))
				.Text(Choices[C])
				.ColorAndOpacity_Lambda([Which, C]()
				{
					const TD::Settings::Values& V = FTDSettings::Get();
					const int32 Active = Which == TD::Settings::Field::Quality ? V.Quality
						: Which == TD::Settings::Field::WindowMode ? V.WindowMode
						: Which == TD::Settings::Field::InvertY ? (V.bInvertY ? 1 : 0)
						: V.WordSize;
					return FSlateColor(Active == C ? Rope : FLinearColor(Ink.R, Ink.G, Ink.B, 0.52f));
				})
			]
		];
	}

	const FText LabelText = FText::FromString(UTF8_TO_TCHAR(TD::Settings::FieldLabel(Which)));
	return SNew(SButton)
		.ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder"))
		.IsFocusable(false)
		.ContentPadding(FMargin(0.f, 3.f))
		.OnHovered_Lambda([this, InPage, InRow]() { if (Page == InPage) { SelectedRow = InRow; } })
		.OnClicked_Lambda([this, InPage, InRow, Which]()
		{
			if (Page == InPage)
			{
				SelectedRow = InRow;
			}
			FTDSettings::StepField(Which, 1, ResolveWorld());
			return FReply::Handled();
		})
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			.Padding(0.f, 0.f, 10.f, 0.f)
			[
				SNew(SBox)
				.WidthOverride(12.f)
				.HeightOverride(2.f)
				[
					SNew(SImage)
					.Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
					.ColorAndOpacity(Rope)
					.Visibility_Lambda([this, InPage, InRow]()
					{
						return (Page == InPage && SelectedRow == InRow) ? EVisibility::HitTestInvisible : EVisibility::Hidden;
					})
				]
			]
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(11.5f, false, 150))
				.Text(LabelText)
				.ColorAndOpacity_Lambda([this, InPage, InRow]()
				{
					return FSlateColor((Page == InPage && SelectedRow == InRow) ? Ink : FLinearColor(Ink.R, Ink.G, Ink.B, 0.78f));
				})
			]
			+ SHorizontalBox::Slot()
			.FillWidth(1.f)
			[
				SNew(SSpacer)
			]
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			[
				Chips
			]
		];
}

TSharedRef<SWidget> STDSettingsPanel::BuildSliderRow(int32 InPage, int32 InRow, TD::Settings::Field Which)
{
	using namespace TDSettingsStyle;
	const FText LabelText = FText::FromString(UTF8_TO_TCHAR(TD::Settings::FieldLabel(Which)));
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		.Padding(0.f, 0.f, 10.f, 0.f)
		[
			SNew(SBox)
			.WidthOverride(12.f)
			.HeightOverride(2.f)
			[
				SNew(SImage)
				.Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
				.ColorAndOpacity(Rope)
				.Visibility_Lambda([this, InPage, InRow]()
				{
					return (Page == InPage && SelectedRow == InRow) ? EVisibility::HitTestInvisible : EVisibility::Hidden;
				})
			]
		]
		+ SHorizontalBox::Slot()
		.FillWidth(1.f)
		.VAlign(VAlign_Center)
		[
			SNew(SButton)
			.ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder"))
			.IsFocusable(false)
			.ContentPadding(FMargin(0.f, 4.f))
			.OnHovered_Lambda([this, InPage, InRow]() { if (Page == InPage) { SelectedRow = InRow; } })
			.OnClicked_Lambda([this, InPage, InRow]()
			{
				if (Page == InPage)
				{
					SelectedRow = InRow;
				}
				return FReply::Handled();
			})
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(11.5f, false, 150))
				.Text(LabelText)
				.ColorAndOpacity_Lambda([this, InPage, InRow]()
				{
					return FSlateColor((Page == InPage && SelectedRow == InRow) ? Ink : FLinearColor(Ink.R, Ink.G, Ink.B, 0.78f));
				})
			]
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		[
			SNew(SButton)
			.ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder"))
			.IsFocusable(false)
			.ContentPadding(FMargin(6.f, 3.f))
			.OnHovered_Lambda([this, InPage, InRow]() { if (Page == InPage) { SelectedRow = InRow; } })
			.OnClicked_Lambda([this, InPage, InRow, Which]()
			{
				if (Page == InPage) { SelectedRow = InRow; }
				FTDSettings::StepField(Which, -1, ResolveWorld());
				return FReply::Handled();
			})
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(12.f, true, 80))
				.Text(FText::FromString(TEXT("<")))
				.ColorAndOpacity(Dim)
			]
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		.Padding(2.f, 0.f)
		[
			SNew(STDSliderTrack)
			.NormalizedValue_Lambda([Which]()
			{
				return static_cast<float>(TD::Settings::Normalized01(FTDSettings::Get(), Which));
			})
			.Highlighted_Lambda([this, InPage, InRow]()
			{
				return Page == InPage && SelectedRow == InRow;
			})
			.OnRowHovered_Lambda([this, InPage, InRow]()
			{
				if (Page == InPage) { SelectedRow = InRow; }
			})
			.OnScrubbed_Lambda([this, Which](float T01)
			{
				FTDSettings::SetFieldNormalized(Which, T01, ResolveWorld());
			})
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		[
			SNew(SButton)
			.ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder"))
			.IsFocusable(false)
			.ContentPadding(FMargin(6.f, 3.f))
			.OnHovered_Lambda([this, InPage, InRow]() { if (Page == InPage) { SelectedRow = InRow; } })
			.OnClicked_Lambda([this, InPage, InRow, Which]()
			{
				if (Page == InPage) { SelectedRow = InRow; }
				FTDSettings::StepField(Which, 1, ResolveWorld());
				return FReply::Handled();
			})
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(12.f, true, 80))
				.Text(FText::FromString(TEXT(">")))
				.ColorAndOpacity(Dim)
			]
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		[
			SNew(SBox)
			.WidthOverride(62.f)
			.HAlign(HAlign_Right)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(11.5f, true, 110))
				.Text_Lambda([Which]()
				{
					return FText::FromString(UTF8_TO_TCHAR(TD::Settings::FormatValue(FTDSettings::Get(), Which).c_str()));
				})
				.ColorAndOpacity_Lambda([this, InPage, InRow]()
				{
					return FSlateColor((Page == InPage && SelectedRow == InRow) ? Rope : Ink);
				})
			]
		];
}

TSharedRef<SWidget> STDSettingsPanel::BuildPictureSoundPage()
{
	using namespace TDSettingsStyle;
	const TArray<FText> Qualities = {
		LOCTEXT("QLow", "LOW"),
		LOCTEXT("QMed", "MEDIUM"),
		LOCTEXT("QHigh", "HIGH"),
		LOCTEXT("QEpic", "EPIC")
	};
	const TArray<FText> Windows = {
		LOCTEXT("WFull", "FULLSCREEN"),
		LOCTEXT("WBorder", "BORDERLESS"),
		LOCTEXT("WWin", "WINDOWED")
	};

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 3.f)
		[
			BuildChoiceRow(0, 1, TD::Settings::Field::Quality, Qualities)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 3.f)
		[
			BuildChoiceRow(0, 2, TD::Settings::Field::WindowMode, Windows)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 3.f)
		[
			BuildSliderRow(0, 3, TD::Settings::Field::Brightness)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(22.f, 2.f, 0.f, 4.f)
		[
			SNew(STDBrightnessTestCard)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(22.f, 0.f, 0.f, 8.f)
		[
			SNew(STextBlock)
			.Font(TDFonts::Body(14.5f, true))
			.Text(LOCTEXT("GammaHint", "Set brightness until the left mark barely shows against the dark."))
			.ColorAndOpacity(FLinearColor(0.78f, 0.76f, 0.72f, 0.85f))
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 3.f)
		[
			BuildSliderRow(0, 4, TD::Settings::Field::MasterVolume)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 3.f)
		[
			BuildSliderRow(0, 5, TD::Settings::Field::VoiceVolume)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			BuildSliderRow(0, 6, TD::Settings::Field::EffectsVolume)
		];
}

TSharedRef<SWidget> STDSettingsPanel::BuildPlayPage()
{
	using namespace TDSettingsStyle;
	const TArray<FText> OffOn = {
		LOCTEXT("Off", "OFF"),
		LOCTEXT("On", "ON")
	};
	const TArray<FText> WordSizes = {
		LOCTEXT("WSmall", "SMALL"),
		LOCTEXT("WNormal", "NORMAL"),
		LOCTEXT("WLarge", "LARGE")
	};

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 5.f)
		[
			BuildSliderRow(1, 1, TD::Settings::Field::MouseLook)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 5.f)
		[
			BuildSliderRow(1, 2, TD::Settings::Field::PadLook)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 5.f)
		[
			BuildChoiceRow(1, 3, TD::Settings::Field::InvertY, OffOn)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 5.f)
		[
			BuildSliderRow(1, 4, TD::Settings::Field::HeadMotion)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 8.f)
		[
			BuildChoiceRow(1, 5, TD::Settings::Field::WordSize, WordSizes)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(22.f, 4.f, 0.f, 2.f)
		[
			SNew(SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(FLinearColor(0.015f, 0.015f, 0.017f, 0.85f))
			.Padding(FMargin(12.f, 8.f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					SNew(STextBlock)
					.Font_Lambda([]() { return TDFonts::Mono(FMath::RoundToFloat(10.f * FTDSettings::GetWordSizeScale()), true, 200); })
					.Text(LOCTEXT("PreviewWho", "CONTROL"))
					.ColorAndOpacity(Rope)
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(0.f, 2.f, 0.f, 0.f)
				[
					SNew(STextBlock)
					.Font_Lambda([]() { return TDFonts::Body(FMath::RoundToFloat(16.f * FTDSettings::GetWordSizeScale())); })
					.AutoWrapText(true)
					.Text(LOCTEXT("PreviewLine", "Check your knot before you put your weight on the line."))
					.ColorAndOpacity(Ink)
				]
			]
		];
}

TSharedRef<SWidget> STDSettingsPanel::BuildControlsPage()
{
	using namespace TDSettingsStyle;
	TSharedRef<SScrollBox> Scroll = SAssignNew(ControlsScroll, SScrollBox)
		.ScrollBarAlwaysVisible(false);

	for (int32 I = 0; I < ControlRows.Num(); ++I)
	{
		const FTDControlRow& Row = ControlRows[I];
		Scroll->AddSlot()
		.Padding(0.f, 2.f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.FillWidth(0.38f)
			.VAlign(VAlign_Center)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(10.5f, false, 90))
				.Text(FText::FromString(Row.Action.ToUpper()))
				.ColorAndOpacity(FLinearColor(Ink.R, Ink.G, Ink.B, 0.88f))
			]
			+ SHorizontalBox::Slot()
			.FillWidth(0.34f)
			.VAlign(VAlign_Center)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(10.5f, true, 70))
				.Text(FText::FromString(Row.Keys.ToUpper()))
				.ColorAndOpacity(Rope)
			]
			+ SHorizontalBox::Slot()
			.FillWidth(0.28f)
			.VAlign(VAlign_Center)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(10.5f, false, 70))
				.Text(FText::FromString(Row.Pad.ToUpper()))
				.ColorAndOpacity(FLinearColor(Ink.R, Ink.G, Ink.B, 0.72f))
			]
		];
	}

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.f, 0.f, 0.f, 5.f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.FillWidth(0.38f)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(10.f, true, 200))
				.Text(LOCTEXT("ColAction", "ACTION"))
				.ColorAndOpacity(Dim)
			]
			+ SHorizontalBox::Slot()
			.FillWidth(0.34f)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(10.f, true, 200))
				.Text(LOCTEXT("ColKeys", "KEYS"))
				.ColorAndOpacity(Dim)
			]
			+ SHorizontalBox::Slot()
			.FillWidth(0.28f)
			[
				SNew(STextBlock)
				.Font(TDFonts::Mono(10.f, true, 200))
				.Text(LOCTEXT("ColPad", "PAD"))
				.ColorAndOpacity(Dim)
			]
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			SNew(SBox)
			.MaxDesiredHeight(292.f)
			[
				Scroll
			]
		];
}

bool STDSettingsPanel::Press(const FKey& Key)
{
	if (Key == EKeys::Escape || Key == EKeys::BackSpace || Key == EKeys::Gamepad_FaceButton_Right)
	{
		return false;
	}
	if (Key == EKeys::Q || Key == EKeys::PageUp || Key == EKeys::Gamepad_LeftShoulder)
	{
		SetPage(Page - 1);
		return true;
	}
	if (Key == EKeys::E || Key == EKeys::Tab || Key == EKeys::PageDown || Key == EKeys::Gamepad_RightShoulder)
	{
		SetPage(Page + 1);
		return true;
	}

	const bool bUp = Key == EKeys::Up || Key == EKeys::W || Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_LeftStick_Up;
	const bool bDown = Key == EKeys::Down || Key == EKeys::S || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::Gamepad_LeftStick_Down;
	const bool bLeft = Key == EKeys::Left || Key == EKeys::A || Key == EKeys::Gamepad_DPad_Left || Key == EKeys::Gamepad_LeftStick_Left;
	const bool bRight = Key == EKeys::Right || Key == EKeys::D || Key == EKeys::Gamepad_DPad_Right || Key == EKeys::Gamepad_LeftStick_Right;
	const bool bAccept = Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::Gamepad_FaceButton_Bottom;

	if (Page == 2)
	{
		if ((bUp || bDown) && ControlsScroll.IsValid())
		{
			const float Next = FMath::Max(0.f, ControlsScroll->GetScrollOffset() + (bDown ? 42.f : -42.f));
			ControlsScroll->SetScrollOffset(Next);
			return true;
		}
		if (bLeft || bRight)
		{
			SetPage(Page + (bRight ? 1 : -1));
			return true;
		}
		if (bAccept)
		{
			SetPage(0);
			return true;
		}
		return true;
	}

	const int32 Total = RowsOnPage() + 1; // 0 = tab bar, 1..RowsOnPage
	if (bUp)
	{
		SelectedRow = (SelectedRow - 1 + Total) % Total;
		return true;
	}
	if (bDown)
	{
		SelectedRow = (SelectedRow + 1) % Total;
		return true;
	}
	if (SelectedRow == 0)
	{
		if (bLeft || bRight || bAccept)
		{
			SetPage(Page + (bLeft ? -1 : 1));
		}
		return true;
	}

	TD::Settings::Field Which = TD::Settings::Field::Quality;
	if (FieldForRow(Page, SelectedRow, Which))
	{
		if (bLeft)
		{
			FTDSettings::StepField(Which, -1, ResolveWorld());
		}
		else if (bRight || bAccept)
		{
			FTDSettings::StepField(Which, 1, ResolveWorld());
		}
	}
	return true;
}

#undef LOCTEXT_NAMESPACE
