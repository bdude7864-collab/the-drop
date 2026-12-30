// THE DROP - mission 2.1 in a level. See TDMissionPermit.h.
#include "Mission/TDMissionPermit.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/LightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Mission/TDPlanTable.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"

#define LOCTEXT_NAMESPACE "TDMissionPermit"

namespace
{
	namespace A21 = TD::Mission::Permit;

	FAutoConsoleCommandWithWorldAndArgs CommandM21(TEXT("TD_M21"), TEXT("Mission 2.1: TD_M21 step | goto <step> | auto [quit] [from <stage>]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionPermit> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m21] no mission 2.1 in this level"));
		}));

	const TCHAR* const Heard21[] = {TEXT("Plug"), TEXT("Tube_01"), TEXT("Tube_02"), TEXT("Tube_03"), TEXT("Hands"), TEXT("Knife"), TEXT("Peg"), TEXT("Clamp"), TEXT("Vane"), TEXT("Box"), TEXT("Kettle"),
		TEXT("Drip_01"), TEXT("Drip_02"), TEXT("Drip_03"), TEXT("Breath")};
	constexpr int32 BulbBay = 4, ShelfBay = 5;
	constexpr float WindKnots = 11.4f;

	// How a strip light starts: a flash for every try of its starter, then it holds.
	float TubeAt(float Since, int32 Tries)
	{
		float At = 0.f;
		for (int32 I = 0; I < Tries; ++I)
		{
			const float Flash = 0.07f + 0.05f * FMath::Frac(FMath::Sin(I * 91.7f + Tries) * 437.6f);
			if (Since < At) { return 0.f; }
			if (Since < At + Flash) { return 0.42f; }
			At += 0.24f + 0.32f * FMath::Frac(FMath::Sin(I * 37.3f + Tries * 5.1f) * 913.1f);
		}
		return Since < At ? 0.f : FMath::Lerp(0.55f, 1.f, FMath::Clamp((Since - At) / 1.8f, 0.f, 1.f));
	}
}

ATDMissionPermit::ATDMissionPermit()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ATDMissionPermit::BeginPlay()
{
	Super::BeginPlay();
	for (const TCHAR* Name : Heard21)
	{
		const FString Path = FString::Printf(TEXT("/Game/TheDrop/Audio/Permit/S_TD_Permit_%s.S_TD_Permit_%s"), Name, Name);
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn)) { Sounds.Add(Name, S); }
		else { UE_LOG(LogTemp, Warning, TEXT("[TD mission] 2.1: no sound %s"), *Path); }
	}
	Fade = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fade->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(260.0, 0.0, 0.0);
	A.FalloffDistance = 3000.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;

	TArray<ATDMissionSpot*> All = {CutRope.Get(), TakeMast.Get(), SetMast.Get(), TurnMast.Get(), PutBox.Get(), Table.Get(), Seat.Get(), ClipIn.Get()};
	for (const TObjectPtr<ATDMissionSpot>& S : Plugs) { All.Add(S.Get()); }
	for (const TObjectPtr<ATDMissionSpot>& S : Ropes) { All.Add(S.Get()); }
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionPermit::HandleSpot);
		Spot->OnHoldProgress.AddUObject(this, &ATDMissionPermit::HandleHold);
		Spot->OnHoldCancelled.AddUObject(this, &ATDMissionPermit::HandleHoldOff);
	}
	if (Table != nullptr) { Table->OnAsked.AddUObject(this, &ATDMissionPermit::HandleAsked); }

	for (int32 I = 0; I < Lamps.Num(); ++I)
	{
		FLamp& L = Glows.AddDefaulted_GetRef();
		L.bBulb = LampBay.IsValidIndex(I) && LampBay[I] >= BulbBay;
		if (Lamps[I] == nullptr) { continue; }
		TArray<UStaticMeshComponent*> Parts;
		Lamps[I]->GetComponents(Parts);
		for (UStaticMeshComponent* Part : Parts)
		{
			for (int32 M = 0; M < Part->GetNumMaterials(); ++M)
			{
				float Full = 0.f;
				if (Part->GetMaterial(M) == nullptr || !Part->GetMaterial(M)->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Glow")), Full)) { continue; }
				UMaterialInstanceDynamic* Mine = Part->CreateDynamicMaterialInstance(M);
				KeepSkins.Add(Mine);
				L.Skin.Add(Mine);
				L.SkinFull.Add(Full > 0.f ? Full : 1.f);
			}
		}
		TArray<ULightComponent*> Shine;
		Lamps[I]->GetComponents(Shine);
		TArray<AActor*> On;
		Lamps[I]->GetAttachedActors(On);
		for (const AActor* Other : On)
		{
			TArray<ULightComponent*> More;
			Other->GetComponents(More);
			Shine.Append(More);
		}
		for (ULightComponent* C : Shine)
		{
			L.Light.Add(C);
			L.LightFull.Add(C->Intensity);
		}
	}
	TickLamps(0.f);

	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->GetLevel() != GetLevel()) { continue; }
		TArray<ULightComponent*> Skies;
		It->GetComponents(Skies);
		for (ULightComponent* C : Skies)
		{
			if (C->IsA<UDirectionalLightComponent>() || C->IsA<USkyLightComponent>()) { Dusk.Emplace(C, C->Intensity); }
		}
	}
	for (AActor* It : Proof) { Shown(It, false); }
	for (AActor* It : Box) { Shown(It, false); }
	for (AActor* It : OnPegs) { Shown(It, false); }
	Shown(MastStands, false);
	Shown(Moss, false);
	for (AActor* It : WithMoss) { Shown(It, false); }
	for (AActor* It : Steam) { Shown(It, false); }
	if (Priya != nullptr) { Priya->TalkFirst = TEXT("M21_Priya_01"); }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.1 permit: Priya %s with %d places, Moss %s, lamps %d, plugs %d, ropes %d (%d coils, %d on pegs), mast %s %s, box %d, table %s, wall %d, seat %s, clip %s, drips %d"),
		*GetNameSafe(Priya), PriyaWay.Num(), *GetNameSafe(Moss), Lamps.Num(), Plugs.Num(), Ropes.Num(), Coils.Num(), OnPegs.Num(), *GetNameSafe(MastLies), *GetNameSafe(MastStands), Box.Num(),
		*GetNameSafe(Table), Proof.Num(), *GetNameSafe(Seat), *GetNameSafe(ClipIn), Drips.Num());
}

void ATDMissionPermit::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UTDTalkComponent* Talk = BoundTalk.Get()) { Talk->OnOutcome.RemoveAll(this); }
	Super::EndPlay(EndPlayReason);
}

void ATDMissionPermit::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	if (UTDTalkComponent* Old = BoundTalk.Get()) { Old->OnOutcome.RemoveAll(this); }
	BoundTalk = Who->Talk.Get();
	if (Who->Talk != nullptr) { Who->Talk->OnOutcome.AddUObject(this, &ATDMissionPermit::HandleOutcome); }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.1 begins with the player at %s"), *Who->GetActorLocation().ToCompactString());
}

bool ATDMissionPermit::IsUsingPad() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return It->IsUsingPad(); }
	return false;
}

void ATDMissionPermit::Shown(AActor* What, bool bThere) const
{
	if (What == nullptr) { return; }
	What->SetActorHiddenInGame(!bThere);
	What->SetActorEnableCollision(bThere);
}

void ATDMissionPermit::Sound(const TCHAR* What, const FVector& At, float Loud, float Pitch)
{
	if (USoundBase* S = Sounds.FindRef(What)) { UGameplayStatics::PlaySoundAtLocation(this, S, At, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fade); }
}

// ------------------------------------------------------------------ what he does
void ATDMissionPermit::HandleOutcome(FName Outcome, AActor* /*With*/)
{
	const FString What = Outcome.ToString();
	if (What == TEXT("M21_Met")) { bMet = true; }
	if (What == TEXT("M21_Wall")) { Tag = A21::Tag::OnTheWall; }
	if (What == TEXT("M21_Quiet")) { Tag = A21::Tag::KeptQuiet; }
	if (bMet && Tag == A21::Tag::Unknown && LastStep < EStep::Proof && Priya != nullptr) { Priya->TalkFirst = NAME_None; }
	if (Tag != A21::Tag::Unknown)
	{
		if (Priya != nullptr) { Priya->TalkFirst = NAME_None; }
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(Tag == A21::Tag::OnTheWall ? TEXT("PriyaHasTag") : TEXT("PriyaToldNothing")); }
		if (Tag == A21::Tag::OnTheWall) { for (AActor* It : Proof) { Shown(It, true); } }
	}
}

void ATDMissionPermit::HandleHold(ATDMissionSpot* Spot, float Progress)
{
	if (Spot == TurnMast) { return; }
	if (Holding.Get() == Spot) { return; }
	Holding = Spot;
	const FVector At = Spot->GetActorLocation();
	if (Ropes.Contains(Spot)) { Sound(TEXT("Hands"), At, 0.9f); }
	else if (Spot == CutRope) { Sound(TEXT("Knife"), At, 0.9f); }
	else if (Spot == SetMast) { Sound(TEXT("Clamp"), At, 0.9f); }
}

void ATDMissionPermit::HandleHoldOff(ATDMissionSpot* /*Spot*/)
{
	Holding.Reset();
}

void ATDMissionPermit::HandleSpot(ATDMissionSpot* Spot)
{
	Holding.Reset();
	if (Spot == nullptr) { return; }
	const FVector At = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.1 used: %s"), *Spot->SpotId.ToString());
	if (Spot != Table && Spot != TurnMast) { Used.Add(Spot); }
	if (Plugs.Contains(Spot))
	{
		++Plugged;
		PlugOrder.Add(Plugs.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; }));
		Sound(TEXT("Plug"), At, 1.f);
		return;
	}
	const int32 Rope = Ropes.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; });
	const auto Hang = [this](int32 I)
	{
		++Hung;
		if (Coils.IsValidIndex(I)) { Shown(Coils[I], false); }
		if (OnPegs.IsValidIndex(I) && OnPegs[I] != nullptr)
		{
			Shown(OnPegs[I], true);
			Sound(TEXT("Peg"), OnPegs[I]->GetActorLocation(), 0.9f);
		}
	};
	if (Rope != INDEX_NONE || Spot == CutRope)
	{
		if (Rope == BadRope)
		{
			bFlaw = true;
			++Checked;
		}
		else if (Spot == CutRope)
		{
			bCut = true;
			Hang(BadRope);
		}
		else
		{
			++Checked;
			Hang(Rope);
		}
		if (Table != nullptr)
		{
			// the table knows what his hands know
			TD::Mission::Plan::Tables T = Table->Desk.T;
			if (Rope != INDEX_NONE && Rope < static_cast<int32>(T.Ropes.size())) { T.Ropes[static_cast<size_t>(Rope)].bChecked = true; }
			if (Spot == CutRope) { TD::Mission::Plan::Cut(T, BadRope); }
			Table->Desk.Take(T);
		}
		return;
	}
	if (Spot == TakeMast) { bHasMast = true; Shown(MastLies, false); }
	else if (Spot == SetMast)
	{
		bMast = true;
		Shown(MastStands, true);
		if (MastStands != nullptr) { MastStands->SetActorRotation(FRotator(0.0, WindYaw + 128.0, 0.0)); }
	}
	else if (Spot == PutBox)
	{
		bBox = true;
		for (AActor* It : Box) { Shown(It, true); }
		Sound(TEXT("Box"), At, 1.f);
		Light(ShelfBay, false);
	}
	else if (Spot == Seat) { bSat = true; }
	else if (Spot == ClipIn) { bOnRope = true; }
}

void ATDMissionPermit::HandleAsked(int32 InFaults)
{
	bAsked = true;
	Faults = InFaults;
}

void ATDMissionPermit::OpenSpots()
{
	const auto Set = [this](ATDMissionSpot* Spot, bool bOpen)
	{
		const bool bWant = bOpen && !Used.Contains(Spot);
		if (Spot != nullptr && Spot->bEnabled != bWant) { Spot->SetEnabled(bWant); }
	};
	const bool bWork = LastStep == EStep::Brink || LastStep == EStep::Set;
	for (ATDMissionSpot* Spot : Plugs) { Set(Spot, bWork); }
	for (ATDMissionSpot* Spot : Ropes) { Set(Spot, bWork); }
	Set(CutRope, bWork && bFlaw && !bCut);
	Set(TakeMast, bWork);
	Set(SetMast, bWork && bHasMast);
	Set(TurnMast, bWork && bMast && !Logic.HasForecast());
	Set(PutBox, bWork);
	Set(Table, LastStep >= EStep::Table);
	Set(Seat, LastStep == EStep::Evening);
	Set(ClipIn, LastStep == EStep::Go);
}

// ------------------------------------------------------------------ light
void ATDMissionPermit::Light(int32 Bay, bool bAtOnce)
{
	int32 N = 0;
	for (int32 I = 0; I < Glows.Num(); ++I)
	{
		if (!LampBay.IsValidIndex(I) || LampBay[I] != Bay || Glows[I].Since >= 0.f || (I == BadLamp && Bay < BulbBay)) { continue; }
		FLamp& L = Glows[I];
		L.Tries = bAtOnce || L.bBulb ? 0 : FMath::RandRange(1, 3);
		L.Wait = bAtOnce || L.bBulb ? 0.f : FMath::FRandRange(0.05f, 0.9f);
		L.Since = bAtOnce ? 30.f : 0.f;
		if (!bAtOnce && !L.bBulb && N < 3 && Lamps[I] != nullptr)
		{
			const TCHAR* const Start[] = {TEXT("Tube_01"), TEXT("Tube_02"), TEXT("Tube_03")};
			Sound(Start[N % 3], Lamps[I]->GetActorLocation(), 0.55f, FMath::FRandRange(0.95f, 1.06f));
		}
		++N;
	}
}

void ATDMissionPermit::TickLamps(float DeltaSeconds)
{
	for (int32 I = 0; I < Glows.Num(); ++I)
	{
		FLamp& L = Glows[I];
		float Want = 0.f;
		if (L.Since >= 0.f)
		{
			L.Since += DeltaSeconds;
			const float S = L.Since - L.Wait;
			if (I == BadLamp)
			{
				// it tries, and gives up; what is left is the glow at its ends
				Want = S < 0.f ? 0.f : FMath::Min(TubeAt(S, 7), 0.42f) * (S < 3.2f ? 1.f : 0.f);
				if (S > 0.f && Want <= 0.f) { Want = 0.012f; }
			}
			else { Want = S < 0.f ? 0.f : L.bBulb ? FMath::Clamp(S / 0.25f, 0.f, 1.f) : TubeAt(S, L.Tries); }
		}
		if (FMath::IsNearlyEqual(Want, L.Now, 0.002f)) { continue; }
		L.Now = Want;
		for (int32 K = 0; K < L.Skin.Num(); ++K) { if (UMaterialInstanceDynamic* M = L.Skin[K].Get()) { M->SetScalarParameterValue(TEXT("Glow"), L.SkinFull[K] * Want); } }
		for (int32 K = 0; K < L.Light.Num(); ++K)
		{
			if (ULightComponent* C = L.Light[K].Get())
			{
				C->SetIntensity(L.LightFull[K] * Want);
				C->SetVisibility(Want > 0.02f);
			}
		}
	}
	if (Glows.IsValidIndex(BadLamp) && Glows[BadLamp].Since >= 0.f && (BadIn -= DeltaSeconds) <= 0.f)
	{
		BadIn = FMath::FRandRange(24.f, 55.f);
		Glows[BadLamp].Since = 0.f;
		Glows[BadLamp].Wait = 0.f;
		if (Lamps[BadLamp] != nullptr) { Sound(TEXT("Tube_02"), Lamps[BadLamp]->GetActorLocation(), 0.4f); }
	}
}

// Six o'clock, and it gets dark while they work.
void ATDMissionPermit::TickDusk(float DeltaSeconds)
{
	const float Want = LastStep >= EStep::Evening ? 0.10f : LastStep >= EStep::Table ? 0.26f : LastStep >= EStep::Set ? 0.52f : 1.f;
	if (FMath::IsNearlyEqual(Day, Want, 0.001f)) { return; }
	Day = FMath::FInterpConstantTo(Day, Want, DeltaSeconds, 1.f / 150.f);
	for (const TPair<TWeakObjectPtr<ULightComponent>, float>& L : Dusk)
	{
		if (ULightComponent* C = L.Key.Get()) { C->SetIntensity(L.Value * Day); }
	}
}

// ------------------------------------------------------------------ people
void ATDMissionPermit::TickPriya(const ATDCharacter* Who)
{
	if (Priya == nullptr || !bMet) { return; }
	const FVector She = Priya->GetActorLocation();
	if (LastStep >= EStep::Evening)
	{
		// in the evening she goes to the edge, and looks out until it is time
		if (OutNext > 0 && FVector::Dist2D(She, PriyaOut[OutNext - 1]) > 60.0) { return; }
		if (PriyaOut.IsValidIndex(OutNext)) { Priya->GoTo(PriyaOut[OutNext++]); return; }
		const bool bOut = LastStep == EStep::Evening;
		if (bOut != bLooksOut)
		{
			bLooksOut = bOut;
			Priya->TurnTo(EdgeAt + EdgeOut.GetSafeNormal2D() * 3000.0, bOut ? 120.f : 0.f);
		}
		return;
	}
	if (!PriyaWay.IsValidIndex(PriyaNext)) { return; }
	const double ToHim = FVector::Dist2D(She, Who->GetActorLocation());
	if (PriyaNext > 0 && FVector::Dist2D(She, PriyaWay[PriyaNext - 1]) > 60.0) { return; }
	// she waits for him where the ramp turns
	if (PriyaNext > 0 && ToHim > 750.0 && Who->GetActorLocation().Z < PriyaWay[PriyaNext].Z) { return; }
	Priya->GoTo(PriyaWay[PriyaNext]);
	++PriyaNext;
	if (PriyaNext >= PriyaWay.Num()) { UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.1: she goes to her place")); }
}

// He comes up when nobody looks.
void ATDMissionPermit::TickMoss(float DeltaSeconds, const ATDCharacter* Who)
{
	if (bMossUp || LastStep < EStep::Table || Moss == nullptr) { return; }
	MossFor += DeltaSeconds;
	const FVector To = Moss->GetActorLocation() - Who->GetPawnViewLocation();
	if ((To.GetSafeNormal() | Who->GetControlRotation().Vector()) > 0.45 && MossFor < 6.f) { return; }
	bMossUp = true;
	Shown(Moss, true);
	for (AActor* It : WithMoss) { Shown(It, true); }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.1: Moss has come up"));
}

double ATDMissionPermit::MastOff() const
{
	return MastStands != nullptr ? FMath::Abs(FMath::FindDeltaAngleDegrees(MastStands->GetActorRotation().Yaw, static_cast<double>(WindYaw))) : 90.0;
}

// The arm goes round while he holds on to it, and the figures jump about the more the further it looks past the wind.
void ATDMissionPermit::TickMast(ATDCharacter* Who, float DeltaSeconds)
{
	if (!bMast || Logic.HasForecast() || MastStands == nullptr) { return; }
	const bool bTurns = TurnMast != nullptr && Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract() && Who->Interaction->GetFocus() == TurnMast;
	if (bTurns)
	{
		MastStands->AddActorWorldRotation(FRotator(0.0, -26.0 * DeltaSeconds, 0.0));
		if ((VaneIn -= DeltaSeconds) <= 0.f)
		{
			VaneIn = FMath::FRandRange(0.8f, 1.5f);
			Sound(TEXT("Vane"), MastStands->GetActorLocation(), 0.5f, FMath::FRandRange(0.9f, 1.1f));
		}
	}
	const double Near = FVector::Dist(Who->GetActorLocation(), MastStands->GetActorLocation());
	if (Near < 420.0 && (ReadIn -= DeltaSeconds) <= 0.f && Who->Interaction != nullptr)
	{
		ReadIn = 0.14f;
		const double Off = FMath::Clamp((MastOff() - 6.0) / 60.0, 0.0, 1.0);
		const double Knots = FMath::Max(0.3, WindKnots * (1.0 - 0.55 * Off) + FMath::FRandRange(-7.0, 7.0) * Off);
		LastPrompt = FString::Printf(TEXT("%s   %4.1f knots"), Off < 0.05 ? TEXT("STEADY") : TEXT("WIND"), Knots);
		Who->Interaction->ShowToast(FText::FromString(LastPrompt), 0.6f);
	}
}

void ATDMissionPermit::TickSeat(ATDCharacter* Who)
{
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	const bool bWant = bSat && LastStep == EStep::Evening;
	if (PC == nullptr || bWant == bSeatView || SeatEye.IsZero()) { return; }
	bSeatView = bWant;
	if (bWant)
	{
		FActorSpawnParameters Spawn;
		Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (SeatView == nullptr) { SeatView = GetWorld()->SpawnActor<ACameraActor>(SeatEye, (SeatLook - SeatEye).Rotation(), Spawn); }
		if (SeatView == nullptr) { return; }
		UCameraComponent* C = SeatView->GetCameraComponent();
		C->SetConstraintAspectRatio(false);
		C->SetFieldOfView(68.f);
		PC->SetViewTargetWithBlend(SeatView, 1.6f, VTBlend_EaseInOut, 2.f);
	}
	else { PC->SetViewTargetWithBlend(Who, 1.3f, VTBlend_EaseInOut, 2.f); }
	Who->SetActorHiddenInGame(bWant);      // any eye but his own would see the stand-in body
	PC->SetIgnoreMoveInput(bWant);
	PC->SetIgnoreLookInput(bWant);
}

// ------------------------------------------------------------------ every frame
void ATDMissionPermit::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr) { return; }
	BindTo(Who);
	const FVector At = Who->GetActorLocation();
	const double Feet = At.Z - Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const bool bWasUp = bUp;
	bUp |= Feet > EdgeAt.Z - 25.0 && FMath::Abs((At - EdgeAt) | EdgeOut.GetSafeNormal2D()) < 3000.0;
	// in under the roof his lamp goes on, and off again once there is light
	if (Who->HeadLamp != nullptr)
	{
		const TD::Gear::LampMode Mode = Who->HeadLamp->GetLamp().GetMode();
		if (bUp && !bWasUp && !Logic.HasPower() && Mode == TD::Gear::LampMode::Off) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); }
		if (Logic.HasPower() && !bLampOut)
		{
			bLampOut = true;
			Who->HeadLamp->SetMode(TD::Gear::LampMode::Off);
		}
	}
	const bool bAtTable = Table != nullptr && Table->IsOpen();

	A21::Input In;
	In.bMet = bMet;
	In.bUp = bUp;
	In.ToBrink = FMath::Max(0.0, ((EdgeAt - At) | EdgeOut.GetSafeNormal2D()) / 100.0);
	In.Plugged = Plugged;
	In.Checked = Checked;
	In.bFlawFound = bFlaw;
	In.bCut = bCut;
	In.Hung = Hung;
	In.bMast = bMast;
	In.MastOff = MastOff();
	In.bBox = bBox;
	In.bAsked = bAsked;
	In.Faults = Faults;
	In.Shown = Tag;
	In.bSat = bSat;
	In.bOnRope = bOnRope;
	// while he is bent over the plan the others wait with what they want to say
	In.bSpoken = bAtTable || (Who->Radio != nullptr && Who->Radio->IsTalking());
	const FString Toast = Who->Interaction != nullptr ? Who->Interaction->GetToast().ToString() : FString();
	In.bBusy = bAtTable || (Who->Talk != nullptr && Who->Talk->IsTalking()) || (Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract()) || (!Toast.IsEmpty() && Toast != LastPrompt);
	const std::vector<A21::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	bAsked = false;
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.1 step: %s; plugs %d, ropes %d hung, mast %.0f deg off, box %s"), UTF8_TO_TCHAR(A21::StepName(LastStep)), Plugged, Hung, In.MastOff, bBox ? TEXT("on its shelf") : TEXT("with him"));
		if (LastStep == EStep::Proof && Priya != nullptr && Tag == A21::Tag::Unknown) { Priya->TalkFirst = TEXT("M21_Tag_01"); }
	}
	for (const A21::Cue& Cue : Cues) { Act(Cue, Who); }
	OpenSpots();
	TickLamps(DeltaSeconds);
	TickPriya(Who);
	TickMoss(DeltaSeconds, Who);
	TickMast(Who, DeltaSeconds);
	TickSeat(Who);
	TickDusk(DeltaSeconds);
	if (Drips.Num() > 0 && (DripIn -= DeltaSeconds) <= 0.f)
	{
		DripIn = FMath::FRandRange(0.7f, 3.4f);
		const TCHAR* const Kinds[] = {TEXT("Drip_01"), TEXT("Drip_02"), TEXT("Drip_03")};
		Sound(Kinds[FMath::RandRange(0, 2)], Drips[FMath::RandRange(0, Drips.Num() - 1)], FMath::FRandRange(0.25f, 0.6f), FMath::FRandRange(0.88f, 1.14f));
	}
	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD m21] auto: does not go on to the next mission")); }
			else if (!Game->MissionDone(TEXT("M21"), 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionPermit::Act(const A21::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A21::CueKind::Radio:
	case A21::CueKind::Say:
		if (Text == TEXT("M21_Priya_Quiet")) { Sound(TEXT("Breath"), EdgeAt + EdgeOut.GetSafeNormal2D() * 300.0 - FVector(0.0, 0.0, 200.0), 1.f); }
		if (Who->Radio != nullptr)
		{
			const bool bAloud = Cue.Kind == A21::CueKind::Say;
			const bool bOk = bAloud ? Who->Radio->SayAloud(FName(*Text)) : Who->Radio->Say(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), bAloud ? TEXT("aloud") : TEXT("radio"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A21::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A21::CueKind::Bay:
	{
		// every plug has its own bay, in whatever order he puts them in. One tube only tries
		const int32 Nth = FMath::RoundToInt32(Cue.Number), Bay = PlugOrder.IsValidIndex(Nth) ? PlugOrder[Nth] : Nth;
		Light(Bay, !bStarted);
		if (Glows.IsValidIndex(BadLamp) && LampBay.IsValidIndex(BadLamp) && LampBay[BadLamp] == Bay) { Glows[BadLamp].Since = 0.f; Glows[BadLamp].Wait = 0.4f; BadIn = 30.f; }
		break;
	}
	case A21::CueKind::Bulbs: Light(BulbBay, false); break;
	case A21::CueKind::Forecast:
		if (Who->Interaction != nullptr)
		{
			LastPrompt = FString::Printf(TEXT("STEADY   %4.1f knots"), WindKnots);
			Who->Interaction->ShowToast(FText::FromString(LastPrompt), 2.5f);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.1: the first forecast"));
		break;
	case A21::CueKind::Kettle:
		Sound(TEXT("Kettle"), Kettle != nullptr ? Kettle->GetActorLocation() : SeatLook, 0.8f);
		for (AActor* It : Steam) { Shown(It, true); }
		break;
	case A21::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.1 done; the tag: %s"), Tag == A21::Tag::OnTheWall ? TEXT("on the wall") : TEXT("kept to himself"));
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.4f, FLinearColor::Black, true, true); }
			PC->SetIgnoreMoveInput(true);
		}
		HomeIn = 2.2f;
		break;
	}
}

// ------------------------------------------------------------------ TD_M21
void ATDMissionPermit::Command(const TArray<FString>& Args)
{
	if (Args.Num() == 0 || Args[0] == TEXT("step"))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m21] step %s; plugs %d, ropes %d, mast %.0f, box %d, faults %d"), UTF8_TO_TCHAR(A21::StepName(Logic.GetStep())), Plugged, Hung, MastOff(), bBox ? 1 : 0, Faults);
		return;
	}
	ATDCharacter* Who = BoundTo.Get();
	if (Args[0] == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep To = A21::StepFromName(TCHAR_TO_UTF8(*Args[1]));
		if (To == EStep::Done) { UE_LOG(LogTemp, Display, TEXT("[TD m21] no step called %s"), *Args[1]); return; }
		bMet = To > EStep::Meet;
		if (Priya != nullptr && bMet)
		{
			Priya->TalkFirst = NAME_None;
			if (To > EStep::Ramp && PriyaWay.Num() > 0)
			{
				Priya->SetActorLocation(PriyaWay.Last() + FVector(0.0, 0.0, 90.0));
				PriyaNext = PriyaWay.Num();
			}
		}
		if (To > EStep::Set)
		{
			for (ATDMissionSpot* S : Plugs) { if (S != nullptr) { Used.Add(S); } }
			Plugged = A21::Plugs;
			for (int32 I = 0; I < Ropes.Num(); ++I) { if (I != BadRope && !Used.Contains(Ropes[I])) { HandleSpot(Ropes[I]); } }
			if (!bCut && Ropes.IsValidIndex(BadRope)) { HandleSpot(Ropes[BadRope]); HandleSpot(CutRope); }
			if (!bMast) { HandleSpot(TakeMast); HandleSpot(SetMast); }
			if (MastStands != nullptr) { MastStands->SetActorRotation(FRotator(0.0, WindYaw, 0.0)); }
			if (!bBox) { HandleSpot(PutBox); }
		}
		for (const A21::Cue& Cue : Logic.GoTo(To)) { Act(Cue, Who); }
		if (To > EStep::Ramp && ((EdgeAt - Who->GetActorLocation()) | FVector::UpVector) > 60.0) { AutoAt(Who, EdgeAt - EdgeOut.GetSafeNormal2D() * 900.0, EdgeAt + FVector(0.0, 0.0, 120.0)); }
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
		UE_LOG(LogTemp, Display, TEXT("[TD m21] auto from stage %d"), AutoStage);
	}
}

void ATDMissionPermit::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m21] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionPermit::AutoLook(ATDCharacter* Who, const FVector& At) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((At - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionPermit::AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt) const
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->SetActorLocation(Feet + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 8.0), false, nullptr, ETeleportType::TeleportPhysics);
	AutoLook(Who, LookAt);
}

// The whole mission by itself, through the functions the keys use.
void ATDMissionPermit::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f || Who->Interaction == nullptr) { return; }
	if (Who->Talk != nullptr && Who->Talk->IsTalking())
	{
		Who->Talk->Pick(0);
		AutoWait = 0.9f;
		return;
	}
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m21] auto: NOT there after %.0f s, step %s"), Longest, UTF8_TO_TCHAR(A21::StepName(LastStep))); }
		return true;
	};
	const auto Use = [this, Who](AActor* Target, const TCHAR* What)
	{
		const bool bSeen = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m21] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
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
			UE_LOG(LogTemp, Display, TEXT("[TD m21] feet: STUCK at %s, %.0f cm from %s"), *Here.ToCompactString(), Left, *To.ToCompactString());
			AutoShot(TEXT("stuck"));
			AutoAt(Who, To, To + (To - Here));
			return true;
		}
		AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 12.0));
		Who->AddMovementInput((To - Here).GetSafeNormal2D(), 1.f);
		return false;
	};
	// to a spot, from the side one comes from, and a look at it; then the hand on it
	const auto Go = [&](const AActor* To, double Stand)
	{
		if (To == nullptr) { return true; }
		const FVector Aim = To->GetActorLocation();
		return WalkTo(Aim + (Who->GetActorLocation() - Aim).GetSafeNormal2D() * (Stand - 15.0), 25.0, 14.f);
	};
	const auto Eyes = [&](const AActor* To) { if (To != nullptr) { AutoLook(Who, To->GetActorLocation()); } };
	// three stages for each spot of a row: there, the hold, and on to the next
	const auto Row = [&](const TArray<TObjectPtr<ATDMissionSpot>>& Of, const TCHAR* What, float Longest)
	{
		if (!Of.IsValidIndex(AutoPlace)) { AutoPlace = 0; AutoNext(0.5f); return; }
		ATDMissionSpot* S = Of[AutoPlace].Get();
		if (S == nullptr || Used.Contains(S)) { ++AutoPlace; AutoClock = 0.f; return; }
		if (Who->Interaction->IsHoldingInteract()) { AutoWait = 0.2f; return; }
		if (AutoClock > Longest) { UE_LOG(LogTemp, Display, TEXT("[TD m21] auto: %s %d was never used"), What, AutoPlace); ++AutoPlace; AutoClock = 0.f; return; }
		if (!Go(S, 95.0)) { return; }
		Eyes(S);
		if (Who->Interaction->GetFocus() != S && AutoClock < Longest - 6.f) { AutoWait = 0.3f; return; }
		Use(S, What);
		AutoWait = 0.8f;
	};
	const FVector Out = EdgeOut.GetSafeNormal2D();
	const FVector Deck = EdgeAt - Out * 1400.0;
	// the Nth of his ways; true once he has come to its end
	const auto Along = [&](int32 Which)
	{
		int32 I = 0;
		for (int32 N = 0; N < Which && I < Way.Num(); ++I) { N += Way[I].IsZero() ? 1 : 0; }
		I += AutoPlace;
		if (!Way.IsValidIndex(I) || Way[I].IsZero()) { AutoPlace = 0; return true; }
		if (WalkTo(Way[I], 55.0, 22.f)) { ++AutoPlace; AutoClock = 0.f; }
		return false;
	};
	switch (AutoStage)
	{
	case 0: AutoShot(TEXT("the back of the car park")); AutoNext(2.5f); break;
	case 1:
		if (AutoPlace >= 0 && !Along(9)) { break; }
		AutoPlace = -1;
		if (Priya == nullptr || WalkTo(Priya->GetActorLocation() + Priya->GetActorForwardVector().GetSafeNormal2D() * 150.0, 40.0, 30.f)) { if (Priya != nullptr) { AutoLook(Who, Priya->GetActorLocation() + FVector(0.0, 0.0, 58.0)); } AutoNext(1.2f); }
		break;
	case 2: AutoShot(TEXT("Dr Shah under the ramp")); Use(Priya, TEXT("talk to her")); AutoNext(1.5f); break;
	case 3: if (Until(bMet, 30.f)) { AutoPlace = 0; AutoNext(1.f); } break;
	case 4:
		if (AutoPlace == 3 && ShotStage != 4) { ShotStage = 4; AutoShot(TEXT("the ramp")); }
		if (Along(0)) { AutoNext(0.6f); }
		break;
	case 5: AutoLook(Who, EdgeAt + FVector(0.0, 0.0, 130.0)); AutoNext(0.8f); break;
	case 6: AutoShot(TEXT("the deck, before anything is done")); AutoNext(0.8f); break;
	case 7: if (Along(1)) { AutoLook(Who, EdgeAt + Out * 900.0 - FVector(0.0, 0.0, 260.0)); AutoNext(1.5f); } break;
	case 8: AutoShot(TEXT("the torn edge")); AutoNext(1.f); break;
	case 9: if (Until(LastStep >= EStep::Set, 24.f)) { AutoNext(4.f); } break;
	case 10: if (Along(2)) { AutoNext(0.3f); } break;
	case 11: Row(Plugs, TEXT("plug"), 14.f); break;
	case 12: AutoAt(Who, EdgeAt - Out * 260.0, Deck + FVector(0.0, 0.0, 150.0)); AutoNext(4.f); break;
	case 13: AutoShot(TEXT("the deck with its lights on")); AutoNext(0.5f); break;
	case 14: if (Along(3)) { AutoNext(0.3f); } break;
	case 15: Row(Ropes, TEXT("rope"), 26.f); break;
	case 16: if (CutRope == nullptr || Used.Contains(CutRope)) { AutoNext(1.f); } else if (Go(CutRope, 95.0)) { Eyes(CutRope); if (!Who->Interaction->IsHoldingInteract()) { Use(CutRope, TEXT("the knife")); } AutoWait = 1.f; if (AutoClock > 30.f) { AutoNext(0.1f); } } break;
	case 17: if (OnPegs.IsValidIndex(1) && OnPegs[1] != nullptr) { Eyes(OnPegs[1]); } AutoNext(0.7f); break;
	case 18: AutoShot(TEXT("ropes on their pegs")); AutoNext(0.4f); break;
	case 19: if (Along(4)) { AutoNext(0.3f); } break;
	case 20: if (bHasMast || TakeMast == nullptr) { AutoNext(0.4f); } else if (Go(TakeMast, 95.0)) { Eyes(TakeMast); if (!Who->Interaction->IsHoldingInteract()) { Use(TakeMast, TEXT("the mast")); } AutoWait = 0.8f; if (AutoClock > 30.f) { AutoNext(0.1f); } } break;
	case 21: if (bMast || SetMast == nullptr) { AutoNext(0.6f); } else if (Go(SetMast, 95.0)) { Eyes(SetMast); if (!Who->Interaction->IsHoldingInteract()) { Use(SetMast, TEXT("clamp it")); } AutoWait = 0.8f; if (AutoClock > 40.f) { AutoNext(0.1f); } } break;
	case 22:
		if (Logic.HasForecast() || AutoClock > 40.f) { AutoShot(TEXT("the mast")); AutoNext(1.f); break; }
		Eyes(TurnMast);
		if (MastOff() > 5.0 && !Who->Interaction->IsHoldingInteract()) { Use(TurnMast, TEXT("turn it")); AutoWait = 0.1f; }
		if (MastOff() <= 5.0 && Who->Interaction->IsHoldingInteract()) { Who->Interaction->StopHold(false); }
		break;
	case 23: if (Along(5)) { AutoNext(0.3f); } break;
	case 24: if (bBox || PutBox == nullptr) { Eyes(PutBox); AutoNext(1.2f); } else if (Go(PutBox, 95.0)) { Eyes(PutBox); if (!Who->Interaction->IsHoldingInteract()) { Use(PutBox, TEXT("the box")); } AutoWait = 0.8f; if (AutoClock > 40.f) { AutoNext(0.1f); } } break;
	case 25: AutoShot(TEXT("lost property")); AutoNext(0.5f); break;
	case 26: if (Until(LastStep >= EStep::Table, 40.f)) { AutoNext(3.f); } break;
	case 27: if (Along(6)) { AutoNext(0.3f); } break;
	case 28: if (Table == nullptr || Go(Table, 125.0)) { Eyes(Table); AutoNext(1.2f); } break;
	case 29: AutoShot(TEXT("the table")); Use(Table, TEXT("the plan")); AutoNext(1.2f); break;
	case 30: AutoShot(TEXT("the plan, empty")); if (Table != nullptr) { Table->Desk.Put({TD::Mission::Plan::Row::Kind::Sign, 0}); Table->Press(EKeys::Enter); } AutoNext(1.f); break;
	case 31: AutoShot(TEXT("the plan, refused")); if (Table != nullptr) { Table->Solve(); } AutoNext(1.f); break;
	case 32: if (Table != nullptr) { Table->Desk.Put({TD::Mission::Plan::Row::Kind::Thing, 5}); Table->Press(EKeys::D); Table->Press(EKeys::A); } AutoNext(0.6f); break;
	case 33: AutoShot(TEXT("the plan, filled in")); if (Table != nullptr) { Table->Desk.Put({TD::Mission::Plan::Row::Kind::Sign, 0}); Table->Press(EKeys::Enter); } AutoNext(3.2f); break;
	case 34: AutoShot(TEXT("the plan, signed")); AutoNext(1.f); break;
	case 35: if (Until(LastStep >= EStep::Proof && Table != nullptr && !Table->IsOpen(), 20.f)) { AutoNext(5.f); } break;
	case 36: if (Priya == nullptr || WalkTo(Priya->GetActorLocation() + Priya->GetActorForwardVector().GetSafeNormal2D() * 140.0, 45.0, 14.f)) { if (Priya != nullptr) { AutoLook(Who, Priya->GetActorLocation() + FVector(0.0, 0.0, 58.0)); } AutoNext(1.f); } break;
	case 37: AutoShot(TEXT("her question")); Use(Priya, TEXT("the tag")); AutoNext(1.5f); break;
	case 38: if (Until(Tag != A21::Tag::Unknown, 25.f)) { if (Proof.Num() > 0 && Proof[0] != nullptr) { Eyes(Proof[0]); } AutoNext(1.4f); } break;
	case 39: AutoShot(TEXT("the wall")); AutoNext(1.f); break;
	case 40: if (Until(LastStep >= EStep::Evening, 30.f)) { AutoNext(3.f); } break;
	case 41: if (Along(7)) { AutoNext(0.3f); } break;
	case 42: if (bSat || Seat == nullptr) { AutoNext(4.f); } else if (Go(Seat, 95.0)) { Eyes(Seat); Use(Seat, TEXT("sit down")); AutoWait = 0.8f; if (AutoClock > 30.f) { AutoNext(0.1f); } } break;
	case 43: AutoShot(TEXT("the evening")); AutoNext(1.f); break;
	case 44: if (Until(LastStep >= EStep::Go, 40.f)) { if (Table != nullptr) { AutoLook(Who, Table->GetActorLocation() + FVector(0.0, 0.0, 60.0)); } AutoNext(5.f); } break;
	case 45: AutoShot(TEXT("the base, as they leave it")); AutoNext(0.5f); break;
	case 46: if (Along(8)) { if (ClipIn != nullptr) { Eyes(ClipIn); } AutoNext(1.4f); } break;
	case 47: if (ClipIn == nullptr || Go(ClipIn, 95.0)) { if (ClipIn != nullptr) { Eyes(ClipIn); } AutoNext(1.f); } break;
	case 48: if (bOnRope || ClipIn == nullptr) { AutoNext(0.5f); } else if (Go(ClipIn, 95.0)) { Eyes(ClipIn); if (!Who->Interaction->IsHoldingInteract()) { AutoShot(TEXT("clip in")); Use(ClipIn, TEXT("clip in")); } AutoWait = 1.6f; if (AutoClock > 40.f) { AutoNext(0.1f); } } break;
	case 49: if (Until(LastStep >= EStep::Done, 15.f)) { AutoNext(3.f); } break;
	default:
		UE_LOG(LogTemp, Display, TEXT("[TD m21] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A21::StepName(LastStep)), AutoShots);
		bAuto = false;
		if (bQuits) { if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ConsoleCommand(TEXT("quit")); } }
		break;
	}
}

#undef LOCTEXT_NAMESPACE
