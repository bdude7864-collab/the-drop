// THE DROP - structural creep of the hanging Halloran Court block. See TDCourtCreep.h.
#include "Mission/TDCourtCreep.h"

#include "Body/TDHeadMotionComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Cast/TDFearSubsystem.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Rope/TDRopeVisual.h"
#include "Sound/SoundBase.h"

namespace
{
	bool bWarnedNoGroanSound = false;
}

ATDCourtCreep::ATDCourtCreep()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
}

void ATDCourtCreep::BeginPlay()
{
	Super::BeginPlay();
	for (int32 I = 1; I <= 2; ++I)
	{
		const FString Path = FString::Printf(TEXT("/Game/TheDrop/Audio/Court/S_TD_Block_Groan_%02d.S_TD_Block_Groan_%02d"), I, I);
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_NoWarn))
		{
			GroanSounds.Add(S);
		}
	}
	if (GroanSounds.Num() == 0 && !bWarnedNoGroanSound)
	{
		bWarnedNoGroanSound = true;
		UE_LOG(LogTemp, Warning, TEXT("[TD creep] missing /Game/TheDrop/Audio/Court/S_TD_Block_Groan_01..02: running without groan audio"));
	}

	if (UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		DustMesh = NewObject<UInstancedStaticMeshComponent>(this, TEXT("LampDust"));
		DustMesh->SetupAttachment(Root);
		DustMesh->SetUsingAbsoluteLocation(true);
		DustMesh->SetUsingAbsoluteRotation(true);
		DustMesh->SetUsingAbsoluteScale(true);
		DustMesh->SetMobility(EComponentMobility::Movable);
		DustMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		DustMesh->SetCastShadow(false);
		DustMesh->SetCanEverAffectNavigation(false);
		DustMesh->SetStaticMesh(Sphere);
		DustMesh->RegisterComponent();
		DustMesh->SetWorldTransform(FTransform::Identity);
	}
	AutoCreepIn = FMath::FRandRange(40.f, 90.f);
}

void ATDCourtCreep::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ClearTremor();
	Super::EndPlay(EndPlayReason);
}

void ATDCourtCreep::CacheHangingActors()
{
	if (GetWorld() == nullptr)
	{
		return;
	}
	// Restore any currently swinging actors before re-sampling base rotations.
	for (const FHanging& H : Hanging)
	{
		if (AActor* A = H.Actor.Get())
		{
			A->SetActorRotation(H.BaseRot);
		}
	}
	Hanging.Reset();
	int32 Index = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(TEXT("TD_HangsFree")))
		{
			It->GetRootComponent()->SetMobility(EComponentMobility::Movable);
			FHanging H;
			H.Actor = *It;
			H.BaseRot = It->GetActorRotation();
			H.Phase = Index * 0.85f;
			H.AxisYaw = (Index % 4) * 37.f;
			Hanging.Add(H);
			++Index;
		}
	}
}

void ATDCourtCreep::ClearTremor()
{
	if (APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		if (UTDHeadMotionComponent* Head = Pawn->FindComponentByClass<UTDHeadMotionComponent>())
		{
			Head->SetTremor(FRotator::ZeroRotator, FVector2D::ZeroVector);
		}
	}
}

void ATDCourtCreep::Creep(float Strength)
{
	ActiveStrength = FMath::Clamp(Strength, 0.05f, 1.2f);
	SwayDuration = FMath::Lerp(3.0f, 5.0f, FMath::Clamp(ActiveStrength, 0.f, 1.f));
	SwingDuration = 8.0f;
	CreepElapsed = 0.f;
	AutoCreepIn = FMath::FRandRange(40.f, 90.f);
	CacheHangingActors();
	UTDFearSubsystem::ReportScare(this, GetActorLocation(), 0.15f + 0.75f * ActiveStrength, 0.f);

	if (GroanSounds.Num() > 0 && GetWorld() != nullptr && GetWorld()->IsGameWorld())
	{
		USoundBase* S = GroanSounds[GroanIndex % GroanSounds.Num()];
		++GroanIndex;
		UGameplayStatics::PlaySound2D(this, S, FMath::Clamp(0.28f + 0.72f * ActiveStrength, 0.25f, 1.f), FMath::FRandRange(0.94f, 1.04f));
	}

	if (UWorld* World = GetWorld())
	{
		if (const APlayerController* PC = World->GetFirstPlayerController())
		{
			if (PC->PlayerCameraManager != nullptr)
			{
				const FVector CamPos = PC->PlayerCameraManager->GetCameraLocation();
				const FVector CamFwd = PC->PlayerCameraManager->GetCameraRotation().Vector();
				const int32 Count = FMath::RoundToInt(FMath::Lerp(10.f, 26.f, FMath::Clamp(ActiveStrength, 0.f, 1.f)));
				for (int32 I = 0; I < Count; ++I)
				{
					FDustMote M;
					M.Pos = CamPos + CamFwd * FMath::FRandRange(65.f, 280.f)
						+ FVector(FMath::FRandRange(-75.f, 75.f), FMath::FRandRange(-75.f, 75.f), FMath::FRandRange(15.f, 95.f));
					M.Vel = FVector(FMath::FRandRange(-12.f, 12.f), FMath::FRandRange(-12.f, 12.f), FMath::FRandRange(-48.f, -22.f));
					M.MaxLife = FMath::FRandRange(2.4f, 4.2f);
					M.Life = M.MaxLife;
					Motes.Add(M);
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD creep] strength %.2f (sway %.1f s, %d hanging prop(s))"), ActiveStrength, SwayDuration, Hanging.Num());
}

void ATDCourtCreep::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (CreepElapsed < 0.f)
	{
		AutoCreepIn -= DeltaSeconds;
		if (AutoCreepIn <= 0.f)
		{
			Creep(FMath::FRandRange(0.14f, 0.28f));   // background creep under 0.3 every 40..90 s
		}
	}
	else
	{
		CreepElapsed += DeltaSeconds;

		// Slow camera sway of 3..5 s; UTDHeadMotionComponent scales Tremor automatically by HeadMotionScale.
		if (CreepElapsed < SwayDuration)
		{
			const float U = CreepElapsed / SwayDuration;
			const float Envelope = FMath::Sin(PI * U);
			const float Amp = ActiveStrength * Envelope;
			const FRotator View(
				Amp * 0.9f * FMath::Sin(CreepElapsed * 2.3f),
				Amp * 0.55f * FMath::Sin(CreepElapsed * 1.7f + 0.8f),
				Amp * 1.35f * FMath::Sin(CreepElapsed * 1.95f + 0.3f));
			const FVector2D Eyes(
				Amp * 1.6f * FMath::Sin(CreepElapsed * 1.9f),
				Amp * 1.1f * FMath::Sin(CreepElapsed * 2.7f + 1.1f));
			if (APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0))
			{
				if (UTDHeadMotionComponent* Head = Pawn->FindComponentByClass<UTDHeadMotionComponent>())
				{
					Head->SetTremor(View, Eyes);
				}
			}
		}
		else
		{
			ClearTremor();
		}

		// Actors tagged TD_HangsFree swing 3..6 degrees from their top, dying out over ~8 s.
		const float MaxDeg = FMath::Lerp(3.0f, 6.0f, FMath::Clamp(ActiveStrength, 0.f, 1.f));
		const float Decay = FMath::Clamp(1.f - CreepElapsed / SwingDuration, 0.f, 1.f);
		const float Damped = MaxDeg * Decay * Decay;
		for (const FHanging& H : Hanging)
		{
			if (AActor* A = H.Actor.Get())
			{
				const float Angle = Damped * FMath::Sin(CreepElapsed * 3.1f + H.Phase);
				A->SetActorRotation(H.BaseRot + FRotator(Angle * FMath::Cos(FMath::DegreesToRadians(H.AxisYaw)), 0.f,
					Angle * FMath::Sin(FMath::DegreesToRadians(H.AxisYaw))));
			}
		}

		if (CreepElapsed >= SwingDuration)
		{
			for (const FHanging& H : Hanging)
			{
				if (AActor* A = H.Actor.Get())
				{
					A->SetActorRotation(H.BaseRot);
				}
			}
			ClearTremor();
			CreepElapsed = -1.f;
		}
	}

	if (Motes.Num() > 0 || (DustMesh != nullptr && DustMesh->GetInstanceCount() > 0))
	{
		TArray<FTransform> Pieces;
		Pieces.Reserve(Motes.Num());
		for (int32 I = Motes.Num() - 1; I >= 0; --I)
		{
			FDustMote& M = Motes[I];
			M.Life -= DeltaSeconds;
			if (M.Life <= 0.f)
			{
				Motes.RemoveAtSwap(I);
				continue;
			}
			M.Pos += M.Vel * DeltaSeconds;
			const double S = 0.006 * FMath::Clamp(M.Life / M.MaxLife, 0.2f, 1.f);
			Pieces.Add(FTransform(FQuat::Identity, M.Pos, FVector(S, S, S)));
		}
		TDRopeVisual::Show(DustMesh, Pieces);
	}
}
