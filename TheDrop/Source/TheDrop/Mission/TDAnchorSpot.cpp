// THE DROP - candidate anchor spot in Mission 1.2. See TDAnchorSpot.h.
#include "Mission/TDAnchorSpot.h"

#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Rope/TDRopeVisual.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "TDAnchorSpot"

ATDAnchorSpot::ATDAnchorSpot()
{
	PrimaryActorTick.bCanEverTick = false;

	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetMobility(EComponentMobility::Movable);
	Box->InitBoxExtent(BoxHalf);
	Box->SetHiddenInGame(true);
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Box->SetCollisionObjectType(ECC_WorldDynamic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Box->SetCanEverAffectNavigation(false);
	RootComponent = Box;

	SlingVisual = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("SlingVisual"));
	SlingVisual->SetupAttachment(Box);
	SlingVisual->SetMobility(EComponentMobility::Movable);
	SlingVisual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SlingVisual->SetCastShadow(true);
	SlingVisual->SetCanEverAffectNavigation(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylFinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (CylFinder.Succeeded())
	{
		CylinderMesh = CylFinder.Object;
		SlingVisual->SetStaticMesh(CylinderMesh);
	}
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> RopeMat(TEXT("/Game/TheDrop/Materials/M_TD_Rope.M_TD_Rope"));
	if (RopeMat.Succeeded())
	{
		SlingMaterial = RopeMat.Object;
		SlingVisual->SetMaterial(0, SlingMaterial);
	}
	static ConstructorHelpers::FObjectFinder<USoundBase> KarabSound(TEXT("/Game/TheDrop/Audio/S_TD_Karabiner.S_TD_Karabiner"));
	if (KarabSound.Succeeded())
	{
		ClipSound = KarabSound.Object;
	}
}

void ATDAnchorSpot::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	SyncBox();
}

void ATDAnchorSpot::BeginPlay()
{
	Super::BeginPlay();
	SyncBox();
}

void ATDAnchorSpot::SetUsable(bool bInUsable)
{
	bUsable = bInUsable;
	SyncBox();
}

void ATDAnchorSpot::SyncBox()
{
	if (Box != nullptr)
	{
		Box->SetBoxExtent(BoxHalf);
		const bool bNeedsHit = bUsable && State != ETDAnchorSpotState::Slung;
		Box->SetCollisionEnabled(bNeedsHit ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
	}
}

FVector ATDAnchorSpot::GetKarabinerWorldLocation() const
{
	return GetActorLocation() + KarabinerOffsetWorld;
}

void ATDAnchorSpot::SlingNow(const FVector& Target)
{
	State = ETDAnchorSpotState::Slung;
	BuildSlingAndKarabiner((Target - GetActorLocation()).GetSafeNormal2D());
	SyncBox();
}

void ATDAnchorSpot::PointAt(const FVector& Target)
{
	const FVector Want = (Target - GetActorLocation()).GetSafeNormal2D();
	if (!IsSlung() || Want.IsNearlyZero())
	{
		return;
	}
	// sling, wraps and karabiner hang on this actor, and it is nothing but a point on an upright: turn the lot
	const float Turn = FMath::FindDeltaAngleDegrees(KarabinerOffsetWorld.Rotation().Yaw, Want.Rotation().Yaw);
	if (FMath::Abs(Turn) > 0.5f)
	{
		SetActorRotation(GetActorRotation() + FRotator(0.f, Turn, 0.f));
		KarabinerOffsetWorld = KarabinerOffsetWorld.RotateAngleAxis(Turn, FVector::UpVector);
	}
}

bool ATDAnchorSpot::IsGroupAlreadySlung() const
{
	if (Group.IsNone() || GetWorld() == nullptr)
	{
		return false;
	}
	for (TActorIterator<ATDAnchorSpot> It(GetWorld()); It; ++It)
	{
		const ATDAnchorSpot* Other = *It;
		if (Other != nullptr && Other != this && Other->IsSlung() && Other->Group == Group)
		{
			return true;
		}
	}
	return false;
}

FText ATDAnchorSpot::GetInteractVerb() const
{
	if (!bUsable)
	{
		return FText::GetEmpty();
	}
	switch (State)
	{
	case ETDAnchorSpotState::Unchecked:
		return LOCTEXT("Check", "Check");
	case ETDAnchorSpotState::Good:
		return LOCTEXT("Sling", "Sling");
	default:
		return FText::GetEmpty();
	}
}

FText ATDAnchorSpot::GetInteractName() const
{
	if (!bUsable)
	{
		return FText::GetEmpty();
	}
	switch (State)
	{
	case ETDAnchorSpotState::Unchecked:
	case ETDAnchorSpotState::Good:
		return SpotName;
	case ETDAnchorSpotState::Bad:
		return Verdict;
	default:
		return FText::GetEmpty();
	}
}

bool ATDAnchorSpot::ShowLabelWithoutVerb() const
{
	return bUsable && State == ETDAnchorSpotState::Bad && !Verdict.IsEmpty();
}

float ATDAnchorSpot::GetInteractHoldSeconds() const
{
	if (State == ETDAnchorSpotState::Unchecked)
	{
		return FMath::Max(0.f, CheckSeconds);
	}
	if (State == ETDAnchorSpotState::Good)
	{
		return FMath::Max(0.f, SlingSeconds);
	}
	return 0.f;
}

bool ATDAnchorSpot::CanBeginInteractHold(ATDCharacter* Who)
{
	if (!bUsable)
	{
		return false;
	}
	if (State == ETDAnchorSpotState::Good && IsGroupAlreadySlung())
	{
		if (Who != nullptr && Who->Interaction != nullptr)
		{
			Who->Interaction->ShowToast(LOCTEXT("SameGroup", "Same engine twice is one anchor."), 3.2f);
		}
		return false;
	}
	return true;
}

void ATDAnchorSpot::Interact(ATDCharacter* Who)
{
	if (!bUsable)
	{
		return;
	}
	if (State == ETDAnchorSpotState::Unchecked)
	{
		State = bGood ? ETDAnchorSpotState::Good : ETDAnchorSpotState::Bad;
		if (Who != nullptr && Who->Interaction != nullptr && !Verdict.IsEmpty())
		{
			Who->Interaction->ShowToast(Verdict, 3.6f);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD anchor] checked %s -> %s (%s)"), *SpotName.ToString(),
			bGood ? TEXT("good") : TEXT("bad"), *Verdict.ToString());
		OnStateChanged.Broadcast(this);
		return;
	}
	if (State == ETDAnchorSpotState::Good)
	{
		if (IsGroupAlreadySlung())
		{
			if (Who != nullptr && Who->Interaction != nullptr)
			{
				Who->Interaction->ShowToast(LOCTEXT("SameGroup", "Same engine twice is one anchor."), 3.2f);
			}
			return;
		}
		State = ETDAnchorSpotState::Slung;
		FVector Outward = GetActorForwardVector();
		if (Who != nullptr)
		{
			const FVector ToWho = (Who->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			if (!ToWho.IsNearlyZero())
			{
				Outward = ToWho;
			}
		}
		BuildSlingAndKarabiner(Outward);
		SyncBox();
		if (ClipSound != nullptr && GetWorld() != nullptr && GetWorld()->IsGameWorld())
		{
			UGameplayStatics::PlaySoundAtLocation(this, ClipSound, GetKarabinerWorldLocation(), 0.85f);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD anchor] slung %s (group %s) at %s"), *SpotName.ToString(),
			*Group.ToString(), *GetKarabinerWorldLocation().ToCompactString());
		OnStateChanged.Broadcast(this);
	}
}

void ATDAnchorSpot::BuildSlingAndKarabiner(const FVector& OutwardWorld)
{
	if (SlingVisual == nullptr || CylinderMesh == nullptr)
	{
		return;
	}
	SlingVisual->ClearInstances();
	for (UStaticMeshComponent* Old : KarabinerParts)
	{
		if (Old != nullptr)
		{
			Old->DestroyComponent();
		}
	}
	KarabinerParts.Reset();

	const FTransform ActorXf = GetActorTransform();
	const FVector OutDir = OutwardWorld.GetSafeNormal2D().IsNearlyZero() ? FVector::ForwardVector : OutwardWorld.GetSafeNormal2D();
	const FVector SideDir(-OutDir.Y, OutDir.X, 0.f);
	constexpr double SlingDia = 1.1;   // 11 mm webbing / static sling

	auto AddSlingSegWorld = [&](const FVector& A, const FVector& B)
	{
		const FVector Span = B - A;
		const double Len = Span.Size();
		if (Len < 0.1)
		{
			return;
		}
		const FQuat Rot = FRotationMatrix::MakeFromZ(Span / Len).ToQuat();
		const FVector Scale(SlingDia / 100.0, SlingDia / 100.0, (Len + SlingDia) / 100.0);
		const FTransform WorldSeg(Rot, (A + B) * 0.5, Scale);
		SlingVisual->AddInstance(WorldSeg.GetRelativeTransform(ActorXf), false);
	};

	const FVector Origin = GetActorLocation();
	FVector BightWorld = Origin + OutDir * 14.f;

	if (WrapRadiusCm > 0.f)
	{
		// Three wraps round a vertical column of WrapRadiusCm centred on the actor, meeting at a bight outside it.
		const float R = WrapRadiusCm + 0.6f;
		const float OutBaseAngle = FMath::Atan2(OutDir.Y, OutDir.X);
		constexpr int32 StepsPerTurn = 18;
		constexpr int32 TotalSteps = StepsPerTurn * 3;
		FVector Prev = FVector::ZeroVector;
		FVector FirstPt = FVector::ZeroVector;
		FVector LastPt = FVector::ZeroVector;
		for (int32 I = 0; I <= TotalSteps; ++I)
		{
			const float Frac = static_cast<float>(I) / static_cast<float>(TotalSteps);
			const float Angle = OutBaseAngle + Frac * 6.f * PI;
			const float Z = FMath::Lerp(-2.6f, 2.6f, Frac);
			const FVector Pt = Origin + FVector(FMath::Cos(Angle) * R, FMath::Sin(Angle) * R, Z);
			if (I == 0)
			{
				FirstPt = Pt;
			}
			else
			{
				AddSlingSegWorld(Prev, Pt);
			}
			Prev = Pt;
			LastPt = Pt;
		}
		BightWorld = Origin + OutDir * (R + 10.f);
		AddSlingSegWorld(FirstPt, BightWorld);
		AddSlingSegWorld(LastPt, BightWorld);
	}
	else
	{
		// Loop through an eye at the actor out to the karabiner.
		const FVector EyeLeft = Origin - SideDir * 2.5f;
		const FVector EyeRight = Origin + SideDir * 2.5f;
		const FVector BackArc = Origin - OutDir * 2.5f;
		AddSlingSegWorld(BackArc, EyeLeft);
		AddSlingSegWorld(BackArc, EyeRight);
		AddSlingSegWorld(EyeLeft, BightWorld);
		AddSlingSegWorld(EyeRight, BightWorld);
	}

	// 11 cm steel D-karabiner clipped through the bight, pointing outward toward the master point.
	const FVector KStart = BightWorld;
	const FVector KEnd = BightWorld + OutDir * 10.5f;
	KarabinerOffsetWorld = KEnd - Origin;

	if (UStaticMeshComponent* Krab = TDRopeVisual::Karabiner(this, Box, FTransform(FRotationMatrix::MakeFromXY(OutDir, SideDir).ToQuat(), KStart - OutDir * 1.2f)))
	{
		KarabinerParts.Add(Krab);
	}
}

#undef LOCTEXT_NAMESPACE
