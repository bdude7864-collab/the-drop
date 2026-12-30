// THE DROP - mission 2.4 in a level. See TDMissionLowBank.h.
#include "Mission/TDMissionLowBank.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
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
#include "UI/TDPictureTaken.h"
#include "UnrealClient.h"

namespace
{
	namespace A24 = TD::Mission::LowBank;
	namespace E24 = TD::Mission::Evidence;
	namespace R24 = TD::Mission::Relief;

	FAutoConsoleCommandWithWorldAndArgs CommandM24(TEXT("TD_M24"), TEXT("Mission 2.4: TD_M24 step | goto <step> | auto [quit] [from <stage>]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionLowBank> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m24] no mission 2.4 in this level"));
		}));

	constexpr double YardDown = -4.6;            // m: the yard under the Row
	constexpr float DoorTakes = 1.5f;
	constexpr int32 OfPages = static_cast<int32>(E24::Item::Pages), OfLast = static_cast<int32>(E24::Item::Last), OfPad = static_cast<int32>(E24::Item::Pressed);
	constexpr int32 OfPlan = static_cast<int32>(E24::Item::Plan), OfBoard = static_cast<int32>(E24::Item::Tallies), OfRail = static_cast<int32>(E24::Item::Names);

	const TCHAR* HowName(R24::Why How)
	{
		switch (How)
		{
		case R24::Why::Fine: return TEXT("can be read");
		case R24::Why::Dark: return TEXT("dark");
		case R24::Why::Glare: return TEXT("glare");
		case R24::Why::Flat: return TEXT("nothing to see");
		case R24::Why::Shaken: return TEXT("shaken");
		}
		return TEXT("?");
	}
}

ATDMissionLowBank::ATDMissionLowBank()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Strokes = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Strokes"));
	Strokes->SetupAttachment(RootComponent);
	Strokes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Strokes->SetCastShadow(false);
	Taken = CreateDefaultSubobject<UTDPictureTaken>(TEXT("Taken"));
}

void ATDMissionLowBank::BeginPlay()
{
	Super::BeginPlay();
	Fade = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fade->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(260.0, 0.0, 0.0);
	A.FalloffDistance = 5200.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;

	TArray<ATDMissionSpot*> All = {DoorSpot.Get(), TurnSpot.Get(), ChalkSpot.Get(), EnoughSpot.Get(), KeySpot.Get()};
	for (const TArray<TObjectPtr<ATDMissionSpot>>* Some : {&BoardSpots, &LanternSpots, &PartSpots})
	{
		for (const TObjectPtr<ATDMissionSpot>& S : *Some) { All.Add(S.Get()); }
	}
	for (const FTDReadable& P : Papers)
	{
		All.Add(P.Spot.Get());
		if (P.Spot != nullptr)
		{
			P.Spot->OnHoldProgress.AddUObject(this, &ATDMissionLowBank::HandleHold);
			P.Spot->OnHoldCancelled.AddUObject(this, &ATDMissionLowBank::HandleHoldOff);
		}
	}
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionLowBank::HandleSpot);
	}
	Shown(ReportLast, false);
	for (AActor* It : PartThings) { Shown(It, false); }
	if (Door != nullptr) { DoorWas = Door->GetActorRotation().Yaw; }
	if (ChalkShape != nullptr) { Strokes->SetStaticMesh(ChalkShape); }
	if (ChalkLook != nullptr) { Strokes->SetMaterial(0, ChalkLook); }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.4 old low bank: Priya %s, %d boards, %d papers, lantern %s with %d places, %d parts of the camp"), *GetNameSafe(Priya), BoardSpots.Num(), Papers.Num(), *GetNameSafe(Lantern), LanternPlaces.Num(), PartSpots.Num());
}

void ATDMissionLowBank::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	if (Who != nullptr && Who->HeadLamp != nullptr) { Who->HeadLamp->SetDarkestExposure(-0.7f); }      // eyes that have been in the dark for hours
	A24::Packs Have;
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
			if (T.Things[I].Id == "Camera") { Have.bCamera = C.Has[I] != P::Carrier::Stays; }
		}
	}
	Logic = A24::Mission(Have);
	for (const FTDReadable& P : Papers)
	{
		if (P.Spot == nullptr) { continue; }
		P.Spot->HoldSeconds = static_cast<float>(Logic.Takes());
		if (!Have.bCamera) { P.Spot->Verb = FText::FromString(TEXT("Hold the light for")); }
	}
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); }
	if (Priya != nullptr)
	{
		Priya->Follow(TFunction<double(const FVector&)>());
		if (UCapsuleComponent* Body = Priya->FindComponentByClass<UCapsuleComponent>()) { Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore); }      // the ginnel is narrow
	}
	PutLantern(-1);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.4 begins with the player at %s; relay %d, camera %d"), *Who->GetActorLocation().ToCompactString(), Have.bRelay, Have.bCamera);
}

bool ATDMissionLowBank::IsUsingPad() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return It->IsUsingPad(); }
	return false;
}

bool ATDMissionLowBank::IsLampOn(const ATDCharacter* Who) const
{
	return Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() != TD::Gear::LampMode::Off && !Who->HeadLamp->GetLamp().IsDead();
}

void ATDMissionLowBank::Shown(AActor* What, bool bThere) const
{
	if (What == nullptr) { return; }
	What->SetActorHiddenInGame(!bThere);
	What->SetActorEnableCollision(bThere);
	TArray<AActor*> On;
	What->GetAttachedActors(On);
	for (AActor* Other : On) { Other->SetActorHiddenInGame(!bThere); }
}

void ATDMissionLowBank::Sound(const TCHAR* Path, const FVector& At, float Loud, float Pitch)
{
	const FString Name = FPaths::GetCleanFilename(Path);
	TObjectPtr<USoundBase>* Known = Heard.Find(Path);
	if (Known == nullptr)
	{
		Known = &Heard.Add(Path, LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/%s.%s"), Path, *Name), nullptr, LOAD_Quiet | LOAD_NoWarn));
		if (*Known == nullptr) { UE_LOG(LogTemp, Warning, TEXT("[TD mission] 2.4: no sound %s"), Path); }
	}
	if (*Known != nullptr) { UGameplayStatics::PlaySoundAtLocation(this, *Known, At, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fade); }
}

ATDMissionLowBank::ERoom ATDMissionLowBank::RoomAt(const FVector& Local) const
{
	const double S = Local.X / 100.0, Q = Local.Y / 100.0;
	if (Q < -33.2) { return ERoom::Chapel; }
	if (Q < -18.4 && S > 28.6) { return ERoom::Office; }
	if (Q < -18.6 && Q > -23.4 && S < 20.9) { return ERoom::Lamps; }
	return ERoom::Outside;
}

// ------------------------------------------------------------------ light on paper
std::vector<R24::Light> ATDMissionLowBank::LightsOn(const FTDReadable& What, const ATDCharacter* Who) const
{
	std::vector<R24::Light> On;
	const FVector Up = What.Faces.GetSafeNormal();
	const FVector Eye = Who->GetPawnViewLocation();
	const FVector ToEye = (Eye - What.At).GetSafeNormal();
	const auto Add = [&](const FVector& From, double Candela)
	{
		const FVector D = From - What.At;
		const FVector To = D.GetSafeNormal();
		R24::Light L;
		L.Elevation = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(To | Up, -1.0, 1.0)));
		L.Lux = Candela / FMath::Max(D.SizeSquared() / 1.0e4, 0.01);
		L.Mirror = What.bWet ? FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp((2.0 * (To | Up) * Up - To) | ToEye, -1.0, 1.0))) : 90.0;
		On.push_back(L);
	};
	if (IsLampOn(Who))
	{
		const double Aside = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Who->GetControlRotation().Vector() | -ToEye, -1.0, 1.0)));
		Add(Eye + FVector(0.0, 0.0, 9.0), 700.0 * FMath::Clamp(1.0 - (Aside - 14.0) / 26.0, 0.0, 1.0) + 30.0);
	}
	if (Lantern != nullptr && !Lantern->IsHidden())
	{
		const FVector From = Lantern->GetActorLocation() + FVector(0.0, 0.0, LanternUp);
		FCollisionQueryParams Params(SCENE_QUERY_STAT(TDLantern), false, Lantern);
		Params.AddIgnoredActor(Who);
		if (Priya != nullptr) { Params.AddIgnoredActor(Priya); }
		FHitResult Hit;
		const FVector Rim = What.At + Up * 1.5;
		if (!GetWorld()->LineTraceSingleByChannel(Hit, From, Rim, ECC_Visibility, Params) || FVector::Dist(Hit.ImpactPoint, Rim) < 6.0) { Add(From, LanternCandela); }
	}
	return On;
}

void ATDMissionLowBank::Picture(int32 I, ATDCharacter* Who)
{
	const FTDReadable& P = Papers[I];
	const std::vector<R24::Light> On = LightsOn(P, Who);
	const R24::Why How = Steady.IsStill() ? R24::Read(P.bPressed ? R24::Kind::Pressed : R24::Kind::Ink, On) : R24::Why::Shaken;
	++Shots;
	LastHow = How;
	LastOf = static_cast<EItem>(I);
	if (How == R24::Why::Fine)
	{
		Has.Give(LastOf, Logic.Gives());
		Used.Add(P.Spot);
	}
	FString Each;
	for (const R24::Light& L : On) { Each += FString::Printf(TEXT("; %.0f lx from %.0f deg, mirror %.0f"), L.Lux, L.Elevation, L.Mirror); }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.4 picture %d of %s: %s (contrast %.2f, glare %.2f, turned %.1f deg, moved %.0f cm%s)"), Shots, UTF8_TO_TCHAR(E24::Name(LastOf)), HowName(How), R24::Contrast(On), R24::Glare(On), Steady.Turned, Steady.Moved, *Each);
	if (Logic.Gives() == E24::Worth::Photographed)
	{
		Sound(TEXT("LowBank/S_TD_LowBank_Shutter"), Who->GetPawnViewLocation(), 0.8f);
		constexpr double Half[E24::Items] = {27.0, 27.0, 30.0, 68.0, 86.0, 44.0};             // cm across, half of what has to be in the picture
		const TCHAR* Says = How == R24::Why::Fine ? TEXT("SAVED") : How == R24::Why::Glare ? TEXT("GLARE") : How == R24::Why::Dark ? TEXT("TOO DARK") : How == R24::Why::Shaken ? TEXT("BLURRED") : TEXT("NOTHING ON IT");
		Taken->Take(Who->GetPawnViewLocation(), P.At, Half[FMath::Clamp(I, 0, E24::Items - 1)], R24::Falls(On), How == R24::Why::Shaken, FText::FromString(FString::Printf(TEXT("%04d   %s"), 1893 + Shots, Says)), {Who, Priya});
		if (const APlayerController* PC = Cast<APlayerController>(Who->GetController())) { if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.92f, 0.f, 0.22f, FLinearColor::Black, false, false); } }
	}
	else { Sound(TEXT("Permit/S_TD_Permit_Pencil_02"), P.At, 0.9f); }
}

// The Nth place; -1: she has it in her hand.
void ATDMissionLowBank::PutLantern(int32 I)
{
	if (Lantern == nullptr) { return; }
	LanternAt = I;
	Lantern->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	if (LanternPlaces.IsValidIndex(I))
	{
		Lantern->SetActorLocationAndRotation(LanternPlaces[I], FRotator(0.0, GetActorRotation().Yaw + 25.0, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
		Sound(TEXT("Cut/S_TD_Cut_Knock_Metal"), LanternPlaces[I], 0.35f, 1.25f);
		return;
	}
	if (Priya == nullptr) { return; }
	Lantern->AttachToActor(Priya, FAttachmentTransformRules::KeepWorldTransform);
	Lantern->SetActorRelativeLocation(FVector(14.0, -31.0, -42.0), false, nullptr, ETeleportType::TeleportPhysics);
	Lantern->SetActorRelativeRotation(FRotator(0.0, 20.0, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
}

void ATDMissionLowBank::Strike(int32 Index)
{
	const TD::Mission::Tally::Stroke S = TD::Mission::Tally::Chalk::Place(Index);
	const FVector Right = ChalkRight.GetSafeNormal(), Out = FVector::CrossProduct(Right, FVector::UpVector).GetSafeNormal();
	const FQuat Upright = FRotationMatrix::MakeFromYZ(Right, FVector::UpVector).ToQuat();
	const FQuat Leans = FQuat(Out, FMath::DegreesToRadians(-S.Lean)) * Upright;
	Strokes->AddInstance(FTransform(Leans, ChalkAt + Right * S.X + FVector(0.0, 0.0, S.Z), FVector(0.0015, 0.0055, S.Long / 100.0)), true);
}

// ------------------------------------------------------------------ what he does
void ATDMissionLowBank::HandleHold(ATDMissionSpot* /*Spot*/, float /*Progress*/)
{
	const ATDCharacter* Who = BoundTo.Get();
	if (Who == nullptr) { return; }
	const FRotator Look = Who->GetControlRotation();
	if (!bHolds)
	{
		bHolds = true;
		Steady = R24::Hold();
		LookWas = Look;
		StoodAt = Who->GetActorLocation();
	}
	Steady.Turned = FMath::Max(Steady.Turned, FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Look.Vector() | LookWas.Vector(), -1.0, 1.0))));
	Steady.Moved = FMath::Max(Steady.Moved, FVector::Dist(Who->GetActorLocation(), StoodAt));
}

void ATDMissionLowBank::HandleHoldOff(ATDMissionSpot* /*Spot*/)
{
	bHolds = false;
}

void ATDMissionLowBank::HandleSpot(ATDMissionSpot* Spot)
{
	bHolds = false;
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	const FVector At = Spot->GetActorLocation();
	const auto Is = [Spot](const TArray<TObjectPtr<ATDMissionSpot>>& Some) { return Some.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; }); };
	if (const int32 P = Papers.IndexOfByPredicate([Spot](const FTDReadable& R) { return R.Spot == Spot; }); P != INDEX_NONE)
	{
		Picture(P, Who);
		return;
	}
	if (Spot != ChalkSpot) { UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.4 used: %s"), *Spot->SpotId.ToString()); }
	if (const int32 I = Is(BoardSpots); I != INDEX_NONE)
	{
		Used.Add(Spot);
		++Off;
		if (BoardThings.IsValidIndex(I) && BoardThings[I] != nullptr)
		{
			FFalls F;
			F.What = BoardThings[I];
			F.Spin = I % 2 == 0 ? 210.f : -170.f;
			Falling.Add(F);
			BoardThings[I]->SetActorEnableCollision(false);
		}
		Sound(TEXT("LowBank/S_TD_LowBank_Board"), At, 0.9f, 0.94f + 0.06f * I);
		if (Off >= A24::Boards && MouthShut != nullptr) { MouthShut->SetActorEnableCollision(false); }
		return;
	}
	if (Spot == DoorSpot)
	{
		Used.Add(Spot);
		DoorFor = 0.f;
		Sound(TEXT("LowBank/S_TD_LowBank_Door"), At, 1.f);
		return;
	}
	if (Spot == TurnSpot)
	{
		Used.Add(Spot);
		bTurned = true;
		Shown(ReportFirst, false);
		Shown(ReportLast, true);
		Sound(TEXT("Papers/S_TD_Journal_Page"), At, 0.9f, 0.9f);
		return;
	}
	if (Spot == ChalkSpot)
	{
		if (Wall.Get() < 60) { Strike(Wall.Get()); }
		Wall.Add();
		static const TCHAR* const Scrapes[] = {TEXT("LowBank/S_TD_LowBank_Chalk_1"), TEXT("LowBank/S_TD_LowBank_Chalk_2"), TEXT("LowBank/S_TD_LowBank_Chalk_3")};
		Sound(Scrapes[(Wall.Get() * 7) % 3], At, 0.8f, 0.95f + 0.02f * (Wall.Get() % 5));
		return;
	}
	if (Spot == EnoughSpot)
	{
		++Counts;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.4: he has counted %d"), Wall.Get());
		return;
	}
	if (const int32 I = Is(LanternSpots); I != INDEX_NONE) { PutLantern(I); return; }
	if (const int32 I = Is(PartSpots); I != INDEX_NONE)
	{
		Used.Add(Spot);
		if (I == PartSpots.Num() - 1) { PutLantern(LanternPlaces.Num() - 1); }
		else if (PartThings.IsValidIndex(I)) { Shown(PartThings[I], true); }
		Sound(I == 1 ? TEXT("Cut/S_TD_Cut_Knock_Metal") : TEXT("Craft/S_TD_Craft_Stow"), At, 0.8f, 0.95f);
		return;
	}
	if (Spot == KeySpot)
	{
		++Keys;
		static const TCHAR* const Notes[] = {TEXT("LowBank/S_TD_LowBank_Note_1"), TEXT("LowBank/S_TD_LowBank_Note_2"), TEXT("LowBank/S_TD_LowBank_Note_3"), TEXT("LowBank/S_TD_LowBank_Dead")};
		Sound(Notes[FMath::Clamp(Keys - 1, 0, 3)], At, 1.f);
	}
}

void ATDMissionLowBank::OpenSpots(const ATDCharacter* Who)
{
	const auto Set = [this](ATDMissionSpot* Spot, bool bOpen)
	{
		const bool bWant = bOpen && !Used.Contains(Spot);
		if (Spot != nullptr && Spot->bEnabled != bWant) { Spot->SetEnabled(bWant); }
	};
	const ERoom Where = RoomAt(GetActorTransform().InverseTransformPosition(Who->GetActorLocation()));
	const bool bPapers = LastStep == EStep::Papers, bAtDesk = bPapers && bDoor;
	const auto Got = [this](EItem I) { return Has.Is(I); };
	for (ATDMissionSpot* Spot : BoardSpots) { Set(Spot, LastStep == EStep::Air); }
	Set(DoorSpot, (LastStep == EStep::Yard || bPapers) && DoorFor < 0.f && !bDoor);
	const bool bOpen[E24::Items] = {bAtDesk && !bTurned, bAtDesk && bTurned, bAtDesk && Got(EItem::Last), bAtDesk, bPapers && Logic.IsCounted(), LastStep == EStep::Chapel};
	for (int32 I = 0; I < Papers.Num() && I < E24::Items; ++I) { Set(Papers[I].Spot, bOpen[I] && !Got(static_cast<EItem>(I))); }
	Set(TurnSpot, bAtDesk && Got(EItem::Pages) && !bTurned);
	Set(ChalkSpot, bPapers && !Logic.IsCounted() && Where == ERoom::Lamps);
	Set(EnoughSpot, bPapers && !Logic.IsCounted() && Wall.Get() > 0 && Where == ERoom::Lamps);
	for (int32 I = 0; I < LanternSpots.Num(); ++I)
	{
		const bool bHere = I < 2 ? bAtDesk && Where == ERoom::Office : LastStep == EStep::Chapel && Where == ERoom::Chapel;
		Set(LanternSpots[I], bHere && LanternAt != I);
	}
	for (ATDMissionSpot* Spot : PartSpots) { Set(Spot, LastStep == EStep::Camp); }
	Set(KeySpot, Logic.MayPlay() && Keys < A24::Notes);
}

void ATDMissionLowBank::TickThings(float DeltaSeconds)
{
	for (int32 I = Falling.Num() - 1; I >= 0; --I)
	{
		AActor* It = Falling[I].What.Get();
		if (It == nullptr) { Falling.RemoveAt(I); continue; }
		Falling[I].Down += 981.0 * DeltaSeconds;
		FVector P = It->GetActorLocation();
		P.Z -= Falling[I].Down * DeltaSeconds;
		P += GetActorRightVector() * (55.0 * DeltaSeconds);
		const double Floor = GetActorLocation().Z + 3.0 + 1.5 * I;
		if (P.Z > Floor)
		{
			It->SetActorLocation(P);
			It->AddActorLocalRotation(FRotator(0.0, 0.0, Falling[I].Spin * DeltaSeconds));
			continue;
		}
		P.Z = Floor;
		It->SetActorLocationAndRotation(P, FRotator(0.0, GetActorRotation().Yaw + 90.0 + 0.05 * Falling[I].Spin, 0.0));
		Sound(TEXT("Court/S_TD_Wood_Bang"), P, 0.5f, 1.3f);
		Falling.RemoveAt(I);
	}
	if (DoorFor >= 0.f && !bDoor)
	{
		DoorFor += DeltaSeconds;
		const float A = FMath::SmoothStep(0.f, 1.f, FMath::Clamp((DoorFor - 0.75f) / DoorTakes, 0.f, 1.f));
		if (Door != nullptr) { Door->SetActorRotation(FRotator(0.0, DoorWas + DoorTurns * A, 0.0)); }
		if (A >= 1.f) { bDoor = true; }
	}
	if (Flicker > 0.f && Lantern != nullptr)
	{
		// the hook takes the knock, too
		Flicker -= DeltaSeconds;
		const float Sway = Flicker > 0.f ? 2.2f * FMath::Sin(Flicker * 21.f) * FMath::Min(Flicker, 1.f) : 0.f;
		Lantern->SetActorRotation(FRotator(Sway, GetActorRotation().Yaw + 25.0, 0.6 * Sway));
	}
}

// ------------------------------------------------------------------ every frame
void ATDMissionLowBank::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr || Who->Interaction == nullptr) { return; }
	BindTo(Who);
	const FVector Local = GetActorTransform().InverseTransformPosition(Who->GetActorLocation() - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight())) / 100.0;

	A24::Input In;
	In.Along = Local.X;
	In.Off = Off;
	In.bOnSteps = Local.Y < -8.4 && Local.Y > -15.0;
	In.bInYard = Local.Y < -15.8 && Local.Z < YardDown + 1.0;
	In.Where = RoomAt(Local * 100.0);
	In.bDoor = bDoor;
	In.bTurned = bTurned;
	In.Has = &Has;
	In.Shots = Shots;
	In.Last = LastHow;
	In.Of = LastOf;
	In.bHeadLamp = IsLampOn(Who);
	In.bLantern = LanternAt >= 0;
	In.Strokes = Wall.Get();
	In.Counts = Counts;
	for (ATDMissionSpot* Spot : PartSpots) { In.Parts += Used.Contains(Spot) ? 1 : 0; }
	In.Keys = Keys;
	In.bSpoken = Who->Radio != nullptr && Who->Radio->IsTalking();
	const FString Toast = Who->Interaction->GetToast().ToString();
	In.bBusy = (Who->Talk != nullptr && Who->Talk->IsTalking()) || Who->Interaction->IsHoldingInteract() || (!Toast.IsEmpty() && Toast != LastPrompt);
	const std::vector<A24::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.4 step: %s; boards off %d, pictures %d, strokes %d, %s"), UTF8_TO_TCHAR(A24::StepName(LastStep)), Off, Shots, Wall.Get(), UTF8_TO_TCHAR(Has.Write().c_str()));
		if (Priya != nullptr && LastStep == EStep::Camp && !HerCamp.IsZero()) { Priya->GoTo(HerCamp); }
	}
	// counted wrong: he rubs it out and begins again
	if (Counts > Rubbed)
	{
		Rubbed = Counts;
		if (!Logic.IsCounted())
		{
			Wall.Rub();
			Strokes->ClearInstances();
			Sound(TEXT("Craft/S_TD_Craft_Cloth"), ChalkAt, 0.8f, 1.1f);
		}
	}
	for (const A24::Cue& Cue : Cues) { Act(Cue, Who); }
	// what they leave behind, she takes along
	if (LanternAt >= 0 && LanternAt < LanternPlaces.Num() - 1 && LanternPlaces.IsValidIndex(LanternAt) && FVector::Dist2D(Who->GetActorLocation(), LanternPlaces[LanternAt]) > 520.0) { PutLantern(-1); }
	OpenSpots(Who);
	TickThings(DeltaSeconds);
	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD m24] auto: does not go on to the next mission")); }
			else if (!Game->MissionDone(TEXT("M24"), 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionLowBank::Act(const A24::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A24::CueKind::Radio:
	case A24::CueKind::Say:
		if (Who->Radio != nullptr)
		{
			const bool bAloud = Cue.Kind == A24::CueKind::Say;
			const bool bOk = bAloud ? Who->Radio->SayAloud(FName(*Text)) : Who->Radio->Say(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), bAloud ? TEXT("aloud") : TEXT("radio"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A24::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A24::CueKind::Knock:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.4: something knocks, %.0f"), Cue.Number);
		Sound(TEXT("LowBank/S_TD_LowBank_Knock"), KnockAt, 1.f, 1.f - 0.015f * static_cast<float>(Cue.Number));
		Flicker = 1.1f;
		break;
	case A24::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.4 done; %s, %s"), UTF8_TO_TCHAR(Has.Write().c_str()), Has.HoldsUp() ? TEXT("it holds up") : TEXT("it does not hold up"));
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(FName(*(FString(TEXT("Evidence_")) + UTF8_TO_TCHAR(Has.Write().c_str())))); }
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 2.6f, FLinearColor::Black, true, true); }
			PC->SetIgnoreMoveInput(true);
		}
		HomeIn = 3.4f;
		break;
	}
}

// ------------------------------------------------------------------ TD_M24
void ATDMissionLowBank::Command(const TArray<FString>& Args)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Args.Num() == 0 || Args[0] == TEXT("step"))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m24] step %s; pictures %d, strokes %d, lantern at %d, %s"), UTF8_TO_TCHAR(A24::StepName(Logic.GetStep())), Shots, Wall.Get(), LanternAt, UTF8_TO_TCHAR(Has.Write().c_str()));
		return;
	}
	if (Args[0] == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep To = A24::StepFromName(TCHAR_TO_UTF8(*Args[1]));
		if (To == EStep::Done) { UE_LOG(LogTemp, Display, TEXT("[TD m24] no step called %s"), *Args[1]); return; }
		if (To > EStep::Air)
		{
			Off = A24::Boards;
			for (AActor* It : BoardThings) { Shown(It, false); }
			if (MouthShut != nullptr) { MouthShut->SetActorEnableCollision(false); }
		}
		if (To > EStep::Papers)
		{
			for (const EItem I : {EItem::Pages, EItem::Last, EItem::Pressed, EItem::Tallies}) { Has.Give(I, Logic.Gives()); }
			bDoor = true;
			if (Door != nullptr) { Door->SetActorRotation(FRotator(0.0, DoorWas + DoorTurns, 0.0)); }
		}
		if (To > EStep::Chapel) { Has.Give(EItem::Names, Logic.Gives()); }
		const FVector Feet = To == EStep::Air ? Here(9.0, 0.2) : To == EStep::Down ? Here(26.15, -2.2) : To < EStep::Chapel ? Here(26.15, -17.0, YardDown) : To == EStep::Chapel ? Here(26.15, -31.0, YardDown) : Here(26.15, -35.0, YardDown);
		Who->GetCharacterMovement()->StopMovementImmediately();
		Who->SetActorLocation(Feet + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 8.0), false, nullptr, ETeleportType::TeleportPhysics);
		if (Priya != nullptr)
		{
			Priya->Stay();
			Priya->SetActorLocation(Feet + GetActorRightVector() * 130.0 + FVector(0.0, 0.0, 92.0));
			Priya->Follow(TFunction<double(const FVector&)>());
		}
		for (const A24::Cue& Cue : Logic.GoTo(To)) { Act(Cue, Who); }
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
		UE_LOG(LogTemp, Display, TEXT("[TD m24] auto from stage %d"), AutoStage);
	}
}

void ATDMissionLowBank::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m24] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionLowBank::AutoLook(ATDCharacter* Who, const FVector& At) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((At - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionLowBank::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f) { return; }
	const bool bHands = Who->Interaction->IsHoldingInteract();
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m24] auto: NOT there after %.0f s, step %s"), Longest, UTF8_TO_TCHAR(A24::StepName(LastStep))); }
		return true;
	};
	const auto Use = [Who](AActor* Target, const TCHAR* What)
	{
		const bool bSeen = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m24] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
	};
	const auto WalkTo = [this, Who, DeltaSeconds](const FVector& To, double Near, float Longest)
	{
		const FVector At = Who->GetActorLocation();
		const double Left = FVector::Dist2D(At, To);
		if (Left < Near) { return true; }
		if (!To.Equals(AutoGoal, 1.0)) { AutoGoal = To; AutoBest = Left + 10.0; AutoStill = 0.f; }
		AutoStill = Left < AutoBest - 4.0 ? 0.f : AutoStill + DeltaSeconds;
		AutoBest = FMath::Min(AutoBest, Left);
		if (AutoStill > 1.4f && !Who->bIsCrouched) { Who->Jump(); AutoStill = 0.f; }
		if (AutoClock > Longest)
		{
			FHitResult Hit;
			const FCollisionQueryParams Params(SCENE_QUERY_STAT(TDAutoFeet24), false, Who);
			const FVector Step(0.0, 0.0, 4.0);
			GetWorld()->SweepSingleByChannel(Hit, At + Step, At + (To - At).GetSafeNormal2D() * 40.0 + Step, FQuat::Identity, ECC_Pawn, Who->GetCapsuleComponent()->GetCollisionShape(), Params);
			UE_LOG(LogTemp, Display, TEXT("[TD m24] feet: STUCK at %s, %.0f cm from %s, held by %s at %s"), *GetActorTransform().InverseTransformPosition(At).ToCompactString(), Left, *GetActorTransform().InverseTransformPosition(To).ToCompactString(),
				Hit.GetActor() != nullptr ? *Hit.GetActor()->GetActorNameOrLabel() : TEXT("nothing"), *Hit.ImpactPoint.ToCompactString());
			for (int32 K = 0; K < 8; ++K)
			{
				const FVector Way = FRotator(0.0, 45.0 * K, 0.0).Vector();
				if (GetWorld()->SweepSingleByChannel(Hit, At + Step, At + Step + Way * 12.0, FQuat::Identity, ECC_Pawn, Who->GetCapsuleComponent()->GetCollisionShape(), Params))
				{
					UE_LOG(LogTemp, Display, TEXT("[TD m24] feet: to %.0f degrees %s, %.1f cm"), 45.0 * K, *GetNameSafe(Hit.GetActor() != nullptr ? Hit.GetActor() : nullptr), Hit.Distance);
				}
			}
			AutoShot(TEXT("stuck"));
			Who->SetActorLocation(To + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 10.0), false, nullptr, ETeleportType::TeleportPhysics);
			return true;
		}
		AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 14.0));
		Who->AddMovementInput((To - At).GetSafeNormal2D(), 1.f);
		return false;
	};
	// a way through several places
	const auto Along = [&](std::initializer_list<FVector> Way, double Near = 24.0)
	{
		if (AutoPlace >= static_cast<int32>(Way.size())) { return true; }
		if (WalkTo(*(Way.begin() + AutoPlace), Near, 12.f)) { ++AutoPlace; AutoClock = 0.f; }
		return AutoPlace >= static_cast<int32>(Way.size());
	};
	const auto Do = [&](ATDMissionSpot* S, bool bDone, const TCHAR* What, float Then)
	{
		if (bDone) { AutoNext(Then); return; }
		if (bHands) { AutoWait = 0.15f; return; }
		if (AutoClock > 24.f) { UE_LOG(LogTemp, Display, TEXT("[TD m24] auto: %s: NOT done after %.0f s"), What, AutoClock); AutoNext(0.1f); return; }
		if (S != nullptr) { AutoLook(Who, S->GetActorLocation()); }
		if (S != nullptr && S->bEnabled) { Use(S, What); }
		AutoWait = 0.7f;
	};
	// goes there, looks at it and takes a picture; the picture that should not come out counts as well
	const auto Take = [&](int32 I, const FVector& From, const TCHAR* What, float Then)
	{
		if (AutoPlace == 0) { if (WalkTo(From, 16.0, 10.f)) { AutoPlace = 1; AutoClock = 0.f; AutoMark = Shots; AutoWait = 0.6f; } return; }
		if (Shots > AutoMark) { if (AutoPlace == 1) { AutoPlace = 2; AutoWait = 0.5f; return; } AutoShot(What); AutoNext(Then); return; }
		if (bHands) { AutoWait = 0.15f; return; }
		if (AutoClock > 18.f || !Papers.IsValidIndex(I)) { UE_LOG(LogTemp, Display, TEXT("[TD m24] auto: %s: NOT taken"), What); AutoNext(0.1f); return; }
		AutoLook(Who, Papers[I].At);
		if (Papers[I].Spot != nullptr && Papers[I].Spot->bEnabled) { Use(Papers[I].Spot, What); }
		AutoWait = 0.8f;
	};
	const auto Head = [Who](bool bOn) { if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(bOn ? TD::Gear::LampMode::White : TD::Gear::LampMode::Off); } };
	const auto Spot = [](const TArray<TObjectPtr<ATDMissionSpot>>& Some, int32 I) { return Some.IsValidIndex(I) ? Some[I].Get() : nullptr; };
	constexpr double D = YardDown;
	switch (AutoStage)
	{
	case 0: AutoLook(Who, Here(22.0, 0.0, 1.5)); AutoNext(1.5f); break;
	case 1: AutoShot(TEXT("Low Bank Row")); AutoNext(6.f); break;
	case 2: if (Along({Here(16.0, 0.3), Here(22.0, 0.3), Here(26.1, 0.1)})) { AutoLook(Who, Here(26.15, -1.4, 1.3)); AutoNext(3.f); } break;
	case 3: AutoShot(TEXT("boards")); AutoNext(1.f); break;
	case 4: case 5: case 6: Do(Spot(BoardSpots, AutoStage - 4), Off > AutoStage - 4, TEXT("a board"), 1.2f); break;
	case 7: if (Until(LastStep >= EStep::Down, 6.f)) { AutoLook(Who, Here(26.15, -8.0, 1.0)); AutoNext(1.f); } break;
	case 8: AutoShot(TEXT("a ginnel")); AutoNext(1.f); break;
	case 9: if (Along({Here(26.15, -1.2), Here(26.15, -7.6), Here(26.15, -9.6)})) { AutoNext(0.4f); } break;
	case 10: AutoShot(TEXT("the steps")); Who->Crouch(); AutoNext(0.6f); break;
	case 11: if (Along({Here(26.15, -12.6)})) { Who->UnCrouch(); AutoNext(0.4f); } break;
	case 12: if (Along({Here(26.15, -16.4, D)})) { AutoLook(Who, Here(25.0, -30.0, D + 2.2)); AutoNext(1.6f); } break;
	case 13: AutoShot(TEXT("the pit yard")); AutoNext(12.f); break;
	case 14: if (Along({Here(26.6, -20.0, D), Here(27.3, -23.0, D)})) { AutoNext(0.4f); } break;
	case 15: Do(DoorSpot, bDoor, TEXT("the office door"), 1.f); break;
	case 16: if (Along({Here(27.8, -23.0, D), Here(29.5, -23.0, D), Here(30.6, -23.0, D)}, 9.0)) { AutoLook(Who, Here(31.5, -21.4, D + 0.8)); AutoNext(1.f); } break;
	case 17: AutoShot(TEXT("the pit office")); AutoNext(4.f); break;
	case 18: if (Along({Here(30.7, -23.0, D), Here(32.3, -23.0, D)})) { AutoNext(0.2f); } break;
	case 19: Take(OfPages, Here(32.28, -21.85, D), TEXT("straight on: the lamp"), 3.f); break;
	case 20: Take(OfPages, Here(32.50, -22.85, D), TEXT("from the side: pages 1 and 2"), 8.f); break;
	case 21: Do(TurnSpot, bTurned, TEXT("the page"), 1.f); break;
	case 22: Take(OfLast, Here(32.50, -22.85, D), TEXT("page 3, and one that is gone"), 10.f); break;
	case 23: Take(OfPad, Here(32.40, -21.25, D), TEXT("the pad by head lamp"), 3.f); break;
	case 24: Do(Spot(LanternSpots, 1), LanternAt == 1, TEXT("the lantern on the hook"), 0.6f); break;
	case 25: Head(false); AutoNext(1.5f); break;
	case 26: Take(OfPad, Here(32.40, -21.25, D), TEXT("the pad by a lantern over it"), 3.f); break;
	case 27: Do(Spot(LanternSpots, 0), LanternAt == 0, TEXT("the lantern beside the pad"), 1.5f); break;
	case 28: Take(OfPad, Here(32.40, -21.25, D), TEXT("the pad with the light from the side"), 14.f); break;
	case 29: Head(true); AutoNext(0.8f); break;
	case 30: Take(OfPlan, Here(32.25, -20.4, D), TEXT("the plan"), 5.f); break;
	case 31: if (Along({Here(32.4, -22.7, D), Here(30.4, -23.0, D), Here(29.4, -23.0, D), Here(27.4, -23.0, D), Here(24.6, -21.6, D), Here(21.4, -21.0, D), Here(19.2, -21.3, D)})) { AutoLook(Who, Here(17.5, -21.0, D + 1.4)); AutoNext(1.f); } break;
	case 32: AutoShot(TEXT("the tally board")); AutoNext(8.f); break;
	case 33: if (Along({Here(18.5, -22.3, D)})) { AutoNext(0.3f); } break;
	case 34: Do(ChalkSpot, Wall.Get() >= 18, TEXT("a stroke"), 0.5f); if (Wall.Get() != AutoMark) { AutoMark = Wall.Get(); AutoClock = 0.f; } AutoWait = FMath::Min(AutoWait, 0.2f); break;
	case 35: Do(EnoughSpot, Counts >= 1, TEXT("eighteen"), 4.f); break;
	case 36: Do(ChalkSpot, Wall.Get() >= A24::Empty, TEXT("a stroke"), 0.5f); if (Wall.Get() != AutoMark) { AutoMark = Wall.Get(); AutoClock = 0.f; } AutoWait = FMath::Min(AutoWait, 0.2f); break;
	case 37: AutoShot(TEXT("nineteen strokes")); AutoNext(0.4f); break;
	case 38: Do(EnoughSpot, Counts >= 2, TEXT("nineteen"), 3.f); break;
	case 39: Take(OfBoard, Here(18.9, -21.0, D), TEXT("the board"), 4.f); break;
	case 40: if (Until(LastStep >= EStep::Chapel, 30.f)) { AutoNext(1.f); } break;
	case 41: if (Along({Here(21.2, -21.4, D), Here(25.6, -22.6, D), Here(26.15, -29.0, D)})) { AutoLook(Who, Here(26.15, -33.0, D + 2.0)); AutoNext(0.8f); } break;
	case 42: AutoShot(TEXT("the chapel's door")); AutoNext(0.5f); break;
	case 43: if (Along({Here(26.15, -34.4, D)})) { AutoLook(Who, Here(26.15, -41.0, D + 1.6)); AutoNext(1.2f); } break;
	case 44: AutoShot(TEXT("the chapel")); AutoNext(9.f); break;
	case 45: if (Along({Here(26.15, -38.6, D), Here(26.9, -39.7, D)})) { AutoNext(0.4f); } break;
	case 46: Do(Spot(LanternSpots, 2), LanternAt == 2, TEXT("the lantern on the rail"), 0.6f); break;
	case 47: Head(false); AutoNext(1.5f); break;
	case 48: Take(OfRail, Here(26.15, -39.85, D), TEXT("nineteen names"), 24.f); break;
	case 49: Head(true); if (Until(LastStep >= EStep::Camp, 30.f)) { AutoNext(9.f); } break;
	case 50: if (Along({Here(28.75, -40.2, D), Here(28.75, -41.6, D)})) { AutoNext(0.3f); } break;
	case 51: Do(Spot(PartSpots, 0), Used.Contains(Spot(PartSpots, 0)), TEXT("the bags"), 0.6f); break;
	case 52: if (Along({Here(26.4, -42.3, D)})) { AutoNext(0.3f); } break;
	case 53: Do(Spot(PartSpots, 1), Used.Contains(Spot(PartSpots, 1)), TEXT("the stove"), 0.6f); break;
	case 54: if (Along({Here(28.75, -41.8, D), Here(28.6, -40.1, D), Here(26.5, -39.2, D)})) { AutoNext(0.3f); } break;
	case 55: Do(Spot(PartSpots, 2), Used.Contains(Spot(PartSpots, 2)), TEXT("the lantern on the hook"), 1.f); break;
	case 56: if (Along({Here(26.15, -35.0, D)})) { AutoLook(Who, Here(26.4, -41.0, D + 1.1)); AutoNext(1.2f); } break;
	case 57: AutoShot(TEXT("Camp 2")); AutoNext(1.f); break;
	case 58: if (Until(Logic.MayPlay(), 20.f)) { AutoNext(3.f); } break;
	case 59: if (Along({Here(26.15, -38.8, D), Here(27.75, -39.4, D)})) { AutoNext(0.4f); } break;
	case 60: Do(KeySpot, Keys >= A24::Notes, TEXT("a key"), 0.4f); AutoWait = FMath::Max(AutoWait, 1.5f); break;
	case 61: AutoShot(TEXT("the harmonium")); AutoNext(1.f); break;
	case 62:
		if (LastStep != EStep::Done && AutoClock < 60.f) { AutoWait = 0.5f; break; }
		UE_LOG(LogTemp, Display, TEXT("[TD m24] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A24::StepName(LastStep)), AutoShots);
		AutoNext(6.f);
		break;
	case 63:
		if (bQuits) { if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ConsoleCommand(TEXT("quit")); } }
		bAuto = false;
		break;
	default: bAuto = false; break;
	}
}
