// THE DROP - mission 2.5 in a level. See TDMissionBadAir.h.
#include "Mission/TDMissionBadAir.h"

#include "Animation/AnimSequence.h"
#include "Body/TDGasMonitorComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SplineMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Mission/TDPlan.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"

namespace
{
	namespace A25 = TD::Mission::BadAir;

	FAutoConsoleCommandWithWorldAndArgs CommandM25(TEXT("TD_M25"), TEXT("Mission 2.5: TD_M25 step | goto <step> | auto [quit] [from <stage>] | air <m>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionBadAir> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m25] no mission 2.5 in this level"));
		}));

	constexpr double PointsApart = 0.25;         // m
	constexpr double FallsAt25 = 26.0;           // m along the drift: the third bolt
	constexpr double StandsAt25 = 15.0;          // where he is when it goes on from there
	constexpr float HerTime = 150.f;             // s
	constexpr double HeadAt25 = 1.05;            // m from her hips to her head
	constexpr double HimFromHer = 1.75;          // m, he goes backwards before her
	constexpr double PullSpeed = 0.40;           // m/s, about sixty kilos and what she carries, over sleepers
	constexpr double FanGives = 0.42;            // m3/s
	constexpr double LevelAtFirst = 1.35;        // m over the deepest point
}

ATDMissionBadAir::ATDMissionBadAir()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;                  // after his own step: while he pulls, the drift says where he is
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void ATDMissionBadAir::BeginPlay()
{
	Super::BeginPlay();
	Fade = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fade->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(240.0, 0.0, 0.0);
	A.FalloffDistance = 5200.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;

	Deepest = Way.Num() > 0 ? Way[0].Z : 0.0;
	for (const FVector& P : Way) { Deepest = FMath::Min(Deepest, P.Z); }
	TD::World::DampPlan Plan;
	for (int32 I = 0; I < Way.Num(); ++I) { Plan.Floor.push_back({I * PointsApart, Way[I].Z - Deepest}); }
	Plan.Level = LevelAtFirst;
	Air.Begin(Plan);
	Lungs.Begin(TD::Body::LungsPlan());

	TArray<ATDMissionSpot*> All = {WedgeSpot.Get(), ShutSpot.Get(), PullSpot.Get(), FanSpot.Get(), FanPlaceSpot.Get(), SwitchSpot.Get(), DuctSpot.Get(), DuctEndSpot.Get(), FarDoorSpot.Get(), BoxSpot.Get(), WinzeSpot.Get()};
	for (const TArray<TObjectPtr<ATDMissionSpot>>* Some : {&ReadSpots, &BoltSpots, &StubSpots})
	{
		for (const TObjectPtr<ATDMissionSpot>& S : *Some) { All.Add(S.Get()); }
	}
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionBadAir::HandleSpot);
	}
	if (PullSpot != nullptr)
	{
		PullSpot->bHoldsOn = true;
		PullSpot->OnHoldProgress.AddUObject(this, &ATDMissionBadAir::HandleHold);
		PullSpot->OnHoldCancelled.AddUObject(this, &ATDMissionBadAir::HandleHoldOff);
	}
	if (Door != nullptr) { DoorWas = Door->GetActorRotation().Yaw; }
	if (FarDoor != nullptr) { FarWas = FarDoor->GetActorRotation().Yaw; }
	Shown(DuctEnd, false);

	// the duct, piece by piece along the drift: flat until the fan runs
	const int32 Pieces = DuctFlat != nullptr ? FMath::RoundToInt((DuctTo - FanAt - 0.6f) / 1.9f) : 0;
	for (int32 I = 0; I < Pieces; ++I) { FlatParts.Add(Length(DuctFlat)); FullParts.Add(Length(DuctFull != nullptr ? DuctFull : DuctFlat)); }
	for (int32 I = 0; I < Pieces; ++I) { LayLength(FlatParts[I], I, 0.05); LayLength(FullParts[I], I, 0.0); }   // flat it lies as it fell, blown up it straightens
	if (DuctGoing != nullptr) { Going = Length(DuctGoing); }
	if (DuctNeck != nullptr && DuctNeckFlat != nullptr)
	{
		Neck = NewObject<UStaticMeshComponent>(this);
		Neck->SetMobility(EComponentMobility::Movable);
		Neck->SetupAttachment(RootComponent);
		Neck->SetStaticMesh(DuctNeckFlat);
		Neck->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Neck->SetVisibility(false);
		Neck->RegisterComponent();
	}
	if (const UStaticMeshComponent* End = DuctEnd != nullptr ? DuctEnd->FindComponentByClass<UStaticMeshComponent>() : nullptr) { DuctEndFull = End->GetStaticMesh(); }
	UStaticMesh* Ball = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	for (int32 I = 0; I < Stubs.Num(); ++I)
	{
		Flames.Add(FFlame());
		UStaticMeshComponent* Shape = NewObject<UStaticMeshComponent>(this);
		Shape->SetupAttachment(RootComponent);
		Shape->SetStaticMesh(Ball);
		if (FlameGlow != nullptr) { Shape->SetMaterial(0, FlameGlow); }
		Shape->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Shape->SetCastShadow(false);
		Shape->RegisterComponent();
		Shape->SetVisibility(false);
		FlameShapes.Add(Shape);
		UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
		Light->SetupAttachment(RootComponent);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetAttenuationRadius(420.f);
		Light->SetSourceRadius(0.8f);
		Light->bUseTemperature = true;
		Light->Temperature = 1900.f;
		Light->SetCastShadows(false);
		Light->RegisterComponent();
		Light->SetVisibility(false);
		FlameLights.Add(Light);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5 bad air: Priya %s, %d points of drift, deepest %.2f m, %d pieces of duct, %d stubs, door %s, far door %s, fan %s"), *GetNameSafe(Priya), Way.Num(), Deepest, Pieces, Stubs.Num(),
		*GetNameSafe(Door), *GetNameSafe(FarDoor), *GetNameSafe(Fan));
}

void ATDMissionBadAir::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	A25::Packs Have;
	const UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>();
	const FString Line = Game != nullptr ? Game->RecallAfter(TEXT("Plan_")) : FString();
	if (!Line.IsEmpty())
	{
		namespace P = TD::Mission::Plan;
		const P::Tables T = P::AsWritten(TCHAR_TO_UTF8(*Line));
		const P::Choice C = P::Read(T, TCHAR_TO_UTF8(*Line));
		for (size_t I = 0; I < T.Things.size() && I < C.Has.size(); ++I)
		{
			if (T.Things[I].Id == "Relay") { Have.bRelay = C.Has[I] != P::Carrier::Stays; }
			if (T.Things[I].Id == "Meter") { Have.bMeter = C.Has[I] != P::Carrier::Stays; }
		}
	}
	bMeter = Have.bMeter;
	Logic = A25::Mission(Have);
	for (ATDMissionSpot* Spot : ReadSpots)
	{
		if (Spot != nullptr && !bMeter) { Spot->SpotName = FText::FromString(TEXT("a candle into the gap")); }
	}
	if (Who->HeadLamp != nullptr)
	{
		Who->HeadLamp->SetMode(TD::Gear::LampMode::White);
		Who->HeadLamp->SetDarkestExposure(-0.7f);
	}
	if (Priya != nullptr) { Priya->Follow(TFunction<double(const FVector&)>()); bSheFollows = true; }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5 begins with the player at %s; relay %d, meter %d"), *Who->GetActorLocation().ToCompactString(), Have.bRelay, Have.bMeter);
}

bool ATDMissionBadAir::IsUsingPad() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return It->IsUsingPad(); }
	return false;
}

void ATDMissionBadAir::Shown(AActor* What, bool bThere) const
{
	if (What == nullptr) { return; }
	What->SetActorHiddenInGame(!bThere);
	What->SetActorEnableCollision(bThere);
	TArray<AActor*> On;
	What->GetAttachedActors(On);
	for (AActor* Other : On) { Other->SetActorHiddenInGame(!bThere); }
}

USoundBase* ATDMissionBadAir::Load(const TCHAR* Path)
{
	TObjectPtr<USoundBase>* Known = Heard.Find(Path);
	if (Known == nullptr)
	{
		Known = &Heard.Add(Path, LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/%s.%s"), Path, *FPaths::GetCleanFilename(Path)), nullptr, LOAD_Quiet | LOAD_NoWarn));
		if (*Known == nullptr) { UE_LOG(LogTemp, Warning, TEXT("[TD mission] 2.5: no sound %s"), Path); }
	}
	return *Known;
}

void ATDMissionBadAir::Sound(const TCHAR* Path, const FVector& Where, float Loud, float Pitch)
{
	if (USoundBase* S = Load(Path)) { UGameplayStatics::PlaySoundAtLocation(this, S, Where, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fade); }
}

// ------------------------------------------------------------------ along the drift
FVector ATDMissionBadAir::Forward(double T) const
{
	if (Way.Num() < 2) { return FVector::ForwardVector; }
	const int32 I = FMath::Clamp(FMath::FloorToInt32(T / PointsApart), 0, Way.Num() - 2);
	const FVector A = Way[FMath::Max(I - 1, 0)], B = Way[FMath::Min(I + 2, Way.Num() - 1)];
	return FVector(B.X - A.X, B.Y - A.Y, 0.0).GetSafeNormal();
}

FVector ATDMissionBadAir::Place(double T, double Right, double Up) const
{
	if (Way.Num() < 2) { return FVector::ZeroVector; }
	const double On = FMath::Clamp(T / PointsApart, 0.0, Way.Num() - 1.0);
	const int32 I = FMath::Min(FMath::FloorToInt32(On), Way.Num() - 2);
	const FVector D = Forward(T);
	FVector P = FMath::Lerp(Way[I], Way[I + 1], On - I);
	if (T < 0.0) { P += D * T; }                               // out into the yard
	return P + FVector(-D.Y, D.X, 0.0) * Right + FVector(0.0, 0.0, Up);
}

double ATDMissionBadAir::AlongOf(const FVector& M) const
{
	if (Way.Num() < 2) { return -10.0; }
	double Best = 1.0e9, T = -10.0;
	for (int32 I = 0; I + 1 < Way.Num(); ++I)
	{
		const FVector2D A(Way[I].X, Way[I].Y), B(Way[I + 1].X, Way[I + 1].Y), P(M.X, M.Y);
		const double L = (B - A).SizeSquared();
		const double X = L > 0.0 ? FMath::Clamp(((P - A) | (B - A)) / L, 0.0, 1.0) : 0.0;
		const double D = (A + (B - A) * X - P).SizeSquared();
		if (D < Best) { Best = D; T = (I + X) * PointsApart; }
	}
	if (T < 0.01) { T = (FVector(M.X, M.Y, 0.0) - FVector(Way[0].X, Way[0].Y, 0.0)) | Forward(0.0); }
	return Best < 9.0 || T < 0.0 ? T : -10.0;
}

double ATDMissionBadAir::Over(double WorldZ) const
{
	return (WorldZ - GetActorLocation().Z) / 100.0 - Deepest;
}

// ------------------------------------------------------------------ what he uses
void ATDMissionBadAir::HandleHold(ATDMissionSpot* /*Spot*/, float /*Progress*/)
{
	bPulls = true;
}

void ATDMissionBadAir::HandleHoldOff(ATDMissionSpot* /*Spot*/)
{
	bPulls = false;
}

void ATDMissionBadAir::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr || Spot == PullSpot) { return; }
	const FVector Where = Spot->GetActorLocation();
	const auto Is = [Spot](const TArray<TObjectPtr<ATDMissionSpot>>& Some) { return Some.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; }); };
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5 used: %s"), *Spot->SpotId.ToString());
	if (const int32 I = Is(ReadSpots); I != INDEX_NONE)
	{
		Used.Add(Spot);
		++Read;
		if (Who->Gas != nullptr) { Who->Gas->ShowOxygen(5.f); }
		Sound(TEXT("BadAir/S_TD_BadAir_Click"), Where, 0.6f, I == 0 ? 1.06f : 1.f);
		return;
	}
	if (const int32 I = Is(BoltSpots); I != INDEX_NONE)
	{
		Used.Add(Spot);
		if (I < 2) { Looked = FMath::Max(Looked, I + 1); } else { bLine = true; }
		return;
	}
	if (const int32 I = Is(StubSpots); I != INDEX_NONE)
	{
		if (!Flames.IsValidIndex(I)) { return; }
		Sound(TEXT("BadAir/S_TD_BadAir_Light"), Where, 0.7f, 0.96f + 0.03f * I);
		Flames[I].bBurns = true;
		Flames[I].Dies = 0.55f;
		return;
	}
	if (Spot == WedgeSpot)
	{
		Used.Add(Spot);
		DoorTo = 96.f;
		Sound(TEXT("BadAir/S_TD_BadAir_Wedge"), Where, 0.9f);
		Sound(TEXT("BadAir/S_TD_BadAir_Door"), Where, 0.9f);
	}
	else if (Spot == ShutSpot)
	{
		Used.Add(Spot);
		DoorTo = 0.f;
		Sound(TEXT("BadAir/S_TD_BadAir_Door"), Where, 0.9f, 1.05f);
	}
	else if (Spot == FanSpot) { Used.Add(Spot); bHasFan = true; Shown(Fan, false); }
	else if (Spot == FanPlaceSpot)
	{
		Used.Add(Spot);
		bHasFan = false;
		bFanStands = true;
		StandAt(Fan, FanAt);
		StandAt(DuctEnd, FanAt + 0.6);                                  // what he takes
		Sound(TEXT("BadAir/S_TD_BadAir_Set"), Where, 0.8f);
	}
	else if (Spot == DuctSpot) { Used.Add(Spot); bHasEnd = true; Laid = FanAt + 0.6; Shown(DuctEnd, false); Sound(TEXT("BadAir/S_TD_BadAir_Duct"), Where, 0.6f); }
	else if (Spot == DuctEndSpot)
	{
		Used.Add(Spot);
		bHasEnd = false;
		bDuct = true;
		Laid = DuctTo;
		StandAt(DuctEnd, DuctTo);
		Sound(TEXT("BadAir/S_TD_BadAir_Set"), Where, 0.7f, 1.12f);
	}
	else if (Spot == FarDoorSpot) { Used.Add(Spot); FarTo = 88.f; Sound(TEXT("BadAir/S_TD_BadAir_Wedge"), Where, 0.8f, 0.92f); Sound(TEXT("BadAir/S_TD_BadAir_Door"), Where, 1.f, 0.88f); }
	else if (Spot == SwitchSpot)
	{
		bRuns = !bRuns;
		FanFor = 0.f;
		Sound(TEXT("BadAir/S_TD_BadAir_Click"), Where, 0.8f, 0.8f);
		if (bRuns && FanSound == nullptr)
		{
			if (USoundBase* Hum = Load(TEXT("BadAir/S_TD_BadAir_Fan")))
			{
				FanSound = UGameplayStatics::SpawnSoundAtLocation(this, Hum, Here(Place(FanAt, DuctSide, 0.25)), FRotator::ZeroRotator, 0.75f, 0.35f, 0.f, Fade, nullptr, false);
			}
		}
		Spot->Verb = FText::FromString(bRuns ? TEXT("Stop") : TEXT("Start"));
	}
	else if (Spot == BoxSpot) { Used.Add(Spot); bBox = true; Sound(TEXT("BadAir/S_TD_BadAir_Box"), Where, 0.8f); }
	else if (Spot == WinzeSpot) { Used.Add(Spot); bWinze = true; StoneIn = 3.78f; Sound(TEXT("BadAir/S_TD_BadAir_Click"), Where, 0.5f, 0.6f); }
}

// What can be used now.
void ATDMissionBadAir::OpenSpots()
{
	const auto Set = [this](ATDMissionSpot* Spot, bool bOpen)
	{
		const bool bWant = bOpen && !Used.Contains(Spot);
		if (Spot != nullptr && Spot->bEnabled != bWant) { Spot->SetEnabled(bWant); }
	};
	const bool bAir = LastStep == EStep::Air, bCache = LastStep == EStep::Cache;
	for (int32 I = 0; I < ReadSpots.Num(); ++I) { Set(ReadSpots[I], LastStep == EStep::Door && Read == I); }
	Set(WedgeSpot, LastStep == EStep::Door && Read >= A25::Readings);
	for (int32 I = 0; I < BoltSpots.Num(); ++I) { Set(BoltSpots[I], I < 2 ? LastStep == EStep::Drift && Looked == I : bCache); }
	Set(PullSpot, LastStep == EStep::Down && bSheLies && !bSheIsUp);
	Set(FanSpot, bAir);
	Set(FanPlaceSpot, bAir && bHasFan);
	Set(DuctSpot, bAir && bFanStands);
	Set(DuctEndSpot, bAir && bHasEnd && At > DuctTo - 2.2);
	Set(FarDoorSpot, bAir);
	Set(SwitchSpot, bAir && bFanStands && bDuct);
	for (int32 I = 0; I < StubSpots.Num(); ++I) { Set(StubSpots[I], bAir && Flames.IsValidIndex(I) && !Flames[I].bBurns); }
	Set(BoxSpot, bCache);
	Set(WinzeSpot, bCache);
	Set(ShutSpot, LastStep == EStep::Back && At < -0.35 && Priya != nullptr && AlongOf(GetActorTransform().InverseTransformPosition(Priya->GetActorLocation()) / 100.0) < -0.3);
}

// ------------------------------------------------------------------ her
void ATDMissionBadAir::Lies(bool bFirst)
{
	if (Priya == nullptr) { return; }
	HerWay.Reset();
	Priya->Stay();
	bSheFollows = false;
	HerT = FallsAt25;
	bSheLies = true;
	bSheIsUp = false;
	bSheReads = false;
	HerLeft = HerTime;
	AsleepTo = 1.f;
	if (HerLie != nullptr) { Priya->Change(HerLie, true, bFirst ? 0.35f : 0.f); }
	if (bFirst) { Sound(TEXT("BadAir/S_TD_BadAir_Fall"), Here(Place(HerT, 0.0, 0.3)), 1.f); }
}

// Too late, or down himself: from where she lies, once more.
void ATDMissionBadAir::ResetDown(ATDCharacter* Who)
{
	Lungs.Begin(TD::Body::LungsPlan());
	bPulls = false;
	Breaths = 0;
	if (LastStep == EStep::Down)
	{
		for (const A25::Cue& Cue : Logic.GoTo(EStep::Down)) { if (Cue.Kind == A25::CueKind::SheFalls) { Lies(false); } }
		Goes(Who, StandsAt25, 0.0);
		return;
	}
	Goes(Who, 12.0, 0.0);
}

void ATDMissionBadAir::Goes(ATDCharacter* Who, double T, double YawAlong)
{
	const FVector D = Forward(T);
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->SetActorLocation(Here(Place(T)) + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 6.0), false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(FRotator(-4.0, GetActorRotation().Yaw + FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)) + YawAlong, 0.0)); }
}

void ATDMissionBadAir::TickHer(float DeltaSeconds, ATDCharacter* Who)
{
	if (Priya == nullptr) { return; }
	if (Asleep != AsleepTo)
	{
		Asleep = FMath::FInterpConstantTo(Asleep, AsleepTo, DeltaSeconds, AsleepTo > 0.f ? 3.f : 0.45f);
		Priya->Faint(Asleep);
	}
	if (HerWay.Num() > 0)
	{
		const FVector Next = Here(Place(HerWay[0], -0.1, 0.0));
		if (FVector::Dist2D(Priya->GetActorLocation(), Next) < 60.0)
		{
			HerT = HerWay[0];
			HerWay.RemoveAt(0);
			if (HerWay.Num() > 0) { Priya->GoTo(Here(Place(HerWay[0], -0.1, 0.0))); }
			else if (HerT > FallsAt25 - 1.0)
			{
				// down on her knees, to read it
				Priya->Stay();
				if (HerSit != nullptr) { Priya->Change(HerSit, true, 0.9f); }
				bSheReads = true;
			}
		}
		return;
	}
	if (!bSheLies) { return; }
	if (LastStep == EStep::Down)
	{
		// on her side, the pack behind her, her head up the slope; HerT is where her hips are
		const FVector D = GetActorTransform().TransformVectorNoScale((Place(HerT + 0.5) - Place(HerT - 1.0)).GetSafeNormal());
		const FVector Face = GetActorTransform().TransformVectorNoScale(FVector(-Forward(HerT).Y, Forward(HerT).X, 0.0)) * 0.88 + FVector(0.0, 0.0, 0.47);
		const double Rock = bWasPulling ? 2.4 * FMath::Sin(2.0 * UE_DOUBLE_PI * PullClock / 1.25 - 1.2) : 0.0;
		const FRotator Lie = (FQuat(D, FMath::DegreesToRadians(Rock)) * FRotationMatrix::MakeFromZX(-D, Face).ToQuat()).Rotator();
		Priya->SetActorLocationAndRotation(Here(Place(HerT, 0.02, 0.21)), Lie);
		if (PullSpot != nullptr) { PullSpot->SetActorLocation(Here(Place(HerT - 0.85, 0.0, 0.30))); }
		HerLeft -= Who->Gas != nullptr && Who->Gas->IsOut() ? 0.f : DeltaSeconds;
		if (HerLeft <= 0.f && Who->Gas != nullptr && !Who->Gas->IsOut())
		{
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5: too late for her"));
			if (bPulls) { Who->Interaction->StopHold(true); }
			TWeakObjectPtr<ATDMissionBadAir> Self(this);
			TWeakObjectPtr<ATDCharacter> Him(Who);
			Who->Gas->FaintNow(FText::FromString(TEXT("Too long.")), [Self, Him]() { if (Self.IsValid() && Him.IsValid()) { Self->ResetDown(Him.Get()); } });
		}
	}
}

// He holds on: bent down, no breath, step by step up the slope. He lets go: he stands.
void ATDMissionBadAir::TickPull(float DeltaSeconds, ATDCharacter* Who)
{
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (bPulls && LastStep != EStep::Down) { bPulls = false; }
	if (bPulls && !bWasPulling)
	{
		bWasPulling = true;
		PullClock = 0.f;
		HimT = HerT - HimFromHer;
		Who->Crouch();
		if (PC != nullptr) { PC->SetIgnoreMoveInput(true); }
	}
	if (!bPulls)
	{
		if (bWasPulling)
		{
			bWasPulling = false;
			if (PullClock > 1.2f) { ++Breaths; }
			Who->UnCrouch();
			if (PC != nullptr) { PC->SetIgnoreMoveInput(false); }
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5: lets go after %.1f s, she lies at %.1f m, breath %.2f, dose %.2f"), PullClock, HerT, Lungs.GetBreath(), Lungs.GetDose());
		}
		return;
	}
	const float Was = PullClock;
	PullClock += DeltaSeconds;
	// a tug a second and a bit: heave, and get the feet back under him
	const double Heave = FMath::Max(0.0, 1.0 + 1.5 * FMath::Sin(2.0 * UE_DOUBLE_PI * PullClock / 1.25 - 1.2));
	HerT = FMath::Max(StandsAt25 - 1.0, HerT - PullSpeed * Heave * Lungs.GetPace() * DeltaSeconds * FMath::SmoothStep(0.35, 0.9, static_cast<double>(PullClock)));
	HimT = HerT - HimFromHer;
	if (FMath::FloorToInt32(PullClock / 1.25f) != FMath::FloorToInt32(Was / 1.25f)) { Sound(TEXT("BadAir/S_TD_BadAir_Drag"), Here(Place(HerT, 0.0, 0.1)), 0.8f, FMath::FRandRange(0.94f, 1.06f)); }
	const FVector Goal = Here(Place(HimT, 0.0, 0.0)) + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.0);
	Who->SetActorLocation(FMath::VInterpTo(Who->GetActorLocation(), Goal, DeltaSeconds, 7.f), false, nullptr, ETeleportType::TeleportPhysics);
	Who->GetCharacterMovement()->Velocity = FVector::ZeroVector;
	if (PC != nullptr && PullClock < 1.1f)
	{
		const FRotator Look = (Here(Place(HerT - 0.6, 0.0, 0.25)) - Who->GetPawnViewLocation()).Rotation();
		PC->SetControlRotation(FMath::RInterpTo(PC->GetControlRotation(), Look, DeltaSeconds, 5.f));
	}
	bSheIsUp = Way.Num() > 0 && Place(HerT - HeadAt25).Z - Deepest + 0.18 > Air.GetLevel() + 0.28;
	if (PullSpot != nullptr) { PullSpot->Share = static_cast<float>(Lungs.GetBreath()); }
	if (bSheIsUp)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5: she is out of it at %.1f m, after %d breaths, %.0f s left"), HerT, Breaths, HerLeft);
		Who->Interaction->StopHold(true);
	}
}

// ------------------------------------------------------------------ the air, and what it does to him
void ATDMissionBadAir::TickAir(float DeltaSeconds, ATDCharacter* Who)
{
	const double Speed = Who->GetVelocity().Size2D();
	const bool bIn = At > -0.4;
	Air.SetLeak(LastStep == EStep::Back ? 0.05 : 0.0);
	Air.Tick(DeltaSeconds, bRuns && bDuct ? FanGives : 0.0, bFarDoor, At > 16.0 && At < 38.0 ? FMath::Clamp(Speed / 300.0, 0.0, 1.0) : 0.0);
	const double Mouth = Over(Who->GetPawnViewLocation().Z - (bPulls ? 32.0 : 9.0));
	const double Chest = Over(Who->GetActorLocation().Z + (Who->bIsCrouched ? 10.0 : 36.0));
	const double Share = bIn ? Air.ShareAt(Mouth) : 0.0;
	TD::Body::LungsNow Now;
	Now.Share = Share;
	Now.Work = bPulls ? 1.0 : FMath::Clamp(Speed / 900.0, 0.0, 0.5);
	Now.Fear = LastStep == EStep::Down ? 0.6 : 0.0;
	Now.bHolds = bPulls && Share > 0.05;
	Lungs.Tick(DeltaSeconds, Now);
	if (Lungs.TakeGasp())
	{
		++Gasps;
		if (USoundBase* S = Load(TEXT("BadAir/S_TD_BadAir_Gasp"))) { UGameplayStatics::PlaySound2D(this, S, 0.9f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5: he gasps, dose %.2f"), Lungs.GetDose());
	}
	if (Who->Gas != nullptr)
	{
		// at the door in the wall: what the meter shows there
		const float There = Read == 1 && LastStep == EStep::Door ? 20.8f : Read >= 2 && LastStep == EStep::Door ? 20.5f : static_cast<float>(TD::World::Damp::Oxygen(bIn ? Air.ShareAt(Chest) : 0.0));
		Who->Gas->SetDeadAir(There, bMeter, static_cast<float>(Lungs.GetDim()));
		if (Lungs.TakeDown() && !Who->Gas->IsOut())
		{
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5: he goes down at %.1f m"), At);
			if (bPulls) { Who->Interaction->StopHold(true); }
			TWeakObjectPtr<ATDMissionBadAir> Self(this);
			TWeakObjectPtr<ATDCharacter> Him(Who);
			Who->Gas->FaintNow(FText::FromString(TEXT("Your legs go.")), [Self, Him]() { if (Self.IsValid() && Him.IsValid()) { Self->ResetDown(Him.Get()); } });
		}
	}
	// what he hears of himself
	const auto Loop = [this](TObjectPtr<UAudioComponent>& On, const TCHAR* Path, float Loud, float Pitch)
	{
		if (On == nullptr)
		{
			if (Loud < 0.02f) { return; }
			USoundBase* S = Load(Path);
			On = S != nullptr ? UGameplayStatics::SpawnSound2D(this, S, 1.f, 1.f, 0.f, nullptr, true, false) : nullptr;
			if (On == nullptr) { return; }
		}
		On->SetVolumeMultiplier(FMath::Max(Loud, 0.001f));
		On->SetPitchMultiplier(Pitch);
	};
	const float Rate = static_cast<float>(Lungs.GetRate());
	Loop(BreathSound, TEXT("BadAir/S_TD_BadAir_Breath"), Lungs.IsHolding() ? 0.f : FMath::GetMappedRangeValueClamped(FVector2D(18.f, 38.f), FVector2D(0.f, 0.8f), Rate), FMath::GetMappedRangeValueClamped(FVector2D(18.f, 42.f), FVector2D(0.8f, 1.25f), Rate));
	Loop(HeartSound, TEXT("BadAir/S_TD_BadAir_Heart"), 0.9f * static_cast<float>(FMath::Max(Lungs.GetDim(), bPulls ? 0.75 * (1.0 - Lungs.GetBreath()) : 0.0)), 1.f + 0.25f * static_cast<float>(1.0 - Lungs.GetBreath()));
}

void ATDMissionBadAir::TickFlames(float DeltaSeconds)
{
	const float Now = GetWorld()->GetTimeSeconds();
	for (int32 I = 0; I < Flames.Num() && I < Stubs.Num(); ++I)
	{
		FFlame& F = Flames[I];
		if (Stubs[I] == nullptr || !FlameShapes.IsValidIndex(I)) { continue; }
		const FVector Tip = Stubs[I]->GetActorTransform().TransformPosition(Wick);
		const double Share = Air.ShareAt(Over(Tip.Z));
		const bool bCan = TD::World::Damp::Burns(Share);
		if (F.bBurns && !bCan)
		{
			F.Dies -= DeltaSeconds;
			if (F.Dies <= 0.f)
			{
				F.bBurns = false;
				bOneWentOut = true;
				Sound(TEXT("BadAir/S_TD_BadAir_Pinch"), Tip, 0.7f);
				UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5: stub %d goes out, oxygen %.1f, level %.2f m"), I + 1, TD::World::Damp::Oxygen(Share), Air.GetLevel());
			}
		}
		F.Lives = F.bBurns && bCan ? F.Lives + DeltaSeconds : 0.f;
		// small where there is little for it to live on
		const float Goal = !F.bBurns ? 0.f : bCan ? static_cast<float>(FMath::GetMappedRangeValueClamped(FVector2D(16.5, 19.5), FVector2D(0.45, 1.0), TD::World::Damp::Oxygen(Share))) : FMath::Clamp(F.Dies / 0.55f, 0.f, 1.f) * 0.7f;
		F.Size = FMath::FInterpTo(F.Size, Goal, DeltaSeconds, 9.f);
		const bool bSeen = F.Size > 0.03f;
		FlameShapes[I]->SetVisibility(bSeen);
		FlameLights[I]->SetVisibility(bSeen);
		if (!bSeen) { continue; }
		const float Dance = 0.5f + 0.5f * FMath::PerlinNoise1D(Now * 3.1f + 17.f * I), Quick = FMath::PerlinNoise1D(Now * 9.f + 5.f * I);
		// once there is a way through, all of them lean the same way
		const double Lean = (bFarDoor && DoorA > 40.f ? 24.0 : 0.0) + 5.0 * Quick;
		const FVector D = Forward(AlongOf(GetActorTransform().InverseTransformPosition(Tip) / 100.0));
		const FQuat Turn(FVector(-D.Y, D.X, 0.0), FMath::DegreesToRadians(Lean));
		const double High = 0.030 * F.Size * (0.86 + 0.28 * Dance);
		const FVector Mid = GetActorTransform().InverseTransformPosition(Tip) + Turn.RotateVector(FVector(0.0, 0.0, 50.0 * High));
		FlameShapes[I]->SetRelativeLocationAndRotation(Mid, Turn);
		FlameShapes[I]->SetRelativeScale3D(FVector(0.0085 * FMath::Sqrt(F.Size), 0.0085 * FMath::Sqrt(F.Size), High));
		FlameLights[I]->SetRelativeLocation(Mid + FVector(0.0, 0.0, 3.0));
		FlameLights[I]->SetIntensity(1.7f * F.Size * (0.8f + 0.3f * Dance + 0.08f * Quick));
	}
}

void ATDMissionBadAir::TickDoors(float DeltaSeconds)
{
	if (Door != nullptr)
	{
		DoorA = FMath::FInterpConstantTo(DoorA, DoorTo, DeltaSeconds, DoorTo > DoorA ? 62.f : 85.f);
		Rattle = FMath::Max(0.f, Rattle - DeltaSeconds);
		const float Shake = Rattle > 0.f && DoorA < 1.f ? 1.3f * FMath::Sin(Rattle * 46.f) * Rattle / 0.35f : 0.f;
		Door->SetActorRotation(FRotator(0.0, DoorWas + DoorA + FMath::Abs(Shake), 0.0));
		bDoor = DoorTo > 1.f && DoorA > 58.f;
		if (LastStep == EStep::Back && DoorTo < 1.f && DoorA < 0.5f && Used.Contains(ShutSpot) && !bShut)
		{
			bShut = true;
			Sound(TEXT("BadAir/S_TD_BadAir_Wedge"), Door->GetActorLocation() + FVector(0.0, 0.0, 40.0), 0.9f, 1.05f);
		}
	}
	if (FarDoor != nullptr)
	{
		FarA = FMath::FInterpConstantTo(FarA, FarTo, DeltaSeconds, 38.f);
		FarDoor->SetActorRotation(FRotator(0.0, FarWas + FarA, 0.0));
		bFarDoor = FarA > 45.f;
	}
	if (LastStep <= EStep::Door && DoorTo < 1.f)
	{
		KnockIn -= DeltaSeconds;
		if (KnockIn <= 0.f && Door != nullptr)
		{
			if (KnocksLeft <= 0) { KnocksLeft = A25::Knocks; }
			--KnocksLeft;
			KnockIn = KnocksLeft > 0 ? 1.15f : 8.5f;
			Rattle = 0.35f;
			Sound(TEXT("LowBank/S_TD_LowBank_Knock"), Door->GetActorLocation() + FVector(0.0, 0.0, 90.0), 0.9f, 1.f - 0.015f * KnocksLeft);
		}
	}
	if (StoneIn >= 0.f && (StoneIn -= DeltaSeconds) < 0.f) { Sound(TEXT("BadAir/S_TD_BadAir_Splash"), WinzeAt, 0.55f); }
	if (bBox && BoxLid != nullptr && LidA < 104.f)
	{
		const float Was = LidA;
		LidA = FMath::FInterpTo(LidA, 106.f, DeltaSeconds, 3.2f);
		BoxLid->AddActorLocalRotation(FRotator(0.0, 0.0, LidA - Was));
	}
}

void ATDMissionBadAir::TickFan(float DeltaSeconds)
{
	FanFor += DeltaSeconds;
	FanTurn = FMath::FInterpTo(FanTurn, bRuns ? 1.f : 0.f, DeltaSeconds, bRuns ? 0.9f : 0.5f);
	if (FanBlades != nullptr && FanTurn > 0.01f) { FanBlades->AddActorLocalRotation(FRotator(FanTurn * 1700.f * DeltaSeconds, 0.0, 0.0)); }
	if (FanSound != nullptr)
	{
		FanSound->SetVolumeMultiplier(FMath::Max(0.75f * FanTurn, 0.001f));
		FanSound->SetPitchMultiplier(0.35f + 0.65f * FanTurn);
	}
	// he lays it behind him as he goes
	if (bHasEnd) { Laid = FMath::Clamp(FMath::Max(Laid, At - 0.4), 0.0, static_cast<double>(DuctTo)); }
	TickDuct(DeltaSeconds);
}

// ------------------------------------------------------------------ the duct
USplineMeshComponent* ATDMissionBadAir::Length(UStaticMesh* Of)
{
	USplineMeshComponent* P = NewObject<USplineMeshComponent>(this);
	P->SetMobility(EComponentMobility::Movable);
	P->SetupAttachment(RootComponent);
	P->SetStaticMesh(Of);
	P->SetForwardAxis(ESplineMeshAxis::Y, false);
	P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	P->SetVisibility(false);
	P->RegisterComponent();
	return P;
}

void ATDMissionBadAir::LayLength(USplineMeshComponent* P, int32 I, double Sway) const
{
	const double Long = (DuctTo - FanAt - 0.6) / FMath::Max(FlatParts.Num(), 1), From = FanAt + 0.6 + Long * I, To = From + Long;
	const double Off0 = DuctSide + Sway * FMath::Sin(2.1 * I), Off1 = DuctSide + (I + 1 < FlatParts.Num() ? Sway * FMath::Sin(2.1 * (I + 1)) : 0.0);
	FVector Begins = Place(From, Off0, 0.0), Goes = Forward(From);
	if (I == 0)
	{
		// where the neck of the fan ends: that one stands level, the floor under it does not
		Goes = Forward(FanAt).GetSafeNormal2D();
		Begins = Place(FanAt, DuctSide, 0.0) + Goes * 0.6;
	}
	// a spline mesh that runs along its y has its x upright, unless one tells it where up is
	P->SetSplineUpDir(FVector(Goes.Y, -Goes.X, 0.0).GetSafeNormal(), false);
	P->SetStartAndEnd(Begins * 100.0, Goes * Long * 100.0, Place(To, Off1, 0.0) * 100.0, Forward(To) * Long * 100.0, true);
}

void ATDMissionBadAir::StandAt(AActor* What, double T) const
{
	if (What == nullptr) { return; }
	const FVector D = Forward(T);
	What->SetActorLocationAndRotation(Here(Place(T, DuctSide, 0.0)), FRotator(0.0, GetActorRotation().Yaw + FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)) - 90.0, 0.0));
	Shown(What, true);
}

void ATDMissionBadAir::TickDuct(float DeltaSeconds)
{
	const int32 Num = FlatParts.Num();
	Blown = FMath::Clamp(Blown + (bRuns && bDuct ? 4.5f : -2.5f) * DeltaSeconds, 0.f, static_cast<float>(Num) + 1.f);
	const double Long = (DuctTo - FanAt - 0.6) / FMath::Max(Num, 1);
	const int32 Filling = Going != nullptr && Blown > 0.f ? FMath::FloorToInt(Blown + 0.2f) : -1;
	for (int32 I = 0; I < Num; ++I)
	{
		const bool bThere = Laid >= FanAt + 0.6 + Long * (I + 1) - 0.3, bFull = Blown > I + 0.8f;
		FlatParts[I]->SetVisibility(bThere && !bFull && I != Filling);
		FullParts[I]->SetVisibility(bThere && bFull);
	}
	if (Going != nullptr && Filling != GoingAt)
	{
		GoingAt = Filling;
		const bool bSeen = Filling >= 0 && Filling < Num;
		if (bSeen) { LayLength(Going, Filling, 0.0); }
		Going->SetVisibility(bSeen);
	}
	if (Neck != nullptr && Fan != nullptr)
	{
		UStaticMesh* Now = Blown > 0.f ? DuctNeck : DuctNeckFlat;
		if (Neck->GetStaticMesh() != Now) { Neck->SetStaticMesh(Now); }
		if (bFanStands && !Neck->IsVisible())
		{
			Neck->SetWorldLocationAndRotation(Fan->GetActorLocation(), Fan->GetActorRotation());
			Neck->SetVisibility(true);
		}
	}
	if (UStaticMeshComponent* End = DuctEnd != nullptr && DuctEndFlat != nullptr ? DuctEnd->FindComponentByClass<UStaticMeshComponent>() : nullptr)
	{
		UStaticMesh* Now = Num > 0 && Blown > Num ? DuctEndFull : DuctEndFlat;
		if (Now != nullptr && End->GetStaticMesh() != Now) { End->SetStaticMesh(Now); }
	}
}

// ------------------------------------------------------------------ every frame
void ATDMissionBadAir::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr || Who->Interaction == nullptr) { return; }
	BindTo(Who);
	const FVector Local = GetActorTransform().InverseTransformPosition(Who->GetActorLocation() - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight())) / 100.0;
	At = AlongOf(Local);

	A25::Input In;
	In.bAtDoor = At > -2.6 && At < 1.0;
	In.Read = Read;
	In.bDoor = bDoor;
	In.Along = At;
	In.Looked = Looked;
	In.bSheReads = bSheReads;
	In.bSheIsUp = bSheIsUp;
	In.bPulls = bPulls;
	In.Breaths = Breaths;
	In.bFan = bFanStands;
	In.bDuct = bDuct;
	In.bWayOut = bFarDoor;
	In.bRuns = bRuns;
	const bool bInside = At > -0.4;
	In.AtFace = bInside ? Air.ShareAt(Over(Who->GetPawnViewLocation().Z - 9.0)) : 0.0;
	In.AtChest = Who->Gas != nullptr ? 1.0 - Who->Gas->GetOxygen() / 20.9 : 0.0;
	for (int32 I = 0; I < Flames.Num(); ++I) { In.Burn += Flames[I].Lives > 1.2f ? 1 : 0; }
	In.bOneWentOut = bOneWentOut;
	In.bLowest = Flames.Num() > 0 && Flames.Last().Lives > 1.6f;
	In.bLine = bLine;
	In.bBox = bBox;
	In.bWinze = bWinze;
	In.bOut = At < -0.35 && Priya != nullptr && AlongOf(GetActorTransform().InverseTransformPosition(Priya->GetActorLocation()) / 100.0) < -0.3;
	In.bShut = bShut;
	In.bSpoken = Who->Radio != nullptr && Who->Radio->IsTalking();
	const FString Toast = Who->Interaction->GetToast().ToString();
	In.bBusy = (Who->Talk != nullptr && Who->Talk->IsTalking()) || Who->Interaction->IsHoldingInteract() || (!Toast.IsEmpty() && Toast != LastPrompt) || (Who->Gas != nullptr && Who->Gas->IsOut());
	const std::vector<A25::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	for (const A25::Cue& Cue : Cues) { Act(Cue, Who); }
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5 step: %s; %.1f m in, looked %d, breaths %d, gasps %d, level %.2f m, stubs %d"), UTF8_TO_TCHAR(A25::StepName(LastStep)), At, Looked, Breaths, Gasps, Air.GetLevel(), In.Burn);
		if (Priya != nullptr && LastStep == EStep::Cache && !bSheFollows)
		{
			bSheLies = false;
			Priya->Change(HerStand, false, 1.1f);
			Priya->Follow(TFunction<double(const FVector&)>());
			bSheFollows = true;
		}
	}
	OpenSpots();
	TickPull(DeltaSeconds, Who);
	TickHer(DeltaSeconds, Who);
	TickAir(DeltaSeconds, Who);
	TickFan(DeltaSeconds);
	TickFlames(DeltaSeconds);
	TickDoors(DeltaSeconds);
	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD m25] auto: does not go on to the next mission")); }
			else if (!Game->MissionDone(TEXT("M25"), 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionBadAir::Act(const A25::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A25::CueKind::Radio:
	case A25::CueKind::Say:
		if (Who->Radio != nullptr)
		{
			const bool bAloud = Cue.Kind == A25::CueKind::Say;
			const bool bOk = bAloud ? Who->Radio->SayAloud(FName(*Text)) : Who->Radio->Say(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), bAloud ? TEXT("aloud") : TEXT("radio"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A25::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A25::CueKind::SheGoes:
		if (Priya != nullptr)
		{
			bSheFollows = false;
			HerT = AlongOf(GetActorTransform().InverseTransformPosition(Priya->GetActorLocation()) / 100.0);
			for (const double T : Cue.Number < 2.5 ? TArray<double>{11.5, 13.0, 14.6} : TArray<double>{16.0, 17.5, 19.0, 20.5, 22.0, 23.5, 25.7}) { if (T > HerT + 0.4) { HerWay.Add(T); } }
			if (HerWay.Num() > 0) { Priya->Stay(); Priya->GoTo(Here(Place(HerWay[0], -0.1, 0.0))); }
		}
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5: she goes on to bolt %.0f, from %.1f m"), Cue.Number, HerT);
		break;
	case A25::CueKind::SheFalls:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5: she falls"));
		Lies(true);
		break;
	case A25::CueKind::SheWakes:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5: she comes round at %.1f m"), HerT);
		AsleepTo = 0.f;
		if (Priya != nullptr)
		{
			const FVector D = Forward(HerT);
			// up against the wall, her legs across the drift
			Priya->SetActorLocationAndRotation(Here(Place(HerT, -0.42, 0.0)) + FVector(0.0, 0.0, ATDPerson::SitsAt), FRotator(0.0, GetActorRotation().Yaw + FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)) + 72.0, 0.0));
			if (HerSit != nullptr) { Priya->Change(HerSit, true, 1.6f); }
		}
		break;
	case A25::CueKind::Knock:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5: something knocks, %.0f"), Cue.Number);
		if (Door != nullptr) { Sound(TEXT("LowBank/S_TD_LowBank_Knock"), Door->GetActorLocation() + FVector(0.0, 0.0, 90.0), 1.f, 1.f - 0.015f * static_cast<float>(Cue.Number)); }
		break;
	case A25::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.5 done; breaths %d, gasps %d"), Breaths, Gasps);
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(FName(TEXT("Found_LW"))); }
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 2.6f, FLinearColor::Black, true, true); }
			PC->SetIgnoreMoveInput(true);
		}
		HomeIn = 3.4f;
		break;
	}
}

// ------------------------------------------------------------------ TD_M25
void ATDMissionBadAir::Command(const TArray<FString>& Args)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Args.Num() == 0 || Args[0] == TEXT("step"))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m25] step %s; %.1f m in, she at %.1f, breath %.2f, dose %.2f, level %.2f m, edge %.2f, oxygen %.1f"), UTF8_TO_TCHAR(A25::StepName(Logic.GetStep())), At, HerT, Lungs.GetBreath(), Lungs.GetDose(), Air.GetLevel(), Air.GetEdge(),
			Who != nullptr && Who->Gas != nullptr ? Who->Gas->GetOxygen() : 0.f);
		return;
	}
	if (Args[0] == TEXT("air") && Args.Num() > 1)
	{
		TD::World::DampPlan Plan;
		for (int32 I = 0; I < Way.Num(); ++I) { Plan.Floor.push_back({I * PointsApart, Way[I].Z - Deepest}); }
		Plan.Level = FCString::Atod(*Args[1]);
		Air.Begin(Plan);
		return;
	}
	if (Args[0] == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep To = A25::StepFromName(TCHAR_TO_UTF8(*Args[1]));
		if (To == EStep::Done) { UE_LOG(LogTemp, Display, TEXT("[TD m25] no step called %s"), *Args[1]); return; }
		if (To > EStep::Door) { Read = 2; DoorTo = DoorA = 96.f; }
		if (To > EStep::Drift) { Looked = 2; }
		if (To > EStep::Fresh) { HerT = 15.4; }
		if (To > EStep::Air)
		{
			bFanStands = bDuct = bRuns = true;
			Laid = DuctTo;
			StandAt(Fan, FanAt);
			StandAt(DuctEnd, DuctTo);
			FarTo = FarA = 88.f;
			TD::World::DampPlan Plan;
			for (int32 I = 0; I < Way.Num(); ++I) { Plan.Floor.push_back({I * PointsApart, Way[I].Z - Deepest}); }
			Plan.Level = 0.0;
			Air.Begin(Plan);
			for (FFlame& F : Flames) { F.bBurns = true; }
		}
		if (To > EStep::Cache) { bLine = bBox = bWinze = true; }
		if (To <= EStep::Door) { Who->SetActorLocation(Here(FVector(19.0, -29.5, -4.6)) + FVector(0.0, 0.0, 100.0), false, nullptr, ETeleportType::TeleportPhysics); }
		else { Goes(Who, To == EStep::Drift ? 1.2 : To == EStep::Down ? StandsAt25 : To <= EStep::Air ? 13.0 : 30.0, 0.0); }
		if (Priya != nullptr && To != EStep::Down)
		{
			Priya->Stay();
			const bool bSits = To == EStep::Fresh || To == EStep::Air;
			if (To <= EStep::Door) { Priya->SetActorLocation(Here(FVector(20.4, -30.0, -4.6)) + FVector(0.0, 0.0, 92.0)); }
			else { Priya->SetActorLocation(Here(Place(bSits ? 15.4 : To == EStep::Drift ? -0.6 : 28.6, bSits ? -0.42 : 0.0)) + FVector(0.0, 0.0, bSits ? ATDPerson::SitsAt : 92.0)); }
			if (!bSits) { Priya->Follow(TFunction<double(const FVector&)>()); bSheFollows = true; } else { HerT = 15.4; }
		}
		for (const A25::Cue& Cue : Logic.GoTo(To)) { Act(Cue, Who); }
		LastStep = Logic.GetStep();
		return;
	}
	if (Args[0] == TEXT("auto"))
	{
		bAuto = true;
		bQuits = Args.Contains(TEXT("quit"));
		const int32 From = Args.IndexOfByKey(TEXT("from"));
		AutoStage = Args.IsValidIndex(From + 1) && From != INDEX_NONE ? FCString::Atoi(*Args[From + 1]) : 0;
		AutoWait = 1.f;
		AutoClock = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m25] auto from stage %d"), AutoStage);
	}
}

void ATDMissionBadAir::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m25] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionBadAir::AutoLook(ATDCharacter* Who, const FVector& Where) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((Where - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionBadAir::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f) { return; }
	const bool bHands = Who->Interaction->IsHoldingInteract();
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m25] auto: NOT there after %.0f s, stage %d, step %s"), Longest, AutoStage, UTF8_TO_TCHAR(A25::StepName(LastStep))); }
		return true;
	};
	const auto Use = [Who](AActor* Target, const TCHAR* What)
	{
		const bool bSeen = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m25] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
	};
	const auto WalkTo = [this, Who, DeltaSeconds](const FVector& To, double Near, float Longest)
	{
		const FVector From = Who->GetActorLocation();
		const double Left = FVector::Dist2D(From, To);
		if (Left < Near) { return true; }
		if (!To.Equals(AutoGoal, 1.0)) { AutoGoal = To; AutoBest = Left + 10.0; AutoStill = 0.f; }
		AutoStill = Left < AutoBest - 4.0 ? 0.f : AutoStill + DeltaSeconds;
		AutoBest = FMath::Min(AutoBest, Left);
		if (AutoStill > 1.6f && !Who->bIsCrouched) { Who->Jump(); AutoStill = 0.f; }
		if (AutoClock > Longest)
		{
			FHitResult Hit;
			const FCollisionQueryParams Params(SCENE_QUERY_STAT(TDAutoFeet25), false, Who);
			const FVector Step(0.0, 0.0, 4.0);
			GetWorld()->SweepSingleByChannel(Hit, From + Step, From + (To - From).GetSafeNormal2D() * 40.0 + Step, FQuat::Identity, ECC_Pawn, Who->GetCapsuleComponent()->GetCollisionShape(), Params);
			UE_LOG(LogTemp, Display, TEXT("[TD m25] feet: STUCK at %s (%.1f m in), %.0f cm from %s, held by %s at %s"), *GetActorTransform().InverseTransformPosition(From).ToCompactString(), At, Left, *GetActorTransform().InverseTransformPosition(To).ToCompactString(),
				Hit.GetActor() != nullptr ? *Hit.GetActor()->GetActorNameOrLabel() : TEXT("nothing"), *Hit.ImpactPoint.ToCompactString());
			AutoShot(TEXT("stuck"));
			Who->SetActorLocation(To + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 10.0), false, nullptr, ETeleportType::TeleportPhysics);
			return true;
		}
		AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 14.0));
		Who->AddMovementInput((To - From).GetSafeNormal2D(), 1.f);
		return false;
	};
	const auto Along = [&](std::initializer_list<FVector> Through, double Near = 26.0)
	{
		if (At < -1.1 && Who->bIsCrouched) { Who->UnCrouch(); }
		if (AutoPlace >= static_cast<int32>(Through.size())) { return true; }
		if (WalkTo(Here(*(Through.begin() + AutoPlace)), Near, 14.f)) { ++AutoPlace; AutoClock = 0.f; }
		return AutoPlace >= static_cast<int32>(Through.size());
	};
	// along the drift, a metre and a half at a time
	const auto Drift = [&](double To)
	{
		const bool bLintel = At > -1.0 && At < 1.1;
		if (bLintel != Who->bIsCrouched) { if (bLintel) { Who->Crouch(); } else { Who->UnCrouch(); } }
		if (FMath::Abs(At - To) < 0.35) { return true; }
		const double Next = To > At ? FMath::Min(At + 1.5, To) : FMath::Max(At - 1.5, To);
		if (WalkTo(Here(Place(Next)), 20.0, 40.f)) { return FMath::Abs(Next - To) < 0.4; }
		return false;
	};
	const auto Do = [&](ATDMissionSpot* S, bool bDone, const TCHAR* What, float Then, float Longest = 24.f)
	{
		if (bDone) { AutoNext(Then); return; }
		if (bHands) { AutoWait = 0.15f; return; }
		if (AutoClock > Longest) { UE_LOG(LogTemp, Display, TEXT("[TD m25] auto: %s: NOT done after %.0f s"), What, AutoClock); AutoNext(0.1f); return; }
		if (S != nullptr) { AutoLook(Who, S->GetActorLocation()); }
		if (S != nullptr && S->bEnabled) { Use(S, What); }
		AutoWait = 0.7f;
	};
	const auto Spot = [](const TArray<TObjectPtr<ATDMissionSpot>>& Some, int32 I) { return Some.IsValidIndex(I) ? Some[I].Get() : nullptr; };
	const auto Lit = [this](int32 I) { return Flames.IsValidIndex(I) && Flames[I].Lives > 1.f; };
	constexpr double D = -4.6;
	switch (AutoStage)
	{
	case 0: AutoShot(TEXT("Camp 2, some hours later")); AutoNext(8.f); break;
	case 1: if (Along({FVector(26.15, -34.2, D), FVector(26.15, -31.0, D), FVector(20.6, -30.4, D), FVector(17.9, -28.9, D)})) { AutoLook(Who, Here(FVector(16.8, -26.9, D + 1.0))); AutoNext(1.f); } break;
	case 2: AutoShot(TEXT("the wall in the yard")); AutoNext(4.f); break;
	case 3: if (Along({FVector(17.85, -27.1, D)}, 14.0)) { AutoNext(16.f); } break;
	case 4: Do(Spot(ReadSpots, 0), Read >= 1, TEXT("the meter, high"), 4.f); break;
	case 5: Do(Spot(ReadSpots, 1), Read >= 2, TEXT("the meter, low"), 2.5f); break;
	case 6: AutoShot(TEXT("the meter at the sill")); AutoNext(6.f); break;
	case 7: Do(WedgeSpot, bDoor, TEXT("the wedge"), 0.6f); break;
	case 8: AutoLook(Who, Here(Place(6.0, 0.0, 1.0))); AutoShot(TEXT("the drift")); AutoNext(1.f); break;
	case 9: if (Drift(8.6)) { AutoNext(0.5f); } break;
	case 10: Do(Spot(BoltSpots, 0), Looked >= 1, TEXT("the first bolt"), 0.5f); break;
	case 11: AutoShot(TEXT("one-one-two")); AutoNext(9.f); break;
	case 12: if (Drift(14.4)) { AutoNext(0.5f); } break;
	case 13: Do(Spot(BoltSpots, 1), Looked >= 2, TEXT("the second bolt"), 3.f); break;
	case 14: AutoLook(Who, Here(Place(20.0, 0.0, 0.9))); if (Until(bSheReads || LastStep >= EStep::Down, 40.f)) { AutoNext(1.5f); } break;
	case 15: AutoShot(TEXT("she reads")); AutoNext(0.5f); break;
	case 16: if (Until(LastStep >= EStep::Down, 20.f)) { AutoNext(2.f); } break;
	case 17: if (Drift(HerT - HimFromHer)) { AutoLook(Who, Here(Place(HerT, 0.0, 0.2))); AutoNext(0.6f); } break;
	case 18: AutoShot(TEXT("she is on the floor")); AutoNext(0.6f); break;
	case 19:
		if (LastStep > EStep::Down || bSheIsUp) { AutoNext(1.f); break; }
		if (AutoClock > 90.f) { UE_LOG(LogTemp, Display, TEXT("[TD m25] auto: she is NOT up after %.0f s"), AutoClock); AutoNext(0.1f); break; }
		if (bPulls)
		{
			// as somebody would who has understood it: up for air before it goes dark
			if (Lungs.GetBreath() < 0.28 && Air.ShareAt(Over(Who->GetPawnViewLocation().Z - 32.0)) > 0.05) { AutoShot(TEXT("no breath left")); Who->Interaction->StopHold(true); }
			AutoWait = 0.1f;
			break;
		}
		if (Lungs.GetBreath() < 0.97) { AutoWait = 0.2f; break; }
		if (PullSpot != nullptr) { AutoLook(Who, PullSpot->GetActorLocation()); if (PullSpot->bEnabled) { Use(PullSpot, TEXT("pulls her")); } }
		AutoWait = 0.6f;
		break;
	case 20: if (Priya != nullptr) { AutoLook(Who, Priya->GetActorLocation() + FVector(0.0, 0.0, 10.0)); } AutoNext(6.f); break;
	case 21: AutoShot(TEXT("she comes round")); AutoNext(2.f); break;
	case 22: if (Until(LastStep >= EStep::Air, 90.f)) { AutoNext(4.f); } break;
	case 23: if (Drift(-1.2)) { AutoNext(0.2f); } break;
	case 24: if (Along({FVector(17.9, -28.4, D)}, 18.0)) { AutoNext(0.3f); } break;
	case 25: Do(FanSpot, bHasFan || bFanStands, TEXT("the fan"), 0.4f); break;
	case 26: if (Along({FVector(17.85, -26.9, D)}, 14.0) && Drift(0.95)) { AutoNext(0.3f); } break;
	case 27: Do(FanPlaceSpot, bFanStands, TEXT("sets the fan down"), 0.8f); break;
	case 28: Do(DuctSpot, bHasEnd || bDuct, TEXT("the duct's end"), 0.5f); break;
	case 29: AutoShot(TEXT("the fan and the duct")); AutoNext(0.4f); break;
	case 30: if (Drift(24.4)) { AutoNext(0.4f); } break;
	case 31: AutoShot(TEXT("upright in the dip")); AutoNext(0.4f); break;
	case 32: Do(DuctEndSpot, bDuct, TEXT("lays the duct's end down"), 0.4f); break;
	case 33: if (Drift(39.8)) { AutoNext(0.3f); } break;
	case 34: AutoShot(TEXT("the second door")); AutoNext(0.3f); break;
	case 35: if (Along({Place(40.0, 1.7)}, 20.0)) { AutoNext(0.2f); } break;
	case 36: Do(FarDoorSpot, bFarDoor, TEXT("the second door"), 2.f); break;
	case 37: if (Along({Place(40.0, 0.0)}, 24.0) && Drift(2.9)) { AutoNext(0.3f); } break;
	case 38: Do(SwitchSpot, bRuns, TEXT("the fan's switch"), 5.f); break;
	case 39: AutoShot(TEXT("it blows")); AutoNext(1.f); break;
	case 40: if (Drift(11.6)) { AutoNext(0.2f); } break;
	case 41: Do(Spot(StubSpots, 0), Lit(0), TEXT("the first stub"), 1.f); break;
	case 42: if (Drift(17.6)) { AutoNext(0.2f); } break;
	case 43: Do(Spot(StubSpots, 1), Lit(1), TEXT("the second stub"), 1.f); break;
	case 44: AutoShot(TEXT("it burns")); AutoNext(0.3f); break;
	case 45: if (Drift(21.1)) { AutoNext(0.2f); } break;
	case 46: Do(Spot(StubSpots, 2), Lit(2), TEXT("the third stub"), 1.f, 90.f); if (AutoStage == 46) { AutoWait = FMath::Max(AutoWait, 2.5f); } break;
	case 47: if (Drift(24.6)) { AutoNext(0.2f); } break;
	case 48: Do(Spot(StubSpots, 3), Lit(3), TEXT("the lowest stub"), 1.f, 170.f); if (AutoStage == 48) { AutoWait = FMath::Max(AutoWait, 4.f); } break;
	case 49: AutoShot(TEXT("the lowest one burns")); AutoNext(1.f); break;
	case 50: if (Until(LastStep >= EStep::Cache, 30.f)) { AutoNext(1.f); } break;
	case 51: if (Drift(25.6)) { AutoNext(0.3f); } break;
	case 52: Do(Spot(BoltSpots, 2), bLine, TEXT("what she was reading"), 0.5f); break;
	case 53: AutoShot(TEXT("don't kneel")); AutoNext(14.f); break;
	case 54: if (Drift(42.3)) { AutoNext(0.3f); } break;
	case 55: Do(BoxSpot, bBox, TEXT("the box"), 2.2f); break;
	case 56: AutoShot(TEXT("L.W.")); AutoNext(9.f); break;
	case 57: if (Drift(48.2)) { if (WinzeSpot != nullptr) { AutoLook(Who, WinzeSpot->GetActorLocation()); } AutoNext(0.6f); } break;
	case 58: Do(WinzeSpot, bWinze, TEXT("the winze"), 1.f); break;
	case 59: AutoShot(TEXT("Number Three Winze")); AutoNext(12.f); break;
	case 60: if (Until(LastStep >= EStep::Back, 30.f)) { AutoNext(1.f); } break;
	case 61: if (Drift(-1.3)) { AutoNext(0.1f); } break;
	case 62: if (Along({FVector(18.0, -28.6, D)}, 20.0)) { AutoNext(4.f); } break;
	case 63: if (Along({FVector(17.9, -27.4, D)}, 16.0)) { AutoNext(0.4f); } break;
	case 64: Do(ShutSpot, bShut, TEXT("shuts the door"), 1.f); break;
	case 65: AutoShot(TEXT("the wedge is in")); AutoNext(1.f); break;
	case 66:
		if (LastStep != EStep::Done && AutoClock < 60.f) { AutoWait = 0.5f; break; }
		UE_LOG(LogTemp, Display, TEXT("[TD m25] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A25::StepName(LastStep)), AutoShots);
		AutoNext(6.f);
		break;
	case 67:
		if (bQuits) { if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ConsoleCommand(TEXT("quit")); } }
		bAuto = false;
		break;
	default: bAuto = false; break;
	}
}
