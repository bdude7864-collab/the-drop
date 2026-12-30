// THE DROP - mission 3.7 "The Story Breaks" in its two places: the table in the crypt, and the corner with Mr Okafor's stall at six o'clock. The rules are TDMission37 and TDStory. Console: TD_M37.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDMission37.h"
#include "Mission/TDMissionStage.h"
#include "Mission/TDStory.h"
#include "TDMissionNews.generated.h"

class ALight;
class APostProcessVolume;
class ATDMissionSpot;
class ATDPerson;
class UMaterialInstanceDynamic;
class UTexture;

UCLASS()
class THEDROP_API ATDMissionNews : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionNews();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, Category="Mission") bool bStreet = false;                    // the stall; without it the crypt

	// ---- who
	UPROPERTY(EditAnywhere, Category="Mission") TObjectPtr<ATDPerson> Hana;
	UPROPERTY(EditAnywhere, Category="Mission") TArray<TObjectPtr<ATDPerson>> People;    // the others: they look at whoever speaks, or at the telly

	// ---- the table
	UPROPERTY(EditAnywhere, Category="Table") TArray<TObjectPtr<AActor>> Things;         // ten, in the order of TD::Story::Thing; where they stand is their place
	UPROPERTY(EditAnywhere, Category="Table") TArray<TObjectPtr<ATDMissionSpot>> ThingSpots;
	UPROPERTY(EditAnywhere, Category="Table") TArray<TObjectPtr<AActor>> Sheets;         // three
	UPROPERTY(EditAnywhere, Category="Table") TArray<TObjectPtr<ATDMissionSpot>> SheetSpots;
	UPROPERTY(EditAnywhere, Category="Table") TArray<FVector> Places;                    // six: two before every sheet, m
	UPROPERTY(EditAnywhere, Category="Table") TObjectPtr<ATDMissionSpot> BackSpot;       // where the things came from
	UPROPERTY(EditAnywhere, Category="Table") double TableFaces = -90.0;                 // whoever stands before the table looks this way, degrees in the mission's frame
	UPROPERTY(EditAnywhere, Category="Table") TArray<TObjectPtr<ATDMissionSpot>> FaceSpots;     // Dr Shah, Ruiz, Lena, Theo, and himself
	UPROPERTY(EditAnywhere, Category="Table") TObjectPtr<ALight> Lamp;                   // on her camera
	UPROPERTY(EditAnywhere, Category="Table") float LampCandela = 240.f;
	UPROPERTY(EditAnywhere, Category="Table") TObjectPtr<AActor> LampGlass;              // her camera; custom primitive data 0: cd/m2 of the glass of its lamp
	UPROPERTY(EditAnywhere, Category="Table") TArray<TObjectPtr<ALight>> Lanterns;      // somebody turns them down while she films
	UPROPERTY(EditAnywhere, Category="Table") TArray<TObjectPtr<AActor>> LanternGlass;   // custom primitive data 0: cd/m2
	UPROPERTY(EditAnywhere, Category="Table") FVector StoneLies = FVector(0.0, 0.0, 1.0);       // which way the good side of the core looks when it lies on the table, in its own frame

	// ---- the stall
	UPROPERTY(EditAnywhere, Category="Stall") TObjectPtr<AActor> Telly;
	UPROPERTY(EditAnywhere, Category="Stall") FName ScreenSlot = TEXT("M_Story37_Screen");
	UPROPERTY(EditAnywhere, Category="Stall") float ScreenNits = 11.f;                    // the white of its picture, cd/m2: the street is dark, and it has to be read
	UPROPERTY(EditAnywhere, Category="Stall") TMap<FName, TObjectPtr<UTexture>> Pictures; // by the line that is said to them, without M37_Tv_; "Evening" for all that have none
	UPROPERTY(EditAnywhere, Category="Stall") TArray<TObjectPtr<AActor>> Watchers;       // in the order in which they stop
	UPROPERTY(EditAnywhere, Category="Stall") TArray<TObjectPtr<ALight>> RimLamps;
	UPROPERTY(EditAnywhere, Category="Stall") TArray<TObjectPtr<AActor>> RimMasts;       // one to each lamp; custom primitive data 0: cd/m2 of its glass
	UPROPERTY(EditAnywhere, Category="Stall") float RimGlow = 60000.f;
	UPROPERTY(EditAnywhere, Category="Stall") TObjectPtr<ALight> TellyLight;             // what the screen throws on the faces
	UPROPERTY(EditAnywhere, Category="Stall") FVector StallAt = FVector::ZeroVector;     // where one can see the screen, m
	UPROPERTY(EditAnywhere, Category="Stall") FVector RimAt = FVector(0.0, 60.0, 20.0);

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
	using EStep = TD::Mission::News37::Step;
	using EFace = TD::Mission::News37::Face;

	void Act(const TD::Mission::News37::Cue& Cue, ATDCharacter* Who);
	void OpenSpots(const ATDCharacter* Who);
	void TickThings(float DeltaSeconds, const ATDCharacter* Who);
	void TickStone(float DeltaSeconds, const ATDCharacter* Who);
	void TickStall(float DeltaSeconds, const ATDCharacter* Who);
	void TakeUp(int32 Thing);
	void LayDown(int32 Sheet);
	int32 Count(int32 Sheet) const;
	FTransform InHand(const ATDCharacter* Who, int32 Thing) const;
	FTransform BeforeHim(const ATDCharacter* Who, int32 Thing) const;      // the same as his arms are drawn, from his eyes
	void TickHands(const ATDCharacter* Who);
	void ShowPicture(const FString& Line);
	void Stops(AActor* Watcher) const;        // somebody is there from now on, and one cannot walk through him
	void Keep(const TCHAR* What) const;
	void Recall();

	TD::Mission::News37::Mission Logic;
	TD::Mission::News37::Input In;
	TD::Story::Table Table;
	EStep LastStep = EStep::Visitor;

	TArray<FTransform> Homes;
	int32 LiesOn[TD::Story::Things];          // -1 at its own place, else 2 * sheet + place
	int32 InHandNow = -1, LetGo = -1;         // and what he has laid down last
	float HeldFor = 10.f;                     // s since he reached for the one, or let go of the other
	int32 GoesBack = -1;                      // the one she has just refused
	float BackIn = 0.f;
	bool bSheets = false, bFaces = false, bLight = false, bLive = false;
	double Shows = 0.0;                       // how well the lines can be seen now
	float StoodFor = -1.f, RimFor = -1.f;     // s that people have stopped at the stall; s since the lamps went on
	int32 AutoTry = 0;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Screen;
	UPROPERTY(Transient) TObjectPtr<APostProcessVolume> Eye;    // the level's own exposure
	float EyeBias = 0.f, EyeDown = 0.f;       // as the level has it; stops that the white stone close before him takes off
	float TellyCandela = 0.f, Flicker = 0.f;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Talking;    // what the one wears who says something at the stall just now
	float TalksFor = 0.f;
};
