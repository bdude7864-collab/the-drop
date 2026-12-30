// THE DROP - mission 1.3 "Halloran Court" in a level. See TDMissionCourt.h.
#include "Mission/TDMissionCourt.h"

#include "Body/TDGasMonitorComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Cast/TDFearSubsystem.h"
#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/TargetPoint.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Mission/TDAnchorSpot.h"
#include "Mission/TDCallOutComponent.h"
#include "Mission/TDCallPoint.h"
#include "Mission/TDCourtCreep.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Mission/TDStretcherLine.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/AmbientSound.h"
#include "Sound/SoundBase.h"
#include "Talk/TDTalkComponent.h"
#include "TDCharacter.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"
#include "World/TDFlammableZone.h"
#include "World/TDLiveWire.h"

#define LOCTEXT_NAMESPACE "TDMissionCourt"

namespace
{
	FAutoConsoleCommandWithWorldAndArgs CommandM13(TEXT("TD_M13"), TEXT("Mission 1.3: TD_M13 step | goto <step> | auto"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (World == nullptr)
			{
				return;
			}
			for (TActorIterator<ATDMissionCourt> It(World); It; ++It)
			{
				It->Command(Args);
				return;
			}
			// Before L_M1_TheCourt exists, spawn a complete Mission 1.3 test rig on demand (e.g. in L_M0_RopeLab).
			if (Args.Num() > 0 && (Args[0].Equals(TEXT("auto"), ESearchCase::IgnoreCase)
				|| Args[0].Equals(TEXT("goto"), ESearchCase::IgnoreCase)
				|| Args[0].Equals(TEXT("spawn"), ESearchCase::IgnoreCase)))
			{
				if (ATDMissionCourt* Spawned = ATDMissionCourt::SpawnTestRig(World))
				{
					Spawned->Command(Args);
					return;
				}
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m13] no mission 1.3 in this level (use TD_M13 auto or TD_M13 spawn to test in RopeLab)"));
		}));
}

ATDMissionCourt::ATDMissionCourt()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ATDMissionCourt::BeginPlay()
{
	Super::BeginPlay();
	WoodBangSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Court/S_TD_Wood_Bang.S_TD_Wood_Bang"), nullptr, LOAD_NoWarn);
	KnockPipeSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Court/S_TD_Knock_Pipe.S_TD_Knock_Pipe"), nullptr, LOAD_NoWarn);
	DiscoverActors();
}

void ATDMissionCourt::DiscoverActors()
{
	UWorld* World = GetWorld();
	if (World == nullptr)
	{
		return;
	}

	for (TActorIterator<ATDMissionSpot> It(World); It; ++It)
	{
		if (GasCock == nullptr && It->SpotId == FName(TEXT("GasCock"))) { GasCock = *It; }
		if (FuseBoard == nullptr && It->SpotId == FName(TEXT("FuseBoard"))) { FuseBoard = *It; }
		if (Block == nullptr && It->SpotId == FName(TEXT("Block"))) { Block = *It; }
		if (Wardrobe == nullptr && It->SpotId == FName(TEXT("Wardrobe"))) { Wardrobe = *It; }
		if (PullClear == nullptr && It->SpotId == FName(TEXT("PullClear"))) { PullClear = *It; }
		if (ThrowLine == nullptr && It->SpotId == FName(TEXT("ThrowLine"))) { ThrowLine = *It; }
		if (StrapIn == nullptr && It->SpotId == FName(TEXT("StrapIn"))) { StrapIn = *It; }
		if (RideOut == nullptr && It->SpotId == FName(TEXT("RideOut"))) { RideOut = *It; }
	}
	if (Ana == nullptr)
	{
		for (TActorIterator<ATDPerson> It(World); It; ++It)
		{
			if (It->PersonName.ToString().Contains(TEXT("Ana")) || It->GetName().Contains(TEXT("Ana")))
			{
				Ana = *It;
				break;
			}
		}
	}
	if (Kitchen == nullptr)
	{
		for (TActorIterator<ATDFlammableZone> It(World); It; ++It)
		{
			if (It->ZoneId == FName(TEXT("Kitchen")) || It->FollowZone.IsNone())
			{
				Kitchen = *It;
				if (It->ZoneId == FName(TEXT("Kitchen"))) { break; }
			}
		}
	}
	if (Wire == nullptr)
	{
		for (TActorIterator<ATDLiveWire> It(World); It; ++It) { Wire = *It; break; }
	}
	if (Line == nullptr)
	{
		for (TActorIterator<ATDStretcherLine> It(World); It; ++It) { Line = *It; break; }
	}
	if (Creep == nullptr)
	{
		for (TActorIterator<ATDCourtCreep> It(World); It; ++It) { Creep = *It; break; }
	}
	for (TActorIterator<ATDCallPoint> It(World); It; ++It)
	{
		AnaCallPoint = *It;
		if (It->CallId == FName(TEXT("Ana"))) { break; }
	}
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (WardrobeActor == nullptr && It->ActorHasTag(TEXT("TD_AnaWardrobe"))) { WardrobeActor = *It; }
		if (DummyActor == nullptr && It->ActorHasTag(TEXT("TD_Dummy"))) { DummyActor = *It; }
		if (RoofAnchor == nullptr && It->ActorHasTag(TEXT("TD_Anchor"))) { RoofAnchor = *It; }
		if (It->ActorHasTag(TEXT("TD_GasHiss")))
		{
			if (UAudioComponent* AC = It->FindComponentByClass<UAudioComponent>())
			{
				HissSources.Add({AC, AC->VolumeMultiplier});
			}
		}
	}

	Anchors.Reset();
	for (TActorIterator<ATDAnchorSpot> It(World); It; ++It)
	{
		It->SetUsable(false);
		Anchors.Add(*It);
	}

	for (TActorIterator<ATDRopeTestHarness> It(World); It; ++It)
	{
		Harness = *It;
		It->bShowReadout = false;
		break;
	}

	ATDMissionSpot* AllSpots[] = {GasCock, FuseBoard, Block, Wardrobe, PullClear, ThrowLine, StrapIn, RideOut};
	for (ATDMissionSpot* S : AllSpots)
	{
		if (S != nullptr)
		{
			S->OnUsed.RemoveAll(this);
			S->OnUsed.AddUObject(this, &ATDMissionCourt::HandleSpotUsed);
		}
	}
	// GasCock and FuseBoard can be done in any order, even before calling out!
	if (GasCock != nullptr) { GasCock->SetEnabled(true); }
	if (FuseBoard != nullptr)
	{
		FuseBoard->SetEnabled(true);
		TWeakObjectPtr<ATDMissionCourt> Self(this);
		FuseBoard->CanBeginHold = [Self](ATDCharacter* Who) { return !Self.IsValid() || Self->CheckCanSwitchFuseBoard(Who); };
	}
	for (ATDMissionSpot* Later : {Block.Get(), Wardrobe.Get(), PullClear.Get(), ThrowLine.Get(), StrapIn.Get(), RideOut.Get()})
	{
		if (Later != nullptr) { Later->SetEnabled(false); }
	}
	if (Wardrobe != nullptr)
	{
		Wardrobe->OnHoldProgress.RemoveAll(this);
		Wardrobe->OnHoldCancelled.RemoveAll(this);
		Wardrobe->OnHoldProgress.AddUObject(this, &ATDMissionCourt::HandleWardrobeProgress);
		Wardrobe->OnHoldCancelled.AddUObject(this, &ATDMissionCourt::HandleWardrobeCancelled);
	}
	if (PullClear != nullptr)
	{
		PullClear->OnHoldProgress.RemoveAll(this);
		PullClear->OnHoldProgress.AddUObject(this, &ATDMissionCourt::HandlePullProgress);
	}
	if (WardrobeActor != nullptr)
	{
		WardrobeActor->GetRootComponent()->SetMobility(EComponentMobility::Movable);
		WardrobeBaseLoc = WardrobeActor->GetActorLocation();
		bHaveWardrobeBase = true;
	}
	if (Ana != nullptr)
	{
		AnaBaseLoc = Ana->GetActorLocation();
		bHaveAnaBase = true;
		Ana->TalkFirst = TEXT("M13_Ana_GasFirst");   // before the gas is safe she only says M13_Ana_GasFirst
	}
	if (Line != nullptr)
	{
		Line->OnKnocked.RemoveAll(this);
		Line->OnLanded.RemoveAll(this);
		Line->OnKnocked.AddUObject(this, &ATDMissionCourt::HandleStretcherKnocked);
		Line->OnLanded.AddUObject(this, &ATDMissionCourt::HandleStretcherLanded);
		Line->SetState(ETDStretcherState::Hidden);
	}

	SafeFlatPlace = Flat.IsValid ? Flat.GetCenter() : (Ana != nullptr ? Ana->GetActorLocation() + FVector(100.0, 0.0, 88.0) : GetActorLocation());
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.3 Halloran Court: Ana %s, kitchen %s, wire %s, line %s, creep %s, %d flat anchor(s)"),
		*GetNameSafe(Ana), *GetNameSafe(Kitchen), *GetNameSafe(Wire), *GetNameSafe(Line), *GetNameSafe(Creep), Anchors.Num());
}

void ATDMissionCourt::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UTDTalkComponent* Talk = BoundTalk.Get())
	{
		Talk->OnOutcome.RemoveAll(this);
	}
	if (UTDCallOutComponent* Call = BoundCall.Get())
	{
		Call->OnCalled.RemoveAll(this);
		Call->OnHeard.RemoveAll(this);
		Call->SetCallEnabled(false);
	}
	if (ATDCharacter* Who = BoundTo.Get())
	{
		if (Who->Injury != nullptr) { Who->Injury->ComeTo = nullptr; }
	}
	Super::EndPlay(EndPlayReason);
}

void ATDMissionCourt::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who)
	{
		return;
	}
	BoundTo = Who;
	if (UTDTalkComponent* Old = BoundTalk.Get())
	{
		Old->OnOutcome.RemoveAll(this);
	}
	BoundTalk = Who->Talk.Get();
	if (Who->Talk != nullptr)
	{
		Who->Talk->OnOutcome.AddUObject(this, &ATDMissionCourt::HandleOutcome);
	}
	if (UTDCallOutComponent* OldCall = BoundCall.Get())
	{
		OldCall->OnCalled.RemoveAll(this);
		OldCall->OnHeard.RemoveAll(this);
	}
	BoundCall = Who->CallOut.Get();
	if (Who->CallOut != nullptr)
	{
		Who->CallOut->OnCalled.AddUObject(this, &ATDMissionCourt::HandleCalled);
		Who->CallOut->OnHeard.AddUObject(this, &ATDMissionCourt::HandleHeard);
		Who->CallOut->SetCallEnabled(true);   // calling works in any order once in the mission
	}
	SafeRoofPlace = Who->GetActorLocation();
	if (Who->Injury != nullptr)
	{
		TWeakObjectPtr<ATDMissionCourt> Self(this);
		TWeakObjectPtr<ATDCharacter> Body(Who);
		Who->Injury->ComeTo = [Self, Body]() { return Self.IsValid() && Body.IsValid() && Self->ComeTo(Body.Get(), TEXT("a fall")); };
	}
}

float ATDMissionCourt::RoofEdgeZ() const
{
	if (FloorZ.Num() >= 6)
	{
		return FloorZ[5] + 300.f;
	}
	if (RoofAnchor != nullptr)
	{
		return static_cast<float>(RoofAnchor->GetActorLocation().Z - 35.0);
	}
	return static_cast<float>(SafeRoofPlace.Z - 90.0);
}

FVector ATDMissionCourt::AnaPlace() const
{
	if (Ana != nullptr)
	{
		return Ana->GetActorLocation() + FVector(0.0, 0.0, 40.0);
	}
	return Flat.IsValid ? Flat.GetCenter() : GetActorLocation();
}

bool ATDMissionCourt::CheckCanSwitchFuseBoard(ATDCharacter* Who)
{
	const FVector SampleAt = Who != nullptr ? (Who->GetActorLocation() + FVector(0.0, 0.0, 25.0))
		: (FuseBoard != nullptr ? FuseBoard->GetActorLocation() : GetActorLocation());
	float Lel = ATDFlammableZone::LelAtWorld(GetWorld(), SampleAt);
	if (FuseBoard != nullptr)
	{
		Lel = FMath::Max(Lel, ATDFlammableZone::LelAtWorld(GetWorld(), FuseBoard->GetActorLocation()));
	}
	if (Lel >= 10.f)
	{
		const std::string Msg = TD::Mission::Court13::FuseRefusalLine(Lel);
		if (Who != nullptr && Who->Interaction != nullptr)
		{
			Who->Interaction->ShowToast(FText::FromString(UTF8_TO_TCHAR(Msg.c_str())), 3.5f);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD mission] fuse board refused at %.1f %% LEL: %s"), Lel, UTF8_TO_TCHAR(Msg.c_str()));
		return false;
	}
	return true;
}

void ATDMissionCourt::HandleOutcome(FName Outcome, AActor* /*With*/)
{
	if (Outcome == FName(TEXT("M13_Free")))
	{
		bAnaTalked = true;
		if (Ana != nullptr)
		{
			Ana->TalkFirst = NAME_None;
		}
	}
}

void ATDMissionCourt::HandleWardrobeProgress(ATDMissionSpot* /*Spot*/, float Progress01)
{
	if (WardrobeActor != nullptr && bHaveWardrobeBase)
	{
		// Rises 12 cm at its free end as Eli holds E.
		WardrobeActor->SetActorLocation(WardrobeBaseLoc + FVector(0.0, 0.0, FMath::Max(WardrobeRestCm, 12.f * Progress01)));
	}
}

void ATDMissionCourt::HandlePullProgress(ATDMissionSpot* /*Spot*/, float Progress01)
{
	// She slides over the floor while he pulls; when he lets go she stays there, and the next pull goes on from there.
	PulledShare = FMath::Max(PulledShare, FMath::SmoothStep(0.f, 1.f, Progress01));
	if (Ana != nullptr && bHaveAnaBase)
	{
		Ana->SetActorLocation(AnaBaseLoc + PulledClearBy * PulledShare);
	}
}

void ATDMissionCourt::HandleWardrobeCancelled(ATDMissionSpot* /*Spot*/)
{
	if (bWardrobeUp)
	{
		return;
	}
	if (WardrobeActor != nullptr && bHaveWardrobeBase)
	{
		// Comes down onto the wooden block (+3 cm) with a bang; Ana is unhurt.
		WardrobeRestCm = bBlockSet ? 3.f : 0.f;
		WardrobeActor->SetActorLocation(WardrobeBaseLoc + FVector(0.0, 0.0, WardrobeRestCm));
	}
	if (WoodBangSound != nullptr && GetWorld() != nullptr && GetWorld()->IsGameWorld())
	{
		const FVector At = WardrobeActor != nullptr ? WardrobeActor->GetActorLocation() : AnaPlace();
		UGameplayStatics::PlaySoundAtLocation(this, WoodBangSound, At, 1.f);
	}
	UTDFearSubsystem::ReportScare(this, WardrobeActor != nullptr ? WardrobeActor->GetActorLocation() : AnaPlace(), 0.8f, 1500.f);
	if (BoundTo.IsValid() && BoundTo->Interaction != nullptr)
	{
		BoundTo->Interaction->ShowToast(LOCTEXT("BlockCaughtIt", "That's what the block is for."), 3.4f);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] wardrobe slipped onto the wooden block: Ana unhurt"));
}

void ATDMissionCourt::HandleSpotUsed(ATDMissionSpot* Spot)
{
	if (Spot == nullptr)
	{
		return;
	}
	if (Spot == GasCock)
	{
		bCockShut = true;
		for (TActorIterator<ATDFlammableZone> It(GetWorld()); It; ++It)
		{
			It->SetLeaking(false);
		}
		HissFadeElapsed = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] gas cock shut: gas falling, hiss fading over 2 s"));
	}
	else if (Spot == FuseBoard)
	{
		bPowerOff = true;
		if (Wire != nullptr)
		{
			Wire->SetLive(false);
		}
	}
	else if (Spot == Block)
	{
		bBlockSet = true;
		if (Wardrobe != nullptr && !bWardrobeUp) { Wardrobe->SetEnabled(true); }
	}
	else if (Spot == Wardrobe)
	{
		bWardrobeUp = true;
		if (WardrobeActor != nullptr && bHaveWardrobeBase)
		{
			WardrobeActor->SetActorLocation(WardrobeBaseLoc + FVector(0.0, 0.0, 12.0));
		}
		if (PullClear != nullptr && !bPulledClear) { PullClear->SetEnabled(true); }
	}
	else if (Spot == PullClear)
	{
		bPulledClear = true;
		if (Ana != nullptr && bHaveAnaBase)
		{
			Ana->SetActorLocation(AnaBaseLoc + PulledClearBy);
		}
	}
	else if (Spot == ThrowLine)
	{
		bLinePulledIn = true;
		if (Line != nullptr)
		{
			Line->SetState(ETDStretcherState::Line);
		}
		for (ATDAnchorSpot* A : Anchors)
		{
			if (IsValid(A)) { A->SetUsable(true); }
		}
	}
	else if (Spot == StrapIn)
	{
		bStrappedIn = true;
		if (Ana != nullptr)
		{
			Ana->SetActorHiddenInGame(true);
			Ana->SetActorEnableCollision(false);
		}
		if (Line != nullptr)
		{
			Line->SetLoadedVisual(true);
			Line->SetState(ETDStretcherState::Lowering);
		}
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (PC->PlayerCameraManager != nullptr)
			{
				// A blink: he looks up and she is strapped in. The loaded stretcher is a mesh of its own, and its pictures take these few frames to arrive.
				PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.9f, FLinearColor::Black, false, false);
			}
		}
		if (BoundTo.IsValid() && BoundTo->Radio != nullptr)
		{
			BoundTo->Radio->Say(TEXT("M13_Ana_Strapped"));
		}
	}
	else if (Spot == RideOut)
	{
		bRodeOut = true;
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (PC->PlayerCameraManager != nullptr)
			{
				PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.5f, FLinearColor::Black, false, true);
			}
		}
	}
}

void ATDMissionCourt::HandleCalled(FVector At)
{
	bCalledAny = true;
	// Ana in 2A only answers from floor 4 down.
	if (AnaCallPoint != nullptr)
	{
		const float Floor4CutZ = FloorZ.Num() >= 5 ? (FloorZ[4] + 220.f) : (AnaCallPoint->GetActorLocation().Z + 800.f);
		AnaCallPoint->bEnabled = At.Z <= Floor4CutZ;
	}
	if (FloorZ.Num() >= 6 && FMath::Abs(At.Z - FloorZ[5]) <= 250.f)
	{
		bPendingFloor5Radio = true;
	}
	if (FloorZ.Num() >= 4 && FMath::Abs(At.Z - FloorZ[3]) <= 250.f)
	{
		bPendingFloor3Radio = true;
	}
}

void ATDMissionCourt::HandleHeard(ATDCallPoint* Point)
{
	if (Point != nullptr && (Point == AnaCallPoint || Point->CallId == FName(TEXT("Ana"))))
	{
		bHeardKnocks = true;
		bHeardFirstCall = true;
	}
}

void ATDMissionCourt::HandleStretcherKnocked()
{
	if (BoundTo.IsValid() && BoundTo->Radio != nullptr)
	{
		BoundTo->Radio->Say(TEXT("M13_Ana_Slower"));
	}
}

void ATDMissionCourt::HandleStretcherLanded()
{
	bStretcherLanded = true;
}

int32 ATDMissionCourt::CountSlung(TArray<ATDAnchorSpot*>& Out) const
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

bool ATDMissionCourt::IsUsingPad() const
{
	return Harness.IsValid() && Harness->IsUsingPad();
}

bool ATDMissionCourt::IsBusy(const ATDCharacter* Who) const
{
	if ((Who->Talk != nullptr && Who->Talk->IsTalking())
		|| (Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract())
		|| (Who->CallOut != nullptr && Who->CallOut->IsCallingOrListening()))
	{
		return true;
	}
	const FString Up = Who->Interaction != nullptr ? Who->Interaction->GetToast().ToString() : FString();
	return !Up.IsEmpty() && Up != LastPrompt;
}

void ATDMissionCourt::TickDummyWatch(float DeltaSeconds, ATDCharacter* Who)
{
	if (bDummySeen || DummyActor == nullptr || Who->HeadLamp == nullptr)
	{
		return;
	}
	if (Who->HeadLamp->GetLamp().GetMode() == TD::Gear::LampMode::Off || Who->HeadLamp->GetLamp().IsDead())
	{
		DummyLookClock = 0.f;
		return;
	}
	const FVector Eye = Who->GetPawnViewLocation();
	const FVector Target = DummyActor->GetComponentsBoundingBox(true).GetCenter();
	const FVector To = Target - Eye;
	const double DistCm = To.Size();
	if (DistCm < 900.0 && DistCm > 10.0)
	{
		const FVector ViewDir = Who->GetControlRotation().Vector();
		if (FVector::DotProduct(To / DistCm, ViewDir) > 0.90)
		{
			FCollisionQueryParams Q(SCENE_QUERY_STAT(TDDummyWatch), false, Who);
			FHitResult Hit;
			if (!GetWorld()->LineTraceSingleByChannel(Hit, Eye, Target, ECC_Visibility, Q) || Hit.GetActor() == DummyActor)
			{
				DummyLookClock += DeltaSeconds;
				if (DummyLookClock >= 0.4f)
				{
					bDummySeen = true;
					UE_LOG(LogTemp, Display, TEXT("[TD mission] lamp rested on TD_Dummy for 0.4 s"));
				}
				return;
			}
		}
	}
	DummyLookClock = 0.f;
}

void ATDMissionCourt::TickEdgeWarning(ATDCharacter* Who)
{
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn())
	{
		return;
	}
	const UCharacterMovementComponent* Move = Who->GetCharacterMovement();
	if (Move == nullptr || !Move->IsMovingOnGround() || FloorZ.Num() == 0)
	{
		return;
	}
	const FVector Pos = Who->GetActorLocation();
	for (int32 F = 0; F < FloorZ.Num(); ++F)
	{
		const double EdgeY = FloorEdgeY.IsValidIndex(F) ? static_cast<double>(FloorEdgeY[F]) : (Flat.IsValid ? Flat.Min.Y : -740.0);
		if (EdgeWarnedFloors.Contains(F))
		{
			continue;
		}
		if (FMath::Abs(Pos.Z - FloorZ[F]) < 160.0 && FMath::Abs(Pos.Y - EdgeY) <= 120.0)
		{
			EdgeWarnedFloors.Add(F);
			if (Who->Interaction != nullptr)
			{
				Who->Interaction->ShowToast(LOCTEXT("TornEdgeWarn", "Clip on or stay back from that edge."), 3.6f);
			}
			UE_LOG(LogTemp, Display, TEXT("[TD mission] unclipped within 1.2 m of floor %d torn edge: warned"), F);
			break;
		}
	}
}

void ATDMissionCourt::TickHissFade(float DeltaSeconds)
{
	if (HissFadeElapsed < 0.f)
	{
		return;
	}
	HissFadeElapsed += DeltaSeconds;
	const float Share = 1.f - FMath::Clamp(HissFadeElapsed / 2.0f, 0.f, 1.f);
	for (const FHissSource& S : HissSources)
	{
		if (UAudioComponent* AC = S.Comp.Get())
		{
			AC->SetVolumeMultiplier(S.BaseVolume * Share);
			if (Share <= 0.001f && AC->IsPlaying())
			{
				AC->Stop();
			}
		}
	}
	if (HissFadeElapsed >= 2.0f)
	{
		HissFadeElapsed = -1.f;
	}
}

void ATDMissionCourt::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr)
	{
		return;
	}
	BindTo(Who);
	TickHissFade(DeltaSeconds);
	TickDummyWatch(DeltaSeconds, Who);
	TickEdgeWarning(Who);

	// Floor 5 and Floor 3 radio call-backs fire right after the listening phase completes.
	if (Who->CallOut == nullptr || !Who->CallOut->IsCallingOrListening())
	{
		if (bPendingFloor5Radio)
		{
			bPendingFloor5Radio = false;
			bCalledFloor5 = true;
		}
		if (bPendingFloor3Radio)
		{
			bPendingFloor3Radio = false;
			bCalledFloor3 = true;
		}
	}

	const bool bInFlat = Flat.IsValid ? Flat.IsInside(Who->GetActorLocation())
		: (Ana != nullptr && FVector::Dist(Who->GetActorLocation(), Ana->GetActorLocation()) < 450.0);
	if (bInFlat)
	{
		bEverEnteredFlat = true;
		if (!bHeardKnocks)
		{
			// Walked into Ana's flat without calling: she knocks on the pipe as he comes in.
			bHeardKnocks = true;
			if (KnockPipeSound != nullptr && GetWorld()->IsGameWorld())
			{
				UGameplayStatics::PlaySoundAtLocation(this, KnockPipeSound, AnaPlace(), 0.9f);
			}
			if (Who->Interaction != nullptr)
			{
				Who->Interaction->ShowToast(LOCTEXT("WalkInKnocks", "Three knocks on the pipe inside the room."), 3.6f);
			}
			UE_LOG(LogTemp, Display, TEXT("[TD mission] entered Flat before calling: Ana knocked as he came in"));
		}
	}

	TArray<ATDAnchorSpot*> Slung;
	const int32 NumSlung = CountSlung(Slung);
	if (bLinePulledIn && NumSlung >= 2 && !bSentStretcherComing && Line != nullptr)
	{
		bSentStretcherComing = true;
		Line->SetAnchorPoints(Slung[0]->GetKarabinerWorldLocation(), Slung[1]->GetKarabinerWorldLocation());
		Line->SetState(ETDStretcherState::Coming);
		for (ATDAnchorSpot* A : Anchors)
		{
			if (IsValid(A)) { A->SetUsable(false); }
		}
		if (Who->Interaction != nullptr)
		{
			Who->Interaction->ShowToast(LOCTEXT("StretcherComing", "Line tied off. The rope team is hauling the stretcher up."), 3.8f);
		}
	}

	TD::Mission::Court13::Input In;
	In.bOnRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	In.BelowRoofM = (RoofEdgeZ() - Who->GetActorLocation().Z) / 100.0;
	In.bHeardKnocks = bHeardKnocks;
	In.bInFlat = bInFlat;
	In.bCockShut = bCockShut || (GasCock != nullptr && GasCock->WasUsed());
	In.bPowerOff = bPowerOff || (FuseBoard != nullptr && FuseBoard->WasUsed());
	In.LelAtAna = ATDFlammableZone::LelAtWorld(GetWorld(), AnaPlace());
	In.bAnaTalked = bAnaTalked;
	In.bBlockSet = bBlockSet || (Block != nullptr && Block->WasUsed());
	In.bWardrobeUp = bWardrobeUp || (Wardrobe != nullptr && Wardrobe->WasUsed());
	In.bPulledClear = bPulledClear || (PullClear != nullptr && PullClear->WasUsed());
	In.bLinePulledIn = bLinePulledIn || (ThrowLine != nullptr && ThrowLine->WasUsed());
	In.AnchorsSlung = NumSlung;
	In.bStretcherHere = Line == nullptr || Line->GetState() >= ETDStretcherState::Waiting;
	In.bStrappedIn = bStrappedIn || (StrapIn != nullptr && StrapIn->WasUsed());
	In.bStretcherHalf = Line != nullptr && Line->HasPassedHalfway();
	In.bStretcherLanded = bStretcherLanded || (Line != nullptr && Line->GetState() == ETDStretcherState::Landed);
	In.bRodeOut = bRodeOut || (RideOut != nullptr && RideOut->WasUsed());
	In.bCalledAny = bCalledAny;
	In.bCalledFloor5 = bCalledFloor5;
	In.bCalledFloor3 = bCalledFloor3;
	In.bDummySeen = bDummySeen;
	In.bHeardFirstCall = bHeardFirstCall;
	In.bBusy = IsBusy(Who);

	// Once gas is safe, Ana talks for real (M13_Ana_01) whenever he walks up to her.
	if (Ana != nullptr && !bAnaTalked && In.bCockShut && In.bPowerOff && In.LelAtAna < 10.0)
	{
		Ana->TalkFirst = TEXT("M13_Ana_01");
	}

	const std::vector<TD::Mission::Court13::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.3 step: %s"), UTF8_TO_TCHAR(TD::Mission::Court13::StepName(LastStep)));
		SyncWorldForStep(LastStep, Who);
	}
	for (const TD::Mission::Court13::Cue& Cue : Cues)
	{
		Act(Cue, Who);
	}

	TickSafety(DeltaSeconds, Who);
	if (bAuto)
	{
		TickAuto(DeltaSeconds, Who);
	}
}

void ATDMissionCourt::SyncWorldForStep(EStep Step, ATDCharacter* Who)
{
	if (Who->CallOut != nullptr)
	{
		Who->CallOut->SetCallEnabled(Step <= EStep::Gas);
	}
	if (Ana != nullptr && !bAnaTalked)
	{
		Ana->TalkFirst = (Step >= EStep::Ana) ? FName(TEXT("M13_Ana_01")) : FName(TEXT("M13_Ana_GasFirst"));
	}
	if (Block != nullptr && !Block->WasUsed()) { Block->SetEnabled(Step == EStep::Crib); }
	if (Wardrobe != nullptr && !Wardrobe->WasUsed()) { Wardrobe->SetEnabled(Step == EStep::Lift && !bWardrobeUp); }
	if (PullClear != nullptr && !PullClear->WasUsed()) { PullClear->SetEnabled(Step == EStep::Lift && bWardrobeUp); }
	if (ThrowLine != nullptr && !ThrowLine->WasUsed()) { ThrowLine->SetEnabled(Step == EStep::Line && !bLinePulledIn); }
	if (StrapIn != nullptr && !StrapIn->WasUsed()) { StrapIn->SetEnabled(Step == EStep::StrapIn); }
	if (RideOut != nullptr && !RideOut->WasUsed()) { RideOut->SetEnabled(Step == EStep::Out); }
}

void ATDMissionCourt::Act(const TD::Mission::Court13::Cue& Cue, ATDCharacter* Who)
{
	using TD::Mission::Court13::CueKind;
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
			Who->Interaction->ShowToast(FText::FromString(LastPrompt), 6.5f);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case CueKind::Creep:
		if (Creep != nullptr)
		{
			Creep->Creep(static_cast<float>(Cue.Number));
		}
		break;
	case CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.3 done"));
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			Game->MissionDone(TEXT("M13"), 2.0f);
		}
		break;
	}
}

void ATDMissionCourt::TickSafety(float DeltaSeconds, ATDCharacter* Who)
{
	const UCharacterMovementComponent* Move = Who->GetCharacterMovement();
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const float LowestFloorZ = FloorZ.Num() > 0 ? FloorZ[0] : static_cast<float>(SafeFlatPlace.Z - 400.0);
	const bool bFellToBottom = LastStep != EStep::Done && !bRope && Who->GetActorLocation().Z < LowestFloorZ - 250.f
		&& Move != nullptr && !Move->IsFalling() && (Who->Injury == nullptr || !Who->Injury->IsDead());
	DownClock = bFellToBottom ? DownClock + DeltaSeconds : 0.f;
	if (DownClock > 2.5f && ComeTo(Who, TEXT("a fall")))
	{
		DownClock = 0.f;
		if (Who->Injury != nullptr) { Who->Injury->Heal(); }
	}
}

bool ATDMissionCourt::ComeTo(ATDCharacter* Who, const TCHAR* Why)
{
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn())
	{
		Who->Rope->ClipOut();
	}
	const FVector Wake = bEverEnteredFlat ? SafeFlatPlace : SafeRoofPlace;
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->TeleportTo(Wake + FVector(0.0, 0.0, 8.0), FRotator::ZeroRotator, false, true);
	if (Who->Interaction != nullptr)
	{
		Who->Interaction->ShowToast(LOCTEXT("CameToCourt", "You catch yourself. Stay clipped near that drop."), 5.f);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.3: came to on %s at %s after %s; step %s"),
		bEverEnteredFlat ? TEXT("the flat") : TEXT("the roof"), *Wake.ToCompactString(), Why,
		UTF8_TO_TCHAR(TD::Mission::Court13::StepName(LastStep)));
	return true;
}

// ------------------------------------------------------------------ TD_M13 step | goto | auto
void ATDMissionCourt::GotoStep(EStep Target, ATDCharacter* Who)
{
	if (Who == nullptr)
	{
		return;
	}
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn())
	{
		Who->Rope->ClipOut();
	}
	bHeardKnocks = Target >= EStep::Gas;
	bCockShut = Target >= EStep::Ana;
	bPowerOff = Target >= EStep::Ana;
	bAnaTalked = Target >= EStep::Crib;
	bBlockSet = Target >= EStep::Lift;
	bWardrobeUp = Target >= EStep::Line;
	bPulledClear = Target >= EStep::Line;
	bLinePulledIn = Target >= EStep::StrapIn;
	bSentStretcherComing = Target >= EStep::StrapIn;
	bStrappedIn = Target >= EStep::Lower;
	bStretcherLanded = Target >= EStep::Out;
	bRodeOut = Target >= EStep::Done;

	for (TActorIterator<ATDFlammableZone> It(GetWorld()); It; ++It)
	{
		It->SetLeaking(!bCockShut);
		if (bCockShut) { It->SetLel(2.f); }
	}
	if (Wire != nullptr) { Wire->SetLive(!bPowerOff); }
	if (WardrobeActor != nullptr && bHaveWardrobeBase)
	{
		WardrobeRestCm = 0.f;
		WardrobeActor->SetActorLocation(WardrobeBaseLoc + FVector(0.0, 0.0, bWardrobeUp ? 12.0 : 0.0));
	}
	PulledShare = bPulledClear ? 1.f : 0.f;
	if (Ana != nullptr)
	{
		if (bHaveAnaBase) { Ana->SetActorLocation(AnaBaseLoc + PulledClearBy * PulledShare); }
		Ana->SetActorHiddenInGame(bStrappedIn);
		Ana->SetActorEnableCollision(!bStrappedIn);
	}
	if (Line != nullptr)
	{
		Line->SetLoadedVisual(bStrappedIn);
		Line->SetState(Target < EStep::StrapIn ? ETDStretcherState::Hidden
			: Target == EStep::StrapIn ? ETDStretcherState::Waiting
			: Target == EStep::Lower ? ETDStretcherState::Lowering
			: ETDStretcherState::Landed);
	}

	if (Target >= EStep::Gas)
	{
		bEverEnteredFlat = true;
		Who->TeleportTo(SafeFlatPlace, FRotator::ZeroRotator, false, true);
	}
	else
	{
		bEverEnteredFlat = false;
		Who->TeleportTo(SafeRoofPlace, FRotator::ZeroRotator, false, true);
	}

	Logic.SetStepForGoto(Target);
	LastStep = Target;
	bStarted = true;
	SyncWorldForStep(Target, Who);
	UE_LOG(LogTemp, Display, TEXT("[TD m13] goto: %s"), UTF8_TO_TCHAR(TD::Mission::Court13::StepName(Target)));
}

void ATDMissionCourt::Command(const TArray<FString>& Args)
{
	const FString Sub = Args.Num() > 0 ? Args[0] : TEXT("step");
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;

	if (Sub.Equals(TEXT("goto"), ESearchCase::IgnoreCase) && Args.Num() >= 2)
	{
		EStep Target = EStep::Roof;
		if (TD::Mission::Court13::ParseStep(TCHAR_TO_UTF8(*Args[1]), Target))
		{
			GotoStep(Target, Who);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[TD m13] unknown step '%s' (use roof|search|gas|ana|crib|lift|line|strapin|lower|out)"), *Args[1]);
		}
		return;
	}
	if (Sub.Equals(TEXT("auto"), ESearchCase::IgnoreCase))
	{
		bAuto = true;
		bQuits = Args.Contains(TEXT("quit"));
		AutoStage = 0;
		AutoShots = 0;
		AutoLogged = -1;
		AutoWait = 2.6f;
		AutoStageClock = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m13] auto: on"));
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD m13] step: %s"), UTF8_TO_TCHAR(TD::Mission::Court13::StepName(Logic.GetStep())));
}

ATDMissionCourt* ATDMissionCourt::SpawnTestRig(UWorld* World)
{
	if (World == nullptr)
	{
		return nullptr;
	}
	APlayerController* PC = World->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;

	// Build on L_M0_RopeLab's 50 m tower (deck at Z = 5000, facing -Y over the S1 edge at Y = -450):
	//   Roof:  X = 0, Y = -250, Z = 5000 (Player at Z = 5100)
	//   Floor 5 torn edge: Z = 4650, Floor 4: 4300, Floor 3: 3950, Floor 2 (Ana's flat 2A): Z = 3600, Floor 1: 3250, Floor 0: 2900.
	const FVector RoofStart(0.0, -240.0, 5104.0);
	if (Who != nullptr)
	{
		if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
		Who->GetCharacterMovement()->StopMovementImmediately();
		Who->TeleportTo(RoofStart, FRotator(0.0, -90.0, 0.0), false, true);
		if (PC != nullptr) { PC->SetControlRotation(FRotator(-10.0, -90.0, 0.0)); }
	}

	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UMaterialInterface* WoodMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Materials/M_TD_Rope.M_TD_Rope"), nullptr, LOAD_NoWarn);

	auto MakeBoxActor = [&](const FVector& Center, const FVector& HalfCm, const FRotator& Rot, bool bCollide, FName Tag) -> AActor*
	{
		AStaticMeshActor* A = World->SpawnActor<AStaticMeshActor>(Center, Rot);
		if (A != nullptr && Cube != nullptr)
		{
			UStaticMeshComponent* SM = A->GetStaticMeshComponent();
			SM->SetMobility(EComponentMobility::Movable);
			SM->SetStaticMesh(Cube);
			if (WoodMat != nullptr) { SM->SetMaterial(0, WoodMat); }
			SM->SetWorldScale3D(HalfCm / 50.0);
			SM->SetCollisionEnabled(bCollide ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
			if (bCollide) { SM->SetCollisionProfileName(TEXT("BlockAll")); }
			if (!Tag.IsNone()) { A->Tags.Add(Tag); }
		}
		return A;
	};

	// Roof anchor right behind the deck edge.
	AActor* AnchorRoof = MakeBoxActor(FVector(0.0, -400.0, 5045.0), FVector(12.0, 12.0, 12.0), FRotator::ZeroRotator, false, TEXT("TD_Anchor"));
	(void)AnchorRoof;

	// Dressmaker's dummy on Floor 4 ledge (Z = 4300) in front of the rope line.
	AActor* Dummy = World->SpawnActor<AStaticMeshActor>(FVector(95.0, -560.0, 4340.0), FRotator::ZeroRotator);
	if (Dummy != nullptr && Cyl != nullptr)
	{
		UStaticMeshComponent* SM = Cast<AStaticMeshActor>(Dummy)->GetStaticMeshComponent();
		SM->SetMobility(EComponentMobility::Movable);
		SM->SetStaticMesh(Cyl);
		SM->SetWorldScale3D(FVector(0.45, 0.35, 1.35));
		SM->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		SM->SetCollisionResponseToAllChannels(ECR_Ignore);
		SM->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		Dummy->Tags.Add(TEXT("TD_Dummy"));
	}

	// Ana's flat (2A) solid floor platform sticking out from the tower face at Z = 3600 (Y = -980..-440, X = -320..360).
	const double FlatZ = 3600.0;
	MakeBoxActor(FVector(20.0, -710.0, FlatZ - 15.0), FVector(340.0, 270.0, 15.0), FRotator::ZeroRotator, true, NAME_None);
	// Back wall & side columns for realistic traces and anchor spots.
	MakeBoxActor(FVector(20.0, -455.0, FlatZ + 140.0), FVector(340.0, 15.0, 140.0), FRotator::ZeroRotator, true, NAME_None);
	// Hanging ceiling lamp tagged TD_HangsFree for TDCourtCreep.
	MakeBoxActor(FVector(-30.0, -680.0, FlatZ + 225.0), FVector(6.0, 6.0, 35.0), FRotator::ZeroRotator, false, TEXT("TD_HangsFree"));
	// Wooden block revealed by Block spot (TD_AnaBlock).
	MakeBoxActor(FVector(-120.0, -650.0, FlatZ + 10.0), FVector(18.0, 12.0, 10.0), FRotator::ZeroRotator, false, TEXT("TD_AnaBlock"));
	// Wardrobe pinning Ana's legs (TD_AnaWardrobe).
	AActor* WardrobeProp = MakeBoxActor(FVector(-165.0, -650.0, FlatZ + 38.0), FVector(95.0, 42.0, 26.0), FRotator(6.0, 12.0, 0.0), false, TEXT("TD_AnaWardrobe"));

	// Ana (ATDPerson) + her pipe knock ATDCallPoint.
	ATDPerson* AnaPerson = World->SpawnActor<ATDPerson>(FVector(-180.0, -650.0, FlatZ + 88.0), FRotator(0.0, -90.0, 0.0));
	if (AnaPerson != nullptr)
	{
		AnaPerson->PersonName = FText::FromString(TEXT("Ana Kowalczyk"));
		AnaPerson->bFacesPlayer = false;
		AnaPerson->TalkFirst = TEXT("M13_Ana_GasFirst");
	}
	ATDCallPoint* CallPt = World->SpawnActor<ATDCallPoint>(FVector(-180.0, -650.0, FlatZ + 45.0), FRotator::ZeroRotator);
	if (CallPt != nullptr)
	{
		CallPt->CallId = TEXT("Ana");
		CallPt->HearMetres = 22.f;
		CallPt->Answer = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Court/S_TD_Knock_Pipe.S_TD_Knock_Pipe"), nullptr, LOAD_NoWarn);
		CallPt->bEnabled = true;
	}

	// Flammable gas zones: Kitchen (fast rise from 26 % so fuse board refuses >= 10 %, fast clear once cock is shut), SmallRoom (0.6x), FrontRoom (0.1x).
	ATDFlammableZone* KitchenZone = World->SpawnActor<ATDFlammableZone>(FVector(190.0, -620.0, FlatZ + 130.0), FRotator::ZeroRotator);
	if (KitchenZone != nullptr)
	{
		KitchenZone->ZoneId = TEXT("Kitchen");
		KitchenZone->BoxHalf = FVector(165.f, 165.f, 135.f);
		KitchenZone->StartLel = 28.f;
		KitchenZone->RisePerMinute = 35.f;
		KitchenZone->FallPerMinute = 600.f;   // clears under 10 % in ~2 s during RopeLab auto test once cock is shut
	}
	ATDFlammableZone* SmallZone = World->SpawnActor<ATDFlammableZone>(FVector(-160.0, -650.0, FlatZ + 130.0), FRotator::ZeroRotator);
	if (SmallZone != nullptr)
	{
		SmallZone->ZoneId = TEXT("SmallRoom");
		SmallZone->BoxHalf = FVector(145.f, 165.f, 135.f);
		SmallZone->RoomShare = 0.6f;
		SmallZone->FollowZone = TEXT("Kitchen");
	}
	ATDFlammableZone* FrontZone = World->SpawnActor<ATDFlammableZone>(FVector(0.0, -510.0, FlatZ + 130.0), FRotator::ZeroRotator);
	if (FrontZone != nullptr)
	{
		FrontZone->ZoneId = TEXT("FrontRoom");
		FrontZone->BoxHalf = FVector(300.f, 80.f, 135.f);
		FrontZone->RoomShare = 0.1f;
		FrontZone->FollowZone = TEXT("Kitchen");
	}
	if (USoundBase* Hiss = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Court/S_TD_Gas_Hiss.S_TD_Gas_Hiss"), nullptr, LOAD_NoWarn))
	{
		if (AAmbientSound* HissActor = World->SpawnActor<AAmbientSound>(FVector(210.0, -610.0, FlatZ + 55.0), FRotator::ZeroRotator))
		{
			HissActor->Tags.Add(TEXT("TD_GasHiss"));
			if (UAudioComponent* AC = HissActor->GetAudioComponent())
			{
				AC->SetSound(Hiss);
				AC->SetVolumeMultiplier(0.45f);
				AC->Play();
			}
		}
	}

	// Live wire in kitchen.
	ATDLiveWire* LiveWire = World->SpawnActor<ATDLiveWire>(FVector(95.0, -600.0, FlatZ + 120.0), FRotator::ZeroRotator);
	if (LiveWire != nullptr)
	{
		LiveWire->ZoneId = TEXT("Kitchen");
		LiveWire->SafeDir = FVector(-1.f, 0.2f, 0.f);   // into the room, away from the -Y torn edge
		LiveWire->PopMin = 1.6f;
		LiveWire->PopMax = 3.2f;
	}

	auto SpawnSpot = [&](FName Id, const TCHAR* Verb, const TCHAR* Name, const FVector& Loc, float Hold, FName Reveal = NAME_None) -> ATDMissionSpot*
	{
		ATDMissionSpot* S = World->SpawnActor<ATDMissionSpot>(Loc, FRotator::ZeroRotator);
		if (S != nullptr)
		{
			S->SpotId = Id;
			S->Verb = FText::FromString(Verb);
			S->SpotName = FText::FromString(Name);
			S->HoldSeconds = Hold;
			S->BoxHalf = FVector(45.f, 45.f, 45.f);
			S->RevealTag = Reveal;
		}
		return S;
	};

	ATDMissionSpot* SpotCock = SpawnSpot(TEXT("GasCock"), TEXT("Shut"), TEXT("Gas cock"), FVector(215.0, -620.0, FlatZ + 65.0), 1.0f);
	ATDMissionSpot* SpotFuse = SpawnSpot(TEXT("FuseBoard"), TEXT("Switch off"), TEXT("Fuse board"), FVector(235.0, -520.0, FlatZ + 135.0), 0.8f);
	ATDMissionSpot* SpotBlock = SpawnSpot(TEXT("Block"), TEXT("Set"), TEXT("Wooden block"), FVector(-120.0, -650.0, FlatZ + 35.0), 1.2f, TEXT("TD_AnaBlock"));
	ATDMissionSpot* SpotWard = SpawnSpot(TEXT("Wardrobe"), TEXT("Lift"), TEXT("Wardrobe"), FVector(-135.0, -650.0, FlatZ + 55.0), 4.0f);
	ATDMissionSpot* SpotPull = SpawnSpot(TEXT("PullClear"), TEXT("Pull clear"), TEXT("Ana"), FVector(-180.0, -650.0, FlatZ + 50.0), 2.0f);
	ATDMissionSpot* SpotThrow = SpawnSpot(TEXT("ThrowLine"), TEXT("Pull in"), TEXT("Line from the rope team"), FVector(15.0, -880.0, FlatZ + 70.0), 1.5f);
	ATDMissionSpot* SpotStrap = SpawnSpot(TEXT("StrapIn"), TEXT("Strap in"), TEXT("Ana"), FVector(15.0, -880.0, FlatZ + 60.0), 3.0f);
	ATDMissionSpot* SpotRide = SpawnSpot(TEXT("RideOut"), TEXT("Clip on"), TEXT("The line"), FVector(15.0, -880.0, FlatZ + 110.0), 1.0f);

	auto SpawnAnchor = [&](const FVector& Loc, const TCHAR* Name, FName Group, bool bGood, const TCHAR* Verdict, float Wrap)
	{
		if (ATDAnchorSpot* A = World->SpawnActor<ATDAnchorSpot>(Loc, FRotator::ZeroRotator))
		{
			A->SpotName = FText::FromString(Name);
			A->Group = Group;
			A->bGood = bGood;
			A->Verdict = FText::FromString(Verdict);
			A->WrapRadiusCm = Wrap;
			A->CheckSeconds = 1.0f;
			A->SlingSeconds = 2.2f;
			A->BoxHalf = FVector(32.f, 32.f, 38.f);
		}
	};
	SpawnAnchor(FVector(-260.0, -540.0, FlatZ + 75.0), TEXT("Column"), TEXT("column"), true, TEXT("The frame itself. If this goes, the building goes."), 10.f);
	SpawnAnchor(FVector(65.0, -500.0, FlatZ + 75.0), TEXT("Wall stub"), TEXT("stub"), true, TEXT("Steel all through it, and it runs down three floors."), 0.f);
	SpawnAnchor(FVector(-40.0, -780.0, FlatZ + 55.0), TEXT("Radiator"), TEXT("rad"), false, TEXT("Two screws in plaster."), 0.f);
	SpawnAnchor(FVector(140.0, -780.0, FlatZ + 55.0), TEXT("Kitchen unit"), TEXT("unit"), false, TEXT("Chipboard. It would come with me."), 0.f);

	ATDStretcherLine* Stretcher = World->SpawnActor<ATDStretcherLine>(FVector(15.0, -940.0, FlatZ + 155.0), FRotator::ZeroRotator);
	if (Stretcher != nullptr)
	{
		Stretcher->FlatEnd = FVector(15.0, -940.0, FlatZ + 155.0);
		Stretcher->RimEnd = FVector(15.0, -1480.0, 2600.0);   // ~11.4 m guide line down to the rim team for crisp auto test timing
		Stretcher->SagCm = 40.f;
		Stretcher->Rubs = {0.18f, 0.34f};
	}

	ATDCourtCreep* CreepActor = World->SpawnActor<ATDCourtCreep>(FVector(0.0, -700.0, FlatZ + 200.0), FRotator::ZeroRotator);

	// Spawn ATDMissionCourt deferred so all properties are wired before BeginPlay runs DiscoverActors().
	FTransform CourtXf(FRotator::ZeroRotator, FVector(0.0, -700.0, FlatZ + 100.0));
	ATDMissionCourt* Court = World->SpawnActorDeferred<ATDMissionCourt>(ATDMissionCourt::StaticClass(), CourtXf);
	if (Court != nullptr)
	{
		Court->Ana = AnaPerson;
		Court->GasCock = SpotCock;
		Court->FuseBoard = SpotFuse;
		Court->Block = SpotBlock;
		Court->Wardrobe = SpotWard;
		Court->PullClear = SpotPull;
		Court->ThrowLine = SpotThrow;
		Court->StrapIn = SpotStrap;
		Court->RideOut = SpotRide;
		Court->Kitchen = KitchenZone;
		Court->Wire = LiveWire;
		Court->Line = Stretcher;
		Court->Creep = CreepActor;
		Court->WardrobeActor = WardrobeProp;
		Court->FloorZ = {2900.f, 3250.f, 3600.f, 3950.f, 4300.f, 4650.f};
		Court->Flat = FBox(FVector(-320.0, -980.0, FlatZ - 30.0), FVector(360.0, -440.0, FlatZ + 280.0));
		UGameplayStatics::FinishSpawningActor(Court, CourtXf);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD m13] spawned RopeLab Mission 1.3 vertical test rig"));
	return Court;
}

// ------------------------------------------------------------------ TD_M13 auto
void ATDMissionCourt::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m13] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionCourt::AutoFace(ATDCharacter* Who, const FVector& Target) const
{
	if (AController* Mine = Who->GetController())
	{
		Mine->SetControlRotation((Target - Who->GetPawnViewLocation()).Rotation());
	}
}

void ATDMissionCourt::AutoMoveTo(ATDCharacter* Who, const FVector& StandAt, const FVector& LookAt) const
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->TeleportTo(StandAt, (LookAt - StandAt).GetSafeNormal2D().Rotation(), false, true);
	AutoFace(Who, LookAt);
}

// Puts Eli on the floor beside something, where he fits and can see it: the same script then runs in any level.
bool ATDMissionCourt::AutoStandBy(ATDCharacter* Who, const AActor* At, float Away) const
{
	if (At == nullptr)
	{
		return false;
	}
	const UWorld* World = GetWorld();
	const FVector Thing = At->GetActorLocation();
	const float Half = Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(), Radius = Who->GetCapsuleComponent()->GetScaledCapsuleRadius();
	const double Eye = Who->GetPawnViewLocation().Z - Who->GetActorLocation().Z;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDAutoStandBy), false, Who);
	Params.AddIgnoredActor(At);
	const FVector Home = Flat.IsValid ? Flat.GetCenter() : SafeFlatPlace;
	FVector Best = FVector::ZeroVector;
	double BestCost = TNumericLimits<double>::Max();
	for (const float Far : {Away, Away * 0.8f, Away * 1.2f, Away * 0.62f})
	{
		for (int32 I = 0; I < 16; ++I)
		{
			const FVector Out = FRotator(0.f, I * 22.5f, 0.f).Vector() * Far;
			FHitResult Floor;
			if (!World->LineTraceSingleByChannel(Floor, Thing + Out + FVector(0.0, 0.0, 60.0), Thing + Out - FVector(0.0, 0.0, 260.0), ECC_Pawn, Params)
				|| Floor.bStartPenetrating || Floor.ImpactNormal.Z < 0.7)
			{
				continue;
			}
			const FVector Stand = Floor.ImpactPoint + FVector(0.0, 0.0, Half + 3.0);
			// The spot's middle may sit inside a cooker or a radiator: a hand's breadth in front of it is near enough to see it.
			const FVector Eyes = Stand + FVector(0.0, 0.0, Eye);
			FHitResult Between;
			if (World->OverlapBlockingTestByChannel(Stand, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, Half), Params)
				|| World->LineTraceSingleByChannel(Between, Eyes, Thing + (Eyes - Thing).GetSafeNormal() * 25.0, ECC_Visibility, Params))
			{
				continue;
			}
			const double Cost = FMath::Abs(Far - Away) + 0.15 * FVector::Dist2D(Stand, Home);   // rather from inside the flat than from its edge
			if (Cost < BestCost)
			{
				BestCost = Cost;
				Best = Stand;
			}
		}
	}
	if (BestCost == TNumericLimits<double>::Max())
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD m13] auto: nowhere to stand by %s at %s"), *At->GetName(), *Thing.ToCompactString());
		return false;
	}
	AutoMoveTo(Who, Best, Thing);
	return true;
}

// From the roof out over the edge the rope hangs over: the flat's torn side, in line with the roof anchor.
bool ATDMissionCourt::AutoOverEdge(ATDCharacter* Who) const
{
	if (!Flat.IsValid || Line == nullptr)
	{
		return false;
	}
	const FVector Drop = (Line->FlatEnd - Flat.GetCenter()).GetSafeNormal2D(KINDA_SMALL_NUMBER, -FVector::YAxisVector);      // the line starts at the torn side
	const FVector Side = FMath::Abs(Drop.X) > FMath::Abs(Drop.Y) ? FVector(FMath::Sign(Drop.X), 0.0, 0.0) : FVector(0.0, FMath::Sign(Drop.Y), 0.0);
	const FVector From = RoofAnchor != nullptr ? RoofAnchor->GetActorLocation() : SafeRoofPlace;
	FVector Torn = Flat.GetCenter() + Side * (Flat.GetExtent() | Side.GetAbs());
	if (FloorEdgeY.Num() > 0 && FMath::Abs(Side.Y) > 0.5)
	{
		Torn.Y = FloorEdgeY.Last();      // the roof is torn further out than the flat below it
	}
	FVector Over = From + Side * ((Torn - From) | Side) + Side * 120.0;      // nearer in he lands on the torn floor under the roof and stays there
	Over.Z = RoofEdgeZ() + 88.0;
	AutoMoveTo(Who, Over, Over + Side * 300.0 - FVector(0.0, 0.0, 60.0));
	if (Who->Rope != nullptr)
	{
		// The roof is torn only a hand further out than the floors, so the rope hangs him against their edges. A player keeps pushing off with his
		// movement keys; this is the same push. Case 7 takes it away.
		Who->Rope->SetExternalForce(Side * 150.0);
	}
	return true;
}

void ATDMissionCourt::AutoUse(ATDCharacter* Who, AActor* Target, const TCHAR* What)
{
	const bool bSeen = Target != nullptr && Who->Interaction != nullptr && Who->Interaction->GetFocus() == Target;
	const FString Why = bSeen || Who->Interaction == nullptr ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
	const bool bOk = Target != nullptr && Who->Interaction != nullptr && Who->Interaction->StartInteractOn(Target, true);
	UE_LOG(LogTemp, Display, TEXT("[TD m13] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
}

// Holds the script at its stage until something is done: how long a thing is held is set in the level, not here.
bool ATDMissionCourt::AutoNotYet(bool bDone, float MostSeconds, const TCHAR* What)
{
	if (bDone)
	{
		return false;
	}
	if (AutoStageClock < MostSeconds)
	{
		AutoWait = 0.2f;
		return true;
	}
	UE_LOG(LogTemp, Warning, TEXT("[TD m13] auto: %s: not done after %.0f s"), What, AutoStageClock);
	return false;
}

void ATDMissionCourt::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoStageClock += DeltaSeconds;
	if (AutoWait > 0.f || Who->Interaction == nullptr)
	{
		return;
	}

	const auto FindAnchor = [this](bool bGood, int32 Skip) -> ATDAnchorSpot*
	{
		for (ATDAnchorSpot* S : Anchors)
		{
			if (IsValid(S) && S->bGood == bGood && Skip-- == 0) { return S; }
		}
		return nullptr;
	};
	const auto Used = [](const ATDMissionSpot* Spot) { return Spot == nullptr || Spot->WasUsed(); };
	const auto AnchorIs = [&FindAnchor](bool bGood, int32 Skip, ETDAnchorSpotState State)
	{
		const ATDAnchorSpot* S = FindAnchor(bGood, Skip);
		return S == nullptr || S->GetState() == State;
	};

	if (AutoLogged != AutoStage)
	{
		AutoLogged = AutoStage;
		UE_LOG(LogTemp, Display, TEXT("[TD m13] auto stage %d: step %s, %.2f m below the roof edge, on rope %d, z %.0f"), AutoStage,
			UTF8_TO_TCHAR(TD::Mission::Court13::StepName(LastStep)), (RoofEdgeZ() - Who->GetActorLocation().Z) / 100.0,
			Who->Rope != nullptr && Who->Rope->IsClippedIn() ? 1 : 0, Who->GetActorLocation().Z);
	}

	switch (AutoStage)
	{
	case 0:   // Roof: Moss & Ruiz radio, head lamp on white, clip in
		if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); }
		AutoShot(TEXT("roof"));
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("clip"), 0.f); }
		AutoNext(0.8f);
		break;
	case 1:   // Step over the back parapet and descend past floor 5
	{
		if (AutoOverEdge(Who) && Who->Rope != nullptr)
		{
			Who->Rope->SlackenFromHere(10.f);   // a player pays the rope out as he walks to the edge; this one is put there
		}
		UE_LOG(LogTemp, Display, TEXT("[TD m13] auto: over the edge: now at %s, rope clipped %d, harness %d"), *Who->GetActorLocation().ToCompactString(),
			Who->Rope != nullptr && Who->Rope->IsClippedIn() ? 1 : 0, Harness.IsValid() ? 1 : 0);
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 2.6f); }
		AutoNext(3.2f);
		break;
	}
	case 2:   // Search at Floor 5: call out (Moss Listen + Hollis), look at TD_Dummy on Floor 4
		if (Who->CallOut != nullptr) { Who->CallOut->CallOut(true); }
		if (DummyActor != nullptr) { AutoFace(Who, DummyActor->GetComponentsBoundingBox(true).GetCenter()); }
		AutoNext(2.4f);
		break;
	case 3:
		AutoShot(TEXT("search_listening_and_dummy"));
		AutoNext(4.2f);
		break;
	case 4:   // Descend to Floor 3 / above 2A and call out -> Ana's 3 knocks answer!
		if (Harness.IsValid()) { Harness->ScriptRope(TEXT("down"), 2.4f); }
		AutoNext(2.7f);
		break;
	case 5:
		if (Who->CallOut != nullptr) { Who->CallOut->CallOut(true); }
		AutoNext(3.2f);
		break;
	case 6:
		AutoShot(TEXT("search_knocks_heard"));
		AutoNext(3.4f);
		break;
	case 7:   // Step into Ana's flat (2A) and unclip
		if (Who->Rope != nullptr)
		{
			Who->Rope->SetExternalForce(FVector::ZeroVector);
			if (Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
		}
		Who->TeleportTo(SafeFlatPlace, FRotator::ZeroRotator, false, true);     // the block leans: its floor is not level with the edge
		if (FuseBoard != nullptr) { AutoFace(Who, FuseBoard->GetActorLocation()); }
		AutoNext(1.2f);
		break;
	case 8:   // Gas. The fuse board has to refuse while the meter beside it shows 10 % or more; the front room follows the kitchen at a tenth, so that
	          // takes a kitchen over 100 %. The kitchen gets that for this one press and its own level back: a spark at 100 % would flash. Then the wire pops
		if (FuseBoard != nullptr)
		{
			AutoStandBy(Who, FuseBoard);
			const float Was = Kitchen != nullptr ? Kitchen->GetLel() : 0.f;
			if (Kitchen != nullptr) { Kitchen->SetLel(130.f); }
			const bool bBegan = Who->Interaction->StartInteractOn(FuseBoard, true);
			if (bBegan) { Who->Interaction->StopHold(true); }
			if (Kitchen != nullptr) { Kitchen->SetLel(Was); }
			UE_LOG(LogTemp, Display, TEXT("[TD m13] check: the fuse board refuses with the kitchen at 130 %% LEL: %s"), bBegan ? TEXT("FAILED") : TEXT("ok"));
		}
		if (Wire != nullptr) { Wire->TriggerPop(); }
		AutoNext(0.8f);
		break;
	case 9:
		AutoShot(TEXT("gas_fuse_refused_and_live_wire"));
		AutoNext(0.6f);
		break;
	case 10:  // Shut the gas cock
		if (GasCock != nullptr)
		{
			AutoStandBy(Who, GasCock);
			AutoUse(Who, GasCock, TEXT("shut gas cock"));
		}
		AutoNext(1.4f);
		break;
	case 11:  // Power off as soon as the meter by the board allows it. Then wait until it is under 10 % where Ana lies as well: that turns the step to Ana.
	          // Before that she only says "The gas first"
		if (AutoNotYet(Used(GasCock), 5.f, TEXT("gas cock"))) { break; }
		if (!Used(FuseBoard) && AutoStageClock < 20.f)
		{
			AutoStandBy(Who, FuseBoard);
			AutoUse(Who, FuseBoard, TEXT("switch off fuse board"));
			AutoWait = 2.5f;
			break;
		}
		if (AutoNotYet(LastStep >= EStep::Ana, 40.f, TEXT("gas under 10 % where Ana lies"))) { break; }
		AutoNext(0.4f);
		break;
	case 12:  // Ana step: talk to Ana through M13_Free
		if (Ana != nullptr)
		{
			AutoStandBy(Who, Ana);
			AutoUse(Who, Ana, TEXT("talk to Ana"));
		}
		AutoNext(0.9f);
		break;
	case 13:
		AutoShot(TEXT("ana_talk"));
		AutoNext(0.4f);
		break;
	case 14:
		if (Who->Talk != nullptr && Who->Talk->IsTalking())
		{
			Who->Talk->Pick(0);
			AutoWait = 0.7f;
			break;
		}
		if (AutoNotYet(LastStep >= EStep::Crib, 3.f, TEXT("the talk's outcome M13_Free"))) { break; }
		AutoNext(0.4f);
		break;
	case 15:  // Crib: set the wooden block under the wardrobe
		if (Block != nullptr)
		{
			AutoStandBy(Who, Block);
			AutoUse(Who, Block, TEXT("set wooden block"));
		}
		AutoNext(0.5f);
		break;
	case 16:
		if (AutoNotYet(Used(Block) && LastStep >= EStep::Lift, 6.f, TEXT("wooden block"))) { break; }
		AutoShot(TEXT("crib_block_set"));
		AutoNext(0.3f);
		break;
	case 17:  // Lift: start lifting wardrobe, then let go early after 1.3 s to verify block catch + bang + toast!
		if (Wardrobe != nullptr)
		{
			AutoStandBy(Who, Wardrobe);
			AutoUse(Who, Wardrobe, TEXT("lift wardrobe (early release test)"));
		}
		AutoNext(1.3f);
		break;
	case 18:
		Who->Interaction->StopHold(true);
		AutoNext(0.6f);
		break;
	case 19:  // Now hold Wardrobe to completion (4 s) -> Creep(0.8)
		if (Wardrobe != nullptr)
		{
			AutoUse(Who, Wardrobe, TEXT("lift wardrobe full"));
		}
		AutoNext(1.0f);
		break;
	case 20:
		if (AutoNotYet(Used(Wardrobe), 8.f, TEXT("wardrobe"))) { break; }
		AutoShot(TEXT("lift_wardrobe_up_and_creep"));
		if (PullClear != nullptr)
		{
			AutoStandBy(Who, PullClear);
			AutoUse(Who, PullClear, TEXT("pull Ana clear"));
		}
		AutoNext(0.5f);
		break;
	case 21:  // Line: pull in the throw line
		if (AutoNotYet(Used(PullClear) && LastStep >= EStep::Line, 8.f, TEXT("Ana pulled clear"))) { break; }
		if (ThrowLine != nullptr)
		{
			AutoStandBy(Who, ThrowLine);
			AutoUse(Who, ThrowLine, TEXT("pull in throw line"));
		}
		AutoNext(0.5f);
		break;
	case 22:  // Check a bad anchor, then check & sling both good anchors
		if (AutoNotYet(Used(ThrowLine), 6.f, TEXT("throw line"))) { break; }
		if (ATDAnchorSpot* Bad = FindAnchor(false, 0))
		{
			AutoStandBy(Who, Bad);
			AutoUse(Who, Bad, TEXT("check bad flat anchor"));
		}
		AutoNext(0.5f);
		break;
	case 23:
		if (AutoNotYet(AnchorIs(false, 0, ETDAnchorSpotState::Bad), 5.f, TEXT("verdict on the bad anchor"))) { break; }
		if (ATDAnchorSpot* Good0 = FindAnchor(true, 0))
		{
			AutoStandBy(Who, Good0);
			AutoUse(Who, Good0, TEXT("check good anchor 1"));
		}
		AutoNext(0.5f);
		break;
	case 24:
		if (AutoNotYet(AnchorIs(true, 0, ETDAnchorSpotState::Good), 5.f, TEXT("verdict on good anchor 1"))) { break; }
		if (ATDAnchorSpot* Good0 = FindAnchor(true, 0))
		{
			AutoUse(Who, Good0, TEXT("sling good anchor 1"));
		}
		AutoNext(0.5f);
		break;
	case 25:
		if (AutoNotYet(AnchorIs(true, 0, ETDAnchorSpotState::Slung), 8.f, TEXT("sling on good anchor 1"))) { break; }
		if (ATDAnchorSpot* Good1 = FindAnchor(true, 1))
		{
			AutoStandBy(Who, Good1);
			AutoUse(Who, Good1, TEXT("check good anchor 2"));
		}
		AutoNext(0.5f);
		break;
	case 26:
		if (AutoNotYet(AnchorIs(true, 1, ETDAnchorSpotState::Good), 5.f, TEXT("verdict on good anchor 2"))) { break; }
		if (ATDAnchorSpot* Good1 = FindAnchor(true, 1))
		{
			AutoUse(Who, Good1, TEXT("sling good anchor 2"));
		}
		AutoNext(0.5f);
		break;
	case 27:  // Stretcher is Coming up the face
		if (AutoNotYet(AnchorIs(true, 1, ETDAnchorSpotState::Slung), 8.f, TEXT("sling on good anchor 2"))) { break; }
		if (Line != nullptr) { AutoFace(Who, Line->FlatEnd - FVector(0.0, 150.0, 120.0)); }
		AutoShot(TEXT("line_stretcher_coming"));
		AutoNext(1.0f);
		break;
	case 28:  // Wait for stretcher Waiting (Step::StrapIn)
		if (AutoNotYet(LastStep >= EStep::StrapIn, 40.f, TEXT("the stretcher's way up"))) { break; }      // the line's length at 1.3 m/s: 19 s in L_M1_TheCourt
		if (StrapIn != nullptr)
		{
			AutoStandBy(Who, StrapIn);
			AutoUse(Who, StrapIn, TEXT("strap Ana in"));
		}
		AutoNext(0.6f);
		break;
	case 29:
		if (AutoNotYet(Used(StrapIn), 8.f, TEXT("Ana strapped in"))) { break; }
		AutoNext(1.3f);                                                        // the blink
		break;
	case 30:
		AutoShot(TEXT("strap_in_loaded"));
		AutoNext(0.4f);
		break;
	case 31:  // Lower: full speed as far as the first corner to verify the knock (over 0.35 m/s) and M13_Ana_Slower, then steady to the rim
		if (Line != nullptr)
		{
			AutoFace(Who, Line->RimEnd);
			Line->ScriptLower(1.0f, 14.f);
		}
		AutoNext(1.0f);
		break;
	case 32:
		if (Line != nullptr && AutoNotYet(Line->Rubs.Num() == 0 || Line->GetProgress01() > Line->Rubs[0] + 0.01f, 14.f, TEXT("the first corner"))) { break; }
		AutoShot(TEXT("lowering_stretcher"));
		if (Line != nullptr)
		{
			Line->ScriptLower(0.46f, 40.f);   // ~0.32 m/s (< 0.35 m/s): glides smoothly past remaining corners to the rim
		}
		AutoNext(1.0f);
		break;
	case 33:
		if (LastStep != EStep::Out && AutoStageClock < 100.f)
		{
			if (Line != nullptr && Line->GetProgress01() > (Line->Rubs.Num() > 0 ? Line->Rubs.Last() : 0.f) + 0.03f)
			{
				Line->ScriptLower(1.0f, 2.f);                                  // past the last corner nothing can knock any more
			}
			AutoWait = 0.5f;
			break;
		}
		AutoShot(TEXT("out_landed_and_creep"));
		if (RideOut != nullptr)
		{
			AutoStandBy(Who, RideOut);
			AutoUse(Who, RideOut, TEXT("clip to the line and get out"));
		}
		AutoNext(1.8f);
		break;
	case 34:
		AutoShot(TEXT("done_fade_out"));
		UE_LOG(LogTemp, Display, TEXT("[TD m13] auto: finished at step '%s', %d shots"),
			UTF8_TO_TCHAR(TD::Mission::Court13::StepName(LastStep)), AutoShots);
		bAuto = false;
		if (APlayerController* PC = bQuits ? Cast<APlayerController>(Who->GetController()) : nullptr) { PC->ConsoleCommand(TEXT("quit")); }
		break;
	default:
		bAuto = false;
		break;
	}
}

#undef LOCTEXT_NAMESPACE
