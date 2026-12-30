// THE DROP - the master point of a two-point anchor: two rope legs from the slung anchors, a figure-eight in the end of
// each, and one steel karabiner the main rope hangs on. ATDMissionEdge makes it when both ends are in the player's hands.
//   in hand   the legs run over the ground from the anchors and come up to the fists, a tail hanging from each
//   tied      with nothing pulling on it, it lies on the ground and so do the legs: nothing holds a slack rope up
//   leaned on the legs come tight and the point comes up; near the end the knots seat, 6 cm towards the edge
//   on rope   the legs are tight for as long as somebody hangs on it (the actor is tagged TD_Anchor then)
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/TDInteractable.h"
#include "TDMasterPoint.generated.h"

class ATDAnchorSpot;
class UBoxComponent;
class UInstancedStaticMeshComponent;
class USceneComponent;
class USoundBase;
class UStaticMeshComponent;
class UTDRopeComponent;

UCLASS()
class THEDROP_API ATDMasterPoint : public AActor, public ITDInteractable
{
	GENERATED_BODY()

public:
	ATDMasterPoint();

	// Rigged before the mission begins (1.4): both anchors are slung, the point lies tied where this actor stands, the main rope hangs on it and
	// runs over the roller. Nobody has to drive it then; it sees for itself when somebody is on the rope.
	UPROPERTY(EditAnywhere, Category="Rigged")
	TObjectPtr<ATDAnchorSpot> RiggedA;

	UPROPERTY(EditAnywhere, Category="Rigged")
	TObjectPtr<ATDAnchorSpot> RiggedB;

	// Where the main rope goes over the edge.
	UPROPERTY(EditAnywhere, Category="Rigged")
	FVector RiggedRoller = FVector::ZeroVector;

	// How high over the ground the loaded legs carry the point.
	UPROPERTY(EditAnywhere, Category="Rigged", meta=(ClampMin="1", Units="cm"))
	float RiggedHeightCm = 20.f;

	virtual void Tick(float DeltaSeconds) override;

	// Where the legs start: the karabiners on the two anchors.
	void SetAnchors(const FVector& InA, const FVector& InB);
	// Both ends in hand: the two fists, and whether the place is good (E ties it then).
	void HoldEnds(const FVector& FistA, const FVector& FistB, bool bPlaceIsGood);
	// Where it goes when it is tied: the place on the ground, the way to the edge, how high it is held while you lean on
	// it, and how high the loaded legs carry it with somebody on the rope.
	void SetPlace(const FVector& Ground, const FVector& TowardEdge, float LeanHeightCm, float LoadedHeightCm);
	void SetLeanable(bool bInLeanable);
	// The main rope can be clipped in here from now on.
	void OpenForRope();
	void SetLoaded(bool bSomebodyOnIt) { bOnRope = bSomebodyOnIt; }

	bool IsTied() const { return bTied; }
	bool HasHeld() const { return bHeld; }
	FVector GetKnot() const { return Knot; }

	// ITDInteractable
	virtual FText GetInteractVerb() const override;
	virtual FText GetInteractName() const override;
	virtual float GetInteractHoldSeconds() const override { return 3.f; }
	virtual bool InteractUsesRigPose() const override { return true; }
	virtual void OnInteractHoldProgress(ATDCharacter* Who, float Progress01) override;
	virtual void OnInteractHoldCancelled(ATDCharacter* Who) override;
	virtual void Interact(ATDCharacter* Who) override;

protected:
	virtual void BeginPlay() override;

private:
	void Draw();
	bool bDrawn = false;                                   // tied, and drawn like this
	FVector DrawnKnot = FVector::ZeroVector;
	float DrawnTight = 0.f;
	// He tests it with his own weight: while he holds E his lanyard goes from his harness through both fists to the karabiner.
	void TickLean(float DeltaSeconds);
	FVector SteelAlong() const;
	TWeakObjectPtr<ATDCharacter> Leaner;
	FVector Harness = FVector::ZeroVector;
	bool bLeans = false;
	float Reach = 0.f;                       // 0 the lanyard's end is in his hand, 1 at the karabiner
	float DrawnReach = 0.f;
	float LetsGoIn = 0.f;                    // it held: he stays on it for a moment
	void Leg(const FVector& From, const FVector& To, float InTight, float RiseCm, float Phase, TArray<FTransform>& Out) const;
	double GroundUnder(const FVector& At, double FromZ, double Fallback) const;
	void MakeKarabiner();
	void Rig();
	void WatchRope();

	// whose rope knows about the roller
	TWeakObjectPtr<UTDRopeComponent> Protected;

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(Transient)
	TObjectPtr<UBoxComponent> Box;

	// the karabiner, along its own X
	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Steel;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> Ropes;

	// people standing about: a rope lies on the ground beside them, not over their heads
	UPROPERTY(Transient)
	TArray<TObjectPtr<AActor>> NotGround;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> ClickSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> CreakSound;

	FVector A = FVector::ZeroVector;
	FVector B = FVector::ZeroVector;
	FVector EndA = FVector::ZeroVector;
	FVector EndB = FVector::ZeroVector;
	FVector TailLag[2] = {FVector::ZeroVector, FVector::ZeroVector};      // how the two fists move, eased (cm/s): the loose ends trail behind
	FVector Knot = FVector::ZeroVector;      // where the point is drawn now
	FVector Place = FVector::ZeroVector;     // on the ground
	FVector Toward = FVector::ForwardVector;
	float LeanHeight = 55.f;
	float LoadedHeight = 18.f;
	float Tight = 0.f;                       // 0 slack on the ground, 1 the legs straight
	float WantTight = 0.f;
	float Creep = 0.f;                       // cm the knots have given
	bool bHasEnds = false;
	bool bGood = false;
	bool bTied = false;
	bool bLeanable = false;
	bool bCreaked = false;
	bool bHeld = false;
	bool bOnRope = false;
};
