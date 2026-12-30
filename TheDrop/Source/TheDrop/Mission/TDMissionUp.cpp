// THE DROP - mission 4.5. See TDMissionUp.h.
#include "Mission/TDMissionUp.h"

#include "Animation/AnimSequence.h"
#include "Body/TDColdComponent.h"
#include "Body/TDHandsComponent.h"
#include "Cast/TDHumanComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Light.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Mission/TDCallOutComponent.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Rope/TDRiggingComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Rope/TDRopeVisual.h"
#include "TDCharacter.h"
#include "UI/TDGameInstance.h"
#include "World/TDWadeZone.h"

namespace
{
	namespace A45 = TD::Mission::Up45;
	namespace W45 = TD::WayUp;

	FAutoConsoleCommandWithWorldAndArgs CommandM45(TEXT("TD_M45"), TEXT("Mission 4.5: TD_M45 step | goto <step> | auto [drill|sling|risk] [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionUp> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m45] no mission 4.5 in this level"));
		}));

	constexpr float Dark45 = 4.6f;                                   // s that a card stands on black
	constexpr double Stroke45 = 1.55;                                // s, one of her strokes up the rope
	constexpr double Fall45 = 126.0;                                 // m that the rope hangs free over the white floor
	constexpr float HoistTakes45 = 17.f, HookTakes45 = 8.f;
	// a gulp: it is heard, it hits, it runs off
	constexpr float Heard45 = 1.7f, Hits45 = 4.1f, Gone45 = 5.0f;

	FString Keyed45(const FString& Text, bool bPad)
	{
		static const TCHAR* const Names[][3] = {{TEXT("{use}"), TEXT("[E]"), TEXT("(X)")}, {TEXT("{clip}"), TEXT("[R]"), TEXT("Hold (X)")}, {TEXT("{rig}"), TEXT("[B]"), TEXT("RB")}, {TEXT("{climb}"), TEXT("[F]"), TEXT("RT")}, {TEXT("{crouch}"), TEXT("[Ctrl]"), TEXT("R3")}, {TEXT("{call}"), TEXT("[H]"), TEXT("D-pad left")}};
		FString Out = Text;
		for (const TCHAR* const* N : Names) { Out = Out.Replace(N[0], bPad ? N[2] : N[1]); }
		return Out;
	}
}

ATDMissionUp::ATDMissionUp()
{
	Number = TEXT("4.5");
	Short = TEXT("m45");
	Id = TEXT("M45");
	Sounds = TEXT("Up45");
}

void ATDMissionUp::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

void ATDMissionUp::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UTDCallOutComponent* Call = BoundCall.Get()) { Call->OnCalled.RemoveAll(this); }
	Super::EndPlay(Reason);
}

void ATDMissionUp::BeginPlay()
{
	Super::BeginPlay();
	OwnSpots({BoltSpot.Get(), HookHers.Get(), HookHis.Get()});
	for (AActor* Hidden : {Star.Get(), Water.Get(), YardWater.Get(), NewBolt.Get(), Sling.Get(), Hook.Get()}) { Shown(Hidden, false); }
	for (const TArray<TObjectPtr<AActor>>* Some : {&Falls, &Spray, &Held}) { for (AActor* A : *Some) { Shown(A, false); } }
	for (AActor* A : Falls)
	{
		TArray<AActor*> With;
		if (A != nullptr) { A->GetAttachedActors(With, true, true); With.Add(A); }
		for (const AActor* W : With)
		{
			UStaticMeshComponent* M = W->FindComponentByClass<UStaticMeshComponent>();
			const UMaterialInterface* Look = M != nullptr ? M->GetMaterial(0) : nullptr;
			float Has = 0.f;
			if (Look != nullptr && Look->GetScalarParameterValue(FHashedMaterialParameterInfo(FName(TEXT("Amount"))), Has)) { FallLooks.Add(M->CreateDynamicMaterialInstance(0)); }
		}
	}
	if (Gulp != nullptr) { GulpAt = Local(Gulp->GetActorLocation()); GulpLies = Gulp->GetActorQuat(); Shown(Gulp, false); }
	for (AActor* A : Afloat) { FloatsAt.Add(A != nullptr ? Local(A->GetActorLocation()) : FVector::ZeroVector); FloatsLie.Add(A != nullptr ? A->GetActorQuat() : FQuat::Identity); }
	if (Water != nullptr) { FloatsOver = Local(Water->GetActorLocation()).Z; }
	if (Bolt != nullptr) { BoltWas = Bolt->GetActorRotation(); }
	Line = TDRopeVisual::Make(this, TEXT("Line45"));
	SlingLine = TDRopeVisual::Make(this, TEXT("Slings45"));
	TagLine = TDRopeVisual::Make(this, TEXT("Taglines45"));
	if (UMaterialInterface* Web = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Props/River27/Materials/MI_River27G_Rope.MI_River27G_Rope"), nullptr, LOAD_NoWarn | LOAD_Quiet)) { SlingLine->SetMaterial(0, Web); }
	if (RopeLook != nullptr) { Line->SetMaterial(0, RopeLook); }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.5, place %d: Lena %s, water %s, %d falls, bolts %s %s, spot %s, hook %s, Ruiz %s, Hana %s, %d afloat"), Which, *GetNameSafe(Lena), *GetNameSafe(Water), Falls.Num(), *GetNameSafe(SillBolt), *GetNameSafe(Bolt), *GetNameSafe(BoltSpot),
		*GetNameSafe(Hook), *GetNameSafe(Ruiz), *GetNameSafe(Hana), Afloat.Num());
}

void ATDMissionUp::Packs()
{
	W45::Bag Pack;
	bool bAny = false;
	if (const UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
	{
		for (const FName& What : Game->GetRemembered())
		{
			FString Name = What.ToString();
			if (Name.RemoveFromStart(TEXT("Took_"))) { bAny |= W45::Takes(Pack, TCHAR_TO_UTF8(*Name)); }
		}
		if (Which > 0) { Mending = Game->Remembers(TEXT("M45_New")) ? 0 : Game->Remembers(TEXT("M45_Sling")) ? 1 : 2; }
	}
	if (!bAny) { Pack.bCore = Pack.bDrill = Pack.bFood = Pack.bBatteries = true; }              // whoever begins here has packed sensibly
	Logic = A45::Mission(Pack);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.5: in the bag%s: %s%s%s%s%s%s%s%s%s"), bAny ? TEXT("") : TEXT(" (nobody has packed)"), Pack.bCore ? TEXT("core ") : TEXT(""), Pack.bDrill ? TEXT("drill ") : TEXT(""), Pack.bSleeping ? TEXT("sleeping bag ") : TEXT(""),
		Pack.bFood ? TEXT("food ") : TEXT(""), Pack.bStove ? TEXT("stove ") : TEXT(""), Pack.bAid ? TEXT("first aid ") : TEXT(""), Pack.bBatteries ? TEXT("batteries ") : TEXT(""), Pack.bRope ? TEXT("rope ") : TEXT(""), Pack.bSlate ? TEXT("slate") : TEXT(""));
}

void ATDMissionUp::Bound(ATDCharacter* Who)
{
	Packs();
	In = A45::Input();
	Legs = W45::Wader();
	if (UTDCallOutComponent* Call = BoundCall.Get()) { Call->OnCalled.RemoveAll(this); }
	BoundCall = Who->CallOut.Get();
	if (Who->CallOut != nullptr) { Who->CallOut->OnCalled.AddUObject(this, &ATDMissionUp::HandleCalled); }
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); Who->HeadLamp->SetDarkestExposure(Which == 2 ? 0.5f : -1.2f); }
	if (Who->Cold != nullptr) { Who->Cold->AirC = Which == 2 ? 4.f : 9.f; Who->Cold->WindKmh = Which == 2 ? 14.f : 0.f; }
	if (Which == 0)
	{
		LeavesPrints(Who, FloorAt);
		// where everybody has walked, all these weeks, between the camp and the foot of the rope
		Walked(FVector(1.2, 1.4, FloorAt), FVector(9.0, 4.6, FloorAt));
		Walked(FVector(1.6, 0.6, FloorAt), FVector(13.0, -5.5, FloorAt));
		Walked(FVector(5.5, 3.6, FloorAt), FVector(0.4, 1.7, FloorAt));
		if (Who->Rope != nullptr) { Who->Rope->AddEdgeProtector(Here(FVector(0.0, 1.1, 0.0)), 90.f); }
	}
	const EStep First = Which == 0 ? EStep::Wait : Which == 1 ? EStep::Chapel : EStep::End;
	Begins(Who, First);
	for (const A45::Cue& C : Logic.GoTo(First)) { Act(C, Who); }
	LastStep = Logic.GetStep();
}

// ------------------------------------------------------------------ who is where
FVector ATDMissionUp::EyeOf(const AActor* InBolt) const { return Local(InBolt->GetActorLocation() + InBolt->GetActorForwardVector() * 14.0); }

void ATDMissionUp::Poses(UAnimSequence* Loop, float Rate, double Phase)
{
	if (Lena == nullptr || Loop == nullptr || Posed.Get() == Loop || Lena->GetHuman() == nullptr) { return; }
	Posed = Loop;
	Lena->GetHuman()->Play(Loop, Rate, 0.5f, Phase < 0.0 ? FMath::FRand() : static_cast<float>(FMath::Frac(Phase)));
	Lena->GetHuman()->Wears(Loop == LoopClimbs ? KitClimbs.Get() : KitStands.Get());
}

void ATDMissionUp::SheIs(const FVector& Feet, double Yaw)
{
	if (Lena != nullptr) { Lena->SetActorLocationAndRotation(Here(Feet) + FVector(0.0, 0.0, 90.0), FRotator(0.0, GetActorRotation().Yaw + Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics); }
}

double ATDMissionUp::HerHeight(double S) const
{
	// as fast as anybody climbs while he can see it, and faster than that once she is only a light
	const double Late = FMath::Max(0.0, S - 22.0);
	// she sits, and then she stands up in the loop: forty centimetres at a time
	const double Strokes = FMath::Max(0.0, S) / Stroke45, Pushes = FMath::SmoothStep(0.52, 0.84, FMath::Frac(Strokes));
	return FMath::Min(Fall45, 0.40 * (FMath::FloorToDouble(Strokes) + Pushes) + 0.050 * Late * Late);
}

void ATDMissionUp::DrawsRope(const TArray<FVector>& Metres)
{
	TArray<FTransform> Pieces;
	if (Metres.Num() > 1)
	{
		TArray<FVector> World;
		World.Reserve(Metres.Num());
		for (const FVector& M : Metres) { World.Add(Here(M)); }
		TDRopeVisual::AddRope(World, 1.0, Pieces);
	}
	TDRopeVisual::Show(Line, Pieces);
}

// What the two of them hang in as long as they hang there: from the ring at the hips to the bolt.
void ATDMissionUp::Slings()
{
	TArray<FTransform> Pieces;
	if (!bOut && HoistFor < 0.f && LastBolt != nullptr)
	{
		TDRopeVisual::AddRope({Here(Him + FVector(-0.10, 0.02, 0.98)), Here(EyeOf(LastBolt) + FVector(0.0, 0.0, -0.03))}, 1.0, Pieces);
		if (HerBolt != nullptr && Lena != nullptr)
		{
			TDRopeVisual::AddRope({Lena->GetActorTransform().TransformPosition(FVector(3.0, 0.0, 108.5 - 90.0)), Here(EyeOf(HerBolt) + FVector(0.0, 0.0, -0.03))}, 1.0, Pieces);
		}
	}
	TDRopeVisual::Show(SlingLine, Pieces);
}

// From the hands of the crew to the hook; while it is under the edge, over the edge. What they have let through lies at their feet.
void ATDMissionUp::Taglines(float DeltaSeconds, const ATDCharacter* Who, const FVector& HookAt, bool bHook)
{
	if (bOut && !bLetGo)
	{
		// they put it down once the two are out, but not while he is looking
		OutFor += DeltaSeconds;
		bool bSeen = false;
		for (const TObjectPtr<ATDPerson>& P : Crew) { bSeen = bSeen || (P != nullptr && FVector::DotProduct((P->GetActorLocation() - Who->GetPawnViewLocation()).GetSafeNormal(), Who->GetControlRotation().Vector()) > 0.45); }
		if ((OutFor > 3.f && !bSeen) || OutFor > 40.f)
		{
			bLetGo = true;
			for (const TObjectPtr<ATDPerson>& P : Crew) { if (P != nullptr && P->GetHuman() != nullptr && CrewStands != nullptr) { P->GetHuman()->Play(CrewStands, 1.f, 0.6f, FMath::FRand()); } }
		}
	}
	TArray<FTransform> Pieces;
	if (bHook && !bLetGo)
	{
		for (const TObjectPtr<ATDPerson>& P : Crew)
		{
			if (P == nullptr || P->IsHidden()) { continue; }
			const auto Of = [&P](double X, double Y, double Z) { return P->GetActorTransform().TransformPosition(FVector(X, Y, Z - 90.0)); };
			TArray<FVector> Way = {Of(-34.0, 30.0, 1.0), Of(-6.0, 44.0, 1.0), Of(20.0, 26.0, 1.0), Of(25.0, 6.0, 40.0), Of(32.0, 0.0, 119.0), Of(62.0, 0.0, 121.0)};
			const FVector From = Way.Last(), To = Here(HookAt + FVector(0.0, 0.0, 0.04));
			if (HookAt.Z < 0.4)
			{
				Way.Add(Here(FVector(0.04, FMath::Lerp(Local(From).Y, HookAt.Y, 0.72), 0.07)));
				Way.Add(To);
			}
			else { for (int32 I = 1; I <= 8; ++I) { const double T = I / 8.0; Way.Add(FMath::Lerp(From, To, T) - FVector(0.0, 0.0, 4.0 * 14.0 * T * (1.0 - T))); } }
			TDRopeVisual::AddRope(Way, 1.1, Pieces);
		}
	}
	TDRopeVisual::Show(TagLine, Pieces);
}

void ATDMissionUp::LiftsHim(ATDCharacter* Who, const FVector& Feet) const
{
	Who->SetActorLocation(Here(Feet) + FVector(0.0, 0.0, Who->GetSimpleCollisionHalfHeight()), false, nullptr, ETeleportType::None);
}

void ATDMissionUp::Rumble(float Strength, float Seconds) const
{
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC != nullptr && IsUsingPad()) { PC->PlayDynamicForceFeedback(Strength, Seconds, true, true, true, true); }
}

void ATDMissionUp::Black(float Seconds, const FString& Text)
{
	Fade(1.f, 1.f, 0.1f, true);
	Card(Text);
	DarkFor = Seconds;
	bBlackNow = true;
}

// Eighteen metres under the sill, on two pitches: one from the sill to the pillar, and his own from the bolt there.
void ATDMissionUp::HangsUnderBolt(ATDCharacter* Who)
{
	UTDRopeComponent* Rope = Who->Rope;
	if (Rope == nullptr || Bolt == nullptr || SillBolt == nullptr) { return; }
	Rope->SetHandsBusy(false);
	Rope->SetHeld(false);
	if (Rope->IsClippedIn()) { Rope->ClipOut(); }
	const FVector Top = EyeOf(SillBolt), Eye = EyeOf(Bolt);
	Goes(Who, FVector(Eye.X + 0.32, Eye.Y, Eye.Z - 2.10), FVector(Eye.X - 0.5, Eye.Y, Eye.Z));
	Rope->ClipIn(Here(Top), static_cast<float>(FVector::Dist(Here(Top), Who->GetActorLocation())) + 5.f);
	Rope->AddRebelay(Here(Eye));
	Rope->SlackenFromHere(2.f);
	Rope->SetOnAscenders(true);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.5: he hangs %.1f m under the sill, %d pitches over him"), -Him.Z, Rope->GetPitchesAbove());
}

// At the last bolt that still holds, on a short sling: both hands free, and nothing over him.
void ATDMissionUp::HangsAtLast(ATDCharacter* Who)
{
	if (LastBolt == nullptr) { return; }
	const FVector Eye = EyeOf(LastBolt);
	HangsAt = Eye + FVector(0.34, 0.0, -1.85);
	SheHangs = HerBolt != nullptr ? EyeOf(HerBolt) + FVector(0.31, 0.0, -1.98) : Eye + FVector(0.30, 0.95, -2.05);
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->GetCharacterMovement()->DisableMovement();
	LiftsHim(Who, HangsAt);
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(FRotator(38.0, GetActorRotation().Yaw + 170.0, 0.0)); }
	Shown(Lena, true);
	Poses(LoopHangs, 0.35f);
	SheIs(SheHangs, 180.0);
}

void ATDMissionUp::Begins(ATDCharacter* Who, EStep At)
{
	bMayClimb = bSheUp = bHers = bHis = bOut = false;
	In = A45::Input();
	if (UCharacterMovementComponent* Move = Who->GetCharacterMovement(); Move->MovementMode == MOVE_None) { Move->SetMovementMode(MOVE_Walking); }
	const FVector Foot = Bolt != nullptr ? FVector(EyeOf(Bolt).X, EyeOf(Bolt).Y, FloorAt) : FVector(0.0, 1.1, FloorAt);
	if (Which == 0)
	{
		if (Who->Rope != nullptr && Who->Rope->IsClippedIn()) { Who->Rope->SetHandsBusy(false); Who->Rope->ClipOut(); }
		ClimbsFor = At == EStep::Wait ? -1.f : At == EStep::Falls ? 34.f : 400.f;
		FallsFor = At <= EStep::Falls ? -1.f : 80.f;
		if (At < EStep::Bolt) { Goes(Who, Foot + FVector(2.7, 1.3, 0.0), Foot + FVector(0.0, 0.0, 1.5)); }
		else if (At == EStep::Bolt) { HangsUnderBolt(Who); }
		else { Goes(Who, FVector(-1.0, 0.4, 0.0), FVector(-2.6, -0.8, 1.4)); }
		if (At == EStep::Wait) { Poses(LoopClimbs, 0.0001f, 0.0); SheIs(Foot + FVector(0.28, 0.0, 0.25), 180.0); }
		if (At > EStep::Free) { bSheUp = true; }
		for (AActor* A : Falls) { Shown(A, FallsFor >= 0.f); }
	}
	else if (Which == 1)
	{
		StreetFor = 0.f;
		RisesFor = At > EStep::Chapel ? 20.f : -1.f;
		for (AActor* A : Falls) { Shown(A, true); }
		Shown(Water, true);
		const double Yard = YardAt;
		if (At == EStep::Chapel) { Goes(Who, FVector(MouthAt + 0.35, -39.7, Yard), FVector(MouthAt - 1.7, -38.0, Yard + 1.0)); Poses(LoopSits); SheIs(FVector(MouthAt - 1.75, -37.95, Yard), 40.0); }
		else if (At == EStep::Yard) { Goes(Who, FVector(MouthAt, -31.0, Yard), FVector(MouthAt, -15.0, Yard + 2.0)); }
		else if (At == EStep::Steps) { Goes(Who, FVector(MouthAt, -15.9, Yard), FVector(MouthAt, -8.0, 1.2)); }
		else { Goes(Who, FVector(MouthAt, -0.8, 0.0), FVector(MouthAt - 8.0, -0.6, 1.3)); }
		if (At > EStep::Chapel) { Poses(LoopStands); SheIs(Him + FVector(0.0, -1.5, 0.0), 90.0); if (Lena != nullptr) { Lena->Follow(TFunction<double(const FVector&)>()); } }
	}
	else
	{
		HookFor = HoistFor = -1.f;
		Shown(Hook, false);
		Shown(Ruiz, At >= EStep::Hook);
		if (At <= EStep::Over) { HangsAtLast(Who); }
		else { bOut = true; Shown(Hook, true); Goes(Who, StandsAt, SheStandsAt + FVector(0.0, 0.0, 1.4)); Poses(LoopStands); SheIs(SheStandsAt, 180.0); }
		OutFor = 0.f;
		bLetGo = false;
		if (Who->CallOut != nullptr) { Who->CallOut->SetCallEnabled(At <= EStep::Call); }
		// it is day up here: a lamp half a metre from the wall only takes the colour out of it
		if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); }
	}
}

// ------------------------------------------------------------------ what the mission says
void ATDMissionUp::Act(const A45::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	const FVector Ear = Who->GetPawnViewLocation();
	switch (Cue.Kind)
	{
	case A45::CueKind::Say: case A45::CueKind::There: Says(Who, Text, false); break;
	case A45::CueKind::Radio: Says(Who, Text, true); break;
	case A45::CueKind::Far: Says(Who, Text, false); Sound(TEXT("Far"), Which == 0 ? Here(FVector(1.0, 0.5, 0.0)) : Here(FVector(0.0, 0.0, 1.0)), 0.5f); break;
	case A45::CueKind::Prompt: Prompts(Who, Keyed45(Text, false), Keyed45(Text, true)); break;
	case A45::CueKind::Card: Black(Dark45, Text); break;
	case A45::CueKind::Goes: ClimbsFor = 0.f; Posed = nullptr; Poses(LoopClimbs, 1.f, 0.0); Sound(TEXT("SheClips"), Lena != nullptr ? Lena->GetActorLocation() : Ear, 0.8f); break;
	case A45::CueKind::Nods: break;
	case A45::CueKind::Still: Sound(TEXT("Still"), Ear + FVector(0.0, 0.0, 200.0), 0.5f); break;
	case A45::CueKind::Water:
		FallsFor = 0.f;
		for (AActor* A : Falls) { Shown(A, true); if (A != nullptr) { A->SetActorEnableCollision(false); } }
		Sound(TEXT("Train"), Here(FVector(3.0, -4.0, -6.0)), 1.f);
		break;
	case A45::CueKind::Climb: bMayClimb = true; UpFrom = Him.Z; if (Who->Rope != nullptr) { Who->Rope->SetHandsBusy(false); } break;
	case A45::CueKind::Cut: Black(Dark45, Text); CutTo = 1; break;
	case A45::CueKind::Turns: TurnsFor = 0.f; break;
	case A45::CueKind::Comes:
		if (Bolt != nullptr)
		{
			GoneFor = 0.f;
			GoneAt = Bolt->GetActorLocation();
			GoneBy = Bolt->GetActorForwardVector() * 90.0 + FVector(0.0, 0.0, 40.0);
			Shakes = 1.f;
			Sound(TEXT("BoltComes"), GoneAt, 1.f);
			Rumble(0.8f, 0.25f);
		}
		break;
	case A45::CueKind::Next: Fade(0.f, 1.f, 1.4f, true); NextIn = 1.8f; break;
	case A45::CueKind::Chord: Sound(TEXT("Chord"), Here(HarmoniumAt), 1.f); break;
	case A45::CueKind::Rises:
		RisesFor = 0.f;
		Sound(TEXT("Wells"), Here(FVector(MouthAt, -38.5, YardAt)), 0.9f);
		Poses(LoopStands);
		SheIs(FVector(MouthAt - 0.6, -36.6, YardAt), 60.0);
		if (Lena != nullptr) { Lena->Follow(TFunction<double(const FVector&)>()); }
		break;
	case A45::CueKind::Dim: if (Who->HeadLamp != nullptr) { Who->HeadLamp->RunDownTo(0.055f); } bLit = false; break;
	case A45::CueKind::Bright: if (Who->HeadLamp != nullptr) { (void)Who->HeadLamp->StartSwap(false); } bLit = true; break;
	case A45::CueKind::Stone:
		StoneFor = 0.f;
		Shakes = 0.4f;
		Sound(TEXT("Stone"), Lena != nullptr ? Lena->GetActorLocation() : Ear, 1.f);
		break;
	case A45::CueKind::Echo: EchoIn = static_cast<float>(2.0 * WallAt.Size() / 336.0); EchoOf = Cue.Count; break;
	case A45::CueKind::Answer:
		Shown(Ruiz, true);
		if (Ruiz != nullptr) { Ruiz->SetLamp(true); }
		if (Who->CallOut != nullptr) { Who->CallOut->SetCallEnabled(false); }
		break;
	case A45::CueKind::Hook: HookFor = 0.f; Shown(Hook, true); if (Hook != nullptr) { Hook->SetActorEnableCollision(false); } Sound(TEXT("Winch_Starts"), Here(CableFrom), 0.8f); break;
	case A45::CueKind::Hoist: HoistFor = 0.f; Sound(TEXT("Winch_Starts"), Here(CableFrom), 1.f); break;
	case A45::CueKind::Lamp: LampFor = 0.f; break;
	case A45::CueKind::Holds:
		HeldNow = Text == TEXT("Core") ? 0 : Text == TEXT("Slate") ? 1 : 2;
		Poses(LoopHolds != nullptr ? LoopHolds.Get() : LoopStands.Get());
		break;
	case A45::CueKind::Done: Ends(Who, TEXT("THE WAY BACK UP\nSIX HUNDRED AND FIFTY METRES")); break;
	}
}

void ATDMissionUp::HandleSpot(ATDMissionSpot* Spot)
{
	const ATDCharacter* Who = BoundTo.Get();
	if (Who == nullptr || Spot == nullptr) { return; }
	UsedUp(Spot);
	if (Spot == BoltSpot)
	{
		Mending = Logic.GetWay().Has().bDrill ? 0 : 1;
		In.Mend = Mending;
		Shown(Mending == 0 ? NewBolt.Get() : Sling.Get(), true);
		Sound(Mending == 0 ? TEXT("BoltSet") : TEXT("SlingSet"), Spot->GetActorLocation(), 0.9f);
	}
	else if (Spot == HookHers) { bHers = true; Sound(TEXT("Karabiner"), Spot->GetActorLocation(), 1.f); }
	else if (Spot == HookHis) { bHis = true; Sound(TEXT("Karabiner"), Spot->GetActorLocation(), 1.f, 0.94f); }
}

void ATDMissionUp::HandleCalled(FVector /*At*/) { if (LastStep == EStep::Call) { ++In.Calls; } }

void ATDMissionUp::ReadHold(ATDCharacter* Who, bool bWanted)
{
	if (!bWanted) { Who->Interaction->ClearFallbackInteract(); bDown = false; return; }
	if (bAuto) { bDown = bAutoHolds; return; }
	if (!Who->Interaction->IsHoldingInteract())
	{
		TWeakObjectPtr<ATDMissionUp> Self(this);
		Who->Interaction->SetFallbackInteract([Self]() { if (!Self.IsValid()) { return false; } Self->bDown = true; return true; }, [Self]() { if (Self.IsValid()) { Self->bDown = false; } });
	}
}

// ------------------------------------------------------------------ the white floor
void ATDMissionUp::TickFloor(float DeltaSeconds, ATDCharacter* Who)
{
	UTDRopeComponent* Rope = Who->Rope;
	const bool bRope = Rope != nullptr && Rope->IsClippedIn();
	In.bHangs = bRope;
	if (bRope && LastStep < EStep::Bolt) { Rope->SetHandsBusy(!bMayClimb); }                    // two cannot climb on it
	if (bRope && !bWasClipped && LastStep < EStep::Bolt && !bMayClimb) { Prompts(Who, TEXT("You hang. Don't climb: she's still on it"), FString()); }
	bWasClipped = bRope;
	if (!bRope) { UpFrom = Him.Z; }
	In.bAtKnot = bRope && Bolt != nullptr && Rope->GetPitchesAbove() > 0 && Him.Z > EyeOf(Bolt).Z - 1.7;
	In.bAtLip = bRope && Rope->GetPitchesAbove() == 0 && Him.Z > -2.4;
	In.Up = bMayClimb && bRope ? FMath::Max(0.0, Him.Z - UpFrom) : 0.0;
	In.bOverSill = LastStep >= EStep::Bolt && Him.Z > -0.35 && Him.X < 0.6;                    // his feet, and there is nowhere else for them so high

	const FVector Foot = Bolt != nullptr ? FVector(EyeOf(Bolt).X, EyeOf(Bolt).Y, FloorAt) : FVector(0.0, 1.1, FloorAt);
	double Nod = 0.0;
	if (ClimbsFor >= 0.f && !bSheUp)
	{
		ClimbsFor += DeltaSeconds;
		const double H = HerHeight(ClimbsFor);
		bSheUp = H >= Fall45 - 1.0;
		Nod = 1.0 - 0.55 * FMath::Min(1.0, H / 60.0);
		// the rope runs a hand's breadth before her, and she turns about it
		const double Turns = 14.0 * FMath::Sin(0.21 * ClimbsFor), T = FMath::DegreesToRadians(Turns);
		SheIs(Foot + FVector(0.28 * FMath::Cos(T), 0.28 * FMath::Sin(T), H + 0.25), 180.0 + Turns);
		const bool bFar = H > 24.0;
		Shown(Lena, !bFar);
		Shown(Star, bFar && !bSheUp);
		if (Star != nullptr && bFar)
		{
			Star->SetActorLocation(Here(Foot + FVector(0.25, 0.0, H + 1.7)));
			Star->SetActorScale3D(FVector(0.05 + 0.0019 * H));
		}
		if ((StepIn -= DeltaSeconds) <= 0.f && H < 40.0) { StepIn = 1.55f; Sound(TEXT("SheClimbs"), Here(Foot + FVector(0.2, 0.0, H + 1.0)), static_cast<float>(0.7 * FMath::Exp(-H / 14.0))); }
	}
	if (bSheUp && LastStep < EStep::Sill) { Shown(Lena, false); Shown(Star, false); }
	if (bSheUp && LastStep >= EStep::Bolt && Him.Z > -10.0) { Shown(Lena, true); Poses(LoopStands); SheIs(FVector(-1.9, -0.70, 0.0), 20.0); }

	// the rope: it hangs there, and it nods as long as somebody is on it
	TArray<FVector> Points;
	if (!bRope && LastStep < EStep::Bolt)
	{
		const double T = GetWorld()->GetTimeSeconds();
		for (int32 I = 0; I <= 5; ++I) { const double A = UE_TWO_PI * I / 6.0; Points.Add(Foot + FVector(0.34 * FMath::Cos(A) - 0.1, 0.26 * FMath::Sin(A) + 0.12, 0.012 + 0.006 * I)); }
		for (int32 I = 0; I <= 44; ++I)
		{
			const double A = I / 44.0, Up = 0.06 + (Fall45 - 0.06) * A * A;
			const double Wave = Nod * 0.045 * FMath::Sin(0.55 * Up - 4.05 * T) * FMath::Min(1.0, 0.35 + Up * 0.4), Slow = 0.012 * FMath::Sin(0.7 * T + 0.2 * Up);
			Points.Add(Foot + FVector(Wave + Slow, 0.55 * Wave - Slow, Up + Nod * 0.02 * FMath::Sin(4.05 * T)));
		}
	}
	if (Points.Num() > 0 || bWasRope) { DrawsRope(Points); }
	bWasRope = Points.Num() > 0;

	if (FallsFor >= 0.f)
	{
		FallsFor += DeltaSeconds;
		// the first of it needs six seconds until it is down here
		const double Fell = FMath::Min(170.0, FallsFor < 2.9 ? 4.9 * FallsFor * FallsFor : 41.2 + 28.4 * (FallsFor - 2.9));
		for (const TWeakObjectPtr<UMaterialInstanceDynamic>& Look : FallLooks)
		{
			if (!Look.IsValid()) { continue; }
			Look->SetScalarParameterValue(TEXT("Amount"), FMath::Clamp(FallsFor / 45.f, 0.16f, 1.f));
			Look->SetScalarParameterValue(TEXT("Front"), static_cast<float>(Here(FVector(0.0, 0.0, -Fell)).Z));
		}
		for (AActor* A : Spray) { if (A != nullptr && A->IsHidden() && FallsFor > 6.f) { Shown(A, true); A->SetActorEnableCollision(false); } }
		const double Deep = Logic.Floor();
		if (Water != nullptr)
		{
			if (Water->IsHidden() && Deep > 0.004) { Shown(Water, true); }
			const FVector W = Local(Water->GetActorLocation());
			Water->SetActorLocation(Here(FVector(W.X, W.Y, FloorAt + Deep)));
		}
		if (Wade != nullptr) { Wade->SurfaceZ = static_cast<float>(Here(FVector(0.0, 0.0, FloorAt + Deep)).Z) - (Deep > 0.03 ? 0.f : 1.0e5f); }
	}
	else if (Wade != nullptr) { Wade->SurfaceZ = static_cast<float>(Here(FVector(0.0, 0.0, FloorAt)).Z) - 1.0e5f; }
	TickBolt(DeltaSeconds, Who);
}

void ATDMissionUp::TickBolt(float DeltaSeconds, ATDCharacter* Who)
{
	if (Bolt == nullptr) { return; }
	if (TurnsFor >= 0.f && GoneFor < 0.f)
	{
		TurnsFor += DeltaSeconds;
		// one turn of his fingers and back; and then with every pull on the rope a little of it by itself
		const double A = TurnsFor < 2.8f ? 62.0 * FMath::Sin(UE_PI * TurnsFor / 2.8) : In.Mend < 0 ? 5.0 * FMath::Sin(2.1 * TurnsFor) : 0.0;
		Bolt->SetActorRotation(BoltWas.Quaternion() * FRotator(0.0, 0.0, A).Quaternion());
		if ((GritIn -= DeltaSeconds) <= 0.f && In.Mend < 0) { GritIn = TurnsFor < 2.8f ? 0.7f : 2.9f; Sound(*FString::Printf(TEXT("Grit_%d"), FMath::RandRange(1, 3)), Bolt->GetActorLocation(), TurnsFor < 2.8f ? 0.9f : 0.35f); }
	}
	Open(BoltSpot, LastStep == EStep::Bolt && TurnsFor > 1.6f && In.Mend < 0 && Him.Z < -13.0);
	const bool bWorks = BoltSpot != nullptr && Who->Interaction->IsHoldingInteract() && Who->Interaction->GetFocus() == BoltSpot;
	Loop(TEXT("Shaft/Drill"), Bolt->GetActorLocation(), bWorks && Logic.GetWay().Has().bDrill ? 0.85f : 0.f);
	Loop(TEXT("Webbing"), Bolt->GetActorLocation(), bWorks && !Logic.GetWay().Has().bDrill ? 0.7f : 0.f);
	const bool bDrills = bWorks && Logic.GetWay().Has().bDrill && NewBolt != nullptr;
	DrillFor = bDrills ? DrillFor + DeltaSeconds : 0.f;
	if (bDrills && Who->Hands != nullptr) { Who->Hands->Drills(NewBolt->GetActorLocation(), NewBolt->GetActorForwardVector(), FMath::Min(1.3f * DrillFor, 7.f)); }
	if (GoneFor >= 0.f && GoneFor < 9.f)
	{
		const float Was = GoneFor;
		GoneFor += DeltaSeconds;
		GoneBy.Z -= 981.0 * DeltaSeconds;
		GoneAt += GoneBy * DeltaSeconds;
		Bolt->SetActorLocationAndRotation(GoneAt, FRotator(410.0 * GoneFor, 170.0 * GoneFor, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
		if (GoneFor > 6.f) { Shown(Bolt, false); }
		if (Was < 5.4f && GoneFor >= 5.4f) { Sound(TEXT("BoltLands"), Here(FVector(3.0, 1.0, -40.0)), 0.55f); }
	}
}

// ------------------------------------------------------------------ the street
void ATDMissionUp::TickStreet(float DeltaSeconds, ATDCharacter* Who)
{
	In.bSwept = false;
	const FVector P = Him;
	const bool bYard = P.Y < -15.3, bSteps = !bYard && P.Y < -8.3, bRow = P.Y > -1.45, bPassage = !bYard && !bSteps && !bRow;
	if (RisesFor >= 0.f) { RisesFor += DeltaSeconds; }
	StreetFor += LastStep >= EStep::Yard ? DeltaSeconds : 0.f;
	const double Row = W45::Street(StreetFor), Yard = RisesFor < 0.f ? -0.30 : FMath::Min(0.46, 0.03 + 0.011 * RisesFor);
	const auto Lies = [this](AActor* W, ATDWadeZone* Z, double Up, bool bThere)
	{
		if (W != nullptr) { const FVector L = Local(W->GetActorLocation()); W->SetActorLocation(Here(FVector(L.X, L.Y, Up))); if (W->IsHidden() == bThere) { Shown(W, bThere); } }
		if (Z != nullptr) { Z->SurfaceZ = static_cast<float>(Here(FVector(0.0, 0.0, Up)).Z) - (bThere ? 0.f : 1.0e5f); }
	};
	Lies(Water, Wade, Row, true);
	Lies(YardWater, YardWade, YardAt + Yard, RisesFor >= 0.f);

	// it comes in gulps: something up there holds it back, and then lets it go
	const float Was = SurgeIn;
	SurgeIn = SurgeIn > 9.5f ? 0.f : SurgeIn + DeltaSeconds;
	const auto SurgeAt = [](float T) { return T < Heard45 ? 0.f : T < Hits45 ? FMath::SmoothStep(0.f, 0.5f, T - Heard45) : 1.f - FMath::SmoothStep(Hits45, Gone45, T); };
	Surge = SurgeAt(SurgeIn);
	if (Gulp != nullptr)
	{
		// it is at the top of the flight before it is at the foot
		const double Above = SurgeAt(SurgeIn + 0.32f), Below = SurgeAt(SurgeIn - 0.32f);
		const bool bComes = LastStep >= EStep::Yard && FMath::Max(Above, Below) > 0.02;
		if (Gulp->IsHidden() == bComes) { Shown(Gulp, bComes); }
		if (bComes)
		{
			const double Churns = 0.035 * FMath::Sin(7.3 * Bob) + 0.02 * FMath::Sin(11.9 * Bob + 1.0);
			Gulp->SetActorLocationAndRotation(Here(GulpAt + FVector(0.0, 0.0, -0.55 + 1.5 * 0.5 * (Above + Below) + Churns)),
				FQuat(GetActorTransform().TransformVectorNoScale(FVector::XAxisVector), FMath::Atan2(1.5 * (Above - Below), 9.0) + 0.012 * FMath::Sin(5.1 * Bob)) * GulpLies);
		}
	}
	const FVector From = Here(bRow ? FVector(FMath::Max(-2.0, P.X - 9.0), -0.2, 0.6) : FVector(MouthAt, -4.0, 0.8));
	if (Was > SurgeIn && LastStep >= EStep::Yard) { Sound(TEXT("Surge_Comes"), From, 1.f); }
	if (Was < Heard45 && SurgeIn >= Heard45 && (bSteps || bRow)) { Sound(TEXT("Surge_Hits"), Who->GetPawnViewLocation() - FVector(0.0, 0.0, 90.0), bSteps ? 1.f : 0.6f); Rumble(0.5f, 0.5f); }
	for (AActor* A : Falls)
	{
		// the more of it there is, the higher it stands on the steps
		if (A != nullptr) { const FVector S = A->GetActorScale3D(); A->SetActorScale3D(FVector(S.X, S.Y, 0.35 + 0.65 * Surge)); }
	}
	for (const TWeakObjectPtr<UMaterialInstanceDynamic>& Look : FallLooks) { if (Look.IsValid()) { Look->SetScalarParameterValue(TEXT("Amount"), 0.26f + 0.44f * Surge); } }

	const bool bHolds = bDown && !bYard;
	const double Deep = bYard ? FMath::Max(0.0, YardAt + Yard - P.Z) : bRow ? FMath::Max(0.0, Row + 0.10 * Surge - P.Z) : bPassage ? 0.28 + 0.46 * Surge : 0.18 + 0.98 * Surge;
	const bool bRoad = bRow && P.Y > 0.22;
	const double Flow = bYard ? 0.0 : bRow ? W45::Current(!bRoad, Surge) : bPassage ? 0.5 + 0.7 * Surge : 1.0 + 1.6 * Surge;
	In.bOut = bRoad;
	In.Deep = Deep;
	if (SweptFor < 0.f && DarkFor < 0.f && LastStep >= EStep::Yard)
	{
		const double Push = Legs.Tick(DeltaSeconds, Deep, Flow, bHolds);
		if (Push > 0.01) { Who->AddActorWorldOffset(GetActorTransform().TransformVectorNoScale(bRow ? FVector(1.0, 0.0, 0.0) : FVector(0.0, -1.0, 0.0)) * (100.0 * Push * DeltaSeconds), true); }
		Who->SetWading(static_cast<float>(100.0 * Deep), static_cast<float>(bHolds ? 0.06 : W45::Pace(Deep)));
		if (Legs.IsOff())
		{
			In.bSwept = true;
			SweptFor = 0.f;
			GoneAt = bRow ? FVector(FMath::Min(MouthAt - 1.0, P.X + 6.5), -0.75, 0.0) : FVector(MouthAt, -16.3, YardAt);
			Fade(0.f, 1.f, 0.30f, true);
			Sound(TEXT("Swept"), Who->GetPawnViewLocation(), 1.f);
			Rumble(1.f, 0.6f);
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.5: it takes him, %.2f m deep, at %s"), Deep, *P.ToCompactString());
		}
	}
	else if (SweptFor >= 0.f)
	{
		const float Before = SweptFor;
		SweptFor += DeltaSeconds;
		if (Before < 1.2f && SweptFor >= 1.2f) { Goes(Who, GoneAt, bRow ? GoneAt + FVector(-6.0, 0.0, 1.2) : FVector(MouthAt, -8.0, 1.0)); Legs.Back(); SurgeIn = Gone45; Fade(1.f, 0.f, 1.1f, false); }
		if (SweptFor > 1.6f) { SweptFor = -1.f; }
	}
	ReadHold(Who, LastStep >= EStep::Yard && (!bYard || P.Y > -16.4) && LastStep < EStep::End);

	In.bAtYard = P.Y > -32.6;
	In.bAtSteps = P.Y > -16.0;
	In.bAtBeam = bSteps && P.Y > -14.0 && P.Y < -12.3 && !Who->bIsCrouched;
	In.bAtTop = P.Y > -8.1;
	In.Along = bRow ? FMath::Clamp((MouthAt - P.X) / (MouthAt - 1.2), 0.0, 1.0) : 0.0;
	In.bAtRope = bRow && P.X < 1.9;

	// what the street has been keeping comes down it
	for (int32 I = 0; I < Afloat.Num(); ++I)
	{
		if (Afloat[I] == nullptr || !FloatsAt.IsValidIndex(I)) { continue; }
		FVector& At = FloatsAt[I];
		At.X += DeltaSeconds * (0.55 + 0.45 * Surge + 0.08 * (I % 3));
		if (At.X > MouthAt - 0.2) { At.X = -5.0 - 3.0 * (I % 2); }
		const double Bobs = 0.03 * FMath::Sin(1.7 * Bob + 2.3 * I);
		Afloat[I]->SetActorLocationAndRotation(Here(FVector(At.X, At.Y + 0.12 * FMath::Sin(0.5 * Bob + I), Row + At.Z - FloatsOver + Bobs)),
			FRotator(5.0 * FMath::Sin(1.3 * Bob + I), 25.0 * FMath::Sin(0.23 * Bob + 1.7 * I), 6.0 * FMath::Sin(1.1 * Bob + 2.0 * I)).Quaternion() * FloatsLie[I]);
	}
	if ((KnockIn -= DeltaSeconds) <= 0.f && bRow) { KnockIn = FMath::FRandRange(5.f, 11.f); Sound(*FString::Printf(TEXT("Knock_%d"), FMath::RandRange(1, 2)), Here(FVector(P.X + FMath::FRandRange(-7.0f, 4.0f), -1.6, 0.8)), 0.7f, FMath::FRandRange(0.9f, 1.08f)); }
	// whoever has no light walks behind hers
	if (!bLit && Lena != nullptr && Lena->IsFollowing() && !Logic.GetWay().Has().bBatteries) { Lena->GoTo(Here(FVector(1.3, -0.9, 0.0))); }
}

// ------------------------------------------------------------------ the edge
void ATDMissionUp::TickEdge(float DeltaSeconds, ATDCharacter* Who)
{
	const APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (EchoIn >= 0.f && (EchoIn -= DeltaSeconds) < 0.f) { Sound(TEXT("Echo"), Here(WallAt * 0.5), 0.75f, 0.98f); }
	if (AnchorLamp != nullptr) { AnchorLamp->GetLightComponent()->SetVisibility(true); }
	if (LastBolt == nullptr) { return; }
	const FVector Eye = EyeOf(LastBolt);

	// the hook comes down on its cable, and turns
	const FVector End = Eye + FVector(0.62, 0.42, -0.62);
	FVector HookAt = CableFrom;
	if (HookFor >= 0.f)
	{
		HookFor += DeltaSeconds;
		const double A = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(HookFor / HookTakes45, 0.f, 1.f)), Swings = 0.05 + 0.20 * (1.0 - A);
		HookAt = FVector(FMath::Lerp(CableFrom.X, End.X, A) + Swings * FMath::Sin(1.05 * HookFor), FMath::Lerp(CableFrom.Y, End.Y, A) + Swings * FMath::Cos(0.9 * HookFor) - Swings, FMath::Lerp(CableFrom.Z - 0.5, End.Z, A));
	}
	Open(HookHers, LastStep == EStep::Hook && HookFor > HookTakes45 && !bHers);
	Open(HookHis, LastStep == EStep::Hook && bHers && !bHis);
	In.bHookHers = bHers;
	In.bHookHis = bHis;

	if (HoistFor >= 0.f && !bOut)
	{
		const float Was = HoistFor;
		HoistFor += DeltaSeconds;
		const double A = FMath::Clamp(HoistFor / HoistTakes45, 0.f, 1.f), Up = FMath::SmoothStep(0.0, 1.0, FMath::Min(1.0, A / 0.78)), Over = FMath::SmoothStep(0.0, 1.0, FMath::Max(0.0, (A - 0.78) / 0.22));
		const FVector High(CableFrom.X - 0.10, CableFrom.Y - 0.35, 0.42);
		FVector Feet = FMath::Lerp(HangsAt, High, Up);
		Feet = FMath::Lerp(Feet, StandsAt, Over);
		Feet.Z = FMath::Lerp(HangsAt.Z, High.Z, Up) * (1.0 - Over) + 0.10 * FMath::Sin(UE_PI * Over);
		const FVector Sway(0.03 * FMath::Sin(1.3 * HoistFor), 0.05 * FMath::Sin(0.9 * HoistFor), 0.0);
		LiftsHim(Who, Feet + Sway * (1.0 - Over));
		FVector Hers = FMath::Lerp(SheHangs, High + FVector(0.10, 0.80, -0.15), Up);
		Hers = FMath::Lerp(Hers, SheStandsAt, Over);
		SheIs(Hers + Sway * (1.0 - Over), 180.0);
		HookAt = FMath::Lerp(HookAt, FVector(CableFrom.X, CableFrom.Y, FMath::Min(CableFrom.Z - 0.3, Feet.Z + 2.1)), Up);
		In.Hoisted = A;
		if (Was < 0.9f * HoistTakes45 && HoistFor >= 0.9f * HoistTakes45) { Sound(TEXT("Hands"), Who->GetPawnViewLocation(), 0.9f); }
		if (A >= 1.0)
		{
			bOut = true;
			Who->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
			Goes(Who, StandsAt, FVector(StandsAt.X - 4.0, StandsAt.Y + 0.8, 1.5));
			Poses(LoopStands);
			SheIs(SheStandsAt, 180.0);
		}
	}
	Slings();
	if (bOut) { HookAt = CableFrom + FVector(0.03 * FMath::Sin(0.9 * Bob), 0.03 * FMath::Cos(0.7 * Bob), -0.85); }      // up and out of the way, until somebody stows it
	const bool bCable = HookFor >= 0.f || bOut;
	Taglines(DeltaSeconds, Who, HookAt, bCable);
	if (bCable && Hook != nullptr) { Hook->SetActorLocationAndRotation(Here(HookAt), FRotator(0.0, GetActorRotation().Yaw + 24.0 * FMath::Sin(0.6 * Bob), 0.0), false, nullptr, ETeleportType::TeleportPhysics); }
	if (bCable) { DrawsRope({CableFrom, HookAt + FVector(0.0, 0.0, 0.12)}); }
	else if (bWasRope) { DrawsRope({}); }
	bWasRope = bCable;
	Loop(TEXT("Winch"), Here(CableFrom), (HookFor >= 0.f && HookFor < HookTakes45) || (HoistFor >= 0.f && !bOut) ? 0.7f : 0.f);

	if (!bOut && PC != nullptr)
	{
		// he hangs: his feet stay where the sling lets them, and he can look
		if (HoistFor < 0.f) { LiftsHim(Who, HangsAt + FVector(0.0, 0.03 * FMath::Sin(0.5 * Bob), 0.0)); SheIs(SheHangs + FVector(0.0, (HerBolt != nullptr ? 0.012 : 0.03) * FMath::Sin(0.45 * Bob + 1.0), 0.0), HerBolt != nullptr ? 180.0 + 1.5 * FMath::Sin(0.3 * Bob) : 172.0 + 6.0 * FMath::Sin(0.3 * Bob)); }
	}
	const FVector Looks = PC != nullptr ? PC->GetControlRotation().Vector() : FVector::ForwardVector;
	In.bLooksBack = LastStep == EStep::Light && FVector::DotProduct(Looks.GetSafeNormal2D(), GetActorForwardVector()) > 0.62;
	if (HeldNow >= 0 && Held.IsValidIndex(HeldNow) && Held[HeldNow] != nullptr && Lena != nullptr && Lena->GetHuman() != nullptr)
	{
		// between her hands, and whoever stands before her gets it held under her nose
		if (const AStaticMeshActor* Thing = Cast<AStaticMeshActor>(Held[HeldNow]); Thing != nullptr) { (void)Lena->GetHuman()->Hang(TEXT("Held45"), Thing->GetStaticMeshComponent()->GetStaticMesh(), TEXT("hand_r"), FTransform(FRotator(0.0, 0.0, 90.0), FVector(-9.0, 3.0, 0.0))); }
		HeldNow = -1;
	}
}

// ------------------------------------------------------------------ his hands, and what is heard
void ATDMissionUp::TickHands(ATDCharacter* Who)
{
	if (Who->Hands == nullptr) { return; }
	UTDHandsComponent::FTask Two[2];
	if (Which == 0 && Bolt != nullptr && TurnsFor > 0.f && TurnsFor < 2.8f && DarkFor < 0.f) { Two[1].bOn = true; Two[1].At = Bolt->GetActorLocation() + Bolt->GetActorForwardVector() * 9.0; Two[1].Loose = 0.35f; }
	if (Which == 1 && bDown && SweptFor < 0.f)
	{
		const bool bRow = Him.Y > -1.45;
		const double Tread = bRow ? 0.0 : FMath::Clamp(YardAt * (-8.4 - (Him.Y + 0.40)) / 7.0, static_cast<double>(YardAt), 0.0);
		Two[0].bOn = Two[1].bOn = true;
		Two[0].At = Here(bRow ? FVector(Him.X - 0.45, -1.32, 1.05) : FVector(MouthAt - 0.52, Him.Y + 0.55, Tread + 0.92));
		Two[1].At = Here(bRow ? FVector(Him.X - 0.15, -1.32, 1.02) : FVector(MouthAt - 0.52, Him.Y + 0.25, Tread + 0.72));
		Two[0].Along = Two[1].Along = GetActorTransform().TransformVectorNoScale(bRow ? FVector(1.0, 0.0, 0.0) : FVector(0.0, 1.0, 0.55).GetSafeNormal());
	}
	if (Which == 2 && HoistFor >= 0.f && !bOut && Hook != nullptr) { Two[0].bOn = true; Two[0].At = Hook->GetActorLocation() + FVector(0.0, 0.0, 34.0); }
	Who->Hands->Tasks[0] = Two[0];
	Who->Hands->Tasks[1] = Two[1];
}

void ATDMissionUp::TickSounds(float DeltaSeconds, const ATDCharacter* Who)
{
	const FVector Ear = Who->GetPawnViewLocation();
	const bool bSpeaks = IsSpoken(Who);
	const float Under = bSpeaks ? 0.62f : 1.f;
	if (Which == 0)
	{
		const float Much = FallsFor < 0.f ? 0.f : FMath::Clamp(FallsFor / 34.f, 0.10f, 1.f);
		const double Down = Him.Z - FloorAt;
		Loop(TEXT("Cathedral/Void"), Ear, 0.42f);
		Loop(TEXT("Fall_Top"), Here(FVector(1.2, -2.6, FMath::Max(-3.0, Him.Z - 20.0))), Him.Z > -40.0 ? 0.85f * Much * Under : 0.f);
		Loop(TEXT("Fall_Foot"), Here(FVector(3.2, -3.4, FloorAt + 0.5)), FallsFor > 5.8f && Down < 45.0 ? static_cast<float>(Much * Under * FMath::Max(0.12, 1.0 - Down / 45.0)) : 0.f);
		Loop(TEXT("Lap"), Ear - FVector(0.0, 0.0, 140.0), Logic.Floor() > 0.02 && Down < 8.0 ? 0.55f : 0.f);
	}
	else if (Which == 1)
	{
		const bool bIn = Him.Y < -8.3;
		const double Away = bIn ? FMath::Max(0.0, -8.4 - Him.Y) : 0.0;
		Loop(TEXT("Steps_Roar"), Here(FVector(MouthAt, FMath::Clamp(Him.Y, -15.4, -8.4), YardAt * 0.5)), static_cast<float>((0.30 + 0.60 * Surge) * Under * FMath::Exp(-FMath::Max(0.0, Away - 7.0) / 9.0)));
		Loop(TEXT("Street_Roar"), Here(FVector(FMath::Clamp(Him.X - 3.0, 0.0, 26.0), 0.8, 0.4)), static_cast<float>((bIn ? 0.12 : 0.62) * (0.8 + 0.4 * Surge) * Under));
		Loop(TEXT("Lap"), Ear - FVector(0.0, 0.0, 130.0), bIn && RisesFor > 0.f ? 0.45f : 0.f);
		Loop(TEXT("Stove"), Here(FVector(25.3, -41.85, YardAt + 0.3)), RisesFor < 14.f ? 0.4f : 0.f);
	}
	else
	{
		Loop(TEXT("Dawn"), Ear, bOut ? 0.55f : 0.34f);
		Loop(TEXT("Hole_Rain"), Here(FVector(12.0, 0.0, -30.0)), bOut ? 0.12f : 0.5f * Under);
		Loop(TEXT("Engine"), Here(FVector(-9.0, 4.0, 1.0)), bOut || LastStep >= EStep::Hook ? 0.5f * Under : 0.05f);
		Loop(TEXT("Crowd"), Here(FVector(-16.0, -5.0, 1.5)), bOut ? 0.35f * Under : 0.f);
	}
	(void)DeltaSeconds;
}

// ------------------------------------------------------------------ every frame
void ATDMissionUp::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	Bob += DeltaSeconds;
	Shakes = FMath::FInterpTo(Shakes, 0.f, DeltaSeconds, 2.4f);
	if (DarkFor >= 0.f)
	{
		const float Was = DarkFor;
		DarkFor -= DeltaSeconds;
		if (Was >= 1.6f && DarkFor < 1.6f && CutTo == 1) { CutTo = 0; HangsUnderBolt(Who); }
		if (DarkFor < 0.f) { DarkFor = -1.f; bBlackNow = false; Card(FString()); Fade(1.f, 0.f, 2.2f, false); }
	}
	if (Shakes > 0.02f)
	{
		if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(Mine->GetControlRotation() + FRotator(FMath::PerlinNoise1D(Bob * 17.f), FMath::PerlinNoise1D(Bob * 15.f + 9.f), 0.f) * (1.1f * Shakes)); }
	}
	if (Which == 0) { TickFloor(DeltaSeconds, Who); }
	else if (Which == 1) { TickStreet(DeltaSeconds, Who); }
	else { TickEdge(DeltaSeconds, Who); }
	TickHands(Who);
	TickSounds(DeltaSeconds, Who);

	In.bSpoken = IsSpoken(Who);
	In.bBusy = IsBusy(Who) || DarkFor >= 0.f || NextIn >= 0.f;
	for (const A45::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	In.Calls = 0;
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.5 step: %s; %s"), UTF8_TO_TCHAR(A45::StepName(LastStep)), *Tells());
		if (Which == 2 && LastStep == EStep::Call && Who->CallOut != nullptr) { Who->CallOut->SetCallEnabled(true); }
	}
	if (NextIn >= 0.f && (NextIn -= DeltaSeconds) < 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>(); Game != nullptr && Which == 0) { Game->Remember(Logic.GetBolt() == W45::Bolt::New ? TEXT("M45_New") : Logic.GetBolt() == W45::Bolt::Sling ? TEXT("M45_Sling") : TEXT("M45_Risk")); }
		HomeIn = 0.1f;
	}
}

// ------------------------------------------------------------------ TD_M45
FString ATDMissionUp::Tells() const
{
	return FString::Printf(TEXT("place %d, step %s, clock %s at %.0f m, she %.1f m up, water %.2f m, on the rope %d, up %.1f, mended %d, street %.2f deep, gulp %.2f, danger %.2f, hook %.1f, hoisted %.2f"), Which, UTF8_TO_TCHAR(A45::StepName(Logic.GetStep())),
		UTF8_TO_TCHAR(Logic.GetWay().Time().c_str()), Logic.GetWay().Depth(), ClimbsFor < 0.f ? 0.0 : HerHeight(ClimbsFor), Logic.Floor(), In.bHangs ? 1 : 0, In.Up, In.Mend, In.Deep, Surge, Legs.Danger(), HookFor, In.Hoisted);
}

bool ATDMissionUp::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep Next = A45::StepFromName(TCHAR_TO_UTF8(*Name));
	if (Next == EStep::Done || static_cast<int32>(A45::PlaceOf(Next)) != Which) { return false; }
	Begins(Who, Next);
	for (const A45::Cue& C : Logic.GoTo(Next)) { Act(C, Who); }
	if (Next == EStep::Bolt) { CutTo = 1; }
	LastStep = Logic.GetStep();
	return true;
}

int32 ATDMissionUp::AutoFrom(const TArray<FString>& Words)
{
	Mending = Words.Contains(TEXT("sling")) ? 1 : Words.Contains(TEXT("risk")) ? 2 : 0;
	const int32 S = static_cast<int32>(Logic.GetStep());
	return Which == 0 ? (S <= static_cast<int32>(EStep::Falls) ? 0 : S == static_cast<int32>(EStep::Free) ? 6 : S == static_cast<int32>(EStep::Bolt) ? 10 : 20) : Which == 1 ? (S == static_cast<int32>(EStep::Chapel) ? 30 : S == static_cast<int32>(EStep::Yard) ? 34 : S == static_cast<int32>(EStep::Steps) ? 36 : 40)
		: S < static_cast<int32>(EStep::Hook) ? 60 : S == static_cast<int32>(EStep::Hook) ? 64 : S == static_cast<int32>(EStep::Over) ? 67 : 70;
}

void ATDMissionUp::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	(void)DeltaSeconds;
	bAutoHolds = Which == 1 && SurgeIn > 0.6f && SurgeIn < Gone45 - 0.4f && Him.Y > -16.2;
	if (AutoWait > 0.f) { return; }
	ATDRopeTestHarness* H = Harness();
	if (Which == 1 && AutoStage >= 35)
	{
		if (Him.Y > -13.9 && Him.Y < -12.2) { if (!Who->bIsCrouched) { Who->Crouch(); } }
		else if (Who->bIsCrouched) { Who->UnCrouch(); }
	}
	const auto Script = [H](const TCHAR* Mode, float Seconds) { if (H != nullptr) { H->ScriptRope(Mode, Seconds); } };
	const auto LooksAt = [&](const FVector& M) { AutoLook(Who, Here(M)); };
	const bool bRope = Who->Rope != nullptr && Who->Rope->IsClippedIn();
	const FVector Foot = Bolt != nullptr ? FVector(EyeOf(Bolt).X, EyeOf(Bolt).Y, FloorAt) : FVector(0.0, 1.1, FloorAt);
	switch (AutoStage)
	{
	// ---- the white floor
	case 0: if (AutoUntil(DarkFor < 0.f && ClimbsFor > 5.f, 60.f)) { LooksAt(Foot + FVector(0.0, 0.0, HerHeight(ClimbsFor) + 1.0)); AutoNext(0.4f); } break;
	case 1: AutoShot(TEXT("two people, one rope")); AutoNext(9.f); break;
	case 2: LooksAt(Foot + FVector(0.0, 0.0, HerHeight(ClimbsFor) + 1.2)); AutoNext(0.3f); break;
	case 3: AutoShot(TEXT("nodding")); AutoNext(0.f); break;
	case 4: if (AutoUntil(FallsFor > 8.f, 120.f)) { LooksAt(FVector(3.2, -3.4, FloorAt + 5.0)); AutoNext(0.5f); } break;
	case 5: AutoShot(TEXT("over the sill")); AutoNext(0.f); break;
	case 6: if (AutoUntil(Logic.Floor() > 0.045, 60.f)) { LooksAt(Him + FVector(1.6, -0.6, 0.0)); AutoNext(0.5f); } break;
	case 7: AutoShot(TEXT("it is taking the footprints")); AutoNext(0.f); break;
	case 8: if (AutoUntil(Logic.Floor() > 0.30, 90.f) && AutoWalk(Who, Foot + FVector(0.55, 0.0, 0.0), 45.0, 14.f)) { if (!bRope) { Script(TEXT("clip"), 0.f); } LooksAt(Foot + FVector(4.0, -4.0, 1.4)); AutoNext(1.6f); } break;
	case 9:
		if (AutoPlace == 0) { AutoPlace = 1; AutoShot(TEXT("he may hang on it")); }
		if (LastStep >= EStep::Bolt) { AutoStage = 10; AutoClock = 0.f; break; }
		if (bMayClimb) { Script(TEXT("up"), 0.6f); LooksAt(Foot + FVector(-1.0, 0.0, Him.Z - FloorAt + 6.0)); }
		if (AutoUntil(false, 260.f)) { AutoStage = 10; }
		AutoWait = 0.5f;
		break;
	case 10: if (AutoUntil(DarkFor < 0.f && TurnsFor > 1.0f, 60.f)) { LooksAt(EyeOf(Bolt)); AutoNext(0.2f); } break;
	case 11: AutoShot(TEXT("one of his")); AutoNext(1.8f); break;
	case 12: if (Mending != 2 && In.Mend < 0) { LooksAt(EyeOf(Bolt)); AutoDo(Who, BoltSpot, In.Mend >= 0, TEXT("sees to the bolt"), 0.6f); } else { AutoNext(0.5f); } break;
	case 13: AutoShot(In.Mend == 0 ? TEXT("a new one") : In.Mend == 1 ? TEXT("round the pillar") : TEXT("past it")); AutoPlace = 0; AutoNext(0.3f); break;
	case 14:
	{
		if (In.bOverSill || LastStep >= EStep::Sill) { AutoStage = 20; AutoClock = 0.f; break; }
		if (AutoUntil(false, 150.f)) { UE_LOG(LogTemp, Display, TEXT("[TD m45] auto: STUCK on the way to the sill at %s"), *Him.ToCompactString()); AutoShot(TEXT("stuck")); Goes(Who, FVector(-0.9, 0.5, 0.0), FVector(-2.6, -0.8, 1.4)); AutoStage = 20; break; }
		if (Who->Rigging != nullptr && Who->Rigging->IsRigging()) { if (!Who->Rigging->IsStepRunning()) { (void)Who->Rigging->AdvanceStep(); } AutoWait = 0.4f; break; }
		if (++AutoPlace % 14 == 0) { UE_LOG(LogTemp, Display, TEXT("[TD m45] auto: at %s, %d pitches over him, %.2f m of rope to the bolt, ascenders %d, hands %d: %s"), *Him.ToCompactString(), Who->Rope != nullptr ? Who->Rope->GetPitchesAbove() : -1, Bolt != nullptr ? EyeOf(Bolt).Z - Him.Z : 0.0, bRope && Who->Rope->IsOnAscenders() ? 1 : 0, bRope && Who->Rope->AreHandsBusy() ? 1 : 0, Who->Rigging != nullptr ? *Who->Rigging->GetLastProblemText() : TEXT("no rigging")); }
		if (Who->Rope != nullptr && Who->Rope->GetPitchesAbove() > 0 && Him.Z > EyeOf(Bolt).Z - 1.95 && Who->Rigging != nullptr && Who->Rigging->BeginRebelayUp()) { AutoWait = 0.5f; break; }
		if (Him.Z > -2.6 && Who->Rigging != nullptr && Who->Rigging->BeginLipUp()) { AutoWait = 0.5f; break; }
		LooksAt(FVector(-1.0, 1.1, Him.Z + 5.0));
		Script(TEXT("up"), 0.6f);
		AutoWait = 0.5f;
		break;
	}
	case 20: if (AutoUntil(LastStep >= EStep::Sill, 30.f)) { if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 55.0)); } AutoNext(1.4f); } break;
	case 21: AutoShot(TEXT("rope free")); AutoNext(0.f); break;
	case 22: if (AutoUntil(NextIn >= 0.f || HomeIn > 0.f, 90.f)) { AutoStage = 99; } break;

	// ---- the street
	case 30: if (AutoUntil(DarkFor < 0.f, 20.f)) { if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 20.0)); } AutoNext(2.6f); } break;
	case 31: AutoShot(TEXT("ten minutes")); AutoNext(0.f); break;
	case 32: if (AutoUntil(RisesFor > 5.f, 120.f)) { LooksAt(FVector(MouthAt, -36.0, YardAt)); AutoNext(0.6f); } break;
	case 33: AutoShot(TEXT("it has got into the bellows")); AutoNext(0.4f); break;
	case 34: if (AutoWalk(Who, FVector(MouthAt, -34.0, YardAt), 60.0, 16.f)) { AutoNext(0.f); } break;
	case 35: if (AutoWalk(Who, FVector(MouthAt, -17.2, YardAt), 60.0, 30.f)) { LooksAt(FVector(MouthAt, -9.0, 0.2)); AutoNext(0.8f); } break;
	case 36: AutoShot(TEXT("it comes down the steps")); AutoNext(0.f); break;
	case 37:
		LooksAt(FVector(MouthAt, Him.Y + 3.0, Him.Z + 2.6));
		if (bAutoHolds) { if (AutoPlace == 0 && Surge > 0.8f && Him.Y > -14.5) { AutoPlace = 1; AutoShot(TEXT("hold on")); } if (AutoUntil(false, 120.f)) { AutoNext(0.f); } break; }
		if (AutoWalk(Who, FVector(MouthAt, -7.0, 0.0), 60.0, 90.f)) { AutoNext(0.f); }
		break;
	case 38: if (!bAutoHolds && AutoWalk(Who, FVector(MouthAt, -0.75, 0.0), 45.0, 40.f)) { LooksAt(FVector(MouthAt - 8.0, -0.4, 0.8)); AutoStage = 40; AutoWait = 0.8f; AutoClock = 0.f; } break;
	case 40: AutoShot(TEXT("the road has gone")); AutoNext(0.f); break;
	case 41: if (bAutoHolds && Surge > 0.6f) { break; } if (AutoWalk(Who, FVector(14.0, -0.8, 0.0), 60.0, 70.f)) { LooksAt(FVector(6.0, -0.2, 0.9)); AutoNext(1.0f); } break;
	case 42: AutoShot(TEXT("his lamp is going")); AutoNext(0.f); break;
	case 43: if (bAutoHolds && Surge > 0.6f) { break; } if (AutoWalk(Who, FVector(1.2, -0.7, 0.0), 50.0, 70.f)) { if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 30.0)); } AutoNext(1.5f); } break;
	case 44: AutoShot(TEXT("a stone")); AutoNext(0.f); break;
	case 45: if (AutoUntil(NextIn >= 0.f || HomeIn > 0.f, 60.f)) { AutoStage = 99; } break;

	// ---- the edge
	case 60: if (AutoUntil(DarkFor < 0.f, 20.f)) { LooksAt(FVector(-0.3, 0.2, 0.5)); AutoNext(3.f); } break;
	case 61: AutoShot(TEXT("nine metres")); AutoNext(0.f); break;
	case 62: if (AutoUntil(LastStep >= EStep::Call, 90.f)) { AutoNext(1.f); } break;
	case 63:
		if (LastStep > EStep::Call || AutoUntil(false, 60.f)) { AutoStage = 64; AutoClock = 0.f; break; }
		if (Who->CallOut != nullptr) { (void)Who->CallOut->CallOut(true); }
		AutoWait = 4.5f;
		break;
	case 64: LooksAt(FVector(0.2, 0.3, 0.8)); if (AutoUntil(HookFor > 0.6f * HookTakes45, 60.f)) { AutoShot(TEXT("do that again")); AutoNext(4.5f); } break;
	case 65: if (HookHers != nullptr) { AutoLook(Who, HookHers->GetActorLocation()); } AutoDo(Who, HookHers, bHers, TEXT("her first"), 1.2f); break;
	case 66: if (HookHis != nullptr) { AutoLook(Who, HookHis->GetActorLocation()); } AutoDo(Who, HookHis, bHis, TEXT("and himself"), 0.6f); break;
	case 67: LooksAt(FVector(-3.0, 0.4, 2.0)); if (AutoUntil(In.Hoisted > 0.70, 60.f)) { AutoShot(TEXT("over the edge")); AutoNext(0.f); } break;
	case 68: if (AutoUntil(bOut, 30.f)) { AutoNext(1.0f); } break;
	case 69: AutoShot(TEXT("daylight")); AutoStage = 70; AutoWait = 1.f; AutoClock = 0.f; break;
	case 70: if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 40.0)); } AutoNext(4.f); break;
	case 71: AutoShot(TEXT("what she holds out")); AutoNext(12.f); break;
	case 72: if (Hana != nullptr) { AutoLook(Who, Hana->GetActorLocation() + FVector(0.0, 0.0, 50.0)); } AutoNext(1.5f); break;
	case 73: AutoShot(TEXT("Hana Lee")); AutoNext(8.f); break;
	case 74: LooksAt(FVector(30.0, 0.0, -2.0)); AutoNext(3.f); break;
	case 75: AutoShot(TEXT("look back")); AutoNext(0.f); break;
	case 76: LooksAt(FVector(30.0, 0.0, -2.0)); if (AutoUntil(LastStep >= EStep::Done, 90.f)) { AutoNext(0.4f); } break;
	default: AutoEnds(Who, UTF8_TO_TCHAR(A45::StepName(LastStep))); break;
	}
}
