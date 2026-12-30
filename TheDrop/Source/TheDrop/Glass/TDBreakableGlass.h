// THE DROP - a window pane that breaks like real annealed glass (TDGlassFracture.h): radial and concentric cracks
// from wherever it was hit, long daggers falling out under their own weight, jagged pieces left in the frame.
// The actor's origin is the pane's lower-left corner on its inner face; the pane spans +X (width), +Z (height) and
// +Y (thickness). td_ue_glass_place.py puts one on every sash of every double-hung window in Halloran Court.
// Panes start the way the collapse left them: the deeper a pane is, the likelier it is already cracked, holed or gone
// (TD::Glass::StartState, from the same depth wear as the walls), rolled once per pane so a level always looks the same.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDBreakableGlass.generated.h"

class UStaticMeshComponent;
class UBoxComponent;
class UProceduralMeshComponent;
class UMaterialInterface;
class USoundBase;

// How a pane starts in Play. FromDepth rolls it from the pane's depth (deeper: likelier broken).
UENUM(BlueprintType)
enum class ETDPaneStart : uint8
{
	FromDepth,
	Intact,
	Cracked,   // still in the frame, cracked right across; one knock finishes it
	Holed,     // broken long ago: only the jagged pieces the putty holds are left
	Gone       // an empty frame, a sliver or two at most
};

UCLASS()
class THEDROP_API ATDBreakableGlass : public AActor
{
	GENERATED_BODY()

public:
	ATDBreakableGlass();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void NotifyHit(UPrimitiveComponent* MyComp, AActor* Other, UPrimitiveComponent* OtherComp, bool bSelfMoved,
		FVector HitLocation, FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit) override;
	virtual float TakeDamage(float DamageAmount, struct FDamageEvent const& DamageEvent, class AController* EventInstigator, AActor* DamageCauser) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass", meta=(ClampMin="5"))
	float WidthCm = 102.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass", meta=(ClampMin="5"))
	float HeightCm = 64.f;

	// Old window glass: 3-4 mm.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass", meta=(ClampMin="0.2", ClampMax="3"))
	float ThicknessCm = 0.4f;

	// Energy that breaks it when something hard hits it (J): a thrown half-brick at a few m/s is plenty.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass", meta=(ClampMin="0.1"))
	float BreakEnergyJoules = 5.f;

	// A body is soft and spreads the blow: leaning on a window or walking into it doesn't break it, a stumble,
	// jog or swing into it (about 1.7 m/s and up for 85 kg) does.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass", meta=(ClampMin="1"))
	float BodyBreakEnergyJoules = 120.f;

	// How far in front of and behind the glass a body counts as reaching it (cm): the capsule is too tall to fit a
	// window opening, but arms, shoulders and feet go in.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass", meta=(ClampMin="2"))
	float BodyReachCm = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass")
	TObjectPtr<UMaterialInterface> GlassMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass")
	TObjectPtr<USoundBase> BreakSound;

	// The room you see through the window (M_TD_WindowRoom): drawn in perspective by the shader on a card 1 cm inside
	// the glass, so every window looks into a real room with no geometry behind it, before and after it breaks.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass|Room")
	TObjectPtr<UMaterialInterface> RoomMaterial;

	// There is a real place behind this glass (a bus, a hall one can walk into): no painted room.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass|Room")
	bool bRealRoom = false;

	// Picks the room (size, walls, floor, furniture, curtains). Both sashes of a window share it, so they look into
	// the same room; 0 picks one from where the pane is.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass|Room")
	int32 RoomSeed = 0;

	// How high this pane's bottom edge is above the room's floor.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass|Room", meta=(ClampMin="0", Units="cm"))
	float SillAboveFloorCm = 90.f;

	// How high the top of the whole window is above the room's floor (curtains and blinds hang from it); 0 means the
	// top of this pane.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass|Room", meta=(ClampMin="0", Units="cm"))
	float WindowTopAboveFloorCm = 0.f;

	// How high the bottom of the whole window is above the room's floor (where curtains end); 0 means this pane's
	// bottom. A door's glass comes down almost to the floor.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass|Room", meta=(ClampMin="0", Units="cm"))
	float WindowBottomAboveFloorCm = 0.f;

	// Panes side by side in one opening (the two leaves of a sliding door) share a room: how far this pane's left
	// edge is from the opening's left edge, and how wide the whole opening is (0: just this pane).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass|Room", meta=(ClampMin="0", Units="cm"))
	float OpeningLeftCm = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass|Room", meta=(ClampMin="0", Units="cm"))
	float OpeningWidthCm = 0.f;

	// Breaks the pane at ImpactWorld; Push is the hit's velocity (cm/s) that throws the nearby shards.
	UFUNCTION(BlueprintCallable, Category="Glass")
	void Break(FVector ImpactWorld, FVector Push);

	UFUNCTION(BlueprintPure, Category="Glass")
	bool IsBroken() const { return bBroken; }

	// How it starts: FromDepth rolls it from its depth, or force one.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass|Wear")
	ETDPaneStart StartAs = ETDPaneStart::FromDepth;

	// Added to the wear its depth gives, as Custom Primitive Data 0 does for the walls (the hanging block: 0.1).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glass|Wear", meta=(ClampMin="-1", ClampMax="1"))
	float WearBias = 0.f;

	// What it started as this Play (never FromDepth once Play has begun).
	UFUNCTION(BlueprintPure, Category="Glass")
	ETDPaneStart GetStartState() const { return StartState; }

	// For UTDGlassField, which draws them together with their neighbours: the sheet of glass while it is whole, and the painted room; null when there is none to be seen.
	UStaticMeshComponent* WholePane() const;
	UProceduralMeshComponent* PaintedRoom() const;

protected:
	virtual void BeginPlay() override;

private:
	// Sizes the pane and the reach box to WidthCm x HeightCm x ThicknessCm and builds the room card.
	void LayOut();

	// The card behind the glass. UV0 is metres across the opening and up the pane; UV1-3 carry the room: (sill above
	// the floor m, seed), (room width m, its wall-to-opening offset m), (room depth m, window top above the floor m);
	// the vertex colour's red is the window's bottom above the floor (cm / 255).
	void BuildRoom();
	UFUNCTION()
	void HandleReach(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
		int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);
	void TryBreakFrom(AActor* Other, UPrimitiveComponent* OtherComp, const FVector& Where);

	// Rolls the start state from depth (or takes StartAs) and leaves the pane cracked, holed or gone: no sound, no
	// falling shards, the pieces still in the frame merged into one mesh.
	void ApplyStartState();

	UPROPERTY(VisibleAnywhere, Category="Glass")
	TObjectPtr<UStaticMeshComponent> Pane;

	UPROPERTY(VisibleAnywhere, Category="Glass")
	TObjectPtr<UBoxComponent> Reach;

	UPROPERTY(VisibleAnywhere, Category="Glass")
	TObjectPtr<UProceduralMeshComponent> Room;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UProceduralMeshComponent>> Shards;

	// A pane that starts cracked or holed: every piece still in the frame in one mesh, the cracks drawn as fine lines.
	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> Remains;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> CrackMaterial;

	ETDPaneStart StartState = ETDPaneStart::Intact;

	bool bBroken = false;
	float BrokenAt = -1.f;
	bool bSettled = false;
};
