// THE DROP - a gap one climbs through where nobody can walk: the back window of a bus, a hole in a wall. There is a place to stand on either
// side and a way for the eyes between them; whoever uses it is taken along that way with his head down, feet first onto the ground on the
// other side. Everything is in this actor's own frame, so it can hang on something that moves (attach it to the bus).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/TDInteractable.h"
#include "TDSqueeze.generated.h"

class ATDBreakableGlass;
class ATDCharacter;
class UBoxComponent;
class USceneComponent;
class USoundBase;

DECLARE_MULTICAST_DELEGATE_OneParam(FTDSqueezed, bool /*bIn*/);

UCLASS()
class THEDROP_API ATDSqueeze : public AActor, public ITDInteractable
{
	GENERATED_BODY()

public:
	ATDSqueeze();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	// Where the feet stand outside and inside (this actor's frame, cm).
	UPROPERTY(EditAnywhere, Category="Squeeze", meta=(MakeEditWidget))
	FVector OutsideFeet = FVector(-80.f, 0.f, 0.f);

	UPROPERTY(EditAnywhere, Category="Squeeze", meta=(MakeEditWidget))
	FVector InsideFeet = FVector(80.f, 0.f, 0.f);

	// Where the eyes go between the two, from outside to inside: at least the middle of the gap.
	UPROPERTY(EditAnywhere, Category="Squeeze", meta=(MakeEditWidget))
	TArray<FVector> Eyes;

	// The box one looks at to use it, round the gap.
	UPROPERTY(EditAnywhere, Category="Squeeze")
	FVector BoxHalf = FVector(25.f, 60.f, 35.f);

	UPROPERTY(EditAnywhere, Category="Squeeze", meta=(ClampMin="0.5", Units="s"))
	float Seconds = 2.4f;

	UPROPERTY(EditAnywhere, Category="Squeeze")
	FText GapName;

	// Set: the two are the ends of one crawl through the dark, wherever they stand in the level. He goes along the eyes of the one he uses, into
	// the black, and comes out along those of the other to its OutsideFeet. InsideFeet only says which way he looks.
	UPROPERTY(EditAnywhere, Category="Squeeze")
	TObjectPtr<ATDSqueeze> Other;

	// Shut for as long as this pane is whole: then the first use, held, knocks it out.
	UPROPERTY(EditAnywhere, Category="Squeeze")
	TObjectPtr<ATDBreakableGlass> Pane;

	UPROPERTY(EditAnywhere, Category="Squeeze", meta=(ClampMin="0", Units="s"))
	float BreakSeconds = 2.f;

	UPROPERTY(EditAnywhere, Category="Squeeze")
	bool bOpen = true;

	// Somebody is through: in, or out again.
	FTDSqueezed OnThrough;
	// The pane is out.
	FSimpleMulticastDelegate OnBroken;

	bool CanUse() const { return bOpen && !IsBusy() && !IsPaneWhole(); }
	bool IsPaneWhole() const;
	bool IsBusy() const { return Mover.IsValid(); }
	// Where he stands outside, in the level: the ground there stays where it is, though the thing with the gap in it may slide.
	FVector GetOutsideFeet() const { return HasActorBegunPlay() ? OutsideWorld : GetActorTransform().TransformPosition(OutsideFeet); }

	// ITDInteractable
	virtual FText GetInteractVerb() const override;
	virtual FText GetInteractName() const override;
	virtual float GetInteractHoldSeconds() const override { return IsPaneWhole() ? BreakSeconds : 0.f; }
	virtual bool InteractUsesRigPose() const override { return true; }
	virtual void Interact(ATDCharacter* Who) override;

protected:
	virtual void BeginPlay() override;

private:
	bool IsOutside(const ATDCharacter* Who) const;
	void TickCrawl(ATDCharacter* Who);
	FVector CrawlEye(const ATDCharacter* Who, float Share) const;      // world: 0 where he stands, 1 as far in as this end goes
	FVector EyeAt(float Alpha) const;
	void Land();

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(Transient)
	TObjectPtr<UBoxComponent> Box;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> Rustle;

	TWeakObjectPtr<ATDCharacter> Mover;
	FVector OutsideNow() const { return GetActorTransform().InverseTransformPosition(GetOutsideFeet()); }
	FVector OutsideWorld = FVector::ZeroVector;
	FVector From = FVector::ZeroVector;      // his eyes when he began, in this actor's frame
	float Time = 0.f;
	bool bIn = true;
	bool bRustled = false;
};
