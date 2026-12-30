// THE DROP - mission 3.4 in its level. See TDMissionCathedral.h.
#include "Mission/TDMissionCathedral.h"

#include "Body/TDColdComponent.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDHeadMotionComponent.h"
#include "Components/DecalComponent.h"
#include "Components/LightComponent.h"
#include "Engine/Light.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Interaction/TDInteractionComponent.h"
#include "Mission/TDCallOutComponent.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Rope/TDRiggingComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "TDCharacter.h"

namespace
{
	namespace A34 = TD::Mission::Cathedral;

	FAutoConsoleCommandWithWorldAndArgs CommandM34(TEXT("TD_M34"), TEXT("Mission 3.4: TD_M34 step | goto <step> | auto [quit] [rams]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionCathedral> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m34] no mission 3.4 in this level"));
		}));

	constexpr double AirC34 = 10.8;
	constexpr double FarWall34 = 295.0, Column34 = 120.0;           // m, as a shout goes
	constexpr float LitEV34 = -1.2f;                                // his eyes have had weeks of this
	constexpr float Shows34 = 13.f;                                 // s that the drone's battery gives them
	const float Flies34[] = {26.f, 22.f, 30.f};                     // s there and back: up, across, down
	const FVector Start34(-4.2, -0.4, 0.0);
	const FVector DroneHome34(1.6, -0.9, 0.9);
}

ATDMissionCathedral::ATDMissionCathedral()
{
	Number = TEXT("3.4");
	Short = TEXT("m34");
	Id = TEXT("M34");
	Sounds = TEXT("Cathedral");
}

void ATDMissionCathedral::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

void ATDMissionCathedral::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UTDCallOutComponent* Call = BoundCall.Get()) { Call->OnCalled.RemoveAll(this); }
	Super::EndPlay(Reason);
}

void ATDMissionCathedral::BeginPlay()
{
	Super::BeginPlay();
	TArray<ATDMissionSpot*> Mine = {TieSpot.Get(), AnchorSpot.Get(), PillarSpot.Get()};
	for (const TArray<TObjectPtr<ATDMissionSpot>>* Some : {&SendSpots, &KnockSpots, &LampSpots}) { for (ATDMissionSpot* S : *Some) { Mine.Add(S); } }
	OwnSpots(Mine);
	Shown(Drone, false);
	Shown(WindowStar, false);
	Shown(PillarBolt, false);
	Shown(TiedCoils, false);
	for (AActor* A : CampThings) { Shown(A, false); }
	for (ALight* L : CampLamps) { if (L != nullptr) { L->GetLightComponent()->SetVisibility(false); } }
	for (ALight* L : Lot) { if (L != nullptr) { L->GetLightComponent()->SetVisibility(false); } }
	if (DroneLamp != nullptr) { DroneLamp->GetLightComponent()->SetVisibility(false); }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.4: Priya %s, Lena %s, drone %s with %s, %d ways to send it, %d bolts, pillar %s, %d lamps, %d for the room"), *GetNameSafe(Priya), *GetNameSafe(Lena), *GetNameSafe(Drone), *GetNameSafe(DroneLamp),
		SendSpots.Num(), OldBolts.Num(), *GetNameSafe(PillarBolt), CampLamps.Num(), Lot.Num());
}

void ATDMissionCathedral::Bound(ATDCharacter* Who)
{
	Logic = A34::Mission();
	if (UTDCallOutComponent* Call = BoundCall.Get()) { Call->OnCalled.RemoveAll(this); }
	BoundCall = Who->CallOut.Get();
	if (Who->CallOut != nullptr)
	{
		Who->CallOut->OnCalled.AddUObject(this, &ATDMissionCathedral::HandleCalled);
		Who->CallOut->SetCallEnabled(true);
	}
	LeavesPrints(Who, FloorZ);
	if (Who->HeadLamp != nullptr)
	{
		Who->HeadLamp->SetMode(TD::Gear::LampMode::White);
		Who->HeadLamp->SetDarkestExposure(LitEV34);
	}
	if (Who->Cold != nullptr) { Who->Cold->AirC = static_cast<float>(AirC34); Who->Cold->WindKmh = 0.f; }
	if (Who->Rope != nullptr)
	{
		Who->Rope->RopeLengthCm = static_cast<float>(100.0 * (FirstRopeM + SecondRopeM));
		Who->Rope->AddEdgeProtector(Here(FVector(0.0, 0.7, 0.0)), 90.f);          // a folded bag over the sill
	}
}

// ------------------------------------------------------------------ the shout
void ATDMissionCathedral::HandleCalled(FVector /*At*/)
{
	if (LastStep != EStep::Window) { return; }
	++Shouts;
	bMissed = false;
	Count.Shout();
	const double C = TD::Mission::SoundSpeed(AirC34);
	Back = {FVector2D(2.0 * Column34 / C, 0.10), FVector2D(2.0 * FarWall34 / C, 0.55), FVector2D(2.0 * 2.0 * FarWall34 / C, 0.06)};      // a column, the far wall, and once more to and fro
}

void ATDMissionCathedral::TickEcho(float DeltaSeconds, ATDCharacter* Who)
{
	for (int32 I = Back.Num() - 1; I >= 0; --I)
	{
		Back[I].X -= DeltaSeconds;
		if (Back[I].X > 0.0) { continue; }
		Sound(TEXT("Echo"), Here(FVector(24.0, 3.0, 0.0)), static_cast<float>(Back[I].Y), Back[I].Y > 0.3 ? 0.97f : 0.92f);
		Back.RemoveAt(I);
	}
	if (LastStep != EStep::Window || !Count.IsRunning()) { return; }
	Count.Tick(DeltaSeconds);
	const APlayerController* PC = Cast<APlayerController>(Who->GetController());
	const double True = 2.0 * FarWall34 / TD::Mission::SoundSpeed(AirC34);
	const bool bPressed = PC != nullptr && Count.GetClock() > 0.25 && (PC->WasInputKeyJustPressed(EKeys::H) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left));
	const bool bAutoPressed = bAuto && Count.GetClock() > (Shouts == 1 ? 0.72 : True + 0.18);
	if (bPressed || bAutoPressed)
	{
		const double S = Count.Stop();
		const TD::Mission::Ear E = TD::Mission::Heard(S, True);
		bCounted = E != TD::Mission::Ear::Wrong;
		bMissed = !bCounted;
		if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(FString::Printf(TEXT("%.2f seconds: %.0f metres there and back, %.0f away"), S, 2.0 * TD::Mission::Metres(S, AirC34), TD::Mission::Metres(S, AirC34))), 4.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.4: he counts %.2f s, it was %.2f: %s"), S, True, bCounted ? TEXT("good") : TEXT("that was something else"));
	}
	else if (Count.GetClock() > 5.0) { (void)Count.Stop(); bMissed = true; }
}

// ------------------------------------------------------------------ the drone
void ATDMissionCathedral::Send(int32 InWay)
{
	Sent = InWay;
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.4: Moss is to send it %s"), InWay == 0 ? TEXT("up") : InWay == 1 ? TEXT("across") : TEXT("down"));
}

void ATDMissionCathedral::TickDrone(float DeltaSeconds)
{
	if (Drone == nullptr || DroneLamp == nullptr) { return; }
	const double T = GetWorld()->GetTimeSeconds();
	const FVector Hover(0.10 * FMath::Sin(1.1 * T), 0.12 * FMath::Sin(0.8 * T + 1.0), 0.07 * FMath::Sin(1.7 * T));
	FVector At = DroneHome34, Looks = FVector(1.0, 0.2, -0.1);
	if (LotFor >= 0.f)
	{
		LotFor += DeltaSeconds;
		const float Rises = FMath::Clamp(LotFor / 1.6f, 0.f, 1.f), Dies = FMath::Clamp((Shows34 - LotFor) / 1.4f, 0.f, 1.f);
		const float Flicker = LotFor > Shows34 - 3.f ? 0.82f + 0.18f * FMath::Sin(41.f * LotFor) * FMath::Sin(17.f * LotFor) : 1.f;
		for (int32 I = 0; I < Lot.Num(); ++I)
		{
			if (Lot[I] == nullptr) { continue; }
			Lot[I]->GetLightComponent()->SetVisibility(LotFor < Shows34);
			Lot[I]->GetLightComponent()->SetIntensity((LotCandela.IsValidIndex(I) ? LotCandela[I] : 1.0e5f) * Rises * Dies * Flicker);
		}
		if (LotFor >= Shows34) { bShown = true; }
		At = Middle;
	}
	else if (Way >= 0)
	{
		WayFor += DeltaSeconds;
		const double Whole = Flies34[Way], There = 0.55 * Whole, K = WayFor < There ? FMath::SmoothStep(0.0, There, static_cast<double>(WayFor)) : 1.0 - FMath::SmoothStep(There + 0.10 * Whole, Whole, static_cast<double>(WayFor));
		const FVector Goal = Way == 0 ? FVector(6.0, 0.0, 92.0) : Way == 1 ? Column + (DroneHome34 - Column).GetSafeNormal() * 14.0 : FVector(7.0, 2.0, FloorZ + 11.0);
		At = FMath::Lerp(DroneHome34, Goal, K);
		Looks = Way == 0 ? FVector(0.08, 0.0, 1.0) : Way == 1 ? Column - At : FMath::Lerp(FVector(0.05, 0.0, -1.0), FVector(-1.0, 0.25, 0.55), FMath::SmoothStep(0.52 * Whole, 0.66 * Whole, static_cast<double>(WayFor)));
		if (WayFor >= Whole)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.4: it is back"));
			Way = -1;
		}
	}
	const bool bThere = LastStep == EStep::Light || Way >= 0 || LotFor >= 0.f;
	if (Drone->IsHidden() == bThere) { Shown(Drone, bThere); }
	DroneLamp->GetLightComponent()->SetVisibility(bThere && LotFor < 0.f);
	Drone->SetActorLocationAndRotation(Here(At + Hover), FRotator(4.0 * FMath::Sin(0.9 * T), GetActorRotation().Yaw + 8.0 * FMath::Sin(0.4 * T), 3.0 * FMath::Sin(1.3 * T)));
	if (bThere)
	{
		// so fast that one sees them stand still, or creep backwards
		TArray<AActor*> Rotors;
		Drone->GetAttachedActors(Rotors);
		for (int32 I = 0; I < Rotors.Num(); ++I) { Rotors[I]->AddActorLocalRotation(FRotator(0.0, (I % 2 == 0 ? 1.0 : -1.0) * (7900.0 + 170.0 * I) * DeltaSeconds, 0.0)); }
	}
	DroneLamp->SetActorLocationAndRotation(Here(At + Hover + Looks.GetSafeNormal() * 0.4), GetActorTransform().TransformVectorNoScale(Looks.GetSafeNormal()).Rotation());
	Loop(TEXT("Hum"), Here(At), bThere ? 0.7f : 0.f);
}

// ------------------------------------------------------------------ what he uses
void ATDMissionCathedral::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	const FVector Where = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.4 used: %s"), *Spot->SpotId.ToString());
	if (const int32 I = SendSpots.IndexOfByKey(Spot); I != INDEX_NONE) { Send(I); UsedUp(Spot); }
	else if (Spot == TieSpot) { bTied = true; UsedUp(Spot); Shown(Coils, false); Shown(TiedCoils, true); Sound(TEXT("Knot"), Where, 0.8f); }
	else if (const int32 K = KnockSpots.IndexOfByKey(Spot); K != INDEX_NONE)
	{
		Knocked |= 1 << K;
		UsedUp(Spot);
		Sound(K == 0 ? TEXT("Shaft/KnockRattles") : TEXT("Shaft/KnockRings"), Where, 0.9f);
		if (K == 0 && OldBolts.IsValidIndex(0) && OldBolts[0] != nullptr) { OldBolts[0]->AddActorLocalRotation(FRotator(0.0, 0.0, 34.0)); }
	}
	else if (Spot == AnchorSpot)
	{
		bAnchor = true;
		UsedUp(Spot);
		if (OldBolts.IsValidIndex(1) && OldBolts[1] != nullptr) { OldBolts[1]->Tags.AddUnique(TEXT("TD_Anchor")); }
		Sound(TEXT("Clip"), Where, 0.8f);
	}
	else if (Spot == PillarSpot)
	{
		bPillar = true;
		UsedUp(Spot);
		Shown(PillarBolt, true);
		if (PillarBolt != nullptr) { PillarBolt->Tags.AddUnique(TEXT("TD_Anchor")); PillarBolt->Tags.AddUnique(TEXT("rebelay")); }
		Sound(TEXT("Shaft/BoltIn"), Where, 0.8f);
	}
	else if (const int32 L = LampSpots.IndexOfByKey(Spot); L != INDEX_NONE)
	{
		++Lamps;
		UsedUp(Spot);
		if (CampLamps.IsValidIndex(L) && CampLamps[L] != nullptr) { CampLamps[L]->GetLightComponent()->SetVisibility(true); }
		Sound(TEXT("LampOn"), Where, 0.8f);
	}
}

void ATDMissionCathedral::OpenSpots(const ATDCharacter* Who)
{
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	for (ATDMissionSpot* S : SendSpots) { Open(S, LastStep == EStep::Light && Way < 0 && !IsSpoken(Who)); }
	Open(TieSpot, LastStep == EStep::Ropes);
	for (ATDMissionSpot* S : KnockSpots) { Open(S, LastStep == EStep::Ropes && bTied); }
	Open(AnchorSpot, LastStep == EStep::Ropes && bTied && (Knocked & 2) != 0);
	Open(PillarSpot, LastStep == EStep::Sill && bRope && Him.Z < -12.2 && Him.Z > -16.0);
	for (ATDMissionSpot* S : LampSpots) { Open(S, LastStep == EStep::Camp4 && bOthers && OthersFor < 0.f); }
}

// ------------------------------------------------------------------ the rope
void ATDMissionCathedral::TickRope(float DeltaSeconds, ATDCharacter* Who)
{
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	if (bRope && !bWasOnRope) { Who->Rope->SetJoints({100.0 * FirstRopeM}); }
	if (!bRope && bWasOnRope && Him.Z < FloorZ + 2.0) { bFree = true; }
	bWasOnRope = bRope;
	if (!bRope) { Turns = 0.f; return; }
	if (!bRebelay && bPillar && PillarBolt != nullptr && Who->Rope->GetPitchesAbove() > 0)
	{
		bRebelay = true;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.4: the rope runs over the pillar, the knot is %.1f m of rope below him"), Who->Rope->GetJointBelowCm() * 0.01);
	}
	if (!bPast && Who->Rope->GetSolver().GetJointsPassed() > 0)
	{
		bPast = true;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.4: past the knot at %.1f m"), -Him.Z);
	}
	// from here on there is nothing that could hold him still: the rope's lay turns him, one way and then the other
	const bool bHangs = Him.Z < -18.0 && Him.Z > FloorZ + 3.0 && !Who->GetCharacterMovement()->IsMovingOnGround();
	const double T = GetWorld()->GetTimeSeconds();
	const float Wants = bHangs ? static_cast<float>(6.5 * FMath::Sin(0.11 * T) + 2.5 * FMath::Sin(0.043 * T + 1.0)) : 0.f;
	Turns = FMath::FInterpTo(Turns, Wants, DeltaSeconds, 0.6f);
	if (AController* Mine = Who->GetController(); Mine != nullptr && FMath::Abs(Turns) > 0.05f)
	{
		FRotator R = Mine->GetControlRotation();
		R.Yaw += Turns * DeltaSeconds;
		Mine->SetControlRotation(R);
	}
	// one drop of water, from a ceiling that nobody has seen
	if (!bDrop && Him.Z < -57.0) { bDrop = true; DropFor = 0.f; Sound(TEXT("DropPasses"), Who->GetPawnViewLocation() + FVector(40.0, 30.0, 0.0), 0.7f); }
	if (DropFor >= 0.f)
	{
		DropFor += DeltaSeconds;
		if (DropFor > 1.6f) { DropFor = -1.f; Sound(TEXT("DropLands"), Here(FVector(1.4, 1.0, FMath::Max(FloorZ, Him.Z - 40.0))), 0.6f); }
	}
}

// ------------------------------------------------------------------ Camp 4
void ATDMissionCathedral::TickCamp(float DeltaSeconds, ATDCharacter* Who)
{
	if (OthersFor < 0.f) { return; }
	OthersFor += DeltaSeconds;
	if (OthersFor > 2.6f && !bOthers)
	{
		// an hour later: they have come down behind him, and so have the barrels
		bOthers = true;
		Stands(Priya, CampAt + FVector(-1.8, -1.6, 0.0), 40.0);
		Stands(Lena, CampAt + FVector(1.2, -2.2, 0.0), 95.0);
		for (AActor* A : CampThings) { Shown(A, true); }
		const FVector Foot(0.2, 1.1, FloorZ);
		Walked(Foot, CampAt + FVector(-1.8, -1.6, 0.0));
		Walked(Foot + FVector(0.5, -0.4, 0.0), CampAt + FVector(1.2, -2.2, 0.0));
		Walked(CampAt + FVector(-1.8, -1.6, 0.0), CampAt + FVector(0.6, 1.9, 0.0));
		Goes(Who, CampAt + FVector(-3.4, 0.2, 0.0), CampAt + FVector(0.0, 0.0, 1.2));
		Fade(1.f, 0.f, 1.8f, false);
	}
	if (OthersFor > 4.6f) { OthersFor = -1.f; }
}

// ------------------------------------------------------------------ every frame
void ATDMissionCathedral::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	TickEcho(DeltaSeconds, Who);
	TickDrone(DeltaSeconds);
	TickRope(DeltaSeconds, Who);
	TickCamp(DeltaSeconds, Who);
	OpenSpots(Who);
	Loop(TEXT("Void"), Who->GetPawnViewLocation(), Him.X > -1.4 || Him.Z < -1.0 ? 0.55f : 0.18f);
	if (WindowStar != nullptr)
	{
		// a lamp of 5 cm would be less than a pixel from 60 m: it grows with the distance, as a light does in an eye
		Shown(WindowStar, Him.Z < -14.0);
		WindowStar->SetActorScale3D(FVector(0.05 + 0.0021 * FMath::Max(-Him.Z - 14.0, 0.0)));
		if (Him.Z < -14.0 && (StarIn -= DeltaSeconds) <= 0.f)
		{
			StarIn = 0.7f;
			// she leans out as far as she has to, to see him
			FCollisionQueryParams Free(SCENE_QUERY_STAT(TDWindowStar), false, Who);
			for (double X = 0.2; X < 2.6; X += 0.2)
			{
				const FVector At = Here(FVector(X, 0.2, 1.4));
				FHitResult Hit;
				if (!GetWorld()->LineTraceSingleByChannel(Hit, Who->GetPawnViewLocation(), At, ECC_Visibility, Free)) { WindowStar->SetActorLocation(At); break; }
			}
		}
	}
	const bool bDrills = PillarSpot != nullptr && Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract() && Who->Interaction->GetFocus() == PillarSpot;
	if (PillarSpot != nullptr) { Loop(TEXT("Shaft/Drill"), PillarSpot->GetActorLocation(), bDrills ? 0.8f : 0.f); }
	DrillFor = bDrills ? DrillFor + DeltaSeconds : 0.f;
	if (bDrills && Who->Hands != nullptr && PillarBolt != nullptr) { Who->Hands->Drills(PillarBolt->GetActorLocation(), PillarBolt->GetActorForwardVector(), FMath::Min(1.3f * DrillFor, 7.f)); }

	const auto Looks = [Who, DeltaSeconds](const AActor* At, float& For, double Within)
	{
		if (At == nullptr) { return false; }
		const FVector To = At->GetActorLocation() - Who->GetPawnViewLocation();
		For = To.Size() < Within && FVector::DotProduct(To.GetSafeNormal(), Who->GetControlRotation().Vector()) > 0.93 ? For + DeltaSeconds : 0.f;
		return For > 0.6f;
	};
	bCandle |= Looks(Candle, CandleFor, 260.0);
	bTag |= Looks(TagPlate, TagFor, 220.0);
	if (!bFeet && LastStep >= EStep::Floor && Him.Z < FloorZ + 0.35 && Who->GetCharacterMovement()->IsMovingOnGround())
	{
		bFeet = true;
		Underfoot(Who, 6);
		const double Yaw = Who->GetActorRotation().Yaw;
		const FVector Aside = GetActorTransform().InverseTransformVectorNoScale(FRotator(0.0, Yaw + 90.0, 0.0).Vector());
		Print(Him + Aside * -0.14, Yaw, true);
		Print(Him + Aside * 0.14, Yaw, false);
	}

	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	A34::Input In;
	In.bCandle = bCandle;
	In.bTag = bTag;
	In.bOut = Him.X > -0.95 && FMath::Abs(Him.Y) < 1.6;
	In.Shouts = Shouts;
	In.bCounted = bCounted;
	In.bMissed = bMissed;
	In.Sent = Sent;
	In.bDroneBack = Way < 0;
	In.bTied = bTied;
	In.Knocked = Knocked;
	In.bAnchor = bAnchor;
	In.bOnRope = bRope;
	In.bRebelay = bRebelay;
	In.Depth = FMath::Max(0.0, -Him.Z);
	In.bNearKnot = bRope && Who->Rope->GetJointBelowCm() < 95.0;
	In.bJammed = bRope && Who->Rope->IsAtJoint() && !Who->Rope->IsOnAscenders();
	In.bDescenderOff = Who->Rigging != nullptr && Who->Rigging->GetStep() == ETDRigStep::DescenderUnder;
	In.bPast = bPast;
	In.bFeet = bFeet;
	In.bFree = bFree;
	In.Lamps = Lamps;
	In.bShown = bShown;
	In.bBusy = IsBusy(Who);
	In.bSpoken = IsSpoken(Who);
	for (const A34::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.4 step: %s; %s"), UTF8_TO_TCHAR(A34::StepName(LastStep)), *Tells());
	}
}

void ATDMissionCathedral::Act(const A34::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A34::CueKind::Say:
	case A34::CueKind::Hers: Says(Who, Text, false); break;
	case A34::CueKind::Radio: Says(Who, Text, true); break;
	case A34::CueKind::Prompt: Prompts(Who, Text, UTF8_TO_TCHAR(Cue.PadText.c_str())); break;
	case A34::CueKind::DroneUp:
	case A34::CueKind::DroneAcross:
	case A34::CueKind::DroneDown: Way = static_cast<int32>(Cue.Kind) - static_cast<int32>(A34::CueKind::DroneUp); WayFor = 0.f; break;
	case A34::CueKind::OthersCome: OthersFor = 0.f; Fade(0.f, 1.f, 1.6f, true); break;
	case A34::CueKind::Lights: LotFor = 0.f; Sound(TEXT("Lights"), Here(CampAt + FVector(4.0, 0.0, 3.0)), 0.8f); break;
	case A34::CueKind::Dark: break;
	case A34::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.4 done"));
		Ends(Who, TEXT("THE CATHEDRAL\nCAMP 4. NOBODY HAS SEEN THE CEILING"));
		break;
	}
}

// ------------------------------------------------------------------ TD_M34
FString ATDMissionCathedral::Tells() const
{
	const ATDCharacter* Who = BoundTo.Get();
	const UTDRopeComponent* Rope = Who != nullptr ? Who->Rope.Get() : nullptr;
	return FString::Printf(TEXT("step %s, he at %s, %d shouts, drone sent %d, tied %d, knocked %d, anchor %d, rebelay %d, knot %.1f m below, past %d, feet %d, free %d, %d lamps"), UTF8_TO_TCHAR(A34::StepName(Logic.GetStep())), *Him.ToCompactString(),
		Shouts, Sent, bTied, Knocked, bAnchor, bRebelay, Rope != nullptr && Rope->IsClippedIn() ? FMath::Min(999.0, Rope->GetJointBelowCm() * 0.01) : 999.0, bPast, bFeet, bFree, Lamps);
}

bool ATDMissionCathedral::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep To = A34::StepFromName(TCHAR_TO_UTF8(*Name));
	if (To == EStep::Done) { return false; }
	if (To > EStep::Window) { bCounted = true; Shouts = 1; }
	if (To > EStep::Light) { Sent = 2; }
	if (To > EStep::Ropes)
	{
		bTied = bAnchor = true;
		Knocked = 3;
		Shown(Coils, false);
		Shown(TiedCoils, true);
		if (OldBolts.IsValidIndex(1) && OldBolts[1] != nullptr) { OldBolts[1]->Tags.AddUnique(TEXT("TD_Anchor")); }
	}
	const bool bHangs = To == EStep::Void || To == EStep::Knot || To == EStep::Floor;
	if (bHangs && Who->Rope != nullptr && PillarBolt != nullptr)
	{
		// as if he had come over the pillar: on one rope from the bolt there, the knot as far down as it would be
		const double Down = To == EStep::Void ? 20.0 : To == EStep::Knot ? 79.0 : 104.0;
		bPillar = bRebelay = true;
		Shown(PillarBolt, true);
		const FVector Eye = Local(PillarBolt->GetActorLocation() + PillarBolt->GetActorForwardVector() * 14.0);
		Goes(Who, FVector(Eye.X + 0.3, Eye.Y, -Down), FVector(60.0, Eye.Y, -Down));
		Who->Rope->ClipIn(Here(Eye), static_cast<float>(100.0 * (Down + Eye.Z - 1.0)));
		Who->Rope->SetJoints({100.0 * (FirstRopeM - 17.3)});
		Who->Rope->SlackenFromHere(2.f);
		bWasOnRope = true;
	}
	else
	{
		const FVector At = To == EStep::Camp ? Start34 : To <= EStep::Sill ? FVector(-0.7, 0.2, 0.0) : CampAt + FVector(-3.4, 0.2, 0.0);
		if (To >= EStep::Camp4) { bFeet = bFree = bPast = true; }
		Goes(Who, At, At + FVector(6.0, 0.0, 1.5));
	}
	for (const A34::Cue& C : Logic.GoTo(To)) { Act(C, Who); }
	if (To == EStep::Room) { bOthers = true; for (AActor* A : CampThings) { Shown(A, true); } for (ALight* L : CampLamps) { if (L != nullptr) { L->GetLightComponent()->SetVisibility(true); } } Lamps = 3; }
	LastStep = Logic.GetStep();
	return true;
}

int32 ATDMissionCathedral::AutoFrom(const TArray<FString>& Words)
{
	bAutoRams = Words.Contains(TEXT("rams"));
	static const int32 From34[] = {0, 8, 14, 24, 32, 42, 46, 56, 62, 70, 99};
	return From34[static_cast<int32>(Logic.GetStep())];
}

void ATDMissionCathedral::TickAuto(float /*DeltaSeconds*/, ATDCharacter* Who)
{
	if (AutoWait > 0.f) { return; }
	ATDRopeTestHarness* H = Harness();
	const auto Script = [H](const TCHAR* Mode, float Seconds) { if (H != nullptr) { H->ScriptRope(Mode, Seconds); } };
	const auto DownTo = [this, &Script](double Z, float Longest)
	{
		if (Him.Z <= Z || AutoClock > Longest) { if (Him.Z > Z) { UE_LOG(LogTemp, Display, TEXT("[TD m34] auto: NOT down to %.0f m, %s"), Z, *Tells()); } return true; }
		Script(TEXT("down"), 0.5f);
		AutoWait = 0.35f;
		return false;
	};
	switch (AutoStage)
	{
	case 0: if (AutoUntil(AutoClock > 4.f, 6.f)) { AutoLook(Who, Candle != nullptr ? Candle->GetActorLocation() : Here(Start34)); AutoNext(2.f); } break;
	case 1: AutoShot(TEXT("where the paper stops")); AutoNext(8.f); break;
	case 2: if (TagPlate == nullptr || AutoWalk(Who, Local(TagPlate->GetActorLocation()) * FVector(1.0, 0.45, 0.0), 40.0, 14.f)) { AutoLook(Who, TagPlate != nullptr ? TagPlate->GetActorLocation() : Here(Start34)); AutoNext(1.6f); } break;
	case 3: AutoShot(TEXT("seventy-four")); AutoNext(10.f); break;
	case 4: AutoStage = 8; AutoClock = 0.f; break;
	case 8: if (AutoWalk(Who, FVector(-0.62, 0.1, 0.0), 18.0, 20.f)) { AutoLook(Who, Here(FVector(80.0, 4.0, -12.0))); AutoNext(2.f); } break;
	case 9: AutoShot(TEXT("there's nothing for it to be on")); AutoNext(1.f); break;
	case 10:
		if (LastStep > EStep::Window) { AutoNext(1.f); break; }
		if (AutoClock > 120.f) { UE_LOG(LogTemp, Display, TEXT("[TD m34] auto: NOT counted, %s"), *Tells()); AutoNext(1.f); break; }
		if (IsSpoken(Who) || Count.IsRunning() || bCounted) { AutoWait = 0.5f; break; }
		if (AutoClock > 27.f && Who->CallOut != nullptr && !Who->CallOut->IsCallingOrListening()) { (void)Who->CallOut->CallOut(true); AutoWait = 3.f; }
		break;
	case 11: AutoStage = 14; AutoClock = 0.f; break;
	case 14: if (AutoUntil(!IsSpoken(Who) && AutoClock > 4.f, 20.f)) { AutoLook(Who, Drone != nullptr ? Drone->GetActorLocation() : Here(DroneHome34)); AutoNext(0.8f); } break;
	case 15: AutoShot(TEXT("little one's got her lights on")); AutoNext(0.5f); break;
	case 16: AutoDo(Who, SendSpots.IsValidIndex(0) ? SendSpots[0].Get() : nullptr, Sent == 0, TEXT("up"), 13.f); break;
	case 17: if (Drone != nullptr) { AutoLook(Who, Drone->GetActorLocation()); } AutoShot(TEXT("she looks like a star")); AutoNext(1.f); break;
	case 18: if (Sent == 1 || AutoUntil(Way < 0 && !IsSpoken(Who), 60.f)) { AutoDo(Who, SendSpots.IsValidIndex(1) ? SendSpots[1].Get() : nullptr, Sent == 1, TEXT("across"), 12.5f); } break;
	case 19: AutoLook(Who, Here(Column)); AutoShot(TEXT("a column as big as our house")); AutoNext(1.f); break;
	case 20: if (Sent == 2 || AutoUntil(Way < 0 && !IsSpoken(Who), 60.f)) { AutoDo(Who, SendSpots.IsValidIndex(2) ? SendSpots[2].Get() : nullptr, Sent == 2, TEXT("down"), 15.f); } break;
	case 21: AutoLook(Who, Here(FVector(9.0, 2.0, FloorZ))); AutoShot(TEXT("has it snowed")); AutoNext(4.5f); break;
	case 22: AutoShot(TEXT("a line all the way round")); AutoNext(1.f); break;
	case 23: if (AutoUntil(LastStep >= EStep::Ropes, 60.f)) { AutoStage = 24; AutoClock = 0.f; } break;
	case 24: if (TieSpot == nullptr || AutoWalk(Who, Local(TieSpot->GetActorLocation()) * FVector(1.0, 1.0, 0.0) + FVector(-0.9, 0.0, 0.0), 30.0, 14.f)) { AutoDo(Who, TieSpot, bTied, TEXT("ties them"), 1.6f); } break;
	case 25: AutoShot(TEXT("I was only saying goodbye to it")); AutoNext(12.f); break;
	case 26: if (AutoWalk(Who, FVector(-1.35, 0.1, 0.0), 24.0, 14.f)) { AutoDo(Who, KnockSpots.IsValidIndex(0) ? KnockSpots[0].Get() : nullptr, (Knocked & 1) != 0, TEXT("knocks on hers"), 3.f); } break;
	case 27: AutoDo(Who, KnockSpots.IsValidIndex(1) ? KnockSpots[1].Get() : nullptr, (Knocked & 2) != 0, TEXT("knocks on the other"), 1.5f); break;
	case 28: AutoDo(Who, AnchorSpot, bAnchor, TEXT("the rope onto it"), 1.f); break;
	case 29: AutoShot(TEXT("her two bolts")); AutoNext(1.f); break;
	case 30: if (AutoUntil(LastStep >= EStep::Sill, 40.f)) { AutoStage = 32; AutoClock = 0.f; } break;
	case 32: Script(TEXT("clip"), 0.f); AutoNext(2.f); break;
	case 33: if (Who->Rope == nullptr || !Who->Rope->IsClippedIn()) { UE_LOG(LogTemp, Display, TEXT("[TD m34] auto: NOT on the rope")); } AutoNext(8.f); break;
	case 34: AutoWalk(Who, FVector(1.6, 0.7, 0.0), 10.0, 14.f); Script(TEXT("down"), 0.4f); if (Him.Z < -1.0 || AutoClock > 14.f) { AutoNext(0.2f); } break;
	case 35: if (DownTo(-13.4, 40.f)) { if (PillarSpot != nullptr) { AutoLook(Who, PillarSpot->GetActorLocation()); } AutoNext(2.5f); } break;
	case 36: AutoDo(Who, PillarSpot, bPillar, TEXT("the last bolt"), 1.f); break;
	case 37: AutoShot(TEXT("the last bit of rock there is")); AutoNext(0.5f); break;
	case 38:
		// up against it: the bolt has to be a hand over his waist
		if (bRebelay || AutoClock > 60.f) { if (!bRebelay) { UE_LOG(LogTemp, Display, TEXT("[TD m34] auto: NOT rebelayed, %s"), *Tells()); } AutoNext(6.f); break; }
		if (Who->Rigging != nullptr && Who->Rigging->IsRigging()) { if (!Who->Rigging->IsStepRunning()) { (void)Who->Rigging->AdvanceStep(); } }
		else if (Who->Rigging != nullptr && PillarBolt != nullptr)
		{
			const FVector Eye = PillarBolt->GetActorLocation() + PillarBolt->GetActorForwardVector() * 14.0;
			if (Who->GetActorLocation().Z > Eye.Z - 25.0) { Script(TEXT("down"), 0.25f); }
			else { Who->AddMovementInput((Eye - Who->GetActorLocation()).GetSafeNormal2D(), 1.f); if (!Who->Rigging->BeginRebelay(Eye)) { UE_LOG(LogTemp, Display, TEXT("[TD m34] auto: rebelay: %s"), *Who->Rigging->GetLastProblemText()); } }
		}
		AutoWait = 0.6f;
		break;
	case 39: if (Who->Rigging != nullptr && Who->Rigging->IsRigging()) { if (!Who->Rigging->IsStepRunning()) { (void)Who->Rigging->AdvanceStep(); } AutoWait = 0.5f; break; } AutoStage = 42; AutoClock = 0.f; break;
	case 42: if (DownTo(-44.0, 90.f)) { AutoLook(Who, Here(FVector(0.0, 0.0, 1.0))); AutoNext(0.8f); } break;
	case 43: AutoShot(TEXT("the window is a star")); AutoNext(1.f); break;
	case 44: if (DownTo(-68.0, 90.f)) { AutoLook(Who, Who->GetPawnViewLocation() + FVector(200.0, 60.0, -40.0)); AutoNext(1.f); } break;
	case 45: AutoShot(TEXT("nothing in any direction")); AutoStage = 46; AutoClock = 0.f; AutoWait = 1.f; break;
	case 46:
		if (Who->Rope == nullptr || AutoClock > 90.f) { UE_LOG(LogTemp, Display, TEXT("[TD m34] auto: NOT at the knot, %s"), *Tells()); AutoNext(0.f); break; }
		if (bAutoRams ? Who->Rope->IsAtJoint() : Who->Rope->GetJointBelowCm() < 42.0) { AutoNext(2.5f); break; }
		Script(TEXT("down"), Who->Rope->GetJointBelowCm() > 300.0 ? 0.5f : 0.10f);
		AutoWait = Who->Rope->GetJointBelowCm() > 300.0 ? 0.35f : 0.5f;
		break;
	case 47: AutoLook(Who, Who->GetPawnViewLocation() + FVector(60.0, 20.0, -110.0)); AutoNext(1.2f); break;
	case 48: AutoShot(TEXT("there's the knot")); AutoNext(1.f); break;
	case 49:
		if (bPast && (Who->Rigging == nullptr || !Who->Rigging->IsRigging())) { AutoNext(2.f); break; }
		if (AutoClock > 120.f) { UE_LOG(LogTemp, Display, TEXT("[TD m34] auto: NOT past the knot, %s"), *Tells()); AutoNext(1.f); break; }
		if (Who->Rigging != nullptr && Who->Rigging->IsRigging())
		{
			if (Who->Rigging->GetStep() == ETDRigStep::DescenderUnder && AutoPlace == 0 && Who->Rigging->IsStepRunning()) { AutoPlace = 1; AutoShot(TEXT("nothing but two cams")); AutoWait = 1.2f; break; }
			if (!Who->Rigging->IsStepRunning()) { (void)Who->Rigging->AdvanceStep(); }
		}
		else if (Who->Rigging != nullptr && !Who->Rigging->BeginKnot()) { UE_LOG(LogTemp, Display, TEXT("[TD m34] auto: knot: %s"), *Who->Rigging->GetLastProblemText()); AutoWait = 2.f; break; }
		AutoWait = 0.5f;
		break;
	case 50: AutoShot(TEXT("past it")); AutoStage = 56; AutoClock = 0.f; AutoWait = 1.f; break;
	case 56: if (DownTo(FloorZ + 14.0, 120.f)) { AutoLook(Who, Here(FVector(3.0, 2.0, FloorZ))); AutoNext(1.f); } break;
	case 57: AutoShot(TEXT("something white")); AutoNext(0.5f); break;
	case 58: if (bFeet || AutoClock > 60.f) { AutoNext(1.f); break; } Script(TEXT("down"), 0.4f); AutoWait = 0.3f; break;
	case 59:
		if (bFree || AutoClock > 50.f) { if (!bFree) { UE_LOG(LogTemp, Display, TEXT("[TD m34] auto: NOT off the rope, %s"), *Tells()); } AutoNext(1.f); break; }
		if (Who->Rope != nullptr && Who->Rope->IsWeighted()) { Script(TEXT("down"), 0.4f); AutoWait = 0.3f; break; }
		Script(TEXT("out"), 0.f);
		AutoWait = 1.f;
		break;
	case 60: AutoLook(Who, Here(CampAt)); AutoShot(TEXT("the first footprints")); AutoNext(1.f); break;
	case 61: if (AutoUntil(LastStep >= EStep::Camp4, 60.f)) { AutoStage = 62; AutoClock = 0.f; AutoWait = 6.f; } break;
	case 62: if (Lamps >= 1 || !LampSpots.IsValidIndex(0) || AutoWalk(Who, Local(LampSpots[0]->GetActorLocation()) * FVector(1.0, 1.0, 0.0) + FVector(-0.9, 0.0, FloorZ), 40.0, 16.f)) { AutoDo(Who, LampSpots.IsValidIndex(0) ? LampSpots[0].Get() : nullptr, Lamps >= 1, TEXT("a lamp"), 1.f); } break;
	case 63: if (Lamps >= 2 || !LampSpots.IsValidIndex(1) || AutoWalk(Who, Local(LampSpots[1]->GetActorLocation()) * FVector(1.0, 1.0, 0.0) + FVector(-0.9, 0.0, FloorZ), 40.0, 16.f)) { AutoDo(Who, LampSpots.IsValidIndex(1) ? LampSpots[1].Get() : nullptr, Lamps >= 2, TEXT("a second"), 1.f); } break;
	case 64: if (Lamps >= 3 || !LampSpots.IsValidIndex(2) || AutoWalk(Who, Local(LampSpots[2]->GetActorLocation()) * FVector(1.0, 1.0, 0.0) + FVector(-0.9, 0.0, FloorZ), 40.0, 16.f)) { AutoDo(Who, LampSpots.IsValidIndex(2) ? LampSpots[2].Get() : nullptr, Lamps >= 3, TEXT("a third"), 1.f); } break;
	case 65: if (AutoWalk(Who, CampAt + FVector(-6.0, -3.0, 0.0), 60.0, 14.f)) { AutoLook(Who, Here(CampAt + FVector(0.0, 0.0, 1.0))); AutoNext(1.f); } break;
	case 66: AutoShot(TEXT("Camp 4")); AutoNext(1.f); break;
	case 67: if (AutoUntil(LastStep >= EStep::Room, 60.f)) { AutoStage = 70; AutoClock = 0.f; } break;
	case 70: AutoLook(Who, Here(FVector(120.0, 20.0, FloorZ + 34.0))); if (AutoUntil(LotFor > 3.f, 60.f)) { AutoNext(0.2f); } break;
	case 71: AutoShot(TEXT("the room")); AutoNext(1.6f); break;
	case 72: AutoLook(Who, Here(FVector(40.0, -120.0, FloorZ + 60.0))); AutoNext(0.4f); break;
	case 73: AutoShot(TEXT("where's the ceiling")); AutoNext(1.f); break;
	case 74: if (AutoUntil(HomeIn > 0.f, 90.f)) { AutoNext(8.f); } break;
	default: if (AutoStage < 99) { AutoStage = 99; AutoPlace = 0; } AutoEnds(Who, UTF8_TO_TCHAR(A34::StepName(LastStep))); break;
	}
}
