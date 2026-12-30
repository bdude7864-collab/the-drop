// THE DROP - the workbench screen. See STDWorkbench.h.
#include "UI/STDWorkbench.h"

#include "Brushes/SlateRoundedBoxBrush.h"
#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "TDWorkbench"

namespace
{
	const FLinearColor BenchBone(0.86f, 0.82f, 0.74f, 1.f);
	const FLinearColor BenchAsh(0.60f, 0.58f, 0.54f, 1.f);
	const FLinearColor BenchDim(0.40f, 0.38f, 0.35f, 1.f);
	const FLinearColor BenchShort(0.80f, 0.42f, 0.32f, 1.f);
	constexpr float BenchWidth = 500.f;
}

void STDWorkbench::Construct(const FArguments& InArgs)
{
	OnKey = InArgs._OnKey;
	static const FSlateRoundedBoxBrush BenchTrack(FLinearColor(1.f, 1.f, 1.f, 0.12f), 1.f);
	static const FSlateRoundedBoxBrush BenchFill(BenchBone, 1.f);

	ChildSlot
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.f) [ SNullWidget::NullWidget ]
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.74f))
			.Padding(FMargin(38.f, 44.f, 44.f, 36.f))
			[
				SNew(SBox)
				.WidthOverride(BenchWidth)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()
					[
						SNew(STextBlock).Text(LOCTEXT("Title", "WORKBENCH")).Font(TDFonts::Title(46.f)).ColorAndOpacity(BenchBone)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 18.f)
					[
						SAssignNew(PartsText, STextBlock).Font(TDFonts::Mono(13.f, true, 160)).ColorAndOpacity(BenchBone)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 14.f) [ SAssignNew(RowBox, SVerticalBox) ]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 10.f)
					[
						SAssignNew(WorkRow, SVerticalBox)
						.Visibility(EVisibility::Collapsed)
						+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 6.f)
						[
							SAssignNew(WorkText, STextBlock).Font(TDFonts::Mono(12.f, true, 160)).ColorAndOpacity(BenchBone)
						]
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(SBox).HeightOverride(4.f).WidthOverride(BenchWidth)
							[
								SNew(SOverlay)
								+ SOverlay::Slot() [ SNew(SBorder).BorderImage(&BenchTrack) ]
								+ SOverlay::Slot().HAlign(HAlign_Left)
								[
									SAssignNew(WorkFill, SBox).WidthOverride(0.f) [ SNew(SBorder).BorderImage(&BenchFill) ]
								]
							]
						]
					]
					+ SVerticalBox::Slot().AutoHeight()
					[
						SAssignNew(NoteText, STextBlock).Font(TDFonts::Body(16.f, true)).ColorAndOpacity(BenchAsh).AutoWrapText(true)
					]
					+ SVerticalBox::Slot().FillHeight(1.f) [ SNew(SSpacer) ]
					+ SVerticalBox::Slot().AutoHeight()
					[
						SNew(STextBlock).Text(LOCTEXT("Hint", "[1-8] WORK ON IT     [TAB] STEP AWAY"))
						.Font(TDFonts::Mono(11.f, true, 180)).ColorAndOpacity(BenchAsh)
					]
				]
			]
		]
	];
}

void STDWorkbench::Show(const FTDBenchView& View, int32 Selected)
{
	PartsText->SetText(View.Parts);
	RowBox->ClearChildren();
	for (int32 I = 0; I < View.Rows.Num(); ++I)
	{
		const FTDBenchRow& R = View.Rows[I];
		if (!R.Group.IsEmpty())
		{
			RowBox->AddSlot().AutoHeight().Padding(0.f, I == 0 ? 0.f : 10.f, 0.f, 4.f)
			[
				SNew(STextBlock).Text(R.Group).Font(TDFonts::Mono(12.f, true, 260)).ColorAndOpacity(BenchAsh)
			];
		}
		const FLinearColor NameColour = R.bDone ? BenchDim : R.bCanDo ? BenchBone : BenchAsh;
		RowBox->AddSlot().AutoHeight().Padding(0.f, 0.f, 0.f, 3.f)
		[
			SNew(SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(I == Selected ? FLinearColor(BenchBone.R, BenchBone.G, BenchBone.B, 0.09f) : FLinearColor::Transparent)
			.Padding(FMargin(10.f, 5.f, 10.f, 6.f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.f, 0.f, 12.f, 0.f)
					[
						SNew(STextBlock).Text(FText::AsNumber(I + 1)).Font(TDFonts::Mono(13.f, true, 0)).ColorAndOpacity(BenchAsh)
					]
					+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
					[
						SNew(STextBlock).Text(R.Name).Font(TDFonts::Body(19.f, false, true)).ColorAndOpacity(NameColour)
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						SNew(STextBlock).Text(R.bDone || !R.bCanDo ? R.Status : R.Cost).Font(TDFonts::Mono(11.f, true, 120))
						.ColorAndOpacity(R.bDone ? BenchDim : R.bCanDo ? BenchBone : BenchShort)
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(25.f, 1.f, 0.f, 0.f)
				[
					SNew(STextBlock).Text(R.Effect).Font(TDFonts::Body(15.f, true)).ColorAndOpacity(BenchDim).AutoWrapText(true)
				]
			]
		];
	}
	NoteText->SetText(View.Note);
}

void STDWorkbench::SetWork(const FText& WorkLabel, float Progress)
{
	const bool bShow = Progress >= 0.f && !WorkLabel.IsEmpty();
	WorkRow->SetVisibility(bShow ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed);
	if (bShow)
	{
		WorkText->SetText(WorkLabel);
		WorkFill->SetWidthOverride(FOptionalSize(BenchWidth * FMath::Clamp(Progress, 0.f, 1.f)));
	}
}

FReply STDWorkbench::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	OnKey.ExecuteIfBound(InKeyEvent.GetKey());
	return FReply::Handled();
}

#undef LOCTEXT_NAMESPACE
