// THE DROP - the master point of a two-point anchor. See TDMasterPoint.h.
#include "Mission/TDMasterPoint.h"

#include "Body/TDHandsComponent.h"
#include "CollisionQueryParams.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Mission/TDAnchorSpot.h"
#include "Mission/TDPerson.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeVisual.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"

#define LOCTEXT_NAMESPACE "TDMasterPoint"

namespace
{
	constexpr double MasterRopeCm = 1.1;       // 11 mm static rope
	constexpr double MasterCreepCm = 6.0;      // what the knots give the first time they are loaded
	constexpr double KarabinerFromCm = 2.4;    // the karabiner lies from here to the main rope's eye (BoltEyeCm, 14)
	constexpr double KarabinerLongCm = 11.9;
	constexpr float RollerCm = 40.f;           // the rope doesn't wear this close to the roller
}

ATDMasterPoint::ATDMasterPoint()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetupAttachment(Root);
	Box->SetUsingAbsoluteLocation(true);
	Box->SetUsingAbsoluteRotation(true);
	Box->InitBoxExtent(FVector(35.f, 35.f, 32.f));
	Box->SetHiddenInGame(true);
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetCollisionObjectType(ECC_WorldDynamic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Box->SetCanEverAffectNavigation(false);
	Steel = CreateDefaultSubobject<USceneComponent>(TEXT("Steel"));
	Steel->SetupAttachment(Root);
	Steel->SetUsingAbsoluteLocation(true);
	Steel->SetUsingAbsoluteRotation(true);
}

void ATDMasterPoint::BeginPlay()
{
	Super::BeginPlay();
	Ropes = TDRopeVisual::Make(this, TEXT("Legs"));
	MakeKarabiner();
	Steel->SetVisibility(false, true);
	for (TActorIterator<ATDPerson> It(GetWorld()); It; ++It)
	{
		NotGround.Add(*It);
	}
	ClickSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/S_TD_Karabiner.S_TD_Karabiner"), nullptr, LOAD_NoWarn);
	CreakSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/S_TD_RopeCreak.S_TD_RopeCreak"), nullptr, LOAD_NoWarn);
	if (RiggedA != nullptr && RiggedB != nullptr)
	{
		Rig();
	}
}

void ATDMasterPoint::Rig()
{
	const FVector At = GetActorLocation();
	RiggedA->SlingNow(At);
	RiggedB->SlingNow(At);
	SetAnchors(RiggedA->GetKarabinerWorldLocation(), RiggedB->GetKarabinerWorldLocation());
	SetPlace(At, RiggedRoller - At, LeanHeight, RiggedHeightCm);
	HoldEnds(At, At, true);
	bTied = true;
	bHeld = true;
	Creep = static_cast<float>(MasterCreepCm);
	Steel->SetVisibility(true, true);
	OpenForRope();
	UE_LOG(LogTemp, Display, TEXT("[TD anchor] rigged already: %s and %s, the point at %s"), *RiggedA->SpotName.ToString(), *RiggedB->SpotName.ToString(), *At.ToCompactString());
}

void ATDMasterPoint::WatchRope()
{
	const ATDCharacter* Who = Cast<ATDCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (Who == nullptr || Who->Rope == nullptr)
	{
		return;
	}
	SetLoaded(Who->Rope->IsClippedIn());
	if (Protected.Get() != Who->Rope)
	{
		Protected = Who->Rope;
		Who->Rope->AddEdgeProtector(RiggedRoller, RollerCm);
	}
}

void ATDMasterPoint::MakeKarabiner()
{
	TDRopeVisual::Karabiner(this, Steel, FTransform(Steel->GetComponentQuat(), Steel->GetComponentLocation() + Steel->GetForwardVector() * KarabinerFromCm));
}

void ATDMasterPoint::SetAnchors(const FVector& InA, const FVector& InB)
{
	A = InA;
	B = InB;
}

void ATDMasterPoint::HoldEnds(const FVector& FistA, const FVector& FistB, bool bPlaceIsGood)
{
	const float Dt = FMath::Max(GetWorld()->GetDeltaSeconds(), 0.002f), Follow = 1.f - FMath::Exp(-3.2f * Dt);
	const FVector Moves[2] = {(FistA - EndA) / Dt, (FistB - EndB) / Dt};
	for (int32 E = 0; E < 2; ++E) { TailLag[E] += ((bHasEnds ? Moves[E].GetClampedToMaxSize(260.0) : FVector::ZeroVector) - TailLag[E]) * Follow; }
	EndA = FistA;
	EndB = FistB;
	Knot = (FistA + FistB) * 0.5;
	bHasEnds = true;
	bGood = bPlaceIsGood;
}

void ATDMasterPoint::SetPlace(const FVector& Ground, const FVector& TowardEdge, float LeanHeightCm, float LoadedHeightCm)
{
	Place = Ground;
	Toward = TowardEdge.GetSafeNormal2D();
	LeanHeight = LeanHeightCm;
	LoadedHeight = LoadedHeightCm;
}

void ATDMasterPoint::SetLeanable(bool bInLeanable)
{
	bLeanable = bInLeanable;
	Box->SetWorldLocation(Place + FVector(0.0, 0.0, 26.0));
	Box->SetCollisionEnabled(bLeanable ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
}

void ATDMasterPoint::OpenForRope()
{
	// the rope harness hangs the main rope 14 cm along this actor's X: at the far end of the karabiner
	SetActorLocationAndRotation(Place + Toward * Creep + FVector(0.0, 0.0, LoadedHeight), Toward.Rotation());
	Tags.AddUnique(TEXT("TD_Anchor"));
}

FText ATDMasterPoint::GetInteractVerb() const
{
	if (!bTied)
	{
		return bHasEnds && bGood ? LOCTEXT("Tie", "Tie") : FText::GetEmpty();
	}
	return bLeanable && !bHeld ? LOCTEXT("Lean", "Lean on") : FText::GetEmpty();
}

FText ATDMasterPoint::GetInteractName() const
{
	return LOCTEXT("Name", "Master point");
}

void ATDMasterPoint::OnInteractHoldProgress(ATDCharacter* Who, float Progress01)
{
	if (!bTied)
	{
		return;
	}
	Leaner = Who;
	bLeans = true;
	WantTight = FMath::SmoothStep(0.f, 0.7f, Progress01);
	Creep = static_cast<float>(MasterCreepCm) * FMath::SmoothStep(0.6f, 0.95f, Progress01);
	if (!bCreaked && Progress01 > 0.45f)
	{
		bCreaked = true;
		if (CreakSound != nullptr)
		{
			UGameplayStatics::PlaySoundAtLocation(this, CreakSound, Knot, 0.9f);
		}
	}
}

void ATDMasterPoint::OnInteractHoldCancelled(ATDCharacter* /*Who*/)
{
	WantTight = 0.f;
	Creep = 0.f;
	bCreaked = false;
	bLeans = false;
}

void ATDMasterPoint::Interact(ATDCharacter* Who)
{
	if (!bTied)
	{
		bTied = true;
		Steel->SetVisibility(true, true);
		UE_LOG(LogTemp, Display, TEXT("[TD anchor] the master point is tied at %s"), *Place.ToCompactString());
	}
	else if (bLeanable && !bHeld)
	{
		bHeld = true;
		LetsGoIn = 0.9f;
		Creep = static_cast<float>(MasterCreepCm);
		SetLeanable(false);
		if (Who != nullptr && Who->Interaction != nullptr)
		{
			Who->Interaction->ShowToast(LOCTEXT("Settled", "It settles. Nothing moves."), 2.8f);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD anchor] leaned on: it gave %.0f cm and held"), Creep);
	}
	if (ClickSound != nullptr)
	{
		UGameplayStatics::PlaySoundAtLocation(this, ClickSound, Knot, 0.9f);
	}
}

void ATDMasterPoint::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bHasEnds)
	{
		return;
	}
	if (RiggedA != nullptr)
	{
		WatchRope();
	}
	if (bTied)
	{
		TickLean(DeltaSeconds);
		if (bOnRope || bHeld)
		{
			WantTight = bOnRope || LetsGoIn > 0.f ? 1.f : 0.f;
		}
		Tight = FMath::FInterpTo(Tight, WantTight, DeltaSeconds, bOnRope ? 9.f : 6.f);
		const FVector Low = Place + Toward * Creep + FVector(0.0, 0.0, 1.6);
		double Up = bOnRope ? LoadedHeight : LeanHeight;
		if (Reach > 0.f && !bOnRope)
		{
			// the two legs and his lanyard pull into one line
			const FVector Middle = (A + B) * 0.5;
			Up = FMath::Lerp(Middle.Z, Harness.Z, FMath::Clamp(FVector::Dist2D(Middle, Place) / FMath::Max(1.0, FVector::Dist2D(Middle, Harness)), 0.0, 1.0)) - Place.Z;
		}
		const FVector High = Place + Toward * Creep + FVector(0.0, 0.0, Up);
		Knot = FMath::VInterpTo(Knot, FMath::Lerp(Low, High, Tight), DeltaSeconds, 10.f);
	}
	Draw();
}

void ATDMasterPoint::TickLean(float DeltaSeconds)
{
	ATDCharacter* Who = Leaner.Get();
	if (Who == nullptr || Who->Hands == nullptr)
	{
		bLeans = false;
		Reach = LetsGoIn = 0.f;
		return;
	}
	if (LetsGoIn > 0.f && (LetsGoIn -= DeltaSeconds) <= 0.f)
	{
		bLeans = false;
	}
	Reach = FMath::FInterpConstantTo(Reach, bLeans ? 1.f : 0.f, DeltaSeconds, 3.f);
	UTDHandsComponent::FTask Two[2];
	if (Reach > 0.f)
	{
		const FVector Eye = Who->GetPawnViewLocation();
		Harness = Eye + (Place - Eye).GetSafeNormal2D(UE_SMALL_NUMBER, Who->LookingAlong()) * 6.0 - FVector(0.0, 0.0, 62.0);
		const FVector Line = Knot + SteelAlong() * (KarabinerFromCm + KarabinerLongCm) - Harness;
		const double Long = FMath::Max(1.0, Line.Size());
		const double Away[2] = {FMath::Clamp(Long * 0.72, 20.0, 38.0), FMath::Clamp(Long * 0.36, 9.0, 22.0)};      // the left fist ahead of the right one
		for (int32 I = 0; I < 2; ++I)
		{
			Two[I].bOn = Two[I].bBelow = true;
			Two[I].At = Harness + Line * (Away[I] / Long);
			Two[I].Along = Line;
		}
	}
	else
	{
		Leaner.Reset();
	}
	Who->Hands->Tasks[0] = Two[0];
	Who->Hands->Tasks[1] = Two[1];
}

FVector ATDMasterPoint::SteelAlong() const
{
	// slack it lies as it was laid; loaded by his lanyard it turns to him
	return FMath::Lerp(Toward, (Harness - Knot).GetSafeNormal(UE_SMALL_NUMBER, Toward), static_cast<double>(Reach * Tight)).GetSafeNormal(UE_SMALL_NUMBER, Toward);
}

double ATDMasterPoint::GroundUnder(const FVector& At, double FromZ, double Fallback) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDLegGround), false, this);
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		Q.AddIgnoredActor(Player);
	}
	for (AActor* Person : NotGround)
	{
		Q.AddIgnoredActor(Person);
	}
	FHitResult Hit;
	if (GetWorld()->LineTraceSingleByChannel(Hit, FVector(At.X, At.Y, FromZ), FVector(At.X, At.Y, FromZ - 400.0), ECC_Visibility, Q) && !Hit.bStartPenetrating)
	{
		return Hit.ImpactPoint.Z;
	}
	return Fallback;
}

void ATDMasterPoint::Leg(const FVector& From, const FVector& To, float InTight, float RiseCm, float Phase, TArray<FTransform>& Out) const
{
	constexpr int32 Samples = 36;
	const double Flat = FVector::Dist2D(From, To);
	const FVector Along = (To - From).GetSafeNormal2D();
	const FVector Side(-Along.Y, Along.X, 0.0);
	TArray<FVector> Points;
	Points.Reserve(Samples + 1);
	double Ground = From.Z - 65.0;
	for (int32 I = 0; I <= Samples; ++I)
	{
		const double U = 0.5 * (1.0 - FMath::Cos(UE_DOUBLE_PI * I / Samples));   // closer together at the ends, where it bends
		const FVector Straight = FMath::Lerp(From, To, U);
		const double D = U * Flat;
		const double Left = Flat - D;
		Ground = GroundUnder(Straight, From.Z + 12.0, Ground);
		const double Lying = Ground + 0.5 * MasterRopeCm;
		// Slack: it falls from the anchor to the ground, lies there in slow bends, and comes up again to the hand.
		const double Fall = FMath::Square(FMath::Max(0.0, 1.0 - D / 65.0));
		const double Rise = FMath::Square(FMath::Max(0.0, 1.0 - Left / RiseCm));
		FVector Slack = Straight + Side * (8.0 * FMath::Sin(D * 0.019 + Phase) + 3.0 * FMath::Sin(D * 0.047 + 2.0 * Phase)) * FMath::Min(1.0, D / 100.0) * FMath::Min(1.0, Left / 100.0);
		Slack.Z = FMath::Max(Lying, Lying + (From.Z - Lying) * Fall + (To.Z - Lying) * Rise);
		// Tight: straight, but for the belly of its own weight.
		const FVector Taut = Straight - FVector(0.0, 0.0, 4.0 * 3.0 * U * (1.0 - U));
		FVector P = FMath::Lerp(Slack, Taut, static_cast<double>(InTight));
		P.Z = FMath::Max(P.Z, FMath::Min(Lying, Straight.Z));
		Points.Add(P);
	}
	TDRopeVisual::TieIn(From, Along, Points, MasterRopeCm, Out);
	TDRopeVisual::AddRope(Points, MasterRopeCm, Out);
}

void ATDMasterPoint::Draw()
{
	// tied and at rest it lies as it lay: seventy looks at the ground in every frame for a rope that nobody touches
	if (bTied && bDrawn && Reach <= 0.f && DrawnReach <= 0.f && FVector::DistSquared(Knot, DrawnKnot) < 0.0004 && FMath::IsNearlyEqual(Tight, DrawnTight, 0.001f)) { return; }
	bDrawn = bTied;
	DrawnKnot = Knot;
	DrawnTight = Tight;
	DrawnReach = Reach;
	TArray<FTransform> Pieces;
	if (!bTied)
	{
		Leg(A, EndA, 0.f, 95.f, 0.4f, Pieces);
		Leg(B, EndB, 0.f, 95.f, 2.3f, Pieces);
		// the rest of each rope hangs out of the fist, not quite straight, for it was coiled until now; it trails behind a fist that moves,
		// and what reaches the ground lies there in a curl
		for (int32 E = 0; E < 2; ++E)
		{
			const FVector& Fist = E == 0 ? EndA : EndB;
			const FVector Out = (Fist - (EndA + EndB) * 0.5).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector), Ahead(-Out.Y, Out.X, 0.0);
			const double Floor = GroundUnder(Fist, Fist.Z - 5.0, Fist.Z - 160.0) + 0.6;
			const FVector Trail = (TailLag[E] * -0.006).GetClampedToMaxSize(0.75);
			FVector P = Fist;
			TArray<FVector> Tail = {P};
			double Lies = 0.0;
			for (int32 I = 0; I < 30; ++I)
			{
				const double S = 5.0 * I, Wave = 0.16 + 0.05 * E;
				FVector Dir = P.Z > Floor + 0.1 ? FVector(0.0, 0.0, -1.0) + Trail * FMath::Min(1.0, S / 40.0) + Out * (Wave * FMath::Sin(0.071 * S + 1.9 * E)) + Ahead * (0.8 * Wave * FMath::Cos(0.053 * S + 0.8 + E))
					: Out.RotateAngleAxis((E == 0 ? 1.0 : -1.0) * (20.0 + 11.0 * Lies), FVector::UpVector);
				Lies += P.Z > Floor + 0.1 ? 0.0 : 1.0;
				P += Dir.GetSafeNormal() * 5.0;
				P.Z = FMath::Max(P.Z, Floor);
				Tail.Add(P);
			}
			TDRopeVisual::AddRope(Tail, MasterRopeCm, Pieces);
		}
		TDRopeVisual::Show(Ropes, Pieces);
		return;
	}
	int32 Index = 0;
	for (const FVector& Anchor : {A, B})
	{
		// the leg ends in a figure-eight 8 cm short of the karabiner, and its loop goes round the steel
		FVector Dir = Anchor - Knot;
		Dir.Z *= Tight;
		Dir = Dir.GetSafeNormal();
		const FVector Side = FVector::CrossProduct(FVector::UpVector, Dir).GetSafeNormal();
		const FVector Eight = Knot + Dir * 8.0;
		Leg(Anchor, Knot + Dir * 12.0, Tight, 60.f, Index == 0 ? 0.4f : 2.3f, Pieces);
		TDRopeVisual::AddKnot(Eight, Dir, MasterRopeCm, Pieces);
		const FVector Nose = Knot + Toward * 3.4;
		TDRopeVisual::AddRope({Eight - Dir * 3.6 + Side * 0.8, Knot + Side * 1.7, Nose + Side * 0.6, Nose - Side * 0.6, Knot - Side * 1.7, Eight - Dir * 3.6 - Side * 0.8}, MasterRopeCm, Pieces);
		++Index;
	}
	const FVector Turned = SteelAlong();
	FVector L, R;
	if (const ATDCharacter* Who = Leaner.Get(); Reach > 0.f && Who != nullptr && Who->Hands != nullptr && Who->Hands->GetFist(true, L) && Who->Hands->GetFist(false, R))
	{
		// from the karabiner to his harness, through the fists where they are just now; tied in like the legs once its end has got there
		const FVector End = Knot + Turned * (KarabinerFromCm + KarabinerLongCm), Line = (End - Harness).GetSafeNormal();
		TArray<FVector> Lanyard = {FMath::Lerp(L, End, FMath::SmoothStep(0.0, 1.0, static_cast<double>(Reach))), L, R, Harness - Line * 34.0 - FVector(0.0, 0.0, 8.0)};
		if (Reach >= 1.f && FVector::Dist(L, End) > 20.0)
		{
			TDRopeVisual::TieIn(End, Turned, Lanyard, MasterRopeCm, Pieces);
		}
		TDRopeVisual::AddRope(Lanyard, MasterRopeCm, Pieces);
	}
	TDRopeVisual::Show(Ropes, Pieces);
	Steel->SetWorldLocationAndRotation(Knot, Turned.Rotation());
}

#undef LOCTEXT_NAMESPACE
