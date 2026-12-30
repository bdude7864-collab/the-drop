// THE DROP - the head lamp on Eli's helmet: L (pad up) cycles off, white, red. White is how you see and how Glims find
// you; red is dim and short but invisible to them. It runs on scavenged lamp cells (TDLamp.h): when one dies and
// you carry another, your hands swap it (4 s in the dark); the backpack's C swaps one early.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Gear/TDLamp.h"
#include "TDHeadLampComponent.generated.h"

class UPointLightComponent;
class USpotLightComponent;
class UPostProcessComponent;
class UTextureLightProfile;
class UMaterialInstanceDynamic;
class UMaterialParameterCollection;
class UCameraComponent;
class UTDInventoryComponent;
class UTDInteractionComponent;
class UTDInjuryComponent;
class UTDColdComponent;
class UTDPlaytestLogComponent;
class UTDCraftingComponent;

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDHeadLampComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDHeadLampComponent();

	// A neutral white LED, about 5000 K.
	UPROPERTY(EditAnywhere, Category="Lamp")
	FLinearColor WhiteColour = FLinearColor(1.f, 0.94f, 0.86f);

	UPROPERTY(EditAnywhere, Category="Lamp")
	FLinearColor RedColour = FLinearColor(1.f, 0.035f, 0.015f);

	UPROPERTY(EditAnywhere, Category="Lamp")
	FSoftObjectPath ClickSound;

	UPROPERTY(EditAnywhere, Category="Lamp")
	FSoftObjectPath SwapSound;

	// IES beam profile for the white spot + spill (/Game/TheDrop/Gear/IES_TD_HeadLamp); falls back to plain cone if missing.
	UPROPERTY(EditAnywhere, Category="Lamp")
	FSoftObjectPath WhiteLightProfile;

	/** Dims the lamp within an arm's length (a light function), the way a wearer's eye forgives its own hands. */
	UPROPERTY(EditAnywhere, Category = "TheDrop|Lamp")
	FSoftObjectPath NearLightFunction;

	UPROPERTY(EditAnywhere, Category = "TheDrop|Lamp")
	FSoftObjectPath HandLightFunction;

	// How far the eye opens up in the dark (the least exposure, EV100). Without a floor the engine brightens a
	// red-lit shaft until it looks like day; with it, red is a dim flood you can just work by and white a bright pool
	// in the black. Daylight and lit streets sit far above it and don't change. Tried on the RopeLab crate at 4 m
	// (review/td_dark_*.png): no floor blazes, 1.5 is dim, 2.5 and up lose the ground; 0.5 keeps pale rock readable.
	UPROPERTY(EditAnywhere, Category="Lamp")
	float DarkestExposureEV = 0.5f;

	// The same floor while the white beam is on: the eye is used to the lamp, so it doesn't open for the dark behind it.
	UPROPERTY(EditAnywhere, Category="Lamp")
	float WhiteLampExposureEV = 2.6f;

	// Console TD_DarkEV: sets that floor on Eli's camera, to tune it.
	void SetDarkestExposure(float EV);

	// For the log (TD_Lamp why): how much of its light the lamp gives at this moment, and what it holds back for.
	FString WhyDim() const;

	// Off -> white -> red -> off.
	void Cycle();
	void SetMode(TD::Gear::LampMode Mode);
	// Puts a fresh cell in from the pack: hands busy and the lamp off for the swap. False if there's no cell or
	// it's already swapping.
	// bFromPack: false for a cell that a mission has given him, which is in no pocket.
	bool StartSwap(bool bFromPack = true);
	void RunDownTo(float Charge01) { Lamp.RunDownTo(Charge01); }
	bool IsSwapping() const { return SwapLeft >= 0.f; }
	float GetSwapProgress() const;

	const TD::Gear::Lamp& GetLamp() const { return Lamp; }
	bool IsVisibleToGlims() const { return !IsSwapping() && !bSuppressedForSleep && Lamp.IsVisibleToGlims(); }
	// "WHITE  ·  63 %  ·  9 MIN LEFT" for the backpack.
	FText Describe() const;

	// Reads the workbench upgrades (reflector, driver, red diffuser) into the lamp.
	void ApplyUpgrades();

	// Soft irregular dip of the beam after a nearby gas flash (never > 2.5 Hz).
	void Flicker(float DurationSeconds);

	// How much of their share of the light his hands get: less where the eye is used to dark water, or they would be the brightest thing there.
	float HandShare = 1.f;

	// Keeps the beam dark and stops cell drain while Eli sleeps at a camp.
	void SetSuppressedForSleep(bool bAsleep);
	bool IsSuppressedForSleep() const { return bSuppressedForSleep; }

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void ApplyMode();
	void ConfigureEye();
	float MeasureReactiveTarget() const;
	void Toast(const FText& Text) const;

	TD::Gear::Lamp Lamp;
	TD::Gear::LampMode ModeBeforeSwap = TD::Gear::LampMode::White;
	float SwapLeft = -1.f;
	bool bWasDead = false;
	float WhiteReach = 1.f;
	float RedReach = 1.f;
	float ReactiveTarget = 1.f;
	float ReactiveCurrent = 1.f;
	float ReactiveTraceLeft = 0.f;
	mutable TWeakObjectPtr<const AActor> DimmedBy;      // what the lamp holds back for
	float FlickerLeft = 0.f;
	bool bSuppressedForSleep = false;

	UPROPERTY(Transient)
	TObjectPtr<USpotLightComponent> Beam;

	// What the beam throws back at you, on your own hands and gear only.
	UPROPERTY(Transient)
	TObjectPtr<UPointLightComponent> HandGlow;

	// Both hold their light back near him by how far his eye has opened. For that they have to know how strong it is.
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> BeamLook;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> HandLook;

	// The same numbers for translucent things, which no light function reaches (share() in td_ue_lamp_near.py).
	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> LampNumbers;

	UPROPERTY(Transient)
	TObjectPtr<UPostProcessComponent> EyePostProcess;

	UPROPERTY(Transient)
	TObjectPtr<UTextureLightProfile> WhiteProfile;

	UPROPERTY(Transient)
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY()
	TObjectPtr<UTDInventoryComponent> Inventory;

	UPROPERTY()
	TObjectPtr<UTDInjuryComponent> Injury;

	UPROPERTY(Transient)
	TObjectPtr<UTDColdComponent> Chill;

	UPROPERTY()
	TObjectPtr<UTDPlaytestLogComponent> PlaytestLog;

	UPROPERTY()
	TObjectPtr<UTDCraftingComponent> Crafting;
};
