// THE DROP - the backpack screen. See STDBackpack.h.
#include "UI/STDBackpack.h"

#include "Brushes/SlateRoundedBoxBrush.h"
#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "TDBackpack"

namespace
{
	const FLinearColor BackpackBone(0.86f, 0.82f, 0.74f, 1.f);     // the warm off-white of the loading screen
	const FLinearColor BackpackAsh(0.60f, 0.58f, 0.54f, 1.f);
	const FLinearColor BackpackDim(0.40f, 0.38f, 0.35f, 1.f);
	const FLinearColor BackpackShort(0.80f, 0.42f, 0.32f, 1.f);    // not enough of something
	constexpr float BackpackWidth = 500.f;

	TSharedRef<SWidget> BackpackLabel(const FText& Text)
	{
		return SNew(STextBlock).Text(Text).Font(TDFonts::Mono(12.f, true, 260)).ColorAndOpacity(BackpackAsh);
	}
}

void STDBackpack::Construct(const FArguments& InArgs)
{
	OnKey = InArgs._OnKey;
	static const FSlateRoundedBoxBrush BackpackTrack(FLinearColor(1.f, 1.f, 1.f, 0.12f), 1.f);
	static const FSlateRoundedBoxBrush BackpackFill(BackpackBone, 1.f);

	ChildSlot
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.f)
		[
			SNullWidget::NullWidget
		]
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.74f))
			.Padding(FMargin(38.f, 44.f, 44.f, 36.f))
			[
				SNew(SBox)
				.WidthOverride(BackpackWidth)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()
					[
						SNew(STextBlock).Text(LOCTEXT("Title", "BACKPACK")).Font(TDFonts::Title(46.f)).ColorAndOpacity(BackpackBone)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 22.f)
					[
						SNew(STextBlock).Text(LOCTEXT("Sub", "ON YOUR KNEES  ·  THE WORLD KEEPS MOVING"))
						.Font(TDFonts::Mono(11.f, false, 200)).ColorAndOpacity(BackpackDim)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 6.f) [ BackpackLabel(LOCTEXT("Carrying", "CARRYING")) ]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 20.f) [ SAssignNew(ResourceBox, SVerticalBox) ]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 6.f) [ BackpackLabel(LOCTEXT("Make", "MAKE")) ]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 18.f) [ SAssignNew(RecipeBox, SVerticalBox) ]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 6.f) [ BackpackLabel(LOCTEXT("Body", "BODY")) ]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 4.f)
					[
						SAssignNew(BodyText, STextBlock).Font(TDFonts::Body(18.f)).ColorAndOpacity(BackpackBone).AutoWrapText(true)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 18.f)
					[
						SAssignNew(TreatText, STextBlock).Font(TDFonts::Mono(13.f, true, 120)).ColorAndOpacity(BackpackBone).AutoWrapText(true)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 4.f)
					[
						SAssignNew(LampText, STextBlock).Font(TDFonts::Mono(13.f, true, 120)).ColorAndOpacity(BackpackBone).AutoWrapText(true)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 20.f)
					[
						SAssignNew(SwapText, STextBlock).Font(TDFonts::Mono(13.f, true, 120)).ColorAndOpacity(BackpackBone).AutoWrapText(true)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 10.f)
					[
						SAssignNew(WorkRow, SVerticalBox)
						.Visibility(EVisibility::Collapsed)
						+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 6.f)
						[
							SAssignNew(WorkText, STextBlock).Font(TDFonts::Mono(12.f, true, 160)).ColorAndOpacity(BackpackBone)
						]
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(SBox).HeightOverride(4.f).WidthOverride(BackpackWidth)
							[
								SNew(SOverlay)
								+ SOverlay::Slot() [ SNew(SBorder).BorderImage(&BackpackTrack) ]
								+ SOverlay::Slot().HAlign(HAlign_Left)
								[
									SAssignNew(WorkFill, SBox).WidthOverride(0.f) [ SNew(SBorder).BorderImage(&BackpackFill) ]
								]
							]
						]
					]
					+ SVerticalBox::Slot().AutoHeight()
					[
						SAssignNew(NoteText, STextBlock).Font(TDFonts::Body(16.f, true)).ColorAndOpacity(BackpackAsh).AutoWrapText(true)
					]
					+ SVerticalBox::Slot().FillHeight(1.f) [ SNew(SSpacer) ]
					+ SVerticalBox::Slot().AutoHeight()
					[
						SNew(STextBlock).Text(LOCTEXT("Hint", "[1-4] MAKE     [H] TREAT     [C] CELL     [TAB] CLOSE"))
						.Font(TDFonts::Mono(11.f, true, 180)).ColorAndOpacity(BackpackAsh)
					]
				]
			]
		]
	];
}

void STDBackpack::Show(const FTDBackpackView& View, int32 Selected)
{
	// carried resources in two columns
	ResourceBox->ClearChildren();
	for (int32 I = 0; I < View.Resources.Num(); I += 2)
	{
		TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
		for (int32 J = I; J < FMath::Min(I + 2, View.Resources.Num()); ++J)
		{
			Row->AddSlot().FillWidth(1.f)
			[
				SNew(STextBlock).Text(View.Resources[J]).Font(TDFonts::Mono(13.f, false, 140)).ColorAndOpacity(BackpackBone)
			];
		}
		ResourceBox->AddSlot().AutoHeight().Padding(0.f, 1.f) [ Row ];
	}

	RecipeBox->ClearChildren();
	for (int32 I = 0; I < View.Recipes.Num(); ++I)
	{
		const FTDBackpackRecipe& R = View.Recipes[I];
		const FLinearColor NameColour = R.bCanMake ? BackpackBone : BackpackAsh;
		RecipeBox->AddSlot().AutoHeight().Padding(0.f, 0.f, 0.f, 4.f)
		[
			SNew(SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(I == Selected ? FLinearColor(BackpackBone.R, BackpackBone.G, BackpackBone.B, 0.09f) : FLinearColor::Transparent)
			.Padding(FMargin(10.f, 6.f, 10.f, 7.f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.f, 0.f, 12.f, 0.f)
					[
						SNew(STextBlock).Text(FText::AsNumber(I + 1)).Font(TDFonts::Mono(13.f, true, 0)).ColorAndOpacity(BackpackAsh)
					]
					+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
					[
						SNew(STextBlock).Text(R.Name).Font(TDFonts::Body(21.f, false, true)).ColorAndOpacity(NameColour)
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						SNew(STextBlock).Text(R.Count).Font(TDFonts::Mono(13.f, true, 120)).ColorAndOpacity(NameColour)
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(25.f, 1.f, 0.f, 0.f)
				[
					SNew(STextBlock).Text(R.Needs).Font(TDFonts::Mono(11.f, true, 140)).ColorAndOpacity(R.bCanMake ? BackpackAsh : BackpackShort)
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(25.f, 2.f, 0.f, 0.f)
				[
					SNew(STextBlock).Text(R.Use).Font(TDFonts::Body(15.f, true)).ColorAndOpacity(BackpackDim).AutoWrapText(true)
				]
			]
		];
	}

	BodyText->SetText(View.Body);
	TreatText->SetText(View.Treat);
	TreatText->SetColorAndOpacity(View.bCanTreat ? BackpackBone : BackpackAsh);
	LampText->SetText(View.Lamp);
	LampText->SetVisibility(View.Lamp.IsEmpty() ? EVisibility::Collapsed : EVisibility::SelfHitTestInvisible);
	SwapText->SetText(View.Swap);
	SwapText->SetVisibility(View.Swap.IsEmpty() ? EVisibility::Collapsed : EVisibility::SelfHitTestInvisible);
	SwapText->SetColorAndOpacity(View.bCanSwap ? BackpackBone : BackpackAsh);
	NoteText->SetText(View.Note);
}

void STDBackpack::SetWork(const FText& WorkLabel, float Progress)
{
	const bool bShow = Progress >= 0.f && !WorkLabel.IsEmpty();
	WorkRow->SetVisibility(bShow ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed);
	if (bShow)
	{
		WorkText->SetText(WorkLabel);
		WorkFill->SetWidthOverride(FOptionalSize(BackpackWidth * FMath::Clamp(Progress, 0.f, 1.f)));
	}
}

FReply STDBackpack::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	OnKey.ExecuteIfBound(InKeyEvent.GetKey());
	return FReply::Handled();   // hands are in the bag: nothing reaches the game while it's open
}

#undef LOCTEXT_NAMESPACE
