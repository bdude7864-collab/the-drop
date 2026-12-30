// THE DROP - story progress that outlives a session: which documents the player has found and whether they have met a
// Glim. The loading screen reads it so it never shows evidence or creature glimpses the player hasn't earned.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "TDProgressSave.generated.h"

UCLASS()
class THEDROP_API UTDProgressSave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	TArray<FString> FoundEvidence;

	UPROPERTY()
	bool bMetGlim = false;

	// Papers picked up (rows of DT_TD_Papers, "P01"..), in the order they were found.
	UPROPERTY()
	TArray<FName> FoundPapers;

	// Workbench upgrades done ("LampReflector", .. TD::Craft::Upgrades()).
	UPROPERTY()
	TArray<FName> Upgrades;

	// The last camp you reached (Camp/TDCamp): its level, name and where you come to there. Empty: no camp yet.
	UPROPERTY()
	FString CampLevel;

	UPROPERTY()
	FString CampName;

	UPROPERTY()
	FTransform CampWake;

	// The pistol, once found (Gear/TDPistolComponent).
	UPROPERTY()
	bool bHasPistol = false;

	// The last mission whose level started ("M11", "M12", .. Mission/TDMissionRow). None: none yet, or a save from
	// before the missions followed each other.
	UPROPERTY()
	FName Mission;

	// What he has done that somebody will remember later ("CarrickSawTag", "FoundStick", .. UTDGameInstance::Remember).
	UPROPERTY()
	TArray<FName> Remembered;
};
