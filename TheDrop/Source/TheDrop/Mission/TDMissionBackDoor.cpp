// THE DROP - mission 3.1 in its level. See TDMissionBackDoor.h.
#include "Mission/TDMissionBackDoor.h"

#include "Animation/AnimSequence.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDColdComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Mission/TDAnchorSpot.h"
#include "Mission/TDDropStone.h"
#include "Mission/TDMasterPoint.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRiggingComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeRay.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "UI/TDFonts.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	namespace A31 = TD::Mission::BackDoor;

	FAutoConsoleCommandWithWorldAndArgs CommandM31(TEXT("TD_M31"), TEXT("Mission 3.1: TD_M31 step | goto <step> | auto [quit] [clean] [stay]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionBackDoor> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m31] no mission 3.1 in this level"));
		}));

	const TD::Rope::Stuff Anchors31[] = {TD::Rope::Stuff::Oak, TD::Rope::Stuff::Iron, TD::Rope::Stuff::Shaken, TD::Rope::Stuff::Rock, TD::Rope::Stuff::Rock};      // beam, ring, cracked pillar, pillar, tomb
	const TD::Rope::Stuff Places31[] = {TD::Rope::Stuff::Slab, TD::Rope::Stuff::Rock, TD::Rope::Stuff::Shaken, TD::Rope::Stuff::Rock, TD::Rope::Stuff::Shaken};    // three under the lining, two in the refuge
	const int32 Bits31[] = {A31::Hollow, A31::Sound, A31::Shaken, A31::Sound, A31::Shaken};
	constexpr int32 Under31 = 3;                                    // so many of them are under the lining
	constexpr float PlateTakes31 = 3.6f, WipeTakes31 = 1.4f, HammerUp31 = 0.34f, HammerHits31 = 0.47f, HammerTakes31 = 1.15f, CheckTakes31 = 8.f;
	constexpr double RopeLong31 = 13000.0;                          // cm: the bag he takes
	constexpr double StoneDepth31 = A31::BottomAt;
	const FVector Rim31(-1.9, 0.7, 0.0);

	// what the eye calls cream is a good deal darker as a colour of paint, and beside soot everything looks white
	FLinearColor Shade31(const TD::Rope::Dust& D) { return FLinearColor(static_cast<float>(0.55 * D.R * D.R), static_cast<float>(0.55 * D.G * D.G), static_cast<float>(0.55 * D.B * D.B)); }
}

ATDMissionBackDoor::ATDMissionBackDoor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void ATDMissionBackDoor::BeginPlay()
{
	Super::BeginPlay();
	Fades = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fades->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(400.0, 0.0, 0.0);
	A.FalloffDistance = 9000.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;

	TArray<ATDMissionSpot*> All = {RingSpot.Get(), StoneSpot.Get(), PointSpot.Get(), PadSpot.Get(), AcrossSpot.Get(), StandSpot.Get(), HoleSpot.Get(), OverSpot.Get(), OutSpot.Get(), BoardSpot.Get()};
	for (const TArray<TObjectPtr<ATDMissionSpot>>* Some : {&KnockSpots, &SlingSpots, &TapSpots, &WorkSpots})
	{
		for (const TObjectPtr<ATDMissionSpot>& S : *Some) { All.Add(S.Get()); }
	}
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionBackDoor::HandleSpot);
	}
	if (StoneSpot != nullptr) { StoneSpot->bHoldsOn = true; }
	for (ATDAnchorSpot* S : {PillarAnchor.Get(), TombAnchor.Get()}) { if (S != nullptr) { S->SetUsable(false); } }
	for (AActor* Later : {Carpet.Get(), TombSling.Get(), Hammer.Get(), Drill.Get()}) { Shown(Later, false); }
	for (const TObjectPtr<AActor>& B : Bolts) { Shown(B, false); }

	Holes.SetNum(UE_ARRAY_COUNT(Places31));
	for (int32 I = 0; I < Holes.Num(); ++I)
	{
		Holes[I].Of = Places31[I];
		Holes[I].Bit = TD::Rope::Drilling(Battery);
		Holes[I].Bit.Begin(Places31[I]);
		UDecalComponent* D = nullptr;
		UMaterialInstanceDynamic* Paint = nullptr;
		if (DustPaint != nullptr && WorkSpots.IsValidIndex(I) && WorkSpots[I] != nullptr && Bolts.IsValidIndex(I) && Bolts[I] != nullptr)
		{
			D = NewObject<UDecalComponent>(this);
			D->SetupAttachment(RootComponent);
			D->DecalSize = FVector(14.0, 22.0, 9.0);                 // into the rock, down it, across it
			D->RegisterComponent();
			const FVector Out = Bolts[I]->GetActorForwardVector();
			D->SetWorldLocationAndRotation(Bolts[I]->GetActorLocation() - FVector(0.0, 0.0, 17.0), FRotationMatrix::MakeFromXY(-Out, FVector::DownVector).Rotator());
			Paint = UMaterialInstanceDynamic::Create(DustPaint, this);
			Paint->SetVectorParameterValue(TEXT("Colour"), Shade31(TD::Rope::DustOf(Places31[I])));
			Paint->SetScalarParameterValue(TEXT("Grain"), static_cast<float>(TD::Rope::DustOf(Places31[I]).Grain));
			Paint->SetScalarParameterValue(TEXT("Amount"), 0.f);
			D->SetDecalMaterial(Paint);
			D->SetVisibility(false);
		}
		Streaks.Add(D);
		StreakPaint.Add(Paint);
	}
	for (const TObjectPtr<AActor>& B : Beams) { BeamHome.Add(B != nullptr ? B->GetActorLocation() : FVector::ZeroVector); BeamFalls.Add(-1.f); }
	if (Tissue != nullptr)
	{
		Strip = NewObject<UStaticMeshComponent>(this);
		Strip->SetupAttachment(RootComponent);
		Strip->SetMobility(EComponentMobility::Movable);
		Strip->SetStaticMesh(Tissue);
		Strip->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Strip->SetVisibility(false);
		Strip->RegisterComponent();
	}
	if (GrainMesh != nullptr)
	{
		Crumbs = NewObject<UInstancedStaticMeshComponent>(this);
		Crumbs->SetupAttachment(RootComponent);
		Crumbs->SetMobility(EComponentMobility::Movable);
		Crumbs->SetStaticMesh(GrainMesh);
		if (GrainPaint != nullptr) { Crumbs->SetMaterial(0, GrainPaint); }
		Crumbs->SetNumCustomDataFloats(3);
		Crumbs->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Crumbs->SetCastShadow(false);
		Crumbs->RegisterComponent();
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: Priya %s, Ruiz %s, Moss %s, plate %s %s, %d to knock on, %d places, %d bolts, %d loose beams, anchors %s %s, tools %s %s"), *GetNameSafe(Priya), *GetNameSafe(Ruiz), *GetNameSafe(Moss),
		*GetNameSafe(PlateA), *GetNameSafe(PlateB), KnockSpots.Num(), TapSpots.Num(), Bolts.Num(), Beams.Num(), *GetNameSafe(PillarAnchor), *GetNameSafe(TombAnchor), *GetNameSafe(Hammer), *GetNameSafe(Drill));
}

void ATDMissionBackDoor::EndPlay(const EEndPlayReason::Type Reason)
{
	Card(FString());
	Super::EndPlay(Reason);
}

void ATDMissionBackDoor::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	Logic = A31::Mission();
	if (Who->HeadLamp != nullptr)
	{
		Who->HeadLamp->SetMode(TD::Gear::LampMode::White);
		Who->HeadLamp->SetDarkestExposure(-1.4f);
	}
	if (Who->Cold != nullptr) { Who->Cold->AirC = 9.f; Who->Cold->WindKmh = 0.f; }
	if (Who->Rope != nullptr) { Who->Rope->RopeLengthCm = static_cast<float>(RopeLong31); }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1 begins with the player at %s"), *Local(Who->GetActorLocation()).ToCompactString());
}

ATDRopeTestHarness* ATDMissionBackDoor::Harness() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return *It; }
	return nullptr;
}

bool ATDMissionBackDoor::IsUsingPad() const
{
	const ATDRopeTestHarness* H = Harness();
	return H != nullptr && H->IsUsingPad();
}

void ATDMissionBackDoor::Shown(AActor* What, bool bThere) const
{
	if (What == nullptr) { return; }
	What->SetActorHiddenInGame(!bThere);
	What->SetActorEnableCollision(bThere);
}

USoundBase* ATDMissionBackDoor::Load(const TCHAR* Path)
{
	TObjectPtr<USoundBase>* Known = Heard.Find(Path);
	if (Known == nullptr)
	{
		Known = &Heard.Add(Path, LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/Shaft/S_TD_Shaft_%s.S_TD_Shaft_%s"), Path, Path), nullptr, LOAD_Quiet | LOAD_NoWarn));
		if (*Known == nullptr) { UE_LOG(LogTemp, Warning, TEXT("[TD mission] 3.1: no sound %s"), Path); }
	}
	return *Known;
}

void ATDMissionBackDoor::Sound(const TCHAR* Path, const FVector& Where, float Loud, float Pitch)
{
	if (USoundBase* S = Load(Path)) { UGameplayStatics::PlaySoundAtLocation(this, S, Where, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fades); }
}

void ATDMissionBackDoor::Loop(FName Name, const FVector& Where, float Volume, float Pitch)
{
	TObjectPtr<UAudioComponent>* C = Loops.Find(Name);
	if (C == nullptr)
	{
		if (Volume < 0.004f) { return; }
		USoundBase* S = Load(*Name.ToString());
		if (S == nullptr) { Loops.Add(Name, nullptr); return; }
		C = &Loops.Add(Name, UGameplayStatics::SpawnSoundAtLocation(this, S, Where, FRotator::ZeroRotator, FMath::Max(Volume, 0.001f), Pitch, FMath::FRandRange(0.f, 2.f), Fades, nullptr, false));
	}
	if (*C == nullptr) { return; }
	(*C)->SetWorldLocation(Where);
	(*C)->SetVolumeMultiplier(FMath::Max(Volume, 0.001f));
	(*C)->SetPitchMultiplier(Pitch);
}

void ATDMissionBackDoor::Goes(ATDCharacter* Who, const FVector& M, const FVector& LooksAt) const
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->SetActorLocation(Here(M) + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.0), false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((Here(LooksAt) - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionBackDoor::Fade(float From, float To, float Seconds, bool bHold)
{
	const ATDCharacter* Who = BoundTo.Get();
	APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
	if (PC != nullptr && PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(From, To, Seconds, FLinearColor::Black, false, bHold); }
}

void ATDMissionBackDoor::Card(const FString& Text)
{
	UGameViewportClient* View = GetWorld() != nullptr ? GetWorld()->GetGameViewport() : nullptr;
	if (View == nullptr) { return; }
	if (Text.IsEmpty())
	{
		if (CardWidget.IsValid()) { View->RemoveViewportWidgetContent(CardWidget.ToSharedRef()); }
		CardWidget.Reset();
		CardText.Reset();
		return;
	}
	if (!CardWidget.IsValid())
	{
		CardWidget = SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
			[
				SAssignNew(CardText, STextBlock).Font(TDFonts::Title(26.f, 220)).Justification(ETextJustify::Center).ColorAndOpacity(FLinearColor(0.62f, 0.60f, 0.55f, 1.f))
			];
		CardWidget->SetVisibility(EVisibility::HitTestInvisible);
		View->AddViewportWidgetContent(CardWidget.ToSharedRef(), 40);
	}
	CardText->SetText(FText::FromString(Text));
}

FVector ATDMissionBackDoor::EyeOf(int32 I) const
{
	return Bolts.IsValidIndex(I) && Bolts[I] != nullptr ? Bolts[I]->GetActorLocation() + Bolts[I]->GetActorForwardVector() * 14.0 : Here(FVector(1.2, 0.15, -16.9));
}

// ------------------------------------------------------------------ what he uses
void ATDMissionBackDoor::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	const FVector Where = Spot->GetActorLocation(), Eye = Who->GetPawnViewLocation();
	const auto Which = [Spot](const TArray<TObjectPtr<ATDMissionSpot>>& Of) { return Of.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; }); };
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1 used: %s"), *Spot->SpotId.ToString());
	if (Spot == RingSpot) { bPlate = true; Used.Add(Spot); Sound(TEXT("Plate"), Where, 1.f); }
	else if (const int32 K = Which(KnockSpots); K != INDEX_NONE) { Knock(Where, Eye, Anchors31[FMath::Min(K, 4)], [this, K] { Knocked |= 1 << K; }); }
	else if (const int32 S = Which(SlingSpots); S != INDEX_NONE)
	{
		if (((1 << S) & A31::GoodAnchors) == 0)
		{
			++Refused;
			if (Ruiz != nullptr) { Ruiz->TurnTo(Who->GetActorLocation(), 0.6f); }
			return;
		}
		Tied |= 1 << S;
		Used.Add(Spot);
		Sound(TEXT("Sling"), Where, 0.8f);
		ATDAnchorSpot* Mine = S == 3 ? PillarAnchor.Get() : TombAnchor.Get();
		if (S == 4) { Shown(TombSling, true); }
		if (Mine != nullptr) { Mine->SlingNow(Here(Point)); }
	}
	else if (Spot == PointSpot) { bPoint = true; Used.Add(Spot); Rig(); Sound(TEXT("Sling"), Where, 0.8f, 0.9f); }
	else if (Spot == PadSpot) { bPad = true; Used.Add(Spot); Shown(Carpet, true); Sound(TEXT("Carpet"), Where, 0.9f); }
	else if (Spot == AcrossSpot) { SwingTo(Who, FVector(Across.X, Across.Y, FMath::Clamp(Him.Z, Across.Z - 0.35, Across.Z + 0.35)), 1.5f); Sound(TEXT("PushOff"), Eye, 0.8f); }
	else if (const int32 T = Which(TapSpots); T != INDEX_NONE) { Knock(Where, Eye, Holes[T].Of, [this, T] { Holes[T].bTapped = true; }); }
	else if (const int32 W = Which(WorkSpots); W != INDEX_NONE)
	{
		// what is left to do here once the hole is deep enough: the bolt
		Holes[W].bBolt = true;
		if (Bolts.IsValidIndex(W) && Bolts[W] != nullptr)
		{
			Shown(Bolts[W], true);
			if (W < Under31)
			{
				Bolts[W]->Tags.AddUnique(TEXT("TD_Anchor"));
				Bolts[W]->Tags.AddUnique(TEXT("rebelay"));
				// he pulls himself over to it, as far as his arms and a cowstail want it
				const FVector B = Local(Bolts[W]->GetActorLocation());
				SwingTo(Who, FVector(B.X - 0.52, 0.92 * B.Y, B.Z - 0.55 - 0.01 * Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()), 0.7f);
			}
		}
		Sound(TEXT("BoltIn"), Where, 0.9f);
	}
	else if (Spot == StandSpot) { ++Leaned; Used.Add(Spot); Drop(StandsOn); }
	else if (Spot == HoleSpot) { SwingTo(Who, InHole, 1.3f); Sound(TEXT("PushOff"), Eye, 0.9f, 1.05f); }
	else if (Spot == OverSpot)
	{
		int32 On = Under31;
		if (Holes[Under31 + 1].bBolt && !Holes[Under31].bBolt) { On = Under31 + 1; }
		if (Holes[On].Bit.HoldsHim())
		{
			bSecond = true;
			Used.Add(Spot);
			if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->AddRebelay(EyeOf(On)); }
			Sound(TEXT("Sling"), Where, 0.8f, 1.05f);
		}
		else
		{
			// he leans on it before he trusts it, and here he has both feet on the ground
			++Pulled;
			Holes[On].bBolt = false;
			Holes[On].bOut = true;
			Shown(Bolts[On], false);
			Throw(EyeOf(On), Bolts[On] != nullptr ? Bolts[On]->GetActorForwardVector() : FVector::UpVector, TD::Rope::DustOf(Holes[On].Of), 16);
			Sound(TEXT("Rip"), Where, 0.8f);
		}
	}
	else if (Spot == OutSpot) { const FVector E = Local(EyeOf(bSecond && Holes[Under31].bBolt ? Under31 : 1)); SwingTo(Who, FVector(FMath::Min(E.X - 0.25, 1.75), E.Y, InHole.Z - 0.35), 1.2f); bInHole = false; Sound(TEXT("PushOff"), Eye, 0.7f); }
	else if (Spot == BoardSpot) { bBoard = true; Used.Add(Spot); }
}

void ATDMissionBackDoor::OpenSpots(const ATDCharacter* Who)
{
	const bool bFree = DarkFor < 0.f && !bSwings && HomeIn <= 0.f;
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const bool bRigs = Who->Rigging != nullptr && Who->Rigging->IsRigging();
	const auto Set = [this, bFree](ATDMissionSpot* Spot, bool bWanted)
	{
		if (Spot == nullptr) { return; }
		const bool bOn = bWanted && bFree && !Used.Contains(Spot);
		if (Spot->bEnabled != bOn) { Spot->SetEnabled(bOn); }
	};
	Set(RingSpot, LastStep == EStep::Plate);
	Set(StoneSpot, LastStep == EStep::Stone && !bCount);
	for (int32 I = 0; I < KnockSpots.Num(); ++I) { Set(KnockSpots[I], LastStep == EStep::Anchors && (Knocked & (1 << I)) == 0); }      // once is enough: the sling lies behind it
	for (int32 I = 0; I < SlingSpots.Num(); ++I) { Set(SlingSpots[I], LastStep == EStep::Anchors && (Knocked & (1 << I)) != 0); }
	Set(PointSpot, LastStep == EStep::Anchors && (Tied & A31::GoodAnchors) == A31::GoodAnchors);
	Set(PadSpot, LastStep == EStep::Lip);
	Set(AcrossSpot, LastStep == EStep::Bolt && bRope && !bHolds && !bRigs && !bAcross && Him.Z < Across.Z + 2.6 && Him.Z > Across.Z - 1.2);
	for (int32 I = 0; I < TapSpots.Num() && I < Holes.Num(); ++I)
	{
		const FHole& H = Holes[I];
		const bool bHere = bHolds && !bRigs && (I < Under31 ? LastStep == EStep::Bolt && !bAcross : LastStep == EStep::Refuge && !bSecond);
		Set(TapSpots[I], bHere && !H.bBolt);
		ATDMissionSpot* Work = WorkSpots.IsValidIndex(I) ? WorkSpots[I].Get() : nullptr;
		if (Work == nullptr) { continue; }
		const bool bDeep = H.Bit.IsDeepEnough();
		if (Work->bHoldsOn == bDeep)
		{
			// first a drill, for as long as he likes; then a bolt
			Work->bHoldsOn = !bDeep;
			Work->HoldSeconds = bDeep ? 2.2f : 0.3f;
			Work->Verb = FText::FromString(bDeep ? TEXT("Set") : TEXT("Drill"));
			Work->SpotName = FText::FromString(bDeep ? TEXT("the bolt") : TEXT("here"));
		}
		Work->Share = static_cast<float>(H.Bit.GetDeep() / TD::Rope::BoltDeep);
		Set(Work, bHere && H.bTapped && !H.bBolt && !H.bOut && (bDeep || Battery > 0.0));
	}
	const bool bBeam = Beams.IsValidIndex(StandsOn) && Beams[StandsOn] != nullptr && BeamFalls[StandsOn] < 0.f;
	Set(StandSpot, LastStep == EStep::Timbers && bRope && bBeam);
	Set(HoleSpot, bRope && !bHolds && (LastStep == EStep::Breath || LastStep == EStep::Refuge) && FMath::Abs(Him.Z - InHole.Z) < 2.3);
	if (OverSpot != nullptr && LastStep == EStep::Refuge)
	{
		const int32 On = Holes[Under31].bBolt ? Under31 : Under31 + 1;
		if (Bolts.IsValidIndex(On) && Bolts[On] != nullptr) { OverSpot->SetActorLocation(Bolts[On]->GetActorLocation() + Bolts[On]->GetActorForwardVector() * 7.0); }
	}
	Set(OverSpot, LastStep == EStep::Refuge && bHolds && !bSecond && (Holes[Under31].bBolt || Holes[Under31 + 1].bBolt));
	Set(OutSpot, bInHole && bHolds && LastStep == EStep::Bottom);
	Set(BoardSpot, LastStep == EStep::Bottom && Him.Z < -A31::BottomAt + 1.5);
}

void ATDMissionBackDoor::Knock(const FVector& At, const FVector& From, TD::Rope::Stuff On, TFunction<void()> Then)
{
	if (Hammer == nullptr) { return Then(); }
	if (HammerFor >= 0.f && HammerFor < HammerHits31) { return; }      // that blow is still on its way
	HammerThen = MoveTemp(Then);
	HammerFor = 0.f;
	HammerAt = At;
	HammerOn = On;
	HammerInto = (At - From).GetSafeNormal2D();
	FHitResult Hit;
	FCollisionQueryParams Not(SCENE_QUERY_STAT(TDKnock31), true, BoundTo.Get());
	if (GetWorld()->LineTraceSingleByChannel(Hit, From, At + (At - From).GetSafeNormal() * 40.0, ECC_Camera, Not)) { HammerAt = Hit.ImpactPoint; HammerInto = -Hit.ImpactNormal; }      // where the thing really is
	HammerFrom = From;
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: he knocks on %s"), UTF8_TO_TCHAR(TD::Rope::StuffName(On)));
}

// Both anchors are slung: the legs, the point, and the rope over the edge.
void ATDMissionBackDoor::Rig()
{
	if (Master != nullptr || PillarAnchor == nullptr || TombAnchor == nullptr) { return; }
	const FTransform At(FRotator(0.0, GetActorRotation().Yaw, 0.0), Here(Point));
	ATDMasterPoint* M = GetWorld()->SpawnActorDeferred<ATDMasterPoint>(ATDMasterPoint::StaticClass(), At, this);
	if (M == nullptr) { return; }
	M->RiggedA = PillarAnchor;
	M->RiggedB = TombAnchor;
	M->RiggedRoller = Here(Lip);
	M->RiggedHeightCm = 24.f;
	M->FinishSpawning(At);
	Master = M;
}

// ------------------------------------------------------------------ the crypt
// Tissue weighs nothing: it stands, leans or hangs as the air wants it. The strip's own material bends it (data 0: how far over in degrees, data 1: how much it flutters).
void ATDMissionBackDoor::Bend(UStaticMeshComponent* Which, double Exposed, double Yaw) const
{
	const double T = GetWorld()->GetTimeSeconds(), Wind = Breath.GetWind(), Hard = FMath::Clamp(FMath::Abs(Wind) * Exposed / 5.0, 0.0, 1.0);
	const double Over = FMath::Clamp(90.0 * (1.0 - Breath.GetLean()) + 7.0 * FMath::Sin(2.1 * T) + 5.0 * Hard * FMath::Sin(9.0 * T), 0.0, 178.0);
	Which->SetCustomPrimitiveDataFloat(0, static_cast<float>(Over));
	Which->SetCustomPrimitiveDataFloat(1, static_cast<float>(0.12 + 0.88 * Hard));
	Which->SetWorldRotation(FRotator(0.0, Yaw + 12.0 * FMath::Sin(1.3 * T), 0.0));
}

void ATDMissionBackDoor::TickPlate(float DeltaSeconds)
{
	if (bPlate && Opens < 1.f)
	{
		Opens = FMath::Min(1.f, Opens + DeltaSeconds / PlateTakes31);
		// it comes up slowly, and goes over by itself
		const double Turn = 104.0 * FMath::Pow(FMath::SmoothStep(0.f, 1.f, Opens), 1.25f);
		for (AActor* Half : {PlateA.Get(), PlateB.Get()}) { if (Half != nullptr) { Half->SetActorRotation(FRotator(-Turn, GetActorRotation().Yaw, 0.0)); } }
		if (Opens >= 1.f)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: the plate is open"));
			Sound(TEXT("PlateDown"), Here(FVector(1.0, 0.0, 0.2)), 0.9f);
		}
	}
	if (Paper != nullptr)
	{
		if (UStaticMeshComponent* Shape = Paper->FindComponentByClass<UStaticMeshComponent>()) { Bend(Shape, 1.0, 90.0); }
	}
	if (WipeFor >= 0.f && WipeFor < WipeTakes31)
	{
		WipeFor += DeltaSeconds;
		if (WipeFor >= WipeTakes31) { Shown(Soot, false); }
		else if (Soot != nullptr) { Soot->SetActorScale3D(FVector(FMath::Max(0.05f, 1.f - WipeFor / WipeTakes31))); }
	}
}

void ATDMissionBackDoor::TickStone(float DeltaSeconds, ATDCharacter* Who)
{
	if (StoneSpot == nullptr || LastStep != EStep::Stone) { bCounting = false; return; }
	const bool bHeld = Who->Interaction->IsHoldingInteract() && (Who->Interaction->GetFocus() == StoneSpot || bCounting);
	const double After = TD::Mission::HeardAfter(StoneDepth31);
	if (bHeld && !bCounting)
	{
		bCounting = true;
		bLanded = false;
		StoneFor = 0.f;
		Sound(TEXT("StoneGo"), StoneSpot->GetActorLocation(), 0.7f, FMath::FRandRange(0.96f, 1.04f));
		return;
	}
	if (!bCounting) { return; }
	StoneFor += DeltaSeconds;
	StoneSpot->Share = FMath::Clamp(StoneFor / 8.f, 0.01f, 0.99f);
	if (!bLanded && StoneFor >= After) { bLanded = true; Sound(TEXT("Stone"), Here(FVector(0.1, 0.0, -14.0)), 1.f); }
	if (bHeld && StoneFor < After + 3.0) { return; }
	bCounting = false;
	if (StoneFor < 0.8f) { return; }                               // that was no count
	Who->Interaction->StopHold(true);
	++Counts;
	bCount = TD::Mission::GoodCount(StoneFor, StoneDepth31);
	Who->Interaction->ShowToast(FText::FromString(FString::Printf(TEXT("%.1f seconds"), StoneFor)), 2.6f);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: he counts %.2f s, that would be %.0f m; %s"), StoneFor, TD::Mission::DepthFrom(StoneFor), bCount ? TEXT("good") : TEXT("not near enough"));
}

// ------------------------------------------------------------------ hammer, drill, dust
void ATDMissionBackDoor::TickTools(float DeltaSeconds, ATDCharacter* Who)
{
	if (HammerFor >= 0.f && Hammer != nullptr && Who != nullptr) { Swings(DeltaSeconds, Who); }
}

// The hammer in his right fist: up and back, one blow, and down again. What it hits is heard then and not when he makes up his mind.
void ATDMissionBackDoor::Swings(float DeltaSeconds, ATDCharacter* Who)
{
	static const FVector Strikes(7.0, 0.0, 22.0);                                                       // from the fist to the striking face
	const bool bFirst = HammerFor == 0.f, bBefore = HammerFor < HammerHits31;
	HammerFor += DeltaSeconds;
	if (bFirst) { Shown(Hammer, true); Hammer->SetActorEnableCollision(false); }
	const FVector To = (HammerAt - HammerFrom).GetSafeNormal2D(), Eyes = Who->GetPawnViewLocation();
	const FRotator Faces(0.0, Who->GetControlRotation().Yaw, 0.0);
	// at a wall the handle stands up, over a floor and under a beam it lies
	const bool bLies = FMath::Abs(HammerInto.Z) > 0.65;
	const FVector Into = bLies ? FVector(0.0, 0.0, FMath::Sign(HammerInto.Z)) : To, Stands = bLies ? To : FVector::UpVector;
	const auto Turned = [&](double Degrees)      // that far back from Into
	{
		double S, C;
		FMath::SinCos(&S, &C, FMath::DegreesToRadians(Degrees));
		return FRotationMatrix::MakeFromXZ(Into * C + Stands * S, Stands * C - Into * S).ToQuat();
	};
	// what the arm does not reach, the hammer does: it leans over the further the wall is away
	const double Far = (HammerAt - Eyes - Faces.RotateVector(FVector(-8.0, 19.0, -22.0))) | To, Spans = Strikes.Size();
	const double Meets = bLies ? -12.0 : FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Far - 56.0, 13.0, 22.5) / Spans) - FMath::Atan2(Strikes.Z, Strikes.X));
	const auto Share = [this](float From, float Until) { return static_cast<double>(FMath::SmoothStep(From, Until, HammerFor)); };
	const double Up = Share(0.f, HammerUp31), Blow = FMath::Square(FMath::Clamp((HammerFor - HammerUp31) / (HammerHits31 - HammerUp31), 0.f, 1.f));
	const double Springs = Share(HammerHits31, HammerHits31 + 0.15f), Sinks = Share(HammerHits31 + 0.17f, HammerTakes31);
	const FQuat Turn = Turned(FMath::Lerp(FMath::Lerp(FMath::Lerp(Meets + 25.0, Meets + 62.0, Up), Meets, Blow), Meets + 20.0, Springs));
	const FVector Low = Eyes + Faces.RotateVector(FVector(26.0, 21.0, -56.0)), There = HammerAt - Turned(Meets).RotateVector(Strikes);
	UTDHandsComponent::FTask Fist;
	Fist.bOn = Fist.bThick = true;
	Fist.At = FMath::Lerp(FMath::Lerp(FMath::Lerp(FMath::Lerp(Low, There - Into * 10.0, Up), There, Blow), There - Into * 5.0, Springs), Low, Sinks);
	Fist.Along = Turn.GetAxisZ();
	FVector Place = Fist.At;
	if (Who->Hands != nullptr)
	{
		Who->Hands->Tasks[1] = Fist;
		(void)Who->Hands->GetFist(false, Place);
	}
	if (const double Deep = (Place + Turn.RotateVector(Strikes) - HammerAt) | Into; Deep > 0.0) { Place -= Into * Deep; }
	Hammer->SetActorLocationAndRotation(Place, Turn);
	if (bBefore && HammerFor >= HammerHits31)
	{
		static const TCHAR* const Names31[] = {TEXT("KnockRings"), TEXT("KnockDull"), TEXT("KnockHollow"), TEXT("KnockRattles"), TEXT("KnockThud")};
		const TD::Rope::Tap T = TD::Rope::TapOn(HammerOn);
		Sound(Names31[static_cast<int32>(T.What)], HammerAt, 1.f, static_cast<float>(0.75 + 0.25 * T.Pitch) * FMath::FRandRange(0.985f, 1.015f));
		if (T.bComesOff) { Throw(HammerAt, (HammerFrom - HammerAt).GetSafeNormal(), TD::Rope::DustOf(HammerOn), 9); }
		HammerThen();
		if (++HammerBlows % 3 == 1 && bAuto) { AutoShot(TEXT("the hammer hits")); SnapIn = 0.01f; }
	}
	if (HammerFor > HammerTakes31)
	{
		HammerFor = -1.f;
		Shown(Hammer, false);
		if (Who->Hands != nullptr) { Who->Hands->Tasks[1] = UTDHandsComponent::FTask(); }
	}
}

void ATDMissionBackDoor::Throw(const FVector& At, const FVector& Out, const TD::Rope::Dust& Of, int32 Count)
{
	for (int32 I = 0; I < Count && Grains.Num() < 160; ++I)
	{
		FGrain G;
		G.At = At + FMath::VRand() * 1.2;
		G.V = Out * FMath::FRandRange(12.0, 60.0) + FMath::VRand() * 16.0 + FVector(0.0, 0.0, FMath::FRandRange(-10.0, 26.0));
		G.Left = FMath::FRandRange(0.7f, 1.5f);
		G.Size = static_cast<float>(FMath::Lerp(0.10, 0.55, Of.Grain) * FMath::FRandRange(0.5, 1.4));
		G.Colour = Shade31(Of) * FMath::FRandRange(0.75f, 1.1f);
		Grains.Add(G);
	}
}

void ATDMissionBackDoor::TickGrains(float DeltaSeconds)
{
	if (Crumbs == nullptr) { return; }
	const double Wind = 100.0 * Breath.GetWind();
	for (int32 I = Grains.Num() - 1; I >= 0; --I)
	{
		FGrain& G = Grains[I];
		if ((G.Left -= DeltaSeconds) <= 0.f) { Grains.RemoveAtSwap(I); continue; }
		// what is fine goes with the air, what is coarse falls through it
		const double Drag = FMath::Clamp(0.9 / FMath::Max(G.Size, 0.05f), 0.0, 9.0);
		G.V += (FVector(0.0, 0.0, -981.0) + (FVector(0.0, 0.0, Wind) - G.V) * Drag) * DeltaSeconds;
		G.At += G.V * DeltaSeconds;
	}
	while (Crumbs->GetInstanceCount() > Grains.Num()) { Crumbs->RemoveInstance(Crumbs->GetInstanceCount() - 1); }
	while (Crumbs->GetInstanceCount() < Grains.Num()) { Crumbs->AddInstance(FTransform::Identity, true); }
	const double Whole = GrainMesh != nullptr ? FMath::Max(GrainMesh->GetBounds().SphereRadius, 0.01) : 1.0;
	for (int32 I = 0; I < Grains.Num(); ++I)
	{
		const FGrain& G = Grains[I];
		Crumbs->UpdateInstanceTransform(I, FTransform(FRotator(90.0 * G.Left, 300.0 * G.Left, 0.0), G.At, FVector(G.Size / Whole)), true, I + 1 == Grains.Num(), true);
		const float Its[3] = {G.Colour.R, G.Colour.G, G.Colour.B};
		Crumbs->SetCustomData(I, MakeArrayView(Its, 3), I + 1 == Grains.Num());
	}
}

void ATDMissionBackDoor::TickHoles(float DeltaSeconds, ATDCharacter* Who)
{
	int32 At = -1;
	const AActor* Focus = Who->Interaction->GetFocus();
	if (Who->Interaction->IsHoldingInteract()) { At = WorkSpots.IndexOfByPredicate([Focus](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Focus && S != nullptr && S->bHoldsOn; }); }
	Drilled = At;
	const FVector Noise = At >= 0 ? WorkSpots[At]->GetActorLocation() : Who->GetPawnViewLocation();
	const bool bSoft = At >= 0 && Holes[At].Of != TD::Rope::Stuff::Rock;
	Loop(TEXT("Drill"), Noise, At >= 0 ? 0.85f : 0.f, bSoft ? 1.12f : 1.f);
	if (At < 0)
	{
		return;
	}
	FHole& H = Holes[At];
	const double Was = H.Bit.GetDeep(), Before = H.Bit.GetBattery();
	H.Bit.Tick(DeltaSeconds, Battery > 0.0);
	Battery = FMath::Max(0.0, Battery - (Before - H.Bit.GetBattery()));
	if (Battery <= 0.0) { Who->Interaction->ShowToast(FText::FromString(TEXT("The battery is flat. Moss has another one on the rope.")), 3.f); Battery = 24.0; }
	WorkSpots[At]->Share = static_cast<float>(H.Bit.GetDeep() / TD::Rope::BoltDeep);
	const TD::Rope::Dust Of = TD::Rope::DustOf(H.Of);
	const FVector Rock = Bolts.IsValidIndex(At) && Bolts[At] != nullptr ? Bolts[At]->GetActorLocation() : Noise, Out = Bolts.IsValidIndex(At) && Bolts[At] != nullptr ? Bolts[At]->GetActorForwardVector() : FVector::ForwardVector;
	if (Who->Hands != nullptr) { Who->Hands->Drills(Rock, Out, static_cast<float>(H.Bit.GetDeep())); }
	if (H.Bit.GetDeep() > Was && FMath::FRand() < 30.f * DeltaSeconds) { Throw(Rock, Out, Of, 2); }
	if (Streaks.IsValidIndex(At) && Streaks[At] != nullptr)
	{
		Streaks[At]->SetVisibility(true);
		StreakPaint[At]->SetScalarParameterValue(TEXT("Amount"), static_cast<float>(H.Bit.GetDeep() / TD::Rope::BoltDeep));
	}
	if (!H.bBegun && H.Bit.GetDeep() > 2.0)
	{
		H.bBegun = true;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: the dust of place %d is that of %s"), At, UTF8_TO_TCHAR(TD::Rope::StuffName(H.Of)));
	}
	if (H.Bit.IsDeepEnough()) { Who->Interaction->StopHold(true); Drilled = -1; }
}

// ------------------------------------------------------------------ on the rope
void ATDMissionBackDoor::SwingTo(ATDCharacter* Who, const FVector& Feet, float Seconds)
{
	bSwings = true;
	bHolds = false;
	SwingFrom = Him;
	SwingGoal = Feet;
	SwingFor = 0.f;
	SwingTakes = Seconds;
	if (Who->Rope != nullptr) { Who->Rope->SetHandsBusy(true); Who->Rope->SetHeld(true); }
}

void ATDMissionBackDoor::LetsGo(ATDCharacter* Who)
{
	bHolds = bSwings = false;
	PullsAway = 0.f;
	if (Who->Rope != nullptr) { Who->Rope->SetHandsBusy(false); Who->Rope->SetHeld(false); }
}

void ATDMissionBackDoor::OnRopeAt(ATDCharacter* Who, const FVector& Feet, const FVector& Anchor, const FVector& LooksAt)
{
	if (Who->Rope == nullptr) { return; }
	LetsGo(Who);
	if (Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
	Goes(Who, Feet, LooksAt);
	Who->Rope->ClipIn(Anchor, static_cast<float>(FVector::Dist(Anchor, Who->GetActorLocation())) + 5.f);
}

// One hand lies on the wall that he holds on to; the other stays by the rope, or does what there is to do.
void ATDMissionBackDoor::LaysHand(float DeltaSeconds, ATDCharacter* Who)
{
	if (Who->Hands == nullptr) { return; }
	// a bolt takes both hands, a knock only the right one: then the palm stays where it lies
	const AActor* Does = Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract() ? Who->Interaction->GetFocus() : nullptr;
	const bool bBoth = Does != nullptr && WorkSpots.ContainsByPredicate([Does](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Does; });
	const bool bRock = bHolds && !bInHole && !bBoth && Drilled < 0 && Who->Rope != nullptr && Who->Rope->IsClippedIn() && (Who->Rigging == nullptr || !Who->Rigging->IsRigging());
	UTDHandsComponent::FTask& Palm = Who->Hands->Tasks[0];
	const bool bMoved = FVector::DistSquared(PalmFrom, Who->GetActorLocation()) > 25.0;
	if (bPalm && (!bRock || bMoved)) { Palm = UTDHandsComponent::FTask(); bPalm = false; }
	PalmIn -= DeltaSeconds;
	if (!bRock || bPalm || PalmIn > 0.f) { return; }
	PalmIn = 0.3f;
	PalmFrom = Who->GetActorLocation();
	const FVector Shoulder = PalmFrom + FVector(0.0, 0.0, 46.0) - GetActorRightVector() * 21.0;
	FHitResult Hit;
	if (TDRopeRay::Meets(GetWorld(), Hit, Shoulder, Shoulder + GetActorForwardVector() * 78.0, FCollisionQueryParams(SCENE_QUERY_STAT(TDPalm), true, Who)) && !Hit.bStartPenetrating)
	{
		bPalm = true;
		Palm = UTDHandsComponent::FTask();
		Palm.bOn = true;
		Palm.At = Hit.ImpactPoint - Hit.ImpactNormal * 0.4;
		Palm.Face = Hit.ImpactNormal;
	}
}

void ATDMissionBackDoor::TickRope(float DeltaSeconds, ATDCharacter* Who)
{
	LaysHand(DeltaSeconds, Who);
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	if (bRope != bWasRope)
	{
		bWasRope = bRope;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: %s at %s"), bRope ? TEXT("on the rope") : TEXT("off the rope"), *Him.ToCompactString());
	}
	if (bSwings)
	{
		SwingFor += DeltaSeconds;
		const double S = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(SwingFor / SwingTakes, 0.f, 1.f));
		FVector At = FMath::Lerp(SwingFrom, SwingGoal, S);
		At.Z -= 0.10 * FMath::Sin(UE_PI * S);
		Who->SetActorLocation(Here(At) + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()), false, nullptr, ETeleportType::TeleportPhysics);
		if (S >= 1.0)
		{
			bSwings = false;
			bInHole = SwingGoal.Equals(InHole, 0.01);
			bHolds = true;
			Sound(TEXT("Lands"), Who->GetActorLocation(), 0.7f);
			if (!bInHole && LastStep >= EStep::Refuge)
			{
				LetsGo(Who);
				if (Who->Rope != nullptr) { Who->Rope->SlackenFromHere(5.f); }
			}
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: he holds on at %s%s"), *Him.ToCompactString(), bInHole ? TEXT(", in the hole in the wall") : TEXT(""));
		}
		return;
	}
	UTDRiggingComponent* Rig = Who->Rigging;
	const bool bRigs = Rig != nullptr && Rig->IsRigging();
	if (bHolds && !bInHole && !bRigs)
	{
		// whoever pushes away from the rock lets go of it
		const FVector Wants = Who->GetLastMovementInputVector();
		PullsAway = Wants.Size2D() > 0.5 && FVector::DotProduct(Wants.GetSafeNormal2D(), GetActorForwardVector()) < -0.4 && !Who->Interaction->IsHoldingInteract() ? PullsAway + DeltaSeconds : 0.f;
		if (PullsAway > 0.45f) { LetsGo(Who); }
	}
	if (bRigs && bHolds && !bInHole) { bHolds = false; }           // now the rope work holds him
	if (LastStep == EStep::Bolt && bRope && !bAcross)
	{
		for (int32 I = 0; I < Under31 && I < Holes.Num(); ++I)
		{
			FHole& H = Holes[I];
			if (!H.bBolt) { continue; }
			const bool bHis = FVector::Dist(EyeOf(I), Who->GetActorLocation()) < 260.0;
			if (bRigs && bHis && !H.Bit.HoldsHim() && Rig->GetStepNumber() >= 2)
			{
				// his cowstail is in it, he sits down, and there it comes
				Rig->CancelRigging();
				LetsGo(Who);
				++Pulled;
				H.bBolt = false;
				H.bOut = true;
				Bolts[I]->Tags.Remove(TEXT("TD_Anchor"));
				Shown(Bolts[I], false);
				Throw(EyeOf(I), Bolts[I]->GetActorForwardVector(), TD::Rope::DustOf(H.Of), 30);
				Sound(TEXT("Rip"), EyeOf(I), 1.f);
				UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: the bolt in %s comes out with him on it (%.1f kN)"), UTF8_TO_TCHAR(TD::Rope::StuffName(H.Of)), H.Bit.GetHolds());
				break;
			}
			if (!bRigs && H.Bit.HoldsHim())
			{
				TArray<FVector> Points;
				Who->Rope->GetRopePoints(Points, 1);
				bAcross = Who->Rope->GetPitchesAbove() > 0 && Points.Num() > 0 && FVector::Dist(Points[0], EyeOf(I)) < 60.0;       // the pitch he hangs on begins there
				if (bAcross) { bHolds = false; UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: the rope runs over the new bolt")); }
			}
		}
	}
	if (!bRope && !bHolds && Him.Z < -2.5 && Him.Z > -A31::BottomAt + 2.0 && DarkFor < 0.f)
	{
		bFell = true;                                              // over the edge without a rope: nobody has to see the rest
		Fade(0.f, 1.f, 0.35f, true);
		DarkFor = 2.2f;
	}
}

// ------------------------------------------------------------------ what lies across the shaft
void ATDMissionBackDoor::Drop(int32 I)
{
	if (!Beams.IsValidIndex(I) || Beams[I] == nullptr || BeamFalls[I] >= 0.f) { return; }
	BeamFalls[I] = 0.f;
	Beams[I]->SetActorEnableCollision(false);
	Sound(TEXT("BeamGoes"), BeamHome[I], 1.f);
	Throw(BeamHome[I], FVector::UpVector, TD::Rope::DustOf(TD::Rope::Stuff::Oak), 24);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: the beam at %.0f m goes"), -Local(BeamHome[I]).Z);
}

void ATDMissionBackDoor::TickBeams(float DeltaSeconds, ATDCharacter* Who)
{
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const double Bottom = -A31::BottomAt;
	for (int32 I = 0; I < Beams.Num(); ++I)
	{
		if (Beams[I] == nullptr) { continue; }
		const FVector Home = Local(BeamHome[I]);
		if (BeamFalls[I] < 0.f && bRope && LastStep == EStep::Timbers && FMath::Abs(Him.Z - Home.Z) < 1.6 && FMath::Abs(Him.X - Home.X) < 0.42 && FMath::Abs(Him.Y - Home.Y) < 1.0) { ++Leaned; Drop(I); }
		double Depth = -Home.Z, For = -1.0;
		if (BeamFalls[I] >= 0.f)
		{
			const float Was = BeamFalls[I];
			BeamFalls[I] += DeltaSeconds;
			For = BeamFalls[I];
			const double Takes = FMath::Sqrt((A31::BottomAt - Depth) / 4.5);
			if (Was < Takes && For >= Takes) { Sound(TEXT("BeamLands"), Here(FVector(1.2, 0.0, FMath::Max(Bottom, Him.Z - 45.0))), 1.f); }
			Depth = FMath::Min(A31::BottomAt - 0.2, Depth + 4.5 * For * For);
		}
		else if (const int32 K = Blows.Find(I); K != INDEX_NONE && Breath.IsLoose(K))
		{
			For = FMath::Sqrt(FMath::Max(Breath.GetBeamDepth(K) - Depth, 0.0) / 4.5);
			if (Beams[I]->GetActorEnableCollision()) { Beams[I]->SetActorEnableCollision(false); Sound(TEXT("BeamGoes"), BeamHome[I], 1.f, 0.9f); }
			Depth = FMath::Min(A31::BottomAt - 0.2, Breath.GetBeamDepth(K));
		}
		if (For < 0.0) { continue; }
		// it turns over, knocks against the sides, and comes to lie crooked
		const double Lies = Depth >= A31::BottomAt - 0.25 ? 1.0 : 0.0, Spin = 62.0 + 9.0 * I;
		const double Middle = 0.012 * Depth, Knocks = 0.30 * FMath::Sin(2.1 * For + I);
		const double Reach = 1.6 + 0.25 * I;
		Beams[I]->SetActorLocationAndRotation(Here(FVector(Middle + (Lies > 0.0 ? 0.35 * FMath::Sin(2.4 * I) : Knocks), Home.Y + 0.15 * FMath::Sin(1.7 * For), -Depth + 0.10 * Lies * (1 + I))),
			FRotator(Lies > 0.0 ? 9.0 : Spin * For, GetActorRotation().Yaw + 6.0 * I * Reach * FMath::Min(For, 3.0), Lies > 0.0 ? 7.0 * I : 34.0 * FMath::Sin(1.3 * For)));
	}
}

// ------------------------------------------------------------------ the wind
void ATDMissionBackDoor::TickWind(float DeltaSeconds, ATDCharacter* Who)
{
	if (LastStep >= EStep::Plate) { Breath.Tick(DeltaSeconds); }
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const bool bBlows = Breath.GetPhase() == EWind::In;
	const double T = GetWorld()->GetTimeSeconds();
	if (Who->Rope != nullptr)
	{
		const double Push = bRope && Him.Z < -1.0 ? Breath.GetPush() : 0.0;
		Who->Rope->SetExternalForce(FVector(0.30 * Push * FMath::Sin(2.3 * T), 0.30 * Push * FMath::Sin(1.7 * T + 1.0), Push));
	}
	if (bBlows && !bInHole && !bSwings && Him.Z < -10.0 && DarkFor < 0.f && LastStep <= EStep::Refuge && Breath.CameThrough(-Him.Z - 2.2, -Him.Z - 0.2))
	{
		bStruck = true;
		Sound(TEXT("Struck"), Who->GetPawnViewLocation(), 1.f);
		Fade(0.f, 1.f, 0.12f, true);
		DarkFor = 2.6f;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: one of them hits him at %.1f m, %.0f s after it turned"), -Him.Z, Breath.GetClock());
	}
	if (Breath.CameThrough(-Him.Z - 1.2, -Him.Z - 0.4) && Him.Z < -10.0)
	{
		if (LastPast > 0.5f)
		{
			++Passed;
			Sound(TEXT("BeamPast"), Here(FVector(0.012 * -Him.Z, 0.0, Him.Z + 1.2)), 1.f, FMath::FRandRange(0.92f, 1.05f));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: beam %d goes past him"), Passed);
		}
		LastPast = 0.f;
	}
	LastPast += DeltaSeconds;

	const float Black = DarkFor >= 0.f ? 0.25f : 1.f;
	const double Wind = Breath.GetWind();
	const float Under = static_cast<float>(FMath::SmoothStep(-1.0, 6.0, -Him.Z));                    // 0 up in the crypt
	const float InShaft = bInHole ? 0.6f : 1.f;
	const FVector Mouth = Here(FVector(0.0, 0.0, FMath::Min(0.2, Him.Z + 2.0)));
	Loop(TEXT("Air"), Mouth, Opens > 0.f && Wind > 0.0 ? Black * static_cast<float>(FMath::Clamp(Wind / 2.6, 0.0, 1.2)) * (0.35f + 0.25f * Under) : 0.f);
	Loop(TEXT("Gale"), Mouth, Wind < 0.0 ? Black * InShaft * static_cast<float>(FMath::Clamp(-Wind / 13.0, 0.0, 1.15)) : 0.f, static_cast<float>(0.86 + 0.012 * FMath::Max(-Wind, 0.0)));
	Loop(TEXT("Organ"), Here(FVector(-3.0, 0.0, 7.0)), Black * static_cast<float>(Breath.GetNote()) * (1.f - 0.55f * Under), static_cast<float>(1.0 + 0.006 * FMath::Sin(4.1 * T) * Breath.GetNote()));
	Loop(TEXT("Crypt"), Here(FVector(-2.0, 0.0, 2.0)), Black * 0.5f * (1.f - Under));

	// the strip on his chest
	if (Strip != nullptr)
	{
		const bool bShow = bChecked || LastStep >= EStep::Brick;
		if (Strip->IsVisible() != bShow) { Strip->SetVisibility(bShow); }
		if (bShow)
		{
			const FRotator Yaw(0.0, Who->GetControlRotation().Yaw, 0.0);
			const FVector Chest = Who->GetPawnViewLocation() + Yaw.RotateVector(FVector(34.0, -9.0, -31.0));
			Strip->SetWorldLocation(Chest);
			Bend(Strip, 1.35, Yaw.Yaw);
		}
	}
}

// ------------------------------------------------------------------ every frame
void ATDMissionBackDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr || Who->Interaction == nullptr) { return; }
	BindTo(Who);
	Him = Local(Who->GetActorLocation() - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();

	int32 Tapped = 0, Tapped2 = 0;
	bool bDust = false, bGoodDust = false;
	for (int32 I = 0; I < Holes.Num(); ++I)
	{
		if (Holes[I].bTapped) { (I < Under31 ? Tapped : Tapped2) |= Bits31[I]; }
		if (I < Under31 && Holes[I].bBegun && !Holes[I].bOut) { bDust = true; bGoodDust |= Holes[I].Of == TD::Rope::Stuff::Rock; }
	}
	A31::Input In;
	In.bAtPaper = Him.Z > -1.0 && FVector::Dist2D(Him, FVector::ZeroVector) < 2.4;
	In.bPlate = Opens >= 1.f;
	In.Counts = Counts;
	In.bCount = bCount;
	In.Knocked = Knocked;
	In.Tied = Tied;
	In.Refused = Refused;
	In.bPoint = bPoint;
	In.bPad = bPad;
	In.bChecked = bChecked;
	In.bOnRope = bRope && Him.Z < -1.2;
	In.Depth = FMath::Max(0.0, -Him.Z);
	In.Tapped = Tapped;
	In.bDust = bDust;
	In.bGoodDust = bGoodDust;
	In.Pulled = Pulled;
	In.bAcross = bAcross;
	In.Leaned = Leaned;
	In.bStruck = bStruck;
	In.bInRefuge = bInHole && bHolds;
	In.Passed = Passed;
	In.bBreathOver = Breath.IsOver();
	In.Tapped2 = Tapped2;
	In.bSecond = bSecond;
	In.bBottom = Him.Z < -A31::BottomAt + 0.8;
	In.bBoard = bBoard;
	In.bFree = In.bBottom && !bRope;
	In.bSpoken = Who->Radio != nullptr && Who->Radio->IsTalking();
	const FString Toast = Who->Interaction->GetToast().ToString();
	In.bBusy = Who->Interaction->IsHoldingInteract() || bSwings || (Who->Rigging != nullptr && Who->Rigging->IsRigging()) || (!Toast.IsEmpty() && Toast != LastPrompt);
	if (DarkFor < 0.f && HomeIn <= 0.f)
	{
		const std::vector<A31::Cue> Cues = Logic.Tick(DeltaSeconds, In);
		for (const A31::Cue& Cue : Cues) { Act(Cue, Who); }
	}
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		if (LastStep == EStep::Stone && Ruiz != nullptr) { Ruiz->GoTo(Here(FVector(-0.4, 2.0, 0.0))); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1 step: %s; he at %s, knocked %d, tied %d, tapped %d, pulled %d, leaned %d, wind %.1f"), UTF8_TO_TCHAR(A31::StepName(LastStep)), *Him.ToCompactString(), Knocked, Tied, Tapped, Pulled, Leaned, Breath.GetWind());
	}
	if (bChecks && !bChecked)
	{
		CheckFor += DeltaSeconds;
		if (CheckFor > CheckTakes31) { bChecked = true; Sound(TEXT("Buckle"), Who->GetPawnViewLocation() - FVector(0.0, 0.0, 30.0), 0.8f); }
	}
	if (DarkFor >= 0.f && (DarkFor -= DeltaSeconds) < 0.f)
	{
		DarkFor = -1.f;
		if (bStruck)
		{
			// half a minute earlier: quiet, and he knows now what comes
			bStruck = false;
			Passed = 0;
			Breath.Again();
			for (int32 I : Blows)
			{
				if (!Beams.IsValidIndex(I) || Beams[I] == nullptr) { continue; }
				Beams[I]->SetActorLocationAndRotation(BeamHome[I], FRotator(0.0, GetActorRotation().Yaw, 0.0));
				Beams[I]->SetActorEnableCollision(true);
			}
			OnRopeAt(Who, FVector(1.05, 0.12, -A31::PaperDrops - 0.6), EyeOf(1), FVector(2.4, 0.0, -A31::RefugeAt));
			Logic.Again();
			LastStep = Logic.GetStep();
		}
		if (bFell)
		{
			bFell = false;
			Goes(Who, Rim31, FVector(0.0, 0.0, 0.6));
		}
		Fade(1.f, 0.f, 1.4f, false);
	}
	OpenSpots(Who);
	TickPlate(DeltaSeconds);
	TickStone(DeltaSeconds, Who);
	TickHoles(DeltaSeconds, Who);
	TickTools(DeltaSeconds, Who);
	TickRope(DeltaSeconds, Who);
	TickBeams(DeltaSeconds, Who);
	TickWind(DeltaSeconds, Who);
	TickGrains(DeltaSeconds);
	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: does not go on to the next mission")); }
			else if (!Game->MissionDone(TEXT("M31"), 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionBackDoor::Act(const A31::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	switch (Cue.Kind)
	{
	case A31::CueKind::Say:
	case A31::CueKind::Shout:
	case A31::CueKind::Radio:
		if (Who->Radio != nullptr)
		{
			const bool bRadio = Cue.Kind == A31::CueKind::Radio;
			const bool bOk = bRadio ? Who->Radio->Say(FName(*Text)) : Who->Radio->SayAloud(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), bRadio ? TEXT("radio") : TEXT("aloud"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A31::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A31::CueKind::Checks:
		bChecks = true;
		CheckFor = 0.f;
		if (Ruiz != nullptr) { Ruiz->GoTo(Who->GetActorLocation() + (Ruiz->GetActorLocation() - Who->GetActorLocation()).GetSafeNormal2D() * 85.0 - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight())); }
		break;
	case A31::CueKind::Turns:
	{
		// only what still lies up there can come down
		std::vector<TD::Mission::ShaftBreath::Beam> Loose;
		Blows.Reset();
		static const double After31[] = {9.0, 12.0, 14.5, 18.5, 23.0, 27.5, 33.0};
		for (int32 I = 0; I < Beams.Num(); ++I)
		{
			if (Beams[I] == nullptr || BeamFalls[I] >= 0.f) { continue; }
			TD::Mission::ShaftBreath::Beam B;
			B.Depth = -Local(BeamHome[I]).Z;
			B.After = After31[FMath::Min(Blows.Num(), static_cast<int32>(UE_ARRAY_COUNT(After31)) - 1)];
			Loose.push_back(B);
			Blows.Add(I);
		}
		Breath = TD::Mission::ShaftBreath(Loose, A31::BottomAt);
		Breath.Turn();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1: the mine breathes in; %d beams are loose"), Blows.Num());
		break;
	}
	case A31::CueKind::Finds: WipeFor = 0.f; Sound(TEXT("Wipe"), Soot != nullptr ? Soot->GetActorLocation() : Who->GetPawnViewLocation(), 0.8f); break;
	case A31::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.1 done; %d counts, %d bolts came out, %d beams leaned on"), Counts, Pulled, Leaned);
		Fade(0.f, 1.f, 3.2f, true);
		if (PC != nullptr) { PC->SetIgnoreMoveInput(true); }
		Card(TEXT("THE BACK DOOR\n118 M"));
		HomeIn = 7.f;
		break;
	}
}

// ------------------------------------------------------------------ TD_M31
void ATDMissionBackDoor::Command(const TArray<FString>& Args)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Args.Num() == 0 || Args[0] == TEXT("step"))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m31] step %s, he at %s, knocked %d, tied %d, pulled %d, leaned %d, battery %.0f, wind %.1f, passed %d"), UTF8_TO_TCHAR(A31::StepName(Logic.GetStep())), *Him.ToCompactString(), Knocked, Tied, Pulled, Leaned, Battery,
			Breath.GetWind(), Passed);
		return;
	}
	if (Args[0] == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep To = A31::StepFromName(TCHAR_TO_UTF8(*Args[1]));
		if (To == EStep::Done) { UE_LOG(LogTemp, Display, TEXT("[TD m31] no such step")); return; }
		if (To >= EStep::Stone) { bPlate = true; Opens = 0.98f; }
		if (To >= EStep::Anchors) { bCount = true; Counts = 1; }
		if (To >= EStep::Lip)
		{
			Knocked = 31;
			Tied = A31::GoodAnchors;
			Shown(TombSling, true);
			bPoint = true;
			Rig();
		}
		if (To >= EStep::Brick) { bPad = bChecks = bChecked = true; Shown(Carpet, true); }
		if (To >= EStep::Timbers)
		{
			Holes[1].bTapped = Holes[1].bBegun = Holes[1].bBolt = true;
			Holes[1].Bit.Tick(60.0, true);
			Shown(Bolts[1], true);
			Bolts[1]->Tags.AddUnique(TEXT("TD_Anchor"));
			Bolts[1]->Tags.AddUnique(TEXT("rebelay"));
			bAcross = true;
		}
		if (To > EStep::Timbers) { Shown(Soot, false); }
		if (To <= EStep::Lip) { Goes(Who, Rim31, FVector(0.0, 0.0, 0.4)); }
		else if (To == EStep::Brick || To == EStep::Bolt) { OnRopeAt(Who, FVector(-0.45, -0.18, To == EStep::Brick ? -2.4 : -15.2), Here(Lip), FVector(1.3, 0.1, -16.6)); }
		else
		{
			const double Z = To == EStep::Timbers ? -19.0 : To == EStep::Breath ? -A31::PaperDrops - 0.6 : To == EStep::Refuge ? -A31::RefugeAt - 1.0 : -A31::BottomAt + 6.0;
			OnRopeAt(Who, FVector(1.05, 0.12, Z), EyeOf(1), FVector(2.4, 0.0, Z + 1.2));
			if (To == EStep::Refuge) { SwingTo(Who, InHole, 0.4f); }
		}
		for (const A31::Cue& C : Logic.GoTo(To)) { Act(C, Who); }
		if (To == EStep::Refuge) { A31::Cue Now; Now.Kind = A31::CueKind::Turns; Act(Now, Who); }
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD m31] goto %s"), *Args[1]);
		return;
	}
	if (Args[0] == TEXT("auto"))
	{
		bAuto = true;
		for (int32 I = 1; I < Args.Num(); ++I)
		{
			bQuits |= Args[I] == TEXT("quit");
			bAutoClean |= Args[I] == TEXT("clean");
			bAutoStays |= Args[I] == TEXT("stay");
		}
		static const int32 From31[] = {0, 5, 8, 12, 20, 26, 28, 40, 48, 54, 60, 99};
		AutoStage = From31[static_cast<int32>(Logic.GetStep())];
		AutoClock = AutoWait = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m31] auto from stage %d"), AutoStage);
	}
}

void ATDMissionBackDoor::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m31] shot %d: %s"), AutoShots, What);
	SnapIn = 0.6f;                                                 // once his head is still
}

void ATDMissionBackDoor::AutoLook(ATDCharacter* Who, const FVector& Where) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((Where - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionBackDoor::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	if (SnapIn > 0.f)
	{
		SnapIn -= DeltaSeconds;
		if (SnapIn <= 0.f) { FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true); }
		return;
	}
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f) { return; }
	ATDRopeTestHarness* H = Harness();
	UTDRiggingComponent* RigWork = Who->Rigging;
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: NOT there after %.0f s, stage %d, step %s"), Longest, AutoStage, UTF8_TO_TCHAR(A31::StepName(LastStep))); }
		return true;
	};
	const auto Use = [Who](AActor* Target, const TCHAR* What)
	{
		const bool bShows = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bShows ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bShows ? TEXT("was up") : TEXT("was NOT up"), *Why);
		return bOk;
	};
	const auto WalkTo = [this, Who, DeltaSeconds](const FVector& Feet, double Near, float Longest)
	{
		const FVector To = Here(Feet), From = Who->GetActorLocation();
		const double Left = FVector::Dist2D(From, To);
		if (Left < Near) { return true; }
		if (!To.Equals(AutoGoal, 1.0)) { AutoGoal = To; AutoBest = Left + 10.0; AutoStill = 0.f; }
		AutoStill = Left < AutoBest - 4.0 ? 0.f : AutoStill + DeltaSeconds;
		AutoBest = FMath::Min(AutoBest, Left);
		if (AutoStill > 1.6f) { Who->Jump(); AutoStill = 0.f; }
		if (AutoClock > Longest)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD m31] feet: STUCK at %s, %.0f cm from %s"), *Local(From).ToCompactString(), Left, *Feet.ToCompactString());
			AutoShot(TEXT("stuck"));
			Goes(Who, Feet, Feet + FVector(1.0, 0.0, 1.5));
			return true;
		}
		AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 14.0));
		Who->AddMovementInput((To - From).GetSafeNormal2D(), 1.f);
		return false;
	};
	// looks at it, uses it, waits until it is done
	const auto Do = [this, Who, &Use](ATDMissionSpot* Spot, bool bDone, const TCHAR* What, float After)
	{
		if (bDone) { AutoNext(After); return; }
		if (AutoClock > 24.f) { UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: %s: NOT done, stage %d"), What, AutoStage); AutoNext(0.f); return; }
		if (Who->Interaction->IsHoldingInteract() || bSwings) { AutoWait = 0.2f; return; }
		if (Spot != nullptr) { AutoLook(Who, Spot->GetActorLocation()); }
		if (AutoPlace++ % 2 == 0) { AutoWait = 0.5f; return; }
		Use(Spot, What);
		AutoWait = 0.6f;
	};
	const auto Down = [H](float Seconds) { if (H != nullptr) { H->ScriptRope(TEXT("down"), Seconds); } };
	const auto DownTo = [this, &Down](double Z, float Longest)
	{
		if (Him.Z < Z) { return true; }
		if (AutoClock > Longest) { UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: NOT down to %.0f m after %.0f s, he hangs at %s"), Z, Longest, *Him.ToCompactString()); return true; }
		Down(0.4f);
		AutoWait = 0.3f;
		return false;
	};
	const auto Spot = [](const TArray<TObjectPtr<ATDMissionSpot>>& Of, int32 I) { return Of.IsValidIndex(I) ? Of[I].Get() : nullptr; };
	const int32 Hole = LastStep == EStep::Refuge ? Under31 : AutoStage < 34 && !bAutoClean ? 2 : 1;          // the shaken one first, to see it come out
	switch (AutoStage)
	{
	case 0: if (Until(AutoClock > 3.f, 5.f)) { AutoLook(Who, Here(FVector(0.0, 0.0, 1.0))); AutoNext(1.f); } break;
	case 1: AutoShot(TEXT("the crypt")); AutoNext(0.5f); break;
	case 2: if (AutoPlace == 0) { if (WalkTo(FVector(-3.6, 0.6, 0.0), 40.0, 20.f)) { AutoPlace = 1; AutoClock = 0.f; } } else if (WalkTo(FVector(-1.7, 0.5, 0.0), 25.0, 14.f)) { AutoLook(Who, Here(FVector(0.0, 0.0, 0.3))); AutoNext(5.f); } break;
	case 3: AutoLook(Who, Paper != nullptr ? Paper->GetActorLocation() : Here(FVector::ZeroVector)); AutoShot(TEXT("it stands up")); AutoNext(1.f); break;
	case 4: if (Until(LastStep >= EStep::Plate, 90.f)) { AutoNext(3.f); } break;
	case 5: Do(RingSpot, bPlate, TEXT("the ring"), 1.7f); break;
	case 6: AutoLook(Who, Here(FVector(0.2, 0.0, 0.3))); AutoShot(TEXT("the plate comes up")); AutoNext(3.f); break;
	case 7: if (Until(LastStep >= EStep::Stone, 10.f)) { AutoLook(Who, Here(FVector(0.0, 0.0, -6.0))); AutoNext(0.6f); } break;
	case 8: AutoShot(TEXT("the shaft")); AutoNext(22.f); break;
	case 9:
		// the first count is a bad one, the second good
		if (bCount || AutoClock > 60.f) { if (!bCount) { UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: NOT counted")); } AutoNext(3.f); break; }
		if (!bCounting) { if (StoneSpot != nullptr) { AutoLook(Who, StoneSpot->GetActorLocation()); } if (AutoPlace++ % 2 == 0) { AutoWait = 0.5f; break; } Use(StoneSpot, TEXT("lets a stone go")); AutoWait = 0.1f; break; }
		if (StoneFor > (Counts == 0 && !bAutoClean ? 4.1f : 5.35f)) { Who->Interaction->StopHold(true); AutoWait = Counts == 0 && !bAutoClean ? 6.f : 1.f; }
		break;
	case 10: if (Until(LastStep >= EStep::Anchors, 40.f)) { AutoNext(2.f); } break;
	case 11: AutoStage = 12; break;
	case 12: if (WalkTo(FVector(-0.95, 1.05, 0.0), 24.0, 14.f)) { AutoNext(0.3f); } break;
	case 13: Do(Spot(KnockSpots, 0), (Knocked & A31::Beam) != 0, TEXT("knocks on the beam"), 0.12f); break;
	case 14: AutoShot(TEXT("right in")); AutoNext(4.f); break;
	case 15:
		if (bAutoClean || Refused > 0 || AutoClock > 14.f) { AutoNext(3.f); break; }
		Do(Spot(SlingSpots, 0), Refused > 0, TEXT("a sling round the beam"), 3.f);
		break;
	case 16: if (WalkTo(FVector(-4.75, 1.15, 0.0), 24.0, 16.f)) { Do(Spot(KnockSpots, 3), (Knocked & A31::Pillar) != 0, TEXT("knocks on the pillar"), 3.f); } break;
	case 17: Do(Spot(SlingSpots, 3), (Tied & A31::Pillar) != 0, TEXT("a sling round the pillar"), 1.f); break;
	case 18: if (AutoPlace < 0 || WalkTo(FVector(-4.85, -3.35, 0.0), 24.0, 18.f)) { Do(Spot(KnockSpots, 4), (Knocked & A31::Tomb) != 0, TEXT("knocks on the tomb"), 1.f); } break;
	case 19: Do(Spot(SlingSpots, 4), (Tied & A31::Tomb) != 0, TEXT("a sling round Sir Edmund"), 1.f); break;
	case 20: if (LastStep >= EStep::Lip) { AutoNext(0.5f); break; } if (WalkTo(FVector(-2.0, 0.25, 0.0), 24.0, 18.f)) { Do(PointSpot, bPoint, TEXT("ties the point"), 1.5f); } break;
	case 21: AutoLook(Who, Here(FVector(-3.6, -0.6, 0.3))); AutoShot(TEXT("the point")); AutoNext(1.f); break;
	case 22: if (WalkTo(FVector(-1.55, 0.35, 0.0), 24.0, 14.f)) { Do(PadSpot, bPad, TEXT("the carpet"), 3.f); } break;
	case 23: AutoLook(Who, Ruiz != nullptr ? Ruiz->GetActorLocation() + FVector(0.0, 0.0, 62.0) : Here(Rim31)); AutoShot(TEXT("I never saw you")); AutoNext(1.f); break;
	case 24: if (Until(bChecked, 20.f)) { if (H != nullptr) { H->ScriptRope(TEXT("clip"), 0.f); } AutoNext(1.f); } break;
	case 25:
		if (Him.Z < -1.5 || AutoClock > 24.f) { if (Him.Z >= -1.5) { UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: NOT over the edge, he at %s"), *Him.ToCompactString()); } AutoNext(0.3f); break; }
		AutoLook(Who, Here(FVector(0.4, 0.1, -0.6)));
		Who->AddMovementInput((Here(FVector(0.1, 0.0, 0.0)) - Who->GetActorLocation()).GetSafeNormal2D(), 0.8f);
		Down(0.2f);
		break;
	case 26: if (DownTo(-6.0, 40.f)) { AutoLook(Who, Here(FVector(1.0, 0.3, -7.6))); AutoNext(1.f); } break;
	case 27: AutoShot(TEXT("a hundred and thirty years of brick")); AutoNext(0.3f); break;
	case 28: if (DownTo(Across.Z + 1.2, 60.f)) { AutoLook(Who, Here(FVector(1.3, 0.1, -16.6))); AutoNext(1.f); } break;
	case 29: AutoShot(TEXT("the end of the brick")); AutoNext(0.3f); break;
	case 30: Do(AcrossSpot, bHolds, TEXT("to the far side"), 0.8f); break;
	case 31: if (bAutoClean || Holes[0].bTapped) { AutoNext(2.5f); } else { Do(Spot(TapSpots, 0), false, TEXT("knocks: hollow"), 2.f); } break;
	case 32: Do(Spot(TapSpots, Hole), Holes[Hole].bTapped, TEXT("knocks"), 2.f); break;
	case 33:
		// drills
		if (Holes[Hole].Bit.IsDeepEnough() || AutoClock > 40.f) { if (!Holes[Hole].Bit.IsDeepEnough()) { UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: NOT drilled")); } AutoShot(TEXT("the dust")); AutoNext(1.f); AutoStage = Hole == 2 ? 34 : 36; break; }
		if (!Who->Interaction->IsHoldingInteract()) { AutoLook(Who, Spot(WorkSpots, Hole)->GetActorLocation()); if (AutoPlace++ % 2 == 0) { AutoWait = 0.5f; break; } Use(Spot(WorkSpots, Hole), TEXT("drills")); }
		AutoWait = 0.4f;
		break;
	case 34: Do(Spot(WorkSpots, 2), Holes[2].bBolt || Holes[2].bOut, TEXT("sets the bolt in the shaken rock"), 1.f); break;
	case 35:
		// hangs himself on it
		if (bSwings) { AutoWait = 0.2f; break; }
		if (Pulled > 0 || AutoClock > 40.f) { if (Pulled == 0) { UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: the bad bolt has NOT come out")); } AutoShot(TEXT("it comes out")); bAutoClean = true; AutoNext(9.f); AutoStage = 30; break; }
		if (RigWork != nullptr) { const bool bOk = RigWork->IsRigging() ? RigWork->AdvanceStep() : RigWork->BeginRebelay(EyeOf(2)); UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: bad bolt: %s %s"), bOk ? TEXT("ok") : TEXT("refused"), *RigWork->GetLastProblemText()); }
		AutoWait = 1.2f;
		break;
	case 36: Do(Spot(WorkSpots, 1), Holes[1].bBolt, TEXT("sets the bolt"), 1.f); break;
	case 37:
		if (bSwings) { AutoWait = 0.2f; break; }
		if (bAcross || AutoClock > 60.f) { if (!bAcross) { UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: the rope is NOT across")); } AutoNext(1.f); break; }
		if (RigWork != nullptr) { const bool bOk = RigWork->IsRigging() ? RigWork->AdvanceStep() : RigWork->BeginRebelay(EyeOf(1)); UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: rebelay: %s %s"), bOk ? TEXT("ok") : TEXT("refused"), *RigWork->GetLastProblemText()); }
		AutoWait = 1.2f;
		break;
	case 38: AutoStage = 40; AutoClock = 0.f; break;
	case 40: if (Until(WipeFor >= WipeTakes31 || Logic.HasNought(), 20.f)) { AutoLook(Who, Soot != nullptr ? Soot->GetActorLocation() : EyeOf(1)); AutoNext(3.f); } break;
	case 41: AutoShot(TEXT("nought")); AutoNext(20.f); break;
	case 42: if (DownTo(-24.5, 40.f)) { AutoLook(Who, Here(FVector(0.4, 0.0, -34.0))); AutoNext(1.f); } break;
	case 43: AutoShot(TEXT("they look like something")); AutoNext(0.3f); break;
	case 44: if (DownTo(BeamHome.IsValidIndex(StandsOn) ? Local(BeamHome[StandsOn]).Z - 0.2 : -32.0, 40.f)) { if (bAutoClean && bAutoStays) { AutoNext(0.f); } else { Do(StandSpot, Leaned > 0, TEXT("stands on the beam"), 0.35f); } } break;
	case 45: AutoShot(TEXT("I only leaned on it")); AutoNext(8.f); break;
	case 46: if (DownTo(-A31::PaperDrops - 0.4, 80.f)) { AutoNext(3.f); } break;
	case 47: AutoStage = 48; break;
	case 48: AutoLook(Who, Who->GetPawnViewLocation() + GetActorForwardVector() * 60.0 - FVector(0.0, 0.0, 70.0)); AutoNext(0.8f); break;
	case 49: AutoShot(TEXT("the paper drops")); AutoNext(1.f); break;
	case 50: if (Until(Breath.GetPhase() == EWind::In, 60.f)) { AutoNext(0.5f); } break;
	case 51:
		if (bAutoStays) { if (Until(DarkFor >= 0.f, 40.f)) { bAutoStays = false; AutoNext(5.f); AutoStage = 50; } break; }
		if (DownTo(-A31::RefugeAt - 0.4, 20.f)) { AutoLook(Who, Here(InHole + FVector(0.0, 0.0, 1.2))); AutoNext(0.5f); }
		break;
	case 52: AutoShot(TEXT("the hole in the wall")); AutoNext(0.2f); break;
	case 53: Do(HoleSpot, bInHole && bHolds, TEXT("into the hole"), 1.f); break;
	case 54: AutoLook(Who, Here(FVector(0.7, 0.0, InHole.Z + 2.2))); if (Until(Passed > 0, 20.f)) { AutoShot(TEXT("that was a beam")); AutoNext(6.f); } break;
	case 55: Do(Spot(TapSpots, Under31), Holes[Under31].bTapped, TEXT("knocks in the hole"), 1.f); break;
	case 56:
		if (Holes[Under31].Bit.IsDeepEnough() || AutoClock > 40.f) { AutoNext(1.f); break; }
		if (!Who->Interaction->IsHoldingInteract()) { AutoLook(Who, Spot(WorkSpots, Under31)->GetActorLocation()); if (AutoPlace++ % 2 == 0) { AutoWait = 0.5f; break; } Use(Spot(WorkSpots, Under31), TEXT("drills in the hole")); }
		AutoWait = 0.4f;
		break;
	case 57: Do(Spot(WorkSpots, Under31), Holes[Under31].bBolt, TEXT("sets the second bolt"), 1.f); break;
	case 58: Do(OverSpot, bSecond, TEXT("the rope over it"), 1.f); break;
	case 59: if (Until(LastStep >= EStep::Bottom, 70.f)) { AutoNext(3.f); } break;
	case 60: if (bInHole) { Do(OutSpot, false, TEXT("back onto the rope"), 1.f); } else { AutoNext(1.f); } break;
	case 61: if (DownTo(-96.0, 60.f)) { AutoLook(Who, Here(FVector(1.2, 0.0, -112.0))); AutoNext(1.f); } break;
	case 62: AutoShot(TEXT("these still stand")); AutoNext(0.2f); break;
	case 63: if (Him.Z < -A31::BottomAt + 0.3 || AutoClock > 60.f) { if (Him.Z >= -A31::BottomAt + 0.3) { UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: NOT down, he at %s"), *Him.ToCompactString()); } Down(1.0f); AutoNext(1.5f); } else { Down(0.4f); AutoWait = 0.3f; } break;
	case 64:
		// a hundred and eighteen metres of rope have stretched by three, and all of that has to go through before he can take it off
		if (Who->Rope != nullptr && Who->Rope->IsClippedIn() && Who->Rope->IsWeighted() && AutoClock < 25.f) { Down(0.4f); AutoWait = 0.3f; break; }
		AutoLook(Who, BoardSpot != nullptr ? BoardSpot->GetActorLocation() : Here(FVector(4.0, 0.0, -116.4))); if (H != nullptr) { H->ScriptRope(TEXT("out"), 0.f); } AutoNext(2.f); break;
	case 65: AutoShot(TEXT("a floor, and rails on it")); AutoNext(1.f); break;
	case 66: if (BoardSpot == nullptr || WalkTo(Local(BoardSpot->GetActorLocation()) * FVector(1.0, 1.0, 0.0) + FVector(-0.9, 0.0, -A31::BottomAt), 60.0, 20.f)) { Do(BoardSpot, bBoard, TEXT("reads the board"), 1.f); } break;
	case 67: AutoShot(TEXT("no naked lights")); AutoNext(1.f); break;
	case 68: if (Until(HomeIn > 0.f, 80.f)) { AutoNext(8.f); } break;
	default: AutoStage = 99; AutoClock = 0.f; break;
	case 99: UE_LOG(LogTemp, Display, TEXT("[TD m31] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A31::StepName(LastStep)), AutoShots); AutoNext(4.f); break;
	case 100:
		bAuto = false;
		if (bQuits) { UKismetSystemLibrary::QuitGame(this, Cast<APlayerController>(Who->GetController()), EQuitPreference::Quit, false); }
		break;
	}
}
