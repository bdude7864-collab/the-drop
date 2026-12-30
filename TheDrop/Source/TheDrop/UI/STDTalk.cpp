#include "UI/STDTalk.h"

#include "Settings/TDSettings.h"
#include "UI/TDFonts.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"
#include "Styling/CoreStyle.h"

STDTalk::~STDTalk()
{
	if (SettingsHandle.IsValid())
	{
		FTDSettings::OnChanged().Remove(SettingsHandle);
		SettingsHandle.Reset();
	}
}

void STDTalk::Construct(const FArguments& InArgs)
{
	ChildSlot
	.VAlign(VAlign_Bottom)
	.HAlign(HAlign_Center)
	.Padding(0.f, 0.f, 0.f, 150.f)   // above the radio's words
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
					.ColorAndOpacity(FLinearColor(0.72f, 0.74f, 0.70f))   // a voice in the room, not the radio's amber
				]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SAssignNew(Words, STextBlock)
					.Font(TDFonts::Body(19.f))
					.ColorAndOpacity(FLinearColor(0.93f, 0.92f, 0.88f))
					.WrapTextAt(930.f)
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 8.f, 0.f, 0.f)
				[
					SAssignNew(Picks, SVerticalBox)
				]
			]
		]
	];
	ApplyFonts();
	SettingsHandle = FTDSettings::OnChanged().AddSP(this, &STDTalk::ApplyFonts);
	SetVisibility(EVisibility::Collapsed);
}

void STDTalk::ApplyFonts()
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
	const FSlateFontInfo PickFont = TDFonts::Mono(FMath::RoundToFloat(13.f * S));
	for (const TWeakPtr<STextBlock>& Weak : PickTexts)
	{
		if (TSharedPtr<STextBlock> Block = Weak.Pin())
		{
			Block->SetFont(PickFont);
		}
	}
}

void STDTalk::ShowLine(const FText& Speaker, const FText& Line, const TArray<FText>& Choices)
{
	const float S = FTDSettings::GetWordSizeScale();
	const FSlateFontInfo PickFont = TDFonts::Mono(FMath::RoundToFloat(13.f * S));
	Who->SetFont(TDFonts::Mono(FMath::RoundToFloat(11.f * S)));
	Words->SetFont(TDFonts::Body(FMath::RoundToFloat(19.f * S)));
	Who->SetText(FText::FromString(Speaker.ToString().ToUpper()));
	Who->SetVisibility(EVisibility::HitTestInvisible);
	Words->SetText(Line);
	Words->SetVisibility(EVisibility::HitTestInvisible);
	Picks->ClearChildren();
	PickTexts.Reset();
	for (int32 I = 0; I < Choices.Num(); ++I)
	{
		TSharedPtr<STextBlock> Entry;
		Picks->AddSlot().AutoHeight().Padding(0.f, 2.f)
		[
			SAssignNew(Entry, STextBlock)
			.Font(PickFont)
			.ColorAndOpacity(FLinearColor(1.f, 0.62f, 0.18f))
			.WrapTextAt(930.f)
			.Text(FText::FromString(FString::Printf(TEXT("%d   %s"), I + 1, *Choices[I].ToString())))
		];
		PickTexts.Add(Entry);
	}
	SetVisibility(EVisibility::HitTestInvisible);
}

void STDTalk::ShowPrompt(const FText& Prompt)
{
	const float S = FTDSettings::GetWordSizeScale();
	Who->SetVisibility(EVisibility::Collapsed);
	Words->SetVisibility(EVisibility::Collapsed);
	Picks->ClearChildren();
	PickTexts.Reset();
	TSharedPtr<STextBlock> Entry;
	Picks->AddSlot().AutoHeight()
	[
		SAssignNew(Entry, STextBlock)
		.Font(TDFonts::Mono(FMath::RoundToFloat(13.f * S)))
		.ColorAndOpacity(FLinearColor(0.93f, 0.92f, 0.88f))
		.Text(Prompt)
	];
	PickTexts.Add(Entry);
	SetVisibility(EVisibility::HitTestInvisible);
}

void STDTalk::Hide()
{
	SetVisibility(EVisibility::Collapsed);
}
