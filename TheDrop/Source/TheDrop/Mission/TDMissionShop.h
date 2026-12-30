// THE DROP - mission 1.7 "The Corner Shop" in a level: down the street that fell in one piece, through the water, into Mr Okafor's shop, and out with him.
// What comes when is decided by Mission/TDMission17 (plain logic, tested without the engine); this actor tells it what has happened and does what it says.
// The shop stands tilted: everything that moves in it moves along ShopFrame. Placed by unreal/Python/td_ue_cornershop.py.
// Console: TD_M17 step | goto <step> | auto [quit] [from <stage>].
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mission/TDMission17.h"
#include "TDMissionShop.generated.h"

class ATDCharacter;
class ATDMissionSpot;
class ATDPerson;
class ATDSqueeze;
class ATDWadeZone;
class UAnimSequence;
class UAudioComponent;
class UMaterialParameterCollection;
class UMaterialInterface;
class USoundAttenuation;
class USoundBase;
class USpotLightComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UTDTalkComponent;

UCLASS()
class THEDROP_API ATDMissionShop : public AActor
{
	GENERATED_BODY()

public:
	ATDMissionShop();

	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDPerson> Okafor;

	// What he does when he is up, and what he does again when he hangs in the harness (what he does at first is his own Idle).
	UPROPERTY(EditAnywhere, Category="Mission")
	TSoftObjectPtr<UAnimSequence> StandLoop;
	UPROPERTY(EditAnywhere, Category="Mission")
	TSoftObjectPtr<UAnimSequence> HangLoop;

	// His torch: its mesh, how it lies in his right hand (on the bone hand_r), and where its light comes out (the mesh's own frame, along +X).
	UPROPERTY(EditAnywhere, Category="Mission")
	TSoftObjectPtr<UStaticMesh> TorchMesh;
	UPROPERTY(EditAnywhere, Category="Mission")
	FTransform TorchOnHand;
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector TorchLens = FVector(10.0, 0.0, 0.0);

	// The water in the street and in the shop, and the planes one sees of it.
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDWadeZone> Water;
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> WaterPlanes;
	// What floats on it.
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> Floats;
	UPROPERTY(EditAnywhere, Category="Mission", meta=(Units="s"))
	float RiseSeconds = 45.f;
	// What floats in the cellar: that water has nowhere to go.
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> FloatsBelow;
	// The shop's materials wet themselves by the vector parameter Water (x: the height of this water, y: the cellar's).
	UPROPERTY(EditAnywhere, Category="Mission")
	TSoftObjectPtr<UMaterialParameterCollection> WetBy;

	// Under the shutter, and down the hatch.
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDSqueeze> Under;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDSqueeze> Steps;

	// In the order they are used.
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> Lift;
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<ATDMissionSpot>> Frozen;
	// What each of them takes out, and where it is put down (the level's space).
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> FrozenThings;
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<FTransform> FrozenOut;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> Shove;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> OpenHatch;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> TakeBox;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> ClipHim;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<ATDMissionSpot> ClipSelf;

	// The shop's own frame: X into it, Z up from its floor; it leans back.
	UPROPERTY(EditAnywhere, Category="Mission")
	FTransform ShopFrame;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> Shutter;
	UPROPERTY(EditAnywhere, Category="Mission", meta=(Units="cm"))
	float ShutterUp = 125.f;
	/** Lamps and glowing tubes behind the shutter: dark as long as it is shut. */
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<TObjectPtr<AActor>> Indoors;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> Bell;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> Freezer;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> FreezerLid;
	// How far it slides towards the front, and how its lid turns when it is open (its own frame).
	UPROPERTY(EditAnywhere, Category="Mission", meta=(Units="cm"))
	float SlidesBy = 150.f;
	UPROPERTY(EditAnywhere, Category="Mission")
	FRotator LidOpen = FRotator(0.0, 0.0, 78.0);
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> Hatch;
	UPROPERTY(EditAnywhere, Category="Mission")
	FRotator HatchOpen = FRotator(-104.0, 0.0, 0.0);
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> Box;
	UPROPERTY(EditAnywhere, Category="Mission")
	TObjectPtr<AActor> Phone;
	UPROPERTY(EditAnywhere, Category="Mission")
	TSoftObjectPtr<UMaterialInterface> PhoneOn;

	// Places, all on the ground: where he comes up in the shop and outside, where the winch line and Eli's own rope hang, where the box is put down,
	// where the lines come from, and where on the water something can move.
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector UpAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector OutAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector LineAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector OwnAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector BoxAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission", meta=(Units="cm"))
	float RimZ = -20.f;
	UPROPERTY(EditAnywhere, Category="Mission")
	TArray<FVector2D> RingPlaces;
	// The middle of the road at its upper end, and down along it.
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector StreetAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Mission")
	FVector StreetAlong = FVector::ForwardVector;

	void Command(const TArray<FString>& Args);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	using EStep = TD::Mission::CornerShop::Step;

	// Something that goes from one place to another.
	struct FMove
	{
		float Now = 0.f;       // 0 to 1
		float Want = 0.f;
		float Seconds = 1.f;
		bool Tick(float DeltaSeconds);      // true in the tick in which it arrives
	};

	void BindTo(ATDCharacter* Who);
	void HandleOutcome(FName Outcome, AActor* With);
	void HandleSpot(ATDMissionSpot* Spot);
	void HandleHold(ATDMissionSpot* Spot, float Progress01);
	void HandleShutter(bool bThroughIn);
	void HandleSteps(bool bThroughIn);
	void Act(const TD::Mission::CornerShop::Cue& Cue, ATDCharacter* Who);
	void SwitchSpots();
	void TickShop(float DeltaSeconds);
	void TickWater(float DeltaSeconds);
	void WetTheShop();
	void LightIndoors(bool bLit);
	bool bIndoorsLit = true;
	void KeepRainOut(bool bInside);
	void TickBox(float DeltaSeconds, ATDCharacter* Who);
	void TickHim(float DeltaSeconds, ATDCharacter* Who);
	void TickLines(ATDCharacter* Who);
	void TakeTheBox(ATDCharacter* Who);
	void LeaveTheBox(ATDCharacter* Who);
	void GetUp();
	void ComeAlong(const FVector& Feet, const FVector& Looks);
	void PlaceSpanning(UStaticMeshComponent* Rope, const FVector& A, const FVector& B, float Thick) const;
	FVector InShop(double X, double Y, double Z) const { return ShopFrame.TransformPosition(FVector(X, -Y, Z)); }      // Blender's left is Unreal's -Y
	double StreetMetres(const FVector& At) const;
	double WaterMetres() const;
	void Sound(const TCHAR* What, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	void Sound2D(const TCHAR* What, float Loud = 1.f);
	bool ComeTo(ATDCharacter* Who);
	bool IsUsingPad() const;

	void AutoShot(const TCHAR* What);
	void AutoLook(ATDCharacter* Who, const FVector& At) const;
	void AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt) const;
	void AutoNext(float Wait) { ++AutoStage; AutoWait = Wait; AutoClock = 0.f; AutoLeg = 0; }
	void TickAuto(float DeltaSeconds, ATDCharacter* Who);

	UPROPERTY(VisibleAnywhere, Category="Mission")
	TObjectPtr<UStaticMeshComponent> Torch;
	UPROPERTY(VisibleAnywhere, Category="Mission")
	TObjectPtr<USpotLightComponent> Beam;
	UPROPERTY(VisibleAnywhere, Category="Mission")
	TObjectPtr<USpotLightComponent> Spill;
	UPROPERTY(VisibleAnywhere, Category="Mission")
	TObjectPtr<UStaticMeshComponent> WinchLine;
	UPROPERTY(VisibleAnywhere, Category="Mission")
	TObjectPtr<UStaticMeshComponent> OwnLine;
	UPROPERTY(VisibleAnywhere, Category="Mission")
	TObjectPtr<UStaticMeshComponent> BoxCord;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<USoundBase>> Sounds;
	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Fade;
	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Winch;

	TD::Mission::CornerShop::Mission Logic;
	EStep LastStep = EStep::Ring;
	bool bStarted = false;

	TWeakObjectPtr<ATDCharacter> BoundTo;
	TWeakObjectPtr<UTDTalkComponent> BoundTalk;

	bool bLifted = false, bInShop = false, bShoved = false, bHatch = false, bInCellar = false, bAsked = false, bBox = false, bOut = false, bClipped = false, bEnded = false, bUp = false, bSelf = false;
	bool bCalls = false, bCarries = false, bBuzzes = false;
	int32 Taken = 0;

	FMove ShutterMove, LidMove, HatchMove;
	FVector ShutterBase = FVector::ZeroVector, FreezerBase = FVector::ZeroVector, LidBase = FVector::ZeroVector, LidOffset = FVector::ZeroVector;
	FQuat HatchBase = FQuat::Identity, LidTurn = FQuat::Identity, BellBase = FQuat::Identity;
	double Slid = 0.0, SlideSpeed = 0.0;
	float BellFor = -1.f, BellLoud = 1.f;
	double SurfaceBase = 0.0, Rises = 0.0, Risen = 0.0;
	TArray<FVector> FloatBase, BelowBase;
	TArray<TWeakObjectPtr<AActor>> Rain;      // the drops one sees: their map of the roofs was made before a shop stood down here
	bool bRainOut = false;
	int32 RingsLeft = 0;
	float RingIn = 0.f, BuzzIn = 0.f, RippleIn = 0.f;
	int32 RipplesSeen = 0;
	FVector WakeFrom = FVector::ZeroVector, WakeTo = FVector::ZeroVector;      // it goes on under the water from there to there
	float WakeFor = -1.f;
	float CrateDown = 0.f;
	float ComesIn = -1.f;                 // s until he has come up behind Eli
	float ComesInFor = 0.f;
	bool bToLine = false;
	bool bTorch = false, bStands = false;
	FVector BeamAt = FVector::ZeroVector;      // what it lights now, smoothed
	FVector RingAt = FVector::ZeroVector;
	float LooksFor = 0.f;
	FVector Goes = FVector::ZeroVector;         // where Eli was going last: he stands still to look round, and the light stays on the way
	double Height = 0.0, HoistSpeed = 0.0, HangYaw = 0.0;
	float HoistFor = -1.f, HoistWait = 0.f;
	FVector BoxBase = FVector::ZeroVector;

	FString LastPrompt;
	float HomeIn = 0.f;

	bool bAuto = false, bQuits = false;
	int32 AutoStage = 0, AutoShots = 0, ShotStage = -1, AutoGoal = 0, AutoLeg = 0;
	float AutoWait = 0.f, AutoClock = 0.f, AutoGoalAt = 0.f;
};
