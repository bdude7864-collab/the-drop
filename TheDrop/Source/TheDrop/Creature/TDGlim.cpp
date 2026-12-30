// THE DROP - a Glim in the world. See TDGlim.h.
#include "Creature/TDGlim.h"

#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Creature/TDJumpscareComponent.h"
#include "Creature/TDLooter.h"
#include "EngineUtils.h"
#include "Gear/TDPistolComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Gear/TDHeadLampComponent.h"
#include "Inventory/TDThrownLight.h"
#include "Kismet/GameplayStatics.h"
#include "Animation/AnimSequence.h"
#include "Creature/TDGlimAnimInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "NavigationPath.h"
#include "NavigationSystem.h"
#include "Rope/TDRopeRay.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "Materials/MaterialInterface.h"
#include "Playtest/TDPlaytestLogComponent.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	constexpr double GlimCmPerM = 100.0;
	TD::Creature::Vec ToMetres(const FVector& V) { return {V.X / GlimCmPerM, V.Y / GlimCmPerM, V.Z / GlimCmPerM}; }
	FVector ToCm(const TD::Creature::Vec& V) { return FVector(V.X, V.Y, V.Z) * GlimCmPerM; }
}

ATDGlim::ATDGlim()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Body"));
	Body->InitCapsuleSize(30.f, 60.f);   // low and long-limbed: about 1.2 m tall when it rears
	Body->SetCollisionProfileName(TEXT("Pawn"));
	Body->SetCanEverAffectNavigation(false);   // a moving body would cut a hole in the navmesh it walks on
	RootComponent = Body;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ScareHead(TEXT("/Game/TheDrop/Creatures/Glim/SM_TD_Glim_ScareHead.SM_TD_Glim_ScareHead"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Skin(TEXT("/Game/TheDrop/Creatures/Glim/Materials/M_TD_Glim_Skin.M_TD_Glim_Skin"));
	Torso = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Torso"));
	Torso->SetCanEverAffectNavigation(false);
	Torso->SetupAttachment(Body);
	Torso->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (Cylinder.Succeeded())
	{
		Torso->SetStaticMesh(Cylinder.Object);
	}
	Torso->SetRelativeScale3D(FVector(0.38f, 0.38f, 1.05f));
	if (Skin.Succeeded())
	{
		Torso->SetMaterial(0, Skin.Object);
	}
	Head = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Head"));
	Head->SetCanEverAffectNavigation(false);
	Head->SetupAttachment(Body);
	Head->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (ScareHead.Succeeded())
	{
		Head->SetStaticMesh(ScareHead.Object);
	}
	Head->SetRelativeLocation(FVector(14.f, 0.f, 58.f));

	// the animal itself (blender/td_glim_body_export.py, about 2 m from snout to tail, crouched 0.5 m high), standing on
	// the floor under the capsule; its snout points along +Y as imported, so it turns to face where the Glim goes (+X).
	// Static in its crawl pose until it's rigged; the grey-box shapes stay as the fallback.
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Animal(TEXT("/Game/TheDrop/Creatures/Glim/SM_TD_Glim_Body.SM_TD_Glim_Body"));
	Shape = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Shape"));
	Shape->SetCanEverAffectNavigation(false);
	Shape->SetupAttachment(Body);
	Shape->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Shape->SetRelativeLocation(FVector(0.f, 0.f, -60.f));
	Shape->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	if (Animal.Succeeded())
	{
		Shape->SetStaticMesh(Animal.Object);
		Torso->SetVisibility(false);
		Head->SetVisibility(false);
	}

	// the rigged animal and its crawl (blender/td_glim_rig.py), in place of the static one when it's there
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> Rigged(TEXT("/Game/TheDrop/Creatures/Glim/SK_TD_Glim.SK_TD_Glim"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> CrawlAnim(TEXT("/Game/TheDrop/Creatures/Glim/A_TD_Glim_Crawl.A_TD_Glim_Crawl"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> ChargeAnim(TEXT("/Game/TheDrop/Creatures/Glim/A_TD_Glim_Charge.A_TD_Glim_Charge"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> IdleAnim(TEXT("/Game/TheDrop/Creatures/Glim/A_TD_Glim_Idle.A_TD_Glim_Idle"));
	Rig = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Rig"));
	Rig->SetCanEverAffectNavigation(false);
	Rig->SetupAttachment(Body);
	Rig->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rig->SetRelativeLocation(FVector(0.f, 0.f, -60.f));
	Rig->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	if (Rigged.Succeeded() && CrawlAnim.Succeeded())
	{
		Rig->SetSkeletalMeshAsset(Rigged.Object);
		Crawl = CrawlAnim.Object;
		Charge = ChargeAnim.Succeeded() ? ChargeAnim.Object : nullptr;
		Idle = IdleAnim.Succeeded() ? IdleAnim.Object : nullptr;
		Shape->SetVisibility(false);
	}

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Body);
	Glow->SetMobility(EComponentMobility::Movable);
	// The spill of the photophores: under the chest, and shining from a ball the size of the trunk, not a point.
	// A point against the skin burnt the head out white in the dark (review/td_glow_*.png).
	Glow->SetRelativeLocation(FVector(15.f, 0.f, -40.f));
	Glow->SourceRadius = 35.f;
	Glow->IntensityUnits = ELightUnits::Lumens;
	Glow->Intensity = 3.f;
	Glow->AttenuationRadius = 180.f;
	Glow->CastShadows = false;
	Glow->SetLightColor(FLinearColor(0.35f, 0.85f, 1.f));   // cold blue-green photophores
}

void ATDGlim::BeginPlay()
{
	Super::BeginPlay();
	Home = GetActorLocation();
	Breath = Voice(TEXT("S_TD_Glim_Breath"), 0.5f, 1200.f);
	if (Crawl != nullptr && Rig->GetSkeletalMeshAsset() != nullptr)
	{
		Rig->SetAnimInstanceClass(UTDGlimAnimInstance::StaticClass());
		GlimAnim = Cast<UTDGlimAnimInstance>(Rig->GetAnimInstance());
		if (GlimAnim != nullptr)
		{
			GlimAnim->SetClips(Idle, Crawl, Charge);
			Playing = Idle != nullptr ? Idle : Crawl;
		}
		else
		{
			Rig->PlayAnimation(Crawl, true);
			Rig->SetPlayRate(0.f);
			Playing = Crawl;
		}
		UE_LOG(LogTemp, Display, TEXT("[TD glim] %s crawls: %s, %.2f s loop, body %s from its feet, %s across"), *GetName(), *Crawl->GetName(),
			Crawl->GetPlayLength(), *(Rig->Bounds.Origin - GetActorLocation()).ToCompactString(), *(Rig->Bounds.BoxExtent * 2.f).ToCompactString());
	}
	// Head mesh is jumpscare size: scale it to a real skull, about 25 cm long.
	if (Head->GetStaticMesh() != nullptr)
	{
		const float Size = Head->GetStaticMesh()->GetBounds().BoxExtent.GetMax() * 2.f;
		Head->SetWorldScale3D(FVector(Size > 1.f ? 25.f / Size : 1.f));
	}
	Brain.Reset(ToMetres(Home), static_cast<std::uint32_t>(GetUniqueID()) | 1u);
	UE_LOG(LogTemp, Display, TEXT("[TD glim] %s woke at %s"), *GetName(), *Home.ToString());
}

void ATDGlim::GatherLights(TArray<TD::Creature::GlimLight>& Out, TArray<AActor*>& Sources) const
{
	Out.Reset();
	Sources.Reset();
	const FVector Eyes = GetActorLocation() + FVector(0.f, 0.f, 50.f);
	// the player's lamp: what it is right now (a dying cell is dimmer, red is invisible to them)
	if (APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		const UTDHeadLampComponent* Lamp = Player->FindComponentByClass<UTDHeadLampComponent>();
		const UCameraComponent* Camera = Player->FindComponentByClass<UCameraComponent>();
		if (Lamp != nullptr && !Lamp->IsSwapping() && Lamp->GetLamp().GetMode() != TD::Gear::LampMode::Off)
		{
			const TD::Gear::Lamp& L = Lamp->GetLamp();
			const bool bWhite = L.GetMode() == TD::Gear::LampMode::White;
			TD::Creature::GlimLight G;
			const FVector At = Camera != nullptr ? Camera->GetComponentLocation() : Player->GetActorLocation();
			G.Pos = ToMetres(At);
			G.Lumens = (bWhite ? L.Spec.WhiteLumens : L.Spec.RedLumens) * L.Strength();
			G.bWhite = bWhite;
			G.bPlayer = true;
			// it sees the lamp, or the spot the beam lights when the lamp itself is hidden behind something
			G.bInSight = CanSee(Eyes, At, Player);
			if (!G.bInSight && bWhite && Camera != nullptr)
			{
				const FVector Ahead = At + Camera->GetForwardVector() * 600.f;
				FHitResult Lit;
				FCollisionQueryParams Beam(SCENE_QUERY_STAT(TDGlimBeam), false, Player);
				const FVector Spot = GetWorld()->LineTraceSingleByChannel(Lit, At, Ahead, ECC_Visibility, Beam)
					? Lit.ImpactPoint + Lit.ImpactNormal * 20.f : Ahead;
				G.bInSight = CanSee(Eyes, Spot, Player);
			}
			Out.Add(G);
			Sources.Add(Player);
		}
	}
	// a muzzle flash: gone at once, but it stays in their eyes long enough to draw every one in sight of it
	if (APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		FVector Where;
		const UTDPistolComponent* Gun = Player->FindComponentByClass<UTDPistolComponent>();
		if (Gun != nullptr && Gun->GetFlash(Where))
		{
			TD::Creature::GlimLight G;
			G.Pos = ToMetres(Where);
			G.Lumens = Gun->GetPistol().Spec.FlashLumens;
			G.bWhite = true;
			G.bPlayer = true;
			G.bInSight = CanSee(Eyes, Where, Player);
			Out.Add(G);
			Sources.Add(Player);
		}
	}
	// thrown lights: a lure counts while it's lit (they see its flashing as one light), a red flare never
	TArray<ATDThrownLight*> Thrown;
	ATDThrownLight::GetLights(GetWorld(), Thrown);
	for (ATDThrownLight* T : Thrown)
	{
		TD::Creature::GlimLight G;
		G.Pos = ToMetres(T->GetActorLocation());
		G.Lumens = T->GetKind() == ETDLightKind::Lure ? 650.0 : T->GetKind() == ETDLightKind::RescueFlare ? 4000.0 : 1800.0;
		G.bWhite = T->IsVisibleToGlims();
		G.bInSight = G.bWhite && CanSeeGlow(Eyes, T);
		G.bRepels = T->RepelsGlims();
		Out.Add(G);
		Sources.Add(T);
	}
	// looters: a head torch is white light like any other, and the man under it is a lit person: a Glim that gets
	// to him takes him (ATDLooter::Taken). A warning shot's flash is only a light, and so is the torch of a man
	// already taken.
	for (TActorIterator<ATDLooter> It(GetWorld()); It; ++It)
	{
		FVector Where;
		float Lumens = 0.f;
		if (It->GetTorch(Where, Lumens))
		{
			TD::Creature::GlimLight G;
			G.Pos = ToMetres(Where);
			G.Lumens = Lumens;
			G.bInSight = CanSee(Eyes, Where, *It);
			G.bLooter = It->CanBeTaken();
			Out.Add(G);
			Sources.Add(*It);
		}
		if (It->GetFlash(Where))
		{
			TD::Creature::GlimLight G;
			G.Pos = ToMetres(Where);
			G.Lumens = 9000.0;
			G.bInSight = CanSee(Eyes, Where, *It);
			Out.Add(G);
			Sources.Add(*It);
		}
	}
}

bool ATDGlim::CanSee(const FVector& Eyes, const FVector& Target, const AActor* Source) const
{
	// a body doesn't hide a light's glow, so people never block the view
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDGlimSight), false, this);
	Params.AddIgnoredActor(Source);
	Params.AddIgnoredActor(UGameplayStatics::GetPlayerPawn(this, 0));
	FHitResult Hit;
	return !GetWorld()->LineTraceSingleByChannel(Hit, Eyes, Target, ECC_Visibility, Params);
}

bool ATDGlim::CanSeeGlow(const FVector& Eyes, const AActor* Light) const
{
	// they see the pool of light a can throws, not just the bulb: one lying behind a crate or in a doorway still lights
	// the air and the walls above it and the ground in front of it. A spot counts if the bulb lights it and the Glim can see it.
	const FVector Bulb = Light->GetActorLocation() + FVector(0.f, 0.f, 10.f);
	if (CanSee(Eyes, Bulb, Light))
	{
		return true;
	}
	const FVector Toward = FVector(Eyes.X - Bulb.X, Eyes.Y - Bulb.Y, 0.f).GetSafeNormal();
	const FVector Side(-Toward.Y, Toward.X, 0.f);
	const FVector Pool[] = {Bulb + FVector(0.f, 0.f, 110.f), Bulb + FVector(0.f, 0.f, 220.f), Bulb + Toward * 120.f + FVector(0.f, 0.f, 60.f),
		Bulb + Side * 120.f + FVector(0.f, 0.f, 60.f), Bulb - Side * 120.f + FVector(0.f, 0.f, 60.f)};
	for (const FVector& Spot : Pool)
	{
		if (CanSee(Bulb, Spot, Light) && CanSee(Eyes, Spot, Light))
		{
			return true;
		}
	}
	return false;
}

// how high a step the Glim takes in its stride (a kerb, a lip of rubble, a slope's rise)
static constexpr float GlimStepUpCm = 45.f;

void ATDGlim::MoveToward(const FVector& Goal, float SpeedCmS, float DeltaSeconds)
{
	FVector To = Goal - GetActorLocation();
	To.Z = 0.f;
	const float Dist = To.Size();
	if (Dist < 1.f || SpeedCmS <= 0.f)
	{
		return;
	}
	const FVector Next = NextWaypoint(Goal);
	To = FVector(Next.X - GetActorLocation().X, Next.Y - GetActorLocation().Y, 0.f);
	if (To.SizeSquared() < 1.f)
	{
		return;
	}
	const FVector Dir = To.GetSafeNormal();
	SetActorRotation(FMath::RInterpTo(GetActorRotation(), Dir.Rotation(), DeltaSeconds, 6.f));
	// Step up first, as feet do, so rising ground and kerbs don't stop it: a flat sweep ran into any slope (the
	// debris cone on Layer 2) and slid along it for ever. The floor below puts it back down.
	const FVector Before = GetActorLocation();
	AddActorWorldOffset(FVector(0.f, 0.f, GlimStepUpCm), true);
	const float Lifted = static_cast<float>(GetActorLocation().Z - Before.Z);
	FHitResult Hit;
	AddActorWorldOffset(Dir * FMath::Min(Dist, SpeedCmS * DeltaSeconds), true, &Hit);
	if (Hit.bStartPenetrating)
	{
		// started inside something (a kerb, a crate it was put against): step out of it, then try again
		AddActorWorldOffset(Hit.Normal * (Hit.PenetrationDepth + 1.f), false);
		AddActorWorldOffset(Dir * FMath::Min(Dist, SpeedCmS * DeltaSeconds), true, &Hit);
	}
	if (Hit.bBlockingHit && !Hit.bStartPenetrating)
	{
		// slide along whatever it ran into
		const FVector Slide = FVector::VectorPlaneProject(Dir, Hit.Normal).GetSafeNormal2D();
		AddActorWorldOffset(Slide * SpeedCmS * DeltaSeconds * (1.f - Hit.Time), true);
	}
	// keep its feet on the ground
	const FVector From = GetActorLocation() + FVector(0.f, 0.f, 80.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDGlimFloor), false, this);
	if (APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		Params.AddIgnoredActor(Player);
	}
	FHitResult Floor;
	if (TDRopeRay::Meets(GetWorld(), Floor, From, From - FVector(0.f, 0.f, 400.f + Lifted), Params))
	{
		// a hair above the floor, so the next step isn't swept from inside it
		SetActorLocation(FVector(GetActorLocation().X, GetActorLocation().Y, Floor.ImpactPoint.Z + Body->GetScaledCapsuleHalfHeight() + 2.f));
	}
	else
	{
		AddActorWorldOffset(FVector(0.f, 0.f, -Lifted), false);   // no floor in reach: don't keep rising
	}
}

void ATDGlim::GetBodyAxis(FVector& OutTail, FVector& OutSnout) const
{
	// the animal lies along the way it faces, about 2 m from snout to tail, its back half a metre off the floor
	const FVector Low = GetActorLocation() - FVector(0.f, 0.f, 30.f);
	OutTail = Low - GetActorForwardVector() * 90.f;
	OutSnout = Low + GetActorForwardVector() * 100.f;
}

void ATDGlim::SetGlow(float Lumens, const FVector& At, float Radius)
{
	if (Glow != nullptr)
	{
		GlowLumens = FMath::Max(0.f, Lumens);   // Tick pulses round this (it used to overwrite it with 6)
		Glow->SetIntensity(GlowLumens);
		Glow->SetRelativeLocation(At);
		Glow->SetSourceRadius(FMath::Max(0.f, Radius));
	}
}

void ATDGlim::Shot()
{
	// it never dies: a bullet sends it bolting for its own ground
	Brain.Hurt();
	Voice(TEXT("S_TD_Glim_Chitter"), 1.f, 3000.f);
	UE_LOG(LogTemp, Display, TEXT("[TD glim] %s is shot: it bolts"), *GetName());
}

UAudioComponent* ATDGlim::Voice(const TCHAR* Name, float Volume, float FalloffCm)
{
	// heard from where it is: close by it's loud, a dozen metres off in the dark it's barely there
	USoundBase* Sound = Cast<USoundBase>(FSoftObjectPath(FString::Printf(TEXT("/Game/TheDrop/Audio/Creature/%s.%s"), Name, Name)).TryLoad());
	if (Sound == nullptr)
	{
		return nullptr;
	}
	FSoundAttenuationSettings Falloff;
	Falloff.bAttenuate = true;
	Falloff.bSpatialize = true;
	Falloff.AttenuationShapeExtents = FVector(100.f, 0.f, 0.f);
	Falloff.FalloffDistance = FalloffCm;
	UAudioComponent* Audio = UGameplayStatics::SpawnSoundAttached(Sound, Body, NAME_None, FVector(0.f, 0.f, 50.f),
		EAttachLocation::KeepRelativeOffset, true, Volume, 1.f, 0.f, nullptr, nullptr, true);
	if (Audio != nullptr)
	{
		Audio->AdjustAttenuation(Falloff);
	}
	return Audio;
}

FVector ATDGlim::NextWaypoint(const FVector& Goal)
{
	// round walls and crates on the level's navmesh; straight at it where there is none
	UWorld* World = GetWorld();
	const float Now = World->GetTimeSeconds();
	if (Now - PathTime > 0.4f || FVector::DistSquared(Goal, PathGoal) > FMath::Square(100.f))
	{
		PathTime = Now;
		PathGoal = Goal;
		PathPoints.Reset();
		PathIndex = 1;
		const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(World);
		const UNavigationPath* Path = Nav != nullptr && Nav->GetDefaultNavDataInstance() != nullptr
			? UNavigationSystemV1::FindPathToLocationSynchronously(World, GetActorLocation(), Goal, this) : nullptr;
		if (Path != nullptr && Path->IsValid() && Path->PathPoints.Num() > 1)
		{
			PathPoints = Path->PathPoints;
		}
		const FString Way = Nav == nullptr || Nav->GetDefaultNavDataInstance() == nullptr ? TEXT("no navmesh: straight at it")
			: PathPoints.Num() == 0 ? TEXT("no way there on the navmesh: straight at it")
			: Path->IsPartial() ? TEXT("part of the way") : TEXT("a way there");
		if (Way != LastWay)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD glim] %s: %s (%d points)"), *GetName(), *Way, PathPoints.Num());
			LastWay = Way;
		}
	}
	while (PathIndex < PathPoints.Num() && FVector::Dist2D(GetActorLocation(), PathPoints[PathIndex]) < 40.f)
	{
		++PathIndex;
	}
	return PathIndex < PathPoints.Num() ? PathPoints[PathIndex] : Goal;
}

void ATDGlim::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	TArray<TD::Creature::GlimLight> Lights;
	TArray<AActor*> Sources;
	GatherLights(Lights, Sources);
	// distances are judged from its head, which is about level with a crouching person's
	const FVector Eyes = GetActorLocation() + FVector(0.f, 0.f, 50.f);
	const TD::Creature::GlimMove Move = Brain.Tick(DeltaSeconds, ToMetres(Eyes), Lights.GetData(), Lights.Num());

	if (Move.State != LastState)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD glim] %s: %s -> %s at %s"), *GetName(), UTF8_TO_TCHAR(TD::Creature::GlimStateName(LastState)),
			UTF8_TO_TCHAR(TD::Creature::GlimStateName(Move.State)), *GetActorLocation().ToCompactString());
		if (APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
		{
			if (UTDPlaytestLogComponent* Log = Player->FindComponentByClass<UTDPlaytestLogComponent>())
			{
				Log->Mark(TEXT("glim"), UTF8_TO_TCHAR(TD::Creature::GlimStateName(Move.State)));
			}
		}
		// what you hear: it clicks when it sees a light, its claws when it charges or goes, its breath quickens
		using TD::Creature::GlimState;
		if (Move.State == GlimState::Drawn && LastState != GlimState::Hunt && GetWorld()->GetTimeSeconds() - LastChitter > 4.f)
		{
			LastChitter = GetWorld()->GetTimeSeconds();
			Voice(TEXT("S_TD_Glim_Chitter"), 0.8f, 2500.f);
		}
		else if (Move.State == GlimState::Hunt)
		{
			Voice(TEXT("S_TD_Glim_Rush"), 1.f, 3000.f);
		}
		else if (Move.State == GlimState::Withdraw)
		{
			Voice(TEXT("S_TD_Glim_Skitter"), 0.8f, 2500.f);
		}
		if (Breath != nullptr)
		{
			Breath->SetPitchMultiplier(Move.State == GlimState::Hunt ? 1.35f : Move.State == GlimState::Drawn ? 1.15f : 1.f);
		}
		LastState = Move.State;
	}

	if (Move.bStrike)
	{
		if (ATDLooter* Man = Sources.IsValidIndex(Move.Target) ? Cast<ATDLooter>(Sources[Move.Target]) : nullptr)
		{
			// it has a looter: he goes off into the dark behind it
			Man->Taken(this);
		}
		else if (APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
		{
			// one catch at a time: a second Glim arriving while the first has you just goes off with it
			UTDJumpscareComponent* Scare = Player->FindComponentByClass<UTDJumpscareComponent>();
			if (Scare == nullptr || !Scare->IsPlaying())
			{
				if (Scare != nullptr)
				{
					Scare->bWakeAtCampAfter = true;   // "You wake at the last camp, and the injury systems apply"
					Scare->Play();
				}
				if (UTDInjuryComponent* PlayerBody = Player->FindComponentByClass<UTDInjuryComponent>())
				{
					PlayerBody->TakenByGlim(static_cast<float>(Brain.Spec.ChargeSpeed));
				}
			}
		}
		// the brain is withdrawing now: it goes off into the dark on its own legs while the screen is black
	}
	MoveToward(ToCm(Move.Goal), static_cast<float>(Move.Speed * GlimCmPerM), DeltaSeconds);
	if (Crawl != nullptr && Crawl->GetPlayLength() > 0.f)
	{
		// Standing it idles, stalking it crawls, and above 2.5 m/s (the charge, and bolting off) it bounds; it holds a
		// bound down to 2.2 so a speed on the line doesn't flicker. Each loop is run as fast as the ground it covers:
		// the crawl 0.67 m (a 0.5 m stance at three quarters duty), the charge 1.78 m (0.8 m at 0.45). UTDGlimAnimInstance
		// crossfades gaits over ~0.25 s and keeps crawl and charge phase-locked on one foot-step cycle.
		const float Speed = static_cast<float>(Move.Speed);
		const bool bBound = Charge != nullptr && Speed > (Playing == Charge ? 2.2f : 2.5f);
		const ETDGlimGait Gait = bBound ? ETDGlimGait::Charge : (Speed < 0.05f && Idle != nullptr ? ETDGlimGait::Idle : ETDGlimGait::Crawl);
		UAnimSequence* Want = Gait == ETDGlimGait::Charge ? Charge.Get() : (Gait == ETDGlimGait::Idle ? Idle.Get() : Crawl.Get());
		if (GlimAnim != nullptr)
		{
			if (Want != Playing)
			{
				Playing = Want;
				UE_LOG(LogTemp, Display, TEXT("[TD glim] %s gait: %s (blend %.2f s, phase %.2f) at %.1f m/s"),
					*GetName(), *Want->GetName(), GlimAnim->BlendSeconds, GlimAnim->GetLocoPhase(), Speed);
			}
			GlimAnim->SetMotion(Gait, Speed);
		}
		else
		{
			if (Want != Playing)
			{
				Rig->PlayAnimation(Want, true);
				Playing = Want;
				UE_LOG(LogTemp, Display, TEXT("[TD glim] %s gait: %s at %.1f m/s"), *GetName(), *Want->GetName(), Speed);
			}
			if (Want == Idle)
			{
				Rig->SetPlayRate(1.f);
			}
			else
			{
				const float LoopSpeed = (Want == Charge ? 1.78f : 0.667f) / Want->GetPlayLength();
				Rig->SetPlayRate(FMath::Clamp(Speed / LoopSpeed, 0.f, 3.f));
			}
		}
	}
	if (Move.State == TD::Creature::GlimState::Hunt && GetWorld()->GetTimeSeconds() - LastHuntNote > 3.f)
	{
		LastHuntNote = GetWorld()->GetTimeSeconds();
		UE_LOG(LogTemp, Display, TEXT("[TD glim] %s still hunting: %.2f m from the light, at %s, waypoint %d of %d"), *GetName(),
			TD::Creature::Distance(ToMetres(Eyes), Move.Goal), *GetActorLocation().ToCompactString(), PathIndex, PathPoints.Num());
	}
	// the photophores pulse faster when it hunts
	const float Pulse = Move.State == TD::Creature::GlimState::Hunt ? 9.f : Move.State == TD::Creature::GlimState::Drawn ? 4.f : 1.5f;
	Glow->SetIntensity(GlowLumens * (0.7f + 0.3f * FMath::Sin(GetWorld()->GetTimeSeconds() * Pulse)));
}
