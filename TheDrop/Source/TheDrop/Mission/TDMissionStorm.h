// THE DROP - mission 4.4 "Storm" in its one level: the passage of 4.2 once more, against the water, and what is left of the bank. The rules are TDMission44 and TDHaul44, the passage and the string
// TDSump. He does not swim here: he pulls himself along. Console: TD_M44.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDHaul44.h"
#include "Mission/TDMission44.h"
#include "Mission/TDMissionStage.h"
#include "Mission/TDSump.h"
#include "TDMissionStorm.generated.h"

class ALight;
class ATDMissionSpot;
class ATDPerson;
class UAnimSequence;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UPostProcessComponent;
class UStaticMeshComponent;

UCLASS()
class THEDROP_API ATDMissionStorm : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionStorm();

	virtual void Tick(float DeltaSeconds) override;

	// ---- Lena
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<ATDPerson> Lena;                       // on the bank
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<ATDPerson> Diver;                      // the same with everything on; her loops have their origin in her chest
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> Floats;
	UPROPERTY(EditAnywhere, Category="Lena") FVector LenaAt = FVector(-6.9, 1.2, 0.50);
	UPROPERTY(EditAnywhere, Category="Lena") float LenaYaw = -40.f;

	// ---- the bank
	UPROPERTY(EditAnywhere, Category="Bank") TObjectPtr<ATDMissionSpot> PhoneSpot;
	UPROPERTY(EditAnywhere, Category="Bank") TObjectPtr<ATDMissionSpot> WayOut;
	UPROPERTY(EditAnywhere, Category="Bank") TArray<TObjectPtr<ATDMissionSpot>> ThingSpots;     // in the order of the rules
	UPROPERTY(EditAnywhere, Category="Bank") TArray<TObjectPtr<AActor>> ThingMeshes;
	UPROPERTY(EditAnywhere, Category="Bank") TObjectPtr<AActor> Haversack;                     // what he puts them in
	UPROPERTY(EditAnywhere, Category="Bank") TArray<TObjectPtr<AActor>> Afloat;                // bags
	UPROPERTY(EditAnywhere, Category="Bank") TArray<TObjectPtr<AActor>> Flood;                 // the water, which rises
	UPROPERTY(EditAnywhere, Category="Bank") TObjectPtr<ALight> CampLight;                     // on its stone, under water
	UPROPERTY(EditAnywhere, Category="Bank") FVector LampAt = FVector(-0.45, -1.15, 0.30);
	UPROPERTY(EditAnywhere, Category="Bank") float CampCandela = 420.f;
	UPROPERTY(EditAnywhere, Category="Bank") float FloodAt = 0.45f;                            // m over where it stood in 4.2
	UPROPERTY(EditAnywhere, Category="Bank") float FloodTo = 0.60f;
	UPROPERTY(EditAnywhere, Category="Bank") FVector ComesOutAt = FVector(-5.9, -0.3, 0.42);   // his feet

	// ---- the water
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<UMaterialInterface> WaterLook;
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<UMaterialInterface> OldString;
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<UMaterialInterface> NewString;
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<UMaterialInterface> SmudgeLook;       // a light behind a lot of mud
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<UMaterialInterface> GlowLook;         // the same from above, on the water
	UPROPERTY(EditAnywhere, Category="Water") TObjectPtr<AActor> Motes;
	UPROPERTY(EditAnywhere, Category="Water") TArray<TObjectPtr<AActor>> OnlyDry;
	UPROPERTY(EditAnywhere, Category="Water") float LampEV = 4.8f;
	UPROPERTY(EditAnywhere, Category="Water") float DarkEV = 0.2f;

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
	using EStep = TD::Mission::Storm44::Step;

	enum class EBody : uint8
	{
		Floats,      // in the lake
		Dives,       // under, to the string
		Hauls,
		Emerges,     // out of the pool, up what is left of the bank
		Stands
	};

	struct FKeys { bool bPull = false, bHold = false, bUse = false; };

	void Act(const TD::Mission::Storm44::Cue& Cue, ATDCharacter* Who);
	void ReadKeys(ATDCharacter* Who);
	void Becomes(EBody Next, ATDCharacter* Who);
	void TickBody(float DeltaSeconds, ATDCharacter* Who);
	void TickHaul(float DeltaSeconds, ATDCharacter* Who);
	void TickHands(ATDCharacter* Who);
	void TickString(float DeltaSeconds);
	void TickWater(float DeltaSeconds, ATDCharacter* Who);
	void TickBank(float DeltaSeconds, const ATDCharacter* Who);
	void TickHer();
	void TickSounds(float DeltaSeconds, const ATDCharacter* Who);
	void Dresses();
	void Eyes(ATDCharacter* Who, const FVector& Metres) const;
	void Rumble(float Strength, float Seconds) const;
	double TieBehind(double L) const;                                  // the next place on the lake's side where it is tied off
	FVector On(double L, double Aside, double Up_) const;              // beside the string, m
	bool IsUnder() const { return (Body == EBody::Hauls || Body == EBody::Dives || Body == EBody::Emerges) && EyeZ < FloodNow; }
	static FVector To(const TD::Sump::Vec3& V) { return FVector(V.X, V.Y, V.Z); }

	TD::Mission::Storm44::Mission Logic;
	TD::Mission::Storm44::Input In;
	EStep LastStep = EStep::Lake;
	TUniquePtr<TD::Sump::Tube> Rock;
	TUniquePtr<TD::Sump::Guideline> String;
	TD::Haul44::River River;
	TD::Haul44::Hauler Arms;
	TD::Sump::Loop Air;

	EBody Body = EBody::Floats;
	FKeys Keys, Script;
	bool bPressed = false, bDown = false, bMayUnder = false, bRings = false, bSpread = false, bRope = false, bDressed = false, bWasHum = false, bHeldOn = false, bLampOut = false, bBreathesIn = false;
	FVector EyeFrom = FVector::ZeroVector;
	float BodyFor = 0.f, Bob = 0.f, Shakes = 0.f, HeldFor = 0.f, StringIn = 0.f, BreathFor = 0.f, HeartIn = 0.f, RingIn = 0.f, Lit = 0.f, EyesEV = 4.8f, BurnIn = 0.f, CutTo = -1.f;
	double EyeZ = 0.3, FloodNow = 0.0;
	TWeakObjectPtr<UAnimSequence> Posed;
	TArray<FVector> ThingHomes, FloatHomes, FloodHomes;

	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> OldLine;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> NewLine;
	UPROPERTY(Transient) TObjectPtr<UPostProcessComponent> Under;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Small;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Smudge;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> GlowOnTop;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Look;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> MotesLook;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SmudgeNow;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> GlowNow;
};
