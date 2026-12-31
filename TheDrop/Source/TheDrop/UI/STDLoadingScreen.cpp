// THE DROP - loading screen widget. See STDLoadingScreen.h.
#include "UI/STDLoadingScreen.h"

#include "HAL/PlatformTime.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Images/SThrobber.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "TDLoadingScreen"

namespace TDLoadingFX
{
	// One number in 0..1 for (A, B), the same every time: the screen's randomness never flickers on its own.
	float Hash(uint32 A, uint32 B)
	{
		uint32 H = A * 0x8DA6B343u ^ B * 0xD8163841u ^ 0xCB1AB31Fu;
		H ^= H >> 13;
		H *= 0x5BD1E995u;
		H ^= H >> 15;
		return float(H & 0xFFFFFFu) / float(0xFFFFFFu);
	}

	void Box(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, float X, float Y, float W, float H,
		const FSlateBrush* Brush, const FLinearColor& Color)
	{
		FSlateDrawElement::MakeBox(Out, Layer, G.ToPaintGeometry(FVector2f(W, H), FSlateLayoutTransform(1.f, FVector2f(X, Y))),
			Brush, ESlateDrawEffect::None, Color);
	}

	// Darkness that runs out over a strip at the edge of the picture. Orient_Vertical: it changes from left to right, as the engine has it.
	// bFar: the edge is at the right or at the bottom of the strip.
	void Shade(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, float X, float Y, float W, float H, float Dark, EOrientation Along, bool bFar)
	{
		const int32 Steps = 10;
		TArray<FSlateGradientStop> Stops;
		for (int32 i = 0; i <= Steps; ++i)
		{
			const float F = float(i) / float(Steps);
			const float Alpha = 1.f - FMath::Pow(1.f - Dark, 16.f * (bFar ? F : 1.f - F));
			Stops.Add(FSlateGradientStop(FVector2f(W * F, H * F), FLinearColor(0.f, 0.f, 0.f, Alpha)));
		}
		FSlateDrawElement::MakeGradient(Out, Layer, G.ToPaintGeometry(FVector2f(W, H), FSlateLayoutTransform(1.f, FVector2f(X, Y))), Stops, Along);
	}

	const FLinearColor RopeOrange(0.89f, 0.42f, 0.13f);
}

// The layer between the key art and the words: the lamp, the eyes and the rope.
class STDLoadingFX : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(STDLoadingFX)
		: _Start(0.0)
		, _Seed(0)
		, _Eyes(false)
		, _GlimMet(false)
		, _Progress(0.f)
		, _DepthMetres(0.f)
	{}
		SLATE_ARGUMENT(double, Start)
		SLATE_ARGUMENT(uint32, Seed)
		SLATE_ARGUMENT(bool, Eyes)
		SLATE_ARGUMENT(bool, GlimMet)
		SLATE_ARGUMENT(float, Progress)
		SLATE_ARGUMENT(float, DepthMetres)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs)
	{
		LabelFont = TDFonts::Mono(10.f, true, 200);
		ValueFont = TDFonts::Mono(15.f, true, 40);
		Start = InArgs._Start;
		Seed = InArgs._Seed;
		bEyes = InArgs._Eyes;
		bGlimMet = InArgs._GlimMet;
		P = FMath::Clamp(InArgs._Progress, 0.f, 1.f);
		DepthMetres = FMath::Max(0.f, InArgs._DepthMetres);
	}

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(16.0, 16.0); }

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out,
		int32 LayerId, const FWidgetStyle& Style, bool bParentEnabled) const override
	{
		using namespace TDLoadingFX;
		const FVector2f Size = G.GetLocalSize();
		const float S = Size.Y / 1080.f;
		const float T = float(FPlatformTime::Seconds() - Start);
		const FSlateBrush* White = FCoreStyle::Get().GetBrush("WhiteBrush");
		const FSlateBrush* Dot = FCoreStyle::Get().GetBrush("Throbber.CircleChunk");
		if (Dot == nullptr || Dot->GetResourceName().IsNone())
		{
			Dot = White;
		}

		// A headlamp's throw: the frame falls away into the dark at its edges, deepest at the bottom where the words sit.
		// Further in, the light gets colder and closes in: a lamp in a passage, not the sun on a street.
		Box(Out, LayerId, G, 0.f, 0.f, Size.X, Size.Y, White, FLinearColor(0.01f, 0.035f, 0.045f, 0.30f * P));
		// Smooth ones: sixteen boxes laid over each other were seen as stripes in a clear sky.
		const float EdgeDark = 0.05f + 0.025f * P;
		const float SideW = Size.X * (0.24f + 0.12f * P);
		const float FootH = Size.Y * (0.30f + 0.10f * P);
		Shade(Out, LayerId, G, 0.f, 0.f, SideW, Size.Y, EdgeDark, Orient_Vertical, false);
		Shade(Out, LayerId, G, Size.X - SideW, 0.f, SideW, Size.Y, EdgeDark, Orient_Vertical, true);
		Shade(Out, LayerId, G, 0.f, 0.f, Size.X, FootH * 0.55f, EdgeDark, Orient_Horizontal, false);
		Shade(Out, LayerId, G, 0.f, Size.Y - FootH, Size.X, FootH, EdgeDark, Orient_Horizontal, true);

		// The lamp breathes a little, and now and then browns out for a moment.
		float Dim = 0.05f + 0.05f * P + 0.025f * FMath::Sin(T * 1.3f) + 0.012f * FMath::Sin(T * 3.7f + 1.f);
		const uint32 Slot = uint32(FMath::Max(0.f, T) / 2.6f);
		if (Slot > 0 && Hash(Seed, Slot) < 0.22f + 0.38f * P)
		{
			const float At = 2.6f * float(Slot) + 0.3f + 1.8f * Hash(Seed + 7u, Slot);
			const float U = (T - At) / 0.18f;
			if (U > 0.f && U < 1.f)
			{
				Dim += 0.34f * FMath::Sin(U * UE_PI) * (0.55f + 0.45f * Hash(Seed + 3u, uint32(T * 40.f)));
			}
		}
		Box(Out, LayerId, G, 0.f, 0.f, Size.X, Size.Y, White, FLinearColor(0.f, 0.f, 0.f, FMath::Clamp(Dim, 0.f, 0.6f)));

		// Glimpse cards only: once in a while, two points of eyeshine at the edge of the light. They blink.
		if (bEyes || (bGlimMet && P > 0.2f))
		{
			// about every other screen, a second or two in (loads are short), then now and then while it lasts
			const float Period = 11.f;
			const uint32 K = uint32(FMath::Max(0.f, T) / Period);
			const float At = K == 0 ? 1.8f + 1.2f * Hash(Seed + 11u, K) : Period * float(K) + 2.5f + 6.f * Hash(Seed + 11u, K);
			const float U = (T - At) / 1.3f;
			const float Chance = bEyes ? 0.5f : 0.1f + 0.4f * P;
			if (Hash(Seed + 23u, K) < Chance && U > 0.f && U < 1.f)
			{
				float A = FMath::Sin(U * UE_PI);
				if (U > 0.46f && U < 0.53f)
				{
					A = 0.f;
				}
				const bool bLeft = Hash(Seed + 13u, K) < 0.6f;
				const float X = Size.X * (bLeft ? 0.06f + 0.16f * Hash(Seed + 17u, K) : 0.70f + 0.12f * Hash(Seed + 17u, K));
				const float Y = Size.Y * (0.30f + 0.25f * Hash(Seed + 19u, K));
				const float Gap = 15.f * S;
				const float R = 3.2f * S;
				for (const float Side : {-1.f, 1.f})
				{
					const float CX = X + Side * Gap * 0.5f;
					Box(Out, LayerId + 1, G, CX - R * 3.f, Y - R * 3.f, R * 6.f, R * 6.f, Dot, FLinearColor(0.9f, 0.72f, 0.36f, 0.12f * A));
					Box(Out, LayerId + 1, G, CX - R, Y - R * 0.75f, R * 2.f, R * 1.5f, Dot, FLinearColor(1.f, 0.88f, 0.55f, 0.9f * A));
				}
			}
		}

		// The rope: running up past you on the right, a mark every metre, the length paid out ticking up.
		{
			const float X = Size.X - 64.f * S;
			const float Top = Size.Y * 0.10f;
			const float Bottom = Size.Y * 0.72f;
			const float Len = Bottom - Top;
			const float Metre = 46.f * S;
			const float Speed = 0.8f;                    // metres a second: a steady, careful abseil
			const float Run = FMath::Max(0.f, T) * Speed * Metre;
			const float FadeIn = FMath::Clamp((T - 0.4f) / 0.8f, 0.f, 1.f);
			Box(Out, LayerId + 1, G, X - 1.f * S, Top, 2.f * S, Len, White, RopeOrange.CopyWithNewOpacity(0.5f * FadeIn));
			// rope measured from the anchor: a mark every metre, so the marks climb past as you go down
			const float DescY = Top + Len * 0.46f;
			const int32 J0 = FMath::CeilToInt((Run + Top - DescY) / Metre);
			const int32 J1 = FMath::FloorToInt((Run + Bottom - DescY) / Metre);
			for (int32 j = J0; j <= J1; ++j)
			{
				const float Y = DescY + float(j) * Metre - Run;
				const float Edge = FMath::Min(Y - Top, Bottom - Y) / (40.f * S);
				const float A = 0.75f * FMath::Clamp(Edge, 0.f, 1.f) * FadeIn;
				const bool bFive = ((j % 5) + 5) % 5 == 0;
				const float W = (bFive ? 16.f : 9.f) * S;
				Box(Out, LayerId + 1, G, X - W * 0.5f, Y - 1.f * S, W, 2.f * S, White, FLinearColor(0.92f, 0.90f, 0.86f, A));
			}
			// the descender, where you hang
			const float DY = DescY;
			Box(Out, LayerId + 2, G, X - 6.f * S, DY - 14.f * S, 12.f * S, 28.f * S, White, FLinearColor(0.08f, 0.08f, 0.08f, 0.9f * FadeIn));
			Box(Out, LayerId + 2, G, X - 4.f * S, DY - 12.f * S, 8.f * S, 24.f * S, White, FLinearColor(0.72f, 0.72f, 0.70f, 0.9f * FadeIn));
			const FString Paid = FString::Printf(TEXT("%.1f M"), DepthMetres + 2.f + FMath::Max(0.f, T) * Speed);
			FSlateDrawElement::MakeText(Out, LayerId + 2, G.ToPaintGeometry(FVector2f(120.f * S, 20.f * S),
				FSlateLayoutTransform(1.f, FVector2f(X - 46.f * S, Bottom + 14.f * S))), FString(TEXT("ROPE OUT")), LabelFont,
				ESlateDrawEffect::None, FLinearColor(0.74f, 0.72f, 0.69f, 0.8f * FadeIn));
			FSlateDrawElement::MakeText(Out, LayerId + 2, G.ToPaintGeometry(FVector2f(120.f * S, 26.f * S),
				FSlateLayoutTransform(1.f, FVector2f(X - 46.f * S, Bottom + 30.f * S))), Paid, ValueFont,
				ESlateDrawEffect::None, RopeOrange.CopyWithNewOpacity(FadeIn));
		}
		return LayerId + 3;
	}

protected:
	virtual bool ComputeVolatility() const override { return true; }

private:
	double Start = 0.0;
	uint32 Seed = 0;
	bool bEyes = false;
	bool bGlimMet = false;
	float P = 0.f;
	float DepthMetres = 0.f;
	FSlateFontInfo LabelFont;
	FSlateFontInfo ValueFont;
};

void STDLoadingScreen::Construct(const FArguments& InArgs)
{
	StartSeconds = FPlatformTime::Seconds();
	Place = InArgs._Place;
	Seed = uint32(FMath::Rand()) ^ uint32(FPlatformTime::Cycles());
	bEyes = InArgs._Kicker.ToString().Contains(TEXT("GLIM"));
	Progress = FMath::Clamp(InArgs._Progress, 0.f, 1.f);
	const FVector2f Drifts[] = {FVector2f(-1.f, -0.4f), FVector2f(1.f, -0.4f), FVector2f(-0.8f, 0.5f), FVector2f(0.8f, 0.5f)};
	Drift = Drifts[Seed % 4u];

	// Type set like a survey label: quiet, legible over a photo, one warm accent (the promo's rope orange).
	// Anton for the place, stamped mono caps for the facts, a book face for the tip: never the engine's default font.
	const FSlateFontInfo PlaceFont = TDFonts::Title(46.f, 50);
	const FSlateFontInfo DepthFont = TDFonts::Mono(14.f, true, 220);
	const FSlateFontInfo TipFont = TDFonts::Body(21.f, true);
	const FSlateFontInfo SmallFont = TDFonts::Mono(12.f, true, 260);
	const FLinearColor Paper(0.92f, 0.90f, 0.86f);
	const FLinearColor Muted(0.74f, 0.72f, 0.69f);
	const FLinearColor Rope = TDLoadingFX::RopeOrange;
	const FMargin Edge(96.f, 0.f, 96.f, 80.f);

	// Everything below is laid out for a picture 1080 units high and then scaled to the window it really gets. The movie player's window
	// is not scaled by the engine as the game's own is: on a small or a finely drawn screen the words hung out of it.
	ChildSlot
	[
		SNew(SDPIScaler)
		.DPIScale(this, &STDLoadingScreen::FitScale)
		[
		SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(FLinearColor::Black)
			.Padding(0.f)
		]
		+ SOverlay::Slot()
		[
			// The title is part of the picture, top left: so that corner stays, and a screen that is not 16:9 loses something on the right.
			SNew(SBox)
			.RenderTransform(this, &STDLoadingScreen::ArtTransform)
			.RenderTransformPivot(FVector2D(0.1, 0.15))
			[
				SNew(SScaleBox)
				.Stretch(EStretch::ScaleToFill)
				.HAlign(HAlign_Left)
				.VAlign(VAlign_Top)
				[
					SNew(SImage)
					.Image(InArgs._Image)
					.Visibility(InArgs._Image != nullptr ? EVisibility::HitTestInvisible : EVisibility::Collapsed)
				]
			]
		]
		+ SOverlay::Slot()
		[
			SNew(STDLoadingFX)
			.Start(StartSeconds)
			.Seed(Seed)
			.Eyes(bEyes)
			.GlimMet(InArgs._GlimMet)
			.Progress(Progress)
			.DepthMetres(InArgs._DepthMetres)
		]
		// the last paper read, pinned up at an angle
		+ SOverlay::Slot()
		.HAlign(HAlign_Right)
		.VAlign(VAlign_Top)
		.Padding(0.f, 96.f, 150.f, 0.f)
		[
			SNew(SVerticalBox)
			.Visibility(InArgs._Paper != nullptr ? EVisibility::HitTestInvisible : EVisibility::Collapsed)
			+ SVerticalBox::Slot()
			.AutoHeight()
			[
				SNew(SBox)
				.WidthOverride(236.f)
				.HeightOverride(334.f)
				.RenderTransform(FSlateRenderTransform(FQuat2f(FMath::DegreesToRadians(-3.5f))))
				.RenderTransformPivot(FVector2D(0.5, 0.5))
				[
					SNew(SOverlay)
					+ SOverlay::Slot()
					[
						SNew(SImage)
						.Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
						.ColorAndOpacity(TAttribute<FSlateColor>::CreateSP(this, &STDLoadingScreen::Fade, FLinearColor(0.f, 0.f, 0.f, 0.45f), 1.2f, 0.8f))
						.RenderTransform(FSlateRenderTransform(FVector2f(7.f, 9.f)))
					]
					+ SOverlay::Slot()
					[
						SNew(SImage)
						.Image(InArgs._Paper)
						.ColorAndOpacity(TAttribute<FSlateColor>::CreateSP(this, &STDLoadingScreen::Fade, FLinearColor(0.86f, 0.84f, 0.80f, 1.f), 1.2f, 0.8f))
					]
				]
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.f, 22.f, 0.f, 0.f)
			[
				SNew(STextBlock)
				.Text(LOCTEXT("LastRead", "LAST READ"))
				.Font(TDFonts::Mono(11.f, true, 240))
				.ColorAndOpacity(TAttribute<FSlateColor>::CreateSP(this, &STDLoadingScreen::Fade, Rope, 1.5f, 0.6f))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			[
				SNew(SBox)
				.MaxDesiredWidth(260.f)
				[
					SNew(STextBlock)
					.Text(InArgs._PaperTitle)
					.Font(TDFonts::Body(21.f, true))
					.AutoWrapText(true)
					.ColorAndOpacity(TAttribute<FSlateColor>::CreateSP(this, &STDLoadingScreen::Fade, Paper, 1.6f, 0.6f))
					.ShadowOffset(FVector2D(1.f, 1.f))
					.ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.6f))
				]
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.f, 4.f, 0.f, 0.f)
			[
				SNew(STextBlock)
				.Text(FText::Format(LOCTEXT("PaperCount", "PAPERS {0} / {1}"), FText::AsNumber(InArgs._PapersFound), FText::AsNumber(InArgs._PapersTotal)))
				.Font(TDFonts::Mono(11.f, false, 160))
				.ColorAndOpacity(TAttribute<FSlateColor>::CreateSP(this, &STDLoadingScreen::Fade, Muted, 1.7f, 0.6f))
			]
		]
		+ SOverlay::Slot()
		.HAlign(HAlign_Left)
		.VAlign(VAlign_Bottom)
		.Padding(Edge)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot()
			.AutoHeight()
			[
				SNew(STextBlock)
				.Text(this, &STDLoadingScreen::PlaceSoFar)
				.Font(PlaceFont)
				.ColorAndOpacity(Paper)
				.ShadowOffset(FVector2D(1.f, 1.f))
				.ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.6f))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.f, 2.f, 0.f, 20.f)
			[
				SNew(STextBlock)
				.Text(InArgs._Depth)
				.Font(DepthFont)
				.ColorAndOpacity(TAttribute<FSlateColor>::CreateSP(this, &STDLoadingScreen::Fade, Rope, 0.75f, 0.5f))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.f, 0.f, 0.f, 6.f)
			[
				SNew(STextBlock)
				.Text(InArgs._Kicker)
				.Font(DepthFont)
				.ColorAndOpacity(TAttribute<FSlateColor>::CreateSP(this, &STDLoadingScreen::Fade, Rope, 1.1f, 0.6f))
				.Visibility(InArgs._Kicker.IsEmpty() ? EVisibility::Collapsed : EVisibility::HitTestInvisible)
				.ShadowOffset(FVector2D(1.f, 1.f))
				.ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.6f))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			[
				SNew(SBox)
				.MaxDesiredWidth(720.f)
				[
					SNew(STextBlock)
					.Text(InArgs._Tip)
					.Font(TipFont)
					.ColorAndOpacity(TAttribute<FSlateColor>::CreateSP(this, &STDLoadingScreen::Fade, Muted, 1.3f, 0.9f))
					.AutoWrapText(true)
					.ShadowOffset(FVector2D(1.f, 1.f))
					.ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.5f))
				]
			]
		]
		+ SOverlay::Slot()
		.HAlign(HAlign_Right)
		.VAlign(VAlign_Bottom)
		.Padding(Edge)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			.Padding(0.f, 0.f, 12.f, 0.f)
			[
				SNew(SCircularThrobber)
				.Radius(9.f)
				.NumPieces(8)
				.Period(1.4f)
			]
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			[
				SNew(STextBlock)
				.Text(LOCTEXT("Loading", "LOADING"))
				.Font(SmallFont)
				.ColorAndOpacity(Muted)
			]
		]
		]
	];
}

float STDLoadingScreen::FitScale() const
{
	return FMath::Max(0.1f, FMath::Min(Room.Y / 1080.f, Room.X / 1440.f));      // 1440: narrower than 4:3 it shrinks further, so that both corners have room
}

float STDLoadingScreen::Elapsed() const
{
	return float(FPlatformTime::Seconds() - StartSeconds);
}

TOptional<FSlateRenderTransform> STDLoadingScreen::ArtTransform() const
{
	// eases in and never quite stops, like a camera settling
	const float K = 1.f - FMath::Exp(-Elapsed() / 16.f);
	return FSlateRenderTransform(1.04f + 0.06f * K, FVector2f(Drift.X * 26.f * K, Drift.Y * 14.f * K));
}

FText STDLoadingScreen::PlaceSoFar() const
{
	const FString Full = Place.ToString();
	const int32 N = FMath::Clamp(int32((Elapsed() - 0.2f) / 0.055f), 0, Full.Len());
	return FText::FromString(Full.Left(N));
}

FSlateColor STDLoadingScreen::Fade(FLinearColor Color, float From, float Over) const
{
	const float A = FMath::Clamp((Elapsed() - From) / FMath::Max(Over, 0.01f), 0.f, 1.f);
	return FSlateColor(Color.CopyWithNewOpacity(Color.A * A * A * (3.f - 2.f * A)));
}

int32 STDLoadingScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	int32 Layer = SCompoundWidget::OnPaint(Args, AllottedGeometry, MyCullingRect, OutDrawElements, LayerId, InWidgetStyle, bParentEnabled);

	// Film grain over everything, words included, changing at 24 frames a second.
	const FVector2f Size = AllottedGeometry.GetLocalSize();
	if (Size.X > 16.f && Size.Y > 16.f)
	{
		Room = Size;      // for the next frame's layout; nothing but the words' first moment, still faded out, is drawn before it is known
	}
	const float S = FMath::Max(1.f, Size.Y / 1080.f);
	const uint32 Frame = uint32(FMath::Max(0.f, Elapsed()) * 24.f) + Seed;
	const FSlateBrush* White = FCoreStyle::Get().GetBrush("WhiteBrush");
	++Layer;
	const uint32 Specks = 700u + uint32(700.f * Progress);
	for (uint32 i = 0; i < Specks; ++i)
	{
		const float X = TDLoadingFX::Hash(Frame, i * 2u) * Size.X;
		const float Y = TDLoadingFX::Hash(Frame + 101u, i * 2u + 1u) * Size.Y;
		const float A = (0.03f + 0.05f * TDLoadingFX::Hash(Frame + 7u, i)) * (1.f + 0.6f * Progress);
		const FLinearColor C = (i & 1u) ? FLinearColor(0.f, 0.f, 0.f, A * 1.5f) : FLinearColor(1.f, 0.97f, 0.9f, A);
		TDLoadingFX::Box(OutDrawElements, Layer, AllottedGeometry, X, Y, 2.f * S, 2.f * S, White, C);
	}
	return Layer;
}

#undef LOCTEXT_NAMESPACE
