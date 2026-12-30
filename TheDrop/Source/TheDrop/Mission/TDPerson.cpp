// THE DROP - a person in the world who can be talked to. See TDPerson.h.
#include "Mission/TDPerson.h"

#include "Animation/AnimSequence.h"
#include "Cast/TDHumanComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Mission/TDMissionSpot.h"
#include "Rope/TDRopeRay.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "TDPerson"

ATDPerson::ATDPerson()
{
	PrimaryActorTick.bCanEverTick = true;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->InitCapsuleSize(34.f, 90.f);
	Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Capsule->SetCollisionObjectType(ECC_Pawn);
	Capsule->SetCollisionResponseToAllChannels(ECR_Block);
	Capsule->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Capsule->SetCanEverAffectNavigation(false);
	RootComponent = Capsule;

	Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Capsule);
	Body->SetRelativeLocation(FVector(0.f, 0.f, -90.f));
	Body->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCanEverAffectNavigation(false);
	Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);

	Dressed = CreateDefaultSubobject<UTDHumanComponent>(TEXT("Dressed"));
	Dressed->SetupAttachment(Capsule);
	Dressed->SetRelativeLocation(FVector(0.f, 0.f, -90.f));
	Dressed->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));   // a MetaHuman faces +Y

	FallbackBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FallbackBody"));
	FallbackBody->SetupAttachment(Capsule);
	FallbackBody->SetRelativeLocation(FVector(0.f, 0.f, -5.f));
	FallbackBody->SetRelativeScale3D(FVector(0.45f, 0.35f, 1.65f));
	FallbackBody->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FallbackBody->SetCanEverAffectNavigation(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Cylinder.Succeeded())
	{
		FallbackBody->SetStaticMesh(Cylinder.Object);
	}
}

// The capsule and what hangs in it: a standing person's, or that of somebody in a seat.
void ATDPerson::Settle()
{
	const float Half = bSits ? SitsAt : 90.f;
	Capsule->SetCapsuleSize(bSits ? 21.f : 34.f, Half);
	Body->SetRelativeLocation(FVector(0.f, 0.f, -Half));
	Dressed->SetRelativeLocation(FVector(0.f, 0.f, -Half));
}

void ATDPerson::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Settle();
	ApplyMeshAndAnim(false);
}

void ATDPerson::BeginPlay()
{
	Super::BeginPlay();
	HomeYaw = GetActorRotation().Yaw;
	Settle();
	ApplyMeshAndAnim(true);
	if (Way.Num() > 0 && Dressed->CanWalk())
	{
		SetOut();
	}
}

void ATDPerson::SetOut()
{
	TArray<TD::Cast::WalkPoint> Points;
	for (const FTDPersonStop& Stop : Way)
	{
		TD::Cast::WalkPoint& Point = Points.AddDefaulted_GetRef();
		Point.X = Stop.At.X;
		Point.Y = Stop.At.Y;
		Point.Wait = Stop.Wait;
		Point.bFace = Stop.bFace;
		Point.FaceYaw = Stop.FaceYaw;
	}
	const FVector Here = GetActorLocation();
	Going.SetPace(Pace);
	Going.Place(Here.X, Here.Y, HomeYaw);
	bGoes = Going.SetPath(Points.GetData(), Points.Num(), true);
	AboveGround = Here.Z - GroundUnder(Here);

	LoadSteps();
}

double ATDPerson::GroundUnder(const FVector& At) const
{
	FHitResult Hit;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(TDPersonGround), false, this);
	const bool bHit = TDRopeRay::Meets(GetWorld(), Hit, At, At - FVector(0.0, 0.0, 250.0), Query);
	return bHit ? Hit.ImpactPoint.Z : At.Z - 90.0;
}

// On along their way, unless something frightens them or the player stands before them.
void ATDPerson::LoadSteps()
{
	if (StepSounds.Num() > 0)
	{
		return;
	}
	for (int32 I = 1; I <= 6; ++I)
	{
		const FString Name = FString::Printf(TEXT("S_TD_Step_Walk_%02d"), I);
		if (USoundBase* Sound = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/Footsteps/%s.%s"), *Name, *Name), nullptr, LOAD_Quiet | LOAD_NoWarn))
		{
			StepSounds.Add(Sound);
		}
	}
	StepsFade = NewObject<USoundAttenuation>(this);
	StepsFade->Attenuation.AttenuationShapeExtents = FVector(150.f, 0.f, 0.f);
	StepsFade->Attenuation.FalloffDistance = 1600.f;
}

void ATDPerson::GoAbout(float DeltaSeconds)
{
	const FVector Here = GetActorLocation();
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	const FVector To = Player != nullptr ? Player->GetActorLocation() - Here : FVector(1.0e6, 0.0, 0.0);
	const bool bInTheWay = To.Size2D() < 150.0 && FMath::Abs(To.Z) < 150.0 && (GetActorForwardVector() | To.GetSafeNormal2D()) > 0.3;
	if (bScared || bInTheWay)
	{
		Going.Halt();
	}
	else
	{
		Going.Go();
	}
	if (bScared && Going.Get().bStanding)
	{
		bTurnedAway = true;      // FaceThreat has them now
		Dressed->Walk(0.f, 0.f, 0.f);
		return;
	}
	if (bTurnedAway)
	{
		bTurnedAway = false;
		Going.Place(Here.X, Here.Y, GetActorRotation().Yaw);
	}

	Going.Tick(DeltaSeconds);
	const TD::Cast::WalkPose Pose = Going.Get();
	FVector Now(Pose.X, Pose.Y, Here.Z);
	if (!Pose.bStanding)
	{
		Now.Z = FMath::FInterpTo(Here.Z, GroundUnder(Now) + AboveGround, DeltaSeconds, 8.f);
	}
	SetActorLocationAndRotation(Now, FRotator(0.0, Pose.Yaw, 0.0));
	HomeYaw = Pose.Yaw;
	Dressed->Walk(Pose.Speed, TD::Cast::Walk::CycleCm(Pose.Speed), Pose.Phase);

	SoundStep(Pose.Phase, Pose.Speed, Now);
}

void ATDPerson::SoundStep(double Phase, double Speed, const FVector& Now)
{
	const int32 Foot = Phase < 0.5 ? 0 : 1;      // the one that came down last: 0 the left
	const TArray<TObjectPtr<USoundBase>>& From = FollowDepth > 6.0 && WadeSounds.Num() > 0 ? WadeSounds : StepSounds;
	if (Foot != LastFoot && Speed > 15.0 && From.Num() > 0)
	{
		LastStep = (LastStep + 1 + FMath::RandRange(0, FMath::Max(From.Num() - 2, 0))) % From.Num();
		UGameplayStatics::PlaySoundAtLocation(this, From[LastStep], Now - FVector(0.0, 0.0, AboveGround), FMath::FRandRange(0.4f, 0.55f), FMath::FRandRange(0.86f, 0.95f), 0.f, StepsFade);
	}
	LastFoot = Foot;
}

double ATDPerson::FloorUnder(const FVector& At) const
{
	constexpr float Foot = 24.f;
	FHitResult Hit;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(TDPersonFloor), false, this);
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0)) { Query.AddIgnoredActor(Player); }
	const bool bHit = GetWorld()->SweepSingleByChannel(Hit, At, At - FVector(0.0, 0.0, 300.0), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(Foot), Query);
	return bHit && !Hit.bStartPenetrating ? Hit.Location.Z - Foot : GroundUnder(At);
}

void ATDPerson::Follow(TFunction<double(const FVector&)> Depth)
{
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	const FVector Here = GetActorLocation(), To = Player != nullptr ? Player->GetActorLocation() : Here;
	LoadSteps();
	Water = MoveTemp(Depth);
	for (int32 I = 1; I <= 4 && WadeSounds.Num() < 4; ++I)
	{
		const FString Name = FString::Printf(TEXT("S_TD_Wade_%02d"), I);
		if (USoundBase* Sound = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/Footsteps/%s.%s"), *Name, *Name), nullptr, LOAD_Quiet | LOAD_NoWarn))
		{
			WadeSounds.Add(Sound);
		}
	}
	After.Begin({Here.X, Here.Y}, {To.X, To.Y});
	AboveGround = Capsule->GetScaledCapsuleHalfHeight();
	FollowSpeed = 0.0;
	bFollows = true;
	bGoesThere = false;
	Gives.Begin(TD::Mission::AsidePlan());
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);      // in a doorway there is no room to step aside: he must get past all the same
}

void ATDPerson::GoTo(const FVector& At)
{
	// whoever follows stops short of the one who leads, so the place he is led to lies that much further on
	const FVector Here = GetActorLocation();
	if (!bFollows)
	{
		// from where they stand, and not by way of the player
		LoadSteps();
		Water = nullptr;
		After.Begin({Here.X, Here.Y}, {Here.X, Here.Y});
		AboveGround = Capsule->GetScaledCapsuleHalfHeight();
		FollowSpeed = 0.0;
		bFollows = true;
		Gives.Begin(TD::Mission::AsidePlan());
		Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	}
	There = At + (At - Here).GetSafeNormal2D() * 90.0;
	bGoesThere = true;
}

void ATDPerson::Stay()
{
	bFollows = bGoesThere = false;
	FollowSpeed = 0.0;
	Dressed->Walk(0.f, 0.f, 0.f);
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
}

void ATDPerson::TurnTo(const FVector& At, float Seconds)
{
	LookAt = At;
	LookFor = Seconds;
}

void ATDPerson::Change(UAnimSequence* Loop, bool bNowSits, float Seconds, const FVector& Shift)
{
	const FVector Floor = GetActorLocation() - FVector(0.0, 0.0, bSits ? SitsAt : 90.f);
	bSits = bNowSits;
	Settle();
	SetActorLocation(Floor + FVector(0.0, 0.0, bSits ? SitsAt : 90.f));
	if (Loop != nullptr)
	{
		Idle = Loop;
		Dressed->TakeLoopsBeside(Loop);
		Dressed->Play(Loop, IdleRate, Seconds, 0.f);
	}
	Dressed->SetBusy(true, false);      // the feet go where the new loop has them
	ShiftBy = Shift;
	ShiftFor = FMath::Max(Seconds, 0.05f);
}

void ATDPerson::ShiftOn(float DeltaSeconds)
{
	const double Share = FMath::Clamp(DeltaSeconds / FMath::Max(ShiftFor, DeltaSeconds), 0.f, 1.f);
	AddActorWorldOffset(ShiftBy * Share);
	ShiftBy *= 1.0 - Share;
	ShiftFor -= DeltaSeconds;
	if (ShiftFor <= 0.f && !bSits)
	{
		Dressed->SetBusy(false, false);
	}
}

void ATDPerson::FollowOn(float DeltaSeconds)
{
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (Player == nullptr || DeltaSeconds <= 0.f)
	{
		return;
	}
	const FVector Here = GetActorLocation();
	const FVector Lead = bGoesThere ? There : Player->GetActorLocation();
	// nobody walks off or stands still from one moment to the next: the follower's clock starts slowly and runs down in time (1.4 m/s2 up, 1.2 down)
	const bool bOnTheWay = After.GetState() == TD::Mission::FollowState::Walking;
	const double Full = FMath::Max(After.GetSpeed(), 30.0), Left = FMath::Max(After.GetBehind() - 90.0, 0.0);
	Made = bOnTheWay ? FMath::Min3(Made + 140.0 * DeltaSeconds, FMath::Sqrt(240.0 * Left), Full) : 0.0;
	const double Clock = bOnTheWay ? FMath::Clamp(Made / Full, 0.08, 1.0) : After.GetBehind() < 600.0 ? 0.08 : 1.0;
	After.Tick(DeltaSeconds * Clock, {Lead.X, Lead.Y}, [this, &Here](const TD::Mission::FollowSpot& P)
	{
		const FVector Over(P.X, P.Y, Here.Z + 30.0);
		return Water ? Water(FVector(P.X, P.Y, FloorUnder(Over))) : 0.0;
	});
	const TD::Mission::FollowSpot At = After.GetPlace();
	const FVector Him = Player->GetActorLocation();
	FVector Goes = Player->GetVelocity();
	// nor do they stand between him and what he is about to use
	if ((LookAgain -= DeltaSeconds) <= 0.f)
	{
		LookAgain = 0.2f;
		const FVector Eye = Player->GetPawnViewLocation(), View = Player->GetControlRotation().Vector();
		for (TActorIterator<ATDMissionSpot> It(GetWorld()); It; ++It)
		{
			const FVector To = It->GetActorLocation() - Eye;
			const double Far = To.Size2D();
			if (!It->bEnabled || To.SizeSquared() > FMath::Square(280.0) || Far < 30.0 || (To.GetSafeNormal() | View) < 0.78) { continue; }
			const FVector Dir = To.GetSafeNormal2D(), D(At.X - Eye.X, At.Y - Eye.Y, 0.0);
			const double Along = D | Dir, Off = FMath::Abs(D.X * Dir.Y - D.Y * Dir.X);
			if (Along > 10.0 && Along < Far + 30.0 && Off < 52.0) { ClearWay = Dir * 60.0; ClearFor = 1.4f; break; }
		}
	}
	ClearFor -= DeltaSeconds;
	if (ClearFor > 0.f && Goes.SizeSquared2D() < FMath::Square(50.0)) { Goes = ClearWay; }
	Gives.Tick(DeltaSeconds, {At.X, At.Y, Him.X, Him.Y, Goes.X, Goes.Y}, [this, &At, &Here](double DirX, double DirY, double Far)
	{
		const FVector From(At.X, At.Y, Here.Z + 10.0), To = From + FVector(DirX, DirY, 0.0) * Far;
		FCollisionQueryParams Query(SCENE_QUERY_STAT(TDPersonAside), false, this);
		if (const APawn* Who = UGameplayStatics::GetPlayerPawn(this, 0)) { Query.AddIgnoredActor(Who); }
		FHitResult Hit;
		const bool bHit = GetWorld()->SweepSingleByChannel(Hit, From, To, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(26.f, 62.f), Query);
		const double Free = !bHit ? Far : Hit.bStartPenetrating ? 0.0 : Far * Hit.Time;
		const FVector End = From + FVector(DirX, DirY, 0.0) * Free;
		return FMath::Abs(FloorUnder(End) - FloorUnder(From)) < 24.0 ? Free : 0.0;      // not off the boards, not off a step
	});
	FVector Now(At.X + Gives.GetX(), At.Y + Gives.GetY(), Here.Z);
	FollowSpeed = FVector::Dist2D(Now, Here) / DeltaSeconds;
	Now.Z = FMath::FInterpTo(Here.Z, FloorUnder(Now + FVector(0.0, 0.0, 30.0)) + AboveGround, DeltaSeconds, 9.0);
	FollowDepth = Water ? Water(Now - FVector(0.0, 0.0, AboveGround)) : 0.0;
	const bool bWalks = After.GetSpeed() > 5.0;
	const FVector To = bWalks ? Now - Here : (LookFor > 0.f ? LookAt : Player->GetActorLocation()) - Here;
	LookFor -= DeltaSeconds;
	double Yaw = GetActorRotation().Yaw;
	if (To.SizeSquared2D() > 1.0e-4)
	{
		// whoever stands turns the head and the chest first; the feet come after them from 35 degrees on, and then all the way
		const double Want = To.Rotation().Yaw, Off = FMath::Abs(FMath::FindDeltaAngleDegrees(Yaw, Want));
		bFeetTurn = bWalks || (bFeetTurn ? Off > 3.0 : Off > 35.0);
		if (bFeetTurn) { Yaw = FMath::FixedTurn(Yaw, Want, (!bWalks ? 85.0 : FollowSpeed < 60.0 ? 260.0 : 140.0) * DeltaSeconds      /* the turn comes before the stride */); }
	}
	SetActorLocationAndRotation(Now, FRotator(0.0, Yaw, 0.0));
	HomeYaw = Yaw;
	const double Cycle = FMath::Max(TD::Cast::Walk::CycleCm(FollowSpeed), 20.0);
	FollowPhase = FMath::Frac(FollowPhase + FollowSpeed * DeltaSeconds / Cycle);
	Dressed->Walk(FollowSpeed, Cycle, FollowPhase);
	SoundStep(FollowPhase, FollowSpeed, Now);
}

void ATDPerson::Faint(float Share)
{
	Dressed->Faint(Share);
}

// A lamp half a metre from somebody's neck burns it white in every picture; from a little over a metre it is only bright, and that is where this stops.
float ATDPerson::SparesOthers(const FVector& At, const FVector& Forward) const
{
	constexpr double Reach = 220.0, Least = 0.12;
	double Share = 1.0;
	for (TActorIterator<ATDPerson> It(GetWorld()); It; ++It)
	{
		if (*It == this || It->IsHidden()) { continue; }
		for (const double Up : { 70.0, 35.0, 0.0 })                                      // head, chest and hip: the actor stands at the capsule's middle
		{
			const FVector To = It->GetActorLocation() + FVector(0.0, 0.0, Up) - At;
			const double Far = To.Size() - 12.0;
			if (Far < Reach) { Share = FMath::Min(Share, FMath::Lerp(1.0, FMath::Max(FMath::Square(FMath::Max(Far, 0.0) / Reach), Least), FMath::SmoothStep(0.80, 0.97, FVector::DotProduct(Forward, To.GetSafeNormal())))); }
		}
	}
	return FMath::Min(static_cast<float>(Share), SparesRock(this, At, Forward));
}

// Rock an arm's length before him is no better: with the lamp full on it was a white hole in the picture (Theo on the sill in 3.6).
float ATDPerson::SparesRock(const AActor* Whose, const FVector& At, const FVector& Forward, double Wall)
{
	constexpr double Least = 0.04;
	FHitResult Hit;
	if (Whose == nullptr || !TDRopeRay::Meets(Whose->GetWorld(), Hit, At + Forward * 6.0, At + Forward * Wall, FCollisionQueryParams(SCENE_QUERY_STAT(TDLampWall), true, Whose))) { return 1.f; }
	return static_cast<float>(FMath::Max(FMath::Square((Hit.Distance + 6.0) / Wall), Least));
}

// Nobody who has been underground twice looks at somebody with the lamp full on: it goes down while they face him.
void ATDPerson::TickLamp(float DeltaSeconds)
{
	FVector At, Forward;
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (Player == nullptr || !Dressed->GetLamp(At, Forward)) { return; }
	const FVector To = Player->GetPawnViewLocation() - At;
	const bool bInHisFace = To.SizeSquared() < FMath::Square(700.0) && FVector::DotProduct(Forward.GetSafeNormal2D(), To.GetSafeNormal2D()) > 0.72;
	if ((LookForOthers -= DeltaSeconds) <= 0.f) { LookForOthers = 0.2f; OthersShare = SparesOthers(At, Forward); }
	LampShare = FMath::FInterpTo(LampShare, !bLampOn ? 0.f : bInHisFace ? 0.07f : OthersShare, DeltaSeconds, bInHisFace ? 9.f : 3.5f);
	Dressed->DimLamp(LampShare);
}

void ATDPerson::ApplyMeshAndAnim(bool bPlayAnim)
{
	if (Dressed->Dress(Human.LoadSynchronous(), Kit.LoadSynchronous(), Helmet.LoadSynchronous(), HiddenUnderHelmet))
	{
		for (const TPair<FName, TSoftObjectPtr<UMaterialInterface>>& P : KitPaint) { Dressed->Paint(P.Key, P.Value.LoadSynchronous()); }
		Body->SetVisibility(false);
		FallbackBody->SetVisibility(false);
		if (!Hat.IsNull())
		{
			Dressed->PutOn(Hat.LoadSynchronous(), HatOf.LoadSynchronous(), HatSize, HatShift, HatPaint.LoadSynchronous());
			Dressed->TakeOff(HatHung);
			Dressed->LightLamp(LampCandela, LampAt, LampGlass.LoadSynchronous());
		}
		Dressed->SetRestingMood(RestingMood);
		if (bPlayAnim)
		{
			Dressed->Play(Idle.LoadSynchronous(), IdleRate, 0.f, FMath::FRand());
		}
		return;
	}
	USkeletalMesh* LoadedMesh = !Mesh.IsNull() ? Mesh.LoadSynchronous() : nullptr;
	if (LoadedMesh != nullptr)
	{
		Body->SetSkeletalMeshAsset(LoadedMesh);
		Body->SetVisibility(true);
		if (FallbackBody != nullptr)
		{
			FallbackBody->SetVisibility(false);
		}
	}
	else if (FallbackBody != nullptr)
	{
		FallbackBody->SetVisibility(Body->GetSkeletalMeshAsset() == nullptr);
	}

	if (bPlayAnim && Body->GetSkeletalMeshAsset() != nullptr && !Idle.IsNull())
	{
		if (UAnimSequence* Seq = Idle.LoadSynchronous())
		{
			Body->PlayAnimation(Seq, true);
			Body->SetPlayRate(IdleRate);
			const float Len = Seq->GetPlayLength();
			if (Len > 0.f)
			{
				Body->SetPosition(FMath::FRand() * Len, false);
			}
		}
	}
}

void ATDPerson::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Dressed->IsDressed())
	{
		Dressed->LookAround(DeltaSeconds);
		if (LampCandela > 0.f) { TickLamp(DeltaSeconds); }
		if (Dressed->GetScaredLoop() != nullptr && Dressed->IsScared() != bScared)
		{
			bScared = !bScared;
			Dressed->Play(bScared ? Dressed->GetScaredLoop() : Idle.LoadSynchronous(), bScared ? 1.f : IdleRate, bScared ? 0.35f : 1.5f, FMath::FRand());
		}
		if (ShiftFor > 0.f)
		{
			ShiftOn(DeltaSeconds);
		}
		if (bFollows)
		{
			FollowOn(DeltaSeconds);
			return;
		}
		if (bGoes)
		{
			GoAbout(DeltaSeconds);
		}
		if (Dressed->GetScaredLoop() != nullptr && (!bGoes || bTurnedAway))      // whoever has none cannot get up
		{
			const FRotator Now = GetActorRotation();
			SetActorRotation(FRotator(Now.Pitch, Dressed->FaceThreat(Now.Yaw, HomeYaw, DeltaSeconds), Now.Roll));
		}
		return;
	}
	if (!bFacesPlayer || DeltaSeconds <= 0.f)
	{
		return;
	}
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (Player == nullptr)
	{
		return;
	}
	FVector ToPlayer = Player->GetActorLocation() - GetActorLocation();
	const float DistSq = ToPlayer.SizeSquared();
	ToPlayer.Z = 0.f;
	if (DistSq <= FMath::Square(400.f) && ToPlayer.SizeSquared() > 25.f)
	{
		const float TargetYaw = ToPlayer.Rotation().Yaw;
		const FRotator Cur = GetActorRotation();
		const float NewYaw = FMath::FixedTurn(Cur.Yaw, TargetYaw, 60.f * DeltaSeconds);
		SetActorRotation(FRotator(Cur.Pitch, NewYaw, Cur.Roll));
	}
}

FText ATDPerson::GetInteractVerb() const
{
	if (TalkFirst.IsNone())
	{
		return FText::GetEmpty();
	}
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		if (const UTDTalkComponent* Talk = Player->FindComponentByClass<UTDTalkComponent>())
		{
			if (Talk->IsTalking())
			{
				return FText::GetEmpty();
			}
		}
	}
	return LOCTEXT("Talk", "Talk");
}

void ATDPerson::Interact(ATDCharacter* Who)
{
	if (Who == nullptr || Who->Talk == nullptr || TalkFirst.IsNone() || Who->Talk->IsTalking())
	{
		return;
	}
	Who->Talk->Begin(TalkFirst, this);
}

#undef LOCTEXT_NAMESPACE
