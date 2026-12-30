// THE DROP - drawing a rope that isn't the climber's own: the legs of an anchor, a tail hanging from a fist, a knot.
// The same chain of thin cylinders UTDRopeComponent draws the main rope with, laid along a line of points.
#pragma once

#include "CoreMinimal.h"

class AActor;
class UWorld;
class UInstancedStaticMeshComponent;
class UStaticMeshComponent;

namespace TDRopeVisual
{
	// A component that holds rope pieces in world space, whatever its owner does. No collision.
	THEDROP_API UInstancedStaticMeshComponent* Make(AActor* Owner, FName Name);

	// The pieces of a rope along Points (world), added to Out. Neighbours overlap, so bends show no gaps.
	THEDROP_API void AddRope(const TArray<FVector>& Points, double DiameterCm, TArray<FTransform>& Out);

	// The two strands of a figure-eight on a bight (world), as it is tied: in Frame X runs through the knot from the end where the rope leaves it to the loop,
	// Y lies across it. Size 1 is pulled tight, 11 cm from end to end. Of the way through it only the first Share is there: that is how it is threaded.
	THEDROP_API void Eight(const FTransform& Frame, double Size, double Share, double DiameterCm, TArray<FVector>& A, TArray<FVector>& B);

	// The whole knot round At, its standing part leaving along Dir and, with bEnd, the short end of the rope beside that.
	THEDROP_API void AddKnot(const FVector& At, const FVector& Dir, double DiameterCm, TArray<FTransform>& Out, bool bEnd = true);

	// Rope a little too long for its way down from From to To: it hangs past it, turns in a bend as wide as a stiff rope makes it, and comes back up. Side: to which
	// side of To it does that.
	THEDROP_API void Slack(const FVector& From, const FVector& To, double Length, const FVector& Side, TArray<FVector>& Out);

	// The figure-eight that ties a rope to a karabiner whose far end is at Steel (world) and points along Out: the knot is cut into the rope that
	// starts there, and its loop goes round the steel.
	THEDROP_API void TieIn(FVector Steel, const FVector& Out, TArray<FVector>& Rope, double DiameterCm, TArray<FTransform>& Pieces, bool bEnd = true);

	// The game's own steel karabiner, 12 cm long, with its gate and sleeve, on Parent. At (world) is its near end, and it runs along that X, flat in
	// that X and Y. Nothing collides with it.
	THEDROP_API UStaticMeshComponent* Karabiner(AActor* Owner, USceneComponent* Parent, const FTransform& At);
	// The eye of a bolt's hanger near a place, where a karabiner hangs in it: where its steel lies when it is pulled down (the near end is half a
	// centimetre beyond that), the way through the hole, which is how the karabiner lies across, and the way out of the rock. False if none of the
	// game's hangers is there.
	THEDROP_API bool EyeNear(UWorld* World, const FVector& Place, double WithinCm, FVector& Steel, FVector& Through, FVector& Out);
	// Where such a component has to be for its near end to be there, running Along and lying flat in Along and Across. From end to end it is 11.9 cm.
	THEDROP_API FTransform KarabinerAt(const FVector& NearEnd, const FVector& Along, const FVector& Across);

	// Shows exactly these pieces. bMoves: call it every frame with the same pieces in the same order, and the picture learns how each of
	// them flies. Without that a rope that falls leaves all its earlier places standing in the air. The first Still of them hang where they are.
	THEDROP_API void Show(UInstancedStaticMeshComponent* On, const TArray<FTransform>& Pieces, bool bMoves = false, int32 Still = 0);
}
