// THE DROP - mission 3.2 in its level. See TDMissionNightWork.h.
#include "Mission/TDMissionNightWork.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Body/TDColdComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/LightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/SpotLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "Cast/TDHumanComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Mission/TDDropStone.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "TDCharacter.h"
#include "Rope/TDRopeVisual.h"
#include "UI/TDPictureTaken.h"

namespace
{
	namespace A32 = TD::Mission::NightWork;

	FAutoConsoleCommandWithWorldAndArgs CommandM32(TEXT("TD_M32"), TEXT("Mission 3.2: TD_M32 step | goto <step> | auto [quit] [caught]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionNightWork> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m32] no mission 3.2 in this level"));
		}));

	constexpr double RimUp32 = 108.0;                               // m over the shelf
	constexpr double Ledge32 = 1.75;                                // how wide the shelf is
	constexpr float Adapting32 = 26.f;                              // s until his eyes are as good as they get
	constexpr float LitEV32 = -0.6f, DarkEV32 = -3.4f;
	constexpr double EyeOff32 = 8.0;                                // m that the camera stays off the wall
	constexpr double ManAt32 = 66.0, ManOut32 = 3.0;
	const FVector Foot32(-0.45, -59.7, 0.0);                          // where they begin: the foot of the back door
}

ATDMissionNightWork::ATDMissionNightWork()
{
	Number = TEXT("3.2");
	Short = TEXT("m32");
	Id = TEXT("M32");
	Sounds = TEXT("Night");
	Taken = CreateDefaultSubobject<UTDPictureTaken>(TEXT("Taken"));
}

void ATDMissionNightWork::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

void ATDMissionNightWork::BeginPlay()
{
	Super::BeginPlay();
	OwnSpots({TapeSpot.Get(), MudSpot.Get(), GaugeSpot.Get()});
	for (AActor* Later : {Bit.Get(), Slurry.Get(), Shine.Get()}) { Shown(Later, false); }
	TD::Mission::NightShift::Times T;
	T.To = Reaches;
	Shift = TD::Mission::NightShift(T);
	ManRope = TDRopeVisual::Make(this, TEXT("ManRope32"));
	Shown(Man, false);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.2: Priya %s, man %s, bit %s, lamp %s, camera %s, %d numbers"), *GetNameSafe(Priya), *GetNameSafe(Man), *GetNameSafe(Bit), *GetNameSafe(Lamp), *GetNameSafe(Eye), Numbers.Num());
}

void ATDMissionNightWork::Bound(ATDCharacter* Who)
{
	Logic = A32::Mission();
	if (Who->HeadLamp != nullptr)
	{
		Who->HeadLamp->SetMode(TD::Gear::LampMode::White);
		Who->HeadLamp->SetDarkestExposure(LitEV32);
	}
	if (Who->Cold != nullptr) { Who->Cold->AirC = 7.f; Who->Cold->WindKmh = 4.f; }
	if (Priya != nullptr) { Priya->Follow(TFunction<double(const FVector&)>()); }
}

// ------------------------------------------------------------------ the shelf
FVector ATDMissionNightWork::On(double At, double From, double Up) const
{
	const double A = At / Bends, R = Bends - From;
	return FVector(R * FMath::Sin(A), Bends - R * FMath::Cos(A), Up);
}

double ATDMissionNightWork::AlongOf(const FVector& M) const { return Bends * FMath::Atan2(M.X, Bends - M.Y); }
double ATDMissionNightWork::OutOf(const FVector& M) const { return Bends - FMath::Sqrt(M.X * M.X + (Bends - M.Y) * (Bends - M.Y)); }
double ATDMissionNightWork::Faces(double At) const { return FMath::RadiansToDegrees(At / Bends); }

double ATDMissionNightWork::Cover(double At, double From, bool bLow) const
{
	if (At > Tub.X - 0.3 && At < Tub.Y + 0.3 && From < 0.75) { return bLow ? 1.0 : 0.55; }              // behind it, that is between it and the rock
	if (At > Niche.X && At < Niche.Y && From < 0.15) { return 1.0; }
	return 0.0;
}

// ------------------------------------------------------------------ what he uses
void ATDMissionNightWork::HandleSpot(ATDMissionSpot* Spot)
{
	const ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	const FVector Where = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.2 used: %s"), *Spot->SpotId.ToString());
	if (Spot == TapeSpot)
	{
		static const TCHAR* const Next32[] = {TEXT(""), TEXT("round the back of the harness"), TEXT("round the right leg"), TEXT("round the left leg"), TEXT("round the right sleeve"), TEXT("round the left sleeve")};
		Bare = FMath::Max(0, Bare - 1);
		Sound(TEXT("Tape"), Who->GetPawnViewLocation() - FVector(0.0, 0.0, 30.0), 0.9f, FMath::FRandRange(0.92f, 1.06f));
		if (Bare > 0) { Spot->SpotName = FText::FromString(Next32[Bare]); }
		else { UsedUp(Spot); }
	}
	else if (Spot == MudSpot) { bMud = true; UsedUp(Spot); Sound(TEXT("Mud"), Where, 0.9f); if (Priya != nullptr) { Priya->SetLamp(false); } SmearsHelmet(); }
	else if (Spot == GaugeSpot)
	{
		bShot = true;
		UsedUp(Spot);
		Sound(TEXT("LowBank/Shutter"), Who->GetPawnViewLocation(), 0.8f);
		// the number is on its front: he aims at that, and has the whole case in it
		Taken->Take(Who->GetPawnViewLocation(), Where + (Who->GetPawnViewLocation() - Where).GetSafeNormal2D() * 14.0 - FVector(0.0, 0.0, 9.0), 25.0, 180.0, false, FText::FromString(TEXT("1967   SAVED")), {});
	}
}

// ------------------------------------------------------------------ the drill
void ATDMissionNightWork::TickDrill(float DeltaSeconds, ATDCharacter* Who)
{
	const FVector At = Here(Under + FVector(0.0, 0.0, Roof));
	if (!bDrills)
	{
		// from far, through the rock: louder the nearer he comes to where it is going to be
		const double Near = FMath::SmoothStep(30.0, 4.0, FVector::Dist2D(Him, Under));
		Loop(TEXT("InRock"), At, LastStep == EStep::Level ? static_cast<float>(0.15 + 0.85 * Near) : 0.f);
		return;
	}
	DrillFor += DeltaSeconds;
	constexpr float Comes = 1.6f, Down = 5.6f, Turns = 11.f, Up = 16.f;
	const double Tip = DrillFor < Comes ? Roof + 0.1 : DrillFor < Down ? FMath::Lerp(Roof, 0.55, (DrillFor - Comes) / (Down - Comes)) : DrillFor < Turns ? 0.55 : FMath::Lerp(0.55, Roof + 0.4, FMath::Min(1.f, (DrillFor - Turns) / (Up - Turns)));
	const bool bTurns = DrillFor < Up;
	if (Bit != nullptr)
	{
		if (DrillFor > Comes && !bThrough) { Shown(Bit, true); Shown(Slurry, true); }
		if (DrillFor > Up + 0.5f && !bGone) { Shown(Bit, false); }
		const FVector Shake = bTurns ? FMath::VRand() * 0.35 : FVector::ZeroVector;
		Bit->SetActorLocationAndRotation(Here(Under + FVector(0.0, 0.0, Tip)) + Shake, FRotator(0.0, 720.0 * DrillFor, 0.0));
	}
	if (DrillFor > Comes && !bThrough)
	{
		bThrough = true;
		Sound(TEXT("Through"), At, 1.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.2: it comes through"));
	}
	if (bThrough && Slurry != nullptr)
	{
		UStaticMeshComponent* Skin = SlurryLooks.IsEmpty() ? Slurry->FindComponentByClass<UStaticMeshComponent>() : nullptr;
		for (int32 I = 0; Skin != nullptr && I < Skin->GetNumMaterials(); ++I) { SlurryLooks.Add(Skin->CreateDynamicMaterialInstance(I)); }
		// as much as the bit brings; when it has gone the hole runs dry, and what lies on the floor has spread as far as it will
		const float Runs = bTurns ? FMath::Min(1.f, 0.35f + 0.5f * (DrillFor - Comes)) : FMath::Clamp(1.f - 0.045f * (DrillFor - Up), 0.10f, 1.f);
		const float Lies = FMath::Clamp(FMath::Sqrt(FMath::Max(0.f, DrillFor - Comes) / 17.f), 0.08f, 1.f);
		for (const TWeakObjectPtr<UMaterialInstanceDynamic>& Look : SlurryLooks)
		{
			if (!Look.IsValid()) { continue; }
			Look->SetScalarParameterValue(TEXT("Amount"), Runs);
			Look->SetScalarParameterValue(TEXT("Spread"), Lies);
			Look->SetScalarParameterValue(TEXT("Glow"), bGone ? 4.f : 0.f);
		}
	}
	Loop(TEXT("InRock"), At, bTurns ? (bThrough ? 0.45f : 1.f) : 0.f);
	Loop(TEXT("InAir"), Here(Under + FVector(0.0, 0.0, Tip + 0.5)), bThrough && bTurns ? 1.f : 0.f, DrillFor > Turns ? 0.86f : 1.f);
	Loop(TEXT("Slurry"), At, bThrough ? static_cast<float>(FMath::Clamp(1.2 - 0.05 * (DrillFor - Up), 0.10, 1.0)) : 0.f);
	if (DrillFor > Up + 1.f && !bGone)
	{
		bGone = true;
		Shown(Shine, true);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.2: and has gone up again"));
	}
	Loop(TEXT("Radio"), At + FVector(0.0, 0.0, 40.0), bGone && LastStep <= EStep::Window ? 0.35f : 0.f);
	(void)Who;
}

// ------------------------------------------------------------------ the night shift
void ATDMissionNightWork::TickShift(float DeltaSeconds, ATDCharacter* Who)
{
	const bool bOnShelf = Him.Y > -1.6 && S > -1.5 && LastStep >= EStep::Window && LastStep <= EStep::Man;
	Shift.Tick(DeltaSeconds);
	Shift.TickEye(DeltaSeconds);

	// the lamp that turns, from the far side of the rim
	const double LampS = Shift.GetLampAt();
	if (Lamp != nullptr)
	{
		const FVector To = Here(On(FMath::Clamp(LampS, -12.0, Reaches + 12.0), 0.4, 0.8));
		Lamp->SetActorRotation((To - Lamp->GetActorLocation()).Rotation());
		Lamp->GetLightComponent()->SetVisibility(Shift.IsLampHere());
	}

	// the camera: it flies the wall off all night; once he is on its strip it is that strip's turn
	const double Before = EyeZ;
	EyeS = Shift.GetEyeX();
	EyeZ = Shift.GetEyeZ();
	// before its turn has come it is busy further on, where he sees its lamp on the wall and hears it; afterwards behind him
	if (LastStep < EStep::Eye) { EyeS = FMath::Max(EyeS, FMath::Max(S, 0.0) + 26.0); }
	else if (!bEyeComes) { EyeS = FMath::Min(S + 14.0, Reaches - 3.0); }
	if (bEyeComes)
	{
		EyeFor += DeltaSeconds;
		constexpr float Rises = 1.6f;
		if (Holds > 0.f) { Holds -= DeltaSeconds; EyeFor -= DeltaSeconds; }
		EyeS = EyeFor < 3.f ? FMath::Lerp(S + 14.0, S, FMath::SmoothStep(0.f, 3.f, EyeFor)) : LastS;
		EyeZ = EyeFor < 3.f ? -10.0 : FMath::Min(-10.0 + Rises * (EyeFor - 3.0), 15.0);
		if (Before < 1.2 && EyeZ >= 1.2 && !bEyeOver) { Holds = 6.f; Sound(TEXT("EyeStops"), Eye != nullptr ? Eye->GetActorLocation() : Here(On(S, EyeOff32, 1.2)), 0.8f); EyeZ = 1.25; }
		if (EyeZ > 12.0 && !bEyeOver) { bEyeOver = true; UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.2: the camera has gone by; it was sure of %.0f per cent"), 100.0 * Camera.Get()); }
	}
	if (!bEyeComes || EyeFor < 3.f) { LastS = S; }
	if (Eye != nullptr)
	{
		const FVector At = On(EyeS, EyeOff32 + 0.15 * FMath::Sin(1.3 * GetWorld()->GetTimeSeconds()), EyeZ + 0.10 * FMath::Sin(1.9 * GetWorld()->GetTimeSeconds()));
		Eye->SetActorLocationAndRotation(Here(At), FRotator(2.0 * FMath::Sin(0.8 * GetWorld()->GetTimeSeconds()), GetActorRotation().Yaw + Faces(EyeS) - 90.0, 1.5 * FMath::Sin(1.1 * GetWorld()->GetTimeSeconds())));
	}

	// who sees him
	bLampOff = Who->HeadLamp == nullptr || Who->HeadLamp->GetLamp().GetMode() == TD::Gear::LampMode::Off;
	const bool bRed = Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() == TD::Gear::LampMode::Red;
	if (bOnShelf && !bSeen && DarkFor < 0.f && LastStep >= EStep::Shelf)
	{
		const bool bLow = Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() < 70.f;
		TD::Mission::Sight A;
		A.Lux = Shift.GetLux(S);
		A.OwnCandela = bLampOff ? 0.0 : bRed ? 3.0 : 40.0;
		A.Strips = static_cast<double>(Bare) / A32::StripCount;
		A.Moves = Speed;
		A.Covered = Cover(S, Out, bLow);
		TD::Mission::Looker L;
		L.Away = RimUp32;
		Rim.Tick(DeltaSeconds, TD::Mission::Plain(A, L));
		TD::Mission::Looker M;
		const FVector E = On(EyeS, EyeOff32, EyeZ), D = Him + FVector(0.0, 0.0, 1.0) - E;
		M.Away = D.Size();
		M.bMachine = true;
		M.Haze = 0.01;
		M.Wide = 34.0;
		const FVector Ahead = On(EyeS, 0.0, EyeZ) - E;
		M.Off = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(D.GetSafeNormal(), Ahead.GetSafeNormal()), -1.0, 1.0)));
		TD::Mission::Sight B = A;
		B.Lux = 5000.0 / FMath::Max(D.SizeSquared(), 1.0);
		Camera.Tick(DeltaSeconds, M.Away < 22.0 ? TD::Mission::Plain(B, M) : 0.0);
		if (Rim.IsSeen() || Camera.IsSeen())
		{
			bSeen = true;
			DarkFor = 5.2f;
			Sound(TEXT("Seen"), Who->GetPawnViewLocation(), 0.9f);
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.2: seen by %s at %.1f m, %.1f m/s, %.0f lx, %d strips bare, cover %.1f"), Camera.IsSeen() ? TEXT("the camera") : TEXT("the rim"), S, Speed, A.Lux, Bare, A.Covered);
		}
	}

	// loose stones: whoever walks there upright kicks one over
	for (int32 I = 0; I < Loose.Num(); ++I)
	{
		if (!bOnShelf || Kicked.Contains(I) || FMath::Abs(S - Loose[I]) > 0.7 || Speed < 1.0 || Out < 0.55) { continue; }
		Kicked.Add(I);
		++Stones;
		const double Takes = TD::Mission::HeardAfter(40.0);
		bHeard = !Shift.Covers(Takes);
		Falls.Add(TPair<float, bool>(static_cast<float>(Takes), bHeard));
		Sound(TEXT("Kick"), Here(On(Loose[I], 1.6, 0.0)), 0.8f, FMath::FRandRange(0.92f, 1.08f));
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.2: a stone goes over at %.0f m; %s"), Loose[I], bHeard ? TEXT("somebody hears it") : TEXT("the drill is louder"));
	}
	for (int32 I = Falls.Num() - 1; I >= 0; --I)
	{
		if ((Falls[I].Key -= DeltaSeconds) > 0.f) { continue; }
		Sound(TEXT("Splash"), Here(On(S, 6.0, -30.0)), Falls[I].Value ? 0.9f : 0.5f);
		Falls.RemoveAt(I);
	}

	// what one hears of them
	const bool bOutside = Him.Y > -8.0 && LastStep >= EStep::Window;
	const float Open = bOutside && !bIn ? static_cast<float>(FMath::SmoothStep(-8.0, 0.0, Him.Y)) : 0.f;
	Loop(TEXT("Rig"), Here(FVector(RigAt.X, RigAt.Y, 40.0)), Open * (Shift.IsLoud() ? 0.95f : 0.10f), Shift.IsLoud() ? 1.f : 0.7f);
	Loop(TEXT("Rain"), Here(On(S, 6.0, 2.0)), 0.55f * Open);
	const double Far = Eye != nullptr ? FVector::Dist(Eye->GetActorLocation(), Who->GetActorLocation()) / 100.0 : 99.0;
	Loop(TEXT("Hum"), Eye != nullptr ? Eye->GetActorLocation() : Here(On(EyeS, EyeOff32, EyeZ)), Open * static_cast<float>(FMath::Clamp(10.0 / FMath::Max(Far, 6.0), 0.05, 1.2)), static_cast<float>(1.0 + 0.03 * FMath::Sin(2.0 * GetWorld()->GetTimeSeconds())));

	// his eyes
	if (Who->HeadLamp != nullptr)
	{
		const float Was = Adapts;
		const bool bDark = bLampOff && LastStep >= EStep::Window;
		Adapts = FMath::Clamp(Adapts + (bDark ? DeltaSeconds / Adapting32 : -DeltaSeconds / 1.5f), 0.f, 1.f);
		if (!FMath::IsNearlyEqual(Was, Adapts, 1.0e-4f)) { Who->HeadLamp->SetDarkestExposure(FMath::Lerp(LitEV32, DarkEV32, FMath::Pow(Adapts, 0.7f))); }
	}
}

// Grey clay with two hands over what was white
void ATDMissionNightWork::SmearsHelmet()
{
	UTDHumanComponent* Hers = Priya != nullptr ? Priya->GetHuman() : nullptr;
	if (Hers == nullptr) { return; }
	Hers->PaintHat(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Characters/Priya/Kit/MI_Priya_HelmetMud.MI_Priya_HelmetMud"), nullptr, LOAD_Quiet | LOAD_NoWarn));
}

// ------------------------------------------------------------------ the man on the rope
void ATDMissionNightWork::TickMan(float DeltaSeconds)
{
	if (!bManComes || bManGone) { return; }
	ManFor += DeltaSeconds;
	constexpr double Slow = 1.5;
	if (!bManHere) { ManZ = FMath::Max(24.0 - Slow * ManFor, 0.9); if (ManZ <= 0.91) { bManHere = true; } }
	else if (bManGoes) { ManZ += 1.1 * DeltaSeconds; }
	if (Man != nullptr)
	{
		if (ManFor <= DeltaSeconds * 1.5f) { Shown(Man, true); Man->SetActorEnableCollision(false); }
		const FRotator Turned(0.0, GetActorRotation().Yaw + Faces(ManAt32) - 90.0 + 9.0 * FMath::Sin(0.5 * ManFor), 0.0);
		// where his feet would stand; the rope goes up from the clamp on his chest, a hand's length before him
		const FVector Line = Here(On(ManAt32, ManOut32, ManZ - 0.28));
		const double Clamp = bManHangs ? 119.0 : 108.0;
		Man->SetActorLocationAndRotation(Line - (bManHangs ? Turned.Vector() * 19.6 : FVector::ZeroVector) + FVector(0.0, 0.0, 90.0), Turned);
		TArray<FTransform> Pieces;
		TDRopeVisual::AddRope({Line + FVector(0.0, 0.0, Clamp), Line + FVector(0.0, 0.0, 6000.0)}, 1.1, Pieces);
		TDRopeVisual::AddRope({Line + FVector(0.0, 0.0, Clamp), Line + FVector(3.0, 4.0, 20.0), Line + FVector(4.0, 6.0, -900.0)}, 1.1, Pieces);
		TDRopeVisual::Show(ManRope, Pieces);
	}
	if (bManGoes && ManZ > 13.0)
	{
		bManGone = true;
		Shown(Man, false);
		TDRopeVisual::Show(ManRope, {});
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.2: he has gone up"));
	}
}

// From the last dark place: the night begins again there, and what they have seen they have not seen.
void ATDMissionNightWork::Again(ATDCharacter* Who)
{
	bSeen = false;
	Rim.Forget();
	Camera.Forget();
	Kicked.Reset();
	Falls.Reset();
	Stones = 0;
	bEyeComes = bEyeOver = bManComes = bManHere = bManGoes = bManGone = false;
	EyeFor = ManFor = Holds = 0.f;
	ManZ = 24.0;
	Shown(Man, false);
	LastStep = Logic.Again();
	const double At = LastStep == EStep::Shelf ? 0.6 : LastStep == EStep::Gap ? 32.0 : LastStep == EStep::Eye ? 38.6 : 49.5;
	const double From = LastStep == EStep::Man ? 0.0 : 0.6;
	Shift.Set(20.0);                                              // the lamp has just gone by, and it is loud
	Goes(Who, On(At, From), On(At + 6.0, 0.6, 1.4));
	Stands(Priya, On(At - 1.2, 0.5), Faces(At));
	if (Priya != nullptr) { Priya->Follow(TFunction<double(const FVector&)>()); }
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); }
	Adapts = 0.98f;
	Fade(1.f, 0.f, 1.6f, false);
}

// ------------------------------------------------------------------ every frame
void ATDMissionNightWork::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	S = AlongOf(Him);
	Out = OutOf(Him);
	Speed = Who->GetVelocity().Size2D() / 100.0;
	bWindow |= Him.Y > -2.2;
	bIn |= LastStep == EStep::Man && S > Reaches - 1.2 && Out < -1.4;
	if (!bTags && LastStep == EStep::Heading && Numbers.Num() > 0 && Numbers.Last() != nullptr) { bTags = !bLampOff && FVector::Dist(Numbers.Last()->GetActorLocation(), Who->GetPawnViewLocation()) < 210.0; }
	if (!bBox && LastStep == EStep::Heading && bTags && GaugeSpot != nullptr) { bBox = FVector::Dist(GaugeSpot->GetActorLocation(), Who->GetPawnViewLocation()) < 290.0; }

	A32::Input In;
	In.Bare = Bare;
	In.bMud = bMud;
	In.bLevel = Him.Y > Foot32.Y + 5.0;
	In.bUnderDrill = Him.Y > Under.Y - 3.4;
	In.bDrillThrough = bThrough;
	In.bDrillGone = bGone;
	In.bWindow = bWindow;
	In.bLampOff = bLampOff;
	In.Adapted = Adapts;
	In.Along = Him.Y > -1.6 ? S : 0.0;
	In.bCovered = Cover(S, Out, true) > 0.9;
	In.LampIn = Shift.GetLampIn(S);
	In.Stones = Stones;
	In.bHeard = bHeard;
	In.bEyeOver = bEyeOver;
	In.bManHere = bManHere;
	In.bManGone = bManGone;
	In.bIn = bIn;
	In.bTags = bTags;
	In.bBox = bBox;
	In.bShot = bShot;
	In.bSeen = bSeen;
	In.bSpoken = IsSpoken(Who);
	In.bBusy = IsBusy(Who);
	if (HomeIn <= 0.f && (DarkFor < 0.f || bSeen))
	{
		const std::vector<A32::Cue> Cues = Logic.Tick(DeltaSeconds, In);
		for (const A32::Cue& Cue : Cues) { Act(Cue, Who); }
	}
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.2 step: %s; %s"), UTF8_TO_TCHAR(A32::StepName(LastStep)), *Tells());
	}
	if (bSeen && DarkFor > 1.8f && DarkFor - DeltaSeconds <= 1.8f) { Fade(0.f, 1.f, 1.2f, true); }
	if (DarkFor >= 0.f && (DarkFor -= DeltaSeconds) < 0.f)
	{
		DarkFor = -1.f;
		if (bSeen) { Again(Who); }
	}
	Open(TapeSpot, LastStep == EStep::Tape && Bare > 0);
	Open(MudSpot, LastStep == EStep::Tape && Bare == 0);
	Open(GaugeSpot, LastStep == EStep::Heading && bBox && !bShot);
	TickDrill(DeltaSeconds, Who);
	TickShift(DeltaSeconds, Who);
	TickMan(DeltaSeconds);
}

void ATDMissionNightWork::Act(const A32::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A32::CueKind::Say:
	case A32::CueKind::Shout:
	case A32::CueKind::Whisper:
	case A32::CueKind::His: Says(Who, Text, false); break;
	case A32::CueKind::Radio: Says(Who, Text, true); break;
	case A32::CueKind::FromAbove: Sound(TEXT("Speaker"), Here(FVector(0.0, 40.0, 60.0)), 0.8f); Says(Who, Text, false); break;
	case A32::CueKind::Prompt: Prompts(Who, Text, UTF8_TO_TCHAR(Cue.PadText.c_str())); break;
	case A32::CueKind::DrillComes: bDrills = true; DrillFor = 0.f; break;
	case A32::CueKind::EyeComes: bEyeComes = true; EyeFor = 0.f; Camera.Forget(); UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.2: the camera comes to his strip, at %.0f m"), S); break;
	case A32::CueKind::ManComes: bManComes = true; ManFor = 0.f; Sound(TEXT("RopeDown"), Here(On(ManAt32, ManOut32, 8.0)), 0.8f); break;
	case A32::CueKind::ManGoes: bManGoes = true; break;
	case A32::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.2 done; %d strips were bare"), Bare);
		Ends(Who, TEXT("NIGHT WORK\nELEVEN PEOPLE, AND NOBODY SAW A THING"));
		break;
	}
}

// ------------------------------------------------------------------ TD_M32
FString ATDMissionNightWork::Tells() const
{
	return FString::Printf(TEXT("step %s, he at %s, %.1f m along, %.1f out, %d bare, eyes %.2f, rim %.2f, camera %.2f"), UTF8_TO_TCHAR(A32::StepName(Logic.GetStep())), *Him.ToCompactString(), S, Out, Bare, Adapts, Rim.Get(), Camera.Get());
}

bool ATDMissionNightWork::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep To = A32::StepFromName(TCHAR_TO_UTF8(*Name));
	if (To == EStep::Done) { return false; }
	if (To > EStep::Tape) { Bare = 0; bMud = true; SmearsHelmet(); }
	if (To > EStep::Drill) { bDrills = bThrough = bGone = true; DrillFor = 60.f; Shown(Shine, true); Shown(Slurry, true); }
	if (To >= EStep::Wait && Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(To == EStep::Heading ? TD::Gear::LampMode::White : TD::Gear::LampMode::Off); }
	if (To >= EStep::Wait) { bWindow = true; }
	if (To > EStep::Wait && To < EStep::Heading) { Adapts = 0.99f; }
	const FVector At = To == EStep::Tape ? Foot32 + FVector(0.0, 1.0, 0.0) : To == EStep::Level ? Foot32 + FVector(0.0, 6.0, 0.0) : To == EStep::Drill ? Under - FVector(0.0, 4.0, 0.0) : To == EStep::Window ? FVector(0.0, -8.0, 0.0) : To <= EStep::Shelf ? On(0.5, 0.3) :
		To == EStep::Gap ? On(31.5, 0.5) : To == EStep::Eye ? On(38.6, 0.6) : To == EStep::Man ? On(49.5, 0.0) : On(Reaches, -2.4);
	Goes(Who, At, To <= EStep::Window ? At + FVector(0.0, 6.0, 1.5) : To == EStep::Heading ? On(Reaches, -8.0, 1.2) : On(AlongOf(At) + 6.0, 0.6, 1.4));
	if (To == EStep::Heading) { bIn = bManGone = true; }
	Stands(Priya, At + (To <= EStep::Window ? FVector(0.6, -1.3, 0.0) : On(AlongOf(At) - 1.3, 0.4) - At), To <= EStep::Window ? 90.0 : Faces(AlongOf(At)));
	if (Priya != nullptr) { Priya->Follow(TFunction<double(const FVector&)>()); }
	for (const A32::Cue& C : Logic.GoTo(To)) { Act(C, Who); }
	LastStep = Logic.GetStep();
	return true;
}

int32 ATDMissionNightWork::AutoFrom(const TArray<FString>& Words)
{
	bAutoCaught = Words.Contains(TEXT("caught"));
	static const int32 From32[] = {0, 8, 10, 14, 17, 20, 30, 34, 42, 50, 99};
	return From32[static_cast<int32>(Logic.GetStep())];
}

void ATDMissionNightWork::TickAuto(float /*DeltaSeconds*/, ATDCharacter* Who)
{
	if (AutoWait > 0.f || bSeen) { return; }
	const auto Off = [Who](bool bOff) { if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(bOff ? TD::Gear::LampMode::Off : TD::Gear::LampMode::White); } };
	// along the shelf as somebody does it who listens to Dr Shah: while it is loud, and stands still when the lamp is near
	const auto Creep = [this, Who](double To, float Longest)
	{
		if (S > To) { return true; }
		if (AutoClock > Longest) { UE_LOG(LogTemp, Display, TEXT("[TD m32] auto: NOT along to %.0f m, %s"), To, *Tells()); return true; }
		const double In = Shift.GetLampIn(S);
		if (In < 2.2) { return false; }
		return AutoWalk(Who, On(FMath::Min(S + 2.0, To + 0.6), 0.5), 12.0, 200.f, 0.62f) && false;
	};
	switch (AutoStage)
	{
	case 0: if (AutoUntil(AutoClock > 4.f, 6.f)) { AutoLook(Who, Priya != nullptr ? Priya->GetActorLocation() + FVector(0.0, 0.0, 60.0) : Here(Foot32)); AutoNext(1.f); } break;
	case 1: AutoShot(TEXT("you're glowing")); AutoNext(16.f); break;
	case 2: if (Bare <= 0) { AutoNext(1.f); break; } AutoPlace = AutoPlace % 8; AutoClock = FMath::Min(AutoClock, 10.f); AutoDo(Who, TapeSpot, false, TEXT("a strip of tape"), 0.f); break;
	case 3: AutoShot(TEXT("nothing shines")); AutoNext(7.f); break;
	case 4: AutoDo(Who, MudSpot, bMud, TEXT("mud on her helmet"), 1.f); break;
	case 5: AutoShot(TEXT("she was wearing an egg")); AutoNext(1.f); break;
	case 6: AutoStage = 8; AutoClock = 0.f; break;
	case 8: if (AutoWalk(Who, FVector(0.0, Under.Y - 9.0, 0.0), 60.0, 60.f)) { AutoNext(1.f); } break;
	case 9: AutoLook(Who, Here(Under + FVector(0.0, 0.0, 0.0))); AutoShot(TEXT("the level")); AutoNext(1.f); break;
	case 10: if (LastStep >= EStep::Drill || AutoWalk(Who, Under - FVector(0.0, 2.6, 0.0), 30.0, 30.f)) { AutoLook(Who, Here(Under + FVector(0.0, 0.0, 1.5))); if (AutoUntil(bThrough, 14.f)) { AutoNext(2.4f); } } break;
	case 11: AutoLook(Who, Here(Under + FVector(0.0, 0.0, 1.4))); AutoShot(TEXT("it comes through")); AutoNext(1.f); break;
	case 12: if (AutoUntil(bGone, 30.f)) { AutoLook(Who, Here(Under + FVector(0.0, 0.0, Roof))); AutoNext(1.5f); } break;
	case 13: AutoShot(TEXT("one of a hundred and twelve")); AutoNext(1.f); break;
	case 14: if (AutoUntil(LastStep >= EStep::Window, 60.f)) { AutoNext(0.f); } break;
	case 15: if (AutoWalk(Who, FVector(0.0, 0.5, 0.0), 30.0, 60.f)) { Off(true); AutoLook(Who, Here(FVector(12.0, 40.0, 70.0))); AutoNext(4.f); } break;
	case 16: AutoShot(TEXT("the people on the edge")); AutoNext(1.f); break;
	case 17: if (AutoUntil(LastStep >= EStep::Shelf, 130.f)) { AutoLook(Who, Here(On(14.0, 0.3, 0.8))); AutoNext(1.f); } break;
	case 18: AutoShot(TEXT("he can see the whole shelf")); AutoNext(1.f); break;
	case 19: AutoStage = 20; AutoClock = 0.f; break;
	case 20:
		if (bAutoCaught) { if (Shift.GetLux(S) > 5.0 || S > 13.0) { bAutoCaught = !Rim.IsSeen() && S < 13.0; } AutoWalk(Who, On(S + 3.0, 0.7), 12.0, 90.f, 1.f); break; }
		if (Creep(15.0, 200.f)) { AutoLook(Who, Here(On(24.0, 0.4, 0.8))); AutoNext(0.5f); }
		break;
	case 21: AutoShot(TEXT("behind the tub")); AutoNext(0.5f); break;
	case 22: if (AutoUntil(Shift.GetLampIn(S) < 0.1, 45.f)) { AutoNext(0.4f); } break;
	case 23: AutoShot(TEXT("the lamp goes over")); AutoNext(2.f); break;
	case 24: if (Creep(32.6, 260.f)) { AutoNext(0.3f); } break;
	case 25: AutoStage = 30; AutoClock = 0.f; break;
	case 30: AutoLook(Who, Here(On(36.0, 0.5, -0.4))); AutoNext(1.f); break;
	case 31: AutoShot(TEXT("there's no floor")); AutoNext(4.f); break;
	case 32: if (S > A32::GapEnds + 0.6 || AutoWalk(Who, On(A32::GapEnds + 1.2, 0.35), 30.0, 40.f, 0.5f)) { AutoNext(0.5f); } break;
	case 33: AutoStage = 34; AutoClock = 0.f; break;
	case 34: if (Creep(A32::EyeAt + 0.3, 200.f)) { AutoLook(Who, Here(On(S, EyeOff32, 0.6))); AutoNext(0.5f); } break;
	case 35: if (AutoUntil(Holds > 0.f, 40.f)) { AutoLook(Who, Eye != nullptr ? Eye->GetActorLocation() : Here(On(S, EyeOff32, 1.2))); AutoNext(1.5f); } break;
	case 36: AutoShot(TEXT("it looks straight at him")); AutoNext(1.f); break;
	case 37: if (AutoUntil(LastStep >= EStep::Man, 60.f)) { AutoNext(0.5f); } break;
	case 38: AutoStage = 42; AutoClock = 0.f; break;
	case 42: if (Creep(A32::ManAt - 5.4, 260.f)) { AutoLook(Who, Here(On(ManAt32, ManOut32, 6.0))); AutoNext(1.f); } break;
	case 43: if (AutoUntil(bManHere, 40.f)) { AutoLook(Who, Here(On(ManAt32, ManOut32, 1.6))); AutoNext(2.f); } break;
	case 44: AutoShot(TEXT("Lena?")); AutoNext(1.f); break;
	case 45: if (AutoUntil(bManGone, 90.f)) { AutoNext(1.f); } break;
	case 46: if (Creep(Reaches - 0.4, 200.f)) { AutoNext(0.2f); } break;
	case 47: if (AutoWalk(Who, On(Reaches, -2.6), 40.0, 20.f)) { AutoNext(3.f); } break;
	case 48: AutoStage = 50; AutoClock = 0.f; break;
	case 50: Off(false); if (Numbers.Num() > 0 && Numbers.Last() != nullptr) { const FVector N = Local(Numbers.Last()->GetActorLocation()); if (!AutoWalk(Who, FVector(N.X, N.Y, 0.0) + (On(Reaches, 0.0) - On(Reaches, -1.0)) * 0.9, 40.0, 24.f)) { break; } AutoLook(Who, Numbers.Last()->GetActorLocation()); } if (AutoUntil(bTags, 12.f)) { AutoNext(1.f); } break;
	case 51: AutoShot(TEXT("nine, and ten")); AutoNext(2.f); break;
	case 52: if (GaugeSpot != nullptr) { const FVector G = Local(GaugeSpot->GetActorLocation()); if (!AutoWalk(Who, FVector(G.X, G.Y, 0.0) + (On(Reaches, 0.0) - On(Reaches, -1.0)) * 1.2, 40.0, 24.f)) { break; } AutoLook(Who, GaugeSpot->GetActorLocation()); } AutoNext(12.f); break;
	case 53: AutoShot(TEXT("that isn't hers")); AutoNext(8.f); break;
	case 54: AutoDo(Who, GaugeSpot, bShot, TEXT("a picture of the gauge"), 1.4f); break;
	case 55: AutoShot(TEXT("a number that goes down")); AutoNext(1.f); break;
	case 56: if (AutoUntil(HomeIn > 0.f, 60.f)) { AutoNext(8.f); } break;
	default: if (AutoStage < 99) { AutoStage = 99; AutoPlace = 0; } AutoEnds(Who, UTF8_TO_TCHAR(A32::StepName(LastStep))); break;
	}
}
