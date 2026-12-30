// THE DROP - reading screen and journal.
#include "UI/STDPaperReader.h"

#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "TDPapers"

namespace
{
	const FLinearColor ReaderBone(0.86f, 0.82f, 0.74f, 1.f);
	const FLinearColor ReaderAsh(0.58f, 0.56f, 0.52f, 1.f);
	const FLinearColor ReaderRope(0.85f, 0.42f, 0.10f, 1.f);    // the loading screen's kicker orange
}

void STDPaperReader::Construct(const FArguments& InArgs)
{
	OnClose = InArgs._OnClose;
	OnStep = InArgs._OnStep;

	// Labels are stamped, the words are written: mono caps for the file's details, a book face for what people wrote.
	const FSlateFontInfo KickerFont = TDFonts::Mono(12.f, true, 220);
	const FSlateFontInfo TitleFont = TDFonts::Body(36.f, false, true);
	const FSlateFontInfo WhereFont = TDFonts::Mono(11.f, false, 160);
	const FSlateFontInfo BodyFont = TDFonts::Body(20.f);
	const FSlateFontInfo AuthorFont = TDFonts::Body(17.f, true);
	const FSlateFontInfo SmallFont = TDFonts::Mono(11.f, false, 160);

	ChildSlot
	[
		SNew(SBorder)
		.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
		.BorderBackgroundColor(FLinearColor(0.006f, 0.006f, 0.007f, 0.9f))
		.Padding(FMargin(64.f, 48.f))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(0.55f).HAlign(HAlign_Fill).VAlign(VAlign_Fill).Padding(0.f, 0.f, 48.f, 0.f)
			[
				SNew(SScaleBox)
				.Stretch(EStretch::ScaleToFit)
				[
					SAssignNew(Page, SImage)
				]
			]
			+ SHorizontalBox::Slot().FillWidth(0.45f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SAssignNew(KickerText, STextBlock).Font(KickerFont).ColorAndOpacity(ReaderRope)
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 8.f, 0.f, 0.f)
				[
					SAssignNew(TitleText, STextBlock).Font(TitleFont).ColorAndOpacity(ReaderBone).AutoWrapText(true).LineHeightPercentage(0.95f)
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 6.f, 0.f, 0.f)
				[
					SAssignNew(WhereText, STextBlock).Font(WhereFont).ColorAndOpacity(ReaderAsh)
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 18.f, 0.f, 18.f)
				[
					SNew(SBox).HeightOverride(1.f)
					[
						SNew(SBorder)
						.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
						.BorderBackgroundColor(FLinearColor(0.85f, 0.42f, 0.10f, 0.55f))
					]
				]
				+ SVerticalBox::Slot().FillHeight(1.f)
				[
					SAssignNew(Scroll, SScrollBox)
					.ScrollBarThickness(FVector2D(3.f, 3.f))
					+ SScrollBox::Slot().Padding(0.f, 0.f, 14.f, 0.f)
					[
						SAssignNew(BodyText, STextBlock).Font(BodyFont).ColorAndOpacity(ReaderBone).AutoWrapText(true).LineHeightPercentage(1.22f)
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 14.f, 0.f, 0.f)
				[
					SAssignNew(AuthorText, STextBlock).Font(AuthorFont).ColorAndOpacity(ReaderAsh)
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 26.f, 0.f, 0.f)
				[
					SAssignNew(HintText, STextBlock).Font(SmallFont).ColorAndOpacity(ReaderAsh)
				]
			]
		]
	];
}

void STDPaperReader::Show(const FTDPaperView& View, int32 Index, int32 Count)
{
	PageBrush = View.Brush;
	Page->SetImage(PageBrush.Get());
	Page->SetVisibility(PageBrush.IsValid() ? EVisibility::Visible : EVisibility::Collapsed);
	KickerText->SetText(View.Kicker);
	TitleText->SetText(View.Title);
	WhereText->SetText(View.Where.ToUpper());
	BodyText->SetText(View.Body);
	AuthorText->SetText(FText::Format(LOCTEXT("By", "\u2014 {0}"), View.Author));
	HintText->SetText(Count > 1
		? FText::Format(LOCTEXT("HintMany", "{0} OF {1} FOUND     A / D  LEAF     W / S  SCROLL     E  PUT AWAY"),
			FText::AsNumber(Index + 1), FText::AsNumber(Count))
		: LOCTEXT("HintOne", "W / S  SCROLL     E  PUT AWAY     J  JOURNAL"));
	Scroll->ScrollToStart();
}

FReply STDPaperReader::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::E || Key == EKeys::Escape || Key == EKeys::J || Key == EKeys::Tab || Key == EKeys::Enter
		|| Key == EKeys::Gamepad_FaceButton_Right || Key == EKeys::Gamepad_Special_Left)
	{
		OnClose.ExecuteIfBound();
		return FReply::Handled();
	}
	if (Key == EKeys::A || Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left || Key == EKeys::Gamepad_LeftShoulder)
	{
		OnStep.ExecuteIfBound(-1);
		return FReply::Handled();
	}
	if (Key == EKeys::D || Key == EKeys::Right || Key == EKeys::Gamepad_DPad_Right || Key == EKeys::Gamepad_RightShoulder)
	{
		OnStep.ExecuteIfBound(1);
		return FReply::Handled();
	}
	if (Key == EKeys::W || Key == EKeys::Up || Key == EKeys::Gamepad_DPad_Up)
	{
		Scroll->SetScrollOffset(FMath::Max(0.f, Scroll->GetScrollOffset() - 80.f));
		return FReply::Handled();
	}
	if (Key == EKeys::S || Key == EKeys::Down || Key == EKeys::Gamepad_DPad_Down)
	{
		Scroll->SetScrollOffset(Scroll->GetScrollOffset() + 80.f);
		return FReply::Handled();
	}
	return FReply::Handled();   // nothing reaches the game while reading
}

FReply STDPaperReader::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	return FReply::Handled();
}

#undef LOCTEXT_NAMESPACE
