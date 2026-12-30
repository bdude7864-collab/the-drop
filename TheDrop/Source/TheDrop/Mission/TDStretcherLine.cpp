// THE DROP - stretcher guide line and lowering carriage. See TDStretcherLine.h.
#include "Mission/TDStretcherLine.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Rope/TDRopeVisual.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"

namespace
{
	bool bWarnedNoEmptyMesh = false;
	bool bWarnedNoLoadedMesh = false;
	bool bWarnedNoKnockAudio = false;
	constexpr double GuideRopeDiaCm = 1.1;
	constexpr double BridleHangCm = 85.0;
}

ATDStretcherLine::ATDStretcherLine()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	Carriage = CreateDefaultSubobject<USceneComponent>(TEXT("Carriage"));
	Carriage->SetupAttachment(Root);
	Carriage->SetUsingAbsoluteLocation(true);
	Carriage->SetUsingAbsoluteRotation(true);

	StretcherMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("StretcherMesh"));
	StretcherMesh->SetupAttachment(Carriage);
	StretcherMesh->SetMobility(EComponentMobility::Movable);
	StretcherMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	StretcherMesh->SetCanEverAffectNavigation(false);
}

void ATDStretcherLine::BeginPlay()
{
	Super::BeginPlay();
	if (FlatEnd.IsNearlyZero())
	{
		FlatEnd = GetActorLocation();
	}
	Ropes = TDRopeVisual::Make(this, TEXT("GuideLineRopes"));
	KnockSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Court/S_TD_Stretcher_Knock.S_TD_Stretcher_Knock"), nullptr, LOAD_NoWarn);
	if (KnockSound == nullptr && !bWarnedNoKnockAudio)
	{
		bWarnedNoKnockAudio = true;
		UE_LOG(LogTemp, Warning, TEXT("[TD stretcher] missing /Game/TheDrop/Audio/Court/S_TD_Stretcher_Knock: knocks will run without sound"));
	}
	BuildStandInBasket();
	RefreshStretcherMesh();
	Carriage->SetVisibility(false, true);
}

void ATDStretcherLine::BuildStandInBasket()
{
	UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Cyl == nullptr)
	{
		return;
	}
	UMaterialInterface* Steel = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Gear/Materials/M_Gear_Steel.M_Gear_Steel"), nullptr, LOAD_NoWarn);
	UMaterialInterface* Orange = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Materials/M_TD_Rope.M_TD_Rope"), nullptr, LOAD_NoWarn);

	StandInFrame = NewObject<UInstancedStaticMeshComponent>(this, TEXT("BasketStandIn"));
	StandInFrame->SetupAttachment(Carriage);
	StandInFrame->SetMobility(EComponentMobility::Movable);
	StandInFrame->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	StandInFrame->SetCanEverAffectNavigation(false);
	StandInFrame->SetStaticMesh(Cyl);
	if (Steel != nullptr) { StandInFrame->SetMaterial(0, Steel); }
	StandInFrame->RegisterComponent();

	StandInLoadedFill = NewObject<UInstancedStaticMeshComponent>(this, TEXT("BasketPatientStandIn"));
	StandInLoadedFill->SetupAttachment(Carriage);
	StandInLoadedFill->SetMobility(EComponentMobility::Movable);
	StandInLoadedFill->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	StandInLoadedFill->SetCanEverAffectNavigation(false);
	StandInLoadedFill->SetStaticMesh(Cyl);
	if (Orange != nullptr) { StandInLoadedFill->SetMaterial(0, Orange); }
	StandInLoadedFill->RegisterComponent();

	auto AddLocalSeg = [](UInstancedStaticMeshComponent* Comp, const FVector& A, const FVector& B, double DiaCm)
	{
		const FVector Span = B - A;
		const double Len = Span.Size();
		if (Comp != nullptr && Len > 0.2)
		{
			Comp->AddInstance(FTransform(FRotationMatrix::MakeFromZ(Span / Len).ToQuat(), (A + B) * 0.5,
				FVector(DiaCm / 100.0, DiaCm / 100.0, (Len + DiaCm * 0.5) / 100.0)), false);
		}
	};

	// Rescue Stokes basket: 200 cm long x 56 cm wide x 18 cm deep, in Carriage local space.
	for (double Z : {0.0, -16.0})
	{
		const double W = Z < -8.0 ? 22.0 : 28.0;
		const double L = Z < -8.0 ? 92.0 : 100.0;
		AddLocalSeg(StandInFrame, FVector(-L, -W, Z), FVector(L, -W, Z), 2.2);
		AddLocalSeg(StandInFrame, FVector(-L, W, Z), FVector(L, W, Z), 2.2);
		AddLocalSeg(StandInFrame, FVector(-L, -W, Z), FVector(-L, W, Z), 2.2);
		AddLocalSeg(StandInFrame, FVector(L, -W, Z), FVector(L, W, Z), 2.2);
	}
	for (double X : {-85.0, -42.0, 0.0, 42.0, 85.0})
	{
		AddLocalSeg(StandInFrame, FVector(X, -22.0, -16.0), FVector(X, 22.0, -16.0), 1.6);
		AddLocalSeg(StandInFrame, FVector(X, -28.0, 0.0), FVector(X, -22.0, -16.0), 1.6);
		AddLocalSeg(StandInFrame, FVector(X, 28.0, 0.0), FVector(X, 22.0, -16.0), 1.6);
	}
	// Strapped blanket silhouette when loaded.
	AddLocalSeg(StandInLoadedFill, FVector(-72.0, 0.0, -6.0), FVector(58.0, 0.0, -6.0), 34.0);
	for (double X : {-45.0, -5.0, 35.0})
	{
		AddLocalSeg(StandInFrame, FVector(X, -28.0, 1.0), FVector(X, 28.0, 1.0), 1.4);
	}
}

void ATDStretcherLine::RefreshStretcherMesh()
{
	UStaticMesh* TargetMesh = nullptr;
	if (bLoadedVisual)
	{
		TargetMesh = !Loaded.IsNull() ? Loaded.LoadSynchronous() : nullptr;
		if (TargetMesh == nullptr && !bWarnedNoLoadedMesh)
		{
			bWarnedNoLoadedMesh = true;
			UE_LOG(LogTemp, Display, TEXT("[TD stretcher] Loaded mesh not imported yet: using procedural loaded stretcher stand-in"));
		}
	}
	else
	{
		TargetMesh = !Empty.IsNull() ? Empty.LoadSynchronous() : nullptr;
		if (TargetMesh == nullptr && !bWarnedNoEmptyMesh)
		{
			bWarnedNoEmptyMesh = true;
			UE_LOG(LogTemp, Display, TEXT("[TD stretcher] Empty mesh not imported yet: using procedural stretcher stand-in"));
		}
	}

	if (StretcherMesh != nullptr)
	{
		StretcherMesh->SetStaticMesh(TargetMesh);
		StretcherMesh->SetVisibility(TargetMesh != nullptr);
	}
	if (StandInFrame != nullptr)
	{
		StandInFrame->SetVisibility(TargetMesh == nullptr);
	}
	if (StandInLoadedFill != nullptr)
	{
		StandInLoadedFill->SetVisibility(TargetMesh == nullptr && bLoadedVisual);
	}
}

void ATDStretcherLine::SetLoadedVisual(bool bInLoaded)
{
	bLoadedVisual = bInLoaded;
	RefreshStretcherMesh();
}

void ATDStretcherLine::SetAnchorPoints(const FVector& InA, const FVector& InB)
{
	AnchorA = InA;
	AnchorB = InB;
	bHasAnchors = true;
}

void ATDStretcherLine::ScriptLower(float Throttle01, float Seconds)
{
	ScriptThrottle = FMath::Clamp(Throttle01, 0.f, 1.f);
	ScriptSecondsLeft = FMath::Max(0.f, Seconds);
}

void ATDStretcherLine::SetState(ETDStretcherState NewState)
{
	State = NewState;
	if (State == ETDStretcherState::Hidden)
	{
		TDRopeVisual::Show(Ropes, {});
		if (Carriage != nullptr) { Carriage->SetVisibility(false, true); }
		return;
	}
	if (State == ETDStretcherState::Line)
	{
		if (Carriage != nullptr) { Carriage->SetVisibility(false, true); }
	}
	else if (State == ETDStretcherState::Coming)
	{
		ComingElapsed = 0.f;
		Physics = TD::Mission::Court13::StretcherState{};
		Physics.Progress01 = 1.0;
		SetLoadedVisual(false);
		if (Carriage != nullptr) { Carriage->SetVisibility(true, true); }
		RefreshStretcherMesh();
	}
	else if (State == ETDStretcherState::Waiting)
	{
		Physics = TD::Mission::Court13::StretcherState{};
		Physics.Progress01 = 0.0;
		if (Carriage != nullptr) { Carriage->SetVisibility(true, true); }
		RefreshStretcherMesh();
	}
	else if (State == ETDStretcherState::Lowering)
	{
		Physics = TD::Mission::Court13::StretcherState{};
		Physics.Progress01 = 0.0;
		HudTimer = 0.f;
		if (Carriage != nullptr) { Carriage->SetVisibility(true, true); }
		RefreshStretcherMesh();
	}
	else if (State == ETDStretcherState::Landed)
	{
		Physics.Progress01 = 1.0;
		Physics.SpeedMps = 0.0;
		Physics.bLanded = true;
		if (Carriage != nullptr) { Carriage->SetVisibility(true, true); }
		RefreshStretcherMesh();
	}
	Draw();
}

FVector ATDStretcherLine::LinePointAt(double U, double ExtraLoadU) const
{
	const double Clamped = FMath::Clamp(U, 0.0, 1.0);
	FVector P = FMath::Lerp(FlatEnd, RimEnd, Clamped);
	double Drop = static_cast<double>(SagCm) * 4.0 * Clamped * (1.0 - Clamped);
	if (ExtraLoadU >= 0.0)
	{
		// Tenting sag where the stretcher's pulleys load the guide line.
		const double Peak = ExtraLoadU <= 0.001 || ExtraLoadU >= 0.999 ? 0.0
			: (Clamped <= ExtraLoadU ? Clamped / ExtraLoadU : (1.0 - Clamped) / (1.0 - ExtraLoadU));
		Drop += 24.0 * Peak * 4.0 * ExtraLoadU * (1.0 - ExtraLoadU);
	}
	P.Z -= Drop;
	return P;
}

void ATDStretcherLine::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (State == ETDStretcherState::Hidden)
	{
		return;
	}

	if (State == ETDStretcherState::Coming)
	{
		const float HaulTotalS = FMath::Max(6.f, static_cast<float>(LineLengthMetres() / 1.3));   // hand over hand: 1.3 m/s
		ComingElapsed += DeltaSeconds;
		const float Alpha = FMath::Clamp(ComingElapsed / HaulTotalS, 0.f, 1.f);
		Physics.Progress01 = 1.0 - FMath::SmoothStep(0.f, 1.f, Alpha);
		Physics.SwingRad = 0.06 * FMath::Sin(ComingElapsed * 2.6);
		if (Alpha >= 1.f)
		{
			SetState(ETDStretcherState::Waiting);
			UE_LOG(LogTemp, Display, TEXT("[TD stretcher] empty stretcher arrived at the flat"));
			return;
		}
	}
	else if (State == ETDStretcherState::Lowering)
	{
		float Throttle = 0.f;
		if (ScriptSecondsLeft > 0.f)
		{
			ScriptSecondsLeft = FMath::Max(0.f, ScriptSecondsLeft - DeltaSeconds);
			Throttle = ScriptThrottle;
		}
		if (UWorld* World = GetWorld())
		{
			if (const APlayerController* PC = World->GetFirstPlayerController())
			{
				if (PC->IsInputKeyDown(EKeys::E))
				{
					Throttle = FMath::Max(Throttle, 1.f);
				}
				const float PadTrigger = PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis);
				if (PadTrigger > 0.05f)
				{
					Throttle = FMath::Max(Throttle, FMath::Clamp((PadTrigger - 0.05f) / 0.9f, 0.f, 1.f));
				}
			}
		}

		std::vector<double> StdRubs;
		StdRubs.reserve(Rubs.Num());
		for (float R : Rubs) { StdRubs.push_back(static_cast<double>(R)); }

		const double LenM = LineLengthMetres();
		const TD::Mission::Court13::StretcherStepResult Step = TD::Mission::Court13::StepStretcherLower(
			Physics, DeltaSeconds, Throttle, LenM, StdRubs);

		if (Step.bKnocked)
		{
			if (KnockSound != nullptr && GetWorld() != nullptr && GetWorld()->IsGameWorld())
			{
				UGameplayStatics::PlaySoundAtLocation(this, KnockSound, Carriage->GetComponentLocation(), 1.f);
			}
			UE_LOG(LogTemp, Display, TEXT("[TD stretcher] knocked a building corner at u=%.2f: pausing 3 s"), Physics.Progress01);
			OnKnocked.Broadcast();
		}

		HudTimer -= DeltaSeconds;
		if (HudTimer <= 0.f && !Step.bLandedJustNow)
		{
			HudTimer = 0.25f;
			if (ATDCharacter* Who = Cast<ATDCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0)))
			{
				if (Who->Interaction != nullptr)
				{
					const std::string Hud = TD::Mission::Court13::StretcherHudLine(Physics, LenM);
					Who->Interaction->ShowToast(FText::FromString(UTF8_TO_TCHAR(Hud.c_str())), 0.9f);
				}
			}
		}

		if (Step.bLandedJustNow)
		{
			State = ETDStretcherState::Landed;
			UE_LOG(LogTemp, Display, TEXT("[TD stretcher] landed safely at the rim"));
			OnLanded.Broadcast();
		}
	}

	Draw();
}

void ATDStretcherLine::Draw()
{
	if (Ropes == nullptr)
	{
		return;
	}
	TArray<FTransform> Pieces;
	const bool bHasStretcher = State >= ETDStretcherState::Coming;
	const double LoadU = bHasStretcher ? Physics.Progress01 : -1.0;

	if (bHasAnchors)
	{
		TDRopeVisual::AddRope({AnchorA, FlatEnd}, GuideRopeDiaCm, Pieces);
		TDRopeVisual::AddRope({AnchorB, FlatEnd}, GuideRopeDiaCm, Pieces);
		TDRopeVisual::AddKnot(FlatEnd, (AnchorA + AnchorB) * 0.5 - FlatEnd, GuideRopeDiaCm, Pieces);
	}

	constexpr int32 Samples = 36;
	TArray<FVector> Guide;
	Guide.Reserve(Samples + 1);
	for (int32 I = 0; I <= Samples; ++I)
	{
		Guide.Add(LinePointAt(static_cast<double>(I) / Samples, LoadU));
	}
	TDRopeVisual::AddRope(Guide, GuideRopeDiaCm, Pieces);

	if (bHasStretcher && Carriage != nullptr)
	{
		const FVector FlatDir = (RimEnd - FlatEnd).GetSafeNormal2D(KINDA_SMALL_NUMBER, FVector::ForwardVector);
		const FVector SideDir(-FlatDir.Y, FlatDir.X, 0.0);
		const FVector PulleyMid = LinePointAt(Physics.Progress01, LoadU);
		const FVector PulleyFore = LinePointAt(FMath::Clamp(Physics.Progress01 + 0.025, 0.0, 1.0), LoadU);
		const FVector PulleyAft = LinePointAt(FMath::Clamp(Physics.Progress01 - 0.025, 0.0, 1.0), LoadU);

		// The modelled stretchers bring their own bridle and pulleys and hang from their origin: that is a point on the line, and the whole
		// thing swings about it.
		if (StretcherMesh != nullptr && StretcherMesh->GetStaticMesh() != nullptr)
		{
			FRotator Hang = FlatDir.Rotation();
			Hang.Pitch = FMath::RadiansToDegrees(Physics.SwingRad * 0.65);
			Hang.Roll = -FMath::RadiansToDegrees(Physics.SwingRad * 0.7 * 0.35);
			Carriage->SetWorldLocationAndRotation(PulleyMid, Hang);
			TDRopeVisual::Show(Ropes, Pieces);
			return;
		}

		// Damped pendulum swing below the pulleys; the basket itself hangs level along the line's azimuth.
		const FVector SwingOffset = FlatDir * (BridleHangCm * FMath::Sin(Physics.SwingRad) * 0.65)
			+ SideDir * (BridleHangCm * FMath::Sin(Physics.SwingRad * 0.7) * 0.35)
			- FVector(0.0, 0.0, BridleHangCm * FMath::Cos(Physics.SwingRad));
		const FVector BasketAt = PulleyMid + SwingOffset;
		Carriage->SetWorldLocationAndRotation(BasketAt, FlatDir.Rotation());

		// Four bridle lines from the two pulleys to the four corners of the level stretcher.
		TDRopeVisual::AddRope({PulleyAft, BasketAt - FlatDir * 75.0 - SideDir * 24.0}, 0.8, Pieces);
		TDRopeVisual::AddRope({PulleyAft, BasketAt - FlatDir * 75.0 + SideDir * 24.0}, 0.8, Pieces);
		TDRopeVisual::AddRope({PulleyFore, BasketAt + FlatDir * 75.0 - SideDir * 24.0}, 0.8, Pieces);
		TDRopeVisual::AddRope({PulleyFore, BasketAt + FlatDir * 75.0 + SideDir * 24.0}, 0.8, Pieces);
	}

	TDRopeVisual::Show(Ropes, Pieces);
}
