// THE DROP - mission 2.8 in its three levels. See TDMissionNotes.h.
#include "Mission/TDMissionNotes.h"

#include "Animation/AnimSequence.h"
#include "Body/TDColdComponent.h"
#include "Body/TDLookCloserComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Mission/TDFallingLine.h"
#include "Mission/TDHiding.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDNumberDots.h"
#include "Mission/TDPerson.h"
#include "Mission/TDRelief.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Rope/TDRopeVisual.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UI/TDFonts.h"
#include "UI/TDGameInstance.h"
#include "UI/TDPictureTaken.h"
#include "UnrealClient.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	namespace A28 = TD::Mission::Notes;
	namespace L28 = TD::Mission::Relief;

	FAutoConsoleCommandWithWorldAndArgs CommandM28(TEXT("TD_M28"), TEXT("Mission 2.8: TD_M28 step | goto <step> | auto [quit] [both] [stay] [hide <1-4>]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionNotes> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m28] no mission 2.8 in this level"));
		}));

	constexpr double Pace28 = 0.72, Careful28 = 0.36;               // m/s along the wall
	constexpr double FromWall28 = 0.34;                             // m
	constexpr float HangTime28 = 1.5f;                              // s in the sling before his feet are back
	constexpr double Hip28 = 0.98;
	constexpr float EyeInPool28 = -2.1f;                            // EV
	const FVector Crack28(15.2, 1.95, 3.3);                         // m, in the pool's frame
}

ATDMissionNotes::ATDMissionNotes()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Dots = CreateDefaultSubobject<UTDNumberDots>(TEXT("Dots"));
	Taken = CreateDefaultSubobject<UTDPictureTaken>(TEXT("Taken"));
}

void ATDMissionNotes::BeginPlay()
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

	TArray<ATDMissionSpot*> All = {StaffSpot.Get(), SlingSpot.Get(), BothSpot.Get(), CrackSpot.Get(), PageSpot.Get(), PictureSpot.Get(), BoxSpot.Get(), PullSpot.Get(), EndSpot.Get(), UpSpot.Get()};
	for (const TObjectPtr<ATDMissionSpot>& S : HideSpots) { All.Add(S.Get()); }
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionNotes::HandleSpot);
	}
	Dots->Begin(Numbers, Numbers.Num(), Priya);
	std::vector<double> At;
	for (int32 I = 0; I < BoltCount; ++I) { At.push_back(FirstBolt + BoltEvery * I); }
	Wall = TD::Rope::Traverse(At, {{3.2, 4.4}, {8.0, 9.4}}, FMath::Min(WallEnd, At.back() + 0.45));      // the last step is off the wall, while the slings still hold
	for (const TObjectPtr<AActor>& P : Pages) { Shown(P, false); }
	for (AActor* Later : {Heap.Get(), Burst.Get(), CutEnd.Get(), InTheCrack.Get()}) { Shown(Later, false); }
	Ropes = TDRopeVisual::Make(this, TEXT("Line28"));
	if (Ropes != nullptr && RopePaint != nullptr) { Ropes->SetMaterial(0, RopePaint); }
	if (Krab != nullptr)
	{
		Krabs = NewObject<UInstancedStaticMeshComponent>(this);
		Krabs->SetupAttachment(RootComponent);
		Krabs->SetMobility(EComponentMobility::Movable);
		Krabs->SetStaticMesh(Krab);
		Krabs->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Krabs->RegisterComponent();
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8, place %d: Priya %s, %d numbers, %d pages, box %s, heap %s, %d hiding places, Lyle %s, Carrick %s, %d lamps"), Place, *GetNameSafe(Priya), Numbers.Num(), Pages.Num(), *GetNameSafe(Box),
		*GetNameSafe(Heap), HideSpots.Num(), *GetNameSafe(Lyle), *GetNameSafe(Carrick), Lamps.Num());
}

void ATDMissionNotes::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UTDTalkComponent* Talk = BoundTalk.Get()) { Talk->OnOutcome.RemoveAll(this); }
	Card(FString());
	Super::EndPlay(Reason);
}

void ATDMissionNotes::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	Logic = A28::Mission();
	if (UTDTalkComponent* Talk = BoundTalk.Get()) { Talk->OnOutcome.RemoveAll(this); }
	BoundTalk = Who->Talk;
	if (Who->Talk != nullptr) { Who->Talk->OnOutcome.AddUObject(this, &ATDMissionNotes::HandleOutcome); }
	if (Who->HeadLamp != nullptr)
	{
		Who->HeadLamp->SetMode(TD::Gear::LampMode::White);
		Who->HeadLamp->SetDarkestExposure(Place == 1 ? EyeInPool28 : -0.9f);
	}
	if (Who->Cold != nullptr) { Who->Cold->AirC = Place == 1 ? 9.f : 7.f; Who->Cold->WindKmh = 3.f; }
	if (Place < 3) { SheAlong(); }
	else { UnderFor = 0.f; }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8 place %d begins with the player at %s"), Place, *Local(Who->GetActorLocation()).ToCompactString());
}

bool ATDMissionNotes::IsUsingPad() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return It->IsUsingPad(); }
	return false;
}

void ATDMissionNotes::Shown(AActor* What, bool bThere) const
{
	if (What == nullptr) { return; }
	What->SetActorHiddenInGame(!bThere);
	What->SetActorEnableCollision(bThere);
}

USoundBase* ATDMissionNotes::Load(const TCHAR* Path)
{
	TObjectPtr<USoundBase>* Known = Heard.Find(Path);
	if (Known == nullptr)
	{
		Known = &Heard.Add(Path, LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/%s.%s"), Path, *FPaths::GetCleanFilename(Path)), nullptr, LOAD_Quiet | LOAD_NoWarn));
		if (*Known == nullptr) { UE_LOG(LogTemp, Warning, TEXT("[TD mission] 2.8: no sound %s"), Path); }
	}
	return *Known;
}

void ATDMissionNotes::Sound(const TCHAR* Path, const FVector& Where, float Loud, float Pitch)
{
	if (USoundBase* S = Load(Path)) { UGameplayStatics::PlaySoundAtLocation(this, S, Where, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fades); }
}

void ATDMissionNotes::Loop(FName Name, const FVector& Where, float Volume, float Pitch)
{
	TObjectPtr<UAudioComponent>* C = Loops.Find(Name);
	if (C == nullptr)
	{
		if (Volume < 0.004f) { return; }
		USoundBase* S = Load(*FString::Printf(TEXT("Notes/S_TD_Notes_%s"), *Name.ToString()));
		if (S == nullptr) { Loops.Add(Name, nullptr); return; }
		C = &Loops.Add(Name, UGameplayStatics::SpawnSoundAtLocation(this, S, Where, FRotator::ZeroRotator, FMath::Max(Volume, 0.001f), Pitch, FMath::FRandRange(0.f, 2.f), Fades, nullptr, false));
	}
	if (*C == nullptr) { return; }
	(*C)->SetWorldLocation(Where);
	(*C)->SetVolumeMultiplier(FMath::Max(Volume, 0.001f));
	(*C)->SetPitchMultiplier(Pitch);
}

void ATDMissionNotes::Goes(ATDCharacter* Who, const FVector& M, const FVector& LooksAt) const
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->SetActorLocation(Here(M) + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.0), false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((Here(LooksAt) - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionNotes::SheIs(const FVector& M, double Yaw, bool bSits)
{
	if (Priya == nullptr) { return; }
	Priya->Stay();
	Priya->SetActorLocationAndRotation(Here(M) + FVector(0.0, 0.0, bSits ? ATDPerson::SitsAt : 92.0), FRotator(0.0, GetActorRotation().Yaw + Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
	if (bSits ? HerSit != nullptr : HerStand != nullptr) { Priya->Change(bSits ? HerSit : HerStand, bSits, 0.3f); }
}

void ATDMissionNotes::SheAlong()
{
	if (Priya != nullptr) { Priya->Follow(TFunction<double(const FVector&)>()); }
}

void ATDMissionNotes::Remember(const TCHAR* What) const
{
	if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(FName(What)); }
}

void ATDMissionNotes::Fade(float From, float To, float Seconds, bool bHold)
{
	const ATDCharacter* Who = BoundTo.Get();
	APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
	if (PC != nullptr && PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(From, To, Seconds, FLinearColor::Black, false, bHold); }
}

void ATDMissionNotes::Card(const FString& Text)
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

// ------------------------------------------------------------------ what he uses
void ATDMissionNotes::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	const FVector Where = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8 used: %s"), *Spot->SpotId.ToString());
	if (Spot == StaffSpot) { bStaff = true; Used.Add(Spot); }
	else if (Spot == SlingSpot || Spot == BothSpot)
	{
		if (!bOnWall)
		{
			bOnWall = true;
			Wall.Begin();
			Who->GetCharacterMovement()->StopMovementImmediately();
			Who->GetCharacterMovement()->SetMovementMode(MOVE_Flying);
			Sound(TEXT("Notes/S_TD_Notes_Krab"), Where, 0.9f);
			return;
		}
		const bool bBoth = Spot == BothSpot;
		if (Wall.Move(bBoth)) { Sound(TEXT("Notes/S_TD_Notes_Krab"), Where, 0.8f, bBoth ? 0.92f : 1.06f); }
	}
	else if (Spot == CrackSpot)
	{
		bBook = true;
		Used.Add(Spot);
		if (DryBag != nullptr) { DryBag->SetActorLocationAndRotation(Here(Shelf + FVector(-0.34, -0.02, 0.05)), FRotator(0.0, GetActorRotation().Yaw + 70.0, 8.0)); }
		Turn(0);
		Sound(TEXT("Notes/S_TD_Notes_Bag"), Where, 0.9f);
	}
	else if (Spot == PageSpot) { Turn(Page >= A28::PageCount ? 1 : Page + 1); Sound(TEXT("Notes/S_TD_Notes_Page"), Where, 0.8f, FMath::FRandRange(0.94f, 1.06f)); }
	else if (Spot == PictureSpot) { Picture(Who); }
	else if (Spot == BoxSpot)
	{
		bHung = true;
		Used.Add(Spot);
		if (Box != nullptr) { Box->SetActorLocationAndRotation(Here(FVector(0.0, 0.0, 0.62)), FRotator(0.0, GetActorRotation().Yaw + 20.0, 0.0)); }
		Sound(TEXT("Notes/S_TD_Notes_Krab"), Where, 1.f, 0.85f);
	}
	else if (Spot == PullSpot) { ++Pulls; Tugs = 1.f; Sound(TEXT("River/S_TD_River_Stroke"), Where, 0.6f, 1.2f); }
	else if (Spot == EndSpot) { bEnd = true; Used.Add(Spot); }
	else if (Spot == UpSpot)
	{
		// the last five metres: his own rope, and then an edge with lamps behind it
		Used.Add(Spot);
		Fade(0.f, 1.f, 1.0f, true);
		DarkFor = 1.8f;
		Sound(TEXT("River/S_TD_River_Stroke"), Where, 0.5f, 0.8f);
	}
	else if (const int32 I = HideSpots.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; }); I != INDEX_NONE)
	{
		Hid = I + 1;
		if (Hid == 4) { Shown(InTheCrack, true); }
		Sound(TEXT("Notes/S_TD_Notes_Bag"), Where, 0.5f, 1.1f);
	}
}

void ATDMissionNotes::HandleOutcome(FName Outcome, AActor* /*With*/)
{
	const FString What = Outcome.ToString();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8 talk: %s"), *What);
	if (What == TEXT("M28_Search"))
	{
		const TD::Mission::Hidden Where = static_cast<TD::Mission::Hidden>(FMath::Clamp(Hid, 0, 4));
		const TD::Mission::Original Now = TD::Mission::BecomesOf(Where);
		bTaken = Now == TD::Mission::Original::Taken;
		Remember(bTaken ? TEXT("M28_Original_taken") : Now == TD::Mission::Original::Kept ? TEXT("M28_Original_kept") : TEXT("M28_Original_below"));
		SearchIn = 3.4f;
		if (Guard != nullptr && BoundTo.IsValid()) { Guard->TurnTo(BoundTo->GetActorLocation(), 0.8f); }
		Sound(TEXT("Notes/S_TD_Notes_Search"), Here(OnDeck + FVector(-1.0, 0.4, 0.9)), 0.8f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8: they look; the book was in: %s, and is %s"), UTF8_TO_TCHAR(TD::Mission::HiddenName(Where)), bTaken ? TEXT("theirs now") : TEXT("not found"));
	}
	if (What == TEXT("M28_Over")) { bTalkOver = true; }
}

void ATDMissionNotes::OpenSpots(const ATDCharacter* Who)
{
	const bool bFree = DarkFor < 0.f && LeaveIn < 0.f && !bStruck;
	const auto Set = [this, bFree](ATDMissionSpot* Spot, bool bWanted)
	{
		if (Spot == nullptr) { return; }
		const bool bOn = bWanted && bFree && !Used.Contains(Spot);
		if (Spot->bEnabled != bOn) { Spot->SetEnabled(bOn); }
	};
	if (Place == 1)
	{
		Set(StaffSpot, LastStep == EStep::Follow);
		const int32 Next = bOnWall ? Wall.GetNext() : 0;
		const bool bHands = bOnWall && !bAcross && HangFor <= 0.f && !Wall.IsMoving();
		if (SlingSpot != nullptr && Next >= 0) { SlingSpot->SetActorLocation(Here(BoltAt(Next) - FVector(0.0, 0.10, 0.0))); }
		const int32 Quick = FMath::Max(Wall.GetHook(0), Wall.GetHook(1)) + 1;
		const bool bQuick = bHands && Quick < BoltCount && FMath::Abs(BoltAt(Quick).X - Wall.GetAt()) < TD::Rope::Traverse::Reaches;
		if (BothSpot != nullptr && bQuick) { BothSpot->SetActorLocation(Here(BoltAt(Quick) - FVector(0.0, 0.10, 0.24))); }
		Set(SlingSpot, bOnWall ? bHands && Next >= 0 : LastStep == EStep::Follow && Him.X > -3.0);
		Set(BothSpot, bQuick);
		Set(CrackSpot, LastStep == EStep::Crack && bYellow);
		Set(PageSpot, LastStep == EStep::Pages);
		Set(PictureSpot, LastStep == EStep::Pages && Page >= 1 && !ShotOf.Contains(Page));
	}
	else if (Place == 2)
	{
		Set(BoxSpot, LastStep == EStep::Line);
		Set(PullSpot, LastStep == EStep::Line && bHung && Pulls < 3 && !bFalls);
		Set(EndSpot, LastStep == EStep::Cut);
	}
	else
	{
		const bool bHide = LastStep == EStep::Hide && !bUp;
		for (ATDMissionSpot* S : HideSpots) { Set(S, bHide && Hid == 0 && UnderFor > 3.f); }
		Set(UpSpot, bHide && UnderFor > 3.f);
	}
	(void)Who;
}

// ------------------------------------------------------------------ 1: the wall
double ATDMissionNotes::FootAt(double X) const { return 1.4 + 0.6 * FMath::Clamp(X / FMath::Max(WallEnd, 1.0), 0.0, 1.0); }

FVector ATDMissionNotes::BoltAt(int32 I) const
{
	const double X = FirstBolt + BoltEvery * I;
	return FVector(X, 0.0, FootAt(X) + 1.32 + 0.09 * FMath::Sin(5.0 * I));
}

void ATDMissionNotes::TickWall(float DeltaSeconds, ATDCharacter* Who)
{
	if (!bOnWall || bAcross) { return; }
	UCharacterMovementComponent* Legs = Who->GetCharacterMovement();
	const APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (bFell)
	{
		// down, and nothing that holds: black before the water
		HangFor += DeltaSeconds;
		Who->AddActorWorldOffset(FVector(0.0, 0.0, -981.0 * HangFor * DeltaSeconds), false, nullptr, ETeleportType::TeleportPhysics);
		Legs->Velocity = FVector::ZeroVector;
		return;
	}
	const bool bSlow = PC != nullptr && (PC->IsInputKeyDown(EKeys::LeftControl) || PC->IsInputKeyDown(EKeys::Gamepad_LeftShoulder));
	const double Asks = FVector::DotProduct(Who->GetLastMovementInputVector(), Along());
	const double Pace = FMath::Abs(Asks) < 0.2 || HangFor > 0.f ? 0.0 : FMath::Clamp(Asks, -1.0, 1.0) * (bSlow ? Careful28 : Pace28);
	const TD::Rope::Foot Foot = Wall.Tick(DeltaSeconds, Pace);
	if (Wall.GetOn() == 0) { bWasBoth = true; }
	else if (bWasBoth) { bWasBoth = false; bBothOff = true; }
	HangFor = FMath::Max(0.f, HangFor - DeltaSeconds);
	if (Foot == TD::Rope::Foot::Held)
	{
		++Held;
		HangFor = HangTime28;
		Sound(TEXT("Notes/S_TD_Notes_Slip"), Who->GetActorLocation(), 1.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8: his feet go at %.1f m; the sling holds"), Wall.GetAt());
	}
	if (Foot == TD::Rope::Foot::Gone)
	{
		bFell = true;
		HangFor = 0.f;
		DarkFor = 2.6f;
		Fade(0.f, 1.f, 0.7f, true);
		Sound(TEXT("Notes/S_TD_Notes_Slip"), Who->GetActorLocation(), 1.f, 0.9f);
		if (Who->Cold != nullptr) { Who->Cold->Set(Who->Cold->GetCore() - 0.7f, 1.f); }
		if (APlayerController* Mine = Cast<APlayerController>(Who->GetController())) { Mine->SetIgnoreMoveInput(true); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8: his feet go at %.1f m, and both slings are in his hand"), Wall.GetAt());
		return;
	}
	const double X = Wall.GetAt();
	const double Drop = HangFor > 0.f ? 0.46 * FMath::Sin(UE_PI * FMath::Clamp(static_cast<double>(HangFor / HangTime28), 0.0, 1.0)) : 0.0;
	const FVector Goal = Here(FVector(X + 0.05 * Drop * FMath::Sin(9.0 * HangFor), -FromWall28 - 0.2 * Drop, FootAt(X) - Drop)) + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.0);
	Who->SetActorLocation(FMath::VInterpTo(Who->GetActorLocation(), Goal, DeltaSeconds, 12.f), false, nullptr, ETeleportType::TeleportPhysics);
	Legs->Velocity = FVector::ZeroVector;
	if (!Wall.IsOver()) { return; }
	bAcross = true;
	Legs->SetMovementMode(MOVE_Walking);
	Goes(Who, FVector(WallEnd + 0.7, 0.8, FootAt(WallEnd)), Crack28);
	SheIs(FVector(WallEnd + 0.6, 1.5, FootAt(WallEnd)), 0.0, false);       // she has come after him while he looked where he put his feet
	SheAlong();
}

// ------------------------------------------------------------------ 1: the book
void ATDMissionNotes::Turn(int32 To)
{
	Page = To;
	for (int32 I = 0; I < Pages.Num(); ++I)
	{
		if (Pages[I] == nullptr) { continue; }
		Pages[I]->SetActorLocation(Here(Shelf));
		Shown(Pages[I], I == To);
	}
}

void ATDMissionNotes::TickBook(float DeltaSeconds, ATDCharacter* Who)
{
	// whoever stands still and looks at the page leans over it, and his eye gets used to white paper
	const FVector ToBook = Here(Shelf) - Who->GetPawnViewLocation();
	const bool bReads = LastStep == EStep::Pages && Page >= 1 && ToBook.Size() < 210.0 && FVector::DotProduct(ToBook.GetSafeNormal(), Who->GetControlRotation().Vector()) > 0.94 && Who->GetVelocity().Size2D() < 30.0;
	if (bReads && Who->LookCloser != nullptr) { Who->LookCloser->Ask(); }
	const float Was = Leans;
	Leans = FMath::FInterpTo(Leans, bReads ? 1.f : 0.f, DeltaSeconds, bReads ? 1.8f : 3.5f);
	if (!FMath::IsNearlyEqual(Was, Leans, 1.0e-4f))
	{
		if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetDarkestExposure(FMath::Lerp(EyeInPool28, 1.4f, Leans)); }
	}
	if (LastStep == EStep::Crack && !bYellow)
	{
		const FVector To = Here(Crack28) - Who->GetPawnViewLocation();
		const bool bLooks = To.Size() < 270.0 && FVector::DotProduct(To.GetSafeNormal(), Who->GetControlRotation().Vector()) > 0.95;
		SeenFor = bLooks ? SeenFor + DeltaSeconds : 0.f;
		bYellow = SeenFor > 0.5f;
	}
}

void ATDMissionNotes::Picture(const ATDCharacter* Who)
{
	const AActor* Open = Pages.IsValidIndex(Page) ? Pages[Page].Get() : nullptr;
	const FVector At = Here(Shelf) + FVector(0.0, 0.0, 1.0), Up = Open != nullptr ? Open->GetActorUpVector() : FVector::UpVector, Eye = Who->GetPawnViewLocation(), ToEye = (Eye - At).GetSafeNormal();
	std::vector<L28::Light> On;
	const auto Add = [&](const FVector& From, double Candela)
	{
		const FVector D = From - At, To = D.GetSafeNormal();
		L28::Light L;
		L.Elevation = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(FVector::DotProduct(To, Up), -1.0, 1.0)));
		L.Lux = Candela / FMath::Max(D.SizeSquared() / 1.0e4, 0.01);
		// the paper is made for rain, and shines
		L.Mirror = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Up * (2.0 * FVector::DotProduct(To, Up)) - To, ToEye), -1.0, 1.0)));
		On.push_back(L);
	};
	if (Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() != TD::Gear::LampMode::Off) { Add(Eye + FVector(0.0, 0.0, 10.0), 700.0); }
	if (Priya != nullptr && FVector::Dist(Priya->GetActorLocation(), At) < 350.0) { Add(Priya->GetActorLocation() + FVector(0.0, 0.0, 78.0), 260.0); }
	const L28::Why How = L28::Read(L28::Kind::Ink, On);
	if (How == L28::Why::Fine) { ShotOf.Add(Page); Shot = ShotOf.Num(); }
	else if (How == L28::Why::Glare) { ++Glare; }
	Sound(TEXT("LowBank/S_TD_LowBank_Shutter"), Eye, 0.8f);
	Taken->Take(Eye, At, 14.5, L28::Falls(On), false, FText::FromString(FString::Printf(TEXT("%04d   %s"), 1960 + Glare + Shot, How == L28::Why::Fine ? TEXT("SAVED") : How == L28::Why::Glare ? TEXT("GLARE") : TEXT("TOO DARK"))), {});
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8 picture of page %d: %s (glare %.2f, %.0f lx), %d of %d"), Page, How == L28::Why::Fine ? TEXT("fine") : How == L28::Why::Glare ? TEXT("glare") : TEXT("dark"), L28::Glare(On), L28::Falls(On), Shot,
		A28::PageCount);
}

// ------------------------------------------------------------------ 2: the line
void ATDMissionNotes::TickLine(float DeltaSeconds, ATDCharacter* Who)
{
	Tugs = FMath::Max(0.f, Tugs - 2.2f * DeltaSeconds);
	if (!bFalls || bLanded) { return; }
	const double Whole = TD::Mission::FallTakes(LineLong);
	FallFor += DeltaSeconds;
	const double High = LineLong - TD::Mission::FallenAfter(FallFor);
	const float Near = static_cast<float>(FMath::Clamp(FallFor / Whole, 0.0, 1.0));
	Loop(TEXT("Falling"), Here(FVector(0.0, 0.0, FMath::Clamp(High, 1.0, 60.0))), 0.05f + 0.95f * Near * Near, 0.7f + 0.7f * Near);
	if (Heap != nullptr)
	{
		// what hung lowest lies first; the heap grows until the end of it comes
		Shown(Heap, FallFor > 0.5f);
		Heap->SetActorEnableCollision(false);
		Heap->SetActorScale3D(FVector(0.55 + 0.45 * Near, 0.55 + 0.45 * Near, 0.25 + 0.75 * Near));
	}
	if (Burst != nullptr && High < 70.0)
	{
		Shown(Burst, true);
		Burst->SetActorEnableCollision(false);
		Burst->SetActorLocationAndRotation(Here(FVector(0.5, 0.2, FMath::Max(High, 0.0))), FRotator(70.0 * FMath::Sin(3.0 * FallFor), 200.0 * FallFor, 40.0 * FallFor));
	}
	if (High > 0.0) { return; }
	bLanded = true;
	Loop(TEXT("Falling"), Here(FVector::ZeroVector), 0.f);
	Shown(Burst, true);
	if (Burst != nullptr) { Burst->SetActorLocationAndRotation(Here(FVector(0.5, 0.2, 0.0)), FRotator(0.0, GetActorRotation().Yaw + 35.0, 0.0)); }
	Shown(CutEnd, true);
	Sound(TEXT("Notes/S_TD_Notes_Land"), Here(FVector(0.0, 0.0, 0.3)), 1.f);
	const double Away = FVector::Dist2D(Him, FVector::ZeroVector);
	FHitResult Roof;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(TDRoof28), false, Who);
	const bool bUnder = GetWorld()->LineTraceSingleByChannel(Roof, Who->GetPawnViewLocation(), Who->GetPawnViewLocation() + FVector(0.0, 0.0, 700.0), ECC_Visibility, Params);
	const TD::Mission::Blow Blow = TD::Mission::BlowAt(Away, bUnder);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8: it is down after %.1f s; he is %.1f m away, %s: %s"), FallFor, Away, bUnder ? TEXT("under something") : TEXT("in the open"),
		Blow == TD::Mission::Blow::None ? TEXT("nothing") : Blow == TD::Mission::Blow::Grazed ? TEXT("grazed") : TEXT("struck"));
	if (Blow != TD::Mission::Blow::Struck) { return; }
	bStruck = true;
	DarkFor = 5.0f;
	Fade(0.f, 1.f, 0.25f, true);
	if (APlayerController* Mine = Cast<APlayerController>(Who->GetController())) { Mine->SetIgnoreMoveInput(true); }
}

// ------------------------------------------------------------------ 3: the edge
void ATDMissionNotes::TickEdge(float DeltaSeconds, ATDCharacter* Who)
{
	UnderFor += DeltaSeconds;
	if (SearchIn > 0.f && (SearchIn -= DeltaSeconds) <= 0.f && Who->Talk != nullptr)
	{
		SearchIn = -1.f;
		Who->Talk->Begin(bTaken ? FName(TEXT("M28_Carrick_05")) : FName(TEXT("M28_Carrick_08")), Carrick);
	}
	if (LastStep == EStep::Closed && FVector::Dist2D(Him, Outside) < 3.6) { bGate = true; }
}

void ATDMissionNotes::DrawRopes(const ATDCharacter* Who)
{
	TArray<FTransform> Out, Hooks;
	const auto Hanging = [&Out](const FVector& A, const FVector& B, double SagCm, double Thick, int32 Pieces)
	{
		TArray<FVector> P;
		for (int32 I = 0; I <= Pieces; ++I)
		{
			const double T = static_cast<double>(I) / Pieces;
			P.Add(FMath::Lerp(A, B, T) - FVector(0.0, 0.0, 4.0 * SagCm * T * (1.0 - T)));
		}
		TDRopeVisual::AddRope(P, Thick, Out);
	};
	if (Place == 1 && bOnWall && !bAcross)
	{
		const FVector Hip = Who->GetActorLocation() + FVector(0.0, 0.0, -90.0 + 100.0 * Hip28) + GetActorRightVector() * 12.0;
		for (int32 S = 0; S < 2; ++S)
		{
			const int32 I = Wall.GetHook(S);
			const FVector Far = I >= 0 ? Here(BoltAt(I) - FVector(0.05 * S, 0.05, 0.02 * S)) : Hip + Along() * 34.0 + FVector(0.0, 0.0, 22.0);
			const FVector Back = (Hip - Far).GetSafeNormal(), To = Krab != nullptr ? Far + Back * 9.0 : Far;      // the krab lies between the bolt and the sling
			const double Spare = 100.0 * TD::Rope::Traverse::Sling[S] - FVector::Dist(Hip, Far);
			Hanging(Hip, To, FMath::Clamp(0.45 * Spare, 0.0, 30.0), 1.1, 6);
			Hooks.Add(FTransform(FRotationMatrix::MakeFromZX(Back, Along()).Rotator(), To));
		}
	}
	if (Place == 2 && !bLanded)
	{
		const double High = bFalls ? FMath::Max(LineLong - TD::Mission::FallenAfter(FallFor), 0.0) : LineLong;
		const double Shows = FMath::Min(High, 62.0), T = FallFor;
		// falling, a piece is the same bit of the rope all the way down, and there are always as many of them
		const double Long = FMath::Min(LineLong, 100.0);
		const int32 Pieces = bFalls ? FMath::CeilToInt32(6.0 * Long) : 40;
		TArray<FVector> P;
		for (int32 I = 0; I <= Pieces; ++I)
		{
			const double M = Long * I / Pieces, Z = bFalls ? High - M : 1.05 + (Shows - 1.05) * I / Pieces;      // M is the way to the cut end
			// tight as long as it hangs. What has landed keeps a millimetre between its points: pieces with no length are left out, and with another number of them the
			// engine forgets how each one moved
			FVector At(0.012 * Tugs * FMath::Sin(0.9 * Z), 0.012 * Tugs * FMath::Cos(0.7 * Z), FMath::Max(Z, 0.05 + 0.001 * (I % 2)));
			if (bFalls)
			{
				// all of it falls at once, along its own line; only the cut end throws itself about, and that comes down last
				const double Wide = (0.06 + 0.5 * FMath::Min(T, 2.2)) * (0.13 + 0.87 * FMath::Exp(-M / 8.0)) * FMath::Clamp(0.25 + Z / 8.0, 0.12, 1.0);
				At.X = Wide * (0.52 * FMath::Sin(0.83 * M + 1.1 * T) + 0.34 * FMath::Sin(2.3 * M - 1.9 * T + 1.3) + 0.10 * FMath::Sin(4.1 * M + 2.7 * T));
				At.Y = Wide * (0.52 * FMath::Cos(0.71 * M - 0.9 * T) + 0.34 * FMath::Sin(2.0 * M + 2.2 * T + 4.0) + 0.10 * FMath::Cos(3.7 * M - 3.1 * T));
			}
			P.Add(Here(At));
		}
		const FVector Eye = Who->GetPawnViewLocation();
		for (int32 I = 0; I < Pieces; I += 10)
		{
			// far up it gets no thinner than a point of the picture, or it falls into dashes
			TDRopeVisual::AddRope(TArray<FVector>(P.GetData() + I, FMath::Min(11, P.Num() - I)), FMath::Max(1.1, 0.0013 * FVector::Dist(Eye, P[I])), Out);
		}
	}
	TDRopeVisual::Show(Ropes, Out, Place == 2 && bFalls && !bLanded);
	if (Krabs != nullptr)
	{
		if (Krabs->GetInstanceCount() != Hooks.Num()) { Krabs->ClearInstances(); for (const FTransform& H : Hooks) { Krabs->AddInstance(H, true); } }
		else { for (int32 I = 0; I < Hooks.Num(); ++I) { Krabs->UpdateInstanceTransform(I, Hooks[I], true, I + 1 == Hooks.Num(), true); } }
	}
}

void ATDMissionNotes::TickNoise(const ATDCharacter* /*Who*/)
{
	const auto Ramp = [](double X, double A, double B) { return static_cast<float>(FMath::SmoothStep(A, B, X)); };
	const float Black = DarkFor >= 0.f ? 0.5f : 1.f;
	if (Place == 1)
	{
		const float Near = Ramp(Him.X, -16.0, 1.0);
		Loop(TEXT("Fall"), Here(FVector(1.5, -5.0, -6.0)), Black * (0.30f + 0.70f * Near));
		Loop(TEXT("Boil"), Here(FVector(8.0, -5.0, -11.0)), Black * 0.8f * Near);
	}
	else if (Place == 3) { Loop(TEXT("Night"), Here(FVector(-8.0, 0.0, 8.0)), 0.5f); }
}

// ------------------------------------------------------------------ every frame
void ATDMissionNotes::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr || Who->Interaction == nullptr) { return; }
	BindTo(Who);
	Him = Local(Who->GetActorLocation() - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
	if (Place == 1) { Dots->Look(DeltaSeconds, Who, 0, false); }

	const bool bTalks = Who->Radio != nullptr && Who->Radio->IsTalking();
	const bool bAnswers = Who->Talk != nullptr && Who->Talk->IsTalking();
	A28::Input In;
	In.Place = Place;
	In.bStaff = bStaff;
	In.bAtWall = Place == 1 && Him.X > -2.2;
	In.bOnWall = bOnWall;
	In.Along = Wall.GetAt() / FMath::Max(WallEnd, 1.0);
	In.Held = Held;
	In.bBothOff = bBothOff;
	In.bFell = bFell;
	In.bBackAtStart = bBackAtStart;
	In.bAcross = bAcross;
	In.bLast = Place == 1 && bAcross && Dots->GetFound() >= Numbers.Num();
	In.bSeenYellow = bYellow;
	In.bBook = bBook;
	In.Page = Page;
	In.Glare = Glare;
	In.Shots = Shot;
	In.bAtLine = Place == 2 && FVector::Dist2D(Him, FVector::ZeroVector) < 2.6;
	In.bHung = bHung;
	In.Pulls = Pulls;
	In.bLanded = bLanded;
	In.bStruck = bStruck;
	In.bEnd = bEnd;
	In.bUnderEdge = Place == 3 && UnderFor > 2.f;
	In.Hidden = Hid;
	In.bUp = bUp;
	In.bTalkOver = bTalkOver;
	In.bTaken = bTaken;
	In.bGate = bGate;
	In.bSpoken = bTalks || bAnswers;
	const FString Toast = Who->Interaction->GetToast().ToString();
	In.bBusy = bAnswers || Who->Interaction->IsHoldingInteract() || (!Toast.IsEmpty() && Toast != LastPrompt);
	if (LeaveIn < 0.f)
	{
		const std::vector<A28::Cue> Cues = Logic.Tick(DeltaSeconds, In);
		for (const A28::Cue& Cue : Cues) { Act(Cue, Who); }
	}
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		if (LastStep == EStep::Falls && Priya != nullptr) { Priya->GoTo(Here(HerShelter)); }                                       // she has a doorway behind her
		if (LastStep == EStep::Crack) { SheAlong(); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8 step: %s; he at %s, along %.1f, held %d, page %d, shots %d, pulls %d, hid %d"), UTF8_TO_TCHAR(A28::StepName(LastStep)), *Him.ToCompactString(), Wall.GetAt(), Held, Page, Shot, Pulls, Hid);
	}
	bBackAtStart = false;
	if (DarkFor >= 0.f && (DarkFor -= DeltaSeconds) < 0.f)
	{
		DarkFor = -1.f;
		if (bFell)
		{
			bFell = bOnWall = false;
			bBackAtStart = true;
			HangFor = 0.f;
			Who->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
			Goes(Who, FVector(-1.4, 0.9, 1.4), FVector(1.0, 0.2, 2.6));
			SheIs(FVector(-1.9, 1.7, 1.4), -40.0, false);
			PC->ResetIgnoreMoveInput();
			Fade(1.f, 0.f, 1.6f, false);
		}
		else if (bStruck)
		{
			// a moment earlier; this time he knows what the whistling is
			bStruck = bLanded = bFalls = false;
			Pulls = 0;
			FallFor = 0.f;
			for (AActor* Later : {Heap.Get(), Burst.Get(), CutEnd.Get()}) { Shown(Later, false); }
			Logic.Again();
			LastStep = Logic.GetStep();
			Goes(Who, FVector(-1.1, 0.4, 0.0), FVector(0.0, 0.0, 1.2));
			SheIs(FVector(0.5, -1.9, 0.0), 110.0, false);
			PC->ResetIgnoreMoveInput();
			Fade(1.f, 0.f, 1.6f, false);
		}
		else if (Place == 3 && !bUp)
		{
			bUp = true;
			if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); }      // one does not talk to people with a lamp in their faces
			Goes(Who, OnDeck, OnDeck + FVector(-3.0, 0.0, 1.4));
			SheIs(HerOnDeck, 180.0, false);
			Fade(1.f, 0.f, 1.4f, false);
		}
	}
	OpenSpots(Who);
	if (Place == 1) { TickWall(DeltaSeconds, Who); TickBook(DeltaSeconds, Who); }
	else if (Place == 2) { TickLine(DeltaSeconds, Who); }
	else { TickEdge(DeltaSeconds, Who); }
	DrawRopes(Who);
	TickNoise(Who);
	if (LeaveIn > 0.f && (LeaveIn -= DeltaSeconds) <= 0.f)
	{
		if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD m28] auto: does not go on to %s"), *NextLevel); LeaveIn = 0.f; }
		else if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->TravelTo(NextLevel, 0.f); }
	}
	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD m28] auto: does not go on to the next mission")); }
			else if (!Game->MissionDone(TEXT("M28"), 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionNotes::Act(const A28::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	switch (Cue.Kind)
	{
	case A28::CueKind::Say:
	case A28::CueKind::Shout:
	case A28::CueKind::Whisper:
	case A28::CueKind::Radio:
		if (Who->Radio != nullptr)
		{
			const bool bRadio = Cue.Kind == A28::CueKind::Radio;
			const bool bOk = bRadio ? Who->Radio->Say(FName(*Text)) : Who->Radio->SayAloud(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), bRadio ? TEXT("radio") : TEXT("aloud"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A28::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (LastStep == EStep::Wall) { LastPrompt += IsUsingPad() ? TEXT("  (slowly: left shoulder)") : TEXT("  (slowly: [Ctrl])"); }
		Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A28::CueKind::Leave:
		if (Place == 1) { Remember(TEXT("M28_Shots")); }
		LeaveIn = 3.4f;
		if (PC != nullptr) { PC->SetIgnoreMoveInput(true); }
		Fade(0.f, 1.f, 1.6f, true);
		Card(Cue.Number == 2 ? TEXT("NINE HOURS LATER\n90 M") : TEXT("33 M OF ROPE LATER\n5 M"));
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8: on to place %d, %s"), Cue.Number, *NextLevel);
		break;
	case A28::CueKind::CutsIt:
		bFalls = true;
		FallFor = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8: up there somebody cuts it; it takes %.1f s"), TD::Mission::FallTakes(LineLong));
		break;
	case A28::CueKind::GoesDead: bDead = true; Sound(TEXT("Notes/S_TD_Notes_Dead"), Who->GetPawnViewLocation(), 0.8f); break;
	case A28::CueKind::Talks:
		if (Who->Talk == nullptr || !Who->Talk->Begin(TEXT("M28_Lyle_01"), Lyle))
		{
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8: nobody talks at the rim; it goes on without"));
			bTalkOver = true;
			bTaken = TD::Mission::BecomesOf(static_cast<TD::Mission::Hidden>(FMath::Clamp(Hid, 0, 4))) == TD::Mission::Original::Taken;
		}
		break;
	case A28::CueKind::LampOut:
	{
		const int32 I = Cue.Number - 1;
		LampsOut = Cue.Number;
		if (!Lamps.IsValidIndex(I) || Lamps[I] == nullptr) { break; }
		TArray<ULightComponent*> Lights;
		Lamps[I]->GetComponents(Lights);
		for (ULightComponent* L : Lights) { L->SetVisibility(false); }
		TArray<AActor*> Kids;
		Lamps[I]->GetAttachedActors(Kids);
		for (AActor* Kid : Kids)                                                      // a light tower stays, only its four lamps go dark; a plain bright face goes
		{
			UStaticMeshComponent* Tower = Kid->FindComponentByClass<UStaticMeshComponent>();
			const int32 Lens = Tower != nullptr ? Tower->GetMaterialIndex(TEXT("M_Fire_LensScene")) : INDEX_NONE;
			UMaterialInterface* Dark = Lens == INDEX_NONE ? nullptr
				: LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Props/FireEngine/Materials/M_Fire_LensScene.M_Fire_LensScene"), nullptr, LOAD_Quiet | LOAD_NoWarn);
			if (Dark != nullptr) { Tower->SetMaterial(Lens, Dark); } else { Kid->SetActorHiddenInGame(true); }
		}
		if (UStaticMeshComponent* Shape = Lamps[I]->FindComponentByClass<UStaticMeshComponent>()) { Shape->SetCustomPrimitiveDataFloat(1, 0.f); }
		Sound(TEXT("Notes/S_TD_Notes_Clunk"), Lamps[I]->GetActorLocation(), 1.f, FMath::FRandRange(0.94f, 1.04f));
		break;
	}
	case A28::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.8 done; the book was %s"), bTaken ? TEXT("taken") : TEXT("not found"));
		Fade(0.f, 1.f, 3.6f, true);
		if (PC != nullptr) { PC->SetIgnoreMoveInput(true); }
		Card(TEXT("END OF ACT TWO"));
		HomeIn = 7.f;
		break;
	}
}

// ------------------------------------------------------------------ TD_M28
void ATDMissionNotes::Command(const TArray<FString>& Args)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Args.Num() == 0 || Args[0] == TEXT("step"))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m28] place %d, step %s, he at %s, along %.1f, slings on %d, page %d, shots %d, hid %d"), Place, UTF8_TO_TCHAR(A28::StepName(Logic.GetStep())), *Him.ToCompactString(), Wall.GetAt(), Wall.GetOn(), Page, Shot, Hid);
		return;
	}
	if (Args[0] == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep To = A28::StepFromName(TCHAR_TO_UTF8(*Args[1]));
		const int32 Its = To >= EStep::Hide ? 3 : To >= EStep::Line ? 2 : 1;
		if (To == EStep::Done || Its != Place) { UE_LOG(LogTemp, Display, TEXT("[TD m28] no such step in place %d"), Place); return; }
		if (To == EStep::Wall) { bStaff = true; Goes(Who, FVector(-1.0, 0.9, 1.4), BoltAt(0)); }
		if (To == EStep::Crack || To == EStep::Pages)
		{
			bStaff = bOnWall = bAcross = true;
			Goes(Who, FVector(WallEnd + 0.9, 0.9, FootAt(WallEnd)), Crack28);
			SheIs(FVector(WallEnd + 0.6, 1.5, FootAt(WallEnd)), 0.0, false);
			SheAlong();
			if (To == EStep::Pages) { bYellow = bBook = true; Turn(0); if (DryBag != nullptr) { DryBag->SetActorLocation(Here(Shelf + FVector(-0.34, -0.02, 0.05))); } }
		}
		if (To >= EStep::Rim) { bUp = true; if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); } Goes(Who, OnDeck, OnDeck + FVector(-3.0, 0.0, 1.4)); SheIs(HerOnDeck, 180.0, false); }
		if (To == EStep::Closed) { bTalkOver = true; }
		for (const A28::Cue& C : Logic.GoTo(To)) { Act(C, Who); }
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD m28] goto %s"), *Args[1]);
		return;
	}
	if (Args[0] == TEXT("auto"))
	{
		bAuto = true;
		for (int32 I = 1; I < Args.Num(); ++I)
		{
			bQuits |= Args[I] == TEXT("quit");
			bAutoBoth |= Args[I] == TEXT("both");
			bAutoStays |= Args[I] == TEXT("stay");
			if (Args[I] == TEXT("hide") && Args.IsValidIndex(I + 1)) { AutoHides = FCString::Atoi(*Args[I + 1]); }
		}
		{
			const EStep At = Logic.GetStep();
			AutoStage = Place == 3 ? 70 : Place == 2 ? 40 : At == EStep::Pages ? 13 : At == EStep::Crack ? 8 : At == EStep::Wall ? 6 : 0;
		}
		AutoClock = AutoWait = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m28] auto from stage %d"), AutoStage);
	}
}

void ATDMissionNotes::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m28] shot %d: %s"), AutoShots, What);
	SnapIn = 0.6f;                                                 // once his head is still
}

void ATDMissionNotes::AutoLook(ATDCharacter* Who, const FVector& Where) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((Where - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionNotes::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	if (SnapIn > 0.f)
	{
		SnapIn -= DeltaSeconds;
		if (SnapIn <= 0.f) { FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true); }
		return;
	}
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (Who->Talk != nullptr && Who->Talk->IsTalking())
	{
		if (AutoWait <= 0.f) { Who->Talk->Pick(0); AutoWait = 1.2f; }
		return;
	}
	if (AutoWait > 0.f) { return; }
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m28] auto: NOT there after %.0f s, stage %d, step %s"), Longest, AutoStage, UTF8_TO_TCHAR(A28::StepName(LastStep))); }
		return true;
	};
	const auto Use = [Who](AActor* Target, const TCHAR* What)
	{
		const bool bShows = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bShows ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m28] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bShows ? TEXT("was up") : TEXT("was NOT up"), *Why);
	};
	const auto Reads = [this, Who](const TCHAR* What)
	{
		if (AutoPlace == 0) { AutoPlace = 1; AutoWait = 2.8f; AutoLook(Who, Here(Shelf)); return false; }
		AutoShot(What);
		return true;
	};
	const auto WalkTo = [this, Who, DeltaSeconds](const FVector& To, double Near, float Longest)
	{
		const FVector From = Who->GetActorLocation();
		const double Left = FVector::Dist2D(From, To);
		if (Left < Near) { return true; }
		if (!To.Equals(AutoGoal, 1.0)) { AutoGoal = To; AutoBest = Left + 10.0; AutoStill = 0.f; }
		AutoStill = Left < AutoBest - 4.0 ? 0.f : AutoStill + DeltaSeconds;
		AutoBest = FMath::Min(AutoBest, Left);
		if (AutoStill > 1.6f) { Who->Jump(); AutoStill = 0.f; }
		if (AutoClock > Longest)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD m28] feet: STUCK at %s, %.0f cm from %s"), *Local(From).ToCompactString(), Left, *Local(To).ToCompactString());
			AutoShot(TEXT("stuck"));
			Who->SetActorLocation(To + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 10.0), false, nullptr, ETeleportType::TeleportPhysics);
			return true;
		}
		AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 14.0));
		Who->AddMovementInput((To - From).GetSafeNormal2D(), 1.f);
		return false;
	};
	const auto Do = [&](ATDMissionSpot* S, bool bDone, const TCHAR* What, float Then, float Longest = 24.f)
	{
		if (bDone) { AutoNext(Then); return; }
		if (Who->Interaction->IsHoldingInteract()) { AutoWait = 0.15f; return; }
		if (AutoClock > Longest) { UE_LOG(LogTemp, Display, TEXT("[TD m28] auto: %s: NOT done after %.0f s"), What, AutoClock); AutoNext(0.1f); return; }
		if (S != nullptr)
		{
			const FVector At = S->GetActorLocation();
			if (FVector::Dist2D(At, Who->GetActorLocation()) > 130.0) { WalkTo(At, 95.0, Longest - 2.f); return; }
			AutoLook(Who, At);
			if (S->bEnabled) { Use(S, What); }
		}
		AutoWait = 0.7f;
	};
	const auto Tag = [this](int32 I) { return Numbers.IsValidIndex(I) && Numbers[I] != nullptr ? Numbers[I]->GetActorLocation() : GetActorLocation(); };
	const auto Hide = [this](int32 I) { return HideSpots.IsValidIndex(I) ? HideSpots[I].Get() : nullptr; };
	switch (AutoStage)
	{
	// ---- the pool
	case 0: AutoShot(TEXT("the morning after")); AutoNext(8.f); break;
	case 1: Do(StaffSpot, bStaff, TEXT("reads the staff"), 5.f); break;
	case 2: if (WalkTo(Here(FVector(-6.0, 1.1, 1.4)), 40.0, 25.f)) { AutoLook(Who, Tag(3)); AutoNext(1.f); } break;
	case 3: AutoShot(TEXT("where the river falls")); AutoNext(1.f); break;
	case 4: if (WalkTo(Here(FVector(-1.2, -0.5, 1.4)), 30.0, 20.f)) { AutoLook(Who, Here(FVector(6.0, 0.1, 2.6))); AutoNext(1.f); } break;
	case 5: AutoShot(TEXT("bolts, and no rope")); AutoNext(12.f); break;
	case 6: Do(SlingSpot, bOnWall, TEXT("both slings onto the first bolt"), 8.f); break;
	case 7:
	{
		if (bAcross) { AutoNext(1.f); break; }
		if (bFell || !bOnWall) { if (AutoClock > 12.f) { bAutoBoth = false; AutoStage = 5; AutoNext(1.f); } break; }
		if (AutoClock > 160.f) { UE_LOG(LogTemp, Display, TEXT("[TD m28] auto: NOT across after %.0f s, at %.1f m"), AutoClock, Wall.GetAt()); AutoNext(0.f); break; }
		if (AutoPlace == 0 && Wall.GetAt() > 5.6) { AutoPlace = 1; AutoLook(Who, Here(FVector(Wall.GetAt() + 1.6, -1.6, -6.0))); AutoWait = 0.4f; break; }
		if (AutoPlace == 1) { AutoPlace = 2; AutoShot(TEXT("nothing down there to look at")); break; }
		if (HangFor > 0.9f && AutoPlace == 2) { AutoPlace = 3; AutoShot(TEXT("that is what they are for")); }
		if (Wall.GetAt() < Wall.GetReach(true) - 0.01) { AutoLook(Who, Here(BoltAt(FMath::Max(Wall.GetNext(), 0)))); Who->AddMovementInput(Along(), 1.f); break; }
		const bool bBoth = bAutoBoth && BothSpot != nullptr && BothSpot->bEnabled;
		ATDMissionSpot* Hand = bBoth ? BothSpot.Get() : SlingSpot.Get();
		if (Hand != nullptr && Hand->bEnabled && !Who->Interaction->IsHoldingInteract()) { AutoLook(Who, Hand->GetActorLocation()); Use(Hand, bBoth ? TEXT("both slings") : TEXT("a sling")); AutoWait = 0.5f; }
		break;
	}
	case 8: AutoLook(Who, Tag(Numbers.Num() - 1)); if (Until(LastStep >= EStep::Crack && Dots->GetFound() >= Numbers.Num(), 12.f)) { AutoNext(1.f); } break;
	case 9: AutoShot(TEXT("sixty-one")); AutoNext(6.f); break;
	case 10: AutoLook(Who, Here(Crack28)); if (Until(bYellow, 8.f)) { AutoNext(0.4f); } break;
	case 11: AutoShot(TEXT("something yellow")); AutoNext(5.f); break;
	case 12: Do(CrackSpot, bBook, TEXT("reaches in"), 7.f); break;
	case 13: Do(PageSpot, Page >= 1, TEXT("opens it"), 0.6f); break;
	case 14: if (Reads(TEXT("L. Ward"))) { AutoNext(11.f); } break;
	case 15: Do(PageSpot, Page >= 2, TEXT("turns the page"), 0.6f); break;
	case 16: if (Reads(TEXT("a date and a number"))) { AutoNext(12.f); } break;
	case 17: Do(PageSpot, Page >= 3, TEXT("turns the page"), 0.6f); break;
	case 18: if (Reads(TEXT("Carrick knows"))) { AutoNext(32.f); } break;
	case 19:
		if (bAutoSnaps) { bAutoSnaps = false; AutoShot(TEXT("as the picture has it")); AutoWait = 1.6f; break; }
		if (Shot >= A28::PageCount || AutoPlace >= 9) { AutoNext(1.f); break; }
		if (Who->Interaction->IsHoldingInteract()) { AutoWait = 0.2f; break; }
		// the first one straight from above, as everybody does; the others from the side
		if (AutoPlace > 0) { Goes(Who, Shelf - FVector(0.55, 0.85, 1.05), Shelf); }
		if (ShotOf.Contains(Page)) { Use(PageSpot, TEXT("turns the page")); AutoWait = 1.6f; break; }
		AutoLook(Who, PictureSpot != nullptr ? PictureSpot->GetActorLocation() : Here(Shelf));
		Use(PictureSpot, TEXT("takes a picture"));
		++AutoPlace;
		bAutoSnaps = true;
		AutoWait = 2.0f;
		break;
	case 20: AutoShot(TEXT("the last picture")); AutoNext(1.f); break;
	case 21: if (Until(LeaveIn >= 0.f, 60.f)) { AutoNext(5.f); } break;
	case 22: AutoStage = 98; AutoNext(0.f); break;
	// ---- the line
	case 40: AutoShot(TEXT("the street again")); AutoNext(14.f); break;
	case 41: Do(BoxSpot, bHung, TEXT("the box onto the line"), 0.8f); break;
	case 42: AutoShot(TEXT("the box hangs on it")); AutoNext(4.f); break;
	case 43: Do(PullSpot, Pulls >= 3, TEXT("three pulls"), 1.f); break;
	case 44: if (Until(bFalls, 40.f)) { AutoNext(0.6f); } break;
	case 45: AutoLook(Who, Here(FVector(0.0, 0.0, 26.0))); AutoShot(TEXT("it comes down")); AutoNext(0.1f); break;
	case 46: if (bLanded) { AutoNext(bStruck ? 9.f : 1.f); } else if (!bAutoStays) { WalkTo(Here(FVector(Him.X, Him.Y, 0.0).GetSafeNormal2D() * 5.8), 40.0, 9.f); } break;      // straight away from it, not through under it
	case 47: if (Pulls == 0) { bAutoStays = false; AutoStage = 42; AutoNext(1.f); break; } AutoLook(Who, Here(FVector(0.0, 0.0, 0.4))); AutoShot(TEXT("ninety metres of it")); AutoNext(9.f); break;
	case 48: Do(EndSpot, bEnd, TEXT("the end of it"), 0.6f); break;
	case 49: AutoShot(TEXT("a knife")); AutoNext(1.f); break;
	case 50: if (Until(LeaveIn >= 0.f, 90.f)) { AutoNext(5.f); } break;
	case 51: AutoStage = 98; AutoNext(0.f); break;
	// ---- the edge
	case 70: AutoShot(TEXT("five metres under the edge")); AutoNext(13.f); break;
	case 71: if (AutoHides > 0) { Do(Hide(AutoHides - 1), Hid > 0, TEXT("hides the book"), 1.f); } else { AutoNext(0.f); } break;
	case 72: AutoShot(TEXT("nobody looks there")); AutoNext(6.f); break;
	case 73: Do(UpSpot, bUp, TEXT("over the edge"), 1.6f); break;
	case 74: AutoShot(TEXT("the man with the paper")); AutoNext(1.f); break;
	case 75: if (Until(bTalkOver, 150.f)) { AutoNext(1.f); } break;
	case 76: AutoShot(TEXT("go home, Eli")); AutoNext(6.f); break;
	case 77:
		// round the end of the table
		if (AutoPlace == 0) { if (WalkTo(Here(OnDeck + FVector(-2.0, -3.6, 0.0)), 60.0, 14.f)) { AutoPlace = 1; AutoClock = 0.f; } break; }
		if (AutoPlace == 1) { if (WalkTo(Here(OnDeck + FVector(-7.0, -3.6, 0.0)), 60.0, 14.f)) { AutoPlace = 2; AutoClock = 0.f; } break; }
		if (WalkTo(Here(Outside), 120.0, 60.f)) { AutoLook(Who, Here(FVector(8.0, 0.0, 6.0))); AutoNext(1.f); } break;
	case 78: AutoShot(TEXT("the lamps round the hole")); AutoNext(1.f); break;
	case 79: if (Until(LampsOut >= 5, 60.f)) { AutoShot(TEXT("one after another")); AutoNext(1.f); } break;
	case 80: if (Until(LastStep >= EStep::Done, 90.f)) { AutoNext(3.f); } break;
	case 81: AutoShot(TEXT("the end of the second act")); AutoStage = 98; AutoNext(1.f); break;
	// ----
	case 99: UE_LOG(LogTemp, Display, TEXT("[TD m28] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A28::StepName(LastStep)), AutoShots); AutoNext(4.f); break;
	case 100:
		if (bQuits) { if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ConsoleCommand(TEXT("quit")); } }
		bAuto = false;
		break;
	default: bAuto = false; break;
	}
}
