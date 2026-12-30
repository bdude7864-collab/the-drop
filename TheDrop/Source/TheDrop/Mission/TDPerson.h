// THE DROP - a person standing in the world who can be talked to.
// Blocks movement with a capsule and ECC_Visibility so UTDInteractionComponent's look-at finds them.
//
// The person is a MetaHuman (Human) that gets its idle, its clothes and its helmet here, not in its own Blueprint: building
// the MetaHuman again writes that Blueprint anew. It stays where it stands and looks at you with its eyes and head (TDGaze), or goes
// about its work along Way.
// Mesh is the older, simpler way: one skeletal mesh that turns on the spot.
#pragma once

#include "CoreMinimal.h"
#include "Cast/TDMoodType.h"
#include "Cast/TDWalk.h"
#include "GameFramework/Actor.h"
#include "Interaction/TDInteractable.h"
#include "Mission/TDFollower.h"
#include "Mission/TDAside.h"
#include "TDPerson.generated.h"

class UAnimSequence;
class UCapsuleComponent;
class USkeletalMesh;
class USkeletalMeshComponent;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;
class USoundAttenuation;
class USoundBase;
class UTDHumanComponent;

// A place on somebody's way, in the level's own coordinates.
USTRUCT(BlueprintType)
struct FTDPersonStop
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	FVector2D At = FVector2D::ZeroVector;

	// How long they stand there. 0: they walk past it.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person", meta=(ClampMin="0", ForceUnits="s"))
	float Wait = 0.f;

	// While they stand there they face this way.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	bool bFace = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person", meta=(EditCondition="bFace", ForceUnits="deg"))
	float FaceYaw = 0.f;
};

UCLASS()
class THEDROP_API ATDPerson : public AActor, public ITDInteractable
{
	GENERATED_BODY()

public:
	ATDPerson();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Person")
	TObjectPtr<UCapsuleComponent> Capsule;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Person")
	TObjectPtr<USkeletalMeshComponent> Body;

	// The MetaHuman's Blueprint (/Game/TheDrop/Characters/MetaHumans/Built/BP_...).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	TSoftClassPtr<AActor> Human;

	// Its clothes, on the same skeleton as its body, with hands of their own: the body under them is not drawn.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	TSoftObjectPtr<USkeletalMesh> Kit;

	// Another material on some slots of the Kit, by their names: the microphone in her hand instead of the cup.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	TMap<FName, TSoftObjectPtr<UMaterialInterface>> KitPaint;

	// A helmet or a hat, modelled in the body's space where it sits; it goes along with the head bone.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	TSoftObjectPtr<UStaticMesh> Helmet;

	// Hides the hair on top of the head, for a hat that covers it (the MetaHuman's groom components with these names).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	TArray<FName> HiddenUnderHelmet;

	// A hat over that, modelled on somebody else's head (HatOf: that person's face mesh), and the lamp on it.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person|Hat")
	TSoftObjectPtr<UStaticMesh> Hat;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person|Hat")
	TSoftObjectPtr<USkeletalMesh> HatOf;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person|Hat")
	float HatSize = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person|Hat")
	FVector HatShift = FVector::ZeroVector;

	// Her own paint on it. Empty: as it was modelled.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person|Hat")
	TSoftObjectPtr<UMaterialInterface> HatPaint;

	// The slots of the Kit that aren't drawn while she wears it: the same hat, hanging on her rucksack.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person|Hat")
	TArray<FName> HatHung;

	// 0: there is no lamp on it, or it is off.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person|Hat", meta=(ClampMin="0", ForceUnits="cd"))
	float LampCandela = 0.f;

	// Just before its glass, in the hat's own space (cm).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person|Hat")
	FVector LampAt = FVector(1.2, 21.6, 175.2);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person|Hat")
	TSoftObjectPtr<UMaterialInterface> LampGlass;

	void SetLamp(bool bOn) { bLampOn = bOn; }
	// How much of a lamp somebody carries is left when rock is nearer than Wall before it. Missions that move a light of their own ask for it as well: the stronger the light, the farther.
	static float SparesRock(const AActor* Whose, const FVector& At, const FVector& Forward, double Wall = 260.0);
	void Faint(float Share);                    // see UTDHumanComponent::Faint

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	TSoftObjectPtr<USkeletalMesh> Mesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	TSoftObjectPtr<UAnimSequence> Idle;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	FText PersonName;

	// Row in DT_TD_Talk; None means nothing to say right now.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	FName TalkFirst;

	// What is on their face while they do not talk. Unset: what suits who they are.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	FTDRestingMood RestingMood;

	// Without a MetaHuman: within 4 m, turns the body towards the player at up to 60 deg/s.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	bool bFacesPlayer = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	float IdleRate = 1.f;

	// They sit: the loop has its origin on the floor under the seat, and what stops others is only as high and as wide as somebody
	// sitting. The actor's origin is then SitsAt above that floor.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	bool bSits = false;

	static constexpr float SitsAt = 62.f;

	// Where they go, round and round (at most 16 places). Empty: they stay where they are put. It takes a walk beside their idle
	// (AS_TD_Hale_Crew_Idle, AS_TD_Hale_Crew_Walk). Whoever is frightened stands still, and nobody walks into the player.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person")
	TArray<FTDPersonStop> Way;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Person", meta=(ClampMin="40", ClampMax="200", ForceUnits="cm/s"))
	float Pace = 110.f;

	// They walk behind the player, on his own trail (TDFollower), until Stay. Depth: how deep the water is over a place on the floor (cm).
	void Follow(TFunction<double(const FVector&)> Depth);
	// The last steps by themselves: to there, and then they stand.
	void GoTo(const FVector& At);
	void Stay();
	bool IsFollowing() const { return bFollows; }
	double GetBehind() const { return After.GetBehind(); }      // cm of trail between them and whoever leads
	bool TakeCall() { return After.TakeCall(); }                // true once for each time they call after him
	// While they stand there they turn to this place, for so long.
	void TurnTo(const FVector& At, float Seconds);
	// From what they do to another loop: they get up, or sit down. Shift: how far that moves them (world, cm).
	void Change(UAnimSequence* Loop, bool bNowSits, float Seconds, const FVector& Shift = FVector::ZeroVector);
	UTDHumanComponent* GetHuman() const { return Dressed; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	// ITDInteractable
	virtual FText GetInteractVerb() const override;
	virtual FText GetInteractName() const override { return PersonName; }
	virtual void Interact(ATDCharacter* Who) override;

protected:
	virtual void BeginPlay() override;

private:
	void ApplyMeshAndAnim(bool bPlayAnim);
	void Settle();
	void SetOut();
	void GoAbout(float DeltaSeconds);
	void FollowOn(float DeltaSeconds);
	void ShiftOn(float DeltaSeconds);
	void LoadSteps();
	void SoundStep(double Phase, double Speed, const FVector& Now);
	double GroundUnder(const FVector& At) const;
	double FloorUnder(const FVector& At) const;      // the same for a whole foot, which does not go down a crack

	bool bScared = false;   // the body has taken to its scared loop
	float HomeYaw = 0.f;    // the way they were put, or were going

	TD::Cast::Walk Going;
	bool bGoes = false;
	bool bTurnedAway = false;      // something frightening has turned them since they stopped
	double AboveGround = 0.0;      // cm, of the capsule's middle
	int32 LastFoot = 0;
	int32 LastStep = 0;

	void TickLamp(float DeltaSeconds);
	float SparesOthers(const FVector& At, const FVector& Forward) const;      // how much of the lamp is left for whoever stands close in front of it

	float OthersShare = 1.f, LookForOthers = 0.f;

	float LampShare = 1.f;
	float LookAgain = 0.f, ClearFor = 0.f;
	FVector ClearWay = FVector::ZeroVector;
	bool bLampOn = true;
	TD::Mission::Follower After;
	TD::Mission::Aside Gives;                                   // out of his way when he comes back at them
	TFunction<double(const FVector&)> Water;
	bool bFollows = false;
	bool bGoesThere = false;
	FVector There = FVector::ZeroVector;
	FVector LookAt = FVector::ZeroVector;
	float LookFor = 0.f;
	double FollowSpeed = 0.0, FollowPhase = 0.0, FollowDepth = 0.0;
	bool bFeetTurn = false;              // he stands and turns round on his feet, not only with the head
	double Made = 0.0;      // cm/s, how fast they have got going (or slowed down) behind whoever leads
	FVector ShiftBy = FVector::ZeroVector;      // still to go while they get up or sit down
	float ShiftFor = 0.f;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USoundBase>> StepSounds;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USoundBase>> WadeSounds;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> StepsFade;

	// Grey-box silhouette shown only when nobody is set (e.g. spawned test actors in L_M0_RopeLab).
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> FallbackBody;

	UPROPERTY(VisibleAnywhere, Category="Person")
	TObjectPtr<UTDHumanComponent> Dressed;
};
