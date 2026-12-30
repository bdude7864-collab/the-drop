// THE DROP - a room that tilts, for a cutscene. Its walls and everything screwed to them (actor tag Cut_Room) turn about an axis like one
// piece; what only stands in it (Cut_Loose) is left to gravity, and slides, topples and breaks; cupboard doors (Cut_Door) swing on their
// hinges; the lamp (Cut_Lamp) goes on hanging plumb from its hook and swings; the water in the glasses (Cut_Water) trembles.
// It takes the place of the actor Cut_Root when the level starts: that is where the axis runs, along its X. unreal/Python/td_ue_kitchen_set.py
// builds the room there is.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDCutRoom.generated.h"

class ULightComponent;
class UMaterialInstanceDynamic;
class UPrimitiveComponent;
class USoundBase;

UCLASS()
class THEDROP_API ATDCutRoom : public AActor
{
	GENERATED_BODY()

public:
	ATDCutRoom();

	// Sounds by what a thing is made of (its second tag: China, Glass, Metal, Wood, Soft), played when it hits something
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Room")
	TMap<FName, TObjectPtr<USoundBase>> Knocks;

	// What China and Glass sound like when they break
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Room")
	TMap<FName, TObjectPtr<USoundBase>> Breaks;

	// How hard china has to land to break, cm/s
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Room")
	float BreakSpeed = 330.f;

	// How long the lamp's cable is, cm
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Room")
	float Cable = 110.f;

	// How far a cupboard door opens, and the tilt at which its catch lets go, degrees
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Room")
	float DoorOpens = 112.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Room")
	float DoorHolds = 5.f;

	// To so many degrees in Seconds. bFalls: faster and faster, and stopped hard; otherwise softly.
	void Tilt(float ToDegrees, float Seconds, bool bFalls);
	void SetLoose();
	void Tremble(float To, float Seconds);
	void GoDark(float Seconds);

	// Its knocks and breaks are heard: only while the picture is in the room
	bool bHeard = true;

	// Where something that stood in the upright room is now, if it takes part in the tilt by Share, 0 to 1. Worked out about the room's own axis:
	// the room may stand kilometres from the origin of the level.
	FTransform Carry(const FTransform& What, float Share) const
	{
		FTransform Part;
		Part.Blend(FTransform::Identity, GetActorTransform().GetRelativeTransform(Upright), FMath::Clamp(Share, 0.f, 1.f));
		return What.GetRelativeTransform(Upright) * Part * Upright;
	}

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	struct FDoor
	{
		TWeakObjectPtr<AActor> Actor;
		FTransform Closed;           // from the room
		FVector Reach = FVector::ZeroVector;   // from its hinge to its middle, in its own space
		float Side = 1.f;            // which way it opens
		float Angle = 0.f;
		float Speed = 0.f;
	};
	struct FLamp
	{
		TWeakObjectPtr<AActor> Actor;
		FTransform Hook;             // from the room
		FVector2D Swing = FVector2D::ZeroVector;     // out of plumb, radians, along the world's X and Y
		FVector2D Speed = FVector2D::ZeroVector;
		FVector LastAt = FVector::ZeroVector;
		FVector LastVelocity = FVector::ZeroVector;
		float Turn = 0.f;
	};
	struct FLight
	{
		TWeakObjectPtr<ULightComponent> Light;
		float Bright = 0.f;
		float Seed = 0.f;
	};

	UFUNCTION()
	void HandleHit(UPrimitiveComponent* Mine, AActor* Other, UPrimitiveComponent* OtherPart, FVector Impulse, const FHitResult& Hit);

	void Gather();
	void Shatter(AActor* Thing, const FVector& Where, const FVector& Velocity);

	UPROPERTY(VisibleAnywhere, Category = "Room")
	TObjectPtr<USceneComponent> Axis;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> Water;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> Glows;

	TArray<TWeakObjectPtr<UPrimitiveComponent>> Loose;
	TArray<TWeakObjectPtr<AActor>> Shards;
	TArray<TWeakObjectPtr<AActor>> Waters;
	TArray<FDoor> Doors;
	TArray<FLamp> Lamps;
	TArray<FLight> Lights;
	TMap<TWeakObjectPtr<UPrimitiveComponent>, float> LastKnock;
	TMap<TWeakObjectPtr<UPrimitiveComponent>, FVector> LastSpeed;

	FTransform Upright;
	float Angle = 0.f;
	float From = 0.f;
	float To = 0.f;
	float TiltSeconds = 0.f;
	float TiltAge = -1.f;
	bool bFalling = false;
	float Shudder = 0.f;             // after a hard stop
	float Trembling = 0.f;
	float TrembleFrom = 0.f;
	float TrembleTo = 0.f;
	float TrembleSeconds = 0.f;
	float TrembleAge = -1.f;
	float DarkSeconds = 0.f;
	float DarkAge = -1.f;
	float Clock = 0.f;
	int32 NextShard = 0;
	bool bLoose = false;
	float LooseAt = 0.f;
	bool bGathered = false;
};
