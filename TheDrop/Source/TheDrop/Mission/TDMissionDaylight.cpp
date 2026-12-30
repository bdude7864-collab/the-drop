// THE DROP - mission 4.6. See TDMissionDaylight.h.
#include "Mission/TDMissionDaylight.h"

#include "Animation/AnimSequence.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDColdComponent.h"
#include "Camera/CameraActor.h"
#include "Cast/TDHumanComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Light.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Mission/TDEvidence.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Mission/TDStory.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Rope/TDRopeVisual.h"
#include "TDCharacter.h"
#include "UI/TDGameInstance.h"

namespace
{
	namespace A46 = TD::Mission::Day46;
	namespace D46 = TD::Daylight;

	FAutoConsoleCommandWithWorldAndArgs CommandM46(TEXT("TD_M46"), TEXT("Mission 4.6: TD_M46 step | goto <step> | auto [full|partial|minimal] [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionDaylight> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m46] no mission 4.6 in this level"));
		}));

	constexpr float Dark46 = 4.6f;
	constexpr int32 Small46 = 26;                                    // lights on the last wall
	constexpr double WallWide46 = 60.0, WallHigh46 = 34.0;           // m
	constexpr double Glow46 = 2.6;                                   // cd, one of them
	constexpr float LampByDay46 = 0.008f;                            // of what the lantern is at night

	FString Keyed46(const FString& Text, bool bPad)
	{
		static const TCHAR* const Names[][3] = {{TEXT("{use}"), TEXT("[E]"), TEXT("(X)")}, {TEXT("{clip}"), TEXT("[R]"), TEXT("Hold (X)")}};
		FString Out = Text;
		for (const TCHAR* const* N : Names) { Out = Out.Replace(N[0], bPad ? N[2] : N[1]); }
		return Out;
	}

	void Writes46(UTexture2D* T, const TD::Record::Glass& From)
	{
		if (T == nullptr || T->GetResource() == nullptr) { return; }
		constexpr int32 W = TD::Record::Glass::Wide, H = TD::Record::Glass::High;
		uint8* Copy = new uint8[W * H];
		for (int32 Y = 0; Y < H; ++Y) { for (int32 X = 0; X < W; ++X) { Copy[Y * W + X] = From.Is(X, Y) ? 255 : 0; } }
		FUpdateTextureRegion2D* Region = new FUpdateTextureRegion2D(0, 0, 0, 0, W, H);
		T->UpdateTextureRegions(0, 1, Region, W, 1, Copy, [](uint8* Data, const FUpdateTextureRegion2D* R) { delete[] Data; delete R; });
	}
}

ATDMissionDaylight::ATDMissionDaylight()
{
	Number = TEXT("4.6");
	Short = TEXT("m46");
	Id = TEXT("M46");
	Sounds = TEXT("Day46");
}

void ATDMissionDaylight::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

void ATDMissionDaylight::BeginPlay()
{
	Super::BeginPlay();
	TArray<ATDMissionSpot*> All = {BoltSpot.Get(), LampSpot.Get()};
	for (const TObjectPtr<ATDMissionSpot>& S : ProofSpots) { All.Add(S.Get()); }
	OwnSpots(All);
	for (AActor* A : Proofs) { Shown(A, false); }
	for (AActor* A : NightSky) { Shown(A, false); }
	for (AActor* Hidden : {FirstBolt.Get(), Star.Get()}) { Shown(Hidden, false); }
	Line = TDRopeVisual::Make(this, TEXT("Line46"));
	Small = TDRopeVisual::Make(this, TEXT("Small46"));
	Small->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	Small->SetCastShadow(false);
	for (int32 I = 0; bEdge && I < 9; ++I)
	{
		UPointLightComponent* G = NewObject<UPointLightComponent>(this);
		G->SetupAttachment(GetRootComponent());
		G->SetMobility(EComponentMobility::Movable);
		G->SetIntensityUnits(ELightUnits::Candelas);
		G->SetIntensity(0.f);
		G->SetAttenuationRadius(900.f);
		G->SetSourceRadius(12.f);
		G->SetLightColor(FLinearColor(0.42f, 1.f, 0.74f));
		G->SetCastShadows(false);
		G->RegisterComponent();
		Glows.Add(G);
	}
	// a lantern is nothing beside the sun; it is all there is when the sun has gone
	if (ULightComponent* L = bEdge && AnchorLamp != nullptr ? AnchorLamp->FindComponentByClass<ULightComponent>() : nullptr) { LampAtNight = L->Intensity; L->SetIntensity(LampAtNight * LampByDay46); }
	if (SmallLight != nullptr) { Small->SetMaterial(0, SmallLight); }
	if (Proofs.IsValidIndex(3) && Proofs[3] != nullptr)
	{
		GlassMap = UTexture2D::CreateTransient(TD::Record::Glass::Wide, TD::Record::Glass::High, PF_G8);
		GlassMap->SRGB = false;
		GlassMap->Filter = TF_Nearest;
		GlassMap->AddressX = GlassMap->AddressY = TA_Clamp;
		GlassMap->NeverStream = true;
		GlassMap->UpdateResource();
		if (UStaticMeshComponent* Open = Proofs[3]->FindComponentByClass<UStaticMeshComponent>())
		{
			if (const int32 I = Open->GetMaterialIndex(TEXT("Glass")); I != INDEX_NONE)
			{
				Glass = UMaterialInstanceDynamic::Create(GlassLook != nullptr ? GlassLook.Get() : Open->GetMaterial(I), this);
				Open->SetMaterial(I, Glass);
				Glass->SetTextureParameterValue(TEXT("Dots"), GlassMap);
			}
		}
		Reader = MakeUnique<TD::Record::Reader>(TD::Record::Story());
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.6, %s: Lyle %s, Carrick %s, %d others, %d of 4 things, glass %s; Lena %s, bolt %s, lamp %s, last view %s, %d of the day"), bEdge ? TEXT("the edge") : TEXT("the cellar"), *GetNameSafe(Lyle), *GetNameSafe(Carrick), Others.Num(),
		Proofs.Num(), Glass != nullptr ? TEXT("there") : TEXT("missing"), *GetNameSafe(Lena), *GetNameSafe(FirstBolt), *GetNameSafe(AnchorLamp), *GetNameSafe(LastView), Day.Num());
}

// The page of 1894 from 2.4, the core that was worth ten minutes in 4.4, and whether his own camera has seen them with his own pipe in 4.3.
void ATDMissionDaylight::Recall()
{
	Pack = D46::Brought();
	const UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>();
	bool bAny = false;
	TD::Story::Table Table;
	for (const FName& Name : Game != nullptr ? Game->GetRemembered() : TArray<FName>())
	{
		FString Rest = Name.ToString();
		if (Rest.RemoveFromStart(TEXT("Evidence_"))) { Table.Bring(TD::Mission::Evidence::Set::Read(TCHAR_TO_UTF8(*Rest))); Pack.bPage = Table.Has(TD::Story::Thing::Report); Pack.bNames = Table.Has(TD::Story::Thing::Names); bAny = true; }
		else if (Rest == TEXT("Took_Core")) { Pack.bRing = bAny = true; }
		else if (Rest == TEXT("M43_Seen") || Rest == TEXT("M43_Shown")) { Pack.bPlate = bAny = true; }
		else if (Rest == TEXT("M43_Hid") || Rest.StartsWith(TEXT("Took_"))) { bAny = true; }
	}
	if (!bAny) { (void)D46::Read(Pack, "full"); }                                              // whoever begins here has done everything right
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.6: page %d, ring %d, plate %d, names %d: %s"), Pack.bPage, Pack.bRing, Pack.bPlate, Pack.bNames, UTF8_TO_TCHAR(D46::Name(Pack.Which())));
}

void ATDMissionDaylight::Bound(ATDCharacter* Who)
{
	Recall();
	Logic = A46::Mission(Pack);
	In = A46::Input();
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); Who->HeadLamp->SetDarkestExposure(bEdge ? 0.5f : -0.5f); }
	if (Who->Cold != nullptr) { Who->Cold->AirC = bEdge ? 11.f : 13.f; Who->Cold->WindKmh = bEdge ? 8.f : 0.f; }
	if (bEdge) { Dresses(); }
	for (const A46::Cue& C : Logic.GoTo(bEdge ? EStep::March : EStep::Comes)) { Act(C, Who); }
	LastStep = Logic.GetStep();
}

void ATDMissionDaylight::Dresses()
{
	const D46::Ending E = Pack.Which();
	for (AActor* A : OnlyCharged) { Shown(A, E == D46::Ending::Charged); }
	for (AActor* A : OnlySued) { Shown(A, E == D46::Ending::Sued); }
	for (AActor* A : OnlyDelayed) { Shown(A, E == D46::Ending::Delayed); }
	for (AActor* A : NotCharged) { Shown(A, E != D46::Ending::Charged); }
	for (AActor* A : NotDelayed) { Shown(A, E != D46::Ending::Delayed); }
}

void ATDMissionDaylight::Black(float Seconds, const FString& Text)
{
	Fade(1.f, 1.f, 0.1f, true);
	Card(Text);
	DarkFor = Seconds;
}

void ATDMissionDaylight::AllLook(const FVector& World, float Seconds)
{
	for (ATDPerson* P : Others) { if (P != nullptr) { P->TurnTo(World, Seconds); } }
}

// ------------------------------------------------------------------ what the mission says
void ATDMissionDaylight::Act(const A46::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A46::CueKind::Say: case A46::CueKind::There:
		Says(Who, Text, false);
		if (Text == TEXT("M46_Theo_Where")) { WantsDay = 531.f; }
		break;
	case A46::CueKind::Radio: Says(Who, Text, true); break;
	case A46::CueKind::Far: Says(Who, Text, false); Sound(TEXT("Up45/Far"), Here(FVector(1.0, 0.0, -20.0)), 0.4f); break;
	case A46::CueKind::Prompt: Prompts(Who, Keyed46(Text, false), Keyed46(Text, true)); break;
	case A46::CueKind::Card: Black(Dark46, Text); break;
	case A46::CueKind::Looks: if (Carrick != nullptr) { AllLook(Carrick->GetActorLocation(), 9.f); if (Lyle != nullptr) { Lyle->TurnTo(Carrick->GetActorLocation(), 9.f); } } break;
	case A46::CueKind::Shows:
	{
		const int32 I = Text == TEXT("page") ? 0 : Text == TEXT("ring") ? 1 : 2;
		if (ProofSpots.IsValidIndex(I) && ProofSpots[I] != nullptr) { Sound(TEXT("PenTaps"), ProofSpots[I]->GetActorLocation(), 0.8f); if (Lyle != nullptr) { Lyle->TurnTo(ProofSpots[I]->GetActorLocation(), 4.f); } }
		break;
	}
	case A46::CueKind::Rings: RingsFor = 0.f; Sound(TEXT("Chair"), Carrick != nullptr ? Carrick->GetActorLocation() : Here(StairsAt), 0.8f); break;
	case A46::CueKind::Next: Fade(0.f, 1.f, 2.2f, true); NextIn = 2.6f; break;
	case A46::CueKind::Bolt: bMayBolt = true; break;
	case A46::CueKind::Rope: bMayClip = true; break;
	case A46::CueKind::Goes:
		GoesFor = 0.f;
		if (Lena != nullptr && Lena->GetHuman() != nullptr && LoopGoes != nullptr) { Lena->GetHuman()->Play(LoopGoes, 1.f, 0.6f, 0.f); }
		Sound(TEXT("Up45/SheClips"), Here(RopeFrom + FVector(0.0, 0.0, 1.0)), 0.7f);
		break;
	case A46::CueKind::Dusk: Fade(0.f, 1.f, 3.0f, true); DuskIn = 4.2f; break;
	case A46::CueKind::Wall: WallFor = 0.f; Lights = MakeUnique<D46::Wall>(Small46, WallWide46, WallHigh46, 46u); break;
	case A46::CueKind::Done:
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(FName(*FString::Printf(TEXT("End_%s"), UTF8_TO_TCHAR(D46::Name(Pack.Which()))))); }
		Ends(Who, TEXT("THE DROP"), 9.f);
		break;
	}
}

void ATDMissionDaylight::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Who == nullptr || Spot == nullptr) { return; }
	const FVector Where = Spot->GetActorLocation();
	if (const int32 I = ProofSpots.IndexOfByKey(Spot); I != INDEX_NONE)
	{
		static const TCHAR* const Lies[] = {TEXT("PaperDown"), TEXT("StoneDown"), TEXT("PaperDown"), TEXT("BoxDown")};
		UsedUp(Spot);
		In.Put = I;
		if (Proofs.IsValidIndex(I)) { Shown(Proofs[I], true); if (Proofs[I] != nullptr) { Proofs[I]->SetActorEnableCollision(false); } }
		Sound(Lies[FMath::Min(I, 3)], Where, 0.8f);
		AllLook(Where, 7.f);
		if (Lyle != nullptr) { Lyle->TurnTo(Where, 12.f); }
	}
	else if (Spot == BoltSpot)
	{
		UsedUp(Spot);
		In.bBolt = true;
		Shown(FirstBolt, true);
		if (FirstBolt != nullptr) { FirstBolt->SetActorEnableCollision(false); }
		Sound(TEXT("Up45/BoltSet"), Where, 0.9f);
	}
	else if (Spot == LampSpot) { UsedUp(Spot); In.bLamp = true; Sound(TEXT("Hand"), Where, 0.6f); }
}

// ------------------------------------------------------------------ the cellar
void ATDMissionDaylight::TickCellar(float DeltaSeconds, ATDCharacter* Who)
{
	for (int32 I = 0; I < ProofSpots.Num(); ++I) { Open(ProofSpots[I], !IsSpoken(Who) && I < static_cast<int32>(D46::Proof::Count) && Logic.MayPut(static_cast<D46::Proof>(I))); }
	TickGlass(DeltaSeconds);
	if (Lyle != nullptr && LastStep >= EStep::Things && !IsSpoken(Who) && (PenIn -= DeltaSeconds) <= 0.f) { PenIn = FMath::FRandRange(2.4f, 5.f); Sound(TEXT("Writes"), Lyle->GetActorLocation() + FVector(0.0, 0.0, 20.0), 0.5f, FMath::FRandRange(0.94f, 1.06f)); }
	if (RingsFor >= 0.f)
	{
		const float Was = RingsFor;
		RingsFor += DeltaSeconds;
		// he turns round, and while everybody still looks at the place where he stood he has gone up
		if (Was <= 0.f && Carrick != nullptr) { Carrick->TurnTo(Here(StairsAt), 6.f); }
		if (Was < 2.1f && RingsFor >= 2.1f) { Fade(0.f, 1.f, 0.35f, true); }
		if (Was < 2.9f && RingsFor >= 2.9f) { Shown(Carrick, false); Sound(TEXT("StairsUp"), Here(StairsAt + FVector(0.0, 0.0, 1.2)), 0.9f); Fade(1.f, 0.f, 0.5f, false); if (Lyle != nullptr) { AllLook(Lyle->GetActorLocation(), 12.f); } }
	}
}

void ATDMissionDaylight::TickGlass(float DeltaSeconds)
{
	if (!Reader.IsValid() || GlassMap == nullptr || !Logic.IsDown(D46::Proof::Record) || (GlassIn -= DeltaSeconds) > 0.f) { return; }
	GlassIn = 0.08f;
	// Lena turns the wheel: along the stairs, and to where they stop
	const double Wants = LastStep < EStep::Stairs || (LastStep == EStep::Stairs && Logic.GetClock() < 9.0) ? 500.0 : static_cast<double>(WantsDay);
	const double Off = Wants - Reader->At();
	Reader->Turn(0.08, FMath::Clamp(Off / 6.0, -1.0, 1.0));
	Dots.Clear();
	Reader->Show(Dots);
	Writes46(GlassMap, Dots);
}

// ------------------------------------------------------------------ the edge
void ATDMissionDaylight::TickEdge(float DeltaSeconds, ATDCharacter* Who)
{
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	In.bAtEdge = Him.X > -2.6 && FMath::Abs(Him.Y) < 6.0;
	In.bNearLena = Lena != nullptr && FVector::Dist2D(Who->GetActorLocation(), Lena->GetActorLocation()) < 260.0;
	In.bClip = bRope;
	Open(BoltSpot, bMayBolt && LastStep == EStep::Bolt);
	Open(LampSpot, LastStep == EStep::Lamp && !IsSpoken(Who));
	const bool bDrills = BoltSpot != nullptr && Who->Interaction->IsHoldingInteract() && Who->Interaction->GetFocus() == BoltSpot;
	if (BoltSpot != nullptr) { Loop(TEXT("Shaft/Drill"), BoltSpot->GetActorLocation(), bDrills ? 0.8f : 0.f); }
	DrillFor = bDrills ? DrillFor + DeltaSeconds : 0.f;
	if (bDrills && Who->Hands != nullptr && FirstBolt != nullptr) { Who->Hands->Drills(FirstBolt->GetActorLocation(), FirstBolt->GetActorForwardVector(), FMath::Min(1.3f * DrillFor, 7.f)); }
	if (ATDRopeTestHarness* Rig = Harness()) { Rig->SetActorTickEnabled(bMayClip || bRope); }

	if (GoesFor >= 0.f && !bDark)
	{
		GoesFor += DeltaSeconds;
		const double Down = GoesFor < 14.f ? 0.55 * GoesFor : 7.7 + 0.55 * (GoesFor - 14.0) + 0.05 * FMath::Square(GoesFor - 14.0);
		const FVector At = RopeFrom + FVector(0.42, 0.0, -Down - 0.9);
		if (Lena != nullptr)
		{
			Lena->SetActorLocationAndRotation(Here(At) + FVector(0.0, 0.0, 90.0), FRotator(0.0, GetActorRotation().Yaw + 180.0, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
			Shown(Lena, Down < 30.0);
		}
		Shown(Star, Down >= 30.0);
		if (Star != nullptr && Down >= 30.0) { Star->SetActorLocation(Here(At + FVector(0.0, 0.0, 1.6))); Star->SetActorScale3D(FVector(0.05 + 0.0021 * Down)); }
		TArray<FTransform> Pieces;
		TDRopeVisual::AddRope({Here(FVector(-1.6, 0.0, 0.05)), Here(RopeFrom + FVector(-0.25, 0.0, 0.22)), Here(RopeFrom), Here(FVector(RopeFrom.X + 0.18, 0.0, -Down)), Here(FVector(RopeFrom.X + 0.18, 0.0, -Down - 26.0))}, 1.0, Pieces);
		TDRopeVisual::Show(Line, Pieces);
	}
	if (DuskIn >= 0.f && (DuskIn -= DeltaSeconds) < 0.f) { Nightfall(Who); }
	TickWall(DeltaSeconds, Who);
}

// The day is taken away, and somebody else's eyes are put where nobody stands.
void ATDMissionDaylight::Nightfall(ATDCharacter* Who)
{
	bDark = true;
	for (AActor* A : Day)
	{
		if (A == nullptr) { continue; }
		if (USkyLightComponent* Sky = A->FindComponentByClass<USkyLightComponent>()) { Sky->SetIntensity(0.035f); }
		else if (ULightComponent* Sun = A->FindComponentByClass<ULightComponent>()) { Sun->SetVisibility(false); }
		else if (UExponentialHeightFogComponent* Fog = A->FindComponentByClass<UExponentialHeightFogComponent>())
		{
			Fog->SetFogInscatteringColor(FLinearColor(0.0011f, 0.0014f, 0.0022f));
			Fog->SetDirectionalInscatteringColor(FLinearColor::Black);
			Fog->SetFogDensity(0.012f);
		}
		else { Shown(A, false); }
	}
	for (AActor* A : NightSky) { Shown(A, true); }
	for (AActor* A : NotDelayed) { Shown(A, false); }
	Shown(Lena, false);
	Shown(Star, false);
	TDRopeVisual::Show(Line, {});
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->GetCharacterMovement()->DisableMovement();
	Who->SetActorHiddenInGame(true);
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); Who->HeadLamp->SetDarkestExposure(-1.5f); }
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController()); PC != nullptr)
	{
		PC->SetIgnoreMoveInput(true);
		PC->SetIgnoreLookInput(true);
		if (LastView != nullptr) { PC->SetViewTarget(LastView); }
	}
	if (ULightComponent* L = AnchorLamp != nullptr ? AnchorLamp->FindComponentByClass<ULightComponent>() : nullptr) { L->SetIntensity(LampAtNight); }
	Fade(1.f, 0.f, 4.0f, false);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.6: night"));
}

void ATDMissionDaylight::TickWall(float DeltaSeconds, ATDCharacter* Who)
{
	(void)Who;
	if (WallFor < 0.f || !Lights.IsValid()) { return; }
	WallFor += DeltaSeconds;
	Lights->Tick(DeltaSeconds);
	TArray<FTransform> Pieces;
	for (const D46::Light& L : Lights->Lights())
	{
		if (L.Bright < 0.02) { continue; }
		const FVector At = FarWall.TransformPosition(FVector(30.0, 100.0 * L.Across, 100.0 * L.Up));
		// the first of them light the rock that they climb on
		if (Pieces.Num() < Glows.Num() && Glows[Pieces.Num()] != nullptr)
		{
			Glows[Pieces.Num()]->SetWorldLocation(At + FarWall.TransformVectorNoScale(FVector(55.0, 0.0, 0.0)));
			Glows[Pieces.Num()]->SetIntensity(static_cast<float>(Glow46 * L.Bright));
		}
		Pieces.Add(FTransform(FQuat::Identity, At, FVector(0.15 * L.Bright)));
	}
	TDRopeVisual::Show(Small, Pieces);
	In.WallFor = WallFor > Lights->Lasts() + 5.5 ? WallFor : 0.0;
}

// ------------------------------------------------------------------ what is heard
void ATDMissionDaylight::TickSounds(float DeltaSeconds, const ATDCharacter* Who)
{
	(void)DeltaSeconds;
	const FVector Ear = Who->GetPawnViewLocation();
	if (!bEdge) { Loop(TEXT("Cellar"), Ear, 0.45f); return; }
	const bool bAlone = Pack.Which() == D46::Ending::Delayed;
	Loop(TEXT("Spring"), Ear, bDark ? 0.f : bAlone ? 0.18f : 0.55f);
	Loop(TEXT("People"), Here(FVector(-7.0, 1.0, 1.4)), bDark || bAlone ? 0.f : 0.30f);
	Loop(TEXT("Hole"), bDark && LastView != nullptr ? LastView->GetActorLocation() : Here(FVector(8.0, 0.0, -14.0)), bDark ? 0.50f : 0.30f);
}

// ------------------------------------------------------------------ every frame
void ATDMissionDaylight::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	Bob += DeltaSeconds;
	if (DarkFor >= 0.f && (DarkFor -= DeltaSeconds) < 0.f) { DarkFor = -1.f; Card(FString()); Fade(1.f, 0.f, 2.6f, false); }
	if (bEdge) { TickEdge(DeltaSeconds, Who); } else { TickCellar(DeltaSeconds, Who); }
	TickSounds(DeltaSeconds, Who);
	In.bSpoken = IsSpoken(Who);
	In.bBusy = IsBusy(Who) || DarkFor >= 0.f || NextIn >= 0.f || DuskIn >= 0.f;
	for (const A46::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	In.Put = -1;
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.6 step: %s; %s"), UTF8_TO_TCHAR(A46::StepName(LastStep)), *Tells());
	}
	if (NextIn >= 0.f && (NextIn -= DeltaSeconds) < 0.f) { HomeIn = 0.1f; }
}

// ------------------------------------------------------------------ TD_M46
FString ATDMissionDaylight::Tells() const
{
	return FString::Printf(TEXT("step %s, ending %s (%d of 4), on the table %d%d%d%d, glass at day %.0f, bolt %d, clip %d, she %.0f s down, lights %d after %.0f s"), UTF8_TO_TCHAR(A46::StepName(Logic.GetStep())), UTF8_TO_TCHAR(D46::Name(Pack.Which())), Pack.Count(),
		Logic.IsDown(D46::Proof::Page), Logic.IsDown(D46::Proof::Ring), Logic.IsDown(D46::Proof::Plate), Logic.IsDown(D46::Proof::Record), Reader.IsValid() ? Reader->At() : 0.0, In.bBolt, In.bClip, GoesFor, Lights.IsValid() ? Lights->Lit() : 0, WallFor);
}

bool ATDMissionDaylight::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep Next = A46::StepFromName(TCHAR_TO_UTF8(*Name));
	if (Next == EStep::Done || A46::IsEdge(Next) != bEdge) { return false; }
	In = A46::Input();
	bMayBolt = bMayClip = false;
	for (int32 I = 0; I < Proofs.Num(); ++I) { Shown(Proofs[I], Next > EStep::Things && I < 4 && Pack.Has(static_cast<D46::Proof>(I))); }
	if (bEdge && Next > EStep::Edge) { Goes(Who, FVector(-1.5, 0.6, 0.1), FVector(6.0, 0.0, 0.8)); }
	for (const A46::Cue& C : Logic.GoTo(Next)) { Act(C, Who); }
	LastStep = Logic.GetStep();
	return true;
}

int32 ATDMissionDaylight::AutoFrom(const TArray<FString>& Words)
{
	FString All;
	for (const FString& W : Words) { All += W + TEXT(" "); }
	D46::Brought Other = Pack;
	if (D46::Read(Other, TCHAR_TO_UTF8(*All)) && BoundTo.IsValid())
	{
		// another ending than the one that the game remembers
		Pack = Other;
		const EStep At = Logic.GetStep();
		Logic = A46::Mission(Pack);
		if (bEdge) { Dresses(); }
		for (const A46::Cue& C : Logic.GoTo(At)) { Act(C, BoundTo.Get()); }
		LastStep = Logic.GetStep();
	}
	return bEdge ? 20 : 0;
}

void ATDMissionDaylight::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	(void)DeltaSeconds;
	if (AutoWait > 0.f) { return; }
	const auto LooksAt = [&](const FVector& M) { AutoLook(Who, Here(M)); };
	const auto At = [&](const ATDPerson* P, double Up) { if (P != nullptr) { AutoLook(Who, P->GetActorLocation() + FVector(0.0, 0.0, Up)); } };
	switch (AutoStage)
	{
	case 0: if (AutoUntil(DarkFor < 0.f, 20.f)) { At(Lyle, 50.0); AutoNext(3.0f); } break;
	case 1: AutoShot(TEXT("it is not a court")); AutoNext(3.0f); break;
	case 2: At(Carrick, 52.0); AutoNext(2.0f); break;
	case 3: AutoShot(TEXT("half an hour")); AutoNext(0.f); break;
	case 4: if (AutoUntil(LastStep >= EStep::Things, 60.f)) { AutoPlace = 0; AutoNext(0.5f); } break;
	case 5:
	{
		if (LastStep > EStep::Things || AutoUntil(false, 200.f)) { AutoStage = 8; AutoClock = 0.f; break; }
		const int32 Keep = AutoPlace;
		for (int32 I = 0; I < ProofSpots.Num(); ++I)
		{
			if (ProofSpots[I] == nullptr || !ProofSpots[I]->bEnabled) { continue; }
			AutoLook(Who, ProofSpots[I]->GetActorLocation());
			(void)AutoUse(Who, ProofSpots[I], TEXT("puts it down"));
			AutoPlace = Keep + 1;
			AutoStage = 6;
			break;
		}
		AutoWait = 1.2f;
		break;
	}
	case 6: { const int32 Keep = AutoPlace; AutoShot(TEXT("one thing at a time")); AutoStage = 5; AutoPlace = Keep; AutoWait = 1.5f; break; }
	case 8: if (AutoUntil(LastStep >= EStep::Stairs && Logic.GetClock() > 14.0, 90.f)) { if (Proofs.IsValidIndex(3) && Proofs[3] != nullptr) { AutoLook(Who, Proofs[3]->GetActorLocation()); } AutoNext(1.0f); } break;
	case 9: AutoShot(TEXT("where the stairs stop")); AutoNext(0.f); break;
	case 10: if (AutoUntil(LastStep >= EStep::Asks && Logic.GetClock() > 3.0, 90.f)) { At(Carrick, 55.0); AutoNext(2.4f); } break;
	case 11: AutoShot(TEXT("he would like to ring somebody")); AutoNext(0.f); break;
	case 12: if (AutoUntil(LastStep >= EStep::Finding, 60.f)) { At(Lyle, 52.0); AutoNext(4.0f); } break;
	case 13: AutoShot(TEXT("what he finds")); AutoNext(0.f); break;
	case 14: if (AutoUntil(NextIn >= 0.f || HomeIn > 0.f, 90.f)) { AutoStage = 99; } break;

	case 20: if (AutoUntil(DarkFor < 0.f, 20.f)) { LooksAt(FVector(8.0, 0.0, 1.0)); AutoNext(2.5f); } break;
	case 21: AutoShot(TEXT("daylight")); AutoNext(0.f); break;
	case 22: if (AutoWalk(Who, FVector(-2.0, 0.8, 0.0), 70.0, 40.f)) { At(Lena, 50.0); AutoNext(2.5f); } break;
	case 23: AutoShot(TEXT("everybody is there")); AutoNext(0.f); break;
	case 24:
		if (LastStep >= EStep::Clip) { AutoNext(0.5f); break; }
		if (!bMayBolt || BoltSpot == nullptr) { AutoClock = 0.f; AutoWait = 0.2f; break; }                 // first they have to have heard Hana out
		if (!In.bBolt && !AutoWalk(Who, FVector(-1.35, 0.30, 0.0), 30.0, 15.f)) { break; }               // past the tape
		AutoLook(Who, BoltSpot->GetActorLocation());
		AutoDo(Who, BoltSpot, In.bBolt, TEXT("the first bolt"), 1.0f);
		break;
	case 25: if (FirstBolt != nullptr && In.bBolt) { AutoLook(Who, FirstBolt->GetActorLocation()); } AutoNext(1.0f); break;
	case 26: AutoShot(TEXT("number one")); AutoNext(0.f); break;
	case 27:
		if (LastStep >= EStep::Lamp) { AutoNext(1.0f); break; }
		if (GoesFor > 4.f) { LooksAt(FVector(RopeFrom.X + 0.4, 0.0, -6.0)); if (AutoPlace == 0) { AutoPlace = 1; AutoShot(TEXT("she goes alone")); } }
		if (bMayClip && !In.bClip) { if (ATDRopeTestHarness* H = Harness()) { H->ScriptRope(TEXT("clip"), 0.f); } AutoWait = 1.0f; }
		if (AutoUntil(false, 90.f)) { AutoNext(0.f); }
		break;
	case 28: if (!AutoWalk(Who, FVector(-1.25, -0.45, 0.0), 30.0, 15.f)) { break; } if (LampSpot != nullptr) { AutoLook(Who, LampSpot->GetActorLocation()); } AutoNext(1.0f); break;
	case 29: AutoShot(TEXT("leave it")); AutoNext(0.4f); break;
	case 30: AutoDo(Who, LampSpot, In.bLamp || LastStep >= EStep::Night, TEXT("the lamp"), 0.5f); break;
	case 31: if (AutoUntil(bDark && WallFor > 3.f, 60.f)) { AutoNext(0.f); } break;
	case 32: AutoShot(TEXT("one light")); AutoNext(11.f); break;
	case 33: AutoShot(TEXT("and then it is no use counting")); AutoNext(0.f); break;
	case 34: if (AutoUntil(LastStep >= EStep::Done, 60.f)) { AutoNext(0.4f); } break;
	default: AutoEnds(Who, UTF8_TO_TCHAR(A46::StepName(LastStep))); break;
	}
}
