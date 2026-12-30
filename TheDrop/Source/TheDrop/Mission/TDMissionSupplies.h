// THE DROP - mission 4.1 "Last Supplies" in its one level: the crypt of St. Brendan's with what they could borrow on its floor, and the foot of the shaft under it. The rules are TDMission41,
// TDDive and TDWinding. Console: TD_M41.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDMission41.h"
#include "Mission/TDMissionStage.h"
#include "Mission/TDWinding.h"
#include "TDMissionSupplies.generated.h"

class ALight;
class ATDMissionSpot;
class ATDPerson;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;

UCLASS()
class THEDROP_API ATDMissionSupplies : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionSupplies();

	virtual void Tick(float DeltaSeconds) override;

	// ---- who comes down with him
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Lena;
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Priya;
	UPROPERTY(EditAnywhere, Category="Mission") FVector LenaBelow = FVector(3.7, 0.75, -118.0);
	UPROPERTY(EditAnywhere, Category="Mission") FVector PriyaBelow = FVector(3.5, -0.85, -118.0);

	// ---- the crypt
	UPROPERTY(EditAnywhere, Category="Crypt") TArray<TObjectPtr<AActor>> Kit;                  // what lies on the floor; where it stands is its place
	UPROPERTY(EditAnywhere, Category="Crypt") TArray<TObjectPtr<ATDMissionSpot>> KitSpots;     // one to each
	UPROPERTY(EditAnywhere, Category="Crypt") TArray<int32> KitIs;                             // TD::Dive::Item
	UPROPERTY(EditAnywhere, Category="Crypt") TArray<FVector> KitPlaces;                       // on the sheet, m
	UPROPERTY(EditAnywhere, Category="Crypt") TArray<float> KitYaws;                           // and which way it lies there
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<ATDMissionSpot> AskSpot;              // Lena, beside the sheet
	UPROPERTY(EditAnywhere, Category="Crypt") FVector LenaBySheet = FVector(-2.02, 0.52, 0.0);
	UPROPERTY(EditAnywhere, Category="Crypt") float LenaBySheetYaw = 184.f;
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<AActor> Drawing;                      // on the table; its material's "Drawn" goes from 0 to 1
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<AActor> PlateA;
	UPROPERTY(EditAnywhere, Category="Crypt") TObjectPtr<AActor> PlateB;
	UPROPERTY(EditAnywhere, Category="Crypt") FVector StartAt = FVector(-1.6, -3.4, 0.0);
	UPROPERTY(EditAnywhere, Category="Crypt") FVector SheetAt = FVector(-3.6, 0.0, 0.0);

	// ---- the foot of the shaft
	UPROPERTY(EditAnywhere, Category="Shaft") FVector FootAt = FVector(0.72, -0.72, -118.0);
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<AActor> LoadThree;                    // origin: the top of the loop it hangs by
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<AActor> LoadFour;
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<AActor> LoadFive;
	UPROPERTY(EditAnywhere, Category="Shaft") TArray<FVector> LoadRests;                       // where each is carried when the next one comes, m, on the floor
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<ALight> LoadLamp;                     // tied under it, so that he sees where its foot is
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<AActor> LoadGlow;                     // what one sees of that lamp
	UPROPERTY(EditAnywhere, Category="Shaft") float LoadCandela = 320.f;
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<AActor> PullHandle;
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<ATDMissionSpot> PullSpot;
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<ATDMissionSpot> HookSpot;
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<AActor> Tin;
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<ATDMissionSpot> TinSpot;
	UPROPERTY(EditAnywhere, Category="Shaft") TArray<TObjectPtr<AActor>> MouthLamps;           // round the mouth, seen from below
	UPROPERTY(EditAnywhere, Category="Shaft") TObjectPtr<ALight> MouthLight;                   // what all of them together throw down
	UPROPERTY(EditAnywhere, Category="Shaft") float MouthCandela = 8000.f;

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
	using EStep = TD::Mission::Supplies41::Step;

	void Act(const TD::Mission::Supplies41::Cue& Cue, ATDCharacter* Who);
	void OpenSpots();
	void ToFoot(ATDCharacter* Who);
	void Lay(int32 I, bool bOnSheet);
	void Comes(int32 Which);                 // the next load is on the rope: 3, 4 or 5
	void Pull();
	void Breaks();
	void LampOn(bool bOn) const;
	void TickKit(float DeltaSeconds);
	void TickLena(const ATDCharacter* Who);
	void TickLoad(float DeltaSeconds, const ATDCharacter* Who);
	void TickMouth(float DeltaSeconds);
	void TickSounds();
	AActor* Carried(int32 No) const { return No == 3 ? LoadThree.Get() : No == 4 ? LoadFour.Get() : No == 5 ? LoadFive.Get() : nullptr; }
	void Keep(const FString& What) const;

	TD::Mission::Supplies41::Mission Logic;
	TD::Mission::Supplies41::Input In;
	EStep LastStep = EStep::Empty;
	TUniquePtr<TD::Winding::Rope> On;
	TD::Winding::Onsetter Knows;             // the automatic player's
	TD::Dive::Plan Broken;

	TArray<FTransform> Homes;
	TArray<bool> bOnSheet;
	TArray<float> KitAt;                     // 0 at home, 1 on the sheet
	bool bKit = false, bBelow = false, bHandle = false, bClears = false, bGave = false, bBySheet = false, bAtHandle = false;
	int32 Which = 0, Breaking = 0;
	float DrawFor = -1.f, PullFor = -1.f, LitFor = -1.f, Leans = 0.f, CarryIn = -1.f;
	double Since = -1.0, HookUp = 0.0, HookMs = 0.0;
	FVector HangsAt = FVector::ZeroVector;   // where the loop of the load is
	TArray<float> Bells;                     // s until each is heard down here
	FVector HandleHome = FVector::ZeroVector;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Wet;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Line;
	int32 AutoTry = 0;
	float HeldFor = 0.f;
};
