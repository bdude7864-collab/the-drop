// THE DROP - Eli's eyelids and the sleep blackout line. See STDEyelidsOverlay.h.
#include "UI/STDEyelidsOverlay.h"

#include "Rendering/DrawElements.h"
#include "Settings/TDSettings.h"
#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

STDEyelidsOverlay::~STDEyelidsOverlay()
{
	if (SettingsHandle.IsValid())
	{
		FTDSettings::OnChanged().Remove(SettingsHandle);
		SettingsHandle.Reset();
	}
}

void STDEyelidsOverlay::Construct(const FArguments&)
{
	SetVisibility(EVisibility::HitTestInvisible);
	ForceVolatile(true);

	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Bottom)
		.Padding(FMargin(0.f, 0.f, 0.f, 74.f))
		[
			SAssignNew(CaptionText, STextBlock)
			.ColorAndOpacity(FLinearColor(0.86f, 0.82f, 0.74f, 1.f))
			.ShadowOffset(FVector2D(1.f, 1.f))
			.ShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.85f))
			.RenderOpacity(0.f)
		]
	];

	ApplyFonts();
	SettingsHandle = FTDSettings::OnChanged().AddSP(this, &STDEyelidsOverlay::ApplyFonts);
}

void STDEyelidsOverlay::ApplyFonts()
{
	if (CaptionText.IsValid())
	{
		const float S = FTDSettings::GetWordSizeScale();
		CaptionText->SetFont(TDFonts::Body(FMath::RoundToFloat(22.f * S), true));
	}
}

void STDEyelidsOverlay::SetClosure(float InClosure01)
{
	Closure = FMath::Clamp(InClosure01, 0.f, 1.f);
}

void STDEyelidsOverlay::SetSleepLine(const FText& InLine, float InOpacity01)
{
	CaptionOpacity = FMath::Clamp(InOpacity01, 0.f, 1.f);
	if (CaptionText.IsValid())
	{
		CaptionText->SetText(InLine);
		CaptionText->SetRenderOpacity(CaptionOpacity);
	}
}

int32 STDEyelidsOverlay::OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull,
	FSlateWindowElementList& Out, int32 LayerId, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const FVector2f Size = G.GetLocalSize();
	if (Size.X <= 1.f || Size.Y <= 1.f || (Closure <= 0.002f && CaptionOpacity <= 0.002f))
	{
		return LayerId;
	}

	const FSlateBrush* White = FCoreStyle::Get().GetBrush("WhiteBrush");

	if (Closure >= 0.996f)
	{
		FSlateDrawElement::MakeBox(Out, LayerId,
			G.ToPaintGeometry(Size, FSlateLayoutTransform()),
			White, ESlateDrawEffect::None, FLinearColor::Black);
	}
	else if (Closure > 0.002f)
	{
		// Soft, dark, gently curved upper and lower eyelids drawn as one continuous seamless vertex mesh (zero column seams).
		constexpr int32 NumSegs = 64;
		constexpr int32 NumRows = 6; // 0 = outer screen edge (opaque), 1..4 = soft curved feather stops, 5 = clear inner edge
		const float RowT[NumRows]    = { 0.00f, 0.00f, 0.30f, 0.60f, 0.85f, 1.00f };
		const uint8 RowAlpha[NumRows] = { 255u,  255u,  206u,  102u,  28u,   0u    };

		const float SinC = FMath::Sin(PI * Closure);
		const float FeatherH = Size.Y * (0.15f + 0.08f * SinC);
		const float CornerCurve = Size.Y * 0.14f * SinC;
		const FSlateRenderTransform& Xform = G.GetAccumulatedRenderTransform();
		const FSlateResourceHandle BrushHandle = White->GetRenderingResource();

		const float DimWash = FMath::SmoothStep(0.62f, 0.995f, Closure);
		if (DimWash > 0.001f)
		{
			FSlateDrawElement::MakeBox(Out, LayerId,
				G.ToPaintGeometry(Size, FSlateLayoutTransform()),
				White, ESlateDrawEffect::None, FLinearColor(0.f, 0.f, 0.f, DimWash * 0.92f));
		}

		TArray<FSlateVertex> Verts;
		TArray<SlateIndex> Indices;
		Verts.Reserve((NumSegs + 1) * NumRows * 2);
		Indices.Reserve(NumSegs * (NumRows - 1) * 12);

		auto AddLidStrip = [&](bool bUpper)
		{
			const int32 BaseVert = Verts.Num();
			for (int32 I = 0; I <= NumSegs; ++I)
			{
				const float Frac = float(I) / float(NumSegs);
				const float X = Frac * Size.X;
				const float U = Frac * 2.f - 1.f;
				const float Arch = U * U;

				if (bUpper)
				{
					const float TopEdge = Size.Y * (0.60f * Closure) + CornerCurve * 0.62f * Arch;
					const float SolidY = FMath::Clamp(TopEdge - FeatherH * 0.45f, 0.f, Size.Y);
					const float ClearY = FMath::Clamp(TopEdge + FeatherH * 0.55f, SolidY, Size.Y);
					for (int32 R = 0; R < NumRows; ++R)
					{
						const float Y = (R == 0) ? 0.f : FMath::Lerp(SolidY, ClearY, RowT[R]);
						const FColor Col(1u, 1u, 2u, RowAlpha[R]);
						Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Xform, FVector2f(X, Y), FVector2f(0.5f, 0.5f), Col));
					}
				}
				else
				{
					const float BotEdge = Size.Y * (1.f - 0.40f * Closure) - CornerCurve * 0.38f * Arch;
					const float SolidY = FMath::Clamp(BotEdge + FeatherH * 0.45f, 0.f, Size.Y);
					const float ClearY = FMath::Clamp(BotEdge - FeatherH * 0.55f, 0.f, SolidY);
					for (int32 R = 0; R < NumRows; ++R)
					{
						const float Y = (R == 0) ? Size.Y : FMath::Lerp(SolidY, ClearY, RowT[R]);
						const FColor Col(1u, 1u, 2u, RowAlpha[R]);
						Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Xform, FVector2f(X, Y), FVector2f(0.5f, 0.5f), Col));
					}
				}
			}

			for (int32 I = 0; I < NumSegs; ++I)
			{
				for (int32 R = 0; R < NumRows - 1; ++R)
				{
					const SlateIndex V00 = static_cast<SlateIndex>(BaseVert + I * NumRows + R);
					const SlateIndex V10 = static_cast<SlateIndex>(BaseVert + (I + 1) * NumRows + R);
					const SlateIndex V01 = static_cast<SlateIndex>(BaseVert + I * NumRows + R + 1);
					const SlateIndex V11 = static_cast<SlateIndex>(BaseVert + (I + 1) * NumRows + R + 1);
					Indices.Add(V00);
					Indices.Add(V10);
					Indices.Add(V11);
					Indices.Add(V00);
					Indices.Add(V11);
					Indices.Add(V01);
				}
			}
		};

		AddLidStrip(true);
		AddLidStrip(false);
		if (Verts.Num() > 0 && Indices.Num() > 0)
		{
			FSlateDrawElement::MakeCustomVerts(Out, LayerId + 1, BrushHandle, Verts, Indices, nullptr, 0, 0);
		}
	}

	return SCompoundWidget::OnPaint(Args, G, Cull, Out, LayerId + 2, Style, bParentEnabled);
}
