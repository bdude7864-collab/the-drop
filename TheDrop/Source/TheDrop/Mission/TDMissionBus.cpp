// THE DROP - mission 1.4 in a level. See TDMissionBus.h.
#include "Mission/TDMissionBus.h"

#include "Body/TDInjuryComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Cast/TDHumanComponent.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Mission/TDCasualty.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDHaulRig.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"
#include "World/TDBusShift.h"
#include "World/TDRockfallZone.h"
#include "World/TDSqueeze.h"

#define LOCTEXT_NAMESPACE "TDMissionBus"

namespace
{
	namespace B41 = TD::Mission::Bus41;

	FAutoConsoleCommandWithWorldAndArgs CommandM14(TEXT("TD_M14"), TEXT("Mission 1.4: TD_M14 step | goto <step> | auto [feet] [quit] [from <stage>]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionBus> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m14] no mission 1.4 in this level"));
		}));
}

ATDMissionBus::ATDMissionBus()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ATDMissionBus::BeginPlay()
{
	Super::BeginPlay();
	for (ATDMissionSpot* Spot : {FreeSeat.Get(), Carry.Get(), StrapGareth.Get(), StrapJoyce.Get(), Winch.Get(), RideUp.Get()})
	{
		if (Spot != nullptr)
		{
			Spot->SetEnabled(false);
			Spot->OnUsed.AddUObject(this, &ATDMissionBus::HandleSpot);
		}
	}
	for (ATDCasualty* State : {CallumState.Get(), JoyceState.Get(), GarethState.Get()})
	{
		if (State != nullptr) { State->OnBand.AddUObject(this, &ATDMissionBus::HandleBand); }
	}
	if (Rig != nullptr)
	{
		Rig->OnRigged.AddUObject(this, &ATDMissionBus::HandleRig);
		Rig->OnArrived.AddUObject(this, &ATDMissionBus::HandleRig);
		Rig->OnUp.AddUObject(this, &ATDMissionBus::HandleUp);
	}
	if (BackWindow != nullptr) { BackWindow->OnBroken.AddWeakLambda(this, [this]() { bPaneOut = true; }); }
	if (Bus != nullptr) { Bus->OnGone.AddUObject(this, &ATDMissionBus::HandleGone); }
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It)
	{
		Harness = *It;
		It->bShowReadout = false;
		It->ClipReachCm = 260.f;
		break;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.4 bus 41: officer %s, passengers %s %s %s, bus %s, window %s, haul %s, stones %s %s, spots %d of 6, rope harness %s"), *GetNameSafe(Captain),
		*GetNameSafe(CallumState), *GetNameSafe(JoyceState), *GetNameSafe(GarethState), *GetNameSafe(Bus), *GetNameSafe(BackWindow), *GetNameSafe(Rig), *GetNameSafe(WallZone), *GetNameSafe(ShelfZone),
		(FreeSeat != nullptr) + (Carry != nullptr) + (StrapGareth != nullptr) + (StrapJoyce != nullptr) + (Winch != nullptr) + (RideUp != nullptr), Harness.IsValid() ? TEXT("yes") : TEXT("NO"));
}

void ATDMissionBus::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UTDTalkComponent* Talk = BoundTalk.Get())
	{
		Talk->OnOutcome.RemoveAll(this);
		Talk->OnEnded.RemoveAll(this);
	}
	if (ATDCharacter* Who = BoundTo.Get())
	{
		if (Who->Injury != nullptr) { Who->Injury->ComeTo = nullptr; }
	}
	Super::EndPlay(EndPlayReason);
}

void ATDMissionBus::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who)
	{
		return;
	}
	BoundTo = Who;
	if (UTDTalkComponent* Old = BoundTalk.Get())
	{
		Old->OnOutcome.RemoveAll(this);
		Old->OnEnded.RemoveAll(this);
	}
	BoundTalk = Who->Talk.Get();
	if (Who->Talk != nullptr)
	{
		Who->Talk->OnOutcome.AddUObject(this, &ATDMissionBus::HandleOutcome);
		Who->Talk->OnEnded.AddUObject(this, &ATDMissionBus::HandleTalkEnded);
	}
	SafePlace = Who->GetActorLocation();
	SafeFacing = Who->GetControlRotation();
	if (Who->Injury != nullptr)
	{
		TWeakObjectPtr<ATDMissionBus> Self(this);
		TWeakObjectPtr<ATDCharacter> Body(Who);
		Who->Injury->ComeTo = [Self, Body]() { return Self.IsValid() && Body.IsValid() && Self->ComeTo(Body.Get(), TEXT("a fatal fall")); };
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.4 begins with the player at %s"), *Who->GetActorLocation().ToCompactString());
}

ATDPerson* ATDMissionBus::PersonOf(const ATDCasualty* State) const
{
	return State != nullptr ? State->Person.Get() : nullptr;
}

FVector ATDMissionBus::InBus(const FVector& At) const
{
	return Bus != nullptr ? Bus->GetBus().InverseTransformPositionNoScale(At) : FVector(1.0e5, 0.0, 0.0);
}

bool ATDMissionBus::IsUsingPad() const
{
	return Harness.IsValid() && Harness->IsUsingPad();
}

bool ATDMissionBus::IsBusy(const ATDCharacter* Who) const
{
	if (CutPhase != 0 || (Who->Talk != nullptr && Who->Talk->IsTalking()) || (Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract()) || (Rig != nullptr && Rig->IsAtRope()))
	{
		return true;
	}
	const FString Up = Who->Interaction != nullptr ? Who->Interaction->GetToast().ToString() : FString();
	return !Up.IsEmpty() && Up != LastPrompt;
}

void ATDMissionBus::Say(const TCHAR* Row) const
{
	if (BoundTo.IsValid() && BoundTo->Radio != nullptr)
	{
		const bool bOk = BoundTo->Radio->Say(FName(Row));
		UE_LOG(LogTemp, Display, TEXT("[TD mission] radio %s%s"), Row, bOk ? TEXT("") : TEXT(": not in the line table"));
	}
}

// ------------------------------------------------------------------ what has happened
void ATDMissionBus::HandleOutcome(FName Outcome, AActor* /*With*/)
{
	if (Outcome == FName(TEXT("M14_Go"))) { bGoSaid = true; }
}

void ATDMissionBus::HandleTalkEnded(AActor* With)
{
	ATDPerson* Speaker = Cast<ATDPerson>(With);
	if (Speaker == nullptr || (Speaker == Captain && !bGoSaid))
	{
		return;       // Ruiz can be asked again until she has said go
	}
	const FName Row = Speaker->TalkFirst;
	Speaker->TalkFirst = NAME_None;
	if (Speaker == PersonOf(JoyceState) && LastStep == EStep::Joyce && Row == FName(TEXT("M14_Joyce_02")))
	{
		bJoyceTalked = true;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(TEXT("TD_JoycesBag"))) { It->SetActorHiddenInGame(true); }      // he has it
		}
	}
	else if (Speaker == PersonOf(CallumState) && Row == FName(TEXT("M14_Callum_02")))
	{
		bHelps = true;
	}
	else if (Speaker == PersonOf(CallumState) && Row == FName(TEXT("M14_Callum_03")))
	{
		// he climbs out by himself, and the crew takes him up
		Cut(0.9f, 2.6f, 1.2f, [this]() { Hide(PersonOf(CallumState)); bCallumUp = true; }, TEXT("S_TD_Squeeze"));
	}
}

void ATDMissionBus::HandleBand(ATDCasualty* On, int32 Band)
{
	const int32 Right = On->GetRightBand();
	ToldIn = -1.f;
	if (Band != Right && LastStep <= EStep::Rig)
	{
		// nobody is told off: she only asks
		ToldRow = Band < Right ? FName(TEXT("M14_Triage_TooHigh")) : On->bBleeds ? FName(TEXT("M14_Triage_TooLow")) : FName(TEXT("M14_Ruiz_Order"));
		ToldIn = 1.6f;
	}
}

void ATDMissionBus::HandleRig(ATDHaulRig* /*On*/)
{
	SyncSpots();
}

void ATDMissionBus::HandleUp(ATDHaulRig* On)
{
	if (!bGarethUp && bGarethIn)
	{
		bGarethUp = true;
		On->NextLoad(KgJoyce, LineJoyce, JoyceInBus, {});
	}
	else if (bJoyceIn)
	{
		bJoyceUp = true;
	}
}

void ATDMissionBus::Hide(ATDPerson* Whom)
{
	if (Whom != nullptr)
	{
		Whom->TalkFirst = NAME_None;
		Whom->SetActorHiddenInGame(true);
		Whom->SetActorEnableCollision(false);
	}
}

void ATDMissionBus::HandleSpot(ATDMissionSpot* Spot)
{
	const auto Sound = [this](const TCHAR* Name, const FVector& At, float Loud, float Pitch)
	{
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/Bus/%s.%s"), Name, Name), nullptr, LOAD_Quiet | LOAD_NoWarn)) { UGameplayStatics::PlaySoundAtLocation(this, S, At, Loud, Pitch); }
	};
	if (Spot == FreeSeat)
	{
		bSeatFree = true;
		Sound(TEXT("S_TD_Haul_Caught"), Spot->GetActorLocation(), 1.f, 0.8f);
		if (Bus != nullptr)
		{
			Bus->Nudge(DriverSeat, FVector(-13.0, 0.0, 0.0), 0.14f);
			Bus->Nudge(PersonOf(GarethState), FVector(-13.0, 0.0, 0.0), 0.16f);
		}
		if (ATDPerson* Gareth = PersonOf(GarethState))
		{
			FTDRestingMood Hurt;
			Hurt.Mood = ETDMood::Pain;
			Hurt.Strength = 1.f;
			if (UTDHumanComponent* Human = Gareth->FindComponentByClass<UTDHumanComponent>()) { Human->SetRestingMood(Hurt); }
		}
	}
	else if (Spot == Carry && Rig != nullptr)
	{
		const bool bForGareth = !bGarethUp;
		Cut(0.6f, 1.5f, 0.9f, [this, bForGareth]()
		{
			if (Rig != nullptr) { Rig->TakeIn(); PutBeside(bForGareth ? BesideGareth : BesideJoyce, Rig->GetLoadAt()); }
			SyncSpots();
		}, TEXT("S_TD_Haul_Scrape"));
	}
	else if (Spot == StrapGareth || Spot == StrapJoyce)
	{
		const bool bForGareth = Spot == StrapGareth;
		Cut(0.5f, 0.9f, 0.7f, [this, bForGareth]()
		{
			Hide(PersonOf(bForGareth ? GarethState : JoyceState));
			(bForGareth ? bGarethIn : bJoyceIn) = true;
			if (Rig != nullptr) { Rig->SetHelpers(bForGareth || !bHelps ? 0 : 1); Rig->StrapIn(); }
		}, TEXT("S_TD_Haul_Clamp"));
	}
	else if (Spot == Winch && Rig != nullptr)
	{
		Rig->WinchUp(!bGarethUp);
		if (!bGarethUp) { Say(TEXT("M14_Osei_Up")); }
	}
	else if (Spot == RideUp)
	{
		bCalled = true;
	}
	SyncSpots();
}

// Which of the things to use can be used now.
void ATDMissionBus::SyncSpots()
{
	const ETDHaulStage Stage = Rig != nullptr ? Rig->GetStage() : ETDHaulStage::Away;
	const auto Set = [](ATDMissionSpot* Spot, bool bOn) { if (Spot != nullptr && Spot->bEnabled != bOn) { Spot->SetEnabled(bOn); } };
	const bool bFree = CutPhase == 0;
	Set(FreeSeat, bFree && !bSeatFree && !bGarethIn && LastStep >= EStep::Rig && GarethState != nullptr && !GarethState->IsBleeding());
	Set(Carry, bFree && Stage == ETDHaulStage::Rigged && ((LastStep == EStep::Free && bSeatFree) || (LastStep == EStep::Joyce && bJoyceTalked)));
	Set(StrapGareth, bFree && Stage == ETDHaulStage::Inside && !bGarethIn && bSeatFree);
	Set(StrapJoyce, bFree && Stage == ETDHaulStage::Inside && bGarethUp && !bJoyceIn);
	Set(Winch, bFree && Stage == ETDHaulStage::Arrived);
	Set(RideUp, bFree && LastStep == EStep::Up && !bCalled);
}

// ------------------------------------------------------------------ every frame
void ATDMissionBus::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr)
	{
		return;
	}
	BindTo(Who);
	const FVector At = Who->GetActorLocation(), Mine = InBus(At);
	const UCharacterMovementComponent* Move = Who->GetCharacterMovement();
	const bool bDead = Who->Injury != nullptr && Who->Injury->IsDead();
	const bool bInside = Bus != nullptr && !Bus->IsGone() && Bus->IsInside(At);
	bool bFeet = Move != nullptr && Move->IsMovingOnGround();
	if (!bFeet && !bDead && Who->Rope != nullptr && Who->Rope->IsClippedIn() && Shelf.IsInsideOrOn(At))
	{
		// with the rope still on he stands there as well once the ground is under his boots
		FCollisionQueryParams Q(SCENE_QUERY_STAT(TDBusFeet), false, Who);
		FHitResult Hit;
		bFeet = GetWorld()->SweepSingleByChannel(Hit, At, At - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 14.0), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(14.f), Q) && Hit.ImpactNormal.Z > 0.5;
	}
	const bool bThere = !bDead && (bInside || Shelf.IsInsideOrOn(At)) && bFeet;
	OnShelfFor = bThere ? OnShelfFor + DeltaSeconds : 0.f;
	bEverOnShelf |= OnShelfFor > 0.4f;
	const bool bTalks = Who->Radio != nullptr && Who->Radio->IsTalking();

	B41::Input In;
	In.bGoSaid = bGoSaid;
	In.bOnRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	In.bWeighted = Who->Rope != nullptr && Who->Rope->IsWeighted();
	In.BelowLip = (LipZ - At.Z) / 100.0;
	In.bOnShelf = OnShelfFor > 0.4f;
	In.ToBus = bInside ? 0.0 : BackWindow != nullptr ? FVector::Dist(At, BackWindow->GetActorLocation()) / 100.0 : 100.0;
	In.bInBus = bInside;
	In.PastMiddle = Mine.X / 100.0;
	In.bPaneOut = bPaneOut || BackWindow == nullptr || !BackWindow->IsPaneWhole();
	const ATDCasualty* States[3] = {CallumState, JoyceState, GarethState};
	for (int32 I = 0; I < 3; ++I) { In.Bands[I] = States[I] != nullptr ? States[I]->GetBand() : 1; }
	In.bBleeds = GarethState != nullptr && GarethState->IsBleeding();
	In.bRigged = Rig == nullptr || Rig->IsRigged();
	In.bSeatFree = bSeatFree;
	In.bStretcherIn = Rig != nullptr && Rig->GetStage() == ETDHaulStage::Inside;
	In.bGarethIn = bGarethIn;
	In.Moved = Rig != nullptr ? Rig->GetMovedM() : 0.0;
	In.bArrived = Rig != nullptr && (Rig->GetStage() == ETDHaulStage::Arrived || Rig->GetStage() == ETDHaulStage::Rising);
	In.bGarethUp = bGarethUp;
	In.bJoyceTalked = bJoyceTalked;
	In.bJoyceIn = bJoyceIn;
	In.bJoyceUp = bJoyceUp;
	In.bCallumUp = bCallumUp;
	In.bBusGone = bBusGone;
	In.bCalled = bCalled;
	In.bBusy = IsBusy(Who);
	In.bRadio = bTalks;
	In.bDark = Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() == TD::Gear::LampMode::Off;
	const std::vector<B41::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.4 step: %s"), UTF8_TO_TCHAR(B41::StepName(LastStep)));
		Enter(LastStep);
	}
	for (const B41::Cue& Cue : Cues) { Act(Cue, Who); }
	SyncSpots();

	// nothing new comes down while somebody speaks; stones that are on their way go on falling
	for (ATDRockfallZone* Zone : {WallZone.Get(), ShelfZone.Get()})
	{
		if (Zone != nullptr) { Zone->SetHold(bTalks || CutPhase != 0 || (Who->Talk != nullptr && Who->Talk->IsTalking())); }
	}
	// the tail gets lighter with every one who leaves it
	if (Bus != nullptr && !Bus->IsGoing() && !Bus->IsGone())
	{
		const double Way = Rig != nullptr ? In.Moved / FMath::Max(1.0, In.Moved + Rig->GetToGoM()) : 0.0;
		const double Back = bCallumUp ? 0.30 : bJoyceUp ? 0.42 : bJoyceIn ? 0.62 - 0.20 * Way : bGarethUp ? 0.62 : bGarethIn ? 0.90 - 0.28 * Way : 1.0;
		Bus->SetWeightBack(static_cast<float>(Back));
	}
	if (ToldIn > 0.f && (ToldIn -= DeltaSeconds) <= 0.f) { Say(*ToldRow.ToString()); }
	// the last words are heard over the black
	HomeFor += HomeIn > 0.f ? DeltaSeconds : 0.f;
	if (HomeIn > 0.f && (!bTalks || HomeFor > 16.f) && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits)
			{
				UE_LOG(LogTemp, Display, TEXT("[TD m14] auto: does not go on to the next mission"));
				if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 2.f, FLinearColor::Black, true, false); }
			}
			else if (!Game->MissionDone(TEXT("M14"), 0.f)) { Game->TD_End(); }
		}
	}
	TickCut(DeltaSeconds, Who);
	TickSafety(DeltaSeconds, Who);
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionBus::Enter(EStep Step)
{
	ATDPerson* Joyce = PersonOf(JoyceState);
	ATDPerson* Callum = PersonOf(CallumState);
	if (Step >= EStep::Look && Step <= EStep::Rig)
	{
		for (ATDCasualty* State : {CallumState.Get(), JoyceState.Get(), GarethState.Get()}) { if (State != nullptr) { State->SetUsable(true); } }
	}
	if (Step == EStep::Free)
	{
		for (ATDCasualty* State : {CallumState.Get(), JoyceState.Get(), GarethState.Get()}) { if (State != nullptr) { State->SetUsable(false); } }
	}
	if (Step == EStep::Joyce)
	{
		if (Joyce != nullptr && !bJoyceTalked) { Joyce->TalkFirst = TEXT("M14_Joyce_02"); }
		if (Callum != nullptr && !bHelps) { Callum->TalkFirst = TEXT("M14_Callum_02"); }
	}
	if (Step == EStep::Callum && Callum != nullptr) { Callum->TalkFirst = TEXT("M14_Callum_03"); }
	if (Step == EStep::Up && BackWindow != nullptr) { BackWindow->bOpen = false; }
	SyncSpots();
}

// Somebody begins to speak by themselves.
void ATDMissionBus::SayTalk(const FString& Row, ATDCharacter* Who)
{
	ATDPerson* Speaker = Row.Contains(TEXT("_Callum_")) ? PersonOf(CallumState) : Row.Contains(TEXT("_Joyce_")) ? PersonOf(JoyceState) : PersonOf(GarethState);
	if (Speaker != nullptr && Who->Talk != nullptr && !Who->Talk->IsTalking())
	{
		Speaker->TalkFirst = FName(*Row);
		Who->Talk->Begin(FName(*Row), Speaker);
	}
}

void ATDMissionBus::Act(const B41::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	ATDRockfallZone* Zone = Text == TEXT("wall") ? WallZone.Get() : ShelfZone.Get();
	switch (Cue.Kind)
	{
	case B41::CueKind::Radio:
		Say(*Text);
		break;
	case B41::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case B41::CueKind::Talk:
		SayTalk(Text, Who);
		break;
	case B41::CueKind::Rocks:
		if (Zone != nullptr) { Zone->SetActive(Cue.Number > 0.5); }
		break;
	case B41::CueKind::Fall:
		if (Zone != nullptr) { Zone->Fall(TD::Mission::RockSize::Medium); }
		break;
	case B41::CueKind::Shift:
		if (Bus != nullptr) { Bus->Shift(static_cast<float>(Cue.Number)); }
		break;
	case B41::CueKind::Gear:
		if (Rig != nullptr) { Rig->Offer(); }
		break;
	case B41::CueKind::Bell:
		if (BackWindow != nullptr) { BackWindow->bOpen = false; }
		if (Bus != nullptr) { Bus->Bell(); }
		break;
	case B41::CueKind::Go:
		if (Bus != nullptr) { Bus->Go(); }
		else { bBusGone = true; }
		break;
	case B41::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.4 done"));
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.5f, FLinearColor::Black, true, true); }
		}
		HomeIn = 2.5f;
		break;
	}
}

// ------------------------------------------------------------------ cuts
void ATDMissionBus::Cut(float In, float Hold, float Out, TFunction<void()> Middle, const TCHAR* Sound)
{
	CutPhase = 1;
	CutFor = 0.f;
	CutIn = In;
	CutHold = Hold;
	CutOut = Out;
	CutMiddle = MoveTemp(Middle);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (PC != nullptr)
	{
		PC->SetIgnoreMoveInput(true);
		PC->SetIgnoreLookInput(true);
		if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, In, FLinearColor::Black, false, true); }
	}
	if (Sound != nullptr)
	{
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/Bus/%s.%s"), Sound, Sound), nullptr, LOAD_Quiet | LOAD_NoWarn))
		{
			CutSound = UGameplayStatics::SpawnSound2D(this, S, 0.7f);
		}
	}
	SyncSpots();
}

void ATDMissionBus::TickCut(float DeltaSeconds, ATDCharacter* Who)
{
	if (CutPhase == 0)
	{
		return;
	}
	CutFor += DeltaSeconds;
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (CutPhase == 1 && CutFor >= CutIn)
	{
		CutPhase = 2;
		CutFor = 0.f;
		if (CutMiddle) { CutMiddle(); }
		CutMiddle = nullptr;
	}
	else if (CutPhase == 2 && CutFor >= CutHold)
	{
		CutPhase = 3;
		CutFor = 0.f;
		if (CutSound != nullptr) { CutSound->FadeOut(0.4f, 0.f); CutSound = nullptr; }
		if (PC != nullptr)
		{
			PC->SetIgnoreMoveInput(false);
			PC->SetIgnoreLookInput(false);
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, CutOut, FLinearColor::Black, false, false); }
		}
	}
	else if (CutPhase == 3 && CutFor >= CutOut)
	{
		CutPhase = 0;
		SyncSpots();
	}
}

// Puts him on his feet in the bus: Feet in its own frame, cm.
void ATDMissionBus::PutBeside(const FVector& Feet, const FVector& LookAt)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Who == nullptr || Bus == nullptr)
	{
		return;
	}
	const double Half = Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->SetActorLocation(Bus->GetBus().TransformPositionNoScale(Feet) + FVector(0.0, 0.0, Half + 12.0), false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* Mine = Who->GetController())
	{
		FRotator Look = (LookAt - Who->GetPawnViewLocation()).Rotation();
		Look.Pitch = FMath::Clamp(Look.Pitch, -40.0, 0.0);
		Mine->SetControlRotation(Look);
	}
}

// ------------------------------------------------------------------ falling
void ATDMissionBus::TickSafety(float DeltaSeconds, ATDCharacter* Who)
{
	const UCharacterMovementComponent* Move = Who->GetCharacterMovement();
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const FVector At = Who->GetActorLocation();
	SafeClock -= DeltaSeconds;
	if (SafeClock <= 0.f && !bEverOnShelf)
	{
		SafeClock = 0.5f;
		if (Move != nullptr && Move->IsMovingOnGround() && !bRope && At.Z > LipZ - 60.0 && FVector::Dist2D(At, WallZone != nullptr ? WallZone->GetActorLocation() : FVector(1.0e6)) > 330.0)
		{
			SafePlace = At;
			SafeFacing = Who->GetControlRotation();
		}
	}
	const bool bDead = Who->Injury != nullptr && Who->Injury->IsDead();
	// past the shelf, or somewhere in the wall without a rope: from there is no way back
	const bool bLost = !bRope && LastStep != EStep::Done && !bDead && (At.Z < Shelf.Min.Z - 250.0
		|| (At.Z < LipZ - 300.0 && At.Z > Shelf.Max.Z && Move != nullptr && !Move->IsFalling() && Move->MovementMode != MOVE_None && !(Bus != nullptr && Bus->IsInside(At))));
	DownClock = bLost ? DownClock + DeltaSeconds : 0.f;
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if ((DownClock > 0.4f || bDead) && !bFading && PC != nullptr && PC->PlayerCameraManager != nullptr)
	{
		bFading = true;
		PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.1f, FLinearColor::Black, true, true);
	}
	if (DownClock > 1.8f && ComeTo(Who, TEXT("a fall")))
	{
		DownClock = 0.f;
		if (Who->Injury != nullptr) { Who->Injury->Heal(); }
	}
}

bool ATDMissionBus::ComeTo(ATDCharacter* Who, const TCHAR* Why)
{
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn())
	{
		Who->Rope->ClipOut();
	}
	const bool bShelf = bEverOnShelf && Rig != nullptr;
	const FVector Wake = bShelf ? Rig->HandsAt + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 6.0) : SafePlace + FVector(0.0, 0.0, 4.0);
	const double Yaw = bShelf && BackWindow != nullptr ? (BackWindow->GetActorLocation() - Wake).Rotation().Yaw : SafeFacing.Yaw;
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->TeleportTo(Wake, FRotator(0.0, Yaw, 0.0), false, true);
	Who->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
	{
		PC->SetControlRotation(FRotator(-6.0, Yaw, 0.0));
		if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.8f, FLinearColor::Black, true, false); }
	}
	bFading = false;
	if (Who->Interaction != nullptr)
	{
		Who->Interaction->ShowToast(bShelf ? LOCTEXT("CameToShelf", "The wall is at your back. Keep it there") : LOCTEXT("CameTo", "Moss has you by the collar. Not without the rope"), 6.f);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.4: came to at %s after %s; still at: %s"), *Wake.ToCompactString(), Why, UTF8_TO_TCHAR(B41::StepName(LastStep)));
	return true;
}

// ------------------------------------------------------------------ TD_M14
void ATDMissionBus::Command(const TArray<FString>& Args)
{
	const FString What = Args.Num() > 0 ? Args[0].ToLower() : FString();
	ATDCharacter* Who = BoundTo.Get();
	if (What == TEXT("auto"))
	{
		bAuto = true;
		bQuits = Args.Contains(TEXT("quit"));
		bOnFeet = Args.Contains(TEXT("feet"));
		const int32 First = Args.Find(TEXT("from"));
		AutoStage = First != INDEX_NONE && Args.IsValidIndex(First + 1) ? FCString::Atoi(*Args[First + 1]) : 0;
		AutoWait = 3.5f;
		AutoClock = 0.f;
		if (Rig != nullptr) { Rig->SetAuto(true); }
		UE_LOG(LogTemp, Display, TEXT("[TD m14] auto: on"));
		return;
	}
	if (What == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		GoTo(B41::StepFromName(TCHAR_TO_UTF8(*Args[1].ToLower())), Who);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD m14] step: %s; bands %d %d %d, haul stage %d, %.1f m to go"), UTF8_TO_TCHAR(B41::StepName(Logic.GetStep())), CallumState != nullptr ? CallumState->GetBand() : -1,
		JoyceState != nullptr ? JoyceState->GetBand() : -1, GarethState != nullptr ? GarethState->GetBand() : -1, Rig != nullptr ? static_cast<int32>(Rig->GetStage()) : -1, Rig != nullptr ? Rig->GetToGoM() : 0.0);
}

// As if everything before that step had been done.
void ATDMissionBus::GoTo(EStep Step, ATDCharacter* Who)
{
	bGoSaid = Step > EStep::Word;
	if (Captain != nullptr && bGoSaid) { Captain->TalkFirst = NAME_None; }
	if (Step > EStep::Down)
	{
		if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
		bEverOnShelf = true;
		if (Rig != nullptr) { AutoAt(Who, Rig->HandsAt, BackWindow != nullptr ? BackWindow->GetActorLocation() : Rig->HandsAt + FVector(100.0, 0.0, 0.0)); }
	}
	if (Step > EStep::Shelf && BackWindow != nullptr && BackWindow->IsPaneWhole()) { BackWindow->Interact(Who); }
	if (Step > EStep::Look)
	{
		for (ATDCasualty* State : {CallumState.Get(), JoyceState.Get(), GarethState.Get()}) { if (State != nullptr) { State->Skip(State->GetRightBand()); } }
	}
	if (Rig != nullptr && Step > EStep::Rig) { Rig->Command(TEXT("rig")); }
	if (Rig != nullptr && Step == EStep::Haul1) { bSeatFree = bGarethIn = true; Hide(PersonOf(GarethState)); Rig->TakeIn(); Rig->StrapIn(); }
	if (Rig != nullptr && Step > EStep::Haul1) { bSeatFree = bGarethIn = bGarethUp = true; Hide(PersonOf(GarethState)); Rig->NextLoad(KgJoyce, LineJoyce, JoyceInBus, {}); }
	if (Step > EStep::Joyce) { bJoyceTalked = bJoyceIn = bJoyceUp = true; Hide(PersonOf(JoyceState)); }
	if (Step > EStep::Callum) { bCallumUp = true; Hide(PersonOf(CallumState)); }
	if (Step > EStep::Bell && Bus != nullptr) { Bus->Go(); bBusGone = true; }
	const std::vector<B41::Cue> Cues = Logic.GoTo(Step);
	LastStep = Logic.GetStep();
	Enter(LastStep);
	for (const B41::Cue& Cue : Cues) { if (Cue.Kind != B41::CueKind::Done) { Act(Cue, Who); } }
}

void ATDMissionBus::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m14] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionBus::AutoLook(ATDCharacter* Who, const FVector& At) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((At - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionBus::AutoWay(ATDCharacter* Who, const FVector& Feet)
{
	const FTransform& Frame = Bus->GetBus();
	const auto Aisle = [&Frame](const FVector& At) { FVector L = Frame.InverseTransformPositionNoScale(At); L.Y = 0.0; return Frame.TransformPositionNoScale(L); };
	const bool bIn = Bus->IsInside(Who->GetActorLocation());
	const bool bTo = Bus->IsInside(Feet + FVector(0.0, 0.0, 90.0));
	Legs.Reset();
	if (bIn) { Legs.Add({Aisle(Who->GetActorLocation()), false}); }
	const bool bToWindow = !bIn && (bTo || FVector::Dist2D(Feet, BackWindow->GetOutsideFeet()) < 100.0);
	if (bToWindow && !StepFoot.IsNearlyZero()) { Legs.Add({StepFoot, false}); }
	if (bIn != bTo) { Legs.Add({bIn ? BackWindow->GetActorTransform().TransformPosition(BackWindow->InsideFeet) : BackWindow->GetOutsideFeet(), true}); }
	if (bTo) { Legs.Add({Aisle(Feet), false}); }
	Legs.Add({Feet, false});
	LegBest = 1.0e9;
	LegStill = LegsFor = 0.f;
	LegClimb = -1.f;
}

void ATDMissionBus::AutoWalk(float DeltaSeconds, ATDCharacter* Who)
{
	const FAutoLeg Leg = Legs[0];
	const FVector Here = Who->GetActorLocation() - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const double Left = FVector::Dist2D(Here, Leg.At);
	const auto NextLeg = [this]() { Legs.RemoveAt(0); LegBest = 1.0e9; LegStill = 0.f; LegClimb = -1.f; };
	LegsFor += DeltaSeconds;
	if (LegClimb >= 0.f)
	{
		LegClimb += DeltaSeconds;
		const bool bOver = Bus->IsInside(Who->GetActorLocation()) != bLegWasIn && LegClimb > BackWindow->Seconds + 0.8f;
		if (bOver || LegClimb > 12.f)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD m14] feet: %s"), bOver ? TEXT("through the window") : TEXT("STUCK in the window"));
			NextLeg();
		}
	}
	else if (Left < (Leg.bThenWindow ? 30.0 : 45.0))
	{
		if (Leg.bThenWindow)
		{
			AutoLook(Who, BackWindow->GetActorLocation());
			LegStill += DeltaSeconds;
			if (LegStill < 0.7f) { return; }
			bLegWasIn = Bus->IsInside(Who->GetActorLocation());
			AutoUse(Who, BackWindow, bLegWasIn ? TEXT("climb out") : TEXT("climb in"));
			LegClimb = 0.f;
			return;
		}
		NextLeg();
	}
	else
	{
		Who->AddMovementInput((Leg.At - Here).GetSafeNormal2D(), 1.f);
		if (Left > 60.0) { AutoLook(Who, Leg.At + FVector(0.0, 0.0, 110.0)); }
		LegStill = Left < LegBest - 4.0 ? 0.f : LegStill + DeltaSeconds;
		LegBest = FMath::Min(LegBest, Left);
		if (LegStill > 1.2f && LegStill - DeltaSeconds <= 1.2f)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD m14] feet: a step he has to climb at %s"), *Here.ToCompactString());
			Who->Jump();
		}
		if (LegStill > 5.f)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD m14] feet: STUCK at %s, %.0f cm from %s (%s of the bus)"), *Here.ToCompactString(), Left, *Leg.At.ToCompactString(), Bus->IsInside(Who->GetActorLocation()) ? TEXT("inside") : TEXT("outside"));
			AutoShot(TEXT("stuck"));
			Who->SetActorLocation(Leg.At + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 8.0), false, nullptr, ETeleportType::TeleportPhysics);
			LegBest = 1.0e9;
			LegStill = 0.f;
		}
	}
	if (Legs.Num() == 0)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m14] feet: there after %.1f s"), LegsFor);
		Who->GetCharacterMovement()->StopMovementImmediately();
		AutoLook(Who, LegsLook);
	}
}

void ATDMissionBus::AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt)
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	if (bOnFeet && Bus != nullptr && BackWindow != nullptr && (LastStep >= EStep::Shelf || AutoStage > 6))
	{
		LegsLook = LookAt;
		AutoWay(Who, Feet);
		return;
	}
	Who->SetActorLocation(Feet + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 8.0), false, nullptr, ETeleportType::TeleportPhysics);
	AutoLook(Who, LookAt);
}

bool ATDMissionBus::AutoUse(ATDCharacter* Who, AActor* Target, const TCHAR* What)
{
	const bool bSeen = Who->Interaction->GetFocus() == Target;
	const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
	const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
	UE_LOG(LogTemp, Display, TEXT("[TD m14] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
	return bOk;
}

// One thing after another, each through the functions the keys use. Every stage waits, looks, takes its picture and acts.
void ATDMissionBus::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	if (Legs.Num() > 0 && CutPhase == 0) { AutoWalk(DeltaSeconds, Who); return; }
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f || Who->Interaction == nullptr || CutPhase != 0)
	{
		return;
	}
	if (Who->Talk != nullptr && Who->Talk->IsTalking())
	{
		Who->Talk->Pick(0);
		AutoWait = 0.7f;
		return;
	}
	const auto Beside = [this](double X, double Y, double Z) { return Bus->GetBus().TransformPositionNoScale(FVector(X, Y, Z)); };
	const auto Chest = [](const ATDCasualty* State) { return State->GetActorLocation() + FVector(0.0, 0.0, 6.0); };
	ATDCasualty* Order[3] = {CallumState, JoyceState, GarethState};
	const FVector From[3] = {FVector(-430.0, 0.0, 78.0), FVector(-75.0, 5.0, 38.0), FVector(492.0, -24.0, 40.0)};
	const FVector Hands = Rig != nullptr ? Rig->HandsAt : Who->GetActorLocation();
	switch (AutoStage)
	{
	case 0:
		if (Captain != nullptr)
		{
			const FVector Way = (Who->GetActorLocation() - Captain->GetActorLocation()).GetSafeNormal2D();
			AutoAt(Who, Captain->GetActorLocation() + Way * 150.0 - FVector(0.0, 0.0, 90.0), Captain->GetActorLocation() + FVector(0.0, 0.0, 62.0));
		}
		AutoNext(1.8f);
		break;
	case 1: AutoShot(TEXT("Ruiz")); AutoNext(0.3f); break;
	case 2: AutoUse(Who, Captain, TEXT("talk to Ruiz")); AutoNext(1.4f); break;
	case 3:   // the talk picks its first answers by itself, above
		if (LastStep == EStep::Word && AutoClock < 40.f) { AutoWait = 0.5f; break; }
		if (Harness.IsValid())
		{
			FVector Point = Who->GetActorLocation();
			for (TActorIterator<AActor> It(GetWorld()); It; ++It) { if (It->ActorHasTag(TEXT("TD_Anchor"))) { Point = It->GetActorLocation(); break; } }
			AutoAt(Who, FVector(Point.X + 60.0, Point.Y + 60.0, Point.Z - 10.0), Point);
		}
		AutoNext(1.4f);
		break;
	case 4:
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("clip"), 0.f); }
		if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); }
		AutoNext(1.6f);
		break;
	case 5:
		AutoShot(TEXT("clipped in"));
		if (WallZone != nullptr)
		{
			const FVector Over = WallZone->GetActorLocation() + WallZone->OutOfWall * 240.0;       // the edge is 1.6 m out of the wall under it
			AutoLook(Who, FVector(Over.X, Over.Y, Who->GetPawnViewLocation().Z - 60.0));
			Who->TD_Walk(static_cast<float>(FVector::Dist2D(Who->GetActorLocation(), Over) / 100.0), 0.f);
		}
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 120.f); }
		AutoHaulShot = 12.f;
		AutoNext(1.f);
		break;
	case 6:   // down the wall, a picture every 11 m, looking down and in
	{
		const double Below = (LipZ - Who->GetActorLocation().Z) / 100.0;
		if (Below > 2.0 && WallZone != nullptr) { AutoLook(Who, Who->GetPawnViewLocation() - WallZone->OutOfWall * 180.0 + WallZone->Across * 60.0 - FVector(0.0, 0.0, Below > 44.0 ? 420.0 : 60.0)); }
		if (Below > AutoHaulShot) { AutoHaulShot += 11.f; AutoShot(TEXT("on the wall")); }
		if (Below > 52.0 && FMath::Fmod(AutoClock, 4.f) < 0.12f) { UE_LOG(LogTemp, Display, TEXT("[TD m14] auto: at %s, %.0f N"), *Who->GetActorLocation().ToCompactString(), Who->Rope->GetTensionNewtons()); }
		if (LastStep < EStep::Shelf && AutoClock < 150.f) { AutoWait = 0.1f; break; }
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 4.f); }       // until the rope hangs slack
		UE_LOG(LogTemp, Display, TEXT("[TD m14] auto: down after %.0f s at %s, %d stones, %d hit him, %.0f N on the rope"), AutoClock, *Who->GetActorLocation().ToCompactString(), WallZone != nullptr ? WallZone->GetStonesFallen() : 0,
			WallZone != nullptr ? WallZone->GetHits() : 0, Who->Rope != nullptr ? Who->Rope->GetTensionNewtons() : 0.f);
		AutoLook(Who, BackWindow->GetActorLocation());
		AutoNext(1.5f);
		break;
	}
	case 7:
		if (AutoClock < 4.5f) { if (AutoClock < 1.6f) { AutoShot(TEXT("on the shelf")); } AutoWait = 1.6f; break; }
		if (Who->Rope != nullptr && Who->Rope->IsClippedIn() && AutoClock < 14.f)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD m14] auto: off the rope, %.0f N on it"), Who->Rope->GetTensionNewtons());
			if (Harness.IsValid()) { Harness->ScriptRope(TEXT("out"), 0.f); }
			AutoWait = 1.2f;
			break;
		}
		AutoNext(0.5f);
		break;
	case 8:
		AutoAt(Who, BackWindow->GetOutsideFeet(), BackWindow->GetActorLocation());
		AutoNext(1.8f);
		break;
	case 9: AutoShot(TEXT("the back window")); AutoUse(Who, BackWindow, TEXT("knock it out")); AutoNext(3.2f); break;
	case 10:
		if (BackWindow->IsPaneWhole() && AutoClock < 12.f) { AutoWait = 0.3f; break; }
		if (AutoClock < 1.5f) { AutoWait = 1.5f; AutoClock = 20.f; break; }
		AutoUse(Who, BackWindow, TEXT("climb in"));
		AutoNext(4.5f);
		break;
	case 11: AutoLook(Who, Beside(200.0, 0.0, 130.0)); AutoNext(1.f); break;
	case 12: AutoShot(TEXT("inside")); AutoNext(0.3f); break;
	case 13: case 16: case 19:      // each of the three: talk, look over, band
	{
		const int32 I = (AutoStage - 13) / 3;
		AutoAt(Who, Bus->GetBus().TransformPositionNoScale(From[I]), Chest(Order[I]));
		if (!Order[I]->Person->TalkFirst.IsNone()) { if (AutoClock < 0.2f) { AutoWait = 1.2f; break; } Order[I]->Person->Interact(Who); AutoWait = 1.5f; if (AutoClock > 60.f) { AutoNext(0.1f); } break; }
		AutoNext(1.5f);
		break;
	}
	case 14: case 17: case 20:
	{
		const int32 I = (AutoStage - 14) / 3;
		AutoLook(Who, Chest(Order[I]));
		if (!Order[I]->IsLookedOver() && AutoClock < 25.f) { AutoShot(*FString::Printf(TEXT("looking over %s"), *Order[I]->CasualtyId.ToString())); AutoUse(Who, Order[I], TEXT("look them over")); AutoWait = 5.0f; break; }
		AutoNext(0.8f);
		break;
	}
	case 15: case 18: case 21:
	{
		const int32 I = (AutoStage - 15) / 3;
		Order[I]->PutBand(Order[I]->GetRightBand());
		AutoShot(*FString::Printf(TEXT("band on %s"), *Order[I]->CasualtyId.ToString()));
		AutoNext(1.2f);
		break;
	}
	case 22:
		if (LastStep != EStep::Rig && AutoClock < 6.f) { AutoWait = 0.4f; break; }
		AutoAt(Who, Hands, Rig->Anchor);
		AutoNext(1.6f);
		break;
	case 23: AutoShot(TEXT("the gear at the wall")); AutoNext(0.3f); break;
	case 24:
		if (Rig->GetSpotsLeft() > 0 && AutoClock < 30.f)
		{
			for (int32 I = 0; I < 3; ++I)
			{
				ATDMissionSpot* Spot = Rig->GetSpot(I);
				if (Spot == nullptr || Spot->WasUsed()) { continue; }
				if (AutoLooked != Spot) { AutoLooked = Spot; AutoLook(Who, Spot->GetActorLocation()); AutoWait = 0.5f; break; }      // the prompt needs a moment
				AutoUse(Who, Spot, *Spot->SpotId.ToString());
				AutoWait = 3.2f;
				break;
			}
			break;
		}
		AutoNext(1.f);
		break;
	case 25: AutoLook(Who, Rig->GetLoadAt() + FVector(0.0, 0.0, 60.0)); AutoNext(0.8f); break;
	case 26: AutoShot(TEXT("rigged")); AutoAt(Who, Bus->GetBus().TransformPositionNoScale(From[2]), FreeSeat->GetActorLocation()); AutoNext(2.2f); break;
	case 27: AutoShot(TEXT("the lever")); AutoUse(Who, FreeSeat, TEXT("free the seat")); AutoNext(5.0f); break;
	case 28: AutoAt(Who, Hands, Carry->GetActorLocation()); AutoNext(1.5f); break;
	case 29: AutoShot(TEXT("the stretcher at the wall")); AutoUse(Who, Carry, TEXT("take it in")); AutoNext(4.0f); break;
	case 30: AutoShot(TEXT("the stretcher beside Gareth")); AutoLook(Who, StrapGareth->GetActorLocation()); AutoNext(0.8f); break;
	case 31: AutoUse(Who, StrapGareth, TEXT("strap Gareth in")); AutoNext(6.5f); break;
	case 32: AutoShot(TEXT("Gareth in the stretcher")); AutoAt(Who, Hands, BackWindow->GetActorLocation()); AutoHaulShot = 0.f; AutoNext(1.5f); break;
	case 33:
		AutoLook(Who, Rig->GetMovedM() > Rig->GetToGoM() * 2.0 ? Rig->GetLoadAt() + FVector(0.0, 0.0, 50.0) : BackWindow->GetActorLocation() + FVector(0.0, 0.0, 10.0));
		if (Rig->GetStage() == ETDHaulStage::Loaded && AutoClock < 260.f)
		{
			if (Rig->GetMovedM() > AutoHaulShot) { AutoShot(TEXT("hauling")); AutoHaulShot = static_cast<float>(Rig->GetMovedM()) + 2.2f; }
			AutoWait = 0.1f;
			break;
		}
		UE_LOG(LogTemp, Display, TEXT("[TD m14] auto: the haul took %.0f s"), AutoClock);
		AutoLook(Who, Winch->GetActorLocation());
		AutoNext(1.2f);
		break;
	case 34: AutoShot(TEXT("arrived")); AutoUse(Who, Winch, TEXT("hook him on")); AutoNext(4.5f); break;
	case 35: AutoLook(Who, Rig->GetLoadAt()); AutoNext(1.f); break;
	case 36: AutoShot(TEXT("going up")); AutoNext(1.f); break;
	case 37:
		if (Rig->GetStage() != ETDHaulStage::Rigged && AutoClock < 45.f) { AutoWait = 0.5f; break; }
		AutoAt(Who, Bus->GetBus().TransformPositionNoScale(From[1]), Chest(JoyceState));
		AutoNext(1.4f);
		break;
	case 38: AutoShot(TEXT("Joyce, the second time")); if (!bJoyceTalked) { JoyceState->Person->Interact(Who); } AutoNext(1.4f); break;
	case 39: AutoAt(Who, Hands, Carry->GetActorLocation()); AutoNext(1.4f); break;
	case 40: AutoUse(Who, Carry, TEXT("take it in again")); AutoNext(4.0f); break;
	case 41: AutoShot(TEXT("the stretcher beside Joyce")); AutoLook(Who, StrapJoyce->GetActorLocation()); AutoNext(0.8f); break;
	case 42: AutoUse(Who, StrapJoyce, TEXT("strap Joyce in")); AutoNext(5.5f); break;
	case 43: AutoAt(Who, Hands, BackWindow->GetActorLocation()); AutoHaulShot = 0.f; AutoNext(1.5f); break;
	case 44:
		if (Rig->GetStage() == ETDHaulStage::Loaded && AutoClock < 220.f)
		{
			if (Rig->GetMovedM() > AutoHaulShot + 6.0) { AutoShot(TEXT("hauling Joyce")); AutoHaulShot = 100.f; }
			AutoWait = 0.1f;
			break;
		}
		AutoLook(Who, Winch->GetActorLocation());
		AutoNext(1.2f);
		break;
	case 45: AutoUse(Who, Winch, TEXT("hook her on")); AutoNext(2.f); break;
	case 46:
		if (!bJoyceUp && AutoClock < 30.f) { AutoWait = 0.5f; break; }
		AutoAt(Who, Bus->GetBus().TransformPositionNoScale(From[0]), Chest(CallumState));
		AutoNext(1.5f);
		break;
	case 47: AutoShot(TEXT("Callum, the last")); CallumState->Person->Interact(Who); AutoNext(2.f); break;
	case 48:
		if (!bCallumUp && AutoClock < 15.f) { AutoWait = 0.5f; break; }
		AutoLook(Who, Beside(200.0, 0.0, 130.0));
		AutoNext(1.5f);
		break;
	case 49: AutoShot(TEXT("nobody left")); AutoAt(Who, Hands, BackWindow->GetActorLocation()); AutoNext(1.f); break;
	case 50:   // the bell, his words, and it goes
		if (Bus != nullptr && Bus->IsGoing()) { AutoShot(TEXT("it goes")); AutoNext(1.6f); break; }
		if (AutoClock < 40.f) { AutoWait = 0.1f; break; }
		AutoNext(0.1f);
		break;
	case 51: AutoShot(TEXT("it goes on")); AutoNext(1.6f); break;
	case 52: AutoShot(TEXT("over the lip")); AutoNext(1.0f); break;
	case 53:
		if (LastStep != EStep::Up && AutoClock < 30.f) { AutoWait = 0.5f; break; }
		AutoAt(Who, RideUp->GetActorLocation() - (WallZone != nullptr ? WallZone->Across * 100.0 : FVector::ZeroVector) - FVector(0.0, 0.0, 120.0), RideUp->GetActorLocation());
		AutoNext(7.f);
		break;
	case 54: AutoShot(TEXT("the rope up")); AutoUse(Who, RideUp, TEXT("call it")); AutoNext(8.f); break;
	case 55:
		AutoShot(TEXT("the end"));
		UE_LOG(LogTemp, Display, TEXT("[TD m14] auto: finished at: %s, %d shots, the player at %s"), UTF8_TO_TCHAR(B41::StepName(LastStep)), AutoShots, *Who->GetActorLocation().ToCompactString());
		bAuto = false;
		if (Rig != nullptr) { Rig->SetAuto(false); }
		if (bQuits) { AutoStage = 100; bAuto = true; AutoWait = 2.f; }
		break;
	case 100:
		bAuto = false;
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ConsoleCommand(TEXT("quit")); }
		break;
	default:
		bAuto = false;
		break;
	}
}

#undef LOCTEXT_NAMESPACE
