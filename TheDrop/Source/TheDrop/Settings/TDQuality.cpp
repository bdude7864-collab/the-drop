// THE DROP - quality presets. See TDQuality.h.
#include "Settings/TDQuality.h"
#include "Settings/TDSettings.h"

#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/PackageName.h"

namespace TDQualityConfig
{
	const TCHAR* Section = TEXT("/Script/TheDrop.TDQuality");
	const TCHAR* Key = TEXT("Preset");

	// Levels where many lamps throw shadows at once. A shadow map for every one of them costs the card more than a few rays for each pixel
	// (the deck of the car park: 21 ms against 15), and by rays a long tube throws the soft shadow that a tube throws, not a hard strip.
	const TCHAR* const ManyLamps[] = { TEXT("L_M2_Permit") };
	static ETDQuality Now = ETDQuality::High;
	static FString Level;

	void SetCVar(const TCHAR* Name, const TCHAR* Value)
	{
		if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			Var->Set(Value, ECVF_SetByGameSetting);
		}
	}

	// How many pictures a second the main screen can show at the size it has now; 0 if nobody knows.
	int32 ScreenHz(const FIntPoint& Size)
	{
		FScreenResolutionArray Modes;
		if (GDynamicRHI == nullptr || !RHIGetAvailableResolutions(Modes, false))
		{
			return 0;
		}
		uint32 Here = 0, Anywhere = 0;
		for (const FScreenResolutionRHI& M : Modes)
		{
			Anywhere = FMath::Max(Anywhere, M.RefreshRate);
			if (int32(M.Width) == Size.X && int32(M.Height) == Size.Y)
			{
				Here = FMath::Max(Here, M.RefreshRate);
			}
		}
		return int32(Here > 0 ? Here : Anywhere);
	}

	// Lines of the picture before it is enlarged to the window. The presets were measured at 1080.
	float LinesFor(ETDQuality Quality)
	{
		switch (Quality)
		{
		case ETDQuality::Low: return 900.f;
		case ETDQuality::Medium: return 1080.f;
		case ETDQuality::High: return 1200.f;
		default: return 1440.f;
		}
	}
}

const TCHAR* UTDQuality::ToString(ETDQuality Quality)
{
	switch (Quality)
	{
	case ETDQuality::Low: return TEXT("Low");
	case ETDQuality::Medium: return TEXT("Medium");
	case ETDQuality::High: return TEXT("High");
	default: return TEXT("Epic");
	}
}

bool UTDQuality::FromString(const FString& Name, ETDQuality& Out)
{
	const FString N = Name.TrimStartAndEnd();
	if (N.Equals(TEXT("Low"), ESearchCase::IgnoreCase) || N == TEXT("0")) { Out = ETDQuality::Low; return true; }
	if (N.Equals(TEXT("Medium"), ESearchCase::IgnoreCase) || N.Equals(TEXT("Mid"), ESearchCase::IgnoreCase) || N == TEXT("1")) { Out = ETDQuality::Medium; return true; }
	if (N.Equals(TEXT("High"), ESearchCase::IgnoreCase) || N == TEXT("2")) { Out = ETDQuality::High; return true; }
	if (N.Equals(TEXT("Epic"), ESearchCase::IgnoreCase) || N == TEXT("3")) { Out = ETDQuality::Epic; return true; }
	return false;
}

void UTDQuality::Apply(ETDQuality Quality, bool bSave)
{
	using namespace TDQualityConfig;
	UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings();
	if (Settings == nullptr)
	{
		return;
	}
	// The engine's own groups first (shadows, effects, post, textures, foliage, shading, view distance)...
	Settings->SetOverallScalabilityLevel(int32(Quality));
	// ...then what THE DROP decides on top of them.
	switch (Quality)
	{
	case ETDQuality::Low:
		SetCVar(TEXT("r.DynamicGlobalIlluminationMethod"), TEXT("0"));   // no Lumen: the sky light alone
		SetCVar(TEXT("r.ReflectionMethod"), TEXT("2"));                 // screen-space reflections
		SetCVar(TEXT("r.Shadow.Virtual.Enable"), TEXT("0"));            // regular shadow maps
		SetCVar(TEXT("r.ViewDistanceScale"), TEXT("0.6"));
		SetCVar(TEXT("r.Nanite.MaxPixelsPerEdge"), TEXT("2"));
		Settings->SetResolutionScaleValueEx(55.f);
		break;
	case ETDQuality::Medium:
		SetCVar(TEXT("r.DynamicGlobalIlluminationMethod"), TEXT("0"));
		SetCVar(TEXT("r.ReflectionMethod"), TEXT("2"));
		SetCVar(TEXT("r.Shadow.Virtual.Enable"), TEXT("1"));
		SetCVar(TEXT("r.ViewDistanceScale"), TEXT("0.8"));
		SetCVar(TEXT("r.Nanite.MaxPixelsPerEdge"), TEXT("1.5"));
		// The engine's own values. High and Epic set finer ones, and what the game has set once the engine's groups cannot set back.
		SetCVar(TEXT("r.Shadow.Virtual.ResolutionLodBiasLocal"), TEXT("1"));
		SetCVar(TEXT("r.Shadow.Virtual.ResolutionLodBiasLocalMoving"), TEXT("2"));
		Settings->SetResolutionScaleValueEx(62.f);
		break;
	case ETDQuality::High:
		SetCVar(TEXT("r.Lumen.HardwareRayTracing"), TEXT("0"));          // the distance fields give the same picture here, and the processor has a millisecond more
		// The lamp on his helmet always moves, and with the engine's 1.0 or more for moving lamps every shadow of it, and every ledge in the rock, has teeth like a saw. Sharp ones cost 0.2 ms of the card.
		SetCVar(TEXT("r.Shadow.Virtual.ResolutionLodBiasLocal"), TEXT("0"));
		SetCVar(TEXT("r.Shadow.Virtual.ResolutionLodBiasLocalMoving"), TEXT("0"));
		SetCVar(TEXT("r.DynamicGlobalIlluminationMethod"), TEXT("1"));   // Lumen
		SetCVar(TEXT("r.ReflectionMethod"), TEXT("1"));
		SetCVar(TEXT("r.Shadow.Virtual.Enable"), TEXT("1"));
		SetCVar(TEXT("r.ViewDistanceScale"), TEXT("1.0"));
		SetCVar(TEXT("r.Nanite.MaxPixelsPerEdge"), TEXT("1"));
		Settings->SetResolutionScaleValueEx(67.f);
		break;
	case ETDQuality::Epic:
		SetCVar(TEXT("r.Lumen.HardwareRayTracing"), TEXT("1"));
		SetCVar(TEXT("r.Shadow.Virtual.ResolutionLodBiasLocal"), TEXT("0"));
		SetCVar(TEXT("r.Shadow.Virtual.ResolutionLodBiasLocalMoving"), TEXT("0"));
		SetCVar(TEXT("r.DynamicGlobalIlluminationMethod"), TEXT("1"));
		SetCVar(TEXT("r.ReflectionMethod"), TEXT("1"));
		SetCVar(TEXT("r.Shadow.Virtual.Enable"), TEXT("1"));
		SetCVar(TEXT("r.ViewDistanceScale"), TEXT("1.0"));
		SetCVar(TEXT("r.Nanite.MaxPixelsPerEdge"), TEXT("1"));
		Settings->SetResolutionScaleValueEx(100.f);
		break;
	}
	// Only the look: the window, resolution and display mode stay as the player set them.
	Settings->ApplyNonResolutionSettings();
	// Pictures that the screen cannot show only heat a laptop, and a hot laptop's processor falls to a third of its speed after a minute and a half.
	if (GEngine != nullptr && Settings->GetFrameRateLimit() <= 0.f)
	{
		const int32 Hz = ScreenHz(Settings->GetDesktopResolution());
		if (Hz >= 30)
		{
			GEngine->SetMaxFPS(float(Hz));
			UE_LOG(LogTemp, Display, TEXT("[TD quality] no more than the screen's %d pictures a second"), Hz);
		}
	}
	if (bSave)
	{
		GConfig->SetString(Section, Key, ToString(Quality), GGameUserSettingsIni);
		Settings->SaveSettings();
	}
	Now = Quality;
	LampsFor();
	FitToScreen();
	FTDSettings::SyncQuality(int32(Quality), bSave);
	UE_LOG(LogTemp, Display, TEXT("[TD quality] %s"), ToString(Quality));
}

void UTDQuality::FitToScreen()
{
	using namespace TDQualityConfig;
	const FViewport* View = GEngine != nullptr && GEngine->GameViewport != nullptr ? GEngine->GameViewport->Viewport : nullptr;
	const FIntPoint Size = View != nullptr ? View->GetSizeXY() : FIntPoint::ZeroValue;
	if (Size.Y < 16)
	{
		return;      // no window yet: it calls again when there is one
	}
	const float Part = FMath::Clamp(100.f * LinesFor(Now) / float(Size.Y), 25.f, 100.f);
	static float Last = 0.f;
	if (FMath::IsNearlyEqual(Part, Last, 0.1f))
	{
		return;
	}
	Last = Part;
	SetCVar(TEXT("r.SecondaryScreenPercentage.GameViewport"), *FString::SanitizeFloat(Part));
	UE_LOG(LogTemp, Display, TEXT("[TD quality] window %dx%d: the world is drawn with %.0f lines"), Size.X, Size.Y, Size.Y * Part / 100.f);
}

void UTDQuality::LampsFor(const FString& Map)
{
	using namespace TDQualityConfig;
	if (!Map.IsEmpty())
	{
		Level = FPackageName::GetShortName(Map);
	}
	bool bRays = false;
	for (const TCHAR* Name : ManyLamps)
	{
		bRays |= Level == Name;
	}
	// A card without ray tracing keeps the shadow maps by itself.
	SetCVar(TEXT("r.MegaLights.EnableForProject"), bRays && Now >= ETDQuality::High ? TEXT("1") : TEXT("0"));
}

ETDQuality UTDQuality::ApplyStartup()
{
	using namespace TDQualityConfig;
	static bool bListens = false;
	if (!bListens)
	{
		bListens = true;
		FViewport::ViewportResizedEvent.AddLambda([](FViewport*, uint32) { UTDQuality::FitToScreen(); });
	}
	FString Saved;
	ETDQuality Quality = ETDQuality::High;
	if (GConfig->GetString(Section, Key, Saved, GGameUserSettingsIni) && FromString(Saved, Quality))
	{
		Apply(Quality, false);
		return Quality;
	}
	if (UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings())
	{
		Settings->RunHardwareBenchmark();
		// The engine's own thresholds are older than Lumen: they give a laptop's RTX 4070 (about 300) the Epic preset, and there it draws 26 frames
		// a second. So the preset comes from the card's number for the picture it has to fill.
		const FIntPoint Size = Settings->GetScreenResolution();
		const float Lines = FMath::Min(float(Size.Y), LinesFor(ETDQuality::High));      // more than that are not drawn (FitToScreen)
		const float Pixels = FMath::Max(0.5f, Lines * Lines * float(Size.X) / float(FMath::Max(Size.Y, 1)) / (1920.f * 1080.f));
		const float Card = Settings->GetLastGPUBenchmarkResult() / Pixels;
		Quality = Card >= 700.f ? ETDQuality::Epic : Card >= 170.f ? ETDQuality::High : Card >= 90.f ? ETDQuality::Medium : ETDQuality::Low;
		UE_LOG(LogTemp, Display, TEXT("[TD quality] first launch: the card has %.0f at %dx%d, so %s"), Settings->GetLastGPUBenchmarkResult(), Size.X, Size.Y, ToString(Quality));
	}
	Apply(Quality, true);
	return Quality;
}

ETDQuality UTDQuality::Current()
{
	using namespace TDQualityConfig;
	FString Saved;
	ETDQuality Quality = ETDQuality::High;
	if (GConfig->GetString(Section, Key, Saved, GGameUserSettingsIni))
	{
		FromString(Saved, Quality);
	}
	return Quality;
}
