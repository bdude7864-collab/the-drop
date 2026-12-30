// THE DROP - the map table of the Rim Base: whoever uses it looks straight down on the field plan (UI/STDPlanTable) and fills it in (Mission/TDPlanDesk). When he
// signs it, whoever is standing there says what is wrong with it, or signs as well. What was agreed is kept in the save, and he can look at it again.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPlanDesk.h"
#include "TDPlanTable.generated.h"

class STDPlanTable;
class UTexture2D;
class USoundBase;

DECLARE_MULTICAST_DELEGATE_OneParam(FTDPlanAsked, int32 /*Faults*/);

UCLASS()
class THEDROP_API ATDPlanTable : public ATDMissionSpot
{
	GENERATED_BODY()

public:
	ATDPlanTable();

	// The table from above, with the empty sheet on it
	UPROPERTY(EditAnywhere, Category="Plan")
	TObjectPtr<UTexture2D> Picture;

	TD::Mission::Plan::Desk Desk;
	FTDPlanAsked OnAsked;

	bool IsOpen() const { return Screen.IsValid(); }
	bool IsAgreed() const { return bAgreed; }
	void Open(ATDCharacter* Who);
	void Close();
	void Press(const FKey& Key);
	// Fills in a plan that holds, with the same keys (TD_Plan solve, and the script player)
	void Solve();

	virtual void Interact(ATDCharacter* Who) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void Refresh();
	void Ask();
	void Scratch(float Loud = 0.5f);

	TSharedPtr<STDPlanTable> Screen;
	TWeakObjectPtr<ATDCharacter> User;
	UPROPERTY(Transient)
	TArray<TObjectPtr<USoundBase>> Strokes;
	bool bAgreed = false;
	bool bPad = false;
	float SaidFor = 0.f;           // s that the remark stays
	float SignedFor = -1.f;        // s since he has signed
	float OpenFor = 0.f;
	int32 Names = 0;
};
