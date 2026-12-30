// THE DROP - the map table of the Rim Base. See STDPlanTable.h.
#include "UI/STDPlanTable.h"

#include "Engine/Texture2D.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCanvas.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "TDPlanTable"

namespace Plan = TD::Mission::Plan;

namespace TDPlanSheet
{
	// The picture, and where the sheet lies in it. The rest are LAYOUT and the measures in tools/make_plan_sheet.py: they have to stay the same.
	constexpr double Wide = 2560.0, High = 1080.0;
	constexpr double SheetX = 573.0, SheetY = 40.0;
	constexpr double ColumnA = 56.0, WidthA = 448.0, ColumnB = 556.0, WidthB = 356.0, WidthC = 396.0;
	constexpr double Hour = 14.8, Above = 268.0, Below = 324.0, Tall = 86.0, MostMm = 5.0;
	constexpr double BracketY = 474.0, FirstThing = 190.0, StepThing = 38.0, Scale = 854.0, StepScale = 36.0, PerKg = 13.5;
	constexpr double PitchX = 1146.0, PitchW = 212.0;
	constexpr double PitchY[] = {250.0, 452.0, 640.0};

	const FLinearColor Lead(0.022f, 0.021f, 0.022f, 0.90f);
	const FLinearColor Red(0.31f, 0.018f, 0.010f, 0.90f);
	const FLinearColor Blue(0.018f, 0.055f, 0.105f, 0.80f);
	const FLinearColor Marker(0.86f, 0.50f, 0.028f, 0.30f);

	FString Str(const std::string& S) { return FString(UTF8_TO_TCHAR(S.c_str())); }

	// A pencil going round something twice, never the same way.
	class SLoop : public SLeafWidget
	{
	public:
		SLATE_BEGIN_ARGS(SLoop) : _Seed(1) {}
			SLATE_ARGUMENT(int32, Seed)
		SLATE_END_ARGS()

		void Construct(const FArguments& InArgs) { Seed = InArgs._Seed; }
		virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(10.0, 10.0); }
		virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geometry, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
		{
			const FVector2f Size(Geometry.GetLocalSize());
			FRandomStream R(Seed);
			for (int32 Round = 0; Round < 2; ++Round)
			{
				TArray<FVector2f> P;
				const float Start = R.FRandRange(-2.6f, -2.2f), Off = Round * R.FRandRange(1.5f, 3.f);
				float Drift = 0.f;
				for (int32 I = 0; I <= 48; ++I)
				{
					const float A = Start + (2.f * PI + 0.35f) * I / 48.f;
					Drift = FMath::Clamp(Drift + R.FRandRange(-0.35f, 0.35f), -1.6f, 1.6f);
					// flatter than an ellipse: it goes round a bracket
					const float C = FMath::Cos(A), S = FMath::Sin(A);
					P.Add(FVector2f((0.5f + 0.48f * FMath::Sign(C) * FMath::Pow(FMath::Abs(C), 0.55f)) * Size.X + Drift + Off,
						(0.5f + 0.44f * FMath::Sign(S) * FMath::Pow(FMath::Abs(S), 0.75f)) * Size.Y + Drift * 0.6f - Off * 0.5f));
				}
				FSlateDrawElement::MakeLines(Out, Layer, Geometry.ToPaintGeometry(), MoveTemp(P), ESlateDrawEffect::None, FLinearColor(Lead.R, Lead.G, Lead.B, Round == 0 ? 0.85f : 0.45f), true, Round == 0 ? 2.1f : 1.4f);
			}
			return Layer;
		}

	private:
		int32 Seed = 1;
	};
}

void STDPlanTable::Construct(const FArguments& InArgs)
{
	OnKey = InArgs._OnKey;
	Photo.ImageSize = FVector2f(static_cast<float>(TDPlanSheet::Wide), static_cast<float>(TDPlanSheet::High));
	Photo.DrawAs = ESlateBrushDrawType::Image;
	if (InArgs._Picture != nullptr) { Photo.SetResourceObject(InArgs._Picture); }
	else { Photo.TintColor = FLinearColor(0.60f, 0.56f, 0.45f); }

	ChildSlot
	[
		SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush")).BorderBackgroundColor(FLinearColor::Black).Padding(0.f)
		[
			// as high as the screen; what is wider than it falls off at the sides
			SNew(SScaleBox).Stretch(EStretch::ScaleToFitY).StretchDirection(EStretchDirection::Both).HAlign(HAlign_Center).VAlign(VAlign_Center)
			[
				SNew(SBox).WidthOverride(static_cast<float>(TDPlanSheet::Wide)).HeightOverride(static_cast<float>(TDPlanSheet::High))
				[
					SNew(SOverlay)
					+ SOverlay::Slot() [ SNew(SImage).Image(&Photo) ]
					+ SOverlay::Slot().Padding(FMargin(static_cast<float>(TDPlanSheet::SheetX), static_cast<float>(TDPlanSheet::SheetY), 0.f, 0.f)) [ SAssignNew(Page, SCanvas) ]
					+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top)
					.Padding(FMargin(static_cast<float>(TDPlanSheet::SheetX + TDPlanSheet::ColumnB - 14.0), static_cast<float>(TDPlanSheet::SheetY + 716.0), 0.f, 0.f))
					[
						SAssignNew(Speech, SBorder)
						.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
						.BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.80f))
						.Padding(FMargin(20.f, 13.f, 20.f, 15.f))
						.Visibility(EVisibility::Collapsed)
						[
							SNew(SBox).WidthOverride(344.f)
							[
								SNew(SVerticalBox)
								+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 4.f)
								[
									SAssignNew(SpeechWho, STextBlock).Font(TDFonts::Mono(11.f)).ColorAndOpacity(FLinearColor(1.f, 0.62f, 0.18f))
								]
								+ SVerticalBox::Slot().AutoHeight()
								[
									SAssignNew(SpeechLine, STextBlock).Font(TDFonts::Body(18.f)).ColorAndOpacity(FLinearColor(0.93f, 0.92f, 0.88f)).AutoWrapText(true)
								]
							]
						]
					]
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 0.f, 11.f)
					[
						SAssignNew(Keys, STextBlock).Font(TDFonts::Mono(10.f, true, 150)).ColorAndOpacity(FLinearColor(0.86f, 0.82f, 0.74f, 0.92f))
						.ShadowOffset(FVector2D(1.0, 1.0)).ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.8f))
					]
				]
			]
		]
	];
}

void STDPlanTable::Mark(double X, double Y, double W, double H, const FLinearColor& Colour)
{
	Page->AddSlot().Position(FVector2D(X, Y)).Size(FVector2D(W, H))
	[
		SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush")).BorderBackgroundColor(Colour)
	];
}

// Block capitals in pencil: the text's base line lies on the printed line, as in the picture's script. What is too long is written smaller.
void STDPlanTable::Write(const FString& Text, double X, double BaseLine, float Px, bool bRight, double Most, const FLinearColor* Colour, float Turn, bool bOther)
{
	const TSharedRef<FSlateFontMeasure> Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	const FString Said = bOther ? Text : Text.ToUpper();
	const auto Hand = [bOther](float P) { return bOther ? TDFonts::Quill(P * 0.75f) : TDFonts::Pencil(P * 0.75f); };
	FSlateFontInfo Font = Hand(Px);
	double Long = Measure->Measure(Said, Font).X;
	if (Most > 0.0 && Long > Most)
	{
		Px *= static_cast<float>(Most / Long);
		Font = Hand(Px);
		Long = Measure->Measure(Said, Font).X;
	}
	const double Up = Measure->GetMaxCharacterHeight(Font) + Measure->GetBaseline(Font);
	Page->AddSlot().Position(FVector2D(bRight ? X - Long : X, BaseLine - Up)).Size(FVector2D(Long + 8.0, Px * 1.6))
	[
		SNew(STextBlock).Text(FText::FromString(Said)).Font(Font).ColorAndOpacity(Colour != nullptr ? *Colour : TDPlanSheet::Lead)
		.RenderTransform(Turn != 0.f ? TOptional<FSlateRenderTransform>(FSlateRenderTransform(FQuat2D(FMath::DegreesToRadians(Turn)))) : TOptional<FSlateRenderTransform>())
	];
}

void STDPlanTable::Show(const Plan::Desk& Desk, bool bPad)
{
	using namespace TDPlanSheet;
	using K = Plan::Row::Kind;
	const Plan::Tables& T = Desk.T;
	const Plan::Choice& C = Desk.C;
	const Plan::Row Here = Desk.Here();
	const int32 Pitches = FMath::Min<int32>(static_cast<int32>(T.Pitches.size()), UE_ARRAY_COUNT(PitchY));
	// the pitch at which this rope begins
	const auto Begins = [&C](int32 Rope)
	{
		for (size_t I = 0; I < C.RopeFor.size(); ++I) { if (C.RopeFor[I] == Rope) { return static_cast<int32>(I); } }
		return 0;
	};
	Page->ClearChildren();

	// the highlighter, under everything
	const auto Glow = [this](double X, double Y, double W, double H)
	{
		Mark(X - 8.0, Y, W + 15.0, H, Marker);
		Mark(X - 5.0, Y + 3.0, W + 13.0, H - 7.0, FLinearColor(Marker.R, Marker.G, Marker.B, 0.13f));
	};
	switch (Here.What)
	{
	case K::When: Glow(ColumnA, BracketY + 27.0, WidthA, 34.0); break;
	case K::Moss: Glow(ColumnA, 701.0, WidthA, 36.0); break;
	case K::Thing: Glow(ColumnB, FirstThing + StepThing * Here.Index - 25.0, WidthB, 35.0); break;
	case K::Line: Glow(PitchX, PitchY[FMath::Clamp(Here.Index, 0, Pitches - 1)] + 13.0, PitchW, 34.0); break;
	case K::Bearer: Glow(PitchX, PitchY[FMath::Clamp(Begins(Here.Index), 0, Pitches - 1)] + 51.0, PitchW, 34.0); break;
	case K::Sign: Glow(1040.0, 912.0, 318.0, 48.0); break;
	}

	// when
	for (int32 H = 0; H < 30; ++H)
	{
		const double Up = FMath::Clamp(T.Sky.Above(H) / MostMm, 0.0, 1.0) * Tall, Down = FMath::Clamp(T.Sky.Below(H) / MostMm, 0.0, 1.0) * Tall;
		if (Up > 0.5) { Mark(ColumnA + H * Hour + 1.4, Above - Up, Hour - 2.8, Up, Blue); }
		if (Down > 0.5) { Mark(ColumnA + H * Hour + 1.4, Below, Hour - 2.8, Down, Blue); }
	}
	if (C.Window >= 0 && C.Window < static_cast<int>(T.Windows.size()))
	{
		const Plan::Window& W = T.Windows[static_cast<size_t>(C.Window)];
		const double X0 = ColumnA + W.From * Hour, X1 = ColumnA + W.To * Hour;
		Page->AddSlot().Position(FVector2D(X0 - 7.0, BracketY - 20.0)).Size(FVector2D(X1 - X0 + 14.0, 32.0)) [ SNew(SLoop).Seed(11 + C.Window) ];
		Write(Str(W.Name), ColumnA, 527.0, 38.f, false, 250.0);
	}
	else { Write(TEXT("?"), ColumnA + 4.0, 527.0, 38.f); }

	// who, and what is on whose back
	Write(C.bMoss ? TEXT("comes. Joyce has the radio") : TEXT("stays up"), 170.0, 728.0, 36.f, false, 330.0);
	const double Most[] = {T.MostEli, T.MostPriya, T.MostMoss};
	for (int32 I = 0; I < 3; ++I)
	{
		const double Kg = Plan::Load(T, C, static_cast<Plan::Carrier>(I + 1)), Y = Scale + StepScale * I;
		if (Kg < 0.05) { continue; }
		const bool bOver = Kg > Most[I] + 1.0e-6;
		Mark(134.0, Y - 3.5, FMath::Min(Kg, 20.0) * PerKg, 6.0, FLinearColor(Lead.R, Lead.G, Lead.B, 0.62f));
		Write(FString::Printf(TEXT("%.1f"), Kg), 452.0, Y + 3.0, 27.f, true, 0.0, bOver ? &Red : nullptr);
	}

	// what
	for (int32 I = 0; I < static_cast<int32>(T.Things.size()); ++I)
	{
		const Plan::Carrier Who = C.Has[static_cast<size_t>(I)];
		Write(Who == Plan::Carrier::Stays ? FString(TEXT("-")) : Str(Plan::NameOf(Who)), ColumnB + WidthB, FirstThing + StepThing * I + 3.0, 35.f, true);
	}

	// on which rope
	for (int32 I = 0; I < Pitches; ++I)
	{
		const int32 Rope = C.RopeFor[static_cast<size_t>(I)];
		const bool bOn = Rope >= 0 && Rope < static_cast<int32>(T.Ropes.size());
		const bool bSame = bOn && I > 0 && C.RopeFor[static_cast<size_t>(I - 1)] == Rope;
		Write(!bOn ? FString(TEXT("-")) : bSame ? FString(TEXT("the same, runs on")) : Str(T.Ropes[static_cast<size_t>(Rope)].Name), PitchX, PitchY[I] + 41.0, 37.f, false, PitchW);
	}
	for (const Plan::Row& R : Desk.Rows())
	{
		if (R.What != K::Bearer) { continue; }
		const Plan::Carrier Who = C.RopeWith[static_cast<size_t>(R.Index)];
		Write(Who == Plan::Carrier::Stays ? FString(TEXT("who has it?")) : Str(Plan::NameOf(Who)) + TEXT(" has it"), PitchX, PitchY[FMath::Clamp(Begins(R.Index), 0, Pitches - 1)] + 79.0, 31.f, false, PitchW);
	}

	// signed
	if (Signed > 0) { Write(TEXT("Eli"), 1046.0, 950.0, 46.f, false, 0.0, nullptr, -4.f); }
	if (Signed > 1) { Write(TEXT("P. Shah"), 1130.0, 950.0, 24.f, false, 0.0, nullptr, -3.f, true); }
	if (Signed > 2) { Write(TEXT("Moss"), 1272.0, 950.0, 40.f, false, 0.0, nullptr, 3.f); }

	const FText Pad = Signed > 0 ? LOCTEXT("PadDone", "[B] STEP AWAY") : LOCTEXT("Pad", "[D-PAD] ROW, CHANGE     [LB] [RB] NEXT PART     [A] CHANGE, SIGN     [B] STEP AWAY");
	const FText Board = Signed > 0 ? LOCTEXT("KeysDone", "[TAB] STEP AWAY") : LOCTEXT("Keys", "[W] [S] ROW     [A] [D] CHANGE     [Q] [E] NEXT PART     [ENTER] CHANGE, SIGN     [TAB] STEP AWAY");
	Keys->SetText(bPad ? Pad : Board);
}

void STDPlanTable::Say(const FText& Who, const FText& Line)
{
	Speech->SetVisibility(Line.IsEmpty() ? EVisibility::Collapsed : EVisibility::HitTestInvisible);
	SpeechWho->SetText(Who.ToUpper());
	SpeechLine->SetText(Line);
}

FReply STDPlanTable::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	OnKey.ExecuteIfBound(InKeyEvent.GetKey());
	return FReply::Handled();
}

#undef LOCTEXT_NAMESPACE
