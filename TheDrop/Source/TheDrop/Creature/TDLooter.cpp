// THE DROP - a looter in the world. See TDLooter.h.
#include "Creature/TDLooter.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Cast/TDFearSubsystem.h"
#include "Cast/TDHumanComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/SkeletalMesh.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Creature/TDGlim.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "Gear/TDHeadLampComponent.h"
#include "Gear/TDPistolComponent.h"
#include "Interaction/TDInteractionComponent.h"
#include "Inventory/TDThrownLight.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NavigationPath.h"
#include "NavigationSystem.h"
#include "Rope/TDRopeRay.h"
#include "Sound/SoundBase.h"
#include "Talk/TDTalkComponent.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	constexpr double LooterCmPerM = 100.0;
	constexpr float LooterFlashSeconds = 0.25f;     // how long eyes keep it: the light itself is gone much sooner
	constexpr float LooterFlashLumens = 9000.f;
	constexpr float LooterFlashLightSeconds = 0.06f;
	constexpr float LooterTorchLumens = 350.f;
	// taken by a Glim: how far behind it he trails, how high his middle rides lying on his pack, how long his torch
	// lasts, how long it drags him (the Glim's own time going to ground), and how far off he's simply gone
	constexpr float LooterDragTrail = 170.f;
	constexpr float LooterLieHeight = 24.f;
	constexpr float LooterTorchDies = 5.f;
	constexpr float LooterDragSeconds = 30.f;
	constexpr float LooterGoneBeyond = 6000.f;
	// A lamp behind him is seen only by what it lights in front of him: from three tenths as far (range goes as the
	// root of the lumens, so 0.09 of them).
	constexpr double LooterSpillBehind = 0.09;
	// He sees 100 degrees to either side of where he's facing.
	constexpr float LooterViewCos = -0.17f;

	// a shot into the air: how long his arm takes to get there, and how long it stays up
	constexpr float LooterArmRises = 0.32f;
	constexpr float LooterArmStays = 1.6f;
	// On him while he stands in his rest pose, in centimetres; he faces +Y there and his right hand is on the side of -X
	// (measured by blender/cast/looter_head.py and looter_tools.py): the lamp on his forehead, the pistol in his right hand.
	const FVector LooterLampAt(0.f, 18.5f, 174.6f);
	const FVector LooterGunAt(-52.160f, 21.322f, 94.847f);
	const FVector LooterGunForward(-0.552f, 0.531f, -0.643f);
	const FVector LooterGunUp(0.146f, 0.821f, 0.553f);
	const FVector LooterMuzzle(19.f, 0.f, 6.5f);
	const TCHAR* const LooterFolder = TEXT("/Game/TheDrop/Characters/Looter/");

	TD::Creature::Vec LooterMetres(const FVector& Cm)
	{
		return TD::Creature::Vec{Cm.X / LooterCmPerM, Cm.Y / LooterCmPerM, Cm.Z / LooterCmPerM};
	}

	FVector LooterCm(const TD::Creature::Vec& M)
	{
		return FVector(M.X * LooterCmPerM, M.Y * LooterCmPerM, M.Z * LooterCmPerM);
	}
}

ATDLooter::ATDLooter()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Body"));
	Body->InitCapsuleSize(34.f, 90.f);
	Body->SetCollisionProfileName(TEXT("Pawn"));
	Body->SetCanEverAffectNavigation(false);
	RootComponent = Body;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Ball(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Plain(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	Torso = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Torso"));
	Torso->SetupAttachment(Body);
	Torso->SetCanEverAffectNavigation(false);
	Torso->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Torso->SetRelativeLocation(FVector(0.f, 0.f, -14.f));
	Torso->SetRelativeScale3D(FVector(0.46f, 0.34f, 1.5f));   // a man in a work jacket, 1.5 m to the shoulders
	Head = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Head"));
	Head->SetupAttachment(Body);
	Head->SetCanEverAffectNavigation(false);
	Head->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Head->SetRelativeLocation(FVector(0.f, 0.f, 76.f));
	Head->SetRelativeScale3D(FVector(0.23f));
	if (Cylinder.Succeeded()) { Torso->SetStaticMesh(Cylinder.Object); }
	if (Ball.Succeeded()) { Head->SetStaticMesh(Ball.Object); }
	if (Plain.Succeeded())
	{
		Torso->SetMaterial(0, Plain.Object);
		Head->SetMaterial(0, Plain.Object);
	}

	// feet on the capsule's foot; a MetaHuman faces +Y
	Human = CreateDefaultSubobject<UTDHumanComponent>(TEXT("Human"));
	Human->SetupAttachment(Body);
	Human->SetRelativeLocation(FVector(0.f, 0.f, -90.f));
	Human->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	HumanClass = TSoftClassPtr<AActor>(FSoftObjectPath(TEXT("/Game/TheDrop/Characters/MetaHumans/Built/Looter/BP_Looter.BP_Looter_C")));
	Kit = TSoftObjectPtr<USkeletalMesh>(FSoftObjectPath(FString(LooterFolder) + TEXT("Kit/SKM_Looter_Kit.SKM_Looter_Kit")));
	Headgear = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(FString(LooterFolder) + TEXT("Kit/SM_Looter_Head.SM_Looter_Head")));
	for (const TCHAR* Name : {TEXT("Work"), TEXT("Idle"), TEXT("Walk"), TEXT("Run"), TEXT("Hold"), TEXT("Shoot"), TEXT("Limp")})
	{
		const FString Asset = FString(TEXT("AS_TD_Looter_")) + Name;
		Loops.Add(Name, TSoftObjectPtr<UAnimSequence>(FSoftObjectPath(FString(LooterFolder) + TEXT("Move/") + Asset + TEXT(".") + Asset)));
	}

	static ConstructorHelpers::FObjectFinder<UStaticMesh> GunMesh(TEXT("/Game/TheDrop/Gear/Pistol/SM_TD_Pistol.SM_TD_Pistol"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SlideMesh(TEXT("/Game/TheDrop/Gear/Pistol/SM_TD_Pistol_Slide.SM_TD_Pistol_Slide"));
	Gun = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Gun"));
	Gun->SetupAttachment(Body);
	GunSlide = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GunSlide"));
	GunSlide->SetupAttachment(Gun);
	if (GunMesh.Succeeded()) { Gun->SetStaticMesh(GunMesh.Object); }
	if (SlideMesh.Succeeded()) { GunSlide->SetStaticMesh(SlideMesh.Object); }
	static ConstructorHelpers::FObjectFinderOptional<UStaticMesh> SawMesh(TEXT("/Game/TheDrop/Characters/Looter/Kit/SM_Looter_Saw.SM_Looter_Saw"));
	static ConstructorHelpers::FObjectFinderOptional<UStaticMesh> PipeMesh(TEXT("/Game/TheDrop/Characters/Looter/Kit/SM_Looter_Pipe.SM_Looter_Pipe"));
	Saw = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Saw"));
	Saw->SetupAttachment(Body);
	Saw->SetStaticMesh(SawMesh.Get());
	Pipe = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Pipe"));
	Pipe->SetupAttachment(Body);
	Pipe->SetStaticMesh(PipeMesh.Get());
	for (UStaticMeshComponent* Part : {Gun.Get(), GunSlide.Get(), Saw.Get(), Pipe.Get()})
	{
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCanEverAffectNavigation(false);
		Part->SetVisibility(false);
	}

	Torch = CreateDefaultSubobject<USpotLightComponent>(TEXT("Torch"));
	Torch->SetupAttachment(Body);
	Torch->SetMobility(EComponentMobility::Movable);
	Torch->SetRelativeLocation(FVector(16.f, 0.f, 74.f));   // on his forehead
	Torch->SetRelativeRotation(FRotator(-12.f, 0.f, 0.f));
	Torch->IntensityUnits = ELightUnits::Lumens;
	Torch->Intensity = LooterTorchLumens;
	Torch->AttenuationRadius = 1400.f;
	Torch->InnerConeAngle = 14.f;
	Torch->OuterConeAngle = 34.f;
	Torch->SetLightColor(FLinearColor(1.f, 0.96f, 0.88f));

	Flash = CreateDefaultSubobject<UPointLightComponent>(TEXT("Flash"));
	Flash->SetupAttachment(Body);
	Flash->SetMobility(EComponentMobility::Movable);
	Flash->SetRelativeLocation(FVector(20.f, 20.f, 130.f));   // the arm straight up
	Flash->IntensityUnits = ELightUnits::Lumens;
	Flash->Intensity = 0.f;
	Flash->AttenuationRadius = 1500.f;
	Flash->CastShadows = false;
	Flash->SetLightColor(FLinearColor(1.f, 0.86f, 0.62f));
}

void ATDLooter::BeginPlay()
{
	Super::BeginPlay();
	if (UMaterialInstanceDynamic* Jacket = Torso->CreateAndSetMaterialInstanceDynamic(0))
	{
		Jacket->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.16f, 0.13f, 0.09f));   // waxed canvas, filthy
	}
	if (UMaterialInstanceDynamic* Face = Head->CreateAndSetMaterialInstanceDynamic(0))
	{
		Face->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.42f, 0.29f, 0.22f));
	}
	if (Human->Dress(HumanClass.LoadSynchronous(), Kit.LoadSynchronous(), Headgear.LoadSynchronous(), TArray<FName>{TEXT("Hair"), TEXT("Mustache")}))
	{
		Torso->SetVisibility(false);
		Head->SetVisibility(false);
		for (const TPair<FName, TSoftObjectPtr<UAnimSequence>>& Loop : Loops)
		{
			if (UAnimSequence* Sequence = Loop.Value.LoadSynchronous())
			{
				Moves.Add(Loop.Key, Sequence);
			}
		}
		Human->Fix(Torch, TEXT("head"), FTransform(FRotator(-12.f, 90.f, 0.f), LooterLampAt));
		Human->Fix(Gun, TEXT("hand_r"), FTransform(FRotationMatrix::MakeFromXZ(LooterGunForward, LooterGunUp).Rotator(), LooterGunAt));
		TakeTools(true);
		Saw->SetVisibility(true);
		Pipe->SetVisibility(true);
		Flash->AttachToComponent(Gun, FAttachmentTransformRules::KeepRelativeTransform);
		Flash->SetRelativeLocation(LooterMuzzle);
		if (UStaticMeshComponent* OnHead = Human->GetHeadgear())
		{
			const int32 LampSlot = OnHead->GetMaterialIndex(TEXT("M_Looter_Lamp"));
			if (LampSlot != INDEX_NONE)
			{
				LampGlow = OnHead->CreateAndSetMaterialInstanceDynamic(LampSlot);
			}
		}
	}
	Settle();
	Brain.Reset(LooterMetres(GetActorLocation()));
	UE_LOG(LogTemp, Display, TEXT("[TD looter] %s at work at %s"), *GetName(), *GetActorLocation().ToCompactString());
}

void ATDLooter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// he goes (taken and out of sight, or the level ends): the player's talk component outlives him
	if (UTDTalkComponent* Talk = BoundTalk.Get())
	{
		Talk->OnOutcome.RemoveAll(this);
	}
	BoundTalk.Reset();
	Super::EndPlay(EndPlayReason);
}

bool ATDLooter::CanSee(const FVector& Eyes, const FVector& Target, const AActor* Source) const
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDLooterSight), false, this);
	Params.AddIgnoredActor(Source);
	Params.AddIgnoredActor(UGameplayStatics::GetPlayerPawn(this, 0));
	FHitResult Hit;
	return !GetWorld()->LineTraceSingleByChannel(Hit, Eyes, Target, ECC_Visibility, Params);
}

void ATDLooter::Sense(TArray<TD::Creature::LooterLight>& Lights, TArray<TD::Creature::LooterNoise>& Noises, TD::Creature::LooterSense& Out) const
{
	Lights.Reset();
	Noises.Reset();
	const FVector Eyes = GetActorLocation() + FVector(0.f, 0.f, 76.f);
	Out.Pos = LooterMetres(GetActorLocation());
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		const UCameraComponent* Camera = Player->FindComponentByClass<UCameraComponent>();
		const FVector At = Camera != nullptr ? Camera->GetComponentLocation() : Player->GetActorLocation();
		Out.Player = LooterMetres(Player->GetActorLocation());
		// he looks where he's facing: a person behind him isn't seen, and a lamp behind him only by its spill
		const bool bAhead = InView(At);
		const bool bClear = CanSee(Eyes, At, Player);
		Out.bPlayerInSight = bClear && bAhead;
		// their lamp, white or red: he sees either
		const UTDHeadLampComponent* Lamp = Player->FindComponentByClass<UTDHeadLampComponent>();
		if (Lamp != nullptr && !Lamp->IsSwapping() && Lamp->GetLamp().GetMode() != TD::Gear::LampMode::Off)
		{
			const TD::Gear::Lamp& L = Lamp->GetLamp();
			TD::Creature::LooterLight G;
			G.Pos = Out.Player;
			G.Lumens = (L.GetMode() == TD::Gear::LampMode::White ? L.Spec.WhiteLumens : L.Spec.RedLumens) * L.Strength()
				* (bAhead ? 1.0 : LooterSpillBehind);
			G.bPlayer = true;
			G.bInSight = bClear;
			Lights.Add(G);
		}
		// the pistol: out, he sees it; fired, everyone hears it
		if (const UTDPistolComponent* Theirs = Player->FindComponentByClass<UTDPistolComponent>())
		{
			Out.bPlayerArmed = Theirs->IsDrawn();
			FVector Where;
			if (Theirs->GetFlash(Where))
			{
				Noises.Add(TD::Creature::LooterNoise{LooterMetres(Where), 80.0, true});
			}
		}
		// their feet: a jog (3.3 m/s) carries, a walk (1.5) less, a crouch hardly at all
		const double Speed = Player->GetVelocity().Size2D() / LooterCmPerM;
		const ACharacter* Walker = Cast<ACharacter>(Player);
		const bool bCrouched = Walker != nullptr && Walker->bIsCrouched;
		if (Speed > 0.5)
		{
			Noises.Add(TD::Creature::LooterNoise{Out.Player, Speed > 2.4 ? 14.0 : bCrouched ? 2.0 : 6.0, true});
		}
	}
	// a Glim he can see: in his torch, or by its own glow. Not one behind him: that is how they get a man
	double Nearest = 20.0 * LooterCmPerM;
	for (TActorIterator<ATDGlim> It(GetWorld()); It; ++It)
	{
		const double D = FVector::Dist(It->GetActorLocation(), GetActorLocation());
		if (D < Nearest && InView(It->GetActorLocation()) && CanSee(Eyes, It->GetActorLocation(), *It))
		{
			Nearest = D;
			Out.bGlimInSight = true;
			Out.Glim = LooterMetres(It->GetActorLocation());
		}
	}
	// thrown lights: any of them, a red flare too
	TArray<ATDThrownLight*> Thrown;
	ATDThrownLight::GetLights(GetWorld(), Thrown);
	for (const ATDThrownLight* T : Thrown)
	{
		if (!T->IsLit())
		{
			continue;
		}
		TD::Creature::LooterLight G;
		G.Pos = LooterMetres(T->GetActorLocation());
		G.Lumens = (T->GetKind() == ETDLightKind::Lure ? 650.0 : T->GetKind() == ETDLightKind::RescueFlare ? 4000.0 : 1800.0)
			* (InView(T->GetActorLocation()) ? 1.0 : LooterSpillBehind);
		G.bInSight = CanSee(Eyes, T->GetActorLocation() + FVector(0.f, 0.f, 30.f), T);
		Lights.Add(G);
	}
	Out.Lights = Lights.GetData();
	Out.NumLights = Lights.Num();
	Out.Noises = Noises.GetData();
	Out.NumNoises = Noises.Num();
}

bool ATDLooter::InView(const FVector& Target) const
{
	const FVector To = (Target - GetActorLocation()).GetSafeNormal2D();
	return To.IsNearlyZero() || FVector::DotProduct(GetActorForwardVector().GetSafeNormal2D(), To) >= LooterViewCos;
}

bool ATDLooter::GetTorch(FVector& OutWhere, float& OutLumens) const
{
	if (Torch == nullptr || !Torch->IsVisible() || Torch->Intensity <= 0.f)
	{
		return false;
	}
	OutWhere = Torch->GetComponentLocation();
	OutLumens = Torch->Intensity;
	return true;
}

bool ATDLooter::GetFlash(FVector& OutWhere) const
{
	if (FlashLeft <= 0.f)
	{
		return false;
	}
	OutWhere = Flash->GetComponentLocation();
	return true;
}

void ATDLooter::TalkOutcome(FName Outcome, AActor* With)
{
	if (With == this && Outcome == TEXT("LooterTruce"))
	{
		Brain.Truce();
		UE_LOG(LogTemp, Display, TEXT("[TD looter] %s: talked round, he'll leave you be for %.0f s"), *GetName(), Brain.Spec.TruceSeconds);
	}
}

void ATDLooter::Happened(TD::Creature::LooterEvent Event)
{
	using TD::Creature::LooterEvent;
	UTDInteractionComponent* Hud = nullptr;
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		Hud = Player->FindComponentByClass<UTDInteractionComponent>();
	}
	if (Event == LooterEvent::Threat && Hud != nullptr)
	{
		// stand-in for his voice (conversations come later)
		Hud->ShowToast(NSLOCTEXT("TDLooter", "Threat", "A man's voice: \"That's far enough. Clear off.\""), 3.5f);
	}
	if (Event == LooterEvent::WarningShot || Event == LooterEvent::ScaredShot)
	{
		if (Human->IsDressed())
		{
			ArmUp = LooterArmRises + LooterArmStays;
			ShotIn = LooterArmRises;
		}
		else
		{
			Fire();
		}
		if (Hud != nullptr)
		{
			// ignored, he's frightened: the same shot into the air, never at you, and a shaking voice
			Hud->ShowToast(Event == LooterEvent::ScaredShot
				? NSLOCTEXT("TDLooter", "Scared", "He fires into the air again, voice shaking: \"I have a gun! Stay back!\"")
				: NSLOCTEXT("TDLooter", "Shot", "He fires into the air."), 3.5f);
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD looter] %s: %hs"), *GetName(), TD::Creature::LooterEventName(Event));
}

void ATDLooter::Fire()
{
	UTDFearSubsystem::ReportShot(this, Flash->GetComponentLocation());
	Flash->SetIntensity(LooterFlashLumens);
	FlashLeft = LooterFlashSeconds;
	if (USoundBase* Bang = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Pistol/S_TD_Pistol_Shot.S_TD_Pistol_Shot")))
	{
		UGameplayStatics::PlaySoundAtLocation(this, Bang, Flash->GetComponentLocation());
	}
}

void ATDLooter::TakeTools(bool bInHand)
{
	if (bInHand == bToolsInHand)
	{
		return;
	}
	bToolsInHand = bInHand;
	for (UStaticMeshComponent* Tool : {Saw.Get(), Pipe.Get()})
	{
		if (Tool->GetStaticMesh() == nullptr)
		{
			continue;
		}
		if (bInHand)
		{
			Tool->SetSimulatePhysics(false);
			Tool->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Human->Fix(Tool, Tool == Saw ? TEXT("hand_r") : TEXT("hand_l"), FTransform::Identity);   // modelled where they sit
		}
		else
		{
			Tool->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);
			Tool->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
			Tool->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);   // his own floor and sight lines go through them
			Tool->SetSimulatePhysics(true);
		}
	}
}

void ATDLooter::Act(const TD::Creature::LooterMove& Move, float DeltaSeconds)
{
	using TD::Creature::LooterState;
	if (!Human->IsDressed())
	{
		return;
	}
	const float Speed = static_cast<float>(Move.Speed * LooterCmPerM);
	const bool bRuns = Speed > 260.f, bWalks = Speed > 5.f;
	ArmUp = bWalks ? 0.f : FMath::Max(ArmUp - DeltaSeconds, 0.f);
	// frightened where he stands: he runs, walks and fires as before, but he does not go on sawing, and he forgets whoever he wanted
	// to send away
	const FName Cowering(TEXT("Scared"));
	const bool bCowers = !bWalks && ArmUp <= 0.f && Human->GetScaredLoop() != nullptr && Human->IsScared();
	const FName Want = bCowers ? Cowering : ArmUp > 0.f ? TEXT("Shoot") : bRuns ? TEXT("Run") : bWalks ? TEXT("Walk")
		: Move.State == LooterState::Confront ? TEXT("Hold") : Move.State == LooterState::Work ? TEXT("Work") : TEXT("Idle");
	const float Rate = bWalks ? FMath::Clamp(Speed / (bRuns ? RunSpeedOfLoop : WalkSpeedOfLoop), 0.4f, 1.8f) : 1.f;
	const TObjectPtr<UAnimSequence>* Found = Moves.Find(Want);
	UAnimSequence* Loop = bCowers ? Human->GetScaredLoop() : Found != nullptr ? Found->Get() : Moves.FindRef(TEXT("Idle")).Get();
	Human->SetBusy(bWalks || Want == TEXT("Work") || Doing == TEXT("Work"), ArmUp > 0.f);
	if (Want == Doing)
	{
		Human->Play(Loop, Rate);
	}
	else
	{
		// getting up from his work takes a moment, the arm goes up at once
		const FName Kneeling(TEXT("Work"));
		const float Blend = Doing.IsNone() ? 0.f : ArmUp > 0.f ? LooterArmRises * 0.8f : bCowers ? 0.35f : Doing == Cowering && !bWalks ? 1.5f : Want == Kneeling || Doing == Kneeling ? 0.8f : 0.35f;
		Human->Play(Loop, Rate, Blend, bWalks || ArmUp > 0.f ? 0.f : FMath::FRand());
		Doing = Want;
		UE_LOG(LogTemp, Display, TEXT("[TD looter] %s: %s at %.1f m/s"), *GetName(), *Want.ToString(), Move.Speed);
	}
	Gun->SetVisibility(ArmUp > 0.f || (!bWalks && Move.State == LooterState::Confront), true);
	if (Move.State == LooterState::Confront || Move.State == LooterState::Flee || bCowers)
	{
		TakeTools(false);
	}
	else if (Move.State == LooterState::Work)
	{
		TakeTools(true);
	}
	const bool bFacing = Move.State == LooterState::Confront || Move.State == LooterState::Flee;
	Human->SetRestingMood(bFacing ? MoodFacing : Move.State == LooterState::Work ? MoodAtWork : MoodLooking);
	Human->LookAround(DeltaSeconds, Move.State == LooterState::Confront);
}

void ATDLooter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (ShotIn > 0.f && !bTaken)
	{
		ShotIn -= DeltaSeconds;
		if (ShotIn <= 0.f)
		{
			Fire();
		}
	}
	if (FlashLeft > 0.f)
	{
		FlashLeft -= DeltaSeconds;
		if (LooterFlashSeconds - FlashLeft >= LooterFlashLightSeconds)
		{
			Flash->SetIntensity(0.f);
		}
	}
	if (bTaken)
	{
		Dragged(DeltaSeconds);
		return;
	}
	TArray<TD::Creature::LooterLight> Lights;
	TArray<TD::Creature::LooterNoise> Noises;
	TD::Creature::LooterSense In;
	Sense(Lights, Noises, In);
	// talking: once he's facing you and has said his piece he'll hear you out; while you talk he holds his fire
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	UTDTalkComponent* Talk = Player != nullptr ? Player->FindComponentByClass<UTDTalkComponent>() : nullptr;
	if (Talk != nullptr && !TalkFirst.IsNone())
	{
		if (BoundTalk.Get() != Talk)
		{
			if (UTDTalkComponent* Old = BoundTalk.Get())
			{
				Old->OnOutcome.RemoveAll(this);
			}
			Talk->OnOutcome.AddUObject(this, &ATDLooter::TalkOutcome);
			BoundTalk = Talk;
		}
		const bool bWithMe = Talk->IsTalking() && Talk->GetWith() == this;
		Brain.SetParley(bWithMe);
		if (bWithMe && Brain.GetState() == TD::Creature::LooterState::Flee)
		{
			Talk->Stop();   // he's run
		}
		else if (!Talk->IsTalking() && Brain.GetState() == TD::Creature::LooterState::Confront && In.bPlayerInSight
			&& FVector::Dist(Player->GetActorLocation(), GetActorLocation()) <= TalkRange)
		{
			Talk->Offer(this, TalkFirst);
		}
	}
	const TD::Creature::LooterMove Move = Brain.Tick(DeltaSeconds, In);
	if (Move.Event != TD::Creature::LooterEvent::None)
	{
		Happened(Move.Event);
	}
	if (Move.State != LastState)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD looter] %s: %hs -> %hs, %.1f m from you"), *GetName(), TD::Creature::LooterStateName(LastState),
			TD::Creature::LooterStateName(Move.State), TD::Creature::Distance(In.Pos, In.Player));
		LastState = Move.State;
	}
	Act(Move, DeltaSeconds);
	if (Move.Speed > 0.0)
	{
		MoveToward(LooterCm(Move.Goal), static_cast<float>(Move.Speed * LooterCmPerM), DeltaSeconds);
	}
	else
	{
		FVector To = LooterCm(Move.LookAt) - GetActorLocation();
		To.Z = 0.f;
		if (To.SizeSquared() > 100.f)
		{
			SetActorRotation(FMath::RInterpTo(GetActorRotation(), To.Rotation(), DeltaSeconds, 5.f));
		}
	}
}

void ATDLooter::Taken(AActor* By)
{
	if (bTaken)
	{
		return;
	}
	bTaken = true;
	TakenBy = By;
	TakenFor = 0.f;
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Flash->SetIntensity(0.f);
	FlashLeft = 0.f;
	Human->SetBusy(true, true);
	Human->Play(Moves.FindRef(TEXT("Limp")).Get(), 1.f, 0.3f);
	Gun->SetVisibility(false, true);
	TakeTools(false);
	float Metres = -1.f;
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		Metres = FVector::Dist(Player->GetActorLocation(), GetActorLocation()) / LooterCmPerM;
		UTDTalkComponent* Talk = Player->FindComponentByClass<UTDTalkComponent>();
		if (Talk != nullptr && Talk->IsTalking() && Talk->GetWith() == this)
		{
			Talk->Stop();
		}
		UTDInteractionComponent* Hud = Player->FindComponentByClass<UTDInteractionComponent>();
		if (Hud != nullptr && Metres <= 60.f)
		{
			// stand-in for his voice
			Hud->ShowToast(NSLOCTEXT("TDLooter", "Taken", "A man shouts. It stops short."), 4.f);
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD looter] %s: taken by %s, %.1f m from you%s"), *GetName(), *GetNameSafe(By), Metres,
		LampGlow != nullptr ? TEXT("") : TEXT(" (no lamp face to put out)"));
}

void ATDLooter::Dragged(float DeltaSeconds)
{
	TakenFor += DeltaSeconds;
	// his torch is knocked about: it gutters and goes out
	if (Torch->Intensity > 0.f)
	{
		const float Left = 1.f - TakenFor / LooterTorchDies;
		Torch->SetIntensity(Left <= 0.f ? 0.f : LooterTorchLumens * Left * (FMath::PerlinNoise1D(TakenFor * 9.f) > 0.1f ? 0.15f : 1.f));
		if (LampGlow != nullptr)
		{
			LampGlow->SetScalarParameterValue(TEXT("Glow"), 6.f * Torch->Intensity / LooterTorchLumens);
		}
	}
	// dragged like a load on a line: he stays where he fell until the Glim has gone the length of the trail, then
	// follows where it goes, feet first. After its time going to ground it leaves him lying
	const AActor* By = TakenBy.Get();
	FVector Here = GetActorLocation();
	FVector Feet = GetActorUpVector() * -1.f;
	if (By != nullptr)
	{
		FVector Off = Here - By->GetActorLocation();
		Off.Z = 0.f;
		const float Dist = Off.Size();
		if (Dist > 1.f)
		{
			Feet = -Off / Dist;
		}
		if (Dist > LooterDragTrail && TakenFor <= LooterDragSeconds)
		{
			const FVector At = By->GetActorLocation() + Off / Dist * LooterDragTrail;
			Here.X = At.X;
			Here.Y = At.Y;
		}
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDLooterDrag), false, this);
	Params.AddIgnoredActor(By);
	Params.AddIgnoredActor(UGameplayStatics::GetPlayerPawn(this, 0));
	FHitResult Ground;
	if (TDRopeRay::Meets(GetWorld(), Ground, Here + FVector(0.f, 0.f, 100.f), Here - FVector(0.f, 0.f, 300.f), Params))
	{
		Here.Z = FMath::FInterpTo(Here.Z, Ground.ImpactPoint.Z + LooterLieHeight, DeltaSeconds, 8.f);
	}
	// on his back, feet toward the thing that has him
	const FQuat Lying = FRotator(0.f, Feet.Rotation().Yaw, 0.f).Quaternion() * FRotator(90.f, 0.f, 0.f).Quaternion();
	SetActorLocationAndRotation(Here, FQuat::Slerp(GetActorQuat(), Lying, FMath::Clamp(DeltaSeconds * 7.f, 0.f, 1.f)));

	// gone once he's somewhere you can't see: behind something, or a long way off
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (TakenFor > 2.f && Player != nullptr)
	{
		const FVector Eyes = Player->GetPawnViewLocation();
		FHitResult Hit;
		// Sight is taken to a point just over him, not to the floor he lies on (a kerb or a bump hid that from afar while
		// he was in plain view), and he has to stay hidden for half a second.
		const bool bOutOfSight = GetWorld()->LineTraceSingleByChannel(Hit, Eyes, Here + FVector(0.f, 0.f, 45.f), ECC_Visibility, Params);
		HiddenFor = bOutOfSight ? HiddenFor + DeltaSeconds : 0.f;
		if (FVector::Dist(Eyes, Here) > LooterGoneBeyond || HiddenFor > 0.5f)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD looter] %s: gone, %.1f m from you"), *GetName(), FVector::Dist(Eyes, Here) / LooterCmPerM);
			Destroy();
		}
	}
}

void ATDLooter::MoveToward(const FVector& Goal, float SpeedCmS, float DeltaSeconds)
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
	FHitResult Hit;
	AddActorWorldOffset(Dir * FMath::Min(Dist, SpeedCmS * DeltaSeconds), true, &Hit);
	if (Hit.bStartPenetrating)
	{
		AddActorWorldOffset(Hit.Normal * (Hit.PenetrationDepth + 1.f), false);
		AddActorWorldOffset(Dir * FMath::Min(Dist, SpeedCmS * DeltaSeconds), true, &Hit);
	}
	if (Hit.bBlockingHit && !Hit.bStartPenetrating)
	{
		const FVector Slide = FVector::VectorPlaneProject(Dir, Hit.Normal).GetSafeNormal2D();
		AddActorWorldOffset(Slide * SpeedCmS * DeltaSeconds * (1.f - Hit.Time), true);
	}
	Settle();
}

void ATDLooter::Settle()
{
	// keep his feet on the ground
	const FVector From = GetActorLocation() + FVector(0.f, 0.f, 20.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDLooterFloor), false, this);
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		Params.AddIgnoredActor(Player);
	}
	FHitResult Floor;
	if (TDRopeRay::Meets(GetWorld(), Floor, From, From - FVector(0.f, 0.f, 400.f), Params))
	{
		SetActorLocation(FVector(GetActorLocation().X, GetActorLocation().Y, Floor.ImpactPoint.Z + Body->GetScaledCapsuleHalfHeight() + 2.f));
	}
}

FVector ATDLooter::NextWaypoint(const FVector& Goal)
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
	}
	while (PathIndex < PathPoints.Num() && FVector::Dist2D(GetActorLocation(), PathPoints[PathIndex]) < 40.f)
	{
		++PathIndex;
	}
	return PathIndex < PathPoints.Num() ? PathPoints[PathIndex] : Goal;
}
