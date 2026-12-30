// THE DROP - mission 2.2 in a level. See TDMissionBelow.h.
#include "Mission/TDMissionBelow.h"

#include "Animation/AnimSequence.h"
#include "Camera/PlayerCameraManager.h"
#include "Cast/TDHumanComponent.h"
#include "Components/LightComponent.h"
#include "Components/CapsuleComponent.h"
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
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Mission/TDPlan.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"
#include "World/TDWadeZone.h"

namespace
{
	namespace A22 = TD::Mission::Below;

	FAutoConsoleCommandWithWorldAndArgs CommandM22(TEXT("TD_M22"), TEXT("Mission 2.2: TD_M22 step | goto <step> | packs full|bare|planned | auto [quit] [from <stage>]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionBelow> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m22] no mission 2.2 in this level"));
		}));

	constexpr double SpotUp = 120.0;        // cm: a staff's spot over the ground it stands on
	constexpr double DotUp = 155.0;
	constexpr double EyeToAxis = 57.1;      // cm: from her feet to the tripod's axis while she is bent over the eyepiece (AS_TD_Priya_Level)
	constexpr float ComesAfter = 7.f;       // s until she is down behind him, if he looks away; at the latest:
	constexpr float ComesAtLast = 20.f;

	A22::Packs FullPacks()
	{
		A22::Packs P;
		P.bGasMeter = P.bStove = P.bDryClothes = P.bTarpaulin = P.bBags = P.bCamera = P.bRelay = true;
		return P;
	}
}

ATDMissionBelow::ATDMissionBelow()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ATDMissionBelow::BeginPlay()
{
	Super::BeginPlay();
	Fade = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fade->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(260.0, 0.0, 0.0);
	A.FalloffDistance = 6000.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;

	TArray<ATDMissionSpot*> All = {TakeBag.Get()};
	for (const TObjectPtr<ATDMissionSpot>& S : Holds) { All.Add(S.Get()); }
	for (const TObjectPtr<ATDMissionSpot>& S : Lost) { All.Add(S.Get()); }
	for (const TObjectPtr<ATDMissionSpot>& S : PartSpots) { All.Add(S.Get()); }
	for (const FTDCampPlace& P : Places) { All.Add(P.Spot.Get()); }
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionBelow::HandleSpot);
		Spot->OnHoldProgress.AddUObject(this, &ATDMissionBelow::HandleHold);
		Spot->OnHoldCancelled.AddUObject(this, &ATDMissionBelow::HandleHoldOff);
	}
	for (AActor* It : {Cast<AActor>(Priya.Get()), Instrument.Get(), Staff.Get(), Dot.Get()}) { Shown(It, false); }
	for (AActor* It : PartThings) { Shown(It, false); }
	for (AActor* It : CampLight) { Shown(It, false); }
	for (AActor* It : WhiteLights) { Shown(It, false); }
	if (Water != nullptr) { WaterWas = Water->SurfaceZ; }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.2 the street below: Priya %s, %d places for the staff, %d lost things, %d places for the bag, %d parts of the camp, %d lights over there"), *GetNameSafe(Priya), Holds.Num(), Lost.Num(),
		Places.Num(), PartSpots.Num(), WhiteLights.Num());
}

void ATDMissionBelow::PackAsPlanned()
{
	namespace P = TD::Mission::Plan;
	Have = FullPacks();
	const UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>();
	const FString Line = Game != nullptr ? Game->RecallAfter(TEXT("Plan_")) : FString();
	if (!Line.IsEmpty())
	{
		const P::Tables T = P::AsWritten(TCHAR_TO_UTF8(*Line));
		const P::Choice C = P::Read(T, TCHAR_TO_UTF8(*Line));
		const auto Goes = [&T, &C](const char* Id)
		{
			for (size_t I = 0; I < T.Things.size() && I < C.Has.size(); ++I) { if (T.Things[I].Id == Id) { return C.Has[I] != P::Carrier::Stays; } }
			return false;
		};
		Have.bGasMeter = Goes("Meter");
		Have.bStove = Goes("Stove");
		Have.bDryClothes = Goes("Clothes");
		Have.bTarpaulin = Goes("Tarp");
		Have.bBags = Goes("Bags");
		Have.bCamera = Goes("Camera");
		Have.bRelay = Goes("Relay");
		Have.bMoss = C.bMoss;
	}
	Logic = A22::Mission(Have);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.2 packs (%s): meter %d, stove %d, clothes %d, tarpaulin %d, bags %d, camera %d, relay %d, Moss %d"), Line.IsEmpty() ? TEXT("no plan: everything") : TEXT("as planned"),
		Have.bGasMeter, Have.bStove, Have.bDryClothes, Have.bTarpaulin, Have.bBags, Have.bCamera, Have.bRelay, Have.bMoss);
}

void ATDMissionBelow::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	PackAsPlanned();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.2 begins with the player at %s"), *Who->GetActorLocation().ToCompactString());
}

bool ATDMissionBelow::IsUsingPad() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return It->IsUsingPad(); }
	return false;
}

bool ATDMissionBelow::IsLampOn(const ATDCharacter* Who) const
{
	return Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() != TD::Gear::LampMode::Off && !Who->HeadLamp->GetLamp().IsDead();
}

void ATDMissionBelow::Shown(AActor* What, bool bThere) const
{
	if (What == nullptr) { return; }
	What->SetActorHiddenInGame(!bThere);
	What->SetActorEnableCollision(bThere);
	TArray<AActor*> On;
	What->GetAttachedActors(On);
	for (AActor* Other : On) { Other->SetActorHiddenInGame(!bThere); }
	TArray<ULightComponent*> Shine;
	What->GetComponents(Shine);
	for (ULightComponent* C : Shine) { C->SetVisibility(bThere); }
}

void ATDMissionBelow::Sound(const TCHAR* Path, const FVector& At, float Loud, float Pitch)
{
	const FString Name = FPaths::GetCleanFilename(Path);
	TObjectPtr<USoundBase>* Known = Heard.Find(Path);
	if (Known == nullptr)
	{
		Known = &Heard.Add(Path, LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/%s.%s"), Path, *Name), nullptr, LOAD_Quiet | LOAD_NoWarn));
		if (*Known == nullptr) { UE_LOG(LogTemp, Warning, TEXT("[TD mission] 2.2: no sound %s"), Path); }
	}
	if (*Known != nullptr) { UGameplayStatics::PlaySoundAtLocation(this, *Known, At, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fade); }
}

// ------------------------------------------------------------------ what he does
void ATDMissionBelow::HandleHold(ATDMissionSpot* Spot, float /*Progress*/)
{
	const int32 I = Holds.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; });
	if (I != INDEX_NONE)
	{
		Holding = I;
		Spot->Share = static_cast<float>(Logic.GetReading());
	}
}

void ATDMissionBelow::HandleHoldOff(ATDMissionSpot* /*Spot*/)
{
	Holding = -1;
}

void ATDMissionBelow::HandleSpot(ATDMissionSpot* Spot)
{
	Holding = -1;
	if (Spot == nullptr) { return; }
	const FVector At = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.2 used: %s"), *Spot->SpotId.ToString());
	UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>();
	for (int32 I = 0; I < Lost.Num(); ++I)
	{
		if (Lost[I] != Spot) { continue; }
		Used.Add(Spot);
		++Found;
		if (LostThings.IsValidIndex(I)) { Shown(LostThings[I], false); }
		if (Game != nullptr) { Game->Remember(Spot->SpotId); }
		Sound(TEXT("Craft/S_TD_Craft_Cloth"), At, 0.5f);
		return;
	}
	if (Spot == TakeBag)
	{
		bHasBag = true;
		Shown(KitBag, false);
		Sound(TEXT("Craft/S_TD_Craft_Cloth"), At, 0.9f, 0.8f);
		return;
	}
	for (int32 I = 0; I < Places.Num(); ++I)
	{
		if (Places[I].Spot != Spot) { continue; }
		if (bHasBag)
		{
			const FTDCampPlace& P = Places[I];
			bHasBag = false;
			BagAt = I;
			SiteNow = {TCHAR_TO_UTF8(*Spot->SpotId.ToString()), P.Loose, P.Line, P.Ways, P.Wind};
			if (KitBag != nullptr) { KitBag->SetActorLocation(P.At); }
			Shown(KitBag, true);
			Spot->Verb = FText::FromString(TEXT("Pick up"));
			Spot->SpotName = FText::FromString(TEXT("the bag"));
		}
		else if (BagAt == I)
		{
			bHasBag = true;
			BagAt = -1;
			Shown(KitBag, false);
			Spot->Verb = FText::FromString(TEXT("Put down"));
			Spot->SpotName = FText::FromString(TEXT("the bag here"));
		}
		Sound(TEXT("Craft/S_TD_Craft_Cloth"), At, 0.9f, bHasBag ? 0.9f : 0.72f);
		return;
	}
	for (int32 I = 0; I < PartSpots.Num() && I < A22::Parts; ++I)
	{
		if (PartSpots[I] != Spot) { continue; }
		Used.Add(Spot);
		bSetUp[I] = true;
		if (PartThings.IsValidIndex(I)) { Shown(PartThings[I], true); }
		for (AActor* It : CampLight) { Shown(It, true); }
		Sound(I == static_cast<int32>(A22::Part::Relay) ? TEXT("Craft/S_TD_Lamp_Switch") : TEXT("Craft/S_TD_Craft_Cloth"), At, 1.f, 0.85f);
		return;
	}
}

void ATDMissionBelow::OpenSpots()
{
	const auto Set = [this](ATDMissionSpot* Spot, bool bOpen)
	{
		const bool bWant = bOpen && !Used.Contains(Spot);
		if (Spot != nullptr && Spot->bEnabled != bWant) { Spot->SetEnabled(bWant); }
	};
	const bool bReady = LastStep == EStep::Survey && Instrument != nullptr && !Instrument->IsHidden();
	for (int32 I = 0; I < Holds.Num(); ++I) { Set(Holds[I], bReady && !Logic.HasReading(static_cast<A22::Station>(I))); }
	for (ATDMissionSpot* Spot : Lost) { Set(Spot, LastStep >= EStep::Street && LastStep <= EStep::Camp); }
	Set(TakeBag, LastStep == EStep::Place && !bHasBag && BagAt < 0);
	for (int32 I = 0; I < Places.Num(); ++I) { Set(Places[I].Spot, LastStep == EStep::Place && (bHasBag || BagAt == I)); }
	bool bOthers = true;
	for (int32 I = 0; I < PartSpots.Num() && I < A22::Parts; ++I)
	{
		const A22::Part P = static_cast<A22::Part>(I);
		const bool bLast = P == A22::Part::Relay;
		Set(PartSpots[I], LastStep == EStep::Camp && Logic.Needs(P) && !bSetUp[I] && (!bLast || bOthers));
		bOthers = bOthers && (bSetUp[I] || !Logic.Needs(P));
	}
}

// ------------------------------------------------------------------ people and things
UStaticMeshComponent* ATDMissionBelow::Give(const TSoftObjectPtr<UStaticMesh>& What) const
{
	UStaticMeshComponent* It = NewObject<UStaticMeshComponent>(Priya);
	It->SetStaticMesh(What.LoadSynchronous());
	It->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	It->RegisterComponent();
	return It;
}

void ATDMissionBelow::Reads(bool bNow)
{
	Priya->bFacesPlayer = !bNow;
	if (bNow) { Priya->SetActorRotation(FRotator(0.0, Instrument->GetActorRotation().Yaw, 0.0)); }
	Priya->Change((bNow ? LevelLoop : StandLoop).LoadSynchronous(), false, 0.8f);
	if (bNow && InHerHands.IsEmpty() && Priya->GetHuman() != nullptr)
	{
		for (int32 I = 0; I < HerNotes.Num(); ++I)
		{
			UStaticMeshComponent* It = Give(HerNotes[I]);
			Priya->GetHuman()->Fix(It, I == 0 ? TEXT("hand_l") : TEXT("hand_r"), FTransform::Identity);
			InHerHands.Add(It);
		}
	}
	for (UStaticMeshComponent* It : InHerHands) { It->SetVisibility(bNow); }
}

void ATDMissionBelow::TickHer(const ATDCharacter* Who, float DeltaSeconds)
{
	if (Priya == nullptr) { bPriya = true; return; }
	if (!bPriya)
	{
		// she comes down behind him, when he does not look
		if (LastStep != EStep::Street) { return; }
		DownFor += DeltaSeconds;
		const FVector To = HerFoot - Who->GetPawnViewLocation();
		const bool bLooks = (To.GetSafeNormal2D() | Who->GetControlRotation().Vector().GetSafeNormal2D()) > 0.35;
		if (DownFor < ComesAfter || (bLooks && DownFor < ComesAtLast)) { return; }
		bPriya = true;
		Priya->SetActorLocation(HerFoot + FVector(0.0, 0.0, 90.0));
		Shown(Priya, true);
		Sound(TEXT("S_TD_RopeCreak_02"), HerFoot + FVector(0.0, 0.0, 150.0), 0.9f);
		Sound(TEXT("Footsteps/S_TD_Step_Walk_03"), HerFoot, 1.f, 0.9f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.2: she is down"));
		return;
	}
	if (Instrument != nullptr && Instrument->IsHidden() && LastStep == EStep::Survey && FVector::Dist2D(Priya->GetActorLocation(), HerLevel) < 110.0)
	{
		// she never stops on the centimetre, so the tripod stands where her eye is, and not the other way round
		const FVector Feet = Priya->GetActorLocation() - FVector(0.0, 0.0, 90.0);
		const FVector Ahead = (Instrument->GetActorLocation() - Feet).GetSafeNormal2D();
		Instrument->SetActorLocationAndRotation(Feet + Ahead * EyeToAxis, FRotator(0.0, Ahead.Rotation().Yaw, 0.0));
		Shown(Instrument, true);
		Sound(TEXT("Cordon/S_TD_Cordon_Knock"), Instrument->GetActorLocation(), 0.5f, 1.3f);
		Priya->Stay();
		Priya->TurnTo(Instrument->GetActorLocation(), 600.f);
	}
	// while he holds the staff she bends over the eyepiece
	const bool bWants = LastStep == EStep::Survey && Holding >= 0 && Instrument != nullptr && !Instrument->IsHidden();
	if (bWants != bReads && !LevelLoop.IsNull() && !StandLoop.IsNull())
	{
		bReads = bWants;
		Reads(bReads);
	}
	// and once the camp stands she sits down by the lantern, with a mug
	const bool bMats = bSetUp[static_cast<int32>(A22::Part::Bags)] || bSetUp[static_cast<int32>(A22::Part::Tarpaulin)];
	if (LastStep >= EStep::Camp && bMats && !SitLoop.IsNull() && !HerSeat.IsZero() && !bSeated)
	{
		bool bAll = true;
		for (int32 I = 0; I < A22::Parts; ++I) { bAll = bAll && (bSetUp[I] || !Logic.Needs(static_cast<A22::Part>(I))); }
		if (bAll && !bToSeat) { bToSeat = true; Priya->GoTo(HerSeat); }
		if (bToSeat && FVector::Dist2D(Priya->GetActorLocation(), HerSeat) < 45.0)
		{
			bSeated = true;
			Priya->Stay();
			Priya->bFacesPlayer = false;
			Priya->SetActorRotation(FRotator(0.0, StreetAlong.Rotation().Yaw + 14.0, 0.0));
			Priya->Change(SitLoop.LoadSynchronous(), true, 1.3f);
		}
	}
	if (bSeated && !bMug && !HerMug.IsNull() && (SeatedFor += DeltaSeconds) > 1.4f)
	{
		bMug = true;
		UStaticMeshComponent* Mug = Give(HerMug);
		Mug->AttachToComponent(Priya->GetRootComponent(), FAttachmentTransformRules::KeepRelativeTransform);
		Mug->SetRelativeLocation(FVector(35.8, 7.6, 43.6 - ATDPerson::SitsAt));      // where AS_TD_Priya_Sit has her right hand
	}
}

void ATDMissionBelow::TickStaff(const ATDCharacter* Who, float DeltaSeconds)
{
	if (LastStep == EStep::Survey && Holding >= 0 && Holding != StaffAt && Holds.IsValidIndex(Holding) && Staff != nullptr)
	{
		StaffAt = Holding;
		const FVector Foot = Holds[Holding]->GetActorLocation() - FVector(0.0, 0.0, SpotUp);
		Staff->SetActorLocationAndRotation(Foot, FRotator(0.0, (HerLevel - Foot).Rotation().Yaw, 0.0));
		Shown(Staff, true);
		Sound(TEXT("Cordon/S_TD_Cordon_Knock"), Foot, 0.6f, 1.1f);
	}
	// the dot of light by which she reads: only in the dark, and never quite still
	const bool bDot = LastStep == EStep::Survey && Holding >= 0 && !IsLampOn(Who) && Staff != nullptr;
	if (Dot != nullptr)
	{
		if (Dot->IsHidden() == bDot) { Shown(Dot, bDot); }
		if (bDot)
		{
			const float T = GetWorld()->GetTimeSeconds();
			const FVector Face = Staff->GetActorForwardVector(), Side = Staff->GetActorRightVector();
			Dot->SetActorLocation(Staff->GetActorLocation() + Face * 3.2 + Side * (0.9 * FMath::Sin(T * 1.9f) + 0.4 * FMath::Sin(T * 5.3f)) + FVector(0.0, 0.0, DotUp + 0.8 * FMath::Sin(T * 1.3f + 0.7f)));
		}
	}
	// something drips, all the time, until it does not
	if (!bDripStopped && (DripIn -= DeltaSeconds) <= 0.f)
	{
		DripIn = FMath::FRandRange(1.15f, 1.35f);
		Sound(TEXT("Permit/S_TD_Permit_Drip_02"), DripAt, 0.8f, FMath::FRandRange(0.94f, 1.05f));
	}
}

void ATDMissionBelow::TickWater(float DeltaSeconds)
{
	if (Water == nullptr || FMath::IsNearlyEqual(Rise, RiseTo, 0.01f)) { return; }
	const float Before = Rise;
	Rise = FMath::FInterpConstantTo(Rise, RiseTo, DeltaSeconds, 0.35f);
	Water->SurfaceZ = WaterWas + Rise;
	for (AActor* Plane : WaterPlanes) { if (Plane != nullptr) { Plane->AddActorWorldOffset(FVector(0.0, 0.0, Rise - Before)); } }
}

// ------------------------------------------------------------------ every frame
void ATDMissionBelow::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr || Who->Rope == nullptr) { return; }
	BindTo(Who);
	if (!bHung)
	{
		// it begins on the rope
		bHung = true;
		if (LastStep == EStep::Hang && !HangAt.IsZero())
		{
			Who->SetActorLocation(HangAt + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()), false, nullptr, ETeleportType::TeleportPhysics);
			Who->Rope->ClipIn(AnchorAt, static_cast<float>(FVector::Dist(AnchorAt, Who->GetActorLocation())) + 12.f);
			Who->Rope->SlackenFromHere(6.f);
			if (PC != nullptr) { PC->SetControlRotation(FRotator(-14.0, StreetAlong.Rotation().Yaw, 0.0)); }
			if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); }
		}
	}
	const FVector At = Who->GetActorLocation();
	const bool bRope = Who->Rope->IsClippedIn();
	const bool bStands = bRope ? !Who->Rope->IsWeighted() : Who->GetCharacterMovement()->IsMovingOnGround();

	A22::Input In;
	In.bFeet = bStands && At.Z < HangAt.Z - 300.0;
	In.bDown = In.bFeet && !bRope;
	In.bHerDown = bPriya;
	In.Holds = Holding;
	In.bLamp = IsLampOn(Who);
	In.Found = Found;
	In.BagAt = BagAt;
	In.Site = BagAt >= 0 ? &SiteNow : nullptr;
	for (int32 I = 0; I < A22::Parts; ++I) { In.bSetUp[I] = bSetUp[I]; }
	In.bSeen = LastStep == EStep::Lights && ((LightsAt - Who->GetPawnViewLocation()).GetSafeNormal() | Who->GetControlRotation().Vector()) > 0.94;
	In.bSpoken = Who->Radio != nullptr && Who->Radio->IsTalking();
	const FString Toast = Who->Interaction != nullptr ? Who->Interaction->GetToast().ToString() : FString();
	In.bBusy = (Who->Talk != nullptr && Who->Talk->IsTalking()) || (Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract() && Holding < 0) || (!Toast.IsEmpty() && Toast != LastPrompt);
	const std::vector<A22::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.2 step: %s; numbers %d, found %d, bag at %d, moved %d times"), UTF8_TO_TCHAR(A22::StepName(LastStep)), Logic.Readings(), Found, BagAt, Logic.GetMoved());
		if (Priya != nullptr && bPriya)
		{
			if (LastStep == EStep::Survey) { Priya->GoTo(HerLevel); }
			if (LastStep == EStep::Place)
			{
				// she packs the instrument up and comes along
				Shown(Instrument, false);
				Shown(Staff, false);
				Priya->Stay();
				Priya->Follow(TFunction<double(const FVector&)>());
			}
			if (LastStep == EStep::Camp) { Priya->GoTo(HerCamp); }
			if (LastStep == EStep::Lights && !bSeated) { Priya->TurnTo(LightsAt, 120.f); }
		}
	}
	for (const A22::Cue& Cue : Cues) { Act(Cue, Who); }
	OpenSpots();
	TickHer(Who, DeltaSeconds);
	TickStaff(Who, DeltaSeconds);
	TickWater(DeltaSeconds);
	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD m22] auto: does not go on to the next mission")); }
			else if (!Game->MissionDone(TEXT("M22"), 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionBelow::Act(const A22::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	const FVector Here = Places.IsValidIndex(BagAt) ? Places[BagAt].At : Who->GetActorLocation();
	switch (Cue.Kind)
	{
	case A22::CueKind::Radio:
	case A22::CueKind::Say:
		if (Who->Radio != nullptr)
		{
			const bool bAloud = Cue.Kind == A22::CueKind::Say;
			const bool bOk = bAloud ? Who->Radio->SayAloud(FName(*Text)) : Who->Radio->Say(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), bAloud ? TEXT("aloud") : TEXT("radio"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A22::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A22::CueKind::Reading:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.2: number %d of three, at place %.0f"), Logic.Readings(), Cue.Number);
		if (Who->Interaction != nullptr && Holding >= 0) { Who->Interaction->StopHold(false); }
		Holding = -1;
		break;
	case A22::CueKind::Heard:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.2: in the dark, %.0f"), Cue.Number);
		if (Cue.Number < 1.5) { bDripStopped = true; }
		else { Sound(TEXT("Creature/S_TD_Glim_Skitter"), NoiseAt, 0.55f, 0.8f); }
		break;
	case A22::CueKind::Sign:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.2: the place answers, sign %.0f"), Cue.Number);
		if (SiteNow.Line >= 0.0)
		{
			RiseTo += Cue.Number > 1.5 ? 2.5f : 1.5f;
			Sound(TEXT("Permit/S_TD_Permit_Drip_03"), Here, 1.f, 0.8f);
		}
		else
		{
			Sound(Cue.Number > 1.5 ? TEXT("Bus/S_TD_Rock_Trickle_02") : TEXT("Bus/S_TD_Rock_Trickle_01"), Here + FVector(0.0, 0.0, 380.0), Cue.Number > 1.5 ? 1.f : 0.7f);
			if (Cue.Number > 1.5) { Sound(TEXT("Cut/S_TD_Cut_Knock_China"), Here + FVector(40.0, 60.0, 0.0), 1.f); }
		}
		break;
	case A22::CueKind::WhiteLights:
		bLightsOn = true;
		for (AActor* It : WhiteLights) { Shown(It, true); }
		Sound(TEXT("Craft/S_TD_Lamp_Switch"), LightsAt, 1.f, 0.6f);
		break;
	case A22::CueKind::Shade:
		if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); }
		for (AActor* It : CampLight) { Shown(It, false); }
		break;
	case A22::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.2 done; %s, %d things for the box"), Cue.Number > 0.5 ? TEXT("they sleep") : TEXT("one of them sits up"), Found);
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(TEXT("Camp1")); }
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 2.2f, FLinearColor::Black, true, true); }
			PC->SetIgnoreMoveInput(true);
		}
		HomeIn = 3.f;
		break;
	}
}

// ------------------------------------------------------------------ TD_M22
void ATDMissionBelow::Command(const TArray<FString>& Args)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Args.Num() == 0 || Args[0] == TEXT("step"))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m22] step %s; numbers %d, found %d, bag at %d"), UTF8_TO_TCHAR(A22::StepName(Logic.GetStep())), Logic.Readings(), Found, BagAt);
		return;
	}
	if (Args[0] == TEXT("packs") && Args.Num() > 1)
	{
		if (Args[1] == TEXT("planned")) { PackAsPlanned(); return; }
		Have = Args[1] == TEXT("bare") ? A22::Packs() : FullPacks();
		Logic = A22::Mission(Have);
		UE_LOG(LogTemp, Display, TEXT("[TD m22] packs: %s"), *Args[1]);
		return;
	}
	if (Args[0] == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep To = A22::StepFromName(TCHAR_TO_UTF8(*Args[1]));
		if (To == EStep::Done) { UE_LOG(LogTemp, Display, TEXT("[TD m22] no step called %s"), *Args[1]); return; }
		if (To > EStep::Hang)
		{
			if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
			const FVector Feet = To >= EStep::Camp && Places.Num() > 0 ? Places.Last().At - StreetAlong * 160.0 : HerFoot + StreetAlong * 220.0;
			Who->GetCharacterMovement()->StopMovementImmediately();
			Who->SetActorLocation(Feet + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 12.0), false, nullptr, ETeleportType::TeleportPhysics);
		}
		if (To > EStep::Street && Priya != nullptr)
		{
			bPriya = true;
			Shown(Priya, true);
			const FVector Feet = To == EStep::Survey ? HerLevel : To == EStep::Place ? HerFoot : HerCamp;
			Priya->SetActorLocation(Feet + FVector(0.0, 0.0, 90.0));
			if (To == EStep::Survey) { Shown(Instrument, true); }
		}
		if (To >= EStep::Camp && Places.Num() > 0)
		{
			BagAt = Places.Num() - 1;
			if (KitBag != nullptr) { KitBag->SetActorLocation(Places.Last().At); }
			Shown(KitBag, true);
		}
		for (const A22::Cue& Cue : Logic.GoTo(To)) { Act(Cue, Who); }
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
		UE_LOG(LogTemp, Display, TEXT("[TD m22] auto from stage %d"), AutoStage);
	}
}

void ATDMissionBelow::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m22] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionBelow::AutoLook(ATDCharacter* Who, const FVector& At) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((At - Who->GetPawnViewLocation()).Rotation()); }
}

// The whole mission by itself, through the functions the keys use.
void ATDMissionBelow::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f || Who->Interaction == nullptr) { return; }
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m22] auto: NOT there after %.0f s, step %s"), Longest, UTF8_TO_TCHAR(A22::StepName(LastStep))); }
		return true;
	};
	const auto Use = [this, Who](AActor* Target, const TCHAR* What)
	{
		const bool bSeen = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m22] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
	};
	const auto WalkTo = [this, Who, DeltaSeconds](const FVector& To, double Near, float Longest)
	{
		const FVector Here = Who->GetActorLocation();
		const double Left = FVector::Dist2D(Here, To);
		if (Left < Near) { return true; }
		if (!To.Equals(AutoGoal, 1.0)) { AutoGoal = To; AutoBest = Left + 10.0; AutoStill = 0.f; }
		AutoStill = Left < AutoBest - 4.0 ? 0.f : AutoStill + DeltaSeconds;
		AutoBest = FMath::Min(AutoBest, Left);
		if (AutoStill > 1.2f) { Who->Jump(); AutoStill = 0.f; }
		if (AutoClock > Longest)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD m22] feet: STUCK at %s, %.0f cm from %s"), *Here.ToCompactString(), Left, *To.ToCompactString());
			AutoShot(TEXT("stuck"));
			Who->SetActorLocation(To + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 10.0), false, nullptr, ETeleportType::TeleportPhysics);
			return true;
		}
		AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 12.0));
		Who->AddMovementInput((To - Here).GetSafeNormal2D(), 1.f);
		return false;
	};
	const auto Go = [&](const AActor* To, double Stand)
	{
		if (To == nullptr) { return true; }
		const FVector Aim = To->GetActorLocation();
		return WalkTo(Aim + (Who->GetActorLocation() - Aim).GetSafeNormal2D() * (Stand - 15.0), 25.0, 14.f);
	};
	const auto Eyes = [&](const AActor* To) { if (To != nullptr) { AutoLook(Who, To->GetActorLocation()); } };
	// the Nth of his ways; true once he has come to its end
	const auto Along = [&](int32 Which)
	{
		int32 I = 0;
		for (int32 N = 0; N < Which && I < Way.Num(); ++I) { N += Way[I].IsZero() ? 1 : 0; }
		I += AutoPlace;
		if (!Way.IsValidIndex(I) || Way[I].IsZero()) { AutoPlace = 0; return true; }
		if (WalkTo(Way[I], 55.0, 16.f)) { ++AutoPlace; AutoClock = 0.f; }
		return false;
	};
	const auto Lamp = [&](bool bOn) { if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(bOn ? TD::Gear::LampMode::White : TD::Gear::LampMode::Off); } };
	ATDRopeTestHarness* Harness = nullptr;
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { Harness = *It; break; }
	const bool bRope = Who->Rope->IsClippedIn();
	// at each station: there, the staff, the dark, the number
	const auto Measure = [&](int32 I, int32 Sub)
	{
		ATDMissionSpot* S = Holds.IsValidIndex(I) ? Holds[I].Get() : nullptr;
		switch (Sub)
		{
		case 0: if (Along(I)) { AutoNext(0.4f); } return;
		case 1: if (Go(S, 95.0)) { Eyes(S); AutoNext(0.8f); } return;
		case 2: AutoShot(I == 0 ? TEXT("the first place for the staff") : I == 1 ? TEXT("the second") : TEXT("the third")); Use(S, TEXT("the staff")); AutoNext(2.5f); return;
		case 3: Lamp(false); AutoNext(4.f); return;
		case 4: AutoShot(TEXT("in the dark")); AutoNext(0.2f); return;
		default: if (Until(Logic.HasReading(static_cast<A22::Station>(I)), 26.f)) { Lamp(true); AutoNext(2.f); } return;
		}
	};
	const auto PutBag = [&](int32 I, const TCHAR* What)
	{
		ATDMissionSpot* S = Places.IsValidIndex(I) ? Places[I].Spot.Get() : nullptr;
		const bool bWasHere = AutoPlace > 0;
		if (bWasHere && (bAutoPut ? BagAt == I : BagAt < 0)) { AutoPlace = 0; AutoNext(1.f); return; }
		if (Who->Interaction->IsHoldingInteract()) { AutoWait = 0.2f; return; }
		if (AutoClock > 24.f) { AutoPlace = 0; AutoNext(0.1f); return; }
		if (Go(S, 95.0)) { if (!bWasHere) { bAutoPut = BagAt < 0; AutoPlace = 1; } Eyes(S); Use(S, What); AutoWait = 1.2f; }
	};
	switch (AutoStage)
	{
	case 0: AutoNext(5.f); break;
	case 1: AutoShot(TEXT("on the last pitch")); AutoLook(Who, HerFoot + StreetAlong * 500.0); if (Harness != nullptr) { Harness->ScriptRope(TEXT("down"), 90.f); } AutoNext(6.f); break;
	case 2: AutoShot(TEXT("over the roofs")); AutoNext(1.f); break;
	case 3: if (Until(!Who->Rope->IsWeighted(), 80.f)) { AutoNext(1.2f); } break;
	case 4: AutoShot(TEXT("on the street")); if (Harness != nullptr) { Harness->ScriptRope(TEXT("down"), 2.f); } AutoNext(2.4f); break;
	case 5: if (bRope && Harness != nullptr) { Harness->ScriptRope(TEXT("out"), 0.f); } AutoNext(1.f); break;
	case 6: AutoPlace = 0; if (Until(LastStep >= EStep::Street, 10.f)) { AutoLook(Who, Who->GetPawnViewLocation() + StreetAlong * 800.0 - FVector(0.0, 0.0, 60.0)); AutoNext(2.f); } break;
	case 7: AutoShot(TEXT("what fell in one piece")); AutoNext(0.5f); break;
	case 8: if (Until(bPriya, 40.f)) { AutoNext(1.f); } break;
	case 9: if (Priya != nullptr) { AutoLook(Who, Priya->GetActorLocation() + FVector(0.0, 0.0, 58.0)); } AutoNext(1.f); break;
	case 10: AutoShot(TEXT("she is down")); AutoNext(0.5f); break;
	case 11: if (Until(LastStep >= EStep::Survey && Instrument != nullptr && !Instrument->IsHidden(), 60.f)) { AutoNext(1.f); } break;
	case 12: case 13: case 14: case 15: case 16: case 17: Measure(0, AutoStage - 12); break;
	case 18: if (Lost.Num() == 0 || Used.Contains(Lost[0])) { AutoNext(0.5f); } else if (Go(Lost[0], 95.0)) { Eyes(Lost[0]); Use(Lost[0], TEXT("what somebody left")); AutoWait = 0.8f; if (AutoClock > 30.f) { AutoNext(0.1f); } } break;
	case 19: case 20: case 21: case 22: case 23: case 24: Measure(1, AutoStage - 19); break;
	case 25: case 26: case 27: case 28: case 29: case 30: Measure(2, AutoStage - 25); break;
	case 31: if (Until(LastStep >= EStep::Place, 40.f)) { AutoNext(1.f); } break;
	case 32: if (Along(3)) { AutoNext(0.3f); } break;
	case 33: if (bHasBag) { AutoNext(0.5f); } else if (Go(TakeBag, 95.0)) { Eyes(TakeBag); Use(TakeBag, TEXT("the bag")); AutoWait = 1.f; if (AutoClock > 30.f) { AutoNext(0.1f); } } break;
	case 34: if (Along(4)) { AutoNext(0.3f); } break;
	case 35: PutBag(0, TEXT("put it down under the gutter")); break;
	case 36: if (Until(BagAt < 0 || AutoClock > 19.f, 30.f)) { AutoShot(TEXT("a bad place")); AutoNext(0.5f); } break;
	case 37: PutBag(0, TEXT("pick it up again")); break;
	case 38: if (Along(5)) { AutoNext(0.3f); } break;
	case 39: PutBag(Places.Num() - 1, TEXT("put it down at the top of the street")); break;
	case 40: if (Until(LastStep >= EStep::Camp, 40.f)) { AutoNext(1.f); } break;
	case 41: case 42: case 43: case 44:
	{
		const int32 I = AutoStage - 41;
		ATDMissionSpot* S = PartSpots.IsValidIndex(I) ? PartSpots[I].Get() : nullptr;
		if (S == nullptr || bSetUp[I] || !Logic.Needs(static_cast<A22::Part>(I))) { AutoNext(0.5f); }
		else if (Who->Interaction->IsHoldingInteract()) { AutoWait = 0.2f; }
		else if (Go(S, 100.0)) { Eyes(S); Use(S, TEXT("a part of the camp")); AutoWait = 1.f; if (AutoClock > 24.f) { AutoNext(0.1f); } }
		break;
	}
	case 45: if (WalkTo(HerCamp + StreetAlong * 380.0, 60.0, 14.f)) { if (Places.Num() > 0) { AutoLook(Who, Places.Last().At + FVector(0.0, 0.0, 70.0)); } AutoNext(1.5f); } break;
	case 46: AutoShot(TEXT("Camp 1")); AutoNext(0.5f); break;
	case 47: if (Until(LastStep >= EStep::Lights, 60.f)) { AutoNext(3.f); } break;
	case 48: AutoLook(Who, LightsAt); AutoNext(1.5f); break;
	case 49: AutoShot(TEXT("the other side")); AutoNext(0.5f); break;
	case 50: AutoLook(Who, LightsAt); if (Until(LastStep >= EStep::Done, 60.f)) { AutoNext(4.f); } break;
	default:
		UE_LOG(LogTemp, Display, TEXT("[TD m22] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A22::StepName(LastStep)), AutoShots);
		bAuto = false;
		if (bQuits) { if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ConsoleCommand(TEXT("quit")); } }
		break;
	}
}
