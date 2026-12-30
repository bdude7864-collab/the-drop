// THE DROP - the end card. See STDEndCard.h.
#include "UI/STDEndCard.h"

#include "Framework/Application/SlateApplication.h"
#include "HAL/PlatformTime.h"
#include "Settings/TDSettings.h"
#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	constexpr float KeyFrom = 4.0f;       // before that a key somebody still holds does not take it away
	constexpr float Longest = 60.0f;
}

void STDEndCard::Construct(const FArguments& InArgs)
{
	OnDone = InArgs._OnDone;
	Start = FPlatformTime::Seconds();
	const float S = FTDSettings::GetWordSizeScale();
	const FLinearColor Paper(0.86f, 0.82f, 0.74f, 1.f), Dim(0.52f, 0.50f, 0.46f, 1.f), Orange(0.89f, 0.42f, 0.13f, 1.f);
	const auto Line = [this](const FText& Text, const FSlateFontInfo& Font, const FLinearColor& Color, float From)
	{
		TSharedRef<STextBlock> Block = SNew(STextBlock).Text(Text).Font(Font).ColorAndOpacity(Color).Justification(ETextJustify::Center).WrapTextAt(860.f).LineHeightPercentage(1.12f);
		Block->SetRenderOpacity(0.f);
		Lines.Emplace(Block, From);
		return Block;
	};
	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush")).ColorAndOpacity(FLinearColor(0.004f, 0.004f, 0.005f, 1.f))
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Line(InArgs._Kicker, TDFonts::Mono(13.f * S, true, 260), Orange, 0.4f) ]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 16.f, 0.f, 26.f)[ Line(InArgs._Title, TDFonts::Title(54.f * S, 60), Paper, 0.8f) ]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Line(InArgs._Words, TDFonts::Body(23.f * S, true), Paper, 1.8f) ]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 40.f, 0.f, 0.f)[ Line(InArgs._Ask, TDFonts::Body(19.f * S), Dim, 3.0f) ]
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 0.f, 64.f)
		[
			Line(InArgs._Key, TDFonts::Mono(12.f * S, true, 200), Dim, KeyFrom)
		]
	];
}

float STDEndCard::Up(float From) const
{
	return FMath::SmoothStep(0.f, 1.f, (static_cast<float>(FPlatformTime::Seconds() - Start) - From) / 1.4f);
}

void STDEndCard::Tick(const FGeometry& Geometry, const double Now, const float DeltaTime)
{
	SCompoundWidget::Tick(Geometry, Now, DeltaTime);
	for (const TPair<TSharedPtr<SWidget>, float>& Line : Lines) { Line.Key->SetRenderOpacity(Up(Line.Value)); }
	// Somebody who went to another window during the film comes back to a card that has lost the keyboard, and no key would do anything.
	if (!bGone && !HasAnyUserFocus().IsSet()) { FSlateApplication::Get().SetAllUserFocus(AsShared(), EFocusCause::SetDirectly); }
	if (FPlatformTime::Seconds() - Start > Longest) { Go(); }
}

FReply STDEndCard::Go()
{
	if (!bGone && FPlatformTime::Seconds() - Start > KeyFrom)
	{
		bGone = true;
		OnDone.ExecuteIfBound();
	}
	return FReply::Handled();
}
