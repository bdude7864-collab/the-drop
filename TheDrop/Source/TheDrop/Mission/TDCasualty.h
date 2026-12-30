// THE DROP - somebody who has to be looked over: the way British crews sort the hurt, "ten seconds" a person (walking? bleeding badly?
// talking? hit in the chest or belly? breathing?), a tourniquet where it is needed, and a band on the wrist that says who goes first.
// TD::Mission::Triage (Mission/TDTriage) asks the questions; this is the person in the level it is asked of. It can be used once they have
// said what they have to say (ATDPerson::TalkFirst is None). Hold E to look them over, then 1, 2 or 3 puts a band on; another can go on later.
// Console: TD_Band <name> <1-3> | <name> done.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/TDInteractable.h"
#include "Mission/TDTriage.h"
#include "TDCasualty.generated.h"

class ATDCasualty;
class ATDCharacter;
class ATDPerson;
class UBoxComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UTDHumanComponent;

DECLARE_MULTICAST_DELEGATE_TwoParams(FTDBanded, ATDCasualty*, int32 /*Band*/);

UCLASS()
class THEDROP_API ATDCasualty : public AActor, public ITDInteractable
{
	GENERATED_BODY()

public:
	ATDCasualty();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	FName CasualtyId;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	TObjectPtr<ATDPerson> Person;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	bool bWalks = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	bool bBleeds = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	bool bTalks = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	bool bPenetrating = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	bool bBreathes = true;

	// Until somebody who bleeds does not answer any more.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty", meta=(ClampMin="0.5", ForceUnits="min"))
	float BleedMinutes = 8.f;

	// What Eli sees or is told, a few words each.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	FText LookWalk;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	FText LookBleed;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	FText LookTalk;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	bool bBandLeft = true;           // which wrist

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	bool bHurtLeft = true;           // which thigh the tourniquet goes round

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	TSoftObjectPtr<UStaticMesh> BandMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	TSoftObjectPtr<UStaticMesh> TourniquetMesh;

	// What one looks at to use it (half, cm, round the person's chest).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Casualty")
	FVector BoxHalf = FVector(31.0, 27.0, 38.0);

	// Whenever a band goes on, the right one or not.
	FTDBanded OnBand;

	void SetUsable(bool bInUsable) { bUsable = bInUsable; }
	void PutBand(int32 Band);                 // 1 red, 2 yellow, 3 green
	int32 GetBand() const { return Logic.GetBand(); }
	int32 GetRightBand() const { return Logic.GetRightBand(); }
	bool IsBleeding() const { return Logic.IsBleeding(); }
	bool IsLookedOver() const { return Logic.GetAsk() == TD::Mission::TriageAsk::Done && !Logic.NeedsHands(); }
	bool NeedsHands() const { return Logic.NeedsHands(); }
	// Everything about them at once, for the console and for a mission that begins later.
	void Skip(int32 Band);

	virtual void Tick(float DeltaSeconds) override;

	// ITDInteractable
	virtual FText GetInteractVerb() const override;
	virtual FText GetInteractName() const override;
	virtual float GetInteractHoldSeconds() const override;
	virtual bool CanBeginInteractHold(ATDCharacter* Who) override { bForHands = Logic.NeedsHands(); return CanUse(); }
	virtual void OnInteractHoldProgress(ATDCharacter* Who, float Progress01) override { bHeld = true; }
	virtual void Interact(ATDCharacter* Who) override;

protected:
	virtual void BeginPlay() override;

private:
	bool CanUse() const;
	bool IsLookedAt(const ATDCharacter* Who) const;
	void Told();
	void ShowAnswers(ATDCharacter* Who, float Seconds) const;
	UStaticMeshComponent* Make(const TSoftObjectPtr<UStaticMesh>& Mesh, const TCHAR* Name);
	bool PlaceOn(UStaticMeshComponent* What, const TCHAR* From, const TCHAR* To, float Along01, float OffCm) const;
	void ShowTourniquet();

	TD::Mission::Triage Logic;
	TArray<FString> Answers;
	bool bUsable = false;
	bool bHeld = false;              // E is held on them this frame
	bool bForHands = false;          // what this hold is for: the tourniquet, or the questions
	bool bWasLookedAt = false;
	float LineIn = 0.f;
	float ShownFor = 0.f;
	bool bQuiet = false;             // they have lost too much to go on as before

	UPROPERTY(Transient)
	TObjectPtr<UBoxComponent> Box;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> BandOn;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> TourniquetOn;
};
