// THE DROP - M0 rope test harness.
#include "TDRopeTestHarness.h"

#include "TDRiggingComponent.h"
#include "TDRopeComponent.h"
#include "Body/TDColdComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Body/TDTiredComponent.h"
#include "Interaction/TDInteractionComponent.h"
#include "Inventory/TDWorkbenchActor.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

ATDRopeTestHarness::ATDRopeTestHarness()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
}

void ATDRopeTestHarness::NotePressed(const FKey& Key)
{
	if (Key.IsValid() && !Key.IsMouseButton())      // a click says nothing: many hold a pad and still click New Game
	{
		bPadPrompts = Key.IsGamepadKey();
	}
}

UTDRopeComponent* ATDRopeTestHarness::FindOrAddRope(APawn* Pawn)
{
	if (Rope != nullptr && Rope->GetOwner() == Pawn)
	{
		return Rope;
	}
	Rope = Pawn->FindComponentByClass<UTDRopeComponent>();
	if (Rope == nullptr)
	{
		Rope = NewObject<UTDRopeComponent>(Pawn, TEXT("TDRope"));
		Pawn->AddInstanceComponent(Rope);
		Rope->RegisterComponent();   // calls BeginPlay: the pawn is already playing
	}
	return Rope;
}

UTDRiggingComponent* ATDRopeTestHarness::FindOrAddRigging(APawn* Pawn)
{
	if (Rigging != nullptr && Rigging->GetOwner() == Pawn)
	{
		return Rigging;
	}
	Rigging = Pawn->FindComponentByClass<UTDRiggingComponent>();
	if (Rigging == nullptr)
	{
		Rigging = NewObject<UTDRiggingComponent>(Pawn, TEXT("TDRigging"));
		Pawn->AddInstanceComponent(Rigging);
		Rigging->RegisterComponent();
	}
	return Rigging;
}

void ATDRopeTestHarness::Say(const FString& Written)
{
	FString Message = Written;
	if (bPadPrompts)
	{
		// The texts are written for the keys. V last: it becomes the pad's B, which is not the B of the keys.
		static const TCHAR* const Buttons[][2] = {{TEXT("[E]"), TEXT("[LT]")}, {TEXT("[F]"), TEXT("[RT]")}, {TEXT("[B]"), TEXT("[RB]")},
			{TEXT("[R]"), TEXT("[hold X]")}, {TEXT("[X]"), TEXT("[hold X]")}, {TEXT("[V]"), TEXT("[B]")}};
		for (const auto& Button : Buttons)
		{
			Message.ReplaceInline(Button[0], Button[1], ESearchCase::CaseSensitive);
		}
	}
	if (Message != LastAction)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD rope] says: %s"), *Message);
	}
	LastAction = Message;
	LastActionTime = GetWorld() != nullptr ? GetWorld()->GetTimeSeconds() : 0.f;
	if (!Message.IsEmpty() && GetWorld() != nullptr)
	{
		if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (const APawn* Pawn = PC->GetPawn())
			{
				if (UTDInteractionComponent* Hud = Pawn->FindComponentByClass<UTDInteractionComponent>())
				{
					Hud->ShowToast(FText::FromString(Message), 3.6f);
				}
			}
		}
	}
}

namespace
{
constexpr float PadClipHoldSeconds = 0.5f;   // hold X this long to clip in or out (a tap is Interact)

// The rope hangs from the bolt's eye, not the rock face: anchor points face along their surface normal (actor X).
// Clipping in at the face itself put the rope's first point in the rock, and it ran through the 1 m deck.
FVector BoltEye(const AActor* Marker, float StandOffCm)
{
	return Marker->GetActorLocation() + Marker->GetActorForwardVector() * StandOffCm;
}
} // namespace

bool ATDRopeTestHarness::ScriptRope(const FString& Mode, float Seconds)
{
	if (Mode == TEXT("clip"))
	{
		bScriptClip = true;
	}
	else if (Mode == TEXT("down"))
	{
		ScriptFeedSeconds = FMath::Max(0.1f, Seconds);
	}
	else if (Mode == TEXT("up"))
	{
		ScriptUpSeconds = FMath::Max(0.1f, Seconds);
	}
	else if (Mode == TEXT("lip"))
	{
		ScriptLipSeconds = FMath::Max(0.1f, Seconds);
	}
	else if (Mode == TEXT("out"))
	{
		bScriptOut = true;
	}
	else
	{
		return false;
	}
	return true;
}

bool ATDRopeTestHarness::FindNearestAnchor(const FVector& From, FVector& OutAnchor) const
{
	double BestDistSq = TNumericLimits<double>::Max();
	bool bFound = false;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(AnchorTag))
		{
			continue;
		}
		const FVector AnchorLocation = It->GetActorLocation();
		const double DistSq = FVector::DistSquared(From, AnchorLocation);
		if (DistSq < BestDistSq)
		{
			BestDistSq = DistSq;
			OutAnchor = BoltEye(*It, BoltEyeCm);
			bFound = true;
		}
	}
	return bFound;
}

bool ATDRopeTestHarness::FindAnchorOfType(const FVector& From, FName Type, float MaxDistCm, FVector& OutAnchor) const
{
	double BestDistSq = FMath::Square(static_cast<double>(MaxDistCm));
	bool bFound = false;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(AnchorTag) || !It->ActorHasTag(Type))
		{
			continue;
		}
		const FVector AnchorLocation = It->GetActorLocation();
		const double DistSq = FVector::DistSquared(From, AnchorLocation);
		if (DistSq < BestDistSq)
		{
			BestDistSq = DistSq;
			OutAnchor = BoltEye(*It, BoltEyeCm);
			bFound = true;
		}
	}
	return bFound;
}

void ATDRopeTestHarness::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UWorld* World = GetWorld();
	APlayerController* PC = World != nullptr ? World->GetFirstPlayerController() : nullptr;
	APawn* Pawn = PC != nullptr ? PC->GetPawn() : nullptr;
	if (Pawn == nullptr)
	{
		return;
	}
	UTDRopeComponent* RopeComp = FindOrAddRope(Pawn);
	UTDRiggingComponent* Rig = FindOrAddRigging(Pawn);
	if (bClipInAtStart && !bStartClipDone)
	{
		bStartClipDone = true;
		FVector Anchor;
		if (!RopeComp->IsClippedIn() && FindNearestAnchor(Pawn->GetActorLocation(), Anchor))
		{
			const float LengthCm = static_cast<float>(FVector::Dist(Anchor, Pawn->GetActorLocation())) + 5.f;
			RopeComp->ClipIn(Anchor, LengthCm);
			StartSlackTicks = 2;
			UE_LOG(LogTemp, Display, TEXT("[TD rope] start on rope: %.0f cm to the anchor at %s"), LengthCm, *Anchor.ToCompactString());
			Say(TEXT("On rope under the deck: [E] to go down, [F] to change over and climb"));
		}
	}
	// The start rope was measured straight to the anchor, but it may bend round edges on the way (the bridge's walkway
	// and slab): once the solver has found them, the rope is re-measured along its real path, or it starts stretched and
	// yanks the player up.
	if (StartSlackTicks > 0 && --StartSlackTicks == 0 && RopeComp->IsClippedIn())
	{
		RopeComp->SlackenFromHere(5.f);
	}
	const bool bScriptClipNow = bScriptClip;
	const bool bScriptOutNow = bScriptOut;
	const bool bScriptFeed = ScriptFeedSeconds > 0.f;
	bScriptClip = bScriptOut = false;
	ScriptFeedSeconds = FMath::Max(0.f, ScriptFeedSeconds - DeltaSeconds);
	const bool bScriptUp = ScriptUpSeconds > 0.f;
	const bool bScriptLip = ScriptLipSeconds > 0.f;
	ScriptUpSeconds = FMath::Max(0.f, ScriptUpSeconds - DeltaSeconds);
	ScriptLipSeconds = FMath::Max(0.f, ScriptLipSeconds - DeltaSeconds);
	ScriptPulse -= DeltaSeconds;
	const bool bScriptPress = (bScriptUp || bScriptLip) && ScriptPulse <= 0.f;
	if (bScriptPress)
	{
		ScriptPulse = 0.5f;
	}
	// The body: winded right after a hit (hands no use for a moment), slower when hurt, nothing at all when dead.
	const UTDInjuryComponent* Body = Pawn->FindComponentByClass<UTDInjuryComponent>();
	const bool bCanAct = Body == nullptr || (!Body->IsDead() && !Body->IsWinded());
	// Workbench upgrades to the rope kit: a tuned footloop climbs quicker, re-tied cowstails rig quicker, protectors at
	// the edges halve the wear.
	const TD::Craft::RopeTuning Kit = TD::Craft::RopeFor(TDBench::Finished(Pawn));
	const UTDColdComponent* Chill = Pawn->FindComponentByClass<UTDColdComponent>();
	const UTDTiredComponent* Tired = Pawn->FindComponentByClass<UTDTiredComponent>();
	const float ClimbRate = (Body != nullptr ? FMath::Max(0.1f, Body->GetClimbRateMultiplier()) : 1.f) * static_cast<float>(Kit.ClimbRate)
		* (Chill != nullptr ? Chill->GetRopeSpeed() : 1.f) * (Tired != nullptr ? Tired->GetClimbSpeed() : 1.f);
	Rig->TimeScale = (Body != nullptr ? Body->GetRigTimeMultiplier() : 1.f) * static_cast<float>(Kit.RigTime);
	{
		TD::Rope::RopeParams P = RopeComp->GetSolver().GetParams();
		const double Wear = TD::Rope::RopeParams().AbrasionEnergyToFail / FMath::Max(Kit.EdgeWear, 0.05);
		if (P.AbrasionEnergyToFail != Wear)
		{
			P.AbrasionEnergyToFail = Wear;
			RopeComp->GetSolver().SetParams(P);
		}
	}
	if (Body != nullptr && Body->IsDead())
	{
		RopeComp->SetFeed(0.f);
		return;
	}

	// Pad (Dec 13): LT is the brake handle, as far as you pull it; RT climbs; RB rebelay, B deviation, R3 backs out of
	// rigging; hold X to clip in or out.
	const UTDInteractionComponent* Uses = Pawn->FindComponentByClass<UTDInteractionComponent>();
	const bool bXDown = PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Left);
	bXUses = bXDown && (bXUses || (Uses != nullptr && Uses->IsHoldingInteract()));      // whoever checks somebody's harness with it does not clip in at the bolt beside him
	const bool bHeldX = bXDown && !bXUses;
	const bool bPadClip = bHeldX && ClipHold < PadClipHoldSeconds && ClipHold + DeltaSeconds >= PadClipHoldSeconds;
	ClipHold = bHeldX ? ClipHold + DeltaSeconds : 0.f;
	// The sticks count as well: whoever only walks and looks around with a pad has said enough. 0.4 is far beyond what a worn stick does by itself.
	const auto Pushed = [PC](const FKey& Axis) { return FMath::Abs(PC->GetInputAnalogKeyState(Axis)) > 0.4f; };
	if (PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Left) || PC->WasInputKeyJustPressed(EKeys::Gamepad_LeftTrigger)
		|| PC->WasInputKeyJustPressed(EKeys::Gamepad_RightTrigger) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom)
		|| Pushed(EKeys::Gamepad_LeftX) || Pushed(EKeys::Gamepad_LeftY) || Pushed(EKeys::Gamepad_RightX) || Pushed(EKeys::Gamepad_RightY))
	{
		bPadPrompts = true;
	}
	else if (PC->WasInputKeyJustPressed(EKeys::R) || PC->WasInputKeyJustPressed(EKeys::E) || PC->WasInputKeyJustPressed(EKeys::F)
		|| PC->WasInputKeyJustPressed(EKeys::W) || PC->WasInputKeyJustPressed(EKeys::A) || PC->WasInputKeyJustPressed(EKeys::S)
		|| PC->WasInputKeyJustPressed(EKeys::D))
	{
		bPadPrompts = false;
	}
	const bool bClipToggleUsed = bPadClip;
	bool bJustClipped = false;
	const bool bKeysTaken = Uses != nullptr && Uses->AreKeysTaken();      // R sets the haul's pulley back just now
	// E lets the rope run, and E uses things. What he has taken hold of keeps the key until it comes up again: a bolt beside him on the rope could never be set
	// by somebody who slides past it.
	const bool bEDown = PC->IsInputKeyDown(EKeys::E);
	bEUses = bEDown && (bEUses || (Uses != nullptr && Uses->IsHoldingInteract()));
	const bool bERope = bEDown && !bEUses;
	if (((PC->WasInputKeyJustPressed(EKeys::R) && !bKeysTaken) || bScriptClipNow || (bPadClip && !RopeComp->IsClippedIn())) && !RopeComp->IsClippedIn())
	{
		FVector Anchor;
		const bool bAnchor = FindNearestAnchor(Pawn->GetActorLocation(), Anchor);
		if (bAnchor && ClipReachCm > 0.f && FVector::Dist2D(Anchor, Pawn->GetActorLocation()) > ClipReachCm)
		{
			Say(TEXT("Too far to clip in: get to the master point"));
		}
		else if (bAnchor)
		{
			const float LengthCm = static_cast<float>(FVector::Dist(Anchor, Pawn->GetActorLocation())) + SlackOnClipInCm;
			RopeComp->ClipIn(Anchor, LengthCm);
			bJustClipped = true;
			if (Anchor.Z - Pawn->GetActorLocation().Z > 200.f)   // clipping in from below: ascenders on, to climb
			{
				RopeComp->SetOnAscenders(true);
				Say(bPadPrompts ? TEXT("On your ascenders: hold RT to climb") : TEXT("On your ascenders: hold F to climb"));
			}
		}
	}
	if ((PC->WasInputKeyJustPressed(EKeys::X) || bScriptOutNow || (bClipToggleUsed && !bJustClipped)) && RopeComp->IsClippedIn())
	{
		if (Rig->IsRigging())
		{
			Say(TEXT("Finish or back out of the rigging first"));
		}
		else if (RopeComp->IsWeighted())
		{
			Say(TEXT("Your weight is on the rope: stand on something before taking the descender off"));
		}
		else
		{
			RopeComp->ClipOut();
		}
	}

	if (RopeComp->IsClippedIn())
	{
		// The rope component holds the descender locked and ignores these while the hands are busy rigging.
		// Winded: the brake hand lets go and the descender locks.
		const bool bFast = PC->IsInputKeyDown(EKeys::LeftShift);
		const float Brake = PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis);   // 0 held fast .. 1 let right off
		const ETDRigTask RigTask = Rig->GetTask();
		// LT is also the pad's changeover-to-descend button. Coming off the ascenders with the trigger still pulled would
		// open the descender wide, so the pad's feed stays shut until the trigger has been let go once: a fresh grip on
		// the brake.
		if (RopeComp->IsOnAscenders() || RigTask != ETDRigTask::None)
		{
			bPadFeedLatched = true;
		}
		else if (Brake < 0.1f)
		{
			bPadFeedLatched = false;
		}
		const float PadFeed = bPadFeedLatched ? 0.f : Brake >= 0.95f ? 1.f : ControlledFeed * FMath::Clamp((Brake - 0.08f) / 0.8f, 0.f, 1.f);
		RopeComp->SetFeed(!bCanAct ? 0.f : (bERope || bScriptFeed) ? (bFast ? 1.f : ControlledFeed) : PadFeed);

		AscendCooldown = FMath::Max(0.f, AscendCooldown - DeltaSeconds);
		// Changeovers: F on the descender starts going over to the ascenders, E on the ascenders back to the
		// descender; the same key then takes each next step.
		const bool bUpPress = PC->WasInputKeyJustPressed(EKeys::F) || PC->WasInputKeyJustPressed(EKeys::Gamepad_RightTrigger)
			|| (bScriptUp && bScriptPress);
		const bool bDownPress = (PC->WasInputKeyJustPressed(EKeys::E) && !bEUses) || PC->WasInputKeyJustPressed(EKeys::Gamepad_LeftTrigger);
		const bool bUpKey = bUpPress && (!RopeComp->IsOnAscenders() || RigTask == ETDRigTask::ChangeToUp);
		const bool bDownKey = bDownPress && (RopeComp->IsOnAscenders() || RigTask == ETDRigTask::ChangeToDown);
		if ((bUpKey || bDownKey) && !bCanAct)
		{
			Say(TEXT("Winded: give it a moment"));
		}
		else if (bUpKey || bDownKey)
		{
			const ETDRigTask Mine = bUpKey ? ETDRigTask::ChangeToUp : ETDRigTask::ChangeToDown;
			const bool bOk = RigTask == Mine ? Rig->AdvanceStep() : (!Rig->IsRigging() && Rig->BeginChangeover(bUpKey));
			// Pressed too early, it goes on saying what his hands are at: "still on this step" took that away from whoever needed it most.
			Say(bOk || (RigTask == Mine && Rig->IsStepRunning()) ? UTDRiggingComponent::GetStepText(Rig->GetStep())
			        : (Rig->IsRigging() && RigTask != Mine ? FString(TEXT("Finish what you're rigging first")) : Rig->GetLastProblemText()));
		}
		else if (bCanAct && RopeComp->IsOnAscenders() && (PC->IsInputKeyDown(EKeys::F) || PC->IsInputKeyDown(EKeys::Gamepad_RightTrigger) || bScriptUp)
			&& AscendCooldown <= 0.f && !Rig->IsRigging())
		{
			if (!RopeComp->AscendStep(AscendStrokeCm))
			{
				// the usual reason in play: the body is jammed under an edge the rope bends over
				Say(bPadPrompts ? TEXT("Not going up: if you're under an edge, [RB] to get over the lip")
				                : TEXT("Not going up: if you're under an edge, [B] to get over the lip"));
			}
			AscendCooldown = AscendStrokeInterval / ClimbRate;
		}

		// Rigging on the way down, one deliberate step per key press.
		const bool bRebelay = PC->WasInputKeyJustPressed(EKeys::B) || PC->WasInputKeyJustPressed(EKeys::Gamepad_RightShoulder)
			|| (bScriptLip && bScriptPress);
		const bool bDeviation = PC->WasInputKeyJustPressed(EKeys::V) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Right);
		if ((bRebelay || bDeviation) && !bCanAct)
		{
			Say(TEXT("Winded: give it a moment"));
		}
		else if (bRebelay || bDeviation)
		{
			const ETDRigTask Task = Rig->GetTask();
			const bool bSameKind = bRebelay ? (Task == ETDRigTask::Rebelay || Task == ETDRigTask::RebelayUp || Task == ETDRigTask::LipUp || Task == ETDRigTask::KnotDown || Task == ETDRigTask::KnotUp)
			                                : (Task == ETDRigTask::Deviation || Task == ETDRigTask::DeviationUp);
			const TCHAR* WantName = bRebelay ? TEXT("rebelay") : TEXT("deviation");
			bool bOk = false;
			bool bAsked = false;
			if (Rig->IsRigging())
			{
				if (bSameKind)
				{
					bOk = Rig->AdvanceStep();
					bAsked = true;
				}
				else
				{
					Say(TEXT("Finish what you're rigging first"));
				}
			}
			else
			{
				// Climbing up to a knot or deviation that is already rigged: pass it. Otherwise rig a new one at a bolt.
				bOk = bRebelay ? Rig->BeginRebelayUp() : Rig->BeginDeviationUp();
				// The knot between two ropes, within a metre: that is what he means, unless there is a bolt to rig.
				const bool bJoint = !bOk && bRebelay && (RopeComp->IsOnAscenders() ? RopeComp->GetJointAboveCm() : RopeComp->GetJointBelowCm()) < 100.0;
				if (bJoint) { bOk = Rig->BeginKnot(); }
				// No knot above but the rope bends over an edge just above: get over the lip.
				if (!bOk && bRebelay && RopeComp->IsOnAscenders())
				{
					bOk = Rig->BeginLipUp();
				}
				bAsked = bOk;
				const FString UpProblem = Rig->GetLastProblemText();
				FVector Bolt = FVector::ZeroVector;
				TArray<FVector> RopeLine;
				RopeComp->GetRopePoints(RopeLine, 1);
				const bool bFound = !bOk && !bJoint && FindAnchorOfType(Pawn->GetActorLocation(), bRebelay ? FName(TEXT("rebelay")) : FName(TEXT("deviation")), BoltSearchRadiusCm, Bolt);
				// The bolt you are already hanging from (your rebelay knot): say how to pass it, not that it's rigged.
				const bool bOwnKnot = bFound && bRebelay && RopeComp->GetPitchesAbove() > 0 && RopeLine.Num() > 0 &&
					FVector::Dist(RopeLine[0], Bolt) < 60.0;
				if (bJoint)
				{
					bAsked = true;
				}
				else if (bOwnKnot)
				{
					Say(UpProblem);
				}
				else if (bFound)
				{
					bOk = bRebelay ? Rig->BeginRebelay(Bolt) : Rig->BeginDeviation(Bolt);
					bAsked = true;
				}
				else if (!bOk)
				{
					// On the way up he means the edge above him, not a bolt: say what is wrong with that ("Hang still first").
					Say(bRebelay && RopeComp->IsOnAscenders() && !UpProblem.IsEmpty() ? UpProblem : FString::Printf(TEXT("No %s bolt here"), WantName));
				}
			}
			if (bOk)
			{
				Say(UTDRiggingComponent::GetStepText(Rig->GetStep()));
			}
			else if (bAsked)
			{
				Say(Rig->IsStepRunning() ? UTDRiggingComponent::GetStepText(Rig->GetStep()) : Rig->GetLastProblemText());
			}
			UE_LOG(LogTemp, Display, TEXT("[TD rope] %s %s | %s | climber z %.0f cm | tension %.0f N | anchor %.0f N"),
				WantName, bOk ? TEXT("ok") : TEXT("refused"), *LastAction, Pawn->GetActorLocation().Z,
				RopeComp->GetTensionNewtons(), RopeComp->GetAnchorLoadNewtons());
		}
		if ((PC->WasInputKeyJustPressed(EKeys::BackSpace) || PC->WasInputKeyJustPressed(EKeys::Gamepad_RightThumbstick)) && Rig->IsRigging())
		{
			Say(Rig->CancelRigging() ? FString(TEXT("Backed out: everything unclipped")) : Rig->GetLastProblemText());
		}
	}

	// A procedure that ended on its own: finished, or abandoned.
	if (bWasRigging && !Rig->IsRigging())
	{
		// What was refused on the way (a key pressed too early) is no problem any more once the whole thing is done: it used to hide the closing words.
		const FString Problem = Rig->GetLastCompletedTask() != ETDRigTask::None ? FString() : Rig->GetLastProblemText();
		if (!Problem.IsEmpty())
		{
			Say(Problem);
		}
		else if (Rig->GetLastCompletedTask() == ETDRigTask::ChangeToUp)
		{
			Say(TEXT("You're on your ascenders. Hold [F] to climb"));
		}
		else if (Rig->GetLastCompletedTask() == ETDRigTask::ChangeToDown)
		{
			Say(TEXT("You're on your descender. Hold [E] to go down"));
		}
		else if (Rig->GetLastCompletedTask() == ETDRigTask::Rebelay)
		{
			Say(TEXT("Rebelay rigged: you're on the rope below the knot. [E] to carry on down"));
		}
		else if (Rig->GetLastCompletedTask() == ETDRigTask::Deviation)
		{
			Say(TEXT("Deviation rigged: the rope runs through it now"));
		}
		else if (Rig->GetLastCompletedTask() == ETDRigTask::RebelayUp)
		{
			Say(TEXT("Past the rebelay: you're on the rope above it. [F] to climb on"));
		}
		else if (Rig->GetLastCompletedTask() == ETDRigTask::DeviationUp)
		{
			Say(TEXT("Past the deviation, and it's clipped back in below you"));
		}
		else if (Rig->GetLastCompletedTask() == ETDRigTask::KnotDown)
		{
			Say(TEXT("Past the knot: you're on the next rope. [E] to carry on down"));
		}
		else if (Rig->GetLastCompletedTask() == ETDRigTask::KnotUp)
		{
			Say(TEXT("Past the knot. [F] to climb on"));
		}
		UE_LOG(LogTemp, Display, TEXT("[TD rope] rigging ended | %s | climber z %.0f cm | tension %.0f N | anchor %.0f N"),
			*LastAction, Pawn->GetActorLocation().Z, RopeComp->GetTensionNewtons(), RopeComp->GetAnchorLoadNewtons());
	}
	bWasRigging = Rig->IsRigging();
	// against the knot between two ropes: say so once
	const bool bJointNow = RopeComp->IsClippedIn() && RopeComp->IsAtJoint();
	if (bJointNow && !bWasAtJoint)
	{
		Say(RopeComp->IsOnAscenders() ? TEXT("The knot between the ropes: [B] to get past it") : TEXT("You've run into the knot. [F] change over, climb a little, change back, then [B]"));
	}
	bWasAtJoint = bJointNow;

	if (bShowReadout && GEngine != nullptr)
	{
		const uint64 Key = static_cast<uint64>(GetUniqueID()) * 4;
		const FString Readout = RopeComp->IsClippedIn()
			? FString::Printf(TEXT("ROPE  tension %.0f N | anchor %.0f N | feed %.0f cm/s | edge wear %.0f%% | rope left %s    %s  %s"),
				RopeComp->GetTensionNewtons(), RopeComp->GetAnchorLoadNewtons(), RopeComp->GetFeedSpeed(), RopeComp->GetRopeDamage() * 100.f,
				RopeComp->GetRopeLeftCm() > 1.0e8f ? TEXT("-") : (RopeComp->GetRopeLeftCm() < 5.f ? TEXT("0 m: ON THE KNOT")
					: *FString::Printf(TEXT("%.1f m"), RopeComp->GetRopeLeftCm() / 100.f)),
				bPadPrompts ? (RopeComp->IsOnAscenders() ? TEXT("ON ASCENDERS  [RT] climb  [LT] change over to descend")
				                                         : TEXT("ON DESCENDER  [LT] brake off, as far as you pull  [RT] change over to climb"))
				            : (RopeComp->IsOnAscenders() ? TEXT("ON ASCENDERS  [F] climb  [E] change over to descend")
				                                         : TEXT("ON DESCENDER  [E] brake off  [Shift+E] fast  [F] change over to climb")),
				bPadPrompts ? TEXT("[RB] rebelay  [B] deviation  [hold X] unclip") : TEXT("[B] rebelay  [V] deviation  [X] unclip"))
			: FString(bPadPrompts ? TEXT("ROPE  not clipped in    [hold X] clip in to the nearest anchor")
			                      : TEXT("ROPE  not clipped in    [R] clip in to the nearest anchor"));
		GEngine->AddOnScreenDebugMessage(Key, 0.f, FColor::White, Readout);

		if (Rig->IsRigging())
		{
			const float Duration = FMath::Max(0.01f, Rig->GetStepDurationSeconds());
			const int32 Filled = FMath::Clamp(FMath::RoundToInt(10.f * Rig->GetStepElapsedSeconds() / Duration), 0, 10);
			const ETDRigTask Task = Rig->GetTask();
			const bool bRebelayTask = Task == ETDRigTask::Rebelay || Task == ETDRigTask::RebelayUp;
			const TCHAR* Key1 = bRebelayTask ? TEXT("B") : TEXT("V");
			const TCHAR* TaskName = Task == ETDRigTask::Rebelay ? TEXT("rebelay")
				: Task == ETDRigTask::RebelayUp ? TEXT("rebelay, going up")
				: Task == ETDRigTask::Deviation ? TEXT("deviation")
				: Task == ETDRigTask::ChangeToUp ? TEXT("changeover to climbing")
				: Task == ETDRigTask::ChangeToDown ? TEXT("changeover to descending")
				: Task == ETDRigTask::LipUp ? TEXT("over the lip") : TEXT("deviation, going up");
			FString Line = FString::Printf(TEXT("RIG  %s %d/%d  %s  [%s%s] %.0f/%.0f s"),
				TaskName,
				Rig->GetStepNumber(), Rig->GetStepCount(), *UTDRiggingComponent::GetStepText(Rig->GetStep()),
				*FString::ChrN(Filled, TEXT('#')), *FString::ChrN(10 - Filled, TEXT('.')),
				Rig->GetStepElapsedSeconds(), Rig->GetStepDurationSeconds());
			if (!Rig->IsStepRunning() && Rig->GetNextStep() != ETDRigStep::None)
			{
				Line += FString::Printf(TEXT("    next: [%s] %s"), Key1, *UTDRiggingComponent::GetStepText(Rig->GetNextStep()));
			}
			if (Rig->CanCancel())
			{
				Line += TEXT("    [Backspace] back out");
			}
			GEngine->AddOnScreenDebugMessage(Key + 1, 0.f, FColor::Yellow, Line);
		}
		if (World->GetTimeSeconds() - LastActionTime < 4.f)
		{
			GEngine->AddOnScreenDebugMessage(Key + 2, 0.f, FColor::Cyan, LastAction);
		}
	}
}
