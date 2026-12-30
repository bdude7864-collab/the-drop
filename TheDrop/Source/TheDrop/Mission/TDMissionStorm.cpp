// THE DROP - mission 4.4. See TDMissionStorm.h.
#include "Mission/TDMissionStorm.h"

#include "Animation/AnimSequence.h"
#include "Body/TDColdComponent.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDNerveComponent.h"
#include "Cast/TDHumanComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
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
	namespace A44 = TD::Mission::Storm44;
	namespace H44 = TD::Haul44;
	namespace S44 = TD::Sump;

	FAutoConsoleCommandWithWorldAndArgs CommandM44(TEXT("TD_M44"), TEXT("Mission 4.4: TD_M44 step | goto <step> | auto [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionStorm> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m44] no mission 4.4 in this level"));
		}));

	const FVector Outside44(116.5, 155.7, 0.26);               // where 4.2 came out
	constexpr float Dive44 = 4.2f, Emerge44 = 6.4f;            // s
	constexpr double Ahead44 = 0.32, Behind44 = 0.30;          // m: where his two hands are

	FString Keyed44(const FString& Text, bool bPad)
	{
		static const TCHAR* const Names[][3] = {{TEXT("{use}"), TEXT("[E]"), TEXT("(X)")}, {TEXT("{swim}"), TEXT("[W]"), TEXT("Left stick up")}};
		FString Out = Text;
		for (const TCHAR* const* N : Names) { Out = Out.Replace(N[0], bPad ? N[2] : N[1]); }
		return Out;
	}
	bool IsLampOn44(const ATDCharacter* Who) { return Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() != TD::Gear::LampMode::Off; }
}

ATDMissionStorm::ATDMissionStorm()
{
	Number = TEXT("4.4");
	Short = TEXT("m44");
	Id = TEXT("M44");
	Sounds = TEXT("Storm44");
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
	Smudge = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Smudge"));
	Smudge->SetVisibility(false);
	Smudge->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Smudge->SetCastShadow(false);
	Smudge->SetUsingAbsoluteLocation(true);
	Smudge->SetUsingAbsoluteRotation(true);
	GlowOnTop = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GlowOnTop"));
	GlowOnTop->SetVisibility(false);
	GlowOnTop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GlowOnTop->SetCastShadow(false);
	GlowOnTop->SetUsingAbsoluteLocation(true);
	GlowOnTop->SetUsingAbsoluteRotation(true);
	if (RootComponent != nullptr) { Under->SetupAttachment(RootComponent); Small->SetupAttachment(RootComponent); Smudge->SetupAttachment(RootComponent); GlowOnTop->SetupAttachment(RootComponent); }
}

void ATDMissionStorm::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

void ATDMissionStorm::BeginPlay()
{
	Super::BeginPlay();
	TArray<ATDMissionSpot*> All = {PhoneSpot.Get(), WayOut.Get()};
	for (const TObjectPtr<ATDMissionSpot>& S : ThingSpots) { All.Add(S.Get()); }
	OwnSpots(All);
	Rock = MakeUnique<S44::Tube>(S44::ThePassage());
	String = MakeUnique<S44::Guideline>(*Rock, S44::HerLine());
	for (AActor* Hidden : {Motes.Get(), static_cast<AActor*>(Lena.Get())}) { Shown(Hidden, false); }
	OldLine = TDRopeVisual::Make(this, TEXT("Old44"));
	NewLine = TDRopeVisual::Make(this, TEXT("New44"));
	if (OldString != nullptr) { OldLine->SetMaterial(0, OldString); }
	if (NewString != nullptr) { NewLine->SetMaterial(0, NewString); }
	if (WaterLook != nullptr)
	{
		Look = UMaterialInstanceDynamic::Create(WaterLook, this);
		Under->Settings.AddBlendable(Look, 1.f);
	}
	Under->Settings.bOverride_AutoExposureMinBrightness = true;
	Under->Settings.bOverride_AutoExposureMaxBrightness = true;
	if (Motes != nullptr) { if (UStaticMeshComponent* M = Motes->FindComponentByClass<UStaticMeshComponent>()) { MotesLook = M->CreateDynamicMaterialInstance(0); } }
	Smudge->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")));
	GlowOnTop->SetStaticMesh(Smudge->GetStaticMesh());
	GlowOnTop->SetWorldScale3D(FVector(3.6));
	if (GlowLook != nullptr) { GlowNow = UMaterialInstanceDynamic::Create(GlowLook, this); GlowOnTop->SetMaterial(0, GlowNow); }
	if (SmudgeLook != nullptr) { SmudgeNow = UMaterialInstanceDynamic::Create(SmudgeLook, this); Smudge->SetMaterial(0, SmudgeNow); }
	for (const TObjectPtr<AActor>& A : ThingMeshes) { ThingHomes.Add(A != nullptr ? A->GetActorLocation() : FVector::ZeroVector); }
	for (const TObjectPtr<AActor>& A : Afloat) { FloatHomes.Add(A != nullptr ? A->GetActorLocation() : FVector::ZeroVector); }
	for (const TObjectPtr<AActor>& A : Flood) { FloodHomes.Add(A != nullptr ? A->GetActorLocation() : FVector::ZeroVector); }
	FloodNow = FloodAt;
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.4: Lena %s, in the water %s, telephone %s, way out %s, %d of %d things, %d waters, look %s, smudge %s, string %.1f m"), *GetNameSafe(Lena), *GetNameSafe(Diver), *GetNameSafe(PhoneSpot),
		*GetNameSafe(WayOut), ThingMeshes.Num(), A44::Things, Flood.Num(), Look != nullptr ? TEXT("there") : TEXT("missing"), SmudgeNow != nullptr ? TEXT("there") : TEXT("missing"), String->Length());
}

void ATDMissionStorm::Bound(ATDCharacter* Who)
{
	Logic = A44::Mission();
	In = A44::Input();
	LastStep = EStep::Lake;
	River = H44::River(44u);
	Arms.Put(A44::StartsAt, A44::StartsAt);
	Air = S44::Loop();
	Body = EBody::Floats;
	if (ATDRopeTestHarness* Rig = Harness()) { Rig->SetActorTickEnabled(false); }      // there is no rope down here, and its keys are needed
	if (Who->Cold != nullptr) { Who->Cold->AirC = 8.f; Who->Cold->WindKmh = 0.f; }
	if (Who->Hands != nullptr) { Who->Hands->Dives(true); }
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); Who->HeadLamp->SetDarkestExposure(-1.4f); }
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->GetCharacterMovement()->DisableMovement();
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(FRotator(0.0, GetActorRotation().Yaw + (-To(Rock->Along(222.0))).Rotation().Yaw, 0.0)); }
	Fade(1.f, 0.f, 2.6f, false);
}

// ------------------------------------------------------------------ what he presses
void ATDMissionStorm::ReadKeys(ATDCharacter* Who)
{
	Keys = FKeys();
	const bool bPress = bPressed;
	bPressed = false;
	const APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (bAuto)
	{
		Keys = Script;
		Script.bUse = false;
	}
	else if (PC != nullptr)
	{
		const auto Is = [PC](const FKey& A, const FKey& B) { return PC->IsInputKeyDown(A) || PC->IsInputKeyDown(B); };
		Keys.bPull = Is(EKeys::W, EKeys::Up) || PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY) > 0.4f;
		HeldFor = bDown ? HeldFor + GetWorld()->GetDeltaSeconds() : 0.f;
		Keys.bHold = bDown;
		Keys.bUse = bPress;
	}
	if (Body == EBody::Stands) { Who->Interaction->ClearFallbackInteract(); bDown = false; return; }
	Who->Interaction->TakeKeys();
	if (!Who->Interaction->IsHoldingInteract())
	{
		TWeakObjectPtr<ATDMissionStorm> Self(this);
		Who->Interaction->SetFallbackInteract([Self]() { if (!Self.IsValid()) { return false; } Self->bPressed = true; Self->bDown = true; return true; }, [Self]() { if (Self.IsValid()) { Self->bDown = false; } });
	}
}

void ATDMissionStorm::Rumble(float Strength, float Seconds) const
{
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC != nullptr && IsUsingPad()) { PC->PlayDynamicForceFeedback(Strength, Seconds, true, true, true, true); }
}

// ------------------------------------------------------------------ where he is
void ATDMissionStorm::Eyes(ATDCharacter* Who, const FVector& M) const
{
	Who->SetActorLocation(Here(M) - (Who->GetPawnViewLocation() - Who->GetActorLocation()), false, nullptr, ETeleportType::None);
}

double ATDMissionStorm::TieBehind(double L) const
{
	for (int32 I = 0; I < String->Ties(); ++I) { if (String->TieAt(I) > L + 0.05) { return String->TieAt(I); } }
	return String->Length();
}

FVector ATDMissionStorm::On(double L, double Aside, double Up_) const
{
	const S44::Vec3 P = String->At(FMath::Clamp(L, 0.0, String->Length()));
	const double S = Rock->Near(P, FMath::Clamp(L * 0.99, 0.0, Rock->Length()));
	S44::Vec3 At = P + Rock->Right(S) * Aside + Rock->Up(S) * Up_;
	double Keeps = S;
	At = Rock->Keep(At, 0.22, Keeps);
	return To(At);
}

void ATDMissionStorm::Becomes(EBody Next, ATDCharacter* Who)
{
	EyeFrom = Local(Who->GetPawnViewLocation());
	Body = Next;
	BodyFor = 0.f;
	if (Who->Nerves != nullptr) { Who->Nerves->bMouthpiece = Next == EBody::Dives || Next == EBody::Hauls; }
	if (Next == EBody::Stands)
	{
		Who->SetActorLocation(Here(ComesOutAt) + FVector(0.0, 0.0, Who->GetSimpleCollisionHalfHeight() + 3.0), false, nullptr, ETeleportType::TeleportPhysics);
		Who->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
}

void ATDMissionStorm::TickHaul(float DeltaSeconds, ATDCharacter* Who)
{
	In.bPulled = In.bSwept = In.bHeld = false;
	if (Body != EBody::Hauls || DarkFor >= 0.f) { return; }
	River.Tick(DeltaSeconds, Logic.Rising(Arms.Left()));
	const bool bHum = River.Hums() > 0.0;
	if (bHum && !bWasHum) { bHeldOn = true; }
	if (River.Comes() && !Arms.Holds()) { bHeldOn = false; }
	In.bHeld = bWasHum && !bHum && bHeldOn;
	bWasHum = bHum;
	H44::Hands W;
	W.bPull = Keys.bPull;
	W.bHold = Keys.bHold;
	const FVector Hand = Here(On(Arms.Left() - Ahead44, 0.0, 0.0));
	switch (Arms.Tick(DeltaSeconds, W, River, TieBehind(Arms.Left())))
	{
	case H44::Did::Pulled:
		In.bPulled = true;
		Sound(*FString::Printf(TEXT("Grab_%d"), FMath::RandRange(1, 3)), Hand, 0.7f, FMath::FRandRange(0.94f, 1.06f));
		Rumble(0.25f, 0.07f);
		break;
	case H44::Did::Swept:
		In.bSwept = true;
		Shakes = 1.4f;
		Sound(TEXT("Swept"), Who->GetPawnViewLocation(), 1.f);
		Rumble(0.9f, 0.4f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.4: swept off at %.1f m, %.2f m/s against him"), Arms.Left(), River.Push());
		break;
	case H44::Did::Burnt: Shakes = FMath::Max(Shakes, 0.8f); break;
	case H44::Did::Caught: Sound(TEXT("Caught"), Hand, 0.9f); Rumble(0.7f, 0.16f); UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.4: he has it again at %.1f m"), Arms.Left()); break;
	default: break;
	}
	if (River.Comes()) { Shakes = FMath::Max(Shakes, 0.35f); }
	if (Arms.Left() < 1.4 && LastStep == EStep::Smudge) { Becomes(EBody::Emerges, Who); Sound(TEXT("ComesOut"), Who->GetPawnViewLocation(), 1.f); }
}

void ATDMissionStorm::TickBody(float DeltaSeconds, ATDCharacter* Who)
{
	BodyFor += DeltaSeconds;
	Bob += DeltaSeconds;
	Shakes = FMath::FInterpTo(Shakes, 0.f, DeltaSeconds, 2.2f);
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	const auto Turned = [&](const FRotator& Want, float Speed) { if (PC != nullptr) { const FRotator Now = PC->GetControlRotation(); PC->SetControlRotation(FMath::RInterpTo(Now, FRotator(Want.Pitch, Want.Yaw, Now.Roll), DeltaSeconds, Speed)); } };
	const FVector Jitter = FVector(FMath::PerlinNoise1D(Bob * 9.1f), FMath::PerlinNoise1D(Bob * 8.3f + 7.f), FMath::PerlinNoise1D(Bob * 10.7f + 19.f)) * 0.035 * Shakes;
	const double Yaw = GetActorRotation().Yaw;
	switch (Body)
	{
	case EBody::Floats:
		Eyes(Who, Outside44 + FVector(0.05 * FMath::Sin(Bob * 0.31f), 0.05 * FMath::Sin(Bob * 0.23f + 1.f), 0.02 * FMath::Sin(Bob * 1.1f)));
		if (bMayUnder && Keys.bUse) { Becomes(EBody::Dives, Who); Sound(TEXT("GoesUnder"), Who->GetPawnViewLocation(), 1.f); }
		break;
	case EBody::Dives:
	{
		const float A = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(BodyFor / Dive44, 0.f, 1.f));
		const FVector End = On(Arms.Left() + 0.26, 0.15, 0.21), Mid = FMath::Lerp(EyeFrom, End, 0.45) + FVector(0.0, 0.0, -0.35);
		Eyes(Who, FMath::Lerp(FMath::Lerp(EyeFrom, Mid, A), FMath::Lerp(Mid, End, A), A));
		Turned(FRotator(-14.0, Yaw + (-To(Rock->Along(Rock->Near(String->At(Arms.Left()), Arms.Left())))).Rotation().Yaw, 0.0), 2.2f);
		if (A >= 1.f) { Becomes(EBody::Hauls, Who); In.bUnder = true; if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); } }
		break;
	}
	case EBody::Hauls:
	{
		// a jerk with every pull, and flat along the string when it comes
		const double Works = Arms.Reaches();
		const FVector Way = To(String->Direction(Arms.Left()));
		const FVector At = On(Arms.Left() + 0.26 + 0.05 * Works, 0.15 - 0.06 * River.Hums(), 0.21 - 0.07 * River.Hums() + 0.010 * FMath::Sin(Bob * 0.9f)) + Jitter;
		Eyes(Who, FMath::Lerp(EyeFrom, At, FMath::Clamp(BodyFor / 0.4f, 0.f, 1.f)));
		// he cannot look back, there is somebody's string in his hands
		if (PC != nullptr)
		{
			const double Want = Yaw + (-Way).Rotation().Yaw, Off = FRotator::NormalizeAxis(PC->GetControlRotation().Yaw - Want);
			if (FMath::Abs(Off) > 62.0) { PC->SetControlRotation(FRotator(PC->GetControlRotation().Pitch, Want + FMath::Sign(Off) * 62.0, 0.0)); }
		}
		break;
	}
	case EBody::Emerges:
	{
		const float A = FMath::Clamp(BodyFor / Emerge44, 0.f, 1.f);
		const FVector Stand = Local(Here(ComesOutAt) + FVector(0.0, 0.0, Who->GetSimpleCollisionHalfHeight() + 3.0) + (Who->GetPawnViewLocation() - Who->GetActorLocation()));
		const FVector Way[] = {EyeFrom, FVector(0.2, -0.35, FloodNow - 0.12), FVector(-0.9, -0.3, FloodNow + 0.22), FVector(-3.2, -0.3, FloodNow + 0.55), Stand};
		const float X = A * 4.f;
		const int32 I = FMath::Min(FMath::FloorToInt32(X), 3);
		const bool bWas = EyeZ < FloodNow;
		const FVector At = FMath::Lerp(Way[I], Way[I + 1], FMath::SmoothStep(0.f, 1.f, X - I)) + FVector(0.0, 0.0, 0.03 * FMath::Sin(Bob * 5.f) * (A > 0.4f ? 1.0 : 0.0));
		Eyes(Who, At);
		if (bWas && At.Z >= FloodNow) { Sound(TEXT("Head"), Here(At), 1.f); }
		Turned(FRotator(A < 0.35f ? 12.0 : -6.0, Yaw + 178.0, 0.0), 1.3f);
		if (A >= 1.f) { Becomes(EBody::Stands, Who); In.bUp = true; if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); } }
		break;
	}
	case EBody::Stands: break;
	}
	EyeZ = Local(Who->GetPawnViewLocation()).Z;
}

// ------------------------------------------------------------------ his hands
void ATDMissionStorm::TickHands(ATDCharacter* Who)
{
	if (Who->Hands == nullptr) { return; }
	UTDHandsComponent::FTask Two[2];
	if (Body == EBody::Hauls)
	{
		const FTransform Frame = GetActorTransform();
		const auto Holds = [&](UTDHandsComponent::FTask& T, double L, double Off, float Loose)
		{
			T.bOn = true;
			T.At = Here(To(String->At(FMath::Clamp(L, 0.0, String->Length())))) + FVector(0.0, 0.0, Off * 100.0);
			T.Along = Off > 0.02 ? FVector::ZeroVector : Frame.TransformVectorNoScale(To(String->Direction(FMath::Clamp(L, 0.0, String->Length()))));
			T.Loose = Loose;
		};
		const int32 First = Arms.IsLeftAhead() ? 0 : 1;                  // the hand that is ahead, and holds while the other one goes
		const double P = FMath::Min(1.0, Arms.Pulling()), At = Arms.Left();
		if (P < 1.0)
		{
			const double Began = At + H44::Hauler::OnePull * P;
			Holds(Two[First], Began - Ahead44, 0.0, 0.f);
			const double Goes = FMath::SmoothStep(0.0, 1.0, P);
			Holds(Two[1 - First], FMath::Lerp(Began + Behind44, Began - H44::Hauler::OnePull - Ahead44, Goes), 0.09 * FMath::Sin(PI * P), 0.4f);
		}
		else
		{
			Holds(Two[First], At - Ahead44, 0.0, Arms.Slides() > 0.0 ? 0.25f : 0.f);
			Holds(Two[1 - First], Arms.Holds() ? At - 0.12 : At + Behind44, 0.0, 0.f);
		}
	}
	Who->Hands->Tasks[0] = Two[0];
	Who->Hands->Tasks[1] = Two[1];
}

void ATDMissionStorm::TickString(float DeltaSeconds)
{
	if ((StringIn -= DeltaSeconds) > 0.f) { return; }
	StringIn = 0.05f;
	TArray<FTransform> Old, New;
	const double Mine = Arms.Left(), From = FMath::Max(0.0, Mine - 5.0), End = FMath::Min(String->Length(), Mine + 4.0), Hers = String->TieAt(8);
	// it hums: a finger's breadth to and fro
	const double Hum = IsUnder() ? River.Hums() * 0.011 : 0.0;
	const auto Runs = [&](double A, double B, TArray<FTransform>& Out)
	{
		if (B - A < 0.02) { return; }
		TArray<FVector> Points;
		const int32 N = FMath::Max(1, FMath::CeilToInt32((B - A) / 0.16));
		for (int32 I = 0; I <= N; ++I)
		{
			const double L = A + (B - A) * I / N;
			Points.Add(Here(To(String->At(L))) + FVector(0.0, 0.0, 100.0 * Hum * FMath::Sin(L * 7.0) * FMath::Sin(Bob * 120.0)));
		}
		TDRopeVisual::AddRope(Points, 0.32, Out);
	};
	if (Body != EBody::Stands) { Runs(From, FMath::Min(End, Hers), Old); Runs(FMath::Max(From, Hers), End, New); }
	TDRopeVisual::Show(OldLine, Old);
	TDRopeVisual::Show(NewLine, New);
}

// ------------------------------------------------------------------ the water
void ATDMissionStorm::TickWater(float DeltaSeconds, ATDCharacter* Who)
{
	const bool bUnder = IsUnder();
	if (static_cast<bool>(Under->bEnabled) != bUnder)
	{
		Under->bEnabled = bUnder;
		for (const TObjectPtr<AActor>& A : OnlyDry) { Shown(A, !bUnder); }
		Shown(Motes, bUnder);
	}
	const bool bLamp = IsLampOn44(Who);
	Lit = FMath::FInterpTo(Lit, bLamp ? 1.f : 0.f, DeltaSeconds, bLamp ? 30.f : 14.f);
	Small->SetVisibility(bUnder);
	EyesEV = bUnder ? FMath::FInterpTo(EyesEV, bLamp ? LampEV : DarkEV, DeltaSeconds, bLamp ? 5.f : 0.9f) : LampEV;
	// the lamp on its stone: from in there it is a smudge
	const FVector View = Who->GetPawnViewLocation(), Lamp = Here(LampAt);
	const double Far = LastStep == EStep::Smudge ? Arms.Left() : 999.0;
	const bool bSmudge = bUnder && Far < 34.0 && SmudgeNow != nullptr;
	Smudge->SetVisibility(bSmudge);
	if (bSmudge)
	{
		// it comes round the bends: always where the string goes
		const double Sees = FMath::Min(Far, 7.0);
		const FVector Spot = Far > 7.0 ? Here(On(Arms.Left() - Sees, 0.1, 0.15)) : Lamp;
		const FVector Back = (View - Spot).GetSafeNormal();
		Smudge->SetWorldLocationAndRotation(View - Back * FMath::Min(FVector::Dist(View, Spot), 260.0), FRotationMatrix::MakeFromZX(Back, FVector::UpVector).Rotator(), false, nullptr, ETeleportType::TeleportPhysics);
		Smudge->SetWorldScale3D(FVector(FMath::GetMappedRangeValueClamped(FVector2D(34.0, 2.0), FVector2D(0.9, 3.4), Far)));
		SmudgeNow->SetScalarParameterValue(TEXT("Bright"), static_cast<float>(FMath::Pow(2.0, static_cast<double>(EyesEV)) * 0.9 * FMath::Exp(-FMath::Max(0.0, Far - 1.5) / 11.0) * FMath::Clamp((34.0 - Far) / 6.0, 0.0, 1.0)));
	}
	if (!bUnder) { return; }
	Under->Settings.AutoExposureMinBrightness = Under->Settings.AutoExposureMaxBrightness = EyesEV;
	const FRotator Looks = Who->GetControlRotation();
	Small->SetWorldLocation(View + Looks.RotateVector(FVector(6.0, -9.0, -7.0)));
	Small->SetLightColor(FLinearColor(0.10f, 1.f, 0.30f));
	Small->SetIntensity(1.3f);
	if (Look != nullptr)
	{
		Look->SetScalarParameterValue(TEXT("Sight"), 30.f);
		Look->SetScalarParameterValue(TEXT("Mud"), 1.f);
		Look->SetScalarParameterValue(TEXT("Lamp"), Lit);
		Look->SetVectorParameterValue(TEXT("Small"), FLinearColor(0.10f, 1.f, 0.30f));
		Look->SetVectorParameterValue(TEXT("Drift"), FLinearColor(GetActorTransform().TransformVectorNoScale(To(String->Direction(Arms.Left()))) * River.Push() * 100.0));
	}
	if (Motes != nullptr) { Motes->SetActorLocation(View); }
	if (MotesLook != nullptr)
	{
		MotesLook->SetScalarParameterValue(TEXT("Lamp"), Lit);
		MotesLook->SetScalarParameterValue(TEXT("Mud"), 1.f);
		MotesLook->SetVectorParameterValue(TEXT("Drift"), FLinearColor(GetActorTransform().TransformVectorNoScale(To(String->Direction(Arms.Left()))) * River.Push() * 100.0));
	}
}

// ------------------------------------------------------------------ the bank
void ATDMissionStorm::TickBank(float DeltaSeconds, const ATDCharacter* Who)
{
	// by the time he has chosen it is at the first of the things, and then it does not wait any longer
	const double Goal = LastStep >= EStep::Lamp ? FloodTo : LastStep == EStep::Leave ? FloodAt + 0.085 : LastStep == EStep::Phone ? FloodAt + 0.022 : FloodAt;
	FloodNow = FMath::FInterpConstantTo(FloodNow, Goal, static_cast<double>(DeltaSeconds), LastStep >= EStep::Lamp ? 0.006 : 0.0007);
	for (int32 I = 0; I < Flood.Num(); ++I) { if (Flood[I] != nullptr) { Flood[I]->SetActorLocation(FloodHomes[I] + FVector(0.0, 0.0, 100.0 * FloodNow)); } }
	for (int32 I = 0; I < Afloat.Num(); ++I)
	{
		if (Afloat[I] == nullptr) { continue; }
		const double T = Bob + 11.0 * I;
		Afloat[I]->SetActorLocationAndRotation(FVector(FloatHomes[I].X + 16.0 * FMath::Sin(0.11 * T), FloatHomes[I].Y + 12.0 * FMath::Sin(0.13 * T + 1.0), GetActorLocation().Z + 100.0 * FloodNow - 9.0 + 1.4 * FMath::Sin(1.1 * T)),
			FRotator(4.0 * FMath::Sin(0.7 * T), Afloat[I]->GetActorRotation().Yaw + 2.2 * DeltaSeconds, 74.0 + 5.0 * FMath::Sin(0.6 * T + 0.7)), false, nullptr, ETeleportType::TeleportPhysics);
	}
	if (CampLight != nullptr)
	{
		const float Flickers = LastStep == EStep::Lamp && !bLampOut && Logic.GetClock() > 12.0 ? 0.6f + 0.4f * FMath::PerlinNoise1D(Bob * 9.f) : 1.f;
		CampLight->GetLightComponent()->SetVisibility(!bLampOut);
		CampLight->GetLightComponent()->SetIntensity(CampCandela * Flickers);
		// brown water, and something orange in it
		const bool bTop = !bLampOut && Body != EBody::Hauls && Body != EBody::Floats && Body != EBody::Dives && !IsUnder() && GlowNow != nullptr;
		GlowOnTop->SetVisibility(bTop);
		if (bTop)
		{
			GlowOnTop->SetWorldLocationAndRotation(Here(FVector(LampAt.X, LampAt.Y, FloodNow + 0.006)), FRotator(0.0, 20.0, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
			GlowNow->SetScalarParameterValue(TEXT("Bright"), 7.f * Flickers);
		}
	}
	const bool bOnFeet = Body == EBody::Stands && DarkFor < 0.f;
	Open(PhoneSpot, bRings && !In.bPhone && bOnFeet);
	Open(WayOut, bRope && bOnFeet && LastStep == EStep::Leave);
	for (const TObjectPtr<ATDMissionSpot>& S : ThingSpots) { Open(S, bSpread && bOnFeet && LastStep == EStep::Leave); }
	In.bLooksBack = LastStep == EStep::Lamp && FVector::DotProduct((Here(LampAt) - Who->GetPawnViewLocation()).GetSafeNormal(), Who->GetControlRotation().Vector()) > 0.93;
	if (bRings && !In.bPhone && (RingIn -= DeltaSeconds) <= 0.f) { RingIn = 3.1f; Sound(TEXT("Phone"), PhoneSpot != nullptr ? PhoneSpot->GetActorLocation() : Who->GetPawnViewLocation(), 1.f); }
}

void ATDMissionStorm::Dresses()
{
	if (bDressed) { return; }
	for (const ATDPerson* P : {Lena.Get(), Diver.Get()}) { if (P != nullptr && (P->GetHuman() == nullptr || !P->GetHuman()->IsDressed())) { return; } }
	bDressed = true;
	const auto Cloth = [](const TCHAR* Name) { return LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Characters/Lena/Kit/%s.%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet); };
	const auto Thing = [](const TCHAR* Of, const TCHAR* Name) { return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Props/%s/SM_%s_%s.SM_%s_%s"), Of, Of, Name, Of, Name), nullptr, LOAD_NoWarn | LOAD_Quiet); };
	for (ATDPerson* P : {Lena.Get(), Diver.Get()})
	{
		if (P == nullptr) { continue; }
		P->GetHuman()->Also(TEXT("DiveLoop"), Cloth(TEXT("SKM_Lena_LoopDown")));
		P->GetHuman()->Hang(TEXT("DiveHelmet"), Thing(TEXT("Sump42"), TEXT("Dive_Helmet")), TEXT("head"));
	}
	if (Diver != nullptr) { Diver->GetHuman()->Also(TEXT("DiveFins"), Cloth(TEXT("SKM_Lena_Fins"))); }
}

void ATDMissionStorm::TickHer()
{
	Dresses();
	if (Diver != nullptr)
	{
		const bool bThere = Body == EBody::Floats || (Body == EBody::Dives && BodyFor < 1.5f);
		if (Diver->IsHidden() == bThere) { Shown(Diver, bThere); }
		if (bThere)
		{
			const FVector Out = To(Rock->Along(226.0)).GetSafeNormal2D(), Aside(-Out.Y, Out.X, 0.0);
			const FVector Chest = FVector(Outside44.X, Outside44.Y, -0.12 + 0.02 * FMath::Sin(Bob * 1.05f + 0.7f)) - Out * 0.75 + Aside * 0.70;
			const FQuat Q = GetActorQuat() * FRotator(0.0, (Outside44 - Chest).Rotation().Yaw, 0.0).Quaternion();
			Diver->SetActorLocationAndRotation(Here(Chest) + FVector(0.0, 0.0, 90.0), Q, false, nullptr, ETeleportType::TeleportPhysics);
			if (Floats != nullptr && Posed.Get() != Floats && Diver->GetHuman() != nullptr) { Posed = Floats; Diver->GetHuman()->Play(Floats, 1.f, 0.4f, FMath::FRand()); }
		}
	}
	const bool bBank = LastStep >= EStep::Bank && (LastStep > EStep::Bank || Logic.GetClock() > 1.6);
	if (Lena != nullptr && Lena->IsHidden() == bBank)
	{
		Shown(Lena, bBank);
		if (bBank) { Stands(Lena, Grounded(LenaAt), LenaYaw); }      // on the stones and in the water that has come over them, not on top of it
		if (const ATDCharacter* Who = BoundTo.Get(); Who != nullptr && Who->Hands != nullptr) { Who->Hands->Dives(!bBank); }      // both are in dry things by then
	}
}

// ------------------------------------------------------------------ what one hears
void ATDMissionStorm::TickSounds(float DeltaSeconds, const ATDCharacter* Who)
{
	const bool bUnder = IsUnder(), bLake = Body == EBody::Floats || (Body == EBody::Dives && !bUnder), bBank = !bLake && !bUnder;
	const float Loud = DarkFor >= 0.f ? 0.25f : 1.f;
	const FVector View = Who->GetPawnViewLocation();
	Loop(TEXT("Lake"), View, bLake ? 0.9f * Loud : 0.f);
	Loop(TEXT("Deep"), View, bUnder ? 0.7f * Loud : 0.f);
	Loop(TEXT("Rush"), View, bUnder ? Loud * FMath::Clamp(static_cast<float>(River.Push()) / 0.75f, 0.12f, 1.f) : 0.f, 0.86f + 0.25f * static_cast<float>(River.Push()));
	Loop(TEXT("Hum"), View, bUnder && Body == EBody::Hauls ? 0.95f * static_cast<float>(River.Hums()) : 0.f, 0.92f + 0.16f * static_cast<float>(River.Hums()));
	Loop(TEXT("Burn"), View, Arms.Slides() > 0.0 && Body == EBody::Hauls ? 0.9f : 0.f);
	Loop(TEXT("Flood"), Here(FVector(1.2, 1.4, FloodNow)), bBank ? 1.f * Loud : 0.f);
	if (bUnder)
	{
		Air.Tick(DeltaSeconds, FMath::Clamp(0.25 + 0.6 * Arms.Tired(), 0.0, 1.0), Logic.GetFear());
		if ((BreathFor -= DeltaSeconds) <= 0.f)
		{
			bBreathesIn = !bBreathesIn;
			const float Round = 60.f / FMath::Clamp(static_cast<float>(Air.Breaths()), 9.f, 40.f), Half = Round * (bBreathesIn ? 0.46f : 0.54f);
			BreathFor = Half;
			Sound(*FString::Printf(TEXT("Breath%s_%d"), bBreathesIn ? TEXT("In") : TEXT("Out"), FMath::RandRange(1, 3)), View, 0.9f, FMath::Clamp((bBreathesIn ? 1.95f : 2.3f) / Half, 0.72f, 1.6f));
		}
		if (Logic.GetFear() > 0.55 && (HeartIn -= DeltaSeconds) <= 0.f) { HeartIn = 0.6f; Sound(TEXT("Heart"), View, 0.5f); }
	}
}

// ------------------------------------------------------------------ what the rules say
void ATDMissionStorm::HandleSpot(ATDMissionSpot* Spot)
{
	if (Spot == nullptr || !BoundTo.IsValid()) { return; }
	if (Spot == PhoneSpot) { In.bPhone = true; UsedUp(Spot); Sound(TEXT("PickUp"), Spot->GetActorLocation(), 0.9f); return; }
	if (Spot == WayOut) { In.bClips = true; UsedUp(Spot); return; }
	for (int32 I = 0; I < ThingSpots.Num() && I < A44::Things; ++I)
	{
		if (ThingSpots[I] != Spot) { continue; }
		const bool bHas = In.Pack.Turn(static_cast<A44::Thing>(I));
		In.Turned = I;
		// into his bag, or back where it lay
		if (ThingMeshes.IsValidIndex(I)) { Shown(ThingMeshes[I], !bHas); }
		Sound(bHas ? TEXT("PutIn") : TEXT("PutBack"), Spot->GetActorLocation(), 0.8f, FMath::FRandRange(0.94f, 1.06f));
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.4: %s %s, %.1f kg, %s"), UTF8_TO_TCHAR(A44::ThingName(static_cast<A44::Thing>(I))), bHas ? TEXT("in the bag") : TEXT("put back"), In.Pack.Kg(), UTF8_TO_TCHAR(In.Pack.Says().c_str()));
	}
}

void ATDMissionStorm::Act(const A44::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A44::CueKind::Say:
	case A44::CueKind::There: Says(Who, Text, false); break;
	case A44::CueKind::Radio: Says(Who, Text, true); break;
	case A44::CueKind::Prompt: Prompts(Who, Keyed44(Text, false), Keyed44(Text, true)); break;
	case A44::CueKind::Under: bMayUnder = true; break;
	case A44::CueKind::Cut:
		Fade(0.f, 1.f, 1.2f, true);
		DarkFor = 4.2f;
		CutTo = static_cast<float>(Cue.Count);
		break;
	case A44::CueKind::Rings: bRings = true; RingIn = 0.f; break;
	case A44::CueKind::Spread: bSpread = true; break;
	case A44::CueKind::Tells: Prompts(Who, FString::Printf(TEXT("%s, %.1f kg"), *Text, In.Pack.Kg()), FString()); break;
	case A44::CueKind::Rope: bRope = true; break;
	case A44::CueKind::Out: bLampOut = true; Sound(TEXT("LampOut"), Here(LampAt), 0.8f); break;
	case A44::CueKind::Done:
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			for (int32 I = 0; I < A44::Things; ++I) { if (In.Pack.Is(static_cast<A44::Thing>(I))) { Game->Remember(FName(*FString::Printf(TEXT("Took_%s"), UTF8_TO_TCHAR(A44::ThingName(static_cast<A44::Thing>(I)))))); } }
			if (In.Pack.IsLate()) { Game->Remember(TEXT("M44_Late")); }
		}
		Ends(Who, TEXT("STORM\nSIX HOURS"));
		break;
	}
}

void ATDMissionStorm::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	if (DarkFor >= 0.f)
	{
		const float Was = DarkFor;
		DarkFor -= DeltaSeconds;
		if (Was >= 1.6f && DarkFor < 1.6f && CutTo > 0.f)
		{
			Arms.Put(CutTo, CutTo);
			River = H44::River(46u);
			CutTo = -1.f;
			if (Body != EBody::Hauls) { Becomes(EBody::Hauls, Who); }
			EyeFrom = On(Arms.Left() + 0.26, 0.15, 0.21);
			if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(FRotator(0.0, GetActorRotation().Yaw + (-To(String->Direction(Arms.Left()))).Rotation().Yaw, 0.0)); }
		}
		if (DarkFor < 0.f) { DarkFor = -1.f; Fade(1.f, 0.f, 1.6f, false); }
	}
	ReadKeys(Who);
	TickHaul(DeltaSeconds, Who);
	TickBody(DeltaSeconds, Who);
	TickBank(DeltaSeconds, Who);
	TickHer();
	TickHands(Who);
	TickString(DeltaSeconds);
	TickWater(DeltaSeconds, Who);
	TickSounds(DeltaSeconds, Who);

	In.Left = Arms.Left();
	In.Tired = Arms.Tired();
	In.bSpoken = IsSpoken(Who);
	In.bBusy = IsBusy(Who) || DarkFor >= 0.f;
	for (const A44::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	In.Turned = -1;
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.4 step: %s; %s"), UTF8_TO_TCHAR(A44::StepName(LastStep)), *Tells());
	}
}

// ------------------------------------------------------------------ TD_M44
FString ATDMissionStorm::Tells() const
{
	return FString::Printf(TEXT("step %s, body %d, eyes %.2f, %.1f m to go, %d pulls, tired %.2f, %.2f m/s against him, hums %.1f, water at %.2f, %s with %.1f kg"), UTF8_TO_TCHAR(A44::StepName(Logic.GetStep())), static_cast<int32>(Body), EyeZ, Arms.Left(),
		Arms.Pulls(), Arms.Tired(), River.Push(), River.Hums(), FloodNow, UTF8_TO_TCHAR(In.Pack.Says().c_str()), In.Pack.Kg());
}

bool ATDMissionStorm::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep Next = A44::StepFromName(TCHAR_TO_UTF8(*Name));
	if (Next == EStep::Done) { return false; }
	In = A44::Input();
	bMayUnder = bLampOut = false;
	bRings = Next >= EStep::Bank;
	bSpread = bRope = Next >= EStep::Leave;
	In.bPhone = Next > EStep::Bank;
	In.bUnder = Next > EStep::Lake;
	for (const TObjectPtr<AActor>& A : ThingMeshes) { Shown(A, true); }
	FloodNow = Next >= EStep::Lamp ? FloodAt + 0.085 : Next == EStep::Leave ? FloodAt + 0.022 : FloodAt;
	Arms.Put(A44::StartsAt, A44::StartsAt);
	Who->GetCharacterMovement()->DisableMovement();
	if (Next == EStep::Lake) { Body = EBody::Floats; }
	else if (Next <= EStep::Smudge) { Arms.Put(Next == EStep::Pull ? A44::StartsAt : A44::CutAt, A44::StartsAt); Becomes(EBody::Hauls, Who); EyeFrom = On(Arms.Left() + 0.26, 0.15, 0.21); }
	else { Becomes(EBody::Stands, Who); In.bUp = true; }
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(Next == EStep::Pull || Next == EStep::Smudge ? TD::Gear::LampMode::Off : TD::Gear::LampMode::White); }
	if (AController* Mine = Who->GetController())
	{
		const double Yaw = Body == EBody::Stands ? 175.0 : (-To(String->Direction(Arms.Left()))).Rotation().Yaw;
		Mine->SetControlRotation(FRotator(0.0, GetActorRotation().Yaw + Yaw, 0.0));
	}
	for (const A44::Cue& C : Logic.GoTo(Next)) { Act(C, Who); }
	LastStep = Logic.GetStep();
	return true;
}

int32 ATDMissionStorm::AutoFrom(const TArray<FString>& Words)
{
	(void)Words;
	Script = FKeys();
	static const int32 From44[] = {0, 10, 20, 30, 40, 50, 60};
	return From44[FMath::Min(static_cast<int32>(Logic.GetStep()), 6)];
}

void ATDMissionStorm::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	Script.bPull = Script.bHold = false;
	if (Body == EBody::Hauls)
	{
		// he listens, except once: then he is late
		const bool bLate = LastStep == EStep::Pull && Arms.Pulls() > 12 && Arms.Pulls() < 22 && AutoPlace == 0;
		Script.bHold = Arms.Tired() > 0.9 || (River.Hums() > (bLate ? 2.0 : 0.3));
		Script.bPull = !Script.bHold;
		if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(FMath::RInterpTo(Mine->GetControlRotation(), FRotator(-16.0, GetActorRotation().Yaw + (-To(String->Direction(Arms.Left()))).Rotation().Yaw, 0.0), DeltaSeconds, 3.f)); }
	}
	if (AutoWait > 0.f) { return; }
	const auto LooksAt = [&](const FVector& M) { AutoLook(Who, Here(M)); };
	switch (AutoStage)
	{
	case 0: if (Diver != nullptr) { AutoLook(Who, Diver->GetActorLocation() + FVector(0.0, 0.0, 25.0)); } AutoNext(4.f); break;
	case 1: AutoShot(TEXT("only now it is uphill")); AutoNext(1.f); break;
	case 2: if (AutoUntil(bMayUnder, 90.f)) { Script.bUse = true; AutoNext(6.f); } break;
	case 3: AutoStage = 10; AutoClock = 0.f; break;
	case 10: if (AutoUntil(Arms.Pulls() > 4 && Arms.Pulling() < 0.7, 40.f)) { AutoNext(0.f); } break;
	case 11: AutoShot(TEXT("one hand, and then the other")); AutoNext(0.f); break;
	case 12: if (AutoUntil(River.Comes() && Arms.Holds(), 60.f)) { AutoNext(0.4f); } break;
	case 13: AutoShot(TEXT("both hands")); AutoNext(0.f); break;
	case 14: if (AutoUntil(LastStep >= EStep::Smudge, 240.f)) { AutoStage = 20; AutoClock = 0.f; } break;
	case 20: if (AutoUntil(DarkFor < 0.f && Arms.Left() < 24.0, 240.f)) { AutoNext(0.f); } break;
	case 21: AutoShot(TEXT("a smudge")); AutoNext(0.f); break;
	case 22: if (AutoUntil(Arms.Left() < 6.0, 120.f)) { AutoNext(0.f); } break;
	case 23: AutoShot(TEXT("you swim at the smudge")); AutoNext(0.f); break;
	case 24: if (AutoUntil(LastStep >= EStep::Bank, 90.f)) { AutoStage = 30; AutoClock = 0.f; } break;
	case 30: LooksAt(LampAt); AutoNext(3.f); break;
	case 31: AutoShot(TEXT("there was a stone here")); AutoNext(1.f); break;
	case 32: LooksAt(FVector(-7.5, 1.0, 1.0)); AutoNext(1.5f); break;
	case 33: AutoShot(TEXT("what is left of camp five")); AutoNext(0.f); break;
	case 34: if (AutoUntil(bRings, 60.f) && (PhoneSpot == nullptr || AutoWalk(Who, Local(PhoneSpot->GetActorLocation()) * FVector(1.0, 1.0, 0.0) + FVector(0.75, 0.0, 0.45), 60.0, 14.f))) { if (PhoneSpot != nullptr) { AutoLook(Who, PhoneSpot->GetActorLocation()); } AutoNext(0.8f); } break;
	case 35: AutoDo(Who, PhoneSpot, In.bPhone, TEXT("answers it"), 1.f); break;
	case 36: AutoStage = 40; break;
	case 40: AutoNext(14.f); break;
	case 41: AutoShot(TEXT("six hours")); AutoNext(0.f); break;
	case 42: if (AutoUntil(LastStep >= EStep::Leave, 180.f)) { AutoStage = 50; AutoClock = 0.f; } break;
	case 50: if (AutoUntil(bRope, 60.f)) { AutoPlace = 0; AutoNext(0.5f); } break;
	case 51: if (ThingSpots.Num() > 4 && ThingSpots[4] != nullptr) { AutoLook(Who, ThingSpots[4]->GetActorLocation()); } AutoNext(1.2f); break;
	case 52: AutoShot(TEXT("not what you would like")); AutoNext(0.5f); break;
	case 53:
	{
		static const int32 Wanted[] = {0, 1, 2, 3};
		if (AutoPlace >= 4 || !ThingSpots.IsValidIndex(Wanted[AutoPlace])) { AutoStage = 55; AutoClock = 0.f; break; }
		ATDMissionSpot* S = ThingSpots[Wanted[AutoPlace]];
		const int32 Keep = AutoPlace;
		AutoLook(Who, S->GetActorLocation());
		if (AutoUse(Who, S, TEXT("takes it"))) { AutoPlace = Keep + 1; }
		AutoWait = 3.2f;
		break;
	}
	case 55: if (WayOut == nullptr || AutoWalk(Who, Local(WayOut->GetActorLocation()) * FVector(1.0, 1.0, 0.0) + FVector(0.9, 0.0, 0.5), 60.0, 14.f)) { if (WayOut != nullptr) { AutoLook(Who, WayOut->GetActorLocation()); } AutoNext(0.8f); } break;
	case 56: AutoDo(Who, WayOut, In.bClips, TEXT("the way out"), 1.f); break;
	case 57: if (AutoUntil(LastStep >= EStep::Lamp, 60.f)) { AutoStage = 60; AutoClock = 0.f; } break;
	case 60: LooksAt(LampAt); AutoNext(4.f); break;
	case 61: AutoShot(TEXT("who is it for")); AutoNext(0.f); break;
	case 62: if (AutoUntil(LastStep >= EStep::Done, 90.f)) { AutoNext(0.4f); } break;
	default: AutoEnds(Who, UTF8_TO_TCHAR(A44::StepName(LastStep))); break;
	}
}
