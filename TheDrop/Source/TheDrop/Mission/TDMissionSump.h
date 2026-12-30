// THE DROP - mission 4.2 "The Sump" in its one level: the bank where the river goes under, and the flooded passage behind it. The rules are TDMission42 and TDSump: they say where he is while
// he swims, this actor moves him there, and draws what he sees, hears and holds. Console: TD_M42.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDMission42.h"
#include "Mission/TDMissionStage.h"
#include "Mission/TDSump.h"
#include "TDMissionSump.generated.h"

class ALight;
class ATDMissionSpot;
class ATDPerson;
class UAnimSequence;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UPostProcessComponent;
class USpotLightComponent;
class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDMissionSump : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionSump();

	virtual void Tick(float DeltaSeconds) override;

	// ---- who goes with him
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<ATDPerson> Lena;                       // on the bank, in her suit
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<ATDPerson> Diver;                      // the same with everything on; its loops have their origin in her chest
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> Fins;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> Glides;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> Trouble;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> Facing;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> Floats;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> Kneels;
	UPROPERTY(EditAnywhere, Category="Lena") FVector LenaKneels = FVector(-0.15, 0.78, 0.02);
	UPROPERTY(EditAnywhere, Category="Lena") float LenaKneelsYaw = -162.f;                     // she looks to her right then
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<AActor> Slate;

	// ---- the bank
	UPROPERTY(EditAnywhere, Category="Bank") TObjectPtr<ATDMissionSpot> StoneSpot;
	UPROPERTY(EditAnywhere, Category="Bank") TObjectPtr<ATDMissionSpot> EdgeSpot;
	UPROPERTY(EditAnywhere, Category="Bank") TObjectPtr<ATDMissionSpot> WaterSpot;
	UPROPERTY(EditAnywhere, Category="Bank") TObjectPtr<AActor> CampLamp;                      // not there until he has put it down
	UPROPERTY(EditAnywhere, Category="Bank") TObjectPtr<ALight> CampLight;
	UPROPERTY(EditAnywhere, Category="Bank") float CampCandela = 60.f;
	UPROPERTY(EditAnywhere, Category="Bank") FVector StartAt = FVector(-5.2, -0.4, 0.4);
	UPROPERTY(EditAnywhere, Category="Bank") FVector EdgeAt = FVector(-0.55, -0.25, 0.05);
	UPROPERTY(EditAnywhere, Category="Bank") TArray<TObjectPtr<AActor>> Shrimps;

	// ---- the water
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<UMaterialInterface> WaterLook;        // what is between his eyes and the world, a post process
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<UMaterialInterface> OldString;
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<UMaterialInterface> NewString;
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<AActor> Motes;                        // goes along with his eyes
	UPROPERTY(EditAnywhere, Category="Water") TArray<TObjectPtr<AActor>> OnlyDry;              // what is not drawn while he is under
	UPROPERTY(EditAnywhere, Category="Water") float LampEV = 4.8f;                             // what his eyes are set to in the light of his lamp
	UPROPERTY(EditAnywhere, Category="Water") float DarkEV = 0.2f;                             // and after a few seconds without it

protected:
	virtual void BeginPlay() override;
	virtual void Bound(ATDCharacter* Who) override;
	virtual void TickStage(float DeltaSeconds, ATDCharacter* Who) override;
	virtual void HandleSpot(ATDMissionSpot* Spot) override;
	virtual FString Tells() const override;
	virtual bool GoesTo(const FString& Step, ATDCharacter* Who) override;
	virtual int32 AutoFrom(const TArray<FString>& Words) override;
	virtual void TickAuto(float DeltaSeconds, ATDCharacter* Who) override;

private:
	using EStep = TD::Mission::Sump42::Step;
	using EThing = TD::Mission::Sump42::Thing;

	enum class EBody : uint8
	{
		Stands,      // on his feet
		Kneels,      // his eyes go down to the water, and into it
		Rises,       // and up again
		Enters,      // into it with all of him
		Swims,
		Hangs,       // upright in it, in front of somebody
		Surfaces,
		Floats
	};

	struct FKeys
	{
		float Ahead = 0.f, Aside = 0.f, Rise = 0.f;
		bool bUse = false, bHeld = false, bPast = false, bClip = false, bCall = false, bLetGo = false;
	};

	void Act(const TD::Mission::Sump42::Cue& Cue, ATDCharacter* Who);
	void OpenSpots();
	void ReadKeys(ATDCharacter* Who);
	void Becomes(EBody Next, ATDCharacter* Who);
	void TickBody(float DeltaSeconds, ATDCharacter* Who);
	void TickSwim(float DeltaSeconds, ATDCharacter* Who);
	void Feels(const TD::Sump::Felt& What, ATDCharacter* Who);
	void Reaches(ATDCharacter* Who);                                   // his hand goes to what hangs on him
	void TickLoop(float DeltaSeconds, const ATDCharacter* Who);
	void TickHands(ATDCharacter* Who);
	void TickWorn(float DeltaSeconds, const ATDCharacter* Who);
	void TickDiver(float DeltaSeconds, const ATDCharacter* Who);
	void TickString(float DeltaSeconds);
	void TickWater(float DeltaSeconds, ATDCharacter* Who);
	void TickSounds(float DeltaSeconds);
	void TickShrimps();
	void PutsOn(bool bOn);
	void Eyes(ATDCharacter* Who, const FVector& Metres) const;
	void Rumble(float Strength, float Seconds) const;
	void Dresses();                                                    // what they wear besides their clothes
	void Poses(UAnimSequence* Loop, float Rate = 1.f);
	void PlacesDiver(const FVector& Chest, const FRotator& Turn, float Speed = 0.f);      // Speed 0: at once
	FVector OnTheLine(double S) const;                                 // her chest, when her left hand is on it
	bool IsUnder() const { return Body == EBody::Swims || Body == EBody::Hangs || (Body == EBody::Kneels && EyeZ < 0.0) || ((Body == EBody::Rises || Body == EBody::Enters || Body == EBody::Surfaces) && EyeZ < 0.0); }
	double Sees() const;                                               // m
	static FVector To(const TD::Sump::Vec3& V) { return FVector(V.X, V.Y, V.Z); }
	FVector ThingAt(EThing Which) const;                               // world

	TD::Mission::Sump42::Mission Logic;
	TD::Mission::Sump42::Input In;
	EStep LastStep = EStep::Bank;
	TUniquePtr<TD::Sump::Tube> Rock;
	TUniquePtr<TD::Sump::Guideline> String;
	TUniquePtr<TD::Sump::Swimmer> He;
	TD::Sump::Loop Air;

	EBody Body = EBody::Stands;
	FKeys Keys, Script;                                                // the player's, and the automatic one's
	bool bPressed = false, bDown = false;                              // of the key he uses things with
	FVector EyeFrom = FVector::ZeroVector, StoodAt = FVector::ZeroVector;
	float BodyFor = 0.f, Bob = 0.f, Shakes = 0.f, Nudged = 0.f, HeldFor = 0.f;
	double EyeZ = 1.7, Swam = 0.0, StuckAt = 0.0;
	float StuckFor = 0.f;
	FRotator LookedAt = FRotator::ZeroRotator;
	float Turns = 0.f;                                                 // degrees a second that he looks round
	float EyesEV = 4.8f, PullYaw = 0.f;

	bool bSuit = false, bTouches = false, bHose = false, bBreathes = false, bEdge = false, bWater = false, bStone = false;
	float SuitIn = -1.f, BodyYaw = 0.f, TouchFor = -1.f, Lit = 0.f;
	EThing Touched = EThing::None;
	FTransform WornAt;                        // where TickWorn has put what hangs on his chest: his eyes go over it when he looks down
	int32 Squeezes = 0, Calls = 0;
	float SqueezeIn = 0.f, CallFor = 0.f, TieIn = -1.f, OldFor = -1.f, OldOff = 0.f, FallsFor = -1.f, KnockIn = 3.f, BreathFor = 0.f, RegIn = -1.f, HeartIn = 0.f, KickIn = 0.f;
	bool bTugs = false, bBreathesIn = false;

	double SincePumps = -1.0, SinceMud = -1.0, SinceBack = -1.0;       // s
	float MudIn = -1.f, StringIn = 0.f;
	double LastHand = 0.0, DiverS = 0.0, DiverV = 0.0, Laid = 0.0;
	bool bDiver = false, bDiverGoes = false, bDressed = false, bKnelt = false;
	FVector DiverAt = FVector::ZeroVector;
	FQuat DiverTurn = FQuat::Identity;
	int32 SlateShows = 0;
	TWeakObjectPtr<UAnimSequence> Posed;

	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Worn;             // the front of him
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Mouthpiece;               // of the bottle, in his hand
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> HerReel;                  // on her hip while she holds the slate
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> OldLine;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> NewLine;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> ReelLine;
	UPROPERTY(Transient) TObjectPtr<UPostProcessComponent> Under;
	UPROPERTY(Transient) TObjectPtr<USpotLightComponent> HerLamp;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Small;                    // at the edge of his mask: green, amber, red
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Look;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> MotesLook;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> HerPane;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Leds;

	TArray<FVector> ShrimpHomes;                                       // on the ground, world

	float AutoSide = 0.f;
};
