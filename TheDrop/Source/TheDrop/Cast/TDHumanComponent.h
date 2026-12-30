// THE DROP - one of our people in the world: a MetaHuman's built Blueprint, dressed here and not in the Blueprint itself, because
// building the MetaHuman again writes that Blueprint anew. The body plays recorded loops (TDBodyAnim), the face looks about,
// speaks and shows what they feel (TDGaze, TDSpeech, TDMood, TDFaceAnim). ATDPerson stands with it, ATDLooter walks and runs
// with it. For a look at them: TD_Close Ruiz 115 puts you before her face, TD_Mood Pain 0.8 shows a feeling on whoever is near.
#pragma once

#include "CoreMinimal.h"
#include "Cast/TDFear.h"
#include "Cast/TDGaze.h"
#include "Cast/TDMood.h"
#include "Cast/TDMoodType.h"
#include "Cast/TDSpeech.h"
#include "Components/ChildActorComponent.h"
#include "TDHumanComponent.generated.h"

class UAnimSequence;
class USkeletalMesh;
class UTDBreathMist;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class USpotLightComponent;

UCLASS(ClassGroup=(TheDrop))
class THEDROP_API UTDHumanComponent : public UChildActorComponent
{
	GENERATED_BODY()

public:
	UTDHumanComponent();

	// Puts the person together: the clothes go along with the body, the headgear with the head. False where there is no such
	// MetaHuman (the built ones are not in the repository). It can be called again with other things.
	bool Dress(UClass* Human, USkeletalMesh* Kit, UStaticMesh* Headgear, const TArray<FName>& HiddenUnderHeadgear);
	// A hat that was modelled on somebody else's head: Of is that person's face, in whose space it lies. It goes over what Dress has put there.
	void PutOn(UStaticMesh* Hat, USkeletalMesh* Of, float Size, const FVector& Shift, UMaterialInterface* Paint = nullptr);
	// Other clothes on the same body, at once: a harness, or the same things with a tool in the hand.
	void Wears(USkeletalMesh* Kit);
	// Slots of the Kit that aren't drawn any more, by their names.
	void TakeOff(const TArray<FName>& Slots);
	// Another material on a slot of the Kit. False: there is no such slot, or nothing to put on it.
	bool Paint(FName Slot, UMaterialInterface* With);
	void PaintHat(UMaterialInterface* With);                 // the shell of the hat, not its straps
	// The lamp on it. At: just before its glass, in the hat's own space (cm). Glass: what glows there; its parameter Glow goes down with the lamp.
	void LightLamp(float Candela, const FVector& At, UMaterialInterface* Glass);
	void DimLamp(float Share);                              // 1: all of it, 0: off
	bool GetLamp(FVector& At, FVector& Forward) const;      // false: there is none
	/** The shoulders that belong to the head's mesh are not drawn. For somebody who lies with his arms forward: they would come out through his clothes. */
	UPROPERTY(EditAnywhere, Category = "TheDrop|Cast")
	bool bNoShoulders = false;

	bool bUnderWater = false;                               // nobody sees their breath

	bool IsDressed() const { return Skin != nullptr && Face != nullptr; }

	// What the body does, faded in over what it was doing. The first call also wakes the face.
	void Play(UAnimSequence* Loop, float Rate = 1.f, float BlendSeconds = 0.25f, float StartAt = 0.f);

	// They walk, Speed centimetres a second. A cycle of two steps takes them CycleCm, and Phase, 0 to 1, is how far they are in it (at 0
	// the left foot comes down). Speed 0: they stand. The clip for it lies beside the loop they played first (AS_TD_Hale_Crew_Walk).
	void Walk(float Speed, float CycleCm, float Phase);
	bool CanWalk() const { return Steps != nullptr; }

	// From now on the walk and the frightened loops are those that lie beside this one: whoever has sat gets up.
	void TakeLoopsBeside(const UAnimSequence* Loop);

	// 1: they are out cold, lids shut and the head where it lies; 0: awake. Whoever calls it does the fading.
	void Faint(float Share) { Gone = FMath::Clamp(Share, 0.f, 1.f); }

	// The mouth says the line, over Seconds if given, and the face shows the feeling in it (Strength 0: as much as people let
	// others see). Hush: it breaks off and closes.
	void Say(const FString& Line, float Seconds = 0.f, ETDMood Mood = ETDMood::Unset, float Strength = 0.f);
	void Hush();

	// The same for whoever of our people is in this world under that name (Moss, Ruiz): a voice on the radio may belong to somebody
	// you can see. False if they are not here.
	static bool SayAs(const UWorld* World, const FString& Name, const FString& Line, float Seconds = 0.f, ETDMood Mood = ETDMood::Unset, float Strength = 0.f);

	// What they feel while they do not talk. Without one it is what suits who they are.
	void SetRestingMood(const FTDRestingMood& Mood);

	// How frightened they are, 0 to 1 (Cast/TDFearSubsystem says of what). A little of it shows in the face, the eyes and the breath,
	// and LookAround sees to that. IsScared: so much that the whole body shows it, and whoever stands with them should play the
	// scared loop. It lies beside the loop they played first (AS_TD_Moss_Idle, AS_TD_Moss_Scared, and AS_TD_Moss_Startle for the
	// moment they start); whoever has none goes on as before.
	float GetFear() const { return static_cast<float>(Fear.Get()); }
	bool IsScared() const { return bScared; }
	UAnimSequence* GetScaredLoop() const { return Scared; }
	// Nobody leaves their back to what frightens them: where somebody who faces Yaw now and usually Home should face after this tick.
	float FaceThreat(float Yaw, float Home, float DeltaSeconds);

	// What the loop has the legs or the arms do matters now (they run, they kneel, they fire): when they start it stays with face and
	// shoulders, and legs that are busy do not keep their feet where they stand.
	void SetBusy(bool bLegs, bool bArms);

	// Every tick: head and eyes follow whoever is watching, or go about on their own, and the face goes on feeling.
	void LookAround(float DeltaSeconds, bool bAtTheViewer = true);

	// Fixes something to a bone. InBody is where it sits while the body stands in its rest pose (centimetres, the face looks along +Y).
	void Fix(USceneComponent* What, FName Bone, const FTransform& InBody);

	UStaticMeshComponent* GetHeadgear() const { return OnHead; }
	// More that goes along with their body (fins, a mouthpiece with its hoses), and a thing that was modelled in the frame of one of their bones. Under the same name it takes the place of what
	// was there; without a mesh it takes it off.
	USkeletalMeshComponent* Also(FName Name, USkeletalMesh* What);
	UStaticMeshComponent* Hang(FName Name, UStaticMesh* What, FName Bone, const FTransform& InBone = FTransform::Identity);

	// Where the eyes of somebody would be who looks at this face from Cm away, Right degrees round to its right and Up above it.
	bool GetFacing(float Cm, float Right, float Up, FVector& OutEyes, FRotator& OutLook) const;

private:
	void BeAfraid(float DeltaSeconds, const FVector& Eyes);

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> Scared;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> Start;       // played once when they start

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> Steps;       // somebody walking on the spot

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Skin;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Face;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> OnHead;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> OnHat;

	UPROPERTY(Transient)
	TObjectPtr<USpotLightComponent> HatLamp;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> HatGlass;

	float Gone = 0.f;
	float HatCandela = 0.f;
	float HatGlow = 0.f;

	UPROPERTY(Transient)
	TObjectPtr<UTDBreathMist> Mist;        // their breath in the cold air

	void KeepDetail();                     // strands of hair near the eye, cards further away; five times a second
	UPROPERTY(Transient)
	TArray<TObjectPtr<class UGroomComponent>> Locks;       // every groom that has cards to change to
	UPROPERTY(Transient)
	TArray<TObjectPtr<class UGroomComponent>> Crops;       // and every one that has none: stubble, a shaved head
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> NearSkin;               // a face as it is from close by
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> PaintedSkin;            // and with the short hair painted on
	int32 SkinSlot = INDEX_NONE;
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> BelowHat;             // the hair that comes out under the helmet
	UPROPERTY(Transient)
	TArray<TObjectPtr<class UGroomComponent>> Tucked;      // hair that headgear hides
	bool bTucks = false;                                   // short enough to be seen under it: temples and the back of the neck
	FTimerHandle DetailTimer;
	int32 HairLevel = INDEX_NONE;

	TD::Cast::Gaze Gaze;
	TD::Cast::Speech Speech;
	TD::Cast::Feeling Feeling;
	float Held = 0.f;        // how much whoever is watching holds their head and eyes, 0 to 1
	double GlancedAt = 0.0;  // degrees off the viewer, before this tick
	FTDRestingMood Usual;    // of this MetaHuman, whoever stands with it

	FString Words;           // said after a breath: a face shows what comes before the mouth says it
	float WordsSeconds = 0.f;
	float WordsIn = -1.f;    // s until then

	TD::Cast::Fear Fear;
	FVector Threat = FVector::ZeroVector;
	bool bThreat = false;            // there is, or was a moment ago, something to look at in fear
	bool bLooksBack = true;          // at whoever is with them, for a moment
	float LookBackIn = 0.f;          // s until the eyes go to the other of the two
	bool bScared = false;
	float ChangesIn = 0.f;           // s until the body follows: no two people take the same time
	bool bBusy = false;              // to start with the whole body
	bool bLegsBusy = false;
	bool bTurns = false;
	float TurnSpeed = 0.f;           // degrees a second
	float JoltIn = -1.f;             // s until they start, and how hard
	float JoltBy = 0.f;
	int32 StartlesSeen = -1;         // from the console

	const TCHAR* Murmur = nullptr;   // what somebody says under their breath while nobody talks to them: only the lips move
	float MurmurIn = 5.f;            // s until the next time
	bool bMurmurs = false;
};
