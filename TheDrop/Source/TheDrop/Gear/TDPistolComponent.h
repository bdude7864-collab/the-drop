// THE DROP - Eli's pistol in the game (rules: Gear/TDPistol.h).
//
// Found once and kept for good (saved with your progress). 1 draws and holsters it; drawn, the left mouse button
// fires and Y reloads from the 9 mm rounds in the pack (taken when the reload is done; holstering half way loses
// nothing). A shot that passes through a Glim sends it bolting; it never kills one. Every shot is a flash of white
// light that Glims in sight of it come to. The aim wanders more in the dark (no white lamp to see the sights by),
// winded and after each shot; the workbench's grip and glow sights steady it.
// Both hands go with it (Body/TDPistolGrips); drawing, reloading and putting it away are pictures over time
// (Gear/TDPistolMoves.h). Console: TD_Pistol (finds it, fills the pack, draws), TD_Shoot, TD_Reload, TD_ReloadLook.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Gear/TDPistol.h"
#include "Gear/TDPistolMoves.h"
#include "TDPistolComponent.generated.h"

class UMaterialInstanceDynamic;
class UPointLightComponent;
class USoundBase;
class UStaticMeshComponent;
class UTDCraftingComponent;
class UTDHeadLampComponent;
class UTDInjuryComponent;
class UTDNerveComponent;
class UTDInteractionComponent;
class UTDInventoryComponent;
class UTDPlaytestLogComponent;

UCLASS(ClassGroup=(TheDrop), meta=(BlueprintSpawnableComponent))
class THEDROP_API UTDPistolComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDPistolComponent();

	UFUNCTION(BlueprintPure, Category="Pistol")
	bool HasPistol() const;

	// Finds the pistol: yours for good from here on.
	UFUNCTION(BlueprintCallable, Category="Pistol")
	void Find();

	UFUNCTION(BlueprintCallable, Category="Pistol")
	void ToggleDraw();

	UFUNCTION(BlueprintCallable, Category="Pistol")
	void Fire();

	UFUNCTION(BlueprintCallable, Category="Pistol")
	void Reload();

	UFUNCTION(BlueprintPure, Category="Pistol")
	bool IsDrawn() const { return Pistol.IsDrawn(); }

	// For looking at the model in the game (TD_PistolLook): it's held out side on, the side Eli sees toward you,
	// and the hands let go of it. It still fires and reloads.
	void SetInspect(bool bOn);
	bool IsInspecting() const { return bInspect; }

	// Holds a reload still at one moment, to look at it (TD_ReloadLook); less than 0 lets go.
	void SetReloadLook(float Seconds, bool bSlideBack);

	// For Glims: where the last muzzle flash was, while it's still in their eyes.
	bool GetFlash(FVector& OutWhere) const;

	// Re-reads the workbench upgrades (grip, glow sights).
	void ApplyUpgrades();

	const TD::Gear::Pistol& GetPistol() const { return Pistol; }

protected:
	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void Say(const FText& Text) const;
	void Play(const TSoftObjectPtr<USoundBase>& Sound, float Volume = 1.f) const;
	FText Status() const;

	TD::Gear::Pistol Pistol;
	FVector FlashWhere = FVector::ZeroVector;
	float FlashAge = 1000.f;
	FRandomStream Dice;

	UPROPERTY(Transient)
	TObjectPtr<UPointLightComponent> Flash;

	// The flame itself: two planes along the barrel and one across it, seen for two frames.
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Flame;

	void LightFlame();
	void PutOutFlame();
	// Daylight on Eli: a 9 mm flash is next to nothing in it.
	bool IsInDaylight(const FVector& Eye) const;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Shape;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Grip;

	// The slide and the magazine, laid over the frame (one origin). The slide kicks back with each shot and stays
	// back when the last round has gone. In a reload an empty magazine falls to the floor, one with rounds left in it is
	// taken out by hand; a fresh one goes up, and the slide runs forward if it was back.
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> SlidePart;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> MagPart;

	// The cartridge under the magazine's lips, while there is one.
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> RoundPart;

	// Where the gun is this frame: the move under way, the kick of the last shot, breath, steps, and the weight that makes
	// it trail a little behind a quick look round. Then its parts, the sounds of a reload, and the hands.
	void MoveGun(float DeltaTime);
	void MoveParts(float DeltaTime);
	void ReloadCues(double Seconds);
	void Hide();
	void EjectCase();
	void DropMagazine();
	TD::Gear::PistolPicture Picture;
	FTransform GunAt;                // under the camera
	double ReloadSeen = -1.0;        // how far the reload's sounds have got (s); less than 0: none under way
	bool bReloadSlideBack = false;
	float StowAge = -1.f;            // s since it began to go back into the holster; less than 0: it isn't
	float LookSeconds = -1.f;        // SetReloadLook
	bool bLookSlideBack = true;
	FRotator LastLook = FRotator::ZeroRotator;
	FVector2D Trail = FVector2D::ZeroVector;   // degrees behind the view (yaw, pitch)
	float Stride = 0.f;
	float BreathClock = 0.f;
	float SlideAge = 1000.f;     // s since the last shot
	float SlideBack = 0.f;       // 0 forward .. 1 right back
	bool bSlideLocked = false;
	bool bInspect = false;

	// the sight dots' material, to light them when the workbench has fitted glow sights
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Dots;

	UPROPERTY(Transient)
	TObjectPtr<UTDInventoryComponent> Inventory;

	UPROPERTY(Transient)
	TObjectPtr<UTDInjuryComponent> Injury;

	UPROPERTY(Transient)
	TObjectPtr<UTDNerveComponent> Nerves;

	UPROPERTY(Transient)
	TObjectPtr<UTDInteractionComponent> Interaction;

	UPROPERTY(Transient)
	TObjectPtr<UTDPlaytestLogComponent> PlaytestLog;

	UPROPERTY(Transient)
	TObjectPtr<UTDCraftingComponent> Crafting;

	UPROPERTY(Transient)
	TObjectPtr<UTDHeadLampComponent> Lamp;

	UPROPERTY(EditAnywhere, Category="Pistol")
	TSoftObjectPtr<USoundBase> ShotSound;

	UPROPERTY(EditAnywhere, Category="Pistol")
	TSoftObjectPtr<USoundBase> DrySound;

	// A reload is heard in parts, when they happen.
	UPROPERTY(EditAnywhere, Category="Pistol")
	TSoftObjectPtr<USoundBase> MagOutSound;

	UPROPERTY(EditAnywhere, Category="Pistol")
	TSoftObjectPtr<USoundBase> MagStartSound;

	UPROPERTY(EditAnywhere, Category="Pistol")
	TSoftObjectPtr<USoundBase> MagInSound;

	UPROPERTY(EditAnywhere, Category="Pistol")
	TSoftObjectPtr<USoundBase> SlideSound;

	UPROPERTY(EditAnywhere, Category="Pistol")
	TSoftObjectPtr<USoundBase> DrawSound;
};
