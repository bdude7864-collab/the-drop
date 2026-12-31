// THE DROP - the four quality presets the menu will offer: Low, Medium, High, Epic.
// High is the target for the minimum card, an RTX 3070 (8 GB): Lumen lighting and reflections, virtual shadow maps,
// full view distance, rendered at 67 % and upscaled (60 fps at 1440p). Epic renders at full resolution. Low and Medium
// are allowed to look clearly worse so weaker cards can run it: no Lumen (sky light and screen-space reflections only),
// regular shadow maps on Low, shorter view distance, coarser Nanite and a lower render resolution.
// On first launch the hardware benchmark picks one; the choice is saved in GameUserSettings.ini.
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "TDQuality.generated.h"

UENUM(BlueprintType)
enum class ETDQuality : uint8
{
	Low,
	Medium,
	High,
	Epic
};

UCLASS()
class THEDROP_API UTDQuality : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	// Applies a preset now and, if asked, saves it as the player's choice.
	UFUNCTION(BlueprintCallable, Category="Quality")
	static void Apply(ETDQuality Quality, bool bSave = true);

	// The saved choice, or the hardware benchmark's pick the first time (then saved). Called once at startup.
	UFUNCTION(BlueprintCallable, Category="Quality")
	static ETDQuality ApplyStartup();

	UFUNCTION(BlueprintPure, Category="Quality")
	static ETDQuality Current();

	// Before a level loads: whether its lamps give light and shadow by rays (the engine's MegaLights). Without a name: the level that is already there.
	static void LampsFor(const FString& Map = FString());

	// The world is drawn with at most so many lines as the preset can afford and then enlarged to the window; words and menus are always drawn with
	// every pixel the screen has. Called by itself when the window changes. Without it a 4K laptop would draw four times what the presets were measured with.
	static void FitToScreen();

	static bool FromString(const FString& Name, ETDQuality& Out);
	static const TCHAR* ToString(ETDQuality Quality);
};
