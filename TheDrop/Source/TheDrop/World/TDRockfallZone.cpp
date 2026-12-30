// THE DROP - a strip of wall that stones come down. See TDRockfallZone.h.
#include "World/TDRockfallZone.h"

#include "Body/TDHeadMotionComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Cast/TDFearSubsystem.h"
#include "CollisionQueryParams.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Rope/TDRopeRay.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "World/TDDustComponent.h"

namespace
{
	using ERock = TD::Mission::RockSize;

	constexpr double RocksGravity = 981.0;          // cm/s2
	constexpr float RocksHighestAboveHim = 3200.f;  // cm: from farther up it would take too long
	constexpr float RocksGoneBelowHim = 4000.f;
	constexpr int32 RocksMostLying = 24;            // that stay where they came to rest
	constexpr float RocksJoltSeconds = 0.5f;

	const TCHAR* RocksName(ERock Kind)
	{
		switch (Kind)
		{
		case ERock::Pebbles: return TEXT("pebbles");
		case ERock::Small: return TEXT("small");
		case ERock::Medium: return TEXT("medium");
		default: return TEXT("large");
		}
	}

	FAutoConsoleCommandWithWorldAndArgs RocksCommand(TEXT("TD_Rocks"), TEXT("TD_Rocks small|medium|large|pebbles: one falls in his lane now, in the nearest strip of falling stones."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APawn* Player = World != nullptr ? UGameplayStatics::GetPlayerPawn(World, 0) : nullptr;
			ATDRockfallZone* Best = nullptr;
			for (TActorIterator<ATDRockfallZone> It(World); World != nullptr && It; ++It)
			{
				if (Best == nullptr || (It->bActive && !Best->bActive)
					|| (Player != nullptr && It->bActive == Best->bActive && It->GetDistanceTo(Player) < Best->GetDistanceTo(Player)))
				{
					Best = *It;
				}
			}
			if (Best == nullptr)
			{
				UE_LOG(LogTemp, Display, TEXT("[TD rocks] nothing falls in this level"));
				return;
			}
			if (Args.Num() > 0)
			{
				const FString What = Args[0].ToLower();
				Best->Fall(What == TEXT("large") ? ERock::Large : What == TEXT("medium") ? ERock::Medium : What == TEXT("pebbles") ? ERock::Pebbles : ERock::Small);
			}
			UE_LOG(LogTemp, Display, TEXT("[TD rocks] %s"), *Best->Describe());
		}));
}

ATDRockfallZone::ATDRockfallZone()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Dust = CreateDefaultSubobject<UTDDustComponent>(TEXT("Dust"));
}

void ATDRockfallZone::BeginPlay()
{
	Super::BeginPlay();
	Across = Across.GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	OutOfWall = OutOfWall.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	TD::Mission::RockfallSetup Setup;
	Setup.Lanes = Lanes;
	Setup.Seed = static_cast<std::uint32_t>(FMath::Rand()) + 1u;
	Logic.Begin(Setup);
	const auto Sound = [](const FString& Name) { return LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/Bus/%s.%s"), *Name, *Name), nullptr, LOAD_Quiet | LOAD_NoWarn); };
	for (int32 I = 1; I <= 4; ++I) { if (USoundBase* S = Sound(FString::Printf(TEXT("S_TD_Rock_Knock_%02d"), I))) { Knocks.Add(S); } }
	for (int32 I = 1; I <= 3; ++I) { if (USoundBase* S = Sound(FString::Printf(TEXT("S_TD_Rock_Trickle_%02d"), I))) { Trickles.Add(S); } }
	Whoosh = Sound(TEXT("S_TD_Rock_Whoosh"));
	for (const TCHAR* Name : {TEXT("CobbleA"), TEXT("CobbleB"), TEXT("CobbleC"), TEXT("BlockA"), TEXT("BlockB"), TEXT("BlockC"), TEXT("ShardA"), TEXT("ShardB")})
	{
		if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Environment/Hole/Meshes/SM_Hole_Rock_%s.SM_Hole_Rock_%s"), Name, Name), nullptr, LOAD_Quiet | LOAD_NoWarn))
		{
			Broken.Add(M);
		}
	}
	Fade = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& S = Fade->Attenuation;
	S.bAttenuate = true;
	S.bSpatialize = true;
	S.AttenuationShape = EAttenuationShape::Sphere;
	S.AttenuationShapeExtents = FVector(260.0, 0.0, 0.0);
	S.FalloffDistance = 4200.f;
	S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	UE_LOG(LogTemp, Display, TEXT("[TD rocks] %s: %d lanes of %.0f cm, z %.0f to %.0f, stones from %.0f; %d meshes, %d knocks, %d trickles%s"), *ZoneId.ToString(), Lanes, LaneWidth, TopZ, BottomZ, SourceZ,
		Broken.Num(), Knocks.Num(), Trickles.Num(), bActive ? TEXT("") : TEXT("; quiet for now"));
}

void ATDRockfallZone::SetActive(bool bInActive)
{
	if (bActive != bInActive)
	{
		bActive = bInActive;
		UE_LOG(LogTemp, Display, TEXT("[TD rocks] %s: %s"), *ZoneId.ToString(), bActive ? TEXT("stones may come") : TEXT("quiet"));
	}
}

void ATDRockfallZone::Fall(ERock Size, int32 Lane)
{
	const ATDCharacter* Who = Cast<ATDCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
	const int32 Mine = Lane >= 0 ? Lane : Who != nullptr ? LaneOf(Who->GetActorLocation()) : -1;
	Logic.Force(Size, Mine >= 0 ? Mine : Lanes / 2);
	bAimed = Lane < 0 && Mine >= 0 && Size != ERock::Pebbles;
	if (bAimed)
	{
		const FVector From = Who->GetActorLocation() - GetActorLocation();
		Aim = FVector2D(From | Across, From | OutOfWall);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD rocks] %s: a %s one in lane %d"), *ZoneId.ToString(), RocksName(Size), Mine >= 0 ? Mine : Lanes / 2);
}

int32 ATDRockfallZone::LaneOf(const FVector& At) const
{
	const FVector From = At - GetActorLocation();
	const double Out = From | OutOfWall;
	if (At.Z > TopZ || At.Z < BottomZ || Out > Depth || Out < -Depth)
	{
		return -1;
	}
	const int32 Lane = FMath::FloorToInt32((From | Across) / LaneWidth + 0.5 * Lanes);
	return Lane >= 0 && Lane < Lanes ? Lane : -1;
}

bool ATDRockfallZone::IsSheltered(const FVector& At) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDRocksShelter), false, this);
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0)) { Q.AddIgnoredActor(Player); }
	FHitResult Hit;
	const FVector From = At + OutOfWall * 25.0 + FVector(0.0, 0.0, 95.0);
	return TDRopeRay::Meets(GetWorld(), Hit, From, From + FVector(0.0, 0.0, 2500.0), Q);
}

// How far out of the strip's own plane the wall is there.
double ATDRockfallZone::WallAt(double Along, double Z) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDRocksWall), false, this);
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0)) { Q.AddIgnoredActor(Player); }
	const FVector Here(GetActorLocation().X + Across.X * Along, GetActorLocation().Y + Across.Y * Along, Z);
	FHitResult Hit;
	return TDRopeRay::Meets(GetWorld(), Hit, Here + OutOfWall * 700.0, Here - OutOfWall * 700.0, Q)
		? (Hit.ImpactPoint - GetActorLocation()) | OutOfWall : 0.0;
}

UStaticMesh* ATDRockfallZone::MeshFor(ERock Kind)
{
	const TArray<TSoftObjectPtr<UStaticMesh>>& Own = Kind == ERock::Pebbles ? Pebbles : Kind == ERock::Small ? Small : Kind == ERock::Medium ? Medium : Large;
	if (Own.Num() > 0)
	{
		if (UStaticMesh* M = Own[FMath::RandHelper(Own.Num())].LoadSynchronous())
		{
			return M;
		}
	}
	return Broken.Num() > 0 ? Broken[FMath::RandHelper(Broken.Num())].Get() : nullptr;
}

void ATDRockfallZone::Add(ERock Kind, const FVector& At, float SizeCm, const FVector& Speed)
{
	UStaticMesh* Mesh = MeshFor(Kind);
	if (Mesh == nullptr)
	{
		return;
	}
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(Mesh);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->SetCastShadow(SizeCm > 6.f);
	const float Wide = FMath::Max(1.f, 2.f * static_cast<float>(Mesh->GetBounds().BoxExtent.GetMax()));
	C->SetWorldLocationAndRotation(At, FRotator(FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f)));
	C->SetWorldScale3D(FVector(FMath::FRandRange(0.85f, 1.15f), FMath::FRandRange(0.85f, 1.15f), FMath::FRandRange(0.75f, 1.1f)) * (SizeCm / Wide));
	C->RegisterComponent();
	Bodies.Add(C);
	FStone& Stone = Stones.AddDefaulted_GetRef();
	Stone.Body = C;
	Stone.Kind = Kind;
	Stone.SizeCm = SizeCm;
	Stone.Speed = Speed;
	Stone.SpinAxis = FMath::VRand();
	Stone.Spin = FMath::FRandRange(90.f, 420.f) * (Kind == ERock::Large ? 0.4f : 1.f);
	Stone.TouchIn = Kind == ERock::Pebbles ? FMath::FRandRange(0.03f, 0.25f) : FMath::FRandRange(0.35f, 0.9f);
}

// What the plain logic says begins to fall now.
void ATDRockfallZone::Begin(const TD::Mission::RockfallDrop& Drop, const ATDCharacter* Who)
{
	const FVector Him = Who != nullptr ? Who->GetActorLocation() : FVector(GetActorLocation().X, GetActorLocation().Y, 0.5 * (TopZ + BottomZ));
	const double HisAlong = (Him - GetActorLocation()) | Across, HisOut = (Him - GetActorLocation()) | OutOfWall;
	double Along = (Drop.Lane - 0.5 * (Lanes - 1) + Drop.Off) * LaneWidth;
	const auto Place = [this](double A, double Out, double Z) { FVector P = GetActorLocation() + Across * A + OutOfWall * Out; P.Z = Z; return P; };
	if (Drop.Size == ERock::Pebbles)
	{
		// they come out of the dark a few metres over him and tick down the wall
		const double Z = FMath::Min<double>(TopZ + 250.0, Him.Z + 620.0);
		const double Out = WallAt(Along, Z) + 12.0;
		const int32 Count = FMath::RandRange(6, 14);
		for (int32 I = 0; I < Count; ++I)
		{
			Add(ERock::Pebbles, Place(Along + FMath::FRandRange(-22.0, 22.0), Out + FMath::FRandRange(0.0, 14.0), Z + FMath::FRandRange(0.0, 260.0)), FMath::FRandRange(1.4f, 3.8f),
				OutOfWall * FMath::FRandRange(5.0, 40.0) + FVector(0.0, 0.0, -FMath::FRandRange(40.0, 260.0)));
		}
		Dust->Puff(Place(Along, Out + 20.0, Z - 60.0), FVector(0.5, 0.5, 1.3), 0.10f, 4.f, FVector(0.0, 0.0, -60.0));
		if (Trickles.Num() > 0)
		{
			UGameplayStatics::PlaySoundAtLocation(this, Trickles[FMath::RandHelper(Trickles.Num())], Place(Along, Out, Z - 150.0), FRotator::ZeroRotator, 1.f, FMath::FRandRange(0.92f, 1.08f), 0.f, Fade);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD rocks] %s: pebbles in lane %d (he is in %d%s)"), *ZoneId.ToString(), Drop.Lane, HisLane, bSheltered ? TEXT(", under something") : TEXT(""));
		return;
	}
	++StonesFallen;
	const float Size = Drop.Size == ERock::Small ? FMath::FRandRange(4.5f, 9.f) : Drop.Size == ERock::Medium ? FMath::FRandRange(12.f, 20.f) : FMath::FRandRange(45.f, 80.f);
	if (Drop.Size == ERock::Large)
	{
		// the big ones never hit him straight on: they go by close enough to feel
		const double Clear = 52.0 + 0.5 * Size;
		if (FMath::Abs(Along - HisAlong) < Clear)
		{
			Along = HisAlong + (Along >= HisAlong ? Clear : -Clear);
		}
	}
	const double Z = FMath::Min<double>(SourceZ, Him.Z + RocksHighestAboveHim);
	const double Wall = WallAt(Along, Z);
	// most come down at about the distance from the wall at which he hangs, never through it
	double Out = FMath::Max(Wall + 8.0 + 0.5 * Size, FMath::Lerp(Wall + 40.0, HisOut, FMath::FRandRange(0.4, 1.1)));
	FVector Push = OutOfWall * FMath::FRandRange(-15.0, 25.0) + Across * FMath::FRandRange(-12.0, 12.0);
	const bool bThis = bAimed && Drop.Size != ERock::Large;
	if (bThis)
	{
		Along = Aim.X + FMath::FRandRange(-9.0, 9.0);
		Out = FMath::Max(Wall + 4.0 + 0.5 * Size, Aim.Y + FMath::FRandRange(-9.0, 9.0));
		Push = FVector::ZeroVector;
	}
	bAimed = false;
	Add(Drop.Size, Place(Along, Out, Z), Size, Push);
	if (bThis && Stones.Num() > 0) { Stones.Last().TouchIn = 20.f; }      // straight down, past the wall
	if (Drop.Size != ERock::Small)
	{
		Dust->Puff(Place(Along, Out, Z), FVector(1.2, 1.2, 1.2), 0.25f, 5.f, FVector(0.0, 0.0, -80.0));
	}
	Knock(Place(Along, Wall, Z), Size, 300.f);
	UE_LOG(LogTemp, Display, TEXT("[TD rocks] %s: a %s stone (%.0f cm) in lane %d from z %.0f; he is in %d at z %.0f%s"), *ZoneId.ToString(), RocksName(Drop.Size), Size, Drop.Lane, Z, HisLane, Him.Z,
		bSheltered ? TEXT(", under something") : TEXT(""));
}

void ATDRockfallZone::Knock(const FVector& At, float SizeCm, float Speed, bool bOnHelmet)
{
	if (Knocks.Num() == 0)
	{
		return;
	}
	const float Loud = FMath::Clamp(FMath::Sqrt(SizeCm / 18.f) * FMath::Clamp(Speed / 900.f, 0.25f, 1.1f), 0.04f, 1.3f);
	const float Pitch = FMath::Clamp(FMath::Pow(14.f / FMath::Max(SizeCm, 1.f), 0.28f), 0.55f, 1.9f) * FMath::FRandRange(0.93f, 1.07f);
	UGameplayStatics::PlaySoundAtLocation(this, Knocks[FMath::RandHelper(Knocks.Num())], At, FRotator::ZeroRotator, bOnHelmet ? 1.f : Loud, bOnHelmet ? Pitch * 1.25f : Pitch, 0.f, Fade);
}

void ATDRockfallZone::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ATDCharacter* Who = Cast<ATDCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
	HisLane = bActive && Who != nullptr ? LaneOf(Who->GetActorLocation()) : -1;
	ShelterIn -= DeltaSeconds;
	if (ShelterIn <= 0.f)
	{
		ShelterIn = 0.2f;
		bSheltered = HisLane >= 0 && IsSheltered(Who->GetActorLocation());
	}
	QuietFor = FMath::Max(0.f, QuietFor - DeltaSeconds);

	TD::Mission::RockfallInput In;
	In.Unrest = Unrest;
	In.Lane = HisLane;
	In.bSheltered = bSheltered;
	In.bHold = bHold || QuietFor > 0.f || (Who != nullptr && Who->Injury != nullptr && Who->Injury->IsDead());
	Logic.Tick(DeltaSeconds, In);
	TD::Mission::RockfallDrop Drop;
	while (Logic.TakeDrop(Drop))
	{
		Begin(Drop, Who);
	}

	// falling, in small steps so that nothing goes through a ledge
	const int32 Steps = FMath::Clamp(FMath::CeilToInt32(DeltaSeconds / 0.017f), 1, 4);
	int32 Lying = 0;
	for (int32 I = Stones.Num() - 1; I >= 0; --I)
	{
		FStone& Stone = Stones[I];
		bool bStays = Stone.Body.IsValid();
		for (int32 K = 0; K < Steps && bStays && !Stone.bRests; ++K)
		{
			bStays = Move(Stone, DeltaSeconds / Steps, Who);
		}
		Lying += bStays && Stone.bRests ? 1 : 0;
		if (!bStays || (Stone.bRests && Lying > RocksMostLying))
		{
			if (UStaticMeshComponent* C = Stone.Body.Get())
			{
				Bodies.RemoveSingleSwap(C);
				C->DestroyComponent();
			}
			Stones.RemoveAt(I);
		}
	}
	TickJolt(DeltaSeconds, Who);
}

bool ATDRockfallZone::Move(FStone& Stone, float Dt, ATDCharacter* Who)
{
	UStaticMeshComponent* C = Stone.Body.Get();
	const FVector From = C->GetComponentLocation();
	Stone.Age += Dt;
	if (Stone.Age > 16.f || (Who != nullptr && From.Z < Who->GetActorLocation().Z - RocksGoneBelowHim))
	{
		return false;
	}
	Stone.Speed.Z -= RocksGravity * Dt;
	const bool bPebble = Stone.Kind == ERock::Pebbles;
	// the air holds the light ones back
	const double Most = bPebble ? 1500.0 : Stone.Kind == ERock::Small ? 3000.0 : 6000.0;
	Stone.Speed.Z = FMath::Max(Stone.Speed.Z, -Most);

	// it touches the wall now and then: not worked out from the wall's shape, but the wall is asked where it is
	Stone.TouchIn -= Dt;
	if (Stone.TouchIn <= 0.f)
	{
		const double Along = (From - GetActorLocation()) | Across, Out = (From - GetActorLocation()) | OutOfWall;
		const double Wall = WallAt(Along, From.Z);
		if (Out - Wall < (bPebble ? 70.0 : 130.0) && Stone.Touches < (bPebble ? 60 : 3))
		{
			++Stone.Touches;
			const float Speed = static_cast<float>(Stone.Speed.Size());
			Stone.Speed = OutOfWall * (bPebble ? FMath::FRandRange(20.0, 80.0) : FMath::FRandRange(50.0, 160.0)) + Across * FMath::FRandRange(-40.0, 40.0) + FVector(0.0, 0.0, Stone.Speed.Z * (bPebble ? 0.45 : 0.72));
			Stone.Spin = FMath::FRandRange(180.f, 720.f) * (Stone.Kind == ERock::Large ? 0.35f : 1.f);
			const FVector At = GetActorLocation() + Across * Along + OutOfWall * Wall + FVector(0.0, 0.0, From.Z - GetActorLocation().Z);
			if (!bPebble || FMath::FRand() < 0.18f)
			{
				Knock(At, Stone.SizeCm, Speed);
			}
			if (!bPebble)
			{
				const double Big = FMath::Clamp(Stone.SizeCm / 30.0, 0.35, 1.8);
				Dust->Puff(At + OutOfWall * 25.0, FVector(Big, Big, Big), Stone.Kind == ERock::Large ? 0.6f : 0.22f, 3.5f, FVector(0.0, 0.0, -90.0) + OutOfWall * 25.0);
			}
		}
		else if (bPebble)
		{
			Stone.Speed -= OutOfWall * 60.0;       // back towards it
		}
		Stone.TouchIn = bPebble ? FMath::FRandRange(0.10f, 0.32f) : FMath::FRandRange(0.4f, 1.1f);
	}

	FVector To = From + Stone.Speed * Dt;
	PassHim(Stone, From, To, Who);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(TDRocksFly), false, this);
	if (Who != nullptr) { Q.AddIgnoredActor(Who); }
	FHitResult Hit;
	if (TDRopeRay::Meets(GetWorld(), Hit, From, To, Q))         // a stone does not bounce off the box of a prompt
	{
		const float Speed = static_cast<float>(Stone.Speed.Size());
		To = Hit.ImpactPoint + Hit.ImpactNormal * (0.35 * Stone.SizeCm + 0.5);
		const double Into = Stone.Speed | Hit.ImpactNormal;
		Stone.Speed = (Stone.Speed - Hit.ImpactNormal * (1.32 * Into)) * 0.62 + FMath::VRand() * (0.05 * Speed);
		Stone.Spin *= 0.6f;
		if (Speed > 140.f && (!bPebble || FMath::FRand() < 0.25f))
		{
			Knock(Hit.ImpactPoint, Stone.SizeCm, Speed);
			if (!bPebble && Speed > 700.f)
			{
				const double Big = FMath::Clamp(Stone.SizeCm / 24.0, 0.4, 2.4);
				Dust->Puff(Hit.ImpactPoint + Hit.ImpactNormal * (35.0 * Big), FVector(Big, Big, 0.8 * Big), Stone.Kind == ERock::Large ? 0.9f : 0.35f, 6.f, Hit.ImpactNormal * 20.0);
				UTDFearSubsystem::ReportScare(this, Hit.ImpactPoint, Stone.Kind == ERock::Large ? 0.8f : 0.45f, 700.f);
			}
		}
		if (Hit.ImpactNormal.Z > 0.55 && Stone.Speed.SizeSquared() < 90.0 * 90.0)
		{
			Stone.bRests = true;
			To = Hit.ImpactPoint + Hit.ImpactNormal * (0.25 * Stone.SizeCm);
		}
	}
	C->SetWorldLocationAndRotation(To, FQuat(Stone.SpinAxis, FMath::DegreesToRadians(Stone.Spin * Dt)) * C->GetComponentQuat());
	return true;
}

// It goes by him, or it does not go by him.
void ATDRockfallZone::PassHim(FStone& Stone, const FVector& From, const FVector& To, ATDCharacter* Who)
{
	if (Stone.bPassed || Who == nullptr)
	{
		return;
	}
	const FVector Head = Who->GetPawnViewLocation() + FVector(0.0, 0.0, 6.0);
	if (To.Z > Head.Z)
	{
		return;
	}
	Stone.bPassed = true;
	const double Near = FMath::PointDistToSegment(Head, From, To);
	const double Speed = Stone.Speed.Size();
	if (Stone.Kind != ERock::Pebbles && Near < 400.0)
	{
		UTDFearSubsystem::ReportScare(this, To, Stone.Kind == ERock::Large ? 0.95f : Stone.Kind == ERock::Medium ? 0.6f : 0.35f, 900.f);
	}
	if (Stone.Kind == ERock::Large)
	{
		if (Near < 260.0)
		{
			if (Whoosh != nullptr) { UGameplayStatics::PlaySoundAtLocation(this, Whoosh, To, FRotator::ZeroRotator, 1.f, FMath::FRandRange(0.9f, 1.05f), 0.f, Fade); }
			Jolt(Who, 0.45f);
			UE_LOG(LogTemp, Display, TEXT("[TD rocks] the big one went by him at %.0f cm, %.0f m/s"), Near, Speed / 100.0);
		}
		return;
	}
	const double Reach = (Stone.Kind == ERock::Pebbles ? 15.0 : Stone.Kind == ERock::Small ? 17.0 : 30.0) + 0.5 * Stone.SizeCm;
	if (Near > Reach)
	{
		return;
	}
	// off the helmet or the shoulder, and on down
	const FVector Aside = (To - Head).GetSafeNormal2D();
	Stone.Speed = Stone.Speed * 0.45 + (Aside.IsNearlyZero() ? OutOfWall : Aside) * FMath::FRandRange(90.0, 220.0);
	Knock(Head, Stone.SizeCm, static_cast<float>(Speed), Stone.Kind != ERock::Medium);
	if (Stone.Kind == ERock::Pebbles)
	{
		return;
	}
	++Hits;
	QuietFor = 5.f;
	JoltSide = FMath::RandBool() ? 1.f : -1.f;
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->Flicker(Stone.Kind == ERock::Medium ? 1.1f : 0.5f); }
	if (Stone.Kind == ERock::Medium)
	{
		Jolt(Who, 1.f);
		if (Who->Injury != nullptr) { Who->Injury->HitByRock(static_cast<float>(Speed / 100.0)); }
	}
	else
	{
		Jolt(Who, 0.55f);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD rocks] a %s stone hit him (%.0f cm, %.0f m/s)"), RocksName(Stone.Kind), Stone.SizeCm, Speed / 100.0);
}

void ATDRockfallZone::Jolt(ATDCharacter* /*Who*/, float Strength)
{
	JoltFor = RocksJoltSeconds;
	JoltBy = FMath::Max(Strength, JoltBy);
}

// The head goes down and to the side with a knock, and comes back.
void ATDRockfallZone::TickJolt(float DeltaSeconds, ATDCharacter* Who)
{
	if (JoltFor <= 0.f || Who == nullptr || Who->HeadMotion == nullptr)
	{
		return;
	}
	JoltFor -= DeltaSeconds;
	const float Gone = 1.f - FMath::Clamp(JoltFor / RocksJoltSeconds, 0.f, 1.f);
	const float K = JoltFor <= 0.f ? 0.f : JoltBy * FMath::Exp(-5.f * Gone) * FMath::Cos(Gone * 17.f);
	Who->HeadMotion->SetTremor(FRotator(-5.5f * K, 1.6f * JoltSide * K, 4.0f * JoltSide * K), FVector2D(1.8f * JoltSide * K, -3.0f * K));
	if (JoltFor <= 0.f)
	{
		JoltBy = 0.f;
	}
}

FString ATDRockfallZone::Describe() const
{
	return FString::Printf(TEXT("%s: %s, he is in lane %d of %d%s, %d stones in the air or lying, %d fell, %d hit him%s"), *ZoneId.ToString(), bActive ? TEXT("active") : TEXT("quiet"), HisLane, Lanes,
		bSheltered ? TEXT(", under something") : TEXT(""), Stones.Num(), StonesFallen, Hits, Logic.IsWarning() ? TEXT("; pebbles have come") : TEXT(""));
}
