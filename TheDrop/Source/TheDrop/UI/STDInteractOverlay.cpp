// THE DROP - interact prompt and pickup line.
#include "UI/STDInteractOverlay.h"

#include "Brushes/SlateRoundedBoxBrush.h"
#include "Settings/TDSettings.h"
#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	const FLinearColor PromptBone(0.86f, 0.82f, 0.74f, 1.f);       // the warm off-white of the loading screen
	const FLinearColor PromptAsh(0.60f, 0.58f, 0.54f, 1.f);
	const FLinearColor PromptShadow(0.f, 0.f, 0.f, 0.85f);
}

STDInteractOverlay::~STDInteractOverlay()
{
	if (SettingsHandle.IsValid())
	{
		FTDSettings::OnChanged().Remove(SettingsHandle);
		SettingsHandle.Reset();
	}
}

void STDInteractOverlay::Construct(const FArguments& InArgs)
{
	// The key is a stamped tag, the verb a label, the thing's name in a hand that could have written it.
	const FSlateFontInfo KeyFont = TDFonts::Mono(13.f, true, 0);
	const FSlateFontInfo VerbFont = TDFonts::Mono(13.f, true, 220);
	const FSlateFontInfo NameFont = TDFonts::Body(19.f, true);
	const FSlateFontInfo ToastFont = TDFonts::Mono(13.f, false, 120);
	// an outlined key cap rather than a filled chip
	static const FSlateRoundedBoxBrush KeyCap(FLinearColor::Transparent, 3.f, FLinearColor(0.86f, 0.82f, 0.74f, 0.85f), 1.5f);

	ChildSlot
	[
		SNew(SVerticalBox)
		.Visibility(EVisibility::HitTestInvisible)
		+ SVerticalBox::Slot().FillHeight(0.59f)
		[
			SNullWidget::NullWidget
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
		[
			SAssignNew(PromptBox, SBorder)
			.Visibility(EVisibility::Collapsed)
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.38f))
			.Padding(FMargin(10.f, 5.f, 16.f, 6.f))
			[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.f, 0.f, 10.f, 0.f)
				[
					SAssignNew(KeyCapBox, SBorder)
					.BorderImage(&KeyCap)
					.Padding(FMargin(7.f, 2.f, 7.f, 1.f))
					[
						SAssignNew(KeyText, STextBlock)
						.Font(KeyFont)
						.ColorAndOpacity(PromptBone)
					]
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.f, 0.f, 9.f, 0.f)
				[
					SAssignNew(VerbText, STextBlock)
					.Font(VerbFont)
					.ColorAndOpacity(PromptBone)
					.ShadowOffset(FVector2D(1.f, 1.f))
					.ShadowColorAndOpacity(PromptShadow)
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
				[
					SAssignNew(NameText, STextBlock)
					.Font(NameFont)
					.ColorAndOpacity(PromptAsh)
					.ShadowOffset(FVector2D(1.f, 1.f))
					.ShadowColorAndOpacity(PromptShadow)
				]
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 5.f, 0.f, 0.f)
			[
				SAssignNew(HoldTrack, SBorder)
				.Visibility(EVisibility::Collapsed)
				.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
				.BorderBackgroundColor(FLinearColor(1.f, 1.f, 1.f, 0.14f))
				.Padding(0.f)
				[
					SNew(SBox)
					.HeightOverride(2.5f)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot()
						.FillWidth(TAttribute<float>::CreateLambda([this]() { return FMath::Clamp(HoldProgress, 0.001f, 1.f); }))
						[
							SNew(SBorder)
							.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
							.BorderBackgroundColor(PromptBone)
						]
						+ SHorizontalBox::Slot()
						.FillWidth(TAttribute<float>::CreateLambda([this]() { return FMath::Clamp(1.f - HoldProgress, 0.001f, 1.f); }))
						[
							SNullWidget::NullWidget
						]
					]
				]
			]
			]
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 12.f, 0.f, 0.f)
		[
			SAssignNew(ToastBox, SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.38f))
			.Padding(FMargin(14.f, 5.f, 14.f, 6.f))
			.RenderOpacity(0.f)
			[
				SAssignNew(ToastText, STextBlock)
				.Font(ToastFont)
				.ColorAndOpacity(PromptBone)
				.ShadowOffset(FVector2D(1.f, 1.f))
				.ShadowColorAndOpacity(PromptShadow)
			]
		]
		+ SVerticalBox::Slot().FillHeight(0.41f)
		[
			SNullWidget::NullWidget
		]
	];
	ApplyFonts();
	SettingsHandle = FTDSettings::OnChanged().AddSP(this, &STDInteractOverlay::ApplyFonts);
}

void STDInteractOverlay::ApplyFonts()
{
	const float S = FTDSettings::GetWordSizeScale();
	if (KeyText.IsValid()) { KeyText->SetFont(TDFonts::Mono(FMath::RoundToFloat(13.f * S), true, 0)); }
	if (VerbText.IsValid()) { VerbText->SetFont(TDFonts::Mono(FMath::RoundToFloat(13.f * S), true, 220)); }
	if (NameText.IsValid()) { NameText->SetFont(TDFonts::Body(FMath::RoundToFloat(19.f * S), true)); }
	if (ToastText.IsValid()) { ToastText->SetFont(TDFonts::Mono(FMath::RoundToFloat(13.f * S), false, 120)); }
}

void STDInteractOverlay::SetPrompt(const FText& Key, const FText& Verb, const FText& Name)
{
	const bool bHasVerb = !Verb.IsEmpty() && !Key.IsEmpty();
	KeyCapBox->SetVisibility(bHasVerb ? EVisibility::HitTestInvisible : EVisibility::Collapsed);
	VerbText->SetVisibility(bHasVerb ? EVisibility::HitTestInvisible : EVisibility::Collapsed);
	KeyText->SetText(Key);
	VerbText->SetText(Verb.ToUpper());
	NameText->SetText(Name);
	PromptBox->SetVisibility(EVisibility::HitTestInvisible);
}

void STDInteractOverlay::ClearPrompt()
{
	SetHoldProgress(0.f);
	PromptBox->SetVisibility(EVisibility::Collapsed);
}

void STDInteractOverlay::SetHoldProgress(float Progress01)
{
	HoldProgress = FMath::Clamp(Progress01, 0.f, 1.f);
	if (HoldTrack.IsValid())
	{
		HoldTrack->SetVisibility(HoldProgress > 0.f ? EVisibility::HitTestInvisible : EVisibility::Collapsed);
	}
}

void STDInteractOverlay::SetToast(const FText& Text)
{
	ToastText->SetText(Text);
}

void STDInteractOverlay::SetToastOpacity(float Opacity)
{
	ToastBox->SetRenderOpacity(Opacity);
}
