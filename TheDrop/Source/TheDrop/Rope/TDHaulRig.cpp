// THE DROP - a 3:1 haul one pair of hands can work. See TDHaulRig.h.
#include "Rope/TDHaulRig.h"

#include "Algo/Reverse.h"

#include "Body/TDColdComponent.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDHeadMotionComponent.h"
#include "Body/TDTiredComponent.h"
#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Mission/TDMissionSpot.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeRay.h"
#include "Rope/TDRopeVisual.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "World/TDBusShift.h"

#define LOCTEXT_NAMESPACE "TDHaulRig"

namespace
{
	using ENews = TD::Rope::HaulNews;
	using EHaul = TD::Rope::HaulState;

	constexpr double HaulRopeCm = 1.1;
	constexpr double HaulHalfCm = 95.0;          // half of the stretcher that touches the ground
	constexpr double HaulEyeCm = 122.0;          // from its middle to the ring its two legs of rope meet in
	constexpr double HaulRailCm = 21.0;
	constexpr double HaulTakeCm = 170.0;         // so near the place he takes the rope when he pulls
	constexpr double HaulLeaveCm = 235.0;        // and so far away it has slipped out of his hands
	constexpr float HaulUpSeconds = 12.f;
	constexpr float HaulUpWait = 3.f;
	constexpr double HaulUpCm = 1700.0;

	FAutoConsoleCommandWithWorldAndArgs HaulCommand(TEXT("TD_Haul"), TEXT("TD_Haul offer | rig | in | strap | auto | up | down: the haul in this level."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDHaulRig> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args.Num() > 0 ? Args[0].ToLower() : FString());
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD haul] nothing to haul with in this level"));
		}));

	bool HaulUsesPad(const APlayerController* PC)
	{
		return PC != nullptr && (PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis) > 0.05f || PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis) > 0.05f
			|| PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Top));
	}
}

ATDHaulRig::ATDHaulRig()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;      // after the bus, his hands and the camera have moved, or the line runs a frame behind his fists
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	const auto Part = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(RootComponent);
		C->SetUsingAbsoluteLocation(true);
		C->SetUsingAbsoluteRotation(true);
		C->SetUsingAbsoluteScale(true);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetVisibility(false);
		return C;
	};
	LoadMesh = Part(TEXT("Load"));
	RunningPulley = Part(TEXT("RunningPulley"));
	ClampMesh = Part(TEXT("Clamp"));
	Empty = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(TEXT("/Game/TheDrop/Props/Rescue/SM_Rescue_Stretcher_Haul.SM_Rescue_Stretcher_Haul")));
	Loaded = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(TEXT("/Game/TheDrop/Props/Rescue/SM_Rescue_Stretcher_HaulLoaded.SM_Rescue_Stretcher_HaulLoaded")));
	Pulley = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(TEXT("/Game/TheDrop/Props/Rescue/SM_Haul_Pulley.SM_Haul_Pulley")));
	Clamp = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(TEXT("/Game/TheDrop/Props/Rescue/SM_Haul_Clamp.SM_Haul_Clamp")));
}

void ATDHaulRig::BeginPlay()
{
	Super::BeginPlay();
	OutOfWall = FVector(OutOfWall.X, OutOfWall.Y, 0.0).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	Ropes = TDRopeVisual::Make(this, TEXT("HaulRopes"));
	RunningPulley->SetStaticMesh(Pulley.LoadSynchronous());
	ClampMesh->SetStaticMesh(Clamp.LoadSynchronous());
	ClampMesh->SetWorldLocationAndRotation(Anchor, OutOfWall.Rotation());
	Fade = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& S = Fade->Attenuation;
	S.bAttenuate = true;
	S.bSpatialize = true;
	S.AttenuationShape = EAttenuationShape::Sphere;
	S.AttenuationShapeExtents = FVector(250.0, 0.0, 0.0);
	S.FalloffDistance = 2600.f;
	S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	if (USoundBase* Loop = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Bus/S_TD_Haul_Scrape.S_TD_Haul_Scrape"), nullptr, LOAD_Quiet | LOAD_NoWarn))
	{
		Scrape = NewObject<UAudioComponent>(this, TEXT("Scrape"));
		Scrape->SetupAttachment(LoadMesh);
		Scrape->bAutoActivate = false;
		Scrape->SetSound(Loop);
		Scrape->AttenuationSettings = Fade;
		Scrape->RegisterComponent();
	}
	static const TCHAR* Ends[] = {TEXT("_Pulley"), TEXT("_Clamp"), TEXT("_Line")};
	Spots.SetNum(3);
	for (TActorIterator<ATDMissionSpot> It(GetWorld()); It; ++It)
	{
		for (int32 I = 0; I < 3; ++I)
		{
			if (It->SpotId == FName(*(RigId.ToString() + Ends[I])))
			{
				Spots[I] = *It;
				It->SetEnabled(false);
				It->OnUsed.AddUObject(this, &ATDHaulRig::HandleSpot);
			}
		}
	}
	ShowGear(false);
	Tail = HandsAt - OutOfWall * 40.0;
	Tail.Z = GroundUnder(HandsAt + FVector(0.0, 0.0, 60.0), HandsAt.Z) + 1.0;
	NextLoad(LoadKg, Line, LineInBus, SnagsM);
	UE_LOG(LogTemp, Display, TEXT("[TD haul] %s: anchor %s, the way %.1f m with %d snags, %d of 3 spots, stretcher %s / %s"), *RigId.ToString(), *Anchor.ToCompactString(), LengthM, SnagsM.Num(),
		(Spots[0] != nullptr) + (Spots[1] != nullptr) + (Spots[2] != nullptr), *GetNameSafe(Empty.LoadSynchronous()), *GetNameSafe(Loaded.LoadSynchronous()));
}

void ATDHaulRig::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	LetGo();
	Super::EndPlay(EndPlayReason);
}

void ATDHaulRig::NextLoad(float InLoadKg, const TArray<FVector>& InLine, int32 InLineInBus, const TArray<float>& InSnagsM)
{
	LoadKg = InLoadKg;
	Line = InLine;
	LineInBus = FMath::Clamp(InLineInBus, 0, Line.Num());
	SnagsM = InSnagsM;
	LineLocal.Reset();
	if (Bus != nullptr)
	{
		const FTransform Then = Bus->GetPlaced();
		for (int32 I = 0; I < LineInBus; ++I) { LineLocal.Add(Then.InverseTransformPositionNoScale(Line[I])); }
	}
	BeginLoad();
}

void ATDHaulRig::BeginLoad()
{
	LengthM = FMath::Max(1.0, (WayLength(CurrentLine()) - StopShortCm) / 100.0);
	TD::Rope::HaulSetup Setup;
	Setup.LoadKg = LoadKg;
	Setup.SlopeDegrees = SlopeDegrees;
	Setup.Friction = Friction;
	Setup.Length = LengthM;
	Setup.Travel = TravelCm / 100.0;
	Setup.Strands = 3;
	Setup.SnagCount = FMath::Min(SnagsM.Num(), 4);
	for (int32 I = 0; I < Setup.SnagCount; ++I) { Setup.Snags[I] = SnagsM[I]; }
	Logic.Begin(Setup);
	WasMoved = 0.0;
	LoadLift = 0.0;
}

// ------------------------------------------------------------------ the way
TArray<FVector> ATDHaulRig::CurrentLine() const
{
	TArray<FVector> Way = Line;
	if (Bus != nullptr)
	{
		const FTransform Is = Bus->GetBus();
		for (int32 I = 0; I < LineLocal.Num() && I < Way.Num(); ++I) { Way[I] = Is.TransformPositionNoScale(LineLocal[I]); }
	}
	return Way;
}

double ATDHaulRig::WayLength(const TArray<FVector>& Way)
{
	double Sum = 0.0;
	for (int32 I = 0; I + 1 < Way.Num(); ++I) { Sum += FVector::Dist(Way[I], Way[I + 1]); }
	return Sum;
}

// The point so many centimetres along; before the start and after the end it goes straight on.
FVector ATDHaulRig::WayAt(const TArray<FVector>& Way, double Cm)
{
	if (Way.Num() < 2)
	{
		return Way.Num() == 1 ? Way[0] : FVector::ZeroVector;
	}
	if (Cm < 0.0)
	{
		return Way[0] + (Way[1] - Way[0]).GetSafeNormal() * Cm;
	}
	double Left = Cm;
	for (int32 I = 0; I + 1 < Way.Num(); ++I)
	{
		const double Long = FVector::Dist(Way[I], Way[I + 1]);
		if (Left <= Long && Long > 0.01)
		{
			return FMath::Lerp(Way[I], Way[I + 1], Left / Long);
		}
		Left -= Long;
	}
	const FVector Last = Way.Last() - Way[Way.Num() - 2];
	return Way.Last() + Last.GetSafeNormal2D() * Left;      // over the end it lies level
}

double ATDHaulRig::AlongCm() const
{
	const bool bThere = Stage == ETDHaulStage::Rigged || Stage == ETDHaulStage::Offered || Stage >= ETDHaulStage::Arrived;
	return (bThere ? 1.0 : FMath::Clamp(Logic.GetMoved() / LengthM, 0.0, 1.0)) * FMath::Max(0.0, WayLength(CurrentLine()) - StopShortCm);
}

FVector ATDHaulRig::GetLoadAt() const
{
	return LoadNow.GetLocation();
}

// It lies on its two ends, and on whatever sticks up between them: over a sill it tips like the real thing.
void ATDHaulRig::PlaceLoad(float DeltaSeconds, bool bAtOnce)
{
	const TArray<FVector> Way = CurrentLine();
	if (Way.Num() < 2)
	{
		return;
	}
	const double At = AlongCm();
	const FVector Head = WayAt(Way, At + HaulHalfCm), Foot = WayAt(Way, At - HaulHalfCm);
	double Lift = 0.0;
	for (int32 I = 1; I < 12; ++I)
	{
		const double U = I / 12.0;
		Lift = FMath::Max(Lift, WayAt(Way, At + HaulHalfCm * (2.0 * U - 1.0)).Z - FMath::Lerp(Foot.Z, Head.Z, U));
	}
	LoadLift = bAtOnce ? Lift : FMath::FInterpTo(LoadLift, Lift, DeltaSeconds, 7.0);
	const FVector Along = (Head - Foot).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	// it bumps over what lies in its way
	const double Rough = 100.0 * Logic.GetMoved();
	const double Shake = FMath::Clamp(LoadSpeed / 12.0, 0.0, 1.0);
	const FVector Bump(0.0, 0.0, Shake * (0.8 * FMath::Sin(Rough * 0.31) + 0.5 * FMath::Sin(Rough * 0.83 + 1.0)));
	const FRotator Turn(FMath::RadiansToDegrees(FMath::Asin(Along.Z)), FMath::RadiansToDegrees(FMath::Atan2(Along.Y, Along.X)), Shake * 1.4 * FMath::Sin(Rough * 0.17));
	const FTransform Wants((Turn.Quaternion() * FRotator(0.0, LoadYaw, 0.0).Quaternion()).GetNormalized(), (Head + Foot) * 0.5 + FVector(0.0, 0.0, LoadLift) + Bump);
	if (bAtOnce)
	{
		LoadNow = Wants;
	}
	else
	{
		const float K = 1.f - FMath::Exp(-9.f * DeltaSeconds);
		LoadNow = FTransform(FQuat::Slerp(LoadNow.GetRotation(), Wants.GetRotation(), K), FMath::Lerp(LoadNow.GetLocation(), Wants.GetLocation(), K));
	}
	LoadMesh->SetWorldLocationAndRotation(LoadNow.GetLocation(), LoadNow.GetRotation());
}

// ------------------------------------------------------------------ stages
void ATDHaulRig::Enter(ETDHaulStage Next)
{
	static const TCHAR* Names[] = {TEXT("away"), TEXT("at the wall"), TEXT("rigged"), TEXT("empty, beside the casualty"), TEXT("loaded"), TEXT("arrived"), TEXT("going up"), TEXT("up"), TEXT("an empty one comes down")};
	Stage = Next;
	UE_LOG(LogTemp, Display, TEXT("[TD haul] %s: %s"), *RigId.ToString(), Names[static_cast<int32>(Next)]);
	const bool bFull = Stage == ETDHaulStage::Loaded || Stage == ETDHaulStage::Arrived || Stage == ETDHaulStage::Rising;
	const bool bThere = Stage != ETDHaulStage::Away && Stage != ETDHaulStage::Up;
	if (bThere) { LoadMesh->SetStaticMesh(bFull ? Loaded.LoadSynchronous() : Empty.LoadSynchronous()); }
	LoadMesh->SetVisibility(bThere);
	if (Stage != ETDHaulStage::Loaded) { LetGo(); }
	if (bThere && Stage != ETDHaulStage::Arrived && Stage != ETDHaulStage::Rising && Stage != ETDHaulStage::Coming) { PlaceLoad(0.f, true); }
	SlackIn = 0.f;
}

void ATDHaulRig::ShowGear(bool bShow) const
{
	const FName Tag(*(RigId.ToString() + TEXT("_Gear")));
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(Tag)) { It->SetActorHiddenInGame(!bShow); It->SetActorEnableCollision(bShow); }
	}
}

void ATDHaulRig::Offer()
{
	if (Stage != ETDHaulStage::Away)
	{
		return;
	}
	Enter(ETDHaulStage::Offered);
	ShowGear(true);
	int32 There = 0;
	for (ATDMissionSpot* Spot : Spots)
	{
		if (Spot != nullptr) { Spot->SetEnabled(true); ++There; }
	}
	if (There == 0)
	{
		ClampMesh->SetVisibility(true);
		RunningPulley->SetVisibility(true);
		Enter(ETDHaulStage::Rigged);
		OnRigged.Broadcast(this);
	}
}

int32 ATDHaulRig::GetSpotsLeft() const
{
	int32 Left = 0;
	for (const ATDMissionSpot* Spot : Spots) { Left += Spot != nullptr && !Spot->WasUsed() ? 1 : 0; }
	return Left;
}

void ATDHaulRig::HandleSpot(ATDMissionSpot* Spot)
{
	Play(TEXT("S_TD_Haul_Clamp"), Spot->GetActorLocation(), 0.8f, FMath::FRandRange(0.94f, 1.06f));
	if (Spot == Spots[1]) { ClampMesh->SetVisibility(true); }
	if (Stage == ETDHaulStage::Offered && GetSpotsLeft() == 0)
	{
		ClampMesh->SetVisibility(true);
		Enter(ETDHaulStage::Rigged);
		OnRigged.Broadcast(this);
	}
}

void ATDHaulRig::TakeIn()
{
	if (Stage == ETDHaulStage::Rigged)
	{
		BeginLoad();
		Enter(ETDHaulStage::Inside);
	}
}

void ATDHaulRig::StrapIn()
{
	if (Stage == ETDHaulStage::Inside)
	{
		Enter(ETDHaulStage::Loaded);
		Play(TEXT("S_TD_Haul_Clamp"), GetLoadAt(), 0.7f, 1.15f);
	}
}

void ATDHaulRig::WinchUp(bool bAnotherComes)
{
	if (Stage == ETDHaulStage::Arrived)
	{
		bAnother = bAnotherComes;
		WinchFor = 0.f;
		WinchFrom = LoadNow.GetLocation();
		WinchYaw = LoadNow.Rotator().Yaw;
		Enter(ETDHaulStage::Rising);
		Play(TEXT("S_TD_Haul_Stroke_02"), WinchFrom, 0.9f, 0.8f);
	}
}

void ATDHaulRig::TickWinch(float DeltaSeconds)
{
	WinchFor += DeltaSeconds;
	if (Stage == ETDHaulStage::Up)
	{
		if (WinchFor > HaulUpWait && bAnother)
		{
			WinchFor = 0.f;
			Enter(ETDHaulStage::Coming);
		}
		return;
	}
	const bool bRises = Stage == ETDHaulStage::Rising;
	const float U = FMath::Clamp(WinchFor / (bRises ? HaulUpSeconds : HaulUpSeconds * 0.75f), 0.f, 1.f);
	// it leaves the ground slowly, and an empty one is set down slowly
	const double High = HaulUpCm * (bRises ? FMath::Pow(U, 1.55f) : FMath::Pow(1.f - U, 1.7f));
	const double Free = FMath::Clamp(High / 90.0, 0.0, 1.0);
	const FVector Swing = FVector(FMath::Sin(WinchFor * 1.15), FMath::Cos(WinchFor * 0.93), 0.0) * (7.0 * Free);
	const FRotator Level(FMath::Lerp(static_cast<double>(LoadNow.Rotator().Pitch), 0.0, FMath::Clamp(DeltaSeconds * 2.0, 0.0, 1.0)), WinchYaw + 9.0 * Free * FMath::Sin(WinchFor * 0.41), 1.6 * Free * FMath::Sin(WinchFor * 1.3));
	LoadNow = FTransform(Level.Quaternion(), WinchFrom + Swing + FVector(0.0, 0.0, High));
	LoadMesh->SetWorldLocationAndRotation(LoadNow.GetLocation(), LoadNow.GetRotation());
	if (U < 1.f)
	{
		return;
	}
	if (bRises)
	{
		WinchFor = 0.f;
		Enter(ETDHaulStage::Up);
		OnUp.Broadcast(this);
	}
	else
	{
		Enter(ETDHaulStage::Rigged);
		Play(TEXT("S_TD_Rock_Knock_02"), GetLoadAt(), 0.45f, 1.5f);
		OnBack.Broadcast(this);
	}
}

// ------------------------------------------------------------------ hands
void ATDHaulRig::LetGo()
{
	bAtRope = false;
	bPulls = false;
	if (ATDCharacter* Who = Hauler.Get())
	{
		if (Who->Hands != nullptr) { Who->Hands->bHauling = false; Who->Hands->HaulPull = 0.f; Who->Hands->HaulWork = 0.f; }
		if (Who->HeadMotion != nullptr && Nod > 0.f) { Who->HeadMotion->SetTremor(FRotator::ZeroRotator, FVector2D::ZeroVector); }
	}
	Nod = 0.f;
	Hauler = nullptr;
}

void ATDHaulRig::TickHands(float DeltaSeconds, ATDCharacter* Who)
{
	const APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
	const double Away = Who != nullptr ? FVector::Dist2D(Who->GetActorLocation(), HandsAt) : 1.0e6;
	const bool bNear = Who != nullptr && FMath::Abs(Who->GetActorLocation().Z - HandsAt.Z) < 190.0 && (Who->Rope == nullptr || !Who->Rope->IsClippedIn());
	const bool bOther = Who != nullptr && Who->Interaction != nullptr && (Who->Interaction->IsHoldingInteract() || (!bAtRope && Who->Interaction->GetFocus() != nullptr));
	const bool bWants = PC != nullptr && (PC->IsInputKeyDown(EKeys::E) || PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis) > 0.3f);
	if (bAtRope && (!bNear || Away > HaulLeaveCm))
	{
		LetGo();
	}
	if (!bAtRope && bNear && Away < HaulTakeCm && !bOther && (bWants || bAuto))
	{
		bAtRope = true;
		Hauler = Who;
	}

	TD::Rope::HaulInput In;
	In.Helpers = Helpers;
	if (bNear && Away < HaulTakeCm && Who->Interaction != nullptr) { Who->Interaction->TakeKeys(); }
	if (bAtRope)
	{
		// what his arms give: a man out of breath pulls with half of it, cold fingers slip; never so little that he cannot do it when he has rested
		const float Breath = Who->Tired != nullptr ? Who->Tired->GetBreathing() : 0.f;
		const float Fingers = Who->Cold != nullptr ? FMath::GetMappedRangeValueClamped(FVector2D(1.0, 2.75), FVector2D(1.0, 0.82), Who->Cold->GetHandTime()) : 1.f;
		In.Strength = (1.0 - 0.55 * Breath) * Fingers;
		In.bPull = bWants;
		In.bSetBack = PC != nullptr && (PC->IsInputKeyDown(EKeys::R) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Top));
		In.bLower = !bWants && PC != nullptr && (PC->IsInputKeyDown(EKeys::Q) || PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis) > 0.3f);
		if (bAuto)
		{
			AutoRest -= DeltaSeconds;
			if (Logic.GetState() == EHaul::TooHeavy) { AutoRest = 6.f; }
			const bool bBack = Logic.GetState() == EHaul::AtTheAnchor || Logic.GetState() == EHaul::SettingBack;
			const bool bDown = Logic.GetState() == EHaul::Caught || (Logic.GetState() == EHaul::Lowering && AutoRest > 0.f);
			if (Logic.GetState() == EHaul::Caught) { AutoRest = 1.4f; }
			In.bSetBack = bBack;
			In.bLower = bDown;
			In.bPull = !bBack && !bDown && AutoRest <= 0.f;
		}
	}
	Logic.Tick(DeltaSeconds, In);
	bPulls = In.bPull;
	TellNews();
	if (Stage != ETDHaulStage::Loaded)
	{
		return;       // it has arrived
	}

	LoadSpeed = FMath::FInterpTo(LoadSpeed, static_cast<float>(FMath::Abs(Logic.GetMoved() - WasMoved) * 100.0 / FMath::Max(DeltaSeconds, 0.001f)), DeltaSeconds, 8.f);
	WasMoved = Logic.GetMoved();
	if (Scrape != nullptr)
	{
		const float Loud = FMath::Clamp(LoadSpeed / 14.f, 0.f, 1.f);
		if (Loud > 0.03f && !Scrape->IsPlaying()) { Scrape->Play(FMath::FRandRange(0.f, 2.f)); }
		else if (Loud <= 0.02f && Scrape->IsPlaying()) { Scrape->Stop(); }
		Scrape->SetVolumeMultiplier(FMath::Max(0.01f, Loud));
		Scrape->SetPitchMultiplier(0.85f + 0.25f * Loud);
	}
	if (!bAtRope)
	{
		return;
	}
	const float Stroke = static_cast<float>(Logic.GetStroke());
	if (Who->Hands != nullptr)
	{
		Who->Hands->bHauling = true;
		Who->Hands->HaulFrom = RunningPulley->GetComponentLocation();
		Who->Hands->HaulPull = Stroke;
		const bool bWorks = Logic.GetState() == EHaul::Pulling || Logic.GetState() == EHaul::Caught || Logic.GetState() == EHaul::TooHeavy;
		Who->Hands->HaulWork = bWorks ? 0.75f : 0.12f;
	}
	if (Who->HeadMotion != nullptr)
	{
		// he leans back into it: the head goes back and up a little with every stroke
		const float Lean = FMath::Sin(UE_PI * FMath::Clamp(Stroke, 0.f, 1.f));
		Nod = FMath::FInterpTo(Nod, Lean, DeltaSeconds, 9.f);
		Who->HeadMotion->SetTremor(FRotator(1.3f * Nod, 0.f, -0.5f * Nod), FVector2D(-0.6f * Nod, -1.4f * Nod));
	}
	LineIn -= DeltaSeconds;
	if (LineIn <= 0.f && Who->Interaction != nullptr)
	{
		LineIn = 0.2f;
		Who->Interaction->ShowToast(GetLine(HaulUsesPad(PC)), 0.7f);
	}
}

FText ATDHaulRig::GetLine(bool bPad) const
{
	const FText ToGo = FText::Format(LOCTEXT("ToGo", "{0} m to go"), FText::AsNumber(GetToGoM(), &FNumberFormattingOptions().SetMinimumFractionalDigits(1).SetMaximumFractionalDigits(1)));
	switch (Logic.GetState())
	{
	case EHaul::AtTheAnchor: return bPad ? LOCTEXT("BackPad", "Set the pulley back: Y") : LOCTEXT("Back", "Set the pulley back: R");
	case EHaul::Caught: return bPad ? LOCTEXT("CaughtPad", "Caught. Let it down a little: LT") : LOCTEXT("Caught", "Caught. Let it down a little: Q");
	case EHaul::TooHeavy: return LOCTEXT("TooHeavy", "Too heavy. Get your breath");
	case EHaul::SettingBack: return LOCTEXT("SettingBack", "The clamp holds it. The pulley goes back down the rope");
	case EHaul::Lowering: return FText::Format(LOCTEXT("Lowering", "Letting it down. {0}"), ToGo);
	case EHaul::Holding: return FText::Format(bPad ? LOCTEXT("HoldingPad", "RT to pull. {0}") : LOCTEXT("Holding", "Hold E to pull. {0}"), ToGo);
	default: return ToGo;
	}
}

void ATDHaulRig::TellNews()
{
	ENews News;
	while (Logic.TakeNews(News))
	{
		switch (News)
		{
		case ENews::Stroke:
		{
			static const TCHAR* Strokes[] = {TEXT("S_TD_Haul_Stroke_01"), TEXT("S_TD_Haul_Stroke_02"), TEXT("S_TD_Haul_Stroke_03")};
			Play(Strokes[FMath::RandHelper(3)], RunningPulley->GetComponentLocation(), 0.75f, FMath::FRandRange(0.94f, 1.06f));
			break;
		}
		case ENews::ClampHolds: Play(TEXT("S_TD_Haul_Clamp"), Anchor, 0.55f, FMath::FRandRange(0.95f, 1.06f)); break;
		case ENews::AtTheAnchor: Play(TEXT("S_TD_Haul_Clamp"), Anchor, 0.9f, 0.85f); break;
		case ENews::SetBack: Play(TEXT("S_TD_Haul_Clamp"), RunningPulley->GetComponentLocation(), 0.7f, 1.2f); break;
		case ENews::Caught:
			Play(TEXT("S_TD_Haul_Caught"), GetLoadAt(), 1.f);
			UE_LOG(LogTemp, Display, TEXT("[TD haul] caught at %.1f m"), Logic.GetMoved());
			OnCaught.Broadcast(this);
			break;
		case ENews::Free: Play(TEXT("S_TD_Haul_Caught"), GetLoadAt(), 0.45f, 1.25f); break;
		case ENews::Slips:
			Play(TEXT("S_TD_Haul_Slip"), Anchor, 1.f);
			UE_LOG(LogTemp, Display, TEXT("[TD haul] the clamp slips"));
			OnSlip.Broadcast(this);
			break;
		case ENews::Arrived:
			if (Scrape != nullptr) { Scrape->Stop(); }
			LoadSpeed = 0.f;
			Enter(ETDHaulStage::Arrived);
			OnArrived.Broadcast(this);
			return;
		}
	}
}

// ------------------------------------------------------------------ ropes
double ATDHaulRig::GroundUnder(const FVector& At, double Fallback) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDHaulGround), true, this);
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0)) { Q.AddIgnoredActor(Player); }
	FHitResult Hit;
	return TDRopeRay::Meets(GetWorld(), Hit, At, At - FVector(0.0, 0.0, 260.0), Q) ? Hit.ImpactPoint.Z : Fallback;
}

// A rope under load goes straight, and over whatever sticks up into the straight line.
TArray<FVector> ATDHaulRig::TautWay(const FVector& From, const TArray<FVector>& Way, double FromCm) const
{
	const FVector Flat = (Anchor - From) * FVector(1.0, 1.0, 0.0);
	const double Wide = Flat.Size();
	TArray<FVector2D> Hull;      // how far on, how high
	const auto Add = [&Hull](const FVector2D& P)
	{
		while (Hull.Num() >= 2)
		{
			const FVector2D A = Hull[Hull.Num() - 2], B = Hull.Last();
			if ((B.X - A.X) * (P.Y - A.Y) - (B.Y - A.Y) * (P.X - A.X) < 0.0) { break; }      // B sticks up over the line from A to P
			Hull.Pop(EAllowShrinking::No);
		}
		Hull.Add(P);
	};
	Add(FVector2D(0.0, From.Z));
	const double Long = WayLength(Way);
	for (double Cm = FromCm; Cm < Long && Wide > 1.0; Cm += 20.0)
	{
		const FVector P = WayAt(Way, Cm);
		const double On = ((P - From) | Flat) / Wide;
		if (On > Hull.Last().X + 1.0 && On < Wide - 5.0) { Add(FVector2D(On, P.Z + 4.0)); }
	}
	Add(FVector2D(Wide, Anchor.Z));
	TArray<FVector> Out;
	for (const FVector2D& H : Hull)
	{
		FVector P = From + Flat * (Wide > 1.0 ? H.X / Wide : 0.0);
		P.Z = H.Y;
		Out.Add(P);
	}
	return Out;
}

void ATDHaulRig::DrawRopes(ATDCharacter* Who)
{
	TArray<FTransform> Pieces;
	const bool bLine = Stage >= ETDHaulStage::Rigged && Stage <= ETDHaulStage::Arrived;
	const FTransform& L = LoadNow;
	const auto OnLoad = [&L](double X, double Y, double Z) { return L.TransformPositionNoScale(FVector(X, Y, Z)); };
	if (bLine)
	{
		// two short legs from the head end to a ring, and from there to the wall
		const FVector Eye = OnLoad(HaulEyeCm, 0.0, HaulRailCm + 6.0);
		TDRopeVisual::AddRope({OnLoad(94.0, -20.0, HaulRailCm), Eye}, HaulRopeCm, Pieces);
		TDRopeVisual::AddRope({OnLoad(94.0, 20.0, HaulRailCm), Eye}, HaulRopeCm, Pieces);
		const TArray<FVector> Way = CurrentLine();
		const double At = AlongCm();
		const TArray<FVector> Main = TautWay(Eye, Way, At + HaulEyeCm);
		TDRopeVisual::AddKnot(Eye, (Main.Num() > 1 ? Main[1] : Anchor) - Eye, HaulRopeCm, Pieces);
		TDRopeVisual::AddRope(Main, HaulRopeCm, Pieces);

		// the running pulley bites on it, so far down from the wall as there is still rope to pull
		TArray<FVector> Back = Main;
		Algo::Reverse(Back);
		const double Down = FMath::Clamp((TravelCm / 100.0 - Logic.GetUsed()) * 100.0, 35.0, FMath::Max(36.0, WayLength(Back) - 30.0));
		const FVector P = WayAt(Back, Down), Toward = (WayAt(Back, Down - 12.0) - P).GetSafeNormal(UE_SMALL_NUMBER, -OutOfWall);
		const FVector Side = FVector::CrossProduct(FVector::UpVector, Toward).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
		const FVector Sheave = P + Side * 6.0 - FVector(0.0, 0.0, 3.0);
		RunningPulley->SetVisibility(true);
		RunningPulley->SetWorldLocationAndRotation(Sheave, FRotationMatrix::MakeFromXZ(Toward, FVector::UpVector).ToQuat());
		TDRopeVisual::AddRope({Anchor + Side * 3.0 - FVector(0.0, 0.0, 3.5), Sheave + Side * 2.6}, HaulRopeCm, Pieces);

		// and out of it to his hands, or down to the ground
		FVector Near, Far;
		const FVector Out = Sheave + FVector(0.0, 0.0, -2.6);
		if (bAtRope && Who != nullptr && Who->Hands != nullptr && Who->Hands->GetFist(true, Near) && Who->Hands->GetFist(false, Far))
		{
			// out of the second fist it bends over and falls to the loops at his feet: straight pieces with a corner between them looked like a pipe
			const FVector Leaves = (Far - Near).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
			const FVector Over = Far + Leaves.GetSafeNormal2D(UE_SMALL_NUMBER, FVector::RightVector) * 9.0 - FVector(0.0, 0.0, 20.0);
			const FVector Home = (Tail - Over).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::RightVector);
			FVector Lies = Over + Home * 16.0;
			Lies.Z = GroundUnder(Lies, HandsAt.Z) + 1.0;
			TArray<FVector> Falls = {Out, Near, Far};
			const auto Bend = [&Falls](const FVector& A, const FVector& From, const FVector& B, const FVector& To)
			{
				for (int32 K = 1; K <= 8; ++K) { Falls.Add(FMath::CubicInterp(A, From, B, To, K / 8.0)); }
			};
			Bend(Far, Leaves * 24.0, Over, FVector(0.0, 0.0, -24.0));
			Bend(Over, FVector(0.0, 0.0, 1.2 * (Lies.Z - Over.Z)), Lies, Home * 40.0);
			Falls.Add(FVector(Tail.X, Tail.Y, Tail.Z) - Home * 14.0);
			TDRopeVisual::AddRope(Falls, HaulRopeCm, Pieces);
			SlackIn = 0.f;
		}
		else
		{
			if (SlackIn <= 0.f || SlackWay.Num() == 0)
			{
				SlackIn = 0.25f;
				SlackWay.Reset();
				constexpr int32 Steps = 14;
				for (int32 I = 0; I <= Steps; ++I)
				{
					const double U = static_cast<double>(I) / Steps;
					FVector S = FMath::Lerp(Out, Tail, U) + Side * (6.0 * FMath::Sin(U * 5.0));
					S.Z -= 150.0 * U * (1.0 - U) + 30.0 * FMath::Sin(UE_DOUBLE_PI * FMath::Min(1.0, U * 2.0));
					S.Z = I == 0 ? Out.Z : FMath::Max(S.Z, GroundUnder(FVector(S.X, S.Y, FMath::Max(Out.Z, Tail.Z + 60.0)), Tail.Z) + 1.0);
					SlackWay.Add(S);
				}
			}
			TDRopeVisual::AddRope(SlackWay, HaulRopeCm, Pieces);
		}
		// what he has pulled in lies in loops at his feet
		TArray<FVector> Coil;
		const double Pulled = 3.0 * Logic.GetMoved();
		const int32 Turns = FMath::Clamp(1 + FMath::FloorToInt32(Pulled / 4.0), 1, 7);
		for (int32 I = 0; I <= Turns * 12; ++I)
		{
			const double A = UE_DOUBLE_PI * I / 6.0;
			const int32 T = I / 12;
			Coil.Add(Tail + FVector((21.0 + 5.0 * FMath::Sin(T * 2.3)) * FMath::Cos(A) + 5.0 * FMath::Sin(T * 1.7), (15.0 + 4.0 * FMath::Cos(T * 1.9)) * FMath::Sin(A) + 4.0 * FMath::Cos(T * 2.9), 0.55 * T + 0.3 * FMath::Sin(3.0 * A)));
		}
		TDRopeVisual::AddRope(Coil, HaulRopeCm, Pieces);
	}
	else
	{
		RunningPulley->SetVisibility(false);
	}
	if (Stage == ETDHaulStage::Rising || Stage == ETDHaulStage::Coming)
	{
		// four legs to a ring over it, and the rope up into the dark
		const FVector Ring = OnLoad(0.0, 0.0, 118.0);
		for (const double X : {-72.0, 72.0})
		{
			for (const double Y : {-26.0, 26.0}) { TDRopeVisual::AddRope({OnLoad(X, Y, HaulRailCm), Ring}, 0.9, Pieces); }
		}
		TDRopeVisual::AddKnot(Ring, FVector::UpVector, HaulRopeCm, Pieces);
		TDRopeVisual::AddRope({Ring, FVector(WinchFrom.X, WinchFrom.Y, WinchFrom.Z + 5200.0)}, HaulRopeCm, Pieces);
	}
	TDRopeVisual::Show(Ropes, Pieces);
}

void ATDHaulRig::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Stage == ETDHaulStage::Away)
	{
		return;
	}
	ATDCharacter* Who = Cast<ATDCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
	SlackIn -= DeltaSeconds;
	if (Stage == ETDHaulStage::Loaded)
	{
		if (!bTold && Who != nullptr && Who->Interaction != nullptr && FVector::Dist(Who->GetActorLocation(), HandsAt) < 330.0)
		{
			bTold = true;
			LineIn = 5.f;
			Who->Interaction->ShowToast(HaulUsesPad(Cast<APlayerController>(Who->GetController())) ? LOCTEXT("HowPad", "RT to pull. Y sets the pulley back, LT lets it down")
				: LOCTEXT("How", "Hold E to pull. R sets the pulley back, Q lets it down"), 5.f);
		}
		TickHands(DeltaSeconds, Who);
	}
	if (Stage == ETDHaulStage::Rising || Stage == ETDHaulStage::Up || Stage == ETDHaulStage::Coming)
	{
		TickWinch(DeltaSeconds);
	}
	else
	{
		PlaceLoad(DeltaSeconds, Stage != ETDHaulStage::Loaded && Stage != ETDHaulStage::Arrived);
	}
	DrawRopes(Who);
}

void ATDHaulRig::Play(const TCHAR* Name, const FVector& At, float Loud, float Pitch)
{
	if (USoundBase* S = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/Bus/%s.%s"), Name, Name), nullptr, LOAD_Quiet | LOAD_NoWarn))
	{
		UGameplayStatics::PlaySoundAtLocation(this, S, At, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fade);
	}
}

void ATDHaulRig::Command(const FString& What)
{
	if (What == TEXT("offer")) { Offer(); }
	else if (What == TEXT("rig"))
	{
		Offer();
		for (ATDMissionSpot* Spot : Spots) { if (Spot != nullptr && !Spot->WasUsed()) { Spot->Interact(nullptr); } }
	}
	else if (What == TEXT("in")) { TakeIn(); }
	else if (What == TEXT("strap")) { StrapIn(); }
	else if (What == TEXT("auto")) { bAuto = !bAuto; }
	else if (What == TEXT("up")) { WinchUp(true); }
	else if (What == TEXT("down")) { Stage = ETDHaulStage::Up; bAnother = true; WinchFor = 100.f; }
	UE_LOG(LogTemp, Display, TEXT("[TD haul] stage %d, %.2f of %.1f m, %.2f m of the travel used, %.0f N on the slope, %.0f N in his hands%s%s; the load at %s"), static_cast<int32>(Stage), Logic.GetMoved(), LengthM,
		Logic.GetUsed(), Logic.GetWeight(), Logic.GetHandForce(), bAtRope ? TEXT(", he has the rope") : TEXT(""), bAuto ? TEXT(", by itself") : TEXT(""), *GetLoadAt().ToCompactString());
}

#undef LOCTEXT_NAMESPACE
