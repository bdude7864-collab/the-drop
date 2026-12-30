// THE DROP - mission 1.2 in a level. See TDMissionEdge.h.
#include "Mission/TDMissionEdge.h"

#include "Body/TDHandsComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/CapsuleComponent.h"
#include "Engine/DataTable.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Mission/TDAnchorSpot.h"
#include "Mission/TDMasterPoint.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundBase.h"
#include "Talk/TDTalkComponent.h"
#include "TDCharacter.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"

#define LOCTEXT_NAMESPACE "TDMissionEdge"

namespace
{
	constexpr float EdgeLineEvery = 0.2f;        // the master point's line, 5 times a second
	constexpr double EdgePlaceAheadCm = 55.0;    // the point is tied this far in front of your feet
	constexpr float EdgeNearHerCm = 800.f;       // nearer than this she tells you herself
	constexpr float EdgeRollerCm = 40.f;         // the rope doesn't wear this close to the roller

	TD::Mission::Point3 InMetres(const FVector& V)
	{
		return {V.X / 100.0, V.Y / 100.0, V.Z / 100.0};
	}

	FAutoConsoleCommandWithWorldAndArgs CommandM12(TEXT("TD_M12"), TEXT("Mission 1.2: TD_M12 step | auto [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (World != nullptr)
			{
				for (TActorIterator<ATDMissionEdge> It(World); It; ++It)
				{
					It->Command(Args.Num() > 0 ? Args[0] : FString(), Args.Contains(TEXT("quit")));
					return;
				}
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m12] no mission 1.2 in this level"));
		}));
}

ATDMissionEdge::ATDMissionEdge()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ATDMissionEdge::BeginPlay()
{
	Super::BeginPlay();
	for (TActorIterator<ATDMissionSpot> It(GetWorld()); It; ++It)
	{
		if (Kit == nullptr && It->SpotId == FName(TEXT("Kit"))) { Kit = *It; }
		if (Roller == nullptr && It->SpotId == FName(TEXT("Roller"))) { Roller = *It; }
	}
	for (ATDMissionSpot* Spot : {Kit.Get(), Roller.Get()})
	{
		if (Spot != nullptr)
		{
			Spot->SetEnabled(false);
			Spot->OnUsed.AddUObject(this, &ATDMissionEdge::HandleSpotUsed);
		}
	}
	for (TActorIterator<ATDAnchorSpot> It(GetWorld()); It; ++It)
	{
		It->SetUsable(false);
		Anchors.Add(*It);
	}
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It)
	{
		Harness = *It;
		It->bShowReadout = false;
		It->ClipReachCm = 260.f;
		break;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.2 the edge: officer %s, kit %s, roller %s, %d anchor spot(s), rope harness %s"),
		*GetNameSafe(Captain), *GetNameSafe(Kit), *GetNameSafe(Roller), Anchors.Num(), Harness.IsValid() ? TEXT("yes") : TEXT("NO"));
}

void ATDMissionEdge::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UTDTalkComponent* Talk = BoundTalk.Get())
	{
		Talk->OnOutcome.RemoveAll(this);
		Talk->OnEnded.RemoveAll(this);
	}
	if (ATDCharacter* Who = BoundTo.Get())
	{
		if (Who->Interaction != nullptr) { Who->Interaction->ClearFallbackInteract(); }
		if (Who->Injury != nullptr) { Who->Injury->ComeTo = nullptr; }
	}
	Super::EndPlay(EndPlayReason);
}

void ATDMissionEdge::BindTo(ATDCharacter* Who)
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
		Who->Talk->OnOutcome.AddUObject(this, &ATDMissionEdge::HandleOutcome);
		Who->Talk->OnEnded.AddUObject(this, &ATDMissionEdge::HandleTalkEnded);
	}
	SafePlace = Who->GetActorLocation();
	SafeFacing = Who->GetControlRotation();
	if (Who->Injury != nullptr)
	{
		TWeakObjectPtr<ATDMissionEdge> Self(this);
		TWeakObjectPtr<ATDCharacter> Body(Who);
		Who->Injury->ComeTo = [Self, Body]() { return Self.IsValid() && Body.IsValid() && Self->ComeTo(Body.Get(), TEXT("a fatal fall")); };
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.2 begins with the player at %s"), *Who->GetActorLocation().ToCompactString());
}

void ATDMissionEdge::HandleOutcome(FName Outcome, AActor* /*With*/)
{
	if (Outcome == FName(TEXT("M12_Kit")))
	{
		bKitOffered = true;
	}
}

void ATDMissionEdge::HandleTalkEnded(AActor* /*With*/)
{
	if (bKitOffered && Captain != nullptr)
	{
		Captain->TalkFirst = NAME_None;   // she has said it; there's work to do
	}
	if (bGoTalk)
	{
		bGoSaid = true;
	}
}

void ATDMissionEdge::HandleSpotUsed(ATDMissionSpot* Spot)
{
	if (Spot == Roller && BoundTo.IsValid() && BoundTo->Rope != nullptr)
	{
		BoundTo->Rope->AddEdgeProtector(Roller->GetActorLocation(), EdgeRollerCm);
	}
}

// Slung anchors, two in one group counted once (the spots refuse that anyway).
int32 ATDMissionEdge::CountSlung(TArray<ATDAnchorSpot*>& Out) const
{
	TSet<FName> Groups;
	for (ATDAnchorSpot* Spot : Anchors)
	{
		if (IsValid(Spot) && Spot->IsSlung() && (Spot->Group.IsNone() || !Groups.Contains(Spot->Group)))
		{
			Groups.Add(Spot->Group);
			Out.Add(Spot);
		}
	}
	return Out.Num();
}

bool ATDMissionEdge::IsUsingPad() const
{
	return Harness.IsValid() && Harness->IsUsingPad();
}

bool ATDMissionEdge::IsBusy(const ATDCharacter* Who) const
{
	if ((Who->Talk != nullptr && Who->Talk->IsTalking()) || (Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract()))
	{
		return true;
	}
	// somebody else's line is still up (what he thinks of an anchor, say)
	const FString Up = Who->Interaction != nullptr ? Who->Interaction->GetToast().ToString() : FString();
	return !Up.IsEmpty() && Up != LastPrompt;
}

void ATDMissionEdge::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr)
	{
		return;
	}
	BindTo(Who);

	if (bGoRadio && !bGoSaid)
	{
		GoClock += DeltaSeconds;
		bGoSaid = Who->Radio == nullptr || !Who->Radio->IsTalking() || GoClock > 40.f;
	}
	TArray<ATDAnchorSpot*> Slung;
	TD::Mission::Edge12::Input In;
	In.bKitOffered = bKitOffered;
	In.bKitTaken = Kit == nullptr || Kit->WasUsed();
	In.AnchorsSlung = CountSlung(Slung);
	In.bTied = Master != nullptr && Master->IsTied();
	In.bLoaded = Master != nullptr && Master->HasHeld();
	In.bRollerSet = Roller == nullptr || Roller->WasUsed();
	In.bGoSaid = bGoSaid;
	In.bOnRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	In.BelowLip = (LipZ() - Who->GetActorLocation().Z) / 100.0;
	In.bBusy = IsBusy(Who);
	const std::vector<TD::Mission::Edge12::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.2 step: %s"), UTF8_TO_TCHAR(TD::Mission::Edge12::StepName(LastStep)));
		Enter(LastStep, Who);
	}
	for (const TD::Mission::Edge12::Cue& Cue : Cues)
	{
		Act(Cue, Who);
	}
	if (LastStep == EStep::Master)
	{
		TickMaster(DeltaSeconds, Who);
	}
	if (Master != nullptr && LastStep >= EStep::Over)
	{
		Master->SetLoaded(In.bOnRope);
	}
	TickSafety(DeltaSeconds, Who);
	if (bAuto)
	{
		TickAuto(DeltaSeconds, Who);
	}
}

void ATDMissionEdge::Enter(EStep Step, ATDCharacter* Who)
{
	for (ATDAnchorSpot* Spot : Anchors)
	{
		if (IsValid(Spot)) { Spot->SetUsable(Step == EStep::Anchors); }
	}
	if (Kit != nullptr && !Kit->WasUsed()) { Kit->SetEnabled(Step == EStep::Kit); }
	if (Roller != nullptr && !Roller->WasUsed()) { Roller->SetEnabled(Step == EStep::Edge); }
	if (Who->Hands != nullptr) { Who->Hands->bCarryingRope = Step == EStep::Master; }
	if (Who->Interaction != nullptr)
	{
		Who->Interaction->ClearFallbackInteract();
		if (Step == EStep::Master)
		{
			// E ties the ends together wherever you look: they are in your hands
			TWeakObjectPtr<ATDMissionEdge> Self(this);
			TWeakObjectPtr<ATDCharacter> Body(Who);
			Who->Interaction->SetFallbackInteract([Self, Body]() { return Self.IsValid() && Body.IsValid() && Self->TryTie(Body.Get(), false); });
		}
	}
	if (Step == EStep::Master && Master == nullptr)
	{
		FActorSpawnParameters P;
		P.ObjectFlags |= RF_Transient;
		P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Master = GetWorld()->SpawnActor<ATDMasterPoint>(Who->GetActorLocation(), FRotator::ZeroRotator, P);
		FistA = FistB = Who->GetActorLocation();
	}
	if (Master != nullptr)
	{
		Master->SetLeanable(Step == EStep::Load);
		if (Step == EStep::Over) { Master->OpenForRope(); }
	}
}

double ATDMissionEdge::GroundAt(const FVector& At, double Fallback) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDEdgeGround), false, this);
	if (BoundTo.IsValid()) { Q.AddIgnoredActor(BoundTo.Get()); }
	FHitResult Hit;
	return GetWorld()->LineTraceSingleByChannel(Hit, At + FVector(0.0, 0.0, 60.0), At - FVector(0.0, 0.0, 150.0), ECC_Visibility, Q) ? Hit.ImpactPoint.Z : Fallback;
}

FVector ATDMissionEdge::PlaceInFront(const ATDCharacter* Who) const
{
	const FVector Feet = Who->GetActorLocation() - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	FVector At = Feet + Who->LookingAlong() * EdgePlaceAheadCm;
	At.Z = GroundAt(At, Feet.Z);
	return At;
}

void ATDMissionEdge::TickMaster(float DeltaSeconds, ATDCharacter* Who)
{
	TArray<ATDAnchorSpot*> Slung;
	if (Master == nullptr || CountSlung(Slung) < 2 || Who->Interaction == nullptr)
	{
		return;
	}
	// the end from the anchor on your left is in your left hand, whichever way you turn
	const FVector Right = FVector::CrossProduct(FVector::UpVector, Who->LookingAlong());
	const FVector From = Who->GetActorLocation();
	const bool bALeft = FVector::DotProduct((Slung[0]->GetActorLocation() - From).GetSafeNormal2D(), Right)
		<= FVector::DotProduct((Slung[1]->GetActorLocation() - From).GetSafeNormal2D(), Right);
	FVector L = From + FVector(0.0, 0.0, 40.0), R = L;
	if (Who->Hands != nullptr)
	{
		Who->Hands->GetFist(true, L);
		Who->Hands->GetFist(false, R);
	}
	const float Follow = 1.f - FMath::Exp(-22.f * DeltaSeconds);
	FistA = FVector::Dist(FistA, From) > 250.0 ? (bALeft ? L : R) : FMath::Lerp(FistA, bALeft ? L : R, Follow);
	FistB = FVector::Dist(FistB, From) > 250.0 ? (bALeft ? R : L) : FMath::Lerp(FistB, bALeft ? R : L, Follow);
	Slung[0]->PointAt(FistA);
	Slung[1]->PointAt(FistB);
	Master->SetAnchors(Slung[0]->GetKarabinerWorldLocation(), Slung[1]->GetKarabinerWorldLocation());

	const bool bTying = Who->Interaction->IsHoldingInteract();
	if (!bTying)
	{
		const FVector Ground = PlaceInFront(Who);
		const FVector At = Ground + FVector(0.0, 0.0, MasterHeightCm);
		Check = TD::Mission::CheckMaster(InMetres(Slung[0]->GetKarabinerWorldLocation()), InMetres(Slung[1]->GetKarabinerWorldLocation()), InMetres(At), InMetres(LipFrom), InMetres(LipTo));
		// loaded, the point hangs on the straight line from the anchors to where the rope goes over the roller
		const FVector Middle = (Slung[0]->GetKarabinerWorldLocation() + Slung[1]->GetKarabinerWorldLocation()) * 0.5;
		const double Behind = FVector::Dist2D(Middle, At);
		const double Ahead = Check.ToEdge * 100.0;
		const double LineZ = FMath::Lerp(LipZ() + 10.0, Middle.Z, Ahead / FMath::Max(1.0, Ahead + Behind));
		const FVector Lip = FMath::ClosestPointOnSegment(At, LipFrom, LipTo);
		Master->SetPlace(Ground, Lip - At, MasterHeightCm, static_cast<float>(FMath::Clamp(LineZ - Ground.Z, 14.0, static_cast<double>(MasterHeightCm))));
	}
	Master->HoldEnds(FistA, FistB, Check.bOk);
	LineIn -= DeltaSeconds;
	if (LineIn <= 0.f && !bTying)
	{
		LineIn = EdgeLineEvery;
		Who->Interaction->ShowToast(FText::FromString(UTF8_TO_TCHAR(TD::Mission::Edge12::MasterLine(Check, IsUsingPad()).c_str())), 1.f);
		if (Check.Why != LastWhy)
		{
			LastWhy = Check.Why;
			UE_LOG(LogTemp, Display, TEXT("[TD mission] the master point here: %s (%.0f degrees, %.0f %% each, %.1f m to the edge, %.0f off line, longest leg %.1f m)"),
				UTF8_TO_TCHAR(TD::Mission::ReasonName(Check.Why)), Check.AngleDeg, Check.Factor * 100.0, Check.ToEdge, Check.OffLineDeg, Check.LongestLeg);
		}
	}
}

bool ATDMissionEdge::TryTie(ATDCharacter* Who, bool bScripted)
{
	return LastStep == EStep::Master && Master != nullptr && Check.bOk && Who->Interaction != nullptr && Who->Interaction->StartInteractOn(Master, bScripted);
}

void ATDMissionEdge::Act(const TD::Mission::Edge12::Cue& Cue, ATDCharacter* Who)
{
	using TD::Mission::Edge12::CueKind;
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case CueKind::Radio:
		if (Who->Radio != nullptr)
		{
			const bool bOk = Who->Radio->Say(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] radio %s%s"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (Who->Interaction != nullptr)
		{
			Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case CueKind::SayGo:
		SayGo(Who);
		break;
	case CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.2 done"));
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			Game->MissionDone(TEXT("M12"), 6.f);
		}
		break;
	}
}

// Nobody goes over the edge without her word: to your face if you're near, else over the radio.
void ATDMissionEdge::SayGo(ATDCharacter* Who)
{
	static const FName Row(TEXT("M12_Ruiz_SayGo"));
	if (Captain != nullptr && Who->Talk != nullptr && FVector::Dist(Captain->GetActorLocation(), Who->GetActorLocation()) < EdgeNearHerCm)
	{
		bGoTalk = true;   // before Begin: it ends whatever talk is still running
		if (Who->Talk->Begin(Row, Captain))
		{
			UE_LOG(LogTemp, Display, TEXT("[TD mission] she says go, face to face"));
			return;
		}
		bGoTalk = false;
	}
	const UDataTable* Table = Who->Talk != nullptr ? Who->Talk->Lines.LoadSynchronous() : nullptr;
	const FTDTalkLine* Line = Table != nullptr ? Table->FindRow<FTDTalkLine>(Row, TEXT("TDMissionEdge"), false) : nullptr;
	if (Line != nullptr && Who->Radio != nullptr)
	{
		Who->Radio->SayText(Line->Speaker, Line->Line, Line->Voice.LoadSynchronous(), Line->Seconds);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] she says go over the radio"));
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD mission] no line %s in the talk table: she says nothing"), *Row.ToString());
	}
	bGoRadio = true;
	GoClock = 0.f;
}

void ATDMissionEdge::TickSafety(float DeltaSeconds, ATDCharacter* Who)
{
	const UCharacterMovementComponent* Move = Who->GetCharacterMovement();
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const FVector At = Who->GetActorLocation();
	SafeClock -= DeltaSeconds;
	if (SafeClock <= 0.f)
	{
		SafeClock = 0.5f;
		if (Move != nullptr && Move->IsMovingOnGround() && !bRope && At.Z > LipZ() - 60.0)
		{
			// solid ground all round, 2 m off any drop
			const double Feet = At.Z - Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			bool bSolid = true;
			for (int32 I = 0; I < 8 && bSolid; ++I)
			{
				const FVector Round = FVector(At.X, At.Y, Feet) + FVector(200.0, 0.0, 0.0).RotateAngleAxis(45.0 * I, FVector::UpVector);
				bSolid = GroundAt(Round, -1.0e6) > Feet - 100.0;
			}
			if (bSolid)
			{
				SafePlace = At;
				SafeFacing = Who->GetControlRotation();
			}
		}
	}
	// down in the hole without a rope and alive: there is no way back up from there
	const bool bDown = LastStep != EStep::Done && !bRope && At.Z < LipZ() - 300.0 && Move != nullptr && !Move->IsFalling()
		&& (Who->Injury == nullptr || !Who->Injury->IsDead());
	DownClock = bDown ? DownClock + DeltaSeconds : 0.f;
	const bool bDead = Who->Injury != nullptr && Who->Injury->IsDead();
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if ((DownClock > 1.5f || bDead) && !bFading && PC != nullptr && PC->PlayerCameraManager != nullptr)
	{
		bFading = true;
		PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.4f, FLinearColor::Black, true, true);
	}
	if (DownClock > 3.2f && ComeTo(Who, TEXT("a fall")))
	{
		DownClock = 0.f;
		if (Who->Injury != nullptr) { Who->Injury->Heal(); }
	}
}

bool ATDMissionEdge::ComeTo(ATDCharacter* Who, const TCHAR* Why)
{
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn())
	{
		Who->Rope->ClipOut();
	}
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->TeleportTo(SafePlace + FVector(0.0, 0.0, 4.0), FRotator(0.0, SafeFacing.Yaw, 0.0), false, true);
	Who->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
	{
		PC->SetControlRotation(FRotator(-6.0, SafeFacing.Yaw, 0.0));
		if (PC->PlayerCameraManager != nullptr)
		{
			PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.8f, FLinearColor::Black, true, false);
		}
	}
	bFading = false;
	if (Who->Interaction != nullptr)
	{
		Who->Interaction->ShowToast(LOCTEXT("CameTo", "Moss has you by the collar. Stay back from that edge until you're clipped in"), 6.f);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.2: came to at %s after %s; still at: %s"), *SafePlace.ToCompactString(), Why,
		UTF8_TO_TCHAR(TD::Mission::Edge12::StepName(LastStep)));
	return true;
}

// ------------------------------------------------------------------ TD_M12
void ATDMissionEdge::Command(const FString& What, bool bAndQuit)
{
	if (What.Equals(TEXT("auto"), ESearchCase::IgnoreCase))
	{
		bAuto = true;
		bQuits = bAndQuit;
		AutoStage = 0;
		AutoWait = 3.5f;
		AutoStageClock = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m12] auto: on"));
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD m12] step: %s"), UTF8_TO_TCHAR(TD::Mission::Edge12::StepName(Logic.GetStep())));
}

void ATDMissionEdge::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m12] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionEdge::AutoFace(ATDCharacter* Who, const FVector& Target) const
{
	if (AController* Mine = Who->GetController())
	{
		Mine->SetControlRotation((Target - Who->GetPawnViewLocation()).Rotation());
	}
}

// Puts the player on his feet this far from Target, on the side nearest to Prefer from which he can see it.
bool ATDMissionEdge::AutoStand(ATDCharacter* Who, const FVector& Target, double Distance, const FVector& Prefer)
{
	const double Half = Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float Radius = Who->GetCapsuleComponent()->GetScaledCapsuleRadius();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDEdgeAuto), false, Who);
	double Best = -10.0;
	FVector Stand = FVector::ZeroVector;
	for (int32 I = 0; I < 24; ++I)
	{
		const FVector Dir = FVector::ForwardVector.RotateAngleAxis(15.0 * I, FVector::UpVector);
		const FVector Spot = Target + Dir * Distance;
		FHitResult Floor;
		if (!GetWorld()->LineTraceSingleByChannel(Floor, FVector(Spot.X, Spot.Y, Target.Z + 90.0), FVector(Spot.X, Spot.Y, Target.Z - 260.0), ECC_Pawn, Q) || Floor.ImpactNormal.Z < 0.7)
		{
			continue;
		}
		const FVector Body = Floor.ImpactPoint + FVector(0.0, 0.0, Half + 3.0);
		if (GetWorld()->OverlapBlockingTestByChannel(Body, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, static_cast<float>(Half)), Q))
		{
			continue;
		}
		FHitResult Between;
		const FVector Eye = Floor.ImpactPoint + FVector(0.0, 0.0, 165.0);
		const bool bSees = !GetWorld()->LineTraceSingleByChannel(Between, Eye, Target, ECC_Visibility, Q) || FVector::Dist(Between.ImpactPoint, Target) < 60.0;
		const double Score = FVector::DotProduct(Dir, Prefer.GetSafeNormal2D()) + (bSees ? 3.0 : 0.0);
		if (Score > Best)
		{
			Best = Score;
			Stand = Body;
		}
	}
	if (Best < -5.0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD m12] auto: nowhere to stand by %s"), *Target.ToCompactString());
		return false;
	}
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->TeleportTo(Stand, (Target - Stand).GetSafeNormal2D().Rotation());
	AutoFace(Who, Target);
	return true;
}

void ATDMissionEdge::AutoUse(ATDCharacter* Who, AActor* Target, const TCHAR* What)
{
	const bool bSeen = Who->Interaction->GetFocus() == Target;
	const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
	const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
	UE_LOG(LogTemp, Display, TEXT("[TD m12] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
}

// One thing after another, each through the functions the keys use. Every stage waits, looks, takes its picture and acts.
void ATDMissionEdge::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoStageClock += DeltaSeconds;
	if (AutoWait > 0.f || Who->Interaction == nullptr)
	{
		return;
	}
	const auto Spot = [this](const TCHAR* Label, bool bGood, int32 Skip) -> ATDAnchorSpot*
	{
		for (ATDAnchorSpot* S : Anchors)
		{
			if (IsValid(S) && S->bGood == bGood && (Label == nullptr || S->Group == FName(Label)) && Skip-- == 0) { return S; }
		}
		return nullptr;
	};
	const FVector Lip = (LipFrom + LipTo) * 0.5;
	const FVector Along = (LipTo - LipFrom).GetSafeNormal2D();
	FVector Inland(-Along.Y, Along.X, 0.0);
	if (Anchors.Num() > 0 && FVector::DotProduct(Inland, Anchors[0]->GetActorLocation() - Lip) < 0.0) { Inland = -Inland; }
	const FVector Here = Who->GetActorLocation();

	switch (AutoStage)
	{
	case 0:   // Moss is on, the first help text is up
		AutoShot(TEXT("arrive"));
		AutoNext(0.6f);
		break;
	case 1:
		if (Captain != nullptr) { AutoStand(Who, Captain->GetActorLocation() + FVector(0.0, 0.0, 55.0), 150.0, Here - Captain->GetActorLocation()); }
		AutoNext(1.6f);
		break;
	case 2:
		AutoShot(TEXT("the officer in charge"));
		AutoNext(0.3f);
		break;
	case 3:
		AutoUse(Who, Captain, TEXT("talk to the officer"));
		AutoStageClock = 0.f;
		AutoNext(1.6f);
		break;
	case 4:   // the first choice, every time there is one
		if (Who->Talk != nullptr && Who->Talk->IsTalking())
		{
			Who->Talk->Pick(0);
			AutoWait = 0.8f;
			break;
		}
		AutoStand(Who, Kit != nullptr ? Kit->GetActorLocation() : Here, 105.0, Here - (Kit != nullptr ? Kit->GetActorLocation() : Here));
		AutoNext(1.6f);
		break;
	case 5:
		AutoShot(TEXT("the anchor kit"));
		AutoNext(0.3f);
		break;
	case 6:
		AutoUse(Who, Kit, TEXT("take the kit"));
		AutoNext(2.2f);
		break;
	case 7:
		if (LastStep != EStep::Anchors) { AutoWait = 0.5f; break; }
		if (ATDAnchorSpot* Bad = Spot(nullptr, false, 0)) { AutoStand(Who, Bad->GetActorLocation(), 110.0, Here - Bad->GetActorLocation()); }
		AutoNext(1.4f);
		break;
	case 8:
		AutoUse(Who, Spot(nullptr, false, 0), TEXT("check a bad anchor"));
		AutoNext(2.3f);
		break;
	case 9:
		AutoShot(TEXT("a bad anchor's verdict"));
		AutoNext(0.4f);
		break;
	case 10:
		if (ATDAnchorSpot* Eye = Spot(TEXT("engine"), true, 0)) { AutoStand(Who, Eye->GetActorLocation(), 110.0, Here - Eye->GetActorLocation()); }
		AutoNext(1.3f);
		break;
	case 11:
		AutoUse(Who, Spot(TEXT("engine"), true, 0), TEXT("check the tow eye"));
		AutoNext(2.2f);
		break;
	case 12:
		AutoUse(Who, Spot(TEXT("engine"), true, 0), TEXT("sling the tow eye"));
		AutoNext(5.0f);
		break;
	case 13:
		AutoShot(TEXT("the slung tow eye"));
		AutoNext(0.4f);
		break;
	case 14:
		if (ATDAnchorSpot* Other = Spot(TEXT("engine"), true, 1)) { AutoStand(Who, Other->GetActorLocation(), 110.0, Here - Other->GetActorLocation()); }
		AutoNext(1.2f);
		break;
	case 15:
		AutoUse(Who, Spot(TEXT("engine"), true, 1), TEXT("check the other tow eye"));
		AutoNext(2.2f);
		break;
	case 16:   // has to be refused: the same engine twice
		AutoUse(Who, Spot(TEXT("engine"), true, 1), TEXT("sling the other tow eye"));
		AutoNext(0.8f);
		break;
	case 17:
		AutoShot(TEXT("the same engine twice"));
		AutoNext(0.4f);
		break;
	case 18:
		if (ATDAnchorSpot* Lamp = Spot(TEXT("lamp"), true, 0)) { AutoStand(Who, Lamp->GetActorLocation(), 110.0, Here - Lamp->GetActorLocation()); }
		AutoNext(1.3f);
		break;
	case 19:
		AutoUse(Who, Spot(TEXT("lamp"), true, 0), TEXT("check the lamp column"));
		AutoNext(2.2f);
		break;
	case 20:
		AutoUse(Who, Spot(TEXT("lamp"), true, 0), TEXT("sling the lamp column"));
		AutoNext(5.0f);
		break;
	case 21:
		AutoShot(TEXT("the slung lamp column"));
		AutoNext(0.4f);
		break;
	case 22:   // too near the anchors: far too wide
		if (LastStep != EStep::Master) { AutoWait = 0.5f; break; }
		AutoStand(Who, Lip + Inland * 1000.0, 60.0, Inland);
		if (const ATDAnchorSpot* Lamp = Spot(TEXT("lamp"), true, 0))
		{
			AutoFace(Who, Lamp->GetActorLocation());
		}
		else
		{
			AutoFace(Who, Lip);
		}
		AutoNext(1.5f);
		break;
	case 23:
		AutoShot(TEXT("too wide"));
		AutoNext(0.4f);
		break;
	case 24:   // 2.5 m from the middle of the lip, looking back up the legs
		AutoStand(Who, Lip + Inland * 195.0, 5.0, Inland);
		AutoFace(Who, Lip + Inland * 700.0);
		AutoNext(1.6f);
		break;
	case 25:
		AutoShot(TEXT("both ends in hand, the place is good"));
		AutoNext(0.3f);
		break;
	case 26:
	{
		const bool bOk = TryTie(Who, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m12] auto: tie the master point: %s"), bOk ? TEXT("begun") : TEXT("refused"));
		AutoNext(4.2f);
		break;
	}
	case 27:
		if (LastStep != EStep::Load) { AutoWait = 0.5f; if (AutoStageClock > 40.f) { AutoStage = 24; AutoStageClock = 0.f; } break; }
		if (Master != nullptr) { AutoStand(Who, Master->GetKnot() + FVector(0.0, 0.0, 15.0), 95.0, -Inland); }
		AutoNext(1.4f);
		break;
	case 28:
		AutoShot(TEXT("tied, lying slack"));
		AutoNext(0.3f);
		break;
	case 29:
		AutoUse(Who, Master, TEXT("lean on it"));
		AutoNext(2.4f);
		break;
	case 30:
		AutoShot(TEXT("leaning on it"));
		AutoNext(2.0f);
		break;
	case 31:
		if (LastStep != EStep::Edge) { AutoWait = 0.5f; break; }
		if (Roller != nullptr) { AutoStand(Who, Roller->GetActorLocation(), 110.0, Inland); }
		AutoNext(1.5f);
		break;
	case 32:
		AutoShot(TEXT("the lip"));
		AutoNext(0.3f);
		break;
	case 33:
		AutoUse(Who, Roller, TEXT("set the roller"));
		AutoNext(4.0f);
		break;
	case 34:
		AutoShot(TEXT("her word, the roller set"));
		AutoNext(0.5f);
		break;
	case 35:
		if (LastStep != EStep::Over) { AutoWait = 0.5f; break; }
		if (Master != nullptr) { AutoStand(Who, Master->GetKnot() + FVector(0.0, 0.0, 15.0), 85.0, Inland + Along); }
		AutoNext(1.4f);
		break;
	case 36:
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("clip"), 0.f); }
		AutoNext(1.6f);
		break;
	case 37:
		AutoShot(TEXT("clipped in"));
		AutoNext(0.3f);
		break;
	case 38:   // to the roller and over, letting rope through
	{
		const FVector Over = (Roller != nullptr ? Roller->GetActorLocation() : Lip) - Inland * 60.0;
		AutoFace(Who, FVector(Over.X, Over.Y, Who->GetPawnViewLocation().Z - 60.0));
		Who->TD_Walk(static_cast<float>(FVector::Dist2D(Here, Over) / 100.0), 0.f);
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 30.f); }
		AutoStageClock = 0.f;
		AutoNext(1.0f);
		break;
	}
	case 39:
		if (LastStep != EStep::Done && AutoStageClock < 45.f) { AutoWait = 0.4f; break; }
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 0.1f); }
		AutoFace(Who, (Roller != nullptr ? Roller->GetActorLocation() : Lip) + Inland * 30.0);
		AutoNext(2.0f);
		break;
	case 40:
		AutoShot(TEXT("over the edge, looking up the rope"));
		AutoNext(1.0f);
		break;
	case 41:
		UE_LOG(LogTemp, Display, TEXT("[TD m12] auto: finished at: %s, %d shots, edge wear %.1f %%, the player at %s"), UTF8_TO_TCHAR(TD::Mission::Edge12::StepName(LastStep)), AutoShots,
			Who->Rope != nullptr ? Who->Rope->GetRopeDamage() * 100.f : 0.f, *Here.ToCompactString());
		bAuto = false;
		if (APlayerController* PC = bQuits ? Cast<APlayerController>(Who->GetController()) : nullptr) { PC->ConsoleCommand(TEXT("quit")); }
		break;
	default:
		bAuto = false;
		break;
	}
}

#undef LOCTEXT_NAMESPACE
