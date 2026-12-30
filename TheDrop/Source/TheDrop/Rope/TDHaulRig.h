// THE DROP - a 3:1 haul one pair of hands can work: the rope runs from the load to the wall, through the clamp that holds it, down to a running
// pulley that bites on the same rope, and from there to Eli's hands. TD::Rope::Haul (Rope/TDHaul) works the forces out; this is what one
// sees, hears and presses. Osei's crew lets the gear down, three spots rig it, then it is E to pull, R to set the pulley back, Q to let it down.
// He can let go and walk away at any time: the clamp holds.
// Console: TD_Haul (how it stands) | offer | rig | in | strap | auto | up | down.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Rope/TDHaul.h"
#include "TDHaulRig.generated.h"

class ATDBusShift;
class ATDCharacter;
class ATDHaulRig;
class ATDMissionSpot;
class UAudioComponent;
class UInstancedStaticMeshComponent;
class USoundAttenuation;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class ETDHaulStage : uint8
{
	Away,       // still up on the road
	Offered,    // it lies at the wall, not rigged
	Rigged,     // the stretcher lies empty at the end of its way
	Inside,     // empty, at the start of its way: where the casualty is
	Loaded,     // somebody is in it and it can be pulled
	Arrived,
	Rising,     // the crew up on the road takes it
	Up,
	Coming      // an empty one comes down
};

DECLARE_MULTICAST_DELEGATE_OneParam(FTDHaulNews, ATDHaulRig*);

UCLASS()
class THEDROP_API ATDHaulRig : public AActor
{
	GENERATED_BODY()

public:
	ATDHaulRig();

	// Where the rope goes into the clamp (world), and which way the wall faces.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul")
	FVector Anchor = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul")
	FVector OutOfWall = FVector(1.0, 0.0, 0.0);

	// Where his feet are when he pulls (world). From here he looks down the line.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul")
	FVector HandsAt = FVector::ZeroVector;

	// The way the stretcher's middle takes over the ground, from the casualty to the wall (world). Its length is the haul's.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul")
	TArray<FVector> Line;

	// The stretcher stops so far before the end of that way: there its head end lies already.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul", meta=(ClampMin="0", ForceUnits="cm"))
	float StopShortCm = 0.f;

	// So many points from the start of the way belong to the bus and go with it.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul", meta=(ClampMin="0"))
	int32 LineInBus = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul")
	TObjectPtr<ATDBusShift> Bus;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul", meta=(ClampMin="20", ClampMax="300", ForceUnits="kg"))
	float LoadKg = 100.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul", meta=(ClampMin="0", ClampMax="90", ForceUnits="deg"))
	float SlopeDegrees = 24.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul", meta=(ClampMin="0", ClampMax="1.5"))
	float Friction = 0.35f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul", meta=(ClampMin="100", ForceUnits="cm"))
	float TravelCm = 300.f;

	// Metres from the start where it gets caught.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul")
	TArray<float> SnagsM;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul")
	TSoftObjectPtr<UStaticMesh> Empty;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul")
	TSoftObjectPtr<UStaticMesh> Loaded;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul")
	TSoftObjectPtr<UStaticMesh> Pulley;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul")
	TSoftObjectPtr<UStaticMesh> Clamp;

	// The way the head end (the mesh's +X) lies to the way it goes.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul", meta=(ForceUnits="deg"))
	float LoadYaw = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Haul")
	FName RigId = TEXT("Haul");

	FTDHaulNews OnRigged;
	FTDHaulNews OnArrived;
	FTDHaulNews OnCaught;
	FTDHaulNews OnSlip;
	FTDHaulNews OnUp;
	FTDHaulNews OnBack;

	// The gear is at the wall: the three spots (RigId + _Pulley, _Clamp, _Line) can be used.
	void Offer();
	bool IsRigged() const { return Stage >= ETDHaulStage::Rigged; }
	// The empty stretcher lies beside the casualty.
	void TakeIn();
	// Somebody is strapped in: it can be pulled.
	void StrapIn();
	// The crew on the road takes it up; an empty one comes back, or none.
	void WinchUp(bool bAnotherComes);
	// The next load has a way and a weight of its own. The rope and the pulleys stay as they are.
	void NextLoad(float InLoadKg, const TArray<FVector>& InLine, int32 InLineInBus, const TArray<float>& InSnagsM);
	void SetHelpers(int32 InHelpers) { Helpers = FMath::Clamp(InHelpers, 0, 3); }
	// It pulls itself, as somebody would who does the right thing each time (TD_M14 auto).
	void SetAuto(bool bInAuto) { bAuto = bInAuto; }

	ETDHaulStage GetStage() const { return Stage; }
	bool IsAtRope() const { return bAtRope; }            // he has it in his hands
	double GetMovedM() const { return Logic.GetMoved(); }
	double GetToGoM() const { return FMath::Max(0.0, LengthM - Logic.GetMoved()); }
	FVector GetLoadAt() const;
	FText GetLine(bool bPad) const;                      // what stands at the foot of the screen now
	ATDMissionSpot* GetSpot(int32 Index) const { return Spots.IsValidIndex(Index) ? Spots[Index].Get() : nullptr; }
	int32 GetSpotsLeft() const;
	void Command(const FString& What);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void HandleSpot(ATDMissionSpot* Spot);
	void ShowGear(bool bShow) const;      // what has the tag RigId + _Gear: the bag the pulleys come in
	void Enter(ETDHaulStage Next);
	void BeginLoad();
	TArray<FVector> CurrentLine() const;
	static FVector WayAt(const TArray<FVector>& Way, double Cm);
	static double WayLength(const TArray<FVector>& Way);
	void PlaceLoad(float DeltaSeconds, bool bAtOnce);
	void TickHands(float DeltaSeconds, ATDCharacter* Who);
	void LetGo();
	void TickWinch(float DeltaSeconds);
	void TellNews();
	void DrawRopes(ATDCharacter* Who);
	TArray<FVector> TautWay(const FVector& From, const TArray<FVector>& Way, double FromCm) const;
	double GroundUnder(const FVector& At, double Fallback) const;
	void Play(const TCHAR* Name, const FVector& At, float Loud, float Pitch = 1.f);

	ETDHaulStage Stage = ETDHaulStage::Away;
	TD::Rope::Haul Logic;
	double LengthM = 1.0;
	double AlongCm() const;           // where the stretcher's middle is on its way
	int32 Helpers = 0;
	bool bAtRope = false;
	bool bPulls = false;
	bool bAuto = false;
	bool bTold = false;               // how it works
	float AutoRest = 0.f;
	float LineIn = 0.f;
	float Nod = 0.f;
	double WasMoved = 0.0;
	float LoadSpeed = 0.f;            // cm/s, eased
	FTransform LoadNow;
	double LoadLift = 0.0;            // cm it lies over its way because something sticks up under its middle
	float WinchFor = 0.f;
	bool bAnother = false;
	FVector WinchFrom = FVector::ZeroVector;
	float WinchYaw = 0.f;
	FVector Tail = FVector::ZeroVector;        // where the rope's end lies
	TArray<FVector> SlackWay;
	float SlackIn = 0.f;
	TArray<FVector> LineLocal;                 // the points that go with the bus, in its frame

	UPROPERTY(Transient)
	TArray<TObjectPtr<ATDMissionSpot>> Spots;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> LoadMesh;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> RunningPulley;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> ClampMesh;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> Ropes;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Scrape;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Fade;

	TWeakObjectPtr<ATDCharacter> Hauler;
};
