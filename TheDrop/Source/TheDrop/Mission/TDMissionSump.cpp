// THE DROP - mission 4.2. See TDMissionSump.h.
#include "Mission/TDMissionSump.h"
#include "Camera/CameraComponent.h"

#include "Animation/AnimSequence.h"
#include "Body/TDColdComponent.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDNerveComponent.h"
#include "Cast/TDHumanComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Light.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Rope/TDRopeTestHarness.h"
#include "Rope/TDRopeVisual.h"
#include "TDCharacter.h"
#include "UI/TDGameInstance.h"

namespace
{
	namespace A42 = TD::Mission::Sump42;
	namespace S42 = TD::Sump;
	namespace D42 = TD::Dive;

	FAutoConsoleCommandWithWorldAndArgs CommandM42(TEXT("TD_M42"), TEXT("Mission 4.2: TD_M42 step | goto <step> | auto [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionSump> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m42] no mission 4.2 in this level"));
		}));

	constexpr double HerEnd42 = 88.0;                          // m in, where her line of last autumn ends
	constexpr float KneelDown42 = 2.3f, KneelUp42 = 1.7f, Enter42 = 3.4f, Surface42 = 4.6f;      // s
	const FVector FaceIn42(0.42, -0.22, -0.11);                // where his eyes are with his face in the water
	const FVector Outside42(116.5, 155.7, 0.26);               // and where they come out of it, 240 m further on
	const TCHAR* const Worn42[] = {TEXT("Chest_Suit"), TEXT("Chest_Loop"), TEXT("Chest_Handset"), TEXT("Chest_Bottle"), TEXT("Chest_Reg"), TEXT("Chest_Reel")};
	constexpr int32 WornReg42 = 4, WornReel42 = 5, WornBox42 = 2;
	// Where the seven things are: cm from between his eyes; forward, right, up.
	const FVector Things42[] = {FVector::ZeroVector, FVector(26.0, 0.0, -34.0), FVector(24.0, 17.0, -37.0), FVector(12.0, 0.0, 13.0), FVector(18.0, -24.0, -42.0), FVector(14.0, 24.0, -62.0), FVector(9.0, 14.0, 10.0),
		FVector(-22.0, 0.0, -34.0)};

	FString Keyed42(const FString& Text, bool bPad)
	{
		static const TCHAR* const Names[][3] = {{TEXT("{use}"), TEXT("[E]"), TEXT("(X)")}, {TEXT("{past}"), TEXT("[B]"), TEXT("(RB)")}, {TEXT("{clip}"), TEXT("[R]"), TEXT("(Y)")}, {TEXT("{lamp}"), TEXT("[L]"), TEXT("D-pad up:")},
			{TEXT("{call}"), TEXT("[H]"), TEXT("D-pad left")}, {TEXT("{swim}"), TEXT("[W]"), TEXT("Left stick")}};
		FString Out = Text;
		for (const TCHAR* const* N : Names) { Out = Out.Replace(N[0], bPad ? N[2] : N[1]); }
		return Out;
	}
	bool IsLampOn42(const ATDCharacter* Who) { return Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() != TD::Gear::LampMode::Off; }
}

ATDMissionSump::ATDMissionSump()
{
	Number = TEXT("4.2");
	Short = TEXT("m42");
	Id = TEXT("M42");
	Sounds = TEXT("Sump42");
	Under = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Under"));
	Under->bUnbound = true;
	Under->bEnabled = false;
	Under->Priority = 60.f;
	Small = CreateDefaultSubobject<UPointLightComponent>(TEXT("Small"));
	Small->SetVisibility(false);
	Small->SetCastShadows(false);
	Small->SetAttenuationRadius(110.f);
	Small->SetSourceRadius(0.4f);
	Small->SetIntensityUnits(ELightUnits::Candelas);
	HerLamp = CreateDefaultSubobject<USpotLightComponent>(TEXT("HerLamp"));
	HerLamp->SetVisibility(false);
	HerLamp->SetCastShadows(true);
	HerLamp->SetAttenuationRadius(1100.f);
	HerLamp->SetInnerConeAngle(9.f);
	HerLamp->SetOuterConeAngle(26.f);
	HerLamp->SetSourceRadius(1.5f);
	HerLamp->SetIntensityUnits(ELightUnits::Candelas);
	HerLamp->SetIntensity(520.f);
	if (RootComponent != nullptr) { Under->SetupAttachment(RootComponent); Small->SetupAttachment(RootComponent); HerLamp->SetupAttachment(RootComponent); }
}

void ATDMissionSump::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

void ATDMissionSump::BeginPlay()
{
	Super::BeginPlay();
	OwnSpots({StoneSpot.Get(), EdgeSpot.Get(), WaterSpot.Get()});
	Rock = MakeUnique<S42::Tube>(S42::ThePassage());
	String = MakeUnique<S42::Guideline>(*Rock, S42::HerLine());
	He = MakeUnique<S42::Swimmer>(*Rock, *String, 0.6, -0.5, 0.0);
	for (AActor* Hidden : {CampLamp.Get(), Slate.Get(), Motes.Get(), static_cast<AActor*>(Diver.Get())}) { Shown(Hidden, false); }
	if (CampLight != nullptr) { CampLight->GetLightComponent()->SetVisibility(false); }
	OldLine = TDRopeVisual::Make(this, TEXT("Old42"));
	NewLine = TDRopeVisual::Make(this, TEXT("New42"));
	ReelLine = TDRopeVisual::Make(this, TEXT("Reel42"));
	if (OldString != nullptr) { OldLine->SetMaterial(0, OldString); }
	if (NewString != nullptr) { NewLine->SetMaterial(0, NewString); ReelLine->SetMaterial(0, NewString); }
	int32 Found = 0;
	const auto Piece = [this, &Found](const TCHAR* Name)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, FName(*(FString(TEXT("Worn_")) + Name)));
		C->SetMobility(EComponentMobility::Movable);
		C->SetUsingAbsoluteLocation(true);
		C->SetUsingAbsoluteRotation(true);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Props/Sump42/SM_Sump42_%s.SM_Sump42_%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet)) { C->SetStaticMesh(Mesh); ++Found; }
		C->SetupAttachment(RootComponent);
		C->RegisterComponent();
		C->SetVisibility(false);
		return C;
	};
	for (const TCHAR* Name : Worn42) { Worn.Add(Piece(Name)); }
	Mouthpiece = Piece(TEXT("Dive_Reg"));
	// three small lamps in the box at his right strap
	for (const TCHAR* Slot : {TEXT("Green"), TEXT("Amber"), TEXT("Red")})
	{
		const int32 I = Worn[WornBox42]->GetMaterialIndex(Slot);
		Leds.Add(I != INDEX_NONE ? Worn[WornBox42]->CreateDynamicMaterialInstance(I) : nullptr);
	}
	if (WaterLook != nullptr)
	{
		Look = UMaterialInstanceDynamic::Create(WaterLook, this);
		Under->Settings.AddBlendable(Look, 1.f);
	}
	Under->Settings.bOverride_AutoExposureMinBrightness = true;
	Under->Settings.bOverride_AutoExposureMaxBrightness = true;
	if (Motes != nullptr) { if (UStaticMeshComponent* M = Motes->FindComponentByClass<UStaticMeshComponent>()) { MotesLook = M->CreateDynamicMaterialInstance(0); } }
	for (const TObjectPtr<AActor>& A : Shrimps)
	{
		FVector P = A != nullptr ? A->GetActorLocation() : FVector::ZeroVector;
		FHitResult Hit;
		FCollisionQueryParams Ways(SCENE_QUERY_STAT(TDShrimp), true, this);
		if (GetWorld()->LineTraceSingleByChannel(Hit, FVector(P.X, P.Y, GetActorLocation().Z - 2.0), FVector(P.X, P.Y, GetActorLocation().Z - 150.0), ECC_Visibility, Ways)) { P.Z = Hit.ImpactPoint.Z; }
		ShrimpHomes.Add(P);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2: Lena %s, in the water %s, slate %s, stone %s, edge %s, water %s, lamp %s, look %s, motes %s, %d of 7 things he wears, passage %.1f m, string %.1f m"), *GetNameSafe(Lena), *GetNameSafe(Diver),
		*GetNameSafe(Slate), *GetNameSafe(StoneSpot), *GetNameSafe(EdgeSpot), *GetNameSafe(WaterSpot), *GetNameSafe(CampLamp), Look != nullptr ? TEXT("there") : TEXT("missing"), *GetNameSafe(Motes), Found, Rock->Length(), String->Length());
}

void ATDMissionSump::Bound(ATDCharacter* Who)
{
	Logic = A42::Mission();
	In = A42::Input();
	LastStep = EStep::Bank;
	Air = S42::Loop();
	Body = EBody::Stands;
	if (ATDRopeTestHarness* Rig = Harness()) { Rig->SetActorTickEnabled(false); }      // there is no rope down here, and its keys are needed
	if (Who->Cold != nullptr) { Who->Cold->AirC = 8.f; Who->Cold->WindKmh = 0.f; }
	if (Who->Hands != nullptr) { Who->Hands->Dives(true); }
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); Who->HeadLamp->SetDarkestExposure(-1.4f); }
	In.Plan = D42::Least(D42::Passage());
	if (const UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
	{
		for (const FName& Name : Game->GetRemembered())
		{
			FString Line = Name.ToString();
			if (Line.RemoveFromStart(TEXT("Dive_"))) { D42::Read(TCHAR_TO_UTF8(*Line), In.Plan); }
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2: they carry %s, %.1f kg"), UTF8_TO_TCHAR(D42::Write(In.Plan).c_str()), In.Plan.Weighs());
}

double ATDMissionSump::Sees() const
{
	double Mud = S42::Sight(He->In(), SinceMud);
	if (In.bMeets && !bBreathes && Body == EBody::Hangs) { Mud = FMath::Max(Mud, 0.62); }      // neither of them moves: it settles, and there is a face
	return FallsFor > 0.f ? FMath::Lerp(Mud, 0.16, static_cast<double>(FMath::Clamp(FallsFor / 3.f, 0.f, 1.f))) : Mud;
}

// ------------------------------------------------------------------ what he presses
void ATDMissionSump::ReadKeys(ATDCharacter* Who)
{
	Keys = FKeys();
	const bool bPress = bPressed;
	bPressed = false;
	const APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (PC != nullptr)
	{
		float Yaw = FMath::Abs(FRotator::NormalizeAxis(PC->GetControlRotation().Yaw - LookedAt.Yaw)) + FMath::Abs(FRotator::NormalizeAxis(PC->GetControlRotation().Pitch - LookedAt.Pitch));
		LookedAt = PC->GetControlRotation();
		Turns = FMath::Lerp(Turns, FMath::Min(Yaw / FMath::Max(GetWorld()->GetDeltaSeconds(), 0.001f), 400.f), 0.12f);
	}
	if (bAuto)
	{
		Keys = Script;
		Script.bUse = Script.bPast = Script.bClip = Script.bCall = Script.bLetGo = false;
	}
	else if (PC != nullptr)
	{
		const auto Is = [PC](const FKey& A, const FKey& B) { return PC->IsInputKeyDown(A) || PC->IsInputKeyDown(B) ? 1.f : 0.f; };
		const auto Hit = [PC](const FKey& A, const FKey& B) { return PC->WasInputKeyJustPressed(A) || PC->WasInputKeyJustPressed(B); };
		const auto Stick = [PC](const FKey& A) { const float X = PC->GetInputAnalogKeyState(A); return FMath::Abs(X) > 0.2f ? X : 0.f; };
		Keys.Ahead = FMath::Clamp(Is(EKeys::W, EKeys::Up) - Is(EKeys::S, EKeys::Down) + Stick(EKeys::Gamepad_LeftY), -1.f, 1.f);
		Keys.Aside = FMath::Clamp(Is(EKeys::D, EKeys::Right) - Is(EKeys::A, EKeys::Left) + Stick(EKeys::Gamepad_LeftX), -1.f, 1.f);
		Keys.Rise = Is(EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom) - FMath::Min(1.f, Is(EKeys::C, EKeys::LeftControl) + Is(EKeys::Gamepad_FaceButton_Right, EKeys::Gamepad_FaceButton_Right));
		Keys.bPast = Hit(EKeys::B, EKeys::Gamepad_RightShoulder);
		Keys.bClip = Hit(EKeys::R, EKeys::Gamepad_FaceButton_Top);
		Keys.bCall = Hit(EKeys::H, EKeys::Gamepad_DPad_Left);
		Keys.bLetGo = Hit(EKeys::X, EKeys::Gamepad_LeftShoulder);
		Keys.bUse = bPress;
		HeldFor = bDown ? HeldFor + GetWorld()->GetDeltaSeconds() : 0.f;
		Keys.bHeld = bDown && HeldFor > 0.15f;
	}
	// a signal is over when nothing more has come for a second
	In.Signal = 0;
	if (Keys.bCall && (IsUnder() || Body == EBody::Hangs))
	{
		++Calls;
		CallFor = 1.05f;
		Sound(TEXT("Tug"), Who->GetPawnViewLocation(), 0.35f, FMath::FRandRange(1.05f, 1.15f));
		Rumble(0.3f, 0.08f);
	}
	if (Calls > 0 && (CallFor -= GetWorld()->GetDeltaSeconds()) <= 0.f)
	{
		In.Signal = Calls;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2: he answers %d"), Calls);
		Calls = 0;
	}
	// the pistol, the pack and the rope leave the keys alone
	if (bSuit) { Who->Interaction->TakeKeys(); }
}

void ATDMissionSump::Rumble(float Strength, float Seconds) const
{
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC != nullptr && IsUsingPad()) { PC->PlayDynamicForceFeedback(Strength, Seconds, true, true, true, true); }
}

// ------------------------------------------------------------------ where he is
void ATDMissionSump::Eyes(ATDCharacter* Who, const FVector& M) const
{
	Who->SetActorLocation(Here(M) - (Who->GetPawnViewLocation() - Who->GetActorLocation()), false, nullptr, ETeleportType::None);
}

void ATDMissionSump::Becomes(EBody Next, ATDCharacter* Who)
{
	const bool bStood = Body == EBody::Stands;
	EyeFrom = Local(Who->GetPawnViewLocation());
	Body = Next;
	BodyFor = 0.f;
	UCharacterMovementComponent* Move = Who->GetCharacterMovement();
	if (bStood && Next != EBody::Stands)
	{
		StoodAt = Who->GetActorLocation();
		Move->StopMovementImmediately();
		Move->DisableMovement();
	}
	else if (!bStood && Next == EBody::Stands)
	{
		Who->SetActorLocation(StoodAt, false, nullptr, ETeleportType::TeleportPhysics);
		Move->SetMovementMode(MOVE_Walking);
	}
	const bool bIn = Next != EBody::Stands && Next != EBody::Floats;
	if (Who->Nerves != nullptr) { Who->Nerves->bMouthpiece = bIn; }
	BodyYaw = Who->GetControlRotation().Yaw;
}

void ATDMissionSump::TickBody(float DeltaSeconds, ATDCharacter* Who)
{
	BodyFor += DeltaSeconds;
	Bob += DeltaSeconds;
	Shakes = FMath::FInterpTo(Shakes, 0.f, DeltaSeconds, 2.4f);
	Nudged = FMath::FInterpTo(Nudged, 0.f, DeltaSeconds, 7.f);
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	const auto Turned = [&](const FRotator& Want, float Speed) { if (PC != nullptr) { const FRotator Now = PC->GetControlRotation(); PC->SetControlRotation(FMath::RInterpTo(Now, FRotator(Want.Pitch, Want.Yaw, Now.Roll), DeltaSeconds, Speed)); } };
	if (FMath::Abs(PullYaw) > 0.2f && PC != nullptr)
	{
		const float Step = PullYaw * FMath::Min(1.f, 2.6f * DeltaSeconds);
		PullYaw -= Step;
		PC->SetControlRotation(PC->GetControlRotation() + FRotator(0.0, Step, 0.0));
	}
	const FVector Jitter = FVector(FMath::PerlinNoise1D(Bob * 9.1f), FMath::PerlinNoise1D(Bob * 8.3f + 7.f), FMath::PerlinNoise1D(Bob * 10.7f + 19.f)) * 0.03 * Shakes + FVector(0.0, 0.0, -0.012) * Nudged;
	const double Yaw = GetActorRotation().Yaw;
	switch (Body)
	{
	case EBody::Stands: return;
	case EBody::Kneels:
	{
		const float A = FMath::Clamp(BodyFor / KneelDown42, 0.f, 1.f);
		const FVector Over(FaceIn42.X - 0.10, FaceIn42.Y, 0.55);
		const FVector At = A < 0.62f ? FMath::Lerp(EyeFrom, Over, FMath::SmoothStep(0.f, 1.f, A / 0.62f)) : FMath::Lerp(Over, FaceIn42, FMath::SmoothStep(0.f, 1.f, (A - 0.62f) / 0.38f));
		Eyes(Who, At + FVector(0.0, 0.0, 0.004 * FMath::Sin(Bob * 1.3f)) + Jitter);
		if (A < 1.f) { Turned(FRotator(-52.0, Yaw + 12.0, 0.0), 3.f); }
		if (!In.bKneels && A >= 1.f) { In.bKneels = true; Air.Put(0.70); }
		break;
	}
	case EBody::Rises:
	{
		const float A = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(BodyFor / KneelUp42, 0.f, 1.f));
		const FVector Stand = Local(StoodAt + (Who->GetPawnViewLocation() - Who->GetActorLocation()));
		Eyes(Who, FMath::Lerp(EyeFrom, Stand, A) + FVector(-0.10, 0.0, 0.0) * FMath::Sin(PI * A));
		Turned(((Lena != nullptr ? Lena->GetActorLocation() + FVector(0.0, 0.0, 22.0) : Here(LenaKneels)) - Who->GetPawnViewLocation()).Rotation(), 1.6f);
		if (A >= 1.f) { Becomes(EBody::Stands, Who); }
		break;
	}
	case EBody::Enters:
	{
		const float A = FMath::Clamp(BodyFor / Enter42, 0.f, 1.f);
		const FVector Way[] = {EyeFrom, FVector(0.35, -0.30, 0.42), FVector(1.55, -0.38, -0.40), To(He->Body()) + FVector(0.10, 0.0, 0.08)};
		const float X = FMath::SmoothStep(0.f, 1.f, A) * 3.f;
		const int32 I = FMath::Min(FMath::FloorToInt32(X), 2);
		Eyes(Who, FMath::CubicInterp(Way[I], (Way[I + 1] - Way[FMath::Max(I - 1, 0)]) * 0.5, Way[I + 1], (Way[FMath::Min(I + 2, 3)] - Way[I]) * 0.5, static_cast<double>(X - I)));
		Turned(FRotator(-10.0, Yaw + 1.0, 0.0), 2.2f);
		if (A >= 1.f) { Becomes(EBody::Swims, Who); In.bWet = true; }
		break;
	}
	case EBody::Swims:
	{
		const FVector Along = To(Rock->Along(He->In())), Up = To(Rock->Up(He->In()));
		const float Kicks = FMath::Clamp(static_cast<float>(TD::Rope::Length(He->Moves())) / 0.5f, 0.f, 1.f);
		const FVector At = To(He->Body()) + Along * 0.10 + Up * (0.08 + 0.010 * FMath::Sin(Bob * 0.9f)) + Along * 0.018 * Kicks * FMath::Sin(Bob * 2.25f) + Jitter;
		Eyes(Who, At);
		break;
	}
	case EBody::Hangs:
	{
		const FVector At = To(He->Body()) + FVector(0.0, 0.0, 0.10 + 0.015 * FMath::Sin(Bob * 0.8f)) + Jitter;
		Eyes(Who, FMath::Lerp(EyeFrom, At, FMath::SmoothStep(0.f, 1.f, FMath::Clamp(BodyFor / 1.4f, 0.f, 1.f))));
		if (LastStep == EStep::Fin && BodyFor < 1.8f) { Turned(FRotator(-2.0, Yaw + To(Rock->Along(DiverS)).Rotation().Yaw, 0.0), 2.4f); }
		break;
	}
	case EBody::Surfaces:
	{
		const float A = FMath::Clamp(BodyFor / Surface42, 0.f, 1.f);
		const FVector Below(Outside42.X - 0.5, Outside42.Y - 0.8, -0.75);
		const FVector At = A < 0.6f ? FMath::Lerp(EyeFrom, Below, FMath::SmoothStep(0.f, 1.f, A / 0.6f)) : FMath::Lerp(Below, Outside42, FMath::SmoothStep(0.f, 1.f, (A - 0.6f) / 0.4f));
		const bool bWas = EyeZ < 0.0;
		Eyes(Who, At);
		if (bWas && At.Z >= 0.0) { Sound(TEXT("Head"), Here(At), 1.f); }
		if (A < 0.7f) { Turned(FRotator(28.0, Yaw + To(Rock->Along(226.0)).Rotation().Yaw, 0.0), 1.2f); } else { Turned(FRotator(2.0, Yaw + To(Rock->Along(226.0)).Rotation().Yaw, 0.0), 1.6f); }
		if (A >= 1.f) { Becomes(EBody::Floats, Who); In.bUp = true; }
		break;
	}
	case EBody::Floats: Eyes(Who, Outside42 + FVector(0.05 * FMath::Sin(Bob * 0.31f), 0.05 * FMath::Sin(Bob * 0.23f + 1.f), 0.018 * FMath::Sin(Bob * 1.1f)) + Jitter); break;
	}
	EyeZ = Local(Who->GetPawnViewLocation()).Z;
}

void ATDMissionSump::TickSwim(float DeltaSeconds, ATDCharacter* Who)
{
	if (Body != EBody::Swims) { In.bStuck = false; return; }
	const double Share = Air.IsSpent() ? 0.22 : TieIn > 0.f ? 0.0 : 1.0;
	const FVector Looks = GetActorRotation().UnrotateVector(Who->GetControlRotation().Vector());
	S42::Wants W;
	W.Ahead = Keys.Ahead * Share;
	W.Aside = Keys.Aside * Share;
	W.Rise = Keys.Rise * Share;
	W.Looks = S42::Vec3(Looks.X, Looks.Y, Looks.Z);
	const bool bReaches = bTouches && LastStep == EStep::Lost && !He->HasReel();        // his hand goes to himself first
	W.bHand = (Keys.bUse && !He->Holds() && !bReaches) || (Keys.bLetGo && He->Holds());
	W.bSweeps = Keys.bHeld && !He->Holds() && !bReaches && OldFor < 0.f;
	W.bPast = Keys.bPast;
	W.bClip = Keys.bClip;
	const bool bPulled = SinceBack >= 0.0 && SinceBack < S42::BackFor;
	const double Flow = S42::Current(SincePumps, SinceBack);
	for (const S42::Felt& F : He->Tick(DeltaSeconds, W, Sees(), Flow)) { Feels(F, Who); }
	const double Speed = TD::Rope::Length(He->Moves());
	Swam += Speed * DeltaSeconds;
	// he wants to go on and gets nowhere: a hand's breadth a second is nowhere
	if (Keys.Ahead < 0.3f || He->IsPassing() || bPulled || FMath::Abs(He->In() - StuckAt) > 0.07) { StuckAt = He->In(); StuckFor = 0.f; }
	else { StuckFor += DeltaSeconds; }
	In.bStuck = StuckFor > 1.f;
	if (He->Holds()) { LastHand = He->Hand(); }
	// a kick, a glide
	KickIn -= DeltaSeconds * FMath::Clamp(static_cast<float>(FMath::Abs(Keys.Ahead)), 0.f, 1.f);
	if (KickIn <= 0.f && Keys.Ahead != 0.f)
	{
		KickIn = 2.8f;
		Sound(*FString::Printf(TEXT("Kick_%d"), FMath::RandRange(1, 3)), Who->GetPawnViewLocation() - Who->GetControlRotation().Vector() * 90.0, 0.55f, FMath::FRandRange(0.92f, 1.06f));
	}
	if (OldFor >= 0.f && (OldFor -= DeltaSeconds) < 0.f)
	{
		OldFor = -1.f;
		In.bOldEnd = false;
		OldOff = 6.f;
		He->Loses();
	}
	OldOff = FMath::Max(0.f, OldOff - DeltaSeconds);
	if (TieIn > 0.f && (TieIn -= DeltaSeconds) <= 0.f) { He->TieReel(); bTouches = false; UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2: the reel is tied at %.1f m"), He->In()); }
	if (Logic.GetStep() == EStep::Fin && !In.bMeets && He->In() > DiverS - 0.95)
	{
		In.bMeets = true;
		Shakes = 1.6f;
		Sound(TEXT("Meet"), Who->GetPawnViewLocation() + Who->GetControlRotation().Vector() * 60.0, 1.f);
		Rumble(0.9f, 0.35f);
		Becomes(EBody::Hangs, Who);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2: he has run into her at %.1f m"), He->In());
	}
}

void ATDMissionSump::Feels(const S42::Felt& What, ATDCharacter* Who)
{
	const FVector Hand = Here(To(He->HandIs())), At = Who->GetPawnViewLocation();
	switch (What.What)
	{
	case S42::Feels::Takes: Sound(TEXT("Take"), Hand, 0.7f); Rumble(0.3f, 0.1f); break;
	case S42::Feels::Finds:
		// the piece he came along lies nearer than the other one
		if (String->IsBroken() && He->Hand() <= String->BrokenFrom() + 0.01)
		{
			if (OldOff > 0.f) { He->Loses(); break; }
			if (LastStep == EStep::Lost) { In.bOldEnd = true; OldFor = 5.f; }
		}
		else if (LastStep == EStep::Lost && He->HasReel()) { In.bFound = true; He->TakeReel(); }
		Sound(TEXT("Find"), Hand, 1.f);
		Rumble(0.6f, 0.2f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2: his hand finds the line at %.1f m%s"), He->Hand(), In.bOldEnd ? TEXT(", the old end") : TEXT(""));
		break;
	case S42::Feels::LetsGo: Sound(TEXT("LetGo"), Hand, 0.6f); break;
	case S42::Feels::Stops: Sound(TEXT("Tie"), Hand, 0.8f, FMath::FRandRange(0.95f, 1.05f)); Rumble(0.5f, 0.14f); break;
	case S42::Feels::Past: Sound(TEXT("Past"), Hand, 0.7f, FMath::FRandRange(0.95f, 1.05f)); break;
	case S42::Feels::Knot: Sound(TEXT("Knot"), Hand, 0.8f); Rumble(0.25f, 0.06f); break;
	case S42::Feels::Bumps:
		Sound(*FString::Printf(TEXT("Bump_%d"), FMath::RandRange(1, 3)), At, FMath::Clamp(0.45f + 1.2f * static_cast<float>(What.Hard), 0.4f, 1.f), FMath::FRandRange(0.94f, 1.06f));
		Shakes = FMath::Max(Shakes, FMath::Clamp(2.f * static_cast<float>(What.Hard), 0.2f, 0.9f));
		Rumble(FMath::Clamp(1.5f * static_cast<float>(What.Hard), 0.2f, 0.7f), 0.12f);
		break;
	case S42::Feels::Clips: Sound(TEXT("TouchSteel"), Hand, 0.5f, 0.8f); break;
	case S42::Feels::Unclips: Sound(TEXT("TouchSteel"), Hand, 0.4f, 0.9f); break;
	default: break;
	}
}

// ------------------------------------------------------------------ what hangs on him
FVector ATDMissionSump::ThingAt(EThing Which) const
{
	const ATDCharacter* Who = BoundTo.Get();
	return Who != nullptr ? Who->GetPawnViewLocation() + FRotator(0.0, BodyYaw, 0.0).RotateVector(Things42[static_cast<int32>(Which)]) : FVector::ZeroVector;
}

void ATDMissionSump::Reaches(ATDCharacter* Who)
{
	const FVector Eye = Who->GetPawnViewLocation(), Looks = Who->GetControlRotation().Vector();
	EThing Best = EThing::None;
	double Near = FMath::Cos(FMath::DegreesToRadians(27.0));
	for (int32 I = 1; I <= static_cast<int32>(EThing::Lamp); ++I)
	{
		const double A = FVector::DotProduct((ThingAt(static_cast<EThing>(I)) - Eye).GetSafeNormal(), Looks);
		if (A > Near) { Near = A; Best = static_cast<EThing>(I); }
	}
	TouchFor = 0.9f;
	Touched = Best;
	In.Hand = Best;
	const TCHAR* Hears = Best == EThing::Bottle || Best == EThing::Lamp ? TEXT("TouchSteel") : Best == EThing::Light || Best == EThing::Reel ? TEXT("TouchPlastic") : TEXT("TouchRubber");
	Sound(Hears, Eye + Looks * 30.0, Best == EThing::None ? 0.3f : 0.7f, FMath::FRandRange(0.94f, 1.06f));
	Rumble(0.2f, 0.06f);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2: his hand is on %s"), UTF8_TO_TCHAR(A42::ThingName(Best)));
}

void ATDMissionSump::PutsOn(bool bOn)
{
	bSuit = bOn;
	for (int32 I = 0; I < Worn.Num(); ++I) { Worn[I]->SetVisibility(bOn); }
}

void ATDMissionSump::TickWorn(float DeltaSeconds, const ATDCharacter* Who)
{
	if (!bSuit) { return; }
	const double Yaw = Who->GetControlRotation().Yaw, Off = FRotator::NormalizeAxis(Yaw - BodyYaw);
	const bool bStill = bTouches || Body == EBody::Hangs;
	// his chest comes round when he turns further than a neck goes
	const double Neck = bStill ? 72.0 : 6.0;
	if (FMath::Abs(Off) > Neck) { BodyYaw = FRotator::NormalizeAxis(BodyYaw + FMath::Sign(Off) * FMath::Min(FMath::Abs(Off) - Neck, 260.0 * DeltaSeconds)); }
	// Who looks down bends his neck, and his eyes go forward and down over his own chest: he looks past his collar and not into it. The joint lies 9 cm behind them and 17 below.
	const UCameraComponent* Camera = Who->FindComponentByClass<UCameraComponent>();
	const double Bent = FMath::DegreesToRadians(FMath::Clamp(-FRotator::NormalizeAxis(Who->GetControlRotation().Pitch), -15.0, 55.0)), S = FMath::Sin(Bent), C = FMath::Cos(Bent);
	const FVector Went(9.0 * (C - 1.0) + 17.0 * S, 0.0, 17.0 * (C - 1.0) - 9.0 * S);
	const FVector Eye = (Camera != nullptr ? Camera->GetComponentLocation() : Who->GetPawnViewLocation()) - FRotator(0.0, BodyYaw, 0.0).RotateVector(Went);
	const bool bUpright = Body == EBody::Stands || Body == EBody::Hangs || Body == EBody::Floats || (Body == EBody::Swims && bTouches);
	const FTransform At(FRotator(0.0, BodyYaw, 0.0), Eye + FVector(0.0, 0.0, 0.35 * FMath::Sin(Bob * 1.4f)));
	WornAt = At;
	for (int32 I = 0; I < Worn.Num(); ++I)
	{
		const bool bGone = (I == WornReg42 && (bHose || bBreathes)) || (I == WornReel42 && (He->HasReel() || LastStep >= EStep::Up)) || (I == 1 && Body != EBody::Stands);
		Worn[I]->SetVisibility(bUpright && !bGone);
		if (bUpright && !bGone) { Worn[I]->SetWorldTransform(At, false, nullptr, ETeleportType::TeleportPhysics); }
	}
	// green, amber, red
	const double Bad = Air.Bad();
	const int32 Shows = Bad < 0.35 ? 0 : Bad < 0.75 ? 1 : 2;
	for (int32 I = 0; I < Leds.Num(); ++I) { if (Leds[I] != nullptr) { Leds[I]->SetScalarParameterValue(TEXT("On"), I == Shows && (Shows < 2 || FMath::Fmod(Bob, 0.5f) < 0.3f) ? 1.f : 0.f); } }
}

// ------------------------------------------------------------------ his breath
void ATDMissionSump::TickLoop(float DeltaSeconds, const ATDCharacter* Who)
{
	if (Body == EBody::Stands || Body == EBody::Floats || Body == EBody::Rises) { if (Body != EBody::Stands) { Air.Tick(DeltaSeconds, 0.1, 0.1); } In.Calm = 0.0; return; }
	double Effort = 0.0;
	const bool bAny = FMath::Abs(Keys.Ahead) + FMath::Abs(Keys.Aside) + FMath::Abs(Keys.Rise) > 0.2f || Keys.bUse || Keys.bCall;
	if (Body == EBody::Kneels) { Effort = In.bKneels ? FMath::Clamp((bAny ? 0.8 : 0.0) + FMath::Clamp((Turns - 6.f) / 60.f, 0.f, 0.9f), 0.0, 1.0) : 0.4; }
	else if (Body == EBody::Swims)
	{
		const double Against = FMath::Max(0.0, -S42::Current(SincePumps, SinceBack)) * FMath::Max(0.f, Keys.Ahead);
		Effort = FMath::Clamp(0.10 + 0.36 * FMath::Min(1.f, FMath::Abs(Keys.Ahead) + FMath::Abs(Keys.Aside) + FMath::Abs(Keys.Rise)) + 1.2 * Against + (StuckFor > 2.f && !In.bAtTie ? 0.35 : 0.0), 0.0, 1.0);
	}
	else { Effort = 0.2; }
	Air.Tick(DeltaSeconds, Effort, Logic.GetFear());
	In.Calm = Body == EBody::Kneels && In.bKneels && Air.Bad() < 0.35 && Effort < 0.3 ? In.Calm + DeltaSeconds : 0.0;

	// in, and out
	BreathFor -= DeltaSeconds;
	if (BreathFor <= 0.f)
	{
		bBreathesIn = !bBreathesIn;
		const float Round = 60.f / FMath::Clamp(static_cast<float>(Air.Breaths()), 7.f, 40.f), Half = Round * (bBreathesIn ? 0.46f : 0.54f);
		BreathFor = Half;
		const float Hard = FMath::Clamp((static_cast<float>(Air.Breaths()) - 9.f) / 18.f, 0.f, 1.f);
		Sound(*FString::Printf(TEXT("Breath%s_%d"), bBreathesIn ? TEXT("In") : TEXT("Out"), FMath::RandRange(1, 3)), Who->GetPawnViewLocation(), 0.55f + 0.45f * Hard, FMath::Clamp((bBreathesIn ? 1.95f : 2.3f) / Half, 0.72f, 1.55f));
	}
	if (Logic.GetFear() > 0.6 || Air.Bad() > 0.75)
	{
		HeartIn -= DeltaSeconds;
		if (HeartIn <= 0.f) { HeartIn = 0.62f; Sound(TEXT("Heart"), Who->GetPawnViewLocation(), 0.35f + 0.3f * static_cast<float>(FMath::Max(Logic.GetFear() - 0.5, Air.Bad() - 0.6))); }
	}
}

// ------------------------------------------------------------------ his hands
void ATDMissionSump::TickHands(ATDCharacter* Who)
{
	if (Who->Hands == nullptr) { return; }
	UTDHandsComponent::FTask Left, Right;
	const FTransform Frame = GetActorTransform();
	const auto Holds = [&](UTDHandsComponent::FTask& T, double L)
	{
		T.bOn = true;
		T.At = Here(To(String->At(L)));
		T.Along = Frame.TransformVectorNoScale(To(String->Direction(L)));
	};
	const FVector Eye = Who->GetPawnViewLocation();
	if (Body == EBody::Swims || (Body == EBody::Hangs && He->Holds()))
	{
		const bool bLeft = He->IsRightOfIt();
		UTDHandsComponent::FTask& Mine = bLeft ? Left : Right;
		UTDHandsComponent::FTask& Other = bLeft ? Right : Left;
		if (He->Holds())
		{
			Holds(Mine, He->Hand());
			if (He->IsPassing()) { Holds(Other, FMath::Min(He->Hand() + 0.30, String->Length())); }
		}
		else if (Keys.bHeld && !(bTouches && !He->HasReel()))
		{
			// feels for it, from left to right and back
			const FRotator Flat(0.0, Who->GetControlRotation().Yaw + 74.0 * He->Sweep(), 0.0);
			Right.bOn = true;
			Right.At = Eye + Flat.Vector() * 58.0 + FVector(0.0, 0.0, -14.0 + 9.0 * FMath::Sin(Bob * 2.6f));
			Right.Loose = 0.2f;
		}
	}
	if (TouchFor > 0.f && Touched != EThing::None)
	{
		Right.bOn = true;
		Right.Along = FVector::ZeroVector;
		const bool bOnHead = Touched == EThing::Mask || Touched == EThing::Lamp;      // these go with his eyes and are not drawn
		Right.At = bOnHead ? ThingAt(Touched) : WornAt.TransformPosition(Things42[static_cast<int32>(Touched)]);
		Right.Loose = 0.35f;
	}
	else if (bHose && !bBreathes)
	{
		Right.bOn = true;
		Right.Along = FVector::ZeroVector;
		Right.At = Eye + Who->GetControlRotation().RotateVector(FVector(40.0, 9.0, -15.0));
		Right.Loose = 0.5f;
	}
	else if (Body == EBody::Swims && He->HasReel() && !Right.bOn)
	{
		Right.bOn = true;
		Right.At = Eye + Who->GetControlRotation().RotateVector(FVector(36.0, 15.0, -20.0));
		Right.Along = Who->GetControlRotation().RotateVector(FVector(0.1, 0.35, 0.9));
	}
	Who->Hands->Tasks[0] = Left;
	Who->Hands->Tasks[1] = Right;
	const bool bShowsHose = bHose && !bBreathes;
	Mouthpiece->SetVisibility(bShowsHose);
	if (bShowsHose)
	{
		FVector Fist = Right.At;
		Who->Hands->GetFist(false, Fist);
		Mouthpiece->SetWorldLocationAndRotation(Fist + Who->GetControlRotation().RotateVector(FVector(5.0, -2.0, 2.0)), FRotator(0.0, Who->GetControlRotation().Yaw + 180.0, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
	}
}

// ------------------------------------------------------------------ Lena
void ATDMissionSump::Poses(UAnimSequence* Loop, float Rate)
{
	if (Diver == nullptr || Loop == nullptr || Posed.Get() == Loop || Diver->GetHuman() == nullptr) { return; }
	Posed = Loop;
	Diver->GetHuman()->Play(Loop, Rate, 0.8f, FMath::FRand());
}

void ATDMissionSump::PlacesDiver(const FVector& Chest, const FRotator& Turn, float Speed)
{
	if (Diver == nullptr) { return; }
	const float Share = Speed > 0.f && !Diver->IsHidden() ? 1.f - FMath::Exp(-Speed * GetWorld()->GetDeltaSeconds()) : 1.f;
	DiverAt = FMath::Lerp(DiverAt, Chest, Share);
	DiverTurn = FQuat::Slerp(DiverTurn, Turn.Quaternion(), Share);
	const FQuat Q = GetActorQuat() * DiverTurn;
	// a person's loops lie 90 cm under the middle of the actor; those of the water have their origin in her chest
	Diver->SetActorLocationAndRotation(Here(DiverAt) + Q.RotateVector(FVector(0.0, 0.0, 90.0)), Q, false, nullptr, ETeleportType::TeleportPhysics);
}

FVector ATDMissionSump::OnTheLine(double S) const
{
	const double L = String->Nearest(Rock->At(S), 0.0, String->Length());
	return To(String->At(L)) + To(Rock->Right(S)) * 0.07 + To(Rock->Up(S)) * 0.16;
}

void ATDMissionSump::Dresses()
{
	if (bDressed) { return; }
	for (const ATDPerson* P : {Lena.Get(), Diver.Get()}) { if (P != nullptr && (P->GetHuman() == nullptr || !P->GetHuman()->IsDressed())) { return; } }
	bDressed = true;
	const auto Cloth = [](const TCHAR* Name) { return LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Characters/Lena/Kit/%s.%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet); };
	const auto Thing = [](const TCHAR* Of, const TCHAR* Name) { return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Props/%s/SM_%s_%s.SM_%s_%s"), Of, Of, Name, Of, Name), nullptr, LOAD_NoWarn | LOAD_Quiet); };
	const FName Head(TEXT("head"));
	if (Lena != nullptr)
	{
		Lena->GetHuman()->Also(TEXT("DiveLoop"), Cloth(TEXT("SKM_Lena_LoopDown")));
		Lena->GetHuman()->Hang(TEXT("DiveHelmet"), Thing(TEXT("Sump42"), TEXT("Dive_Helmet")), Head);
	}
	if (Diver != nullptr)
	{
		UTDHumanComponent* Her = Diver->GetHuman();
		Her->Also(TEXT("DiveFins"), Cloth(TEXT("SKM_Lena_Fins")));
		Her->Also(TEXT("DiveLoop"), Cloth(TEXT("SKM_Lena_LoopIn")));
		Her->Hang(TEXT("DiveHelmet"), Thing(TEXT("Sump42"), TEXT("Dive_Helmet")), Head);
		if (UStaticMeshComponent* Mask = Her->Hang(TEXT("DiveMask"), Thing(TEXT("Sump42"), TEXT("Dive_Mask")), Head))
		{
			const int32 I = Mask->GetMaterialIndex(TEXT("Glass"));
			HerPane = I != INDEX_NONE ? Mask->CreateDynamicMaterialInstance(I) : nullptr;
		}
		Her->Hang(TEXT("DiveBottle"), Thing(TEXT("Supplies41"), TEXT("Small")), TEXT("spine_03"), FTransform(FRotator(2.52, 9.28, 180.0), FVector(-16.04, -3.19, -17.35)));
		HerReel = Her->Hang(TEXT("DiveReel"), Thing(TEXT("Supplies41"), TEXT("Reel")), TEXT("hand_r"), FTransform(FRotator(-1.58, 1.81, 78.99), FVector(-20.03, -0.54, 0.57)));
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2: dressed"));
}

void ATDMissionSump::TickDiver(float DeltaSeconds, const ATDCharacter* Who)
{
	Dresses();
	// on the bank she goes to the water's edge, and kneels down there
	if (LastStep == EStep::Breath && Lena != nullptr && !bKnelt && FVector::Dist2D(Lena->GetActorLocation(), Here(LenaKneels)) < 32.0)
	{
		bKnelt = true;
		Lena->Stay();
		if (Kneels != nullptr) { Stands(Lena, LenaKneels, LenaKneelsYaw); Lena->GetHuman()->Play(Kneels, 1.f, 1.1f); }
	}
	if (Diver == nullptr) { return; }
	const double Sight = Sees(), Mine = He->In();
	const FVector Eye = Local(Who->GetPawnViewLocation());
	const auto Towards = [](const FVector& From, const FVector& At) { return FRotator(0.0, (At - From).Rotation().Yaw, 0.0); };
	bool bThere = bDiver;
	if (LastStep == EStep::Line || LastStep == EStep::End || LastStep == EStep::Brown)
	{
		// ahead of him, no further than he can see her; at the end of her old line she waits
		const double Ends = LastStep == EStep::Brown || bDiverGoes ? 400.0 : HerEnd42 + 1.4;
		const double Goal = FMath::Min(Ends, FMath::Max(DiverS, Mine + (LastStep == EStep::Brown ? 6.5 : 5.2)));
		const double Fast = FMath::Clamp(0.55 * (Goal - DiverS), 0.0, LastStep == EStep::Brown ? 0.75 : 0.66);
		DiverV = FMath::FInterpTo(DiverV, bDiver ? Fast : 0.0, static_cast<double>(DeltaSeconds), 1.4);
		DiverS = FMath::Min(DiverS + DiverV * DeltaSeconds, Rock->Length() - 1.0);
		if (LastStep == EStep::End && !bDiverGoes)
		{
			// she comes back to him, upright, with a slate
			const FVector Chest = Eye + To(Rock->Along(Mine)).GetSafeNormal2D() * 1.06 + FVector(0.0, 0.0, -0.43 + 0.02 * FMath::Sin(Bob * 0.9f));
			PlacesDiver(Chest, Towards(Chest, Eye), 1.7f);
			Poses(Facing);
		}
		else
		{
			PlacesDiver(OnTheLine(DiverS) + FVector(0.0, 0.0, 0.015 * FMath::Sin(Bob * 0.7f)), To(Rock->Along(DiverS)).Rotation(), 2.6f);
			Poses(DiverV > 0.12 ? Fins : Glides);
		}
		bThere = bDiver && Sight > 0.7;
		Laid = FMath::Max(Laid, String->Nearest(Rock->At(DiverS), 0.0, String->Length()));
	}
	else if (LastStep == EStep::Slot || (LastStep == EStep::Fin && !In.bMeets))
	{
		// her right hand flat against the roof
		DiverS = A42::MeetsAt;
		Laid = String->Length();
		const double S = DiverS + 0.35;
		PlacesDiver(To(Rock->Place(S, -0.38, Rock->High(S) - 0.44)) + FVector(0.0, 0.0, 0.012 * FMath::Sin(Bob * 0.6f)), FRotator(0.0, To(Rock->Along(S)).Rotation().Yaw, 0.0));
		Poses(Trouble);
		bThere = Mine > DiverS - 4.0;
	}
	else if (LastStep == EStep::Fin || LastStep == EStep::Share)
	{
		const FVector Chest = Eye + To(Rock->Along(DiverS)).GetSafeNormal2D() * 0.56 + FVector(0.0, 0.0, -0.43 + 0.012 * FMath::Sin(Bob * 0.8f));
		PlacesDiver(Chest, Towards(Chest, Eye), 2.2f);
		Poses(Facing);
		bThere = true;
	}
	else if (LastStep == EStep::Lost) { bThere = false; }
	else if (LastStep == EStep::Up)
	{
		DiverS = FMath::Max(Mine - 1.9, 187.0);
		PlacesDiver(OnTheLine(DiverS), To(Rock->Along(DiverS)).Rotation(), 4.f);
		Poses(Fins);
		bThere = Sight > 1.2;
	}
	else if (LastStep >= EStep::Air)
	{
		const FVector Out = To(Rock->Along(226.0)).GetSafeNormal2D(), Aside(-Out.Y, Out.X, 0.0);
		const FVector Chest = FVector(Outside42.X, Outside42.Y, -0.12 + 0.02 * FMath::Sin(Bob * 1.05f + 0.7f)) - Aside * 0.95 + Out * 0.80;
		PlacesDiver(Chest, Towards(Chest, Eye), 1.5f);
		Poses(Floats);
		bThere = true;
	}
	if (Diver->IsHidden() == bThere) { Shown(Diver, bThere); }
	UTDHumanComponent* Her = Diver->GetHuman();
	if (Her != nullptr) { Her->bUnderWater = LastStep < EStep::Air; }
	// the light of her lamps, where she looks
	FVector Face;
	FRotator Seen;
	const bool bShines = bThere && Her != nullptr && Her->GetFacing(0.f, 0.f, 0.f, Face, Seen);
	HerLamp->SetVisibility(bShines);
	if (bShines) { HerLamp->SetWorldLocationAndRotation(Face - Seen.Vector() * 9.0 + FRotationMatrix(Seen).GetUnitAxis(EAxis::Z) * 13.0, (-Seen.Vector()).Rotation()); }
	if (Slate != nullptr)
	{
		const bool bSlate = SlateShows > 0 && bThere && LastStep == EStep::End;
		if (Slate->IsHidden() == bSlate)
		{
			Shown(Slate, bSlate);
			if (HerReel != nullptr) { HerReel->SetVisibility(!bSlate); }
		}
		if (bSlate)
		{
			// in her right hand, turned to his lamp
			const FVector F = DiverTurn.GetForwardVector(), R = DiverTurn.GetRightVector();
			const FVector At = DiverAt + F * 0.41 + R * 0.02 + FVector(0.0, 0.0, 0.30);
			Slate->SetActorLocationAndRotation(Here(At), FRotator(9.0, GetActorRotation().Yaw + (Eye - At).Rotation().Yaw, 2.0 * FMath::Sin(Bob * 0.7f)), false, nullptr, ETeleportType::TeleportPhysics);
		}
	}
}

// ------------------------------------------------------------------ the string
void ATDMissionSump::TickString(float DeltaSeconds)
{
	if ((StringIn -= DeltaSeconds) > 0.f) { return; }
	StringIn = 0.06f;
	const double Mine = String->Nearest(He->Body(), 0.0, String->Length()), Sight = IsUnder() ? FMath::Clamp(Sees() + 1.0, 2.0, 14.0) : 5.0;
	const double From = FMath::Max(0.0, Mine - Sight), End = FMath::Min(FMath::Max(Laid, String->TieAt(8)), Mine + Sight), Hers = String->TieAt(8);
	TArray<FTransform> Old, New, Reel;
	const auto Runs = [this](double A, double B, TArray<FTransform>& Out)
	{
		if (B - A < 0.02) { return; }
		TArray<FVector> Points;
		const int32 N = FMath::Max(1, FMath::CeilToInt32((B - A) / 0.22));
		for (int32 I = 0; I <= N; ++I) { Points.Add(Here(To(String->At(A + (B - A) * I / N)))); }
		TDRopeVisual::AddRope(Points, 0.32, Out);
		for (double K = FMath::CeilToDouble(A / S42::Guideline::KnotEvery) * S42::Guideline::KnotEvery; K <= B; K += S42::Guideline::KnotEvery)
		{
			const FVector P = Here(To(String->At(K))), D = GetActorTransform().TransformVectorNoScale(To(String->Direction(K)));
			TDRopeVisual::AddRope({P - D * 0.8, P + D * 0.8}, 0.8, Out);
		}
		for (int32 I = 0; I < String->Ties(); ++I)
		{
			if (String->TieAt(I) < A || String->TieAt(I) > B) { continue; }
			// twice round the nose of rock
			const FVector C = Here(To(String->Corner(I)));
			TArray<FVector> Ring;
			for (int32 K = 0; K <= 18; ++K) { const double Q = K * 2.0 * PI / 9.0; Ring.Add(C + FVector(3.6 * FMath::Cos(Q), 3.6 * FMath::Sin(Q), 0.5 * K / 9.0)); }
			TDRopeVisual::AddRope(Ring, 0.32, Out);
		}
	};
	const auto Whole = [&](double A, double B, TArray<FTransform>& Out)
	{
		if (!String->IsBroken()) { Runs(A, B, Out); return; }
		Runs(A, FMath::Min(B, String->BrokenFrom()), Out);
		Runs(FMath::Max(A, String->BrokenTo()), B, Out);
	};
	Whole(From, FMath::Min(End, Hers), Old);
	Whole(FMath::Max(From, Hers), End, New);
	if (He->HasReel() && BoundTo.IsValid()) { TDRopeVisual::AddRope({Here(To(He->ReelAt())), BoundTo->GetPawnViewLocation() + BoundTo->GetControlRotation().RotateVector(FVector(36.0, 15.0, -20.0))}, 0.30, Reel); }
	TDRopeVisual::Show(OldLine, Old);
	TDRopeVisual::Show(NewLine, New);
	TDRopeVisual::Show(ReelLine, Reel);
}

// ------------------------------------------------------------------ the water
void ATDMissionSump::TickWater(float DeltaSeconds, ATDCharacter* Who)
{
	const bool bUnder = IsUnder();
	if (static_cast<bool>(Under->bEnabled) != bUnder)
	{
		Under->bEnabled = bUnder;
		for (const TObjectPtr<AActor>& A : OnlyDry) { Shown(A, !bUnder); }
		Shown(Motes, bUnder);
	}
	const bool bLamp = IsLampOn42(Who);
	In.bLamp = bLamp;
	Lit = FMath::FInterpTo(Lit, bLamp ? 1.f : 0.f, DeltaSeconds, bLamp ? 30.f : 14.f);
	Small->SetVisibility(bUnder);
	EyesEV = bUnder ? FMath::FInterpTo(EyesEV, bLamp ? LampEV : DarkEV, DeltaSeconds, bLamp ? 5.f : 0.75f) : LampEV;
	const double Sight = Body == EBody::Kneels || Body == EBody::Rises ? 6.0 : Sees();
	if (HerPane != nullptr) { HerPane->SetScalarParameterValue(TEXT("Reach"), bUnder ? static_cast<float>(FMath::Max(Sight * 100.0, 5.0)) : 100000.f); }      // glass is drawn after the mud, so it has to fade by itself
	if (!bUnder) { return; }
	Under->Settings.AutoExposureMinBrightness = Under->Settings.AutoExposureMaxBrightness = EyesEV;
	const float Mud = static_cast<float>(FMath::Clamp(1.0 - (Sight - 0.3) / 2.2, 0.0, 1.0));
	const double Bad = Air.Bad();
	const FLinearColor Shows = Bad < 0.35 ? FLinearColor(0.10f, 1.f, 0.30f) : Bad < 0.75 ? FLinearColor(1.f, 0.50f, 0.05f) : FMath::Fmod(Bob, 0.5f) < 0.3f ? FLinearColor(1.f, 0.05f, 0.02f) : FLinearColor(0.12f, 0.005f, 0.002f);
	const FVector Eye = Who->GetPawnViewLocation();
	const FRotator Looks = Who->GetControlRotation();
	Small->SetWorldLocation(Eye + Looks.RotateVector(FVector(6.0, -9.0, -7.0)));
	Small->SetLightColor(Shows);
	Small->SetIntensity(1.3f);
	if (Look != nullptr)
	{
		Look->SetScalarParameterValue(TEXT("Sight"), static_cast<float>(FMath::Max(Sight * 100.0, 0.0)));
		Look->SetScalarParameterValue(TEXT("Mud"), Mud);
		Look->SetScalarParameterValue(TEXT("Lamp"), Lit);
			Look->SetVectorParameterValue(TEXT("Small"), Shows);
		Look->SetVectorParameterValue(TEXT("Drift"), FLinearColor(GetActorTransform().TransformVectorNoScale(To(Rock->Along(He->In()))) * S42::Current(SincePumps, SinceBack) * 100.0));
	}
	if (Motes != nullptr) { Motes->SetActorLocation(Eye); }
	if (MotesLook != nullptr) { MotesLook->SetScalarParameterValue(TEXT("Lamp"), Lit); MotesLook->SetScalarParameterValue(TEXT("Mud"), Mud); }
}

void ATDMissionSump::TickSounds(float DeltaSeconds)
{
	const ATDCharacter* Who = BoundTo.Get();
	if (Who == nullptr) { return; }
	const bool bUnder = IsUnder(), bLake = Body == EBody::Floats || (Body == EBody::Surfaces && !bUnder), bBank = !bLake && !bUnder;
	const float Loud = DarkFor >= 0.f ? 0.25f : 1.f;
	const FVector Eye = Who->GetPawnViewLocation();
	const double Mine = He->In();
	Loop(TEXT("River"), Here(FVector(1.2, 1.4, 0.0)), Loud * (bBank ? 0.8f : bUnder && Mine < 14.0 ? 0.25f * static_cast<float>(1.0 - Mine / 14.0) : 0.f));
	Loop(TEXT("Deep"), Eye, bUnder ? 0.7f : 0.f);
	const float Pumps = SincePumps < 0.0 ? 0.f : static_cast<float>(FMath::Clamp(SincePumps / 3.0, 0.0, 1.0) * FMath::Clamp((26.0 - SincePumps) / 2.5, 0.0, 1.0));
	Loop(TEXT("Pumps"), Eye, bUnder ? 0.8f * Pumps : 0.f, 0.90f + 0.10f * Pumps);
	const double Flow = S42::Current(SincePumps, SinceBack);
	Loop(TEXT("Rush"), Eye, bUnder ? static_cast<float>(FMath::Clamp((FMath::Abs(Flow) - 0.06) / 0.3, 0.0, 1.0)) * 0.85f : 0.f, Flow < 0.0 ? 0.88f : 1.f);
	const float Slides = Body == EBody::Swims && He->Holds() && !He->IsPassing() ? FMath::Clamp(static_cast<float>(TD::Rope::Length(He->Moves())) / 0.45f, 0.f, 1.f) : 0.f;
	Loop(TEXT("Slide"), Here(To(He->HandIs())), 0.55f * Slides, 0.8f + 0.35f * Slides);
	const float Pays = Body == EBody::Swims && He->HasReel() ? FMath::Clamp(static_cast<float>(TD::Rope::Length(He->Moves())) / 0.3f, 0.f, 1.f) : 0.f;
	Loop(TEXT("ReelOut"), Eye, 0.6f * Pays, 0.8f + 0.4f * Pays);
	Loop(TEXT("Lake"), Eye, bLake ? 0.9f : 0.f);
	Loop(TEXT("Pipe"), Here(Outside42 + To(Rock->Along(226.0)) * 34.0), bLake ? 0.8f : 0.f);

	// steel against rock: somebody who does not get on
	if ((LastStep == EStep::Slot && Mine > 170.0) || (LastStep == EStep::Fin && !In.bMeets))
	{
		if ((KnockIn -= DeltaSeconds) <= 0.f)
		{
			KnockIn = FMath::FRandRange(2.2f, 5.0f);
			const float Close = static_cast<float>(FMath::Clamp(1.0 - (A42::MeetsAt - Mine) / 18.0, 0.15, 1.0));
			Sound(*FString::Printf(TEXT("Knocking_%d"), FMath::RandRange(1, 3)), Here(To(Rock->At(FMath::Min(A42::MeetsAt, Mine + 3.0)))), 0.9f * Close, FMath::FRandRange(0.96f, 1.03f));
		}
	}
	// she breathes out of his bottle, and what she breathes goes up to the roof
	if (bBreathes && LastStep <= EStep::Up && (RegIn -= DeltaSeconds) <= 0.f)
	{
		RegIn = LastStep == EStep::Up ? 6.4f : 4.6f;
		const FVector At = Diver != nullptr && LastStep != EStep::Lost ? Diver->GetActorLocation() : Eye - Who->GetControlRotation().Vector() * 110.0;
		Sound(*FString::Printf(TEXT("Reg_%d"), FMath::RandRange(1, 3)), At, 0.85f, FMath::FRandRange(0.94f, 1.05f));
	}
	if (Squeezes > 0 && (SqueezeIn -= DeltaSeconds) <= 0.f)
	{
		--Squeezes;
		SqueezeIn = 0.58f;
		Sound(bTugs ? TEXT("Tug") : TEXT("Squeeze"), Eye, 0.95f, FMath::FRandRange(0.97f, 1.03f));
		Rumble(0.65f, 0.16f);
		Nudged = 1.f;
	}
}

// Eleven millimetres long, white, without eyes. They go a hand's breadth, stop, and go on.
void ATDMissionSump::TickShrimps()
{
	if (Body != EBody::Kneels && Body != EBody::Rises) { return; }
	for (int32 I = 0; I < Shrimps.Num() && I < ShrimpHomes.Num(); ++I)
	{
		if (Shrimps[I] == nullptr) { continue; }
		const double T = 0.33 * Bob + 2.1 * I, Goes = T + 0.5 * FMath::Sin(2.0 * T);
		const FVector P = ShrimpHomes[I] + FVector(6.0 * FMath::Sin(0.9 * Goes + I), 4.5 * FMath::Cos(0.7 * Goes + 1.7 * I), 0.35 + 0.12 * FMath::Abs(FMath::Sin(9.0 * Goes)));
		const FVector Was = Shrimps[I]->GetActorLocation();
		const FVector Way = (P - Was) * FVector(1.0, 1.0, 0.0);
		Shrimps[I]->SetActorLocationAndRotation(P, Way.Size() > 0.004 ? FRotator(0.0, Way.Rotation().Yaw, 0.0) : Shrimps[I]->GetActorRotation(), false, nullptr, ETeleportType::TeleportPhysics);
	}
}

// ------------------------------------------------------------------ spots
void ATDMissionSump::OpenSpots()
{
	const bool bOnFeet = Body == EBody::Stands && DarkFor < 0.f;
	Open(StoneSpot, bStone && !In.bPlaced && bOnFeet);
	Open(EdgeSpot, bEdge && bOnFeet);
	Open(WaterSpot, bWater && bOnFeet && !In.bWet);
}

void ATDMissionSump::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	if (Spot == StoneSpot)
	{
		In.bPlaced = true;
		Shown(CampLamp, true);
		if (CampLight != nullptr) { CampLight->GetLightComponent()->SetIntensity(CampCandela); CampLight->GetLightComponent()->SetVisibility(true); }
		Sound(TEXT("LampDown"), Spot->GetActorLocation(), 0.9f);
	}
	else if (Spot == EdgeSpot) { bEdge = false; Becomes(EBody::Kneels, Who); Sound(TEXT("FaceIn"), Here(FaceIn42), 0.7f); }
	else if (Spot == WaterSpot)
	{
		bWater = false;
		He->Put(0.7, -0.5, 0.0, false);
		Becomes(EBody::Enters, Who);
		Sound(TEXT("GoIn"), Here(FVector(0.8, -0.3, 0.0)), 1.f);
	}
}

// ------------------------------------------------------------------ cues
void ATDMissionSump::Act(const A42::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A42::CueKind::Say:
	case A42::CueKind::There: Says(Who, Text, false); break;
	case A42::CueKind::Radio: Says(Who, Text, true); break;
	case A42::CueKind::Prompt:
	{
		FString Line = Text;
		if (Line.RemoveFromStart(TEXT("is "))) { Line = Line == TEXT("Light") ? TEXT("That's the light") : FString::Printf(TEXT("That's the %s"), *Line.ToLower()); }
		Prompts(Who, Keyed42(Line, false), Keyed42(Line, true));
		break;
	}
	case A42::CueKind::Stone: bStone = true; break;
	case A42::CueKind::Suit:
		Fade(0.f, 1.f, 1.4f, true);
		DarkFor = 4.6f;
		SuitIn = 1.5f;
		break;
	case A42::CueKind::Ask: bTouches = true; if (Body != EBody::Stands) { BodyYaw = Who->GetControlRotation().Yaw; } break;
	case A42::CueKind::Knocks: Sound(TEXT("Knocks"), Who->GetPawnViewLocation() - FRotator(0.0, BodyYaw, 0.0).Vector() * 45.0, 1.f); Nudged = 1.f; break;
	case A42::CueKind::Shut: Fade(0.f, 0.985f, 0.5f, true); break;
	case A42::CueKind::Opens: Fade(0.985f, 0.f, 0.8f, false); bTouches = false; break;
	case A42::CueKind::Edge: bEdge = true; break;
	case A42::CueKind::Lifts: In.bKneels = false; Becomes(EBody::Rises, Who); Sound(TEXT("FaceOut"), Here(FaceIn42), 0.8f); break;
	case A42::CueKind::Squeeze: Squeezes = Cue.Count; SqueezeIn = 0.f; bTugs = false; break;
	case A42::CueKind::Tug: Squeezes = Cue.Count; SqueezeIn = 0.f; bTugs = true; break;
	case A42::CueKind::Goes:
		if (LastStep == EStep::End) { bDiverGoes = true; SlateShows = 0; break; }
		bDiver = true;
		DiverS = 1.4;
		DiverV = 0.3;
		DiverAt = FVector(0.75, 0.10, -0.12);
		DiverTurn = FRotator(-14.0, 0.0, 0.0).Quaternion();
		Laid = String->TieAt(8);
		Shown(Lena, false);
		Sound(TEXT("SheGoes"), Here(FVector(1.0, -0.2, 0.0)), 0.9f);
		break;
	case A42::CueKind::Water: bWater = true; break;
	case A42::CueKind::Slate:
		SlateShows = Text.IsEmpty() ? 0 : Text == TEXT("ours") ? 2 : 1;
		if (Slate != nullptr && SlateShows > 0)
		{
			UStaticMeshComponent* M = Slate->FindComponentByClass<UStaticMeshComponent>();
			const int32 I = M != nullptr ? M->GetMaterialIndex(TEXT("Writing")) : INDEX_NONE;
			UMaterialInterface* Says_ = LoadObject<UMaterialInterface>(nullptr, SlateShows == 2 ? TEXT("/Game/TheDrop/Props/Sump42/MI_Sump42_Slate_Ours.MI_Sump42_Slate_Ours") : TEXT("/Game/TheDrop/Props/Sump42/MI_Sump42_Slate_Ends.MI_Sump42_Slate_Ends"), nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (I != INDEX_NONE && Says_ != nullptr) { M->SetMaterial(I, Says_); }
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2: the slate says %s"), *Text);
		}
		break;
	case A42::CueKind::Hum: SincePumps = 0.0; if (SinceMud < 0.0) { MudIn = 3.5f; } break;
	case A42::CueKind::Back: SinceBack = 0.0; break;
	case A42::CueKind::Hose: bHose = true; Sound(TEXT("HoseOut"), Who->GetPawnViewLocation(), 0.9f); break;
	case A42::CueKind::Breathes:
		bHose = true;
		bBreathes = true;
		bTouches = false;
		RegIn = 0.2f;
		if (Diver != nullptr && Diver->GetHuman() != nullptr)
		{
			Diver->GetHuman()->Also(TEXT("DiveLoop"), nullptr);
			Diver->GetHuman()->Hang(TEXT("DiveReg"), LoadObject<UStaticMesh>(nullptr, TEXT("/Game/TheDrop/Props/Sump42/SM_Sump42_Dive_Reg.SM_Sump42_Dive_Reg"), nullptr, LOAD_NoWarn | LOAD_Quiet), TEXT("head"));
		}
		break;
	case A42::CueKind::Falls:
	{
		// what her bubbles have loosened has come down on the line, just ahead of them
		const double A = String->Nearest(Rock->Place(185.6, -0.9, 0.1), 0.0, String->Length()), B = String->Nearest(Rock->Place(193.2, -1.0, 0.2), 0.0, String->Length());
		String->Break(A, B);
		He->Loses();
		FallsFor = 7.f;
		Shakes = 3.f;
		Sound(TEXT("Fall"), Who->GetPawnViewLocation() + Who->GetControlRotation().Vector() * 180.0, 1.f);
		Sound(TEXT("Slack"), Who->GetPawnViewLocation(), 0.8f);
		Rumble(1.f, 1.2f);
		break;
	}
	case A42::CueKind::Ties: TieIn = 2.9f; Sound(TEXT("TieReel"), Who->GetPawnViewLocation(), 0.9f); if (Body == EBody::Hangs) { Becomes(EBody::Swims, Who); } break;
	case A42::CueKind::Pulls:
	{
		// she turns him by the leg towards where the other end is
		Sound(TEXT("PullLeg"), Who->GetPawnViewLocation() - FVector(0.0, 0.0, 60.0), 1.f);
		Rumble(0.7f, 0.3f);
		Nudged = 1.6f;
		const FVector There = To(String->At(String->BrokenTo())) - To(He->Body());
		PullYaw = static_cast<float>(0.8 * FRotator::NormalizeAxis(GetActorRotation().Yaw + There.Rotation().Yaw - Who->GetControlRotation().Yaw));
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2: she pulls at his leg; the other end is %.1f m away"), There.Size());
		break;
	}
	case A42::CueKind::Again:
		Fade(0.f, 1.f, 0.5f, true);
		DarkFor = 2.2f;
		break;
	case A42::CueKind::Head: Becomes(EBody::Surfaces, Who); break;
	case A42::CueKind::Done:
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(TEXT("M42_Through")); }
		Ends(Who, TEXT("THE SUMP\n240 METRES, ONE HAND ON A STRING"));
		break;
	}
}

void ATDMissionSump::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	for (double* T : {&SincePumps, &SinceMud, &SinceBack}) { if (*T >= 0.0) { *T += DeltaSeconds; } }
	if (MudIn > 0.f && (MudIn -= DeltaSeconds) <= 0.f) { SinceMud = 0.0; Sound(TEXT("Mud"), Who->GetPawnViewLocation() + Who->GetControlRotation().Vector() * 200.0, 1.f); }
	FallsFor = FMath::Max(-1.f, FallsFor - DeltaSeconds);
	TouchFor = FMath::Max(-1.f, TouchFor - DeltaSeconds);
	if (SuitIn > 0.f && (SuitIn -= DeltaSeconds) <= 0.f) { PutsOn(true); BodyYaw = Who->GetControlRotation().Yaw; Sound(TEXT("Suit"), Who->GetPawnViewLocation(), 0.9f); }
	if (DarkFor >= 0.f)
	{
		const float Was = DarkFor;
		DarkFor -= DeltaSeconds;
		// too long without it: he comes to where he had it last
		if (Was >= 1.2f && DarkFor < 1.2f && Body == EBody::Swims)
		{
			const S42::Vec3 P = String->At(LastHand);
			const double S = Rock->Near(P, He->In());
			const S42::Vec3 D = P - Rock->At(S);
			He->Put(S, TD::Rope::Dot(D, Rock->Right(S)) + (He->IsRightOfIt() ? 0.3 : -0.3), TD::Rope::Dot(D, Rock->Up(S)) - 0.05, true);
			Air.Put(0.5);
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2: he comes to at %.1f m with his hand on it"), S);
		}
		if (DarkFor < 0.f) { DarkFor = -1.f; Fade(1.f, 0.f, 1.4f, false); }
	}
	ReadKeys(Who);
	// what the key he uses things with means when nothing is in front of him
	const bool bMine = bTouches || IsUnder();
	if (bMine && !Who->Interaction->IsHoldingInteract())
	{
		TWeakObjectPtr<ATDMissionSump> Self(this);
		Who->Interaction->SetFallbackInteract([Self]() { if (!Self.IsValid()) { return false; } Self->bPressed = true; Self->bDown = true; return true; }, [Self]() { if (Self.IsValid()) { Self->bDown = false; } });
	}
	else if (!bMine) { Who->Interaction->ClearFallbackInteract(); bDown = false; }

	In.Hand = EThing::None;
	In.bGives = false;
	if (Keys.bUse && DarkFor < 0.f)
	{
		if (bHose && !bBreathes)
		{
			const FVector ToHer = Diver != nullptr ? Diver->GetActorLocation() - Who->GetPawnViewLocation() : Who->GetControlRotation().Vector();
			if (FVector::DotProduct(ToHer.GetSafeNormal2D(), Who->GetControlRotation().Vector().GetSafeNormal2D()) > 0.6 || ToHer.Size2D() < 30.0) { In.bGives = true; }
		}
		else if (bTouches && !(LastStep == EStep::Lost && (He->HasReel() || TieIn > 0.f))) { Reaches(Who); }
	}
	if (Keys.bClip && Body == EBody::Hangs && He->Holds()) { S42::Wants W; W.bClip = true; for (const S42::Felt& F : He->Tick(0.001, W, Sees(), 0.0)) { Feels(F, Who); } }

	TickSwim(DeltaSeconds, Who);
	TickBody(DeltaSeconds, Who);
	TickLoop(DeltaSeconds, Who);
	TickDiver(DeltaSeconds, Who);
	TickWorn(DeltaSeconds, Who);
	TickHands(Who);
	TickString(DeltaSeconds);
	TickWater(DeltaSeconds, Who);
	TickSounds(DeltaSeconds);
	TickShrimps();

	In.In = He->In();
	In.Sight = IsUnder() ? Sees() : 9.0;
	In.bHolds = He->Holds();
	In.bClipped = He->IsClipped();
	In.bAtTie = He->AtTie();
	In.bSpoken = IsSpoken(Who);
	In.bBusy = IsBusy(Who) || DarkFor >= 0.f || SlateShows > 0;
	for (const A42::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	In.bFound = false;
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		if (LastStep == EStep::Breath)
		{
			bTouches = false;
			if (Lena != nullptr) { if (Lena->GetHuman() != nullptr && Lena->GetHuman()->CanWalk()) { Lena->GoTo(Here(LenaKneels)); } else { Stands(Lena, LenaKneels, LenaKneelsYaw); } }
		}
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.2 step: %s; %s"), UTF8_TO_TCHAR(A42::StepName(LastStep)), *Tells());
	}
	OpenSpots();
}

// ------------------------------------------------------------------ TD_M42
FString ATDMissionSump::Tells() const
{
	return FString::Printf(TEXT("step %s, body %d, eyes %.2f, %.1f m in, hand %s%.1f, sight %.2f, current %.2f, lamp %s, breath %.0f a minute, %.2f bad, she at %.1f, astray %.0f s, wrong %d"), UTF8_TO_TCHAR(A42::StepName(Logic.GetStep())),
		static_cast<int32>(Body), EyeZ, He->In(), He->Holds() ? TEXT("on it at ") : TEXT("off it, last "), LastHand, Sees(), S42::Current(SincePumps, SinceBack), In.bLamp ? TEXT("on") : TEXT("off"), Air.Breaths(), Air.Bad(), DiverS, Logic.GetAstray(),
		Logic.GetWrong());
}

bool ATDMissionSump::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep Next = A42::StepFromName(TCHAR_TO_UTF8(*Name));
	if (Next == EStep::Done) { return false; }
	const bool bPut = Next > EStep::Lamp, bWet = Next > EStep::Line;
	bStone = Next >= EStep::Lamp;
	In.bPlaced = bPut;
	Shown(CampLamp, bPut);
	if (CampLight != nullptr) { CampLight->GetLightComponent()->SetIntensity(CampCandela); CampLight->GetLightComponent()->SetVisibility(bPut); }
	PutsOn(Next > EStep::Check);
	bTouches = bHose = bBreathes = bEdge = bWater = bDiver = bDiverGoes = false;
	SlateShows = 0;
	In.bKneels = In.bMeets = In.bFound = In.bUp = false;
	In.bWet = bWet;
	String->Mend();
	SincePumps = SinceBack = SinceMud = -1.0;
	MudIn = -1.f;
	Air.Put(0.2);
	Laid = String->TieAt(8);
	Shown(Lena, !bWet);
	if (Lena != nullptr && Next >= EStep::Breath) { Stands(Lena, LenaKneels, LenaKneelsYaw); }
	if (!bWet)
	{
		if (Body != EBody::Stands) { Becomes(EBody::Stands, Who); }
		Goes(Who, Next >= EStep::Breath ? EdgeAt + FVector(-0.5, 0.0, 0.03) : StartAt, FVector(1.5, 0.0, 0.3));
	}
	else
	{
		static const double At42[] = {0.0, 0.0, 0.0, 0.0, 0.0, A42::EndsAt - 0.4, A42::BrownFrom, A42::SlotFrom - 1.2, A42::SlotTo + 0.2, A42::MeetsAt - 0.9, A42::MeetsAt - 0.9, 195.0, 227.0};
		const double S = At42[static_cast<int32>(Next)];
		const S42::Vec3 P = String->At(String->Nearest(Rock->At(S), 0.0, String->Length()));
		const double U = TD::Rope::Dot(P - Rock->At(S), Rock->Right(S)), V = TD::Rope::Dot(P - Rock->At(S), Rock->Up(S));
		He->TakeReel();
		He->Put(S, U + (U < 0.2 ? 0.3 : -0.3), V - 0.05, Next != EStep::Lost);
		LastHand = He->Hand();
		bDiver = true;
		bDiverGoes = Next >= EStep::Brown;
		DiverS = Next >= EStep::Slot ? A42::MeetsAt : S + 2.0;
		if (Next > EStep::Brown) { SinceMud = 99.0; Laid = String->Length(); if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); } }
		if (Next >= EStep::Share) { In.bMeets = true; }
		if (Next >= EStep::Lost)
		{
			bHose = bBreathes = true;
			RegIn = 1.f;
			String->Break(String->Nearest(Rock->Place(185.6, -0.9, 0.1), 0.0, String->Length()), String->Nearest(Rock->Place(193.2, -1.0, 0.2), 0.0, String->Length()));
		}
		Becomes(Next == EStep::Share || Next == EStep::Lost ? EBody::Hangs : Next == EStep::Air ? EBody::Floats : EBody::Swims, Who);
		if (Next == EStep::Air) { In.bUp = true; }
		if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(FRotator(0.0, GetActorRotation().Yaw + To(Rock->Along(S)).Rotation().Yaw, 0.0)); }
		BodyYaw = Who->GetControlRotation().Yaw;
	}
	for (const A42::Cue& C : Logic.GoTo(Next)) { Act(C, Who); }
	LastStep = Logic.GetStep();
	return true;
}

int32 ATDMissionSump::AutoFrom(const TArray<FString>& Words)
{
	(void)Words;
	Script = FKeys();
	static const int32 From42[] = {0, 5, 10, 20, 30, 40, 50, 60, 65, 70, 75, 80, 90};
	return From42[FMath::Min(static_cast<int32>(Logic.GetStep()), 12)];
}

void ATDMissionSump::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	// he swims all by himself, whatever else he looks at
	Script.Ahead = Script.Aside = 0.f;
	Script.bHeld = false;
	const auto LooksAlong = [&](double Off) { if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(FMath::RInterpTo(Mine->GetControlRotation(), FRotator(0.0, GetActorRotation().Yaw + To(Rock->Along(He->In())).Rotation().Yaw + Off, 0.0), DeltaSeconds, 3.f)); } };
	const bool bGoes = Body == EBody::Swims && (LastStep == EStep::Line || LastStep == EStep::End || LastStep == EStep::Brown || LastStep == EStep::Slot || LastStep == EStep::Fin || LastStep == EStep::Up);
	if (bGoes && DarkFor < 0.f)
	{
		if (AutoStage != 42 && AutoStage != 43) { LooksAlong(0.0); }
		Script.Ahead = LastStep == EStep::End && !bDiverGoes ? 0.f : 1.f;
		if (!He->Holds()) { Script.bUse = Sees() > 1.2 && FMath::Fmod(Bob, 1.f) < DeltaSeconds * 1.5f; Script.bHeld = Sees() <= 1.2; Script.Ahead = Sees() > 1.2 ? 1.f : 0.2f; }
		else if (He->AtTie() && !He->IsPassing()) { Script.bPast = true; }
		// the pillar: to the right until it lets him by
		AutoSide = FMath::Max(0.f, AutoSide - DeltaSeconds);
		if (LastStep == EStep::Slot && In.bStuck && !In.bAtTie && AutoSide <= 0.f && StuckFor > 2.f) { AutoSide = 13.f; }
		if (AutoSide > 0.f) { Script.Aside = AutoSide > 8.f ? 1.f : 0.15f; Script.Ahead = AutoSide > 8.f ? 0.2f : 1.f; }
	}
	if (LastStep == EStep::Lost && Body == EBody::Swims && He->HasReel() && !He->Holds())
	{
		LooksAlong(-8.0);
		Script.Ahead = 0.6f;
		Script.bHeld = true;
	}
	if (bTugs && Squeezes == 0 && LastStep == EStep::Brown && In.bHolds) { bTugs = false; Calls = 2; CallFor = 1.4f; }
	if (AutoWait > 0.f) { return; }

	const auto Hand = [&](EThing Which, const TCHAR* What) { AutoLook(Who, ThingAt(Which)); Script.bUse = true; UE_LOG(LogTemp, Display, TEXT("[TD m42] auto: %s"), What); };
	const auto LooksAt = [&](const FVector& M) { AutoLook(Who, Here(M)); };
	switch (AutoStage)
	{
	case 0: LooksAt(FVector(1.2, 0.0, 0.4)); AutoNext(3.f); break;
	case 1: AutoShot(TEXT("a wall with a puddle")); AutoNext(1.f); break;
	case 2: if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 50.0)); } AutoNext(2.f); break;
	case 3: AutoShot(TEXT("she says it is a door")); AutoNext(0.f); break;
	case 4: if (AutoUntil(LastStep >= EStep::Lamp, 90.f)) { AutoNext(1.f); } break;
	case 5: if (StoneSpot == nullptr || AutoWalk(Who, Local(StoneSpot->GetActorLocation()) * FVector(1.0, 1.0, 0.0) + FVector(-0.75, 0.15, 0.1), 35.0, 20.f)) { if (StoneSpot != nullptr) { AutoLook(Who, StoneSpot->GetActorLocation()); } AutoNext(1.f); } break;
	case 6: AutoDo(Who, StoneSpot, In.bPlaced, TEXT("puts the lamp down"), 1.5f); break;
	case 7: AutoShot(TEXT("whoever comes back swims at the smudge")); AutoNext(1.f); break;
	case 8: if (AutoUntil(LastStep >= EStep::Check, 40.f)) { AutoStage = 10; AutoClock = 0.f; } break;
	case 10: if (AutoUntil(bSuit && DarkFor < 0.f, 30.f)) { AutoLook(Who, ThingAt(EThing::Loop)); AutoNext(2.5f); } break;
	case 11: AutoShot(TEXT("what hangs on his chest")); AutoNext(0.5f); break;
	case 12:
		if (LastStep > EStep::Check) { AutoStage = 20; AutoClock = 0.f; break; }
		if (const EThing Wants = Logic.GetAsked(); Wants != EThing::None && bTouches && !In.bSpoken)
		{
			// once he is wrong
			const bool bWrong = Wants == EThing::Bottle && Logic.GetWrong() == 0;
			Hand(bWrong ? EThing::Reel : Wants == EThing::Lime ? EThing::Lamp : Wants, UTF8_TO_TCHAR(A42::ThingName(Wants)));
			if (Wants == EThing::Bottle && !bWrong && !Logic.AreEyesShut()) { AutoStage = 13; }
		}
		AutoWait = 1.4f;
		break;
	case 13: AutoShot(TEXT("left side, under the arm")); AutoStage = 12; AutoWait = 1.f; break;
	case 20: if (AutoUntil(bEdge, 40.f) && (EdgeSpot == nullptr || AutoWalk(Who, EdgeAt, 40.0, 20.f))) { if (EdgeSpot != nullptr) { AutoLook(Who, EdgeSpot->GetActorLocation()); } AutoNext(1.f); } break;
	case 21: AutoDo(Who, EdgeSpot, Body != EBody::Stands, TEXT("kneels down"), 8.f); break;
	case 22: AutoShot(TEXT("there is something living in there")); AutoNext(1.f); break;
	case 23: if (AutoUntil(LastStep >= EStep::Line, 120.f)) { AutoStage = 30; AutoClock = 0.f; } break;
	case 30: if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 40.0)); } AutoNext(3.f); break;
	case 31: AutoShot(TEXT("a rope that is lying down")); AutoNext(1.f); break;
	case 32: if (AutoUntil(bWater, 90.f) && (WaterSpot == nullptr || AutoWalk(Who, EdgeAt, 40.0, 14.f))) { if (WaterSpot != nullptr) { AutoLook(Who, WaterSpot->GetActorLocation()); } AutoNext(0.8f); } break;
	case 33: AutoDo(Who, WaterSpot, Body != EBody::Stands, TEXT("goes in"), 2.6f); break;
	case 34: AutoShot(TEXT("goes in")); AutoNext(1.f); break;
	case 35: if (AutoUntil(In.In > 8.0, 60.f)) { AutoNext(0.f); } break;
	case 36: AutoShot(TEXT("one hand on it")); AutoNext(0.f); break;
	case 37: if (AutoUntil(In.In > 40.0, 120.f)) { AutoNext(0.f); } break;
	case 38: AutoShot(TEXT("her fins, forty metres in")); AutoNext(0.f); break;
	case 39: if (AutoUntil(LastStep >= EStep::End, 160.f)) { AutoNext(0.f); } break;
	case 40: if (AutoUntil(SlateShows == 1 || LastStep > EStep::End, 30.f)) { AutoNext(1.4f); } break;
	case 41: if (Slate != nullptr) { AutoLook(Who, Slate->GetActorLocation()); } AutoNext(0.4f); break;
	case 42: AutoShot(TEXT("it ends here")); AutoNext(3.f); break;
	case 43: if (AutoUntil(LastStep >= EStep::Brown, 60.f)) { AutoStage = 50; AutoClock = 0.f; } break;
	case 50: if (AutoUntil(Sees() < 0.5, 40.f)) { AutoNext(2.f); } break;
	case 51: AutoShot(TEXT("the lamp shows him mud")); AutoNext(0.6f); break;
	case 52: if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); } AutoNext(5.f); break;
	case 53: AutoShot(TEXT("and without it there is his hand")); AutoNext(0.f); break;
	case 54: if (AutoUntil(LastStep >= EStep::Slot, 420.f)) { AutoStage = 60; AutoClock = 0.f; } break;
	case 60: if (AutoUntil(LastStep >= EStep::Fin, 180.f)) { AutoStage = 65; AutoClock = 0.f; } break;
	case 65: if (AutoUntil(In.bMeets, 120.f)) { if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); } AutoNext(2.2f); } break;
	case 66: AutoShot(TEXT("somebody who does not move")); AutoNext(1.f); break;
	case 67: if (AutoUntil(LastStep >= EStep::Share, 30.f)) { AutoStage = 70; AutoClock = 0.f; } break;
	case 70: Script.bClip = true; AutoNext(4.f); break;
	case 71: Hand(EThing::Bottle, TEXT("left side, under the arm")); AutoNext(1.6f); break;
	case 72: if (Diver != nullptr) { AutoLook(Who, Diver->GetActorLocation() + FVector(0.0, 0.0, 40.0)); } AutoNext(0.8f); break;
	case 73: AutoShot(TEXT("yours, or somebody else's")); AutoNext(0.4f); break;
	case 74: Script.bUse = true; AutoNext(1.f); AutoStage = 76; break;
	case 75: AutoStage = 77; break;
	case 76: if (AutoUntil(LastStep >= EStep::Lost, 60.f)) { AutoNext(6.f); } break;
	case 77: Hand(EThing::Reel, TEXT("right hip")); AutoNext(5.f); break;
	case 78: AutoShot(TEXT("no line")); AutoNext(0.f); break;
	case 79: if (AutoUntil(LastStep >= EStep::Up, 160.f)) { AutoStage = 80; AutoClock = 0.f; } break;
	case 80: if (AutoUntil(Sees() > 2.6, 160.f)) { if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); } AutoNext(1.5f); } break;
	case 81: AutoShot(TEXT("it gets quiet")); AutoNext(0.f); break;
	case 82: if (AutoUntil(LastStep >= EStep::Air, 160.f)) { AutoStage = 90; AutoClock = 0.f; } break;
	case 90: if (Diver != nullptr) { AutoLook(Who, Diver->GetActorLocation() + FVector(0.0, 0.0, 20.0)); } AutoNext(4.f); break;
	case 91: AutoShot(TEXT("drain cleaner")); AutoNext(1.f); break;
	case 92: LooksAt(Outside42 + To(Rock->Along(226.0)).GetSafeNormal2D() * 20.0 + FVector(0.0, 0.0, 1.5)); AutoNext(2.f); break;
	case 93: AutoShot(TEXT("there is no wall")); AutoNext(1.f); break;
	case 94: if (AutoUntil(LastStep >= EStep::Done, 120.f)) { AutoNext(0.4f); } break;
	default: AutoEnds(Who, UTF8_TO_TCHAR(A42::StepName(LastStep))); break;
	}
}
