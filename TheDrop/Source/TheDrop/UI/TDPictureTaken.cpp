// THE DROP - the picture somebody has just taken, see the header.
#include "UI/TDPictureTaken.h"

#include "Components/SceneCaptureComponent2D.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Misc/Paths.h"
#include "TextureResource.h"
#include "UI/TDFonts.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	constexpr float PictureStays = 3.4f, PictureFades = 0.5f;
	constexpr int32 PictureWide = 720, PictureHigh = 480, MeterWide = 24, MeterHigh = 16;
	constexpr double PaperOnPrint = 0.5, LeastLight = 0.4;     // what goes into the tone curve for what the picture is of; cd/m2 below which it stays dark

	TAutoConsoleVariable<int32> PictureSave(TEXT("td.PictureSave"), 0, TEXT("1: every picture he takes is also kept as Saved/Pictures/Picture_<number>.png."));
	TAutoConsoleVariable<float> PictureBias(TEXT("td.PictureBias"), 0.f, TEXT("Brighter or darker pictures on his camera's screen, in stops."));
}

UTDPictureTaken::UTDPictureTaken()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void UTDPictureTaken::Take(const FVector& From, const FVector& At, double HalfCm, double Lux, bool bShaken, const FText& Line, const TArray<AActor*>& NotInIt)
{
	if (GetWorld() == nullptr || GetOwner() == nullptr || GEngine == nullptr || GEngine->GameViewport == nullptr) { return; }
	const auto Target = [this](TObjectPtr<UTextureRenderTarget2D>& T, int32 Wide, int32 High, ETextureRenderTargetFormat Format)
	{
		if (T != nullptr) { return; }
		T = NewObject<UTextureRenderTarget2D>(this);
		T->RenderTargetFormat = Format;
		T->ClearColor = FLinearColor::Black;
		// it is shown at a quarter of its size: without smaller versions of it every edge comes out as a row of dashes
		T->bAutoGenerateMips = Format == RTF_RGBA8_SRGB && Wide == PictureWide;
		if (T->bAutoGenerateMips) { T->Filter = TF_Trilinear; }
		T->InitAutoFormat(Wide, High);
		T->UpdateResourceImmediate(true);
	};
	Target(Sharp, PictureWide, PictureHigh, RTF_RGBA8_SRGB);
	Target(Coarse, PictureWide / 14, PictureHigh / 14, RTF_RGBA8_SRGB);
	Target(Meter, MeterWide, MeterHigh, RTF_RGBA16f);
	if (Lens == nullptr)
	{
		Lens = NewObject<USceneCaptureComponent2D>(GetOwner());
		Lens->bCaptureEveryFrame = false;
		Lens->bCaptureOnMovement = false;
		Lens->bAlwaysPersistRenderingState = true;              // a view that keeps nothing has no exposure of its own either: the renderer takes 1, whatever is set below
		Lens->ShowFlags.SetMotionBlur(false);
		Lens->ShowFlags.SetTemporalAA(false);
		Lens->ShowFlags.SetLumenGlobalIllumination(false);
		Lens->ShowFlags.SetLumenReflections(false);
		Lens->ShowFlags.SetVolumetricFog(false);
		Lens->ShowFlags.SetFog(false);
		Lens->RegisterComponent();
	}
	const double Far = FMath::Max(FVector::Dist(From, At), 20.0);
	Lens->SetWorldLocationAndRotation(From, (At - From).Rotation());
	Lens->FOVAngle = static_cast<float>(FMath::Clamp(FMath::RadiansToDegrees(2.0 * FMath::Atan(HalfCm / Far)), 12.0, 75.0));
	Lens->HiddenActors.Reset();
	for (AActor* Other : NotInIt) { Lens->HiddenActors.Add(Other); }
	FPostProcessSettings& P = Lens->PostProcessSettings;
	Lens->PostProcessBlendWeight = 1.f;
	P.bOverride_AutoExposureMethod = true;
	P.AutoExposureMethod = AEM_Manual;
	P.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	P.AutoExposureApplyPhysicalCameraExposure = false;
	P.bOverride_AutoExposureBias = true;
	P.AutoExposureBias = 0.f;
	P.bOverride_VignetteIntensity = true;
	P.VignetteIntensity = 0.35f;
	P.bOverride_BloomIntensity = true;
	P.BloomIntensity = 0.7f;
	// the light meter first: what fills the middle of it comes out as bright as paper does, as every camera has it
	Lens->bCameraCutThisFrame = true;
	Lens->TextureTarget = Meter;
	Lens->CaptureSource = ESceneCaptureSource::SCS_SceneColorHDR;
	Lens->CaptureScene();
	double Bright = Lux * 0.24;                                        // white paper, by the light that was reckoned
	TArray<FLinearColor> Seen;
	FTextureRenderTargetResource* Read = Meter->GameThread_GetRenderTargetResource();
	if (Read != nullptr && Read->ReadLinearColorPixels(Seen) && Seen.Num() == MeterWide * MeterHigh)
	{
		TArray<float> Middle;
		for (int32 Y = MeterHigh / 4; Y < MeterHigh * 3 / 4; ++Y)
		{
			for (int32 X = MeterWide / 4; X < MeterWide * 3 / 4; ++X) { Middle.Add(Seen[Y * MeterWide + X].GetLuminance()); }
		}
		Middle.Sort();
		Bright = Middle[Middle.Num() * 7 / 10];
	}
	P.AutoExposureBias = static_cast<float>(FMath::Log2(PaperOnPrint / FMath::Max(Bright, LeastLight))) + PictureBias.GetValueOnGameThread();
	UE_LOG(LogTemp, Display, TEXT("[TD picture] %.1f cd/m2 in the middle (%.0f lx reckoned), %.1f stops"), Bright, Lux, P.AutoExposureBias);
	UTextureRenderTarget2D* On = bShaken ? Coarse : Sharp;
	Lens->bCameraCutThisFrame = true;
	Lens->TextureTarget = On;
	Lens->CaptureSource = ESceneCaptureSource::SCS_FinalToneCurveHDR;
	Lens->CaptureScene();

	if (PictureSave.GetValueOnGameThread() != 0)
	{
		FString Number = Line.ToString();
		int32 Space = INDEX_NONE;
		if (Number.FindChar(TEXT(' '), Space)) { Number.LeftInline(Space); }
		UKismetRenderingLibrary::ExportRenderTarget(this, On, FPaths::Combine(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()), TEXT("Pictures")), FString::Printf(TEXT("Picture_%s.png"), *Number));
	}

	Print.SetResourceObject(On);
	Print.ImageSize = FVector2D(PictureWide, PictureHigh);
	Print.DrawAs = ESlateBrushDrawType::Image;
	Show(true);
	if (Under.IsValid()) { Under->SetText(Line); }
	Left = PictureStays;
	SetComponentTickEnabled(true);
}

void UTDPictureTaken::Show(bool bShow)
{
	if (GEngine == nullptr || GEngine->GameViewport == nullptr) { return; }
	if (bShow && !Card.IsValid())
	{
		SAssignNew(Card, SBox)
			.HAlign(HAlign_Right)
			.VAlign(VAlign_Bottom)
			.Padding(FMargin(0.f, 0.f, 44.f, 108.f))
			[
				SNew(SBorder)
				.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
				.BorderBackgroundColor(FLinearColor(0.012f, 0.012f, 0.012f, 1.f))
				.Padding(FMargin(7.f, 7.f, 7.f, 4.f))
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()
					[
						SNew(SBox).WidthOverride(384.f).HeightOverride(256.f)[ SNew(SImage).Image(&Print) ]
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(2.f, 4.f, 2.f, 0.f)
					[
						SAssignNew(Under, STextBlock)
						.Font(TDFonts::Mono(10.f))
						.ColorAndOpacity(FLinearColor(0.62f, 0.62f, 0.56f, 1.f))
					]
				]
			];
		GEngine->GameViewport->AddViewportWidgetContent(Card.ToSharedRef(), 18);
	}
	else if (!bShow && Card.IsValid())
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Card.ToSharedRef());
		Card.Reset();
		Under.Reset();
	}
}

void UTDPictureTaken::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Left -= DeltaTime;
	if (Card.IsValid()) { Card->SetRenderOpacity(FMath::Clamp(Left / PictureFades, 0.f, 1.f)); }
	if (Left <= 0.f)
	{
		Show(false);
		SetComponentTickEnabled(false);
	}
}

void UTDPictureTaken::EndPlay(const EEndPlayReason::Type Reason)
{
	Show(false);
	Super::EndPlay(Reason);
}
