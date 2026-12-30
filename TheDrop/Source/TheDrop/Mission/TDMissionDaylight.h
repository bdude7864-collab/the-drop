// THE DROP - mission 4.6 "Daylight" in the game: the cellar in which Mr Lyle writes down what lies on the table, and the edge, in March. What is said when is TDMission46; what follows from the four
// things is TDDaylight. Console: TD_M46 step | goto <step> | auto [full|partial|minimal] [quit]
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDMission46.h"
#include "Mission/TDMissionStage.h"
#include "Mission/TDRecord.h"
#include "TDMissionDaylight.generated.h"

class ACameraActor;
class ALight;
class UAnimSequence;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UTexture2D;

UCLASS()
class THEDROP_API ATDMissionDaylight : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionDaylight();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, Category="Mission") bool bEdge = false;                            // the second place

	// ---- the cellar
	UPROPERTY(EditAnywhere, Category="Cellar") TObjectPtr<ATDPerson> Lyle;
	UPROPERTY(EditAnywhere, Category="Cellar") TObjectPtr<ATDPerson> Carrick;
	UPROPERTY(EditAnywhere, Category="Cellar") TArray<TObjectPtr<ATDPerson>> Others;            // they look where everybody looks
	UPROPERTY(EditAnywhere, Category="Cellar") TArray<TObjectPtr<ATDMissionSpot>> ProofSpots;   // page, ring, plate, record: their places on the table
	UPROPERTY(EditAnywhere, Category="Cellar") TArray<TObjectPtr<AActor>> Proofs;               // and they themselves; the last one has a slot "Glass"
	UPROPERTY(EditAnywhere, Category="Cellar") TObjectPtr<UMaterialInterface> GlassLook;
	UPROPERTY(EditAnywhere, Category="Cellar") FVector StairsAt = FVector(5.2, -1.0, 0.0);      // where somebody goes who would like to ring somebody

	// ---- the edge
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ATDPerson> Lena;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<UAnimSequence> LoopGoes;                // down a rope
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ATDMissionSpot> BoltSpot;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<AActor> FirstBolt;                      // with its tag; not there yet
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ATDMissionSpot> LampSpot;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ALight> AnchorLamp;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<AActor> Star;                           // her lamp, far down
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<AActor>> OnlyCharged;            // what stands there only in one of the three
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<AActor>> OnlySued;
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<AActor>> OnlyDelayed;
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<AActor>> NotCharged;             // Carrick's fence
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<AActor>> NotDelayed;             // the people
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<AActor>> Day;                    // sun, sky, fog: out for the last picture
	UPROPERTY(EditAnywhere, Category="Edge") TArray<TObjectPtr<AActor>> NightSky;               // and what is there instead
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<ACameraActor> LastView;
	UPROPERTY(EditAnywhere, Category="Edge") TObjectPtr<UMaterialInterface> SmallLight;
	UPROPERTY(EditAnywhere, Category="Edge") FTransform FarWall;                                // its middle at the bottom; x points at whoever looks, y across, z up
	UPROPERTY(EditAnywhere, Category="Edge") FVector RopeFrom = FVector(0.12, 0.0, -0.2);       // where hers goes over the lip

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
	using EStep = TD::Mission::Day46::Step;

	void Act(const TD::Mission::Day46::Cue& Cue, ATDCharacter* Who);
	void Recall();
	void Dresses();                                                                            // the edge: as it is in this one of the three
	void Black(float Seconds, const FString& Text);
	void AllLook(const FVector& World, float Seconds);
	void TickCellar(float DeltaSeconds, ATDCharacter* Who);
	void TickGlass(float DeltaSeconds);
	void TickEdge(float DeltaSeconds, ATDCharacter* Who);
	void TickWall(float DeltaSeconds, ATDCharacter* Who);
	void TickSounds(float DeltaSeconds, const ATDCharacter* Who);
	void Nightfall(ATDCharacter* Who);

	TD::Daylight::Brought Pack;
	TD::Mission::Day46::Mission Logic;
	TD::Mission::Day46::Input In;
	EStep LastStep = EStep::Comes;
	TUniquePtr<TD::Record::Reader> Reader;
	TD::Record::Glass Dots;
	TUniquePtr<TD::Daylight::Wall> Lights;

	float Bob = 0.f, NextIn = -1.f, RingsFor = -1.f, GoesFor = -1.f, WallFor = -1.f, GlassIn = 0.f, PenIn = 3.f, DuskIn = -1.f, WantsDay = 531.f;
	bool bMayBolt = false, bMayClip = false, bDark = false, bWasRope = false;
	double ReadsAt = 545.0;

	UPROPERTY(Transient) TObjectPtr<UTexture2D> GlassMap;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Glass;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Small;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Glows;
	float DrillFor = 0.f;                    // s that he has been drilling
	float LampAtNight = 0.f;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Line;
};
