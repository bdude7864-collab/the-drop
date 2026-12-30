#include "Scene/STDCutText.h"

#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "TDCut"

namespace
{
const FLinearColor CutPaper(0.93f, 0.92f, 0.88f);
constexpr float CutBarWide = 120.f;
}

void STDCutText::Construct(const FArguments& InArgs)
{
	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(84.f, 0.f, 0.f, 78.f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SAssignNew(Place, STextBlock).Font(TDFonts::Title(30.f, 60)).ColorAndOpacity(CutPaper).ShadowOffset(FVector2D(1.f, 1.f)).ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.6f))
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(2.f, 6.f, 0.f, 0.f)
			[
				SAssignNew(Time, STextBlock).Font(TDFonts::Mono(13.f)).ColorAndOpacity(CutPaper).ShadowOffset(FVector2D(1.f, 1.f)).ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.6f))
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 84.f, 78.f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Right)
			[
				SAssignNew(Skip, STextBlock).Font(TDFonts::Mono(10.f)).ColorAndOpacity(CutPaper).Text(LOCTEXT("Skip", "HOLD TO SKIP"))
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Right).Padding(0.f, 6.f, 0.f, 0.f)
			[
				SAssignNew(Bar, SBox).HeightOverride(2.f).WidthOverride(0.f)
				[
					SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush")).ColorAndOpacity(CutPaper)
				]
			]
		]
	];
	Place->SetRenderOpacity(0.f);
	Time->SetRenderOpacity(0.f);
	Skip->SetRenderOpacity(0.f);
	SetVisibility(EVisibility::HitTestInvisible);
}

void STDCutText::Say(const FText& Text, float Seconds)
{
	FString First = Text.ToString();
	FString Second;
	Text.ToString().Split(TEXT("\n"), &First, &Second);
	Place->SetText(FText::FromString(First));
	Time->SetText(FText::FromString(Second));
	Age = 0.f;
	Lasts = FMath::Max(Seconds, 1.f);
}

void STDCutText::SetSkip(bool bShown, float Share)
{
	Skip->SetRenderOpacity(bShown ? 0.8f : 0.f);
	Bar->SetWidthOverride(bShown ? CutBarWide * Share : 0.f);
}

void STDCutText::Tick(const FGeometry& Geometry, const double Now, const float DeltaSeconds)
{
	SCompoundWidget::Tick(Geometry, Now, DeltaSeconds);
	if (Lasts <= 0.f)
	{
		return;
	}
	Age += DeltaSeconds;
	const auto Alpha = [this](float Late)
	{
		return FMath::SmoothStep(0.f, 0.9f, Age - Late) * (1.f - FMath::SmoothStep(Lasts - 1.1f, Lasts, Age));
	};
	Place->SetRenderOpacity(Alpha(0.f));
	Time->SetRenderOpacity(Alpha(0.7f));
	if (Age >= Lasts)
	{
		Lasts = 0.f;
	}
}

#undef LOCTEXT_NAMESPACE
