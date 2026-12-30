// THE DROP - player character base class.
// BP_FirstPersonCharacter (the template's Blueprint) is re-parented to this and keeps its camera, arms and
// input graph. C++ adds what every version of the player needs: a real person's pace on foot (walk, jog,
// crouch, no steering or braking in mid-air), crouch and jog input, the head moving with each step, footsteps, the
// mantle and the rope component.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "TDCharacter.generated.h"

class UInputAction;
class UTDCraftingComponent;
class UTDHeadLampComponent;
class UTDLookCloserComponent;
class UTDGasMonitorComponent;
class UTDRadioComponent;
class UTDPistolComponent;
class UTDTalkComponent;
class UTDCallOutComponent;
class UTDInteractionComponent;
class UTDInventoryComponent;
class UTDPaperJournalComponent;
class UTDPlaytestLogComponent;
class UTDRopeComponent;
class UTDRiggingComponent;
class UTDInjuryComponent;
class UTDHeadMotionComponent;
class UTDFootstepComponent;
class UTDJumpscareComponent;
class UTDHandsComponent;
class UTDNerveComponent;
class UTDColdComponent;
class UTDTiredComponent;
struct FInputActionValue;

UCLASS()
class THEDROP_API ATDCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	ATDCharacter(const FObjectInitializer& ObjectInitializer);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rope")
	TObjectPtr<UTDRopeComponent> Rope;

	// Rebelays and deviations, step by step (UTDRiggingComponent).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rope")
	TObjectPtr<UTDRiggingComponent> Rigging;

	// Falls, swings into rock and rope catches hurt; what's hurt slows you down (UTDInjuryComponent).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Body")
	TObjectPtr<UTDInjuryComponent> Injury;

	// The bob and sway of each step, landings taken in the knees, the eyes going down in a crouch (UTDHeadMotionComponent).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Body")
	TObjectPtr<UTDHeadMotionComponent> HeadMotion;

	// A footstep on every foot strike and a thump on hard landings (UTDFootstepComponent).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Body")
	TObjectPtr<UTDFootstepComponent> Footsteps;

	// The arms in first person, posed by the rope work (UTDHandsComponent).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Body")
	TObjectPtr<UTDHandsComponent> Hands;

	// How frightened Eli is himself: shaking hands, a jerk, his breath
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "The Drop")
	TObjectPtr<UTDNerveComponent> Nerves;

	// how cold and wet he is, and what it does to his hands (Body/TDColdComponent)
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
	TObjectPtr<UTDColdComponent> Cold;

	// his breath and his strength, hunger and thirst (Body/TDTiredComponent)
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
	TObjectPtr<UTDTiredComponent> Tired;

	// Holds the arms in one pose to look at them: rope, ascend, rig, down, or auto (follow the rope). FeedCmS shows the
	// brake hand letting rope run at that speed (TD_Hands rope 150); below 0 it follows the rope.
	UFUNCTION(Exec)
	void TD_Hands(const FString& Pose, float FeedCmS = -1.f);

	// Rope lab: stand on one of the spawn pads (deck, ground or rim), for playtests and checks. Not while clipped in.
	UFUNCTION(Exec)
	void TD_Spawn(const FString& Pad);

	// Check: logs where the first-person suit is drawn against the arms it follows, again 3 s later with a screenshot
	// (Saved/Screenshots/TD_SuitShot*.png).
	UFUNCTION(Exec)
	void TD_ShowSuit();

	// What a Glim catching you looks and sounds like (UTDJumpscareComponent).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Creature")
	TObjectPtr<UTDJumpscareComponent> Jumpscare;

	// Console: TD_Jumpscare [Delay s] [Hold 0/1] [Pitch Yaw Roll of the head] [stop distance cm], to line it up.
	// Hold 1 keeps the face up for a few seconds instead of cutting to black.
	UFUNCTION(Exec)
	void TD_Jumpscare(float Delay = 0.f, int32 Hold = 0, float Pitch = 1000.f, float Yaw = 1000.f, float Roll = 1000.f,
		float Distance = 0.f);

	// What Eli is looking at and can use with E: papers, supply cans (UTDInteractionComponent).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Interaction")
	TObjectPtr<UTDInteractionComponent> Interaction;

	// Scavenged crafting and workbench resources (UTDInventoryComponent).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Interaction")
	TObjectPtr<UTDInventoryComponent> Inventory;

	// Papers found and the screen they are read on (UTDPaperJournalComponent).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Interaction")
	TObjectPtr<UTDPaperJournalComponent> Journal;

	// The backpack: crafting and med kits (Tab, pad Y).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Interaction")
	TObjectPtr<UTDCraftingComponent> Crafting;

	// The head lamp: L (pad up) cycles off, white, red.
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Interaction")
	TObjectPtr<UTDHeadLampComponent> HeadLamp;

	// Hold the right mouse button: look closely (UTDLookCloserComponent).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Body")
	TObjectPtr<UTDLookCloserComponent> LookCloser;

	// the H2S detector on the chest strap, and what the gas does to you (Body/TDGasMonitorComponent)
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
	TObjectPtr<UTDGasMonitorComponent> Gas;

	// the radio on the chest strap: Moss and the others, with the words on screen (Radio/TDRadioComponent)
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Radio")
	TObjectPtr<UTDRadioComponent> Radio;

	// the pistol: found once, for Glims, never enough rounds (Gear/TDPistolComponent)
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Pistol")
	TObjectPtr<UTDPistolComponent> Pistol;

	// talking to the people you meet, when they'll have it (Talk/TDTalkComponent)
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Talk")
	TObjectPtr<UTDTalkComponent> Talk;

	// rescue call-out and 4 s silent listening (Mission/TDCallOutComponent: H, pad hold D-pad left)
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Mission")
	TObjectPtr<UTDCallOutComponent> CallOut;

	// One CSV per session in Saved/Playtest for tuning with testers; F8 marks a moment (UTDPlaytestLogComponent).
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Playtest")
	TObjectPtr<UTDPlaytestLogComponent> PlaytestLog;

	// E: read, search, use. IA_Interact, mapped by td_ue_papers.py.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Input")
	TObjectPtr<UInputAction> InteractAction;

	// J: the journal of papers found. IA_Journal, mapped by td_ue_papers.py.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Input")
	TObjectPtr<UInputAction> JournalAction;

	// Console: TD_ReadPaper P07 (adds it as found and opens it), TD_GiveAllPapers, TD_Journal, TD_Inventory.
	UFUNCTION(Exec)
	void TD_ReadPaper(const FString& Id);

	UFUNCTION(Exec)
	void TD_GiveAllPapers();

	UFUNCTION(Exec)
	void TD_Journal();

	UFUNCTION(Exec)
	void TD_Inventory();

	// Console, for testing the backpack: TD_Give Cloth 2 (any item: Cloth, Alcohol, Tape, Blade, Battery, Parts, Ammo,
	// MedKit, Lure, RedFlare, PrySpike), TD_Give All (a full load of every resource); TD_Hurt 5 (cut by glass at 5 m/s).
	UFUNCTION(Exec)
	void TD_Give(const FString& Item, int32 Count = 1);

	UFUNCTION(Exec)
	void TD_Hurt(float SpeedIntoGlassMps = 5.f);

	// Console: TD_Backpack 1-4 (open it and make that recipe), treat, open, close. TD_Shot 3 saves a screenshot with the
	// UI in 3 s (Saved/Screenshots/.../TD_Shot*.png).
	UFUNCTION(Exec)
	void TD_Backpack(const FString& Action);

	UFUNCTION(Exec)
	void TD_Shot(float DelaySeconds = 0.f);

	// Console: TD_Lamp white | red | off | swap.
	UFUNCTION(Exec)
	void TD_Lamp(const FString& Mode);

	// Console: how far the eye opens up in the dark, EV100 (TD_DarkEV 2.5; -10 for no floor), to tune the lamp's look.
	UFUNCTION(Exec)
	void TD_DarkEV(float EV);

	// Console: start a conversation at this line of the talk table with nobody in particular (TD_Talk Looter_Meet),
	// and pick a choice by its number (TD_Say 1).
	UFUNCTION(Exec)
	void TD_Talk(const FString& First);

	UFUNCTION(Exec)
	void TD_Say(int32 Number);

	// Console: uses the nearest thing within 4 m that can be used just now, as if E were held on it; with a word, the nearest one whose verb,
	// name or class has it (TD_Use window).
	UFUNCTION(Exec)
	void TD_Use(const FString& What = TEXT(""));

	// Console: walk N metres on your own feet, so many degrees to the right of where you're looking (TD_Walk 10 25),
	// for trying what hears or sees you without hands on the keys.
	UFUNCTION(Exec)
	void TD_Walk(float Metres, float DegreesRight = 0.f);

	// Console: turn your head so many degrees to the right, and up (TD_Turn 90, TD_Turn -30 10), for looking at
	// something without hands on the mouse.
	UFUNCTION(Exec)
	void TD_Turn(float DegreesRight, float DegreesUp = 0.f);

	// The way you're looking, flat on the ground (for the console commands that put things ahead of you).
	FVector LookingAlong() const;

	// Console: a looter N metres off, so many degrees to the right of where you're looking, at work with his back
	// to you (TD_Looter 12, TD_Looter 9 40).
	UFUNCTION(Exec)
	void TD_Looter(float Metres, float DegreesRight = 0.f);

	// Console: every Glim's photophore spill, to tune it in the dark: lumens, where it sits from the body's middle
	// and the size of the ball it shines from, in cm (TD_GlimGlow 3 15 -40 35 is what it starts with).
	UFUNCTION(Exec)
	void TD_GlimGlow(float Lumens, float Forward = 15.f, float Up = -40.f, float Radius = 35.f);

	// Console: TD_Throw flare | lure | rescue, as G, T and Q do.
	UFUNCTION(Exec)
	void TD_Throw(const FString& What);

	// Console: puts an ammo can in front of you and searches it (TD_Cache 1: a jammed one, which takes a pry spike).
	UFUNCTION(Exec)
	void TD_Cache(bool bJammed = false);

	// Console: puts a workbench in front of you and steps up to it; TD_Bench 3 also starts on upgrade 3.
	UFUNCTION(Exec)
	void TD_Bench(int32 Upgrade = 0);

	// Console: drops a camp (Camp/TDCamp) 2 m in front of you and makes it yours: a Glim's catch brings you back here.
	UFUNCTION(Exec)
	void TD_Camp();

	// Console: says a line from the radio line table (TD_Radio M1_1_Check), or "TD_Radio test" for a test call.
	UFUNCTION(Exec)
	void TD_Radio(const FString& LineId);

	// Console: puts the level's radio base (Radio/TDRadioStations) where you stand, for testing where the radio dies.
	UFUNCTION(Exec)
	void TD_RadioBase();

	// Console: sets a radio relay down in front of you, as Z does (needs one in the pack: TD_Give RadioRelay 1).
	UFUNCTION(Exec)
	void TD_Relay();

	// Console: TD_Pistol finds the pistol (saved), fills the pack with rounds and draws it; TD_Reload as Y does;
	// TD_Shoot fires as the left mouse button does, and "TD_Shoot glim" first turns you to face the nearest Glim
	// (the aim still wanders and rock still stops the round).
	UFUNCTION(Exec)
	void TD_Pistol();

	UFUNCTION(Exec)
	void TD_Shoot(const FString& At = TEXT(""));

	// Console: holds the pistol out side on so you can look at it (the slide, the magazine); again puts it back.
	UFUNCTION(Exec)
	void TD_PistolLook();

	// Console: puts the cache the pistol is in at your feet and searches it (ATDLootContainer::bHoldsPistol).
	UFUNCTION(Exec)
	void TD_PistolCache();

	UFUNCTION(Exec)
	void TD_Reload();

	// Console: holds a reload still at so many seconds, to look at it: TD_ReloadLook 1.4 (the slide back, the magazine empty),
	// TD_ReloadLook 1.4 1 (rounds left in it). TD_ReloadLook -1 lets go.
	UFUNCTION(Exec)
	void TD_ReloadLook(float Seconds, int32 RoundsLeft = 0);

	// Console: a grey-box Glim N metres in front of you, for testing its behaviour (TD_Glim 25).
	UFUNCTION(Exec)
	void TD_Glim(float Metres = 25.f);

	// Console: runs a command later, for scripted tests from -ExecCmds ('+' stands for a space): TD_Later 7 TD_Backpack+treat
	UFUNCTION(Exec)
	void TD_Later(float DelaySeconds, const FString& Command);

	// Console: drives the rope test harness for scripted tests: TD_Rope clip | down 4 | up 20 | lip 6 | out
	UFUNCTION(Exec)
	void TD_Rope(const FString& Mode, float Seconds = 0.f);

	// Console: lets every set piece in the level go now (Mission/TDSetPieceTaken), wherever you are.
	UFUNCTION(Exec)
	void TD_SetPiece();

	// Console: the nearest debris slope (World/TDSlideZone) trickles ("trickle") or goes (anything else) now.
	UFUNCTION(Exec)
	void TD_Slide(const FString& What = TEXT(""));

	// Console: the nearest slab that tips (World/TDTipSlab) goes now.
	UFUNCTION(Exec)
	void TD_Tip();

	// Console: the gas you're breathing and your dose; "dose N" sets the dose (ppm-minutes).
	UFUNCTION(Exec)
	void TD_Gas(const FString& What = TEXT(""), float Value = 0.f);

	// Console: how cold he is; TD_Cold 35.4 1 makes him that cold (33 to 37 degrees) and that wet (0 to 1).
	UFUNCTION(Exec)
	void TD_Cold(float CoreC = 0.f, float Wet = 0.f);

	// Console: how tired he is; TD_Tired 0.1 20 0.8 0.9 sets his breath (0 to 1), the hours he has been awake, hunger and thirst (0 to 1).
	UFUNCTION(Exec)
	void TD_Tired(float Breath = -1.f, float AwakeHours = 0.f, float Hunger = 0.f, float Thirst = 0.f);

	// Console: sleeps at once if Eli could right now (or TD_Sleep blink to trigger an immediate heavy-lid slow blink).
	UFUNCTION(Exec)
	void TD_Sleep(const FString& Arg = TEXT(""));

	// Turning emergency beacons in Mission 1.2: TD_Beacons steady|turn.
	UFUNCTION(Exec)
	void TD_Beacons(const FString& Mode = TEXT(""));

	// Rescue call-out and 4 s listening window (Mission 1.3): TD_Call.
	UFUNCTION(Exec)
	void TD_Call();

	// Console: where mission 1.1 (Mission/TDMissionBridge) is; "collapse" lets Low Bank go now, wherever you are; "van"
	// holds E on the crew's van (or on a spot like it in front of you, in a level without one).
	UFUNCTION(Exec)
	void TD_M11(const FString& What = TEXT(""));

	// Hold to crouch. IA_Crouch, mapped to C and Left Ctrl in IMC_Default by td_ue_setup_character.py.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Input")
	TObjectPtr<UInputAction> CrouchAction;

	// Hold to jog. IA_Jog, mapped to Left Shift in IMC_Default by td_ue_setup_character.py.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Input")
	TObjectPtr<UInputAction> JogAction;

	// On foot at a real person's pace, with a harness and kit on. These are the speeds straight ahead: sideways is
	// 85 % of that and backwards 65 %, you only jog forwards, and injuries slow all of it (UTDInjuryComponent).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Body", meta=(ClampMin="10", ForceUnits="cm/s"))
	float WalkSpeed = 150.f;     // a purposeful walk

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Body", meta=(ClampMin="10", ForceUnits="cm/s"))
	float JogSpeed = 330.f;      // a jog you can keep up for minutes

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Body", meta=(ClampMin="10", ForceUnits="cm/s"))
	float CrouchSpeed = 70.f;    // a careful shuffle near an edge

	UFUNCTION(BlueprintPure, Category="Body")
	bool IsJogging() const { return bJogging; }

	// While his input is off nobody hears that a key has come up. Whoever switches it on again calls this first, or he jogs without the key at his next step.
	void LetsGoOfKeys();

	// Water at your feet (World/TDWadeZone): its depth (cm) and the share of your pace it leaves you.
	void SetWading(float DepthCm, float SpeedMultiplier);
	float GetWadeDepth() const { return WadeDepthCm; }

	// Ledge mantle. Jump in front of a ledge whose top is MantleMinHeight..MantleMaxHeight above the soles
	// pulls the player up onto it instead of jumping. Works from standing, while falling slowly, and at the
	// top of a rope pitch (see bMantleOffRope).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mantle")
	bool bCanMantle = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mantle", meta=(ClampMin="0", Units="cm"))
	float MantleMinHeight = 50.f;    // lower than this is a step; the movement component handles it

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mantle", meta=(ClampMin="0", Units="cm"))
	float MantleMaxHeight = 190.f;   // an adult can haul up onto about head-plus-a-bit height

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mantle", meta=(ClampMin="0", Units="cm"))
	float MantleReach = 60.f;        // how far past the body a ledge can still be grabbed

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mantle", meta=(ClampMin="0"))
	float MantleMaxFallSpeed = 600.f; // falling faster than this, the hands cannot hold the edge

	// Top of a pitch: Jump while hanging on the rope at a lip you can reach unclips and hauls you over it.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Mantle")
	bool bMantleOffRope = true;

	UFUNCTION(BlueprintPure, Category="Mantle")
	bool IsMantling() const { return bMantling; }

	virtual void Tick(float DeltaSeconds) override;
	virtual void Jump() override;

protected:
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

private:
	void OnInteract(const FInputActionValue& Value);
	void OnInteractReleased(const FInputActionValue& Value);
	void OnJournal(const FInputActionValue& Value);
	void OnCrouchStarted(const FInputActionValue& Value);
	void OnCrouchCompleted(const FInputActionValue& Value);
	void OnJogStarted(const FInputActionValue& Value);
	void OnJogCompleted(const FInputActionValue& Value);

	// Sets the movement component's top speeds from WalkSpeed/JogSpeed/CrouchSpeed, the direction you're heading
	// against the way you face, and your injuries.
	void UpdateMoveSpeed();

	bool bWantsToJog = false;
	// TD_Walk: which way, and how far is left (cm)
	FVector DevWalkAlong = FVector::ZeroVector;
	float DevWalkLeft = 0.f;
	float DevWalkTime = 0.f;
	bool bJogging = false;
	float WadeDepthCm = 0.f;
	float WadeSpeed = 1.f;

	bool TryStartMantle();

	bool bMantling = false;
	float MantleTime = 0.f;
	float MantleDuration = 0.f;
	FVector MantleStart = FVector::ZeroVector;
	FVector MantleMid = FVector::ZeroVector;
	FVector MantleEnd = FVector::ZeroVector;
};
