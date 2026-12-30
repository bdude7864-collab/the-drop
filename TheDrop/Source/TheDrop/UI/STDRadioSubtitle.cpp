#include "UI/STDRadioSubtitle.h"

#include "Settings/TDSettings.h"
#include "UI/TDFonts.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"
#include "Styling/CoreStyle.h"

STDRadioSubtitle::~STDRadioSubtitle()
{
	if (SettingsHandle.IsValid())
	{
		FTDSettings::OnChanged().Remove(SettingsHandle);
		SettingsHandle.Reset();
	}
}

void STDRadioSubtitle::Construct(const FArguments& InArgs)
{
	ChildSlot
	.VAlign(VAlign_Bottom)
	.HAlign(HAlign_Center)
	.Padding(0.f, 0.f, 0.f, 72.f)
	[
		SNew(SBox)
		.MaxDesiredWidth(980.f)
		[
			SNew(SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.62f))
			.Padding(FMargin(22.f, 12.f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 4.f)
				[
					SAssignNew(Who, STextBlock)
					.Font(TDFonts::Mono(11.f))
					.ColorAndOpacity(FLinearColor(1.f, 0.62f, 0.18f))   // the radio's amber
				]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SAssignNew(Words, STextBlock)
					.Font(TDFonts::Body(19.f))
					.ColorAndOpacity(FLinearColor(0.93f, 0.92f, 0.88f))
					.WrapTextAt(930.f)      // of its own: left to the box it sits in, a line came out as a narrow column
				]
			]
		]
	];
	ApplyFonts();
	SettingsHandle = FTDSettings::OnChanged().AddSP(this, &STDRadioSubtitle::ApplyFonts);
	SetVisibility(EVisibility::Collapsed);
}

void STDRadioSubtitle::ApplyFonts()
{
	const float S = FTDSettings::GetWordSizeScale();
	if (Who.IsValid())
	{
		Who->SetFont(TDFonts::Mono(FMath::RoundToFloat(11.f * S)));
	}
	if (Words.IsValid())
	{
		Words->SetFont(TDFonts::Body(FMath::RoundToFloat(19.f * S)));
	}
}

void STDRadioSubtitle::Show(const FText& Speaker, const FText& Line, bool bAloud)
{
	ApplyFonts();
	Who->SetText(FText::FromString(Speaker.ToString().ToUpper() + (bAloud ? TEXT("") : TEXT("  \u00B7  RADIO"))));
	Words->SetText(Line);
	SetVisibility(EVisibility::HitTestInvisible);
}

void STDRadioSubtitle::Hide()
{
	SetVisibility(EVisibility::Collapsed);
}
