#include "Gear/TDPistolComponent.h"

#include "Body/TDHandsComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Talk/TDTalkComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Body/TDNerveComponent.h"
#include "Body/TDPistolGrips.h"
#include "Camera/CameraComponent.h"
#include "Cast/TDFearSubsystem.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Creature/TDGlim.h"
#include "Engine/DirectionalLight.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDDroppedMagazine.h"
#include "Gear/TDHeadLampComponent.h"
#include "Gear/TDSpentCase.h"
#include "Interaction/TDInteractionComponent.h"
#include "Inventory/TDCraftingComponent.h"
#include "Inventory/TDInventoryComponent.h"
#include "Inventory/TDWorkbench.h"
#include "Inventory/TDWorkbenchActor.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Playtest/TDPlaytestLogComponent.h"
#include "Sound/SoundBase.h"
#include "UI/TDGameInstance.h"
#include "World/TDNightLevel.h"

#define LOCTEXT_NAMESPACE "TDPistol"

namespace
{
constexpr float PistolFlashLightSeconds = 0.06f;   // how long the flash lights the rock (Glims' eyes keep it longer)
constexpr float PistolFlameSeconds = 0.034f;       // two frames at 60: the eye sees a flash, not a torch
constexpr float PistolFlashByDay = 0.02f;
constexpr float PistolBodyRadiusCm = 38.f;
constexpr float PistolSlideTravelCm = 3.8f;          // blender/rope_gear/pistol.py
constexpr float PistolSlideBackSeconds = 0.025f;
constexpr float PistolSlideForwardSeconds = 0.065f;
constexpr float PistolStowSeconds = 0.38f;
// Where Eli holds it to shoot: both arms nearly straight, the sights just under the line of sight, a little to the right.
const FVector PistolHoldAt(44.5f, 5.f, -11.5f);
}

UTDPistolComponent::UTDPistolComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	ShotSound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Pistol/S_TD_Pistol_Shot.S_TD_Pistol_Shot")));
	DrySound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Pistol/S_TD_Pistol_Dry.S_TD_Pistol_Dry")));
	MagOutSound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Pistol/S_TD_Pistol_MagOut.S_TD_Pistol_MagOut")));
	MagStartSound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Pistol/S_TD_Pistol_MagStart.S_TD_Pistol_MagStart")));
	MagInSound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Pistol/S_TD_Pistol_MagIn.S_TD_Pistol_MagIn")));
	SlideSound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Pistol/S_TD_Pistol_Slide.S_TD_Pistol_Slide")));
	DrawSound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Pistol/S_TD_Pistol_Draw.S_TD_Pistol_Draw")));
}

void UTDPistolComponent::BeginPlay()
{
	Super::BeginPlay();
	AActor* Owner = GetOwner();
	Inventory = Owner->FindComponentByClass<UTDInventoryComponent>();
	Injury = Owner->FindComponentByClass<UTDInjuryComponent>();
	Nerves = Owner->FindComponentByClass<UTDNerveComponent>();
	Interaction = Owner->FindComponentByClass<UTDInteractionComponent>();
	PlaytestLog = Owner->FindComponentByClass<UTDPlaytestLogComponent>();
	Crafting = Owner->FindComponentByClass<UTDCraftingComponent>();
	Lamp = Owner->FindComponentByClass<UTDHeadLampComponent>();
	Dice.Initialize(static_cast<int32>(GetUniqueID()));

	USceneComponent* Head = Owner->FindComponentByClass<UCameraComponent>();
	USceneComponent* Parent = Head != nullptr ? Head : Owner->GetRootComponent();
	// Stand-in until the pistol is modelled: a slide 17 cm long and a raked grip, in worn black steel, held out low
	// to the right.
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	UMaterialInterface* Plain = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	auto Part = [Owner, Parent, Cube, Plain](const TCHAR* Name, const FVector& At, const FRotator& Turn, const FVector& Scale)
	{
		UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(Owner, Name);
		Piece->SetMobility(EComponentMobility::Movable);
		Piece->SetupAttachment(Parent);
		Piece->SetStaticMesh(Cube);
		Piece->SetMaterial(0, Plain);
		Piece->SetRelativeLocationAndRotation(At, Turn);
		Piece->SetRelativeScale3D(Scale);
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Piece->SetCastShadow(false);
		Piece->SetLightingChannels(true, true, false);   // the lamp's glow reaches it, like the hands (TDHeadLampComponent)
		Piece->SetVisibility(false);
		// Drawn the way the arms are (the camera's first-person view), or the hands and the pistol don't meet.
		Piece->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		Piece->RegisterComponent();
		if (UMaterialInstanceDynamic* Paint = Piece->CreateAndSetMaterialInstanceDynamic(0))
		{
			Paint->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.012f, 0.012f, 0.014f));
		}
		return Piece;
	};
	// The pistol (blender/rope_gear/pistol.py, unreal/Python/td_ue_pistol.py): its origin is the middle of the grip, and
	// the hands close round it (Body/TDPistolGrips). Without the asset, the two blocks stand in.
	if (UStaticMesh* Model = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/TheDrop/Gear/Pistol/SM_TD_Pistol.SM_TD_Pistol")))
	{
		Shape = NewObject<UStaticMeshComponent>(Owner, TEXT("TDPistol"));
		Shape->SetMobility(EComponentMobility::Movable);
		Shape->SetupAttachment(Parent);
		Shape->SetStaticMesh(Model);
		Shape->SetRelativeLocation(PistolHoldAt);
		Shape->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Shape->SetCastShadow(false);
		Shape->SetLightingChannels(true, true, false);   // the lamp's glow reaches it, like the hands (TDHeadLampComponent)
		Shape->SetVisibility(false, true);
		Shape->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		Shape->RegisterComponent();
		auto Over = [this, Owner](const TCHAR* Name, const TCHAR* Path) -> UStaticMeshComponent*
		{
			UStaticMesh* PartMesh = LoadObject<UStaticMesh>(nullptr, Path);
			if (PartMesh == nullptr)
			{
				return nullptr;
			}
			UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(Owner, Name);
			Piece->SetMobility(EComponentMobility::Movable);
			Piece->SetupAttachment(Shape);
			Piece->SetStaticMesh(PartMesh);
			Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Piece->SetCastShadow(false);
			Piece->SetLightingChannels(true, true, false);   // the lamp's glow reaches it, like the hands (TDHeadLampComponent)
			Piece->SetVisibility(false);
			Piece->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
			Piece->RegisterComponent();
			return Piece;
		};
		SlidePart = Over(TEXT("TDPistolSlidePart"), TEXT("/Game/TheDrop/Gear/Pistol/SM_TD_Pistol_Slide.SM_TD_Pistol_Slide"));
		MagPart = Over(TEXT("TDPistolMagPart"), TEXT("/Game/TheDrop/Gear/Pistol/SM_TD_Pistol_Mag.SM_TD_Pistol_Mag"));
		RoundPart = Over(TEXT("TDPistolRoundPart"), TEXT("/Game/TheDrop/Gear/Pistol/SM_TD_Pistol_Round.SM_TD_Pistol_Round"));
		// the sight dots ride on the slide (on the one-piece model of before, on the frame)
		UStaticMeshComponent* Sighted = SlidePart != nullptr ? SlidePart.Get() : Shape.Get();
		const int32 DotSlot = Sighted->GetMaterialIndex(TEXT("M_TD_Pistol_Dot"));
		if (DotSlot != INDEX_NONE)
		{
			Dots = Sighted->CreateAndSetMaterialInstanceDynamic(DotSlot);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD pistol] model: frame%s%s%s"), SlidePart != nullptr ? TEXT(", slide") : TEXT(""),
			MagPart != nullptr ? TEXT(", magazine") : TEXT(""), Dots != nullptr ? TEXT(", sight dots") : TEXT(""));
	}
	else
	{
		Shape = Part(TEXT("TDPistolSlide"), FVector(56.f, 12.f, -7.f), FRotator::ZeroRotator, FVector(0.17f, 0.028f, 0.034f));
		Grip = Part(TEXT("TDPistolGrip"), FVector(50.f, 12.f, -13.f), FRotator(-14.f, 0.f, 0.f), FVector(0.036f, 0.026f, 0.09f));
	}
	Flash = NewObject<UPointLightComponent>(Owner, TEXT("TDPistolFlash"));
	Flash->SetMobility(EComponentMobility::Movable);
	Flash->SetupAttachment(Shape);
	Flash->SetRelativeLocation(FVector(18.f, 0.f, 6.2f));   // just off the muzzle
	Flash->IntensityUnits = ELightUnits::Lumens;
	Flash->Intensity = 0.f;
	Flash->AttenuationRadius = 2500.f;
	Flash->SetLightColor(FLinearColor(1.f, 0.78f, 0.45f));
	Flash->CastShadows = true;
	Flash->RegisterComponent();
	UStaticMesh* Sheet = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UMaterialInterface* Fire = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Gear/Pistol/Materials/M_TD_MuzzleFlame.M_TD_MuzzleFlame"));
	for (int32 I = 0; I < 3 && Sheet != nullptr && Fire != nullptr; ++I)
	{
		UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(Owner, *FString::Printf(TEXT("TDPistolFlame%d"), I));
		Piece->SetMobility(EComponentMobility::Movable);
		Piece->SetupAttachment(Shape);
		Piece->SetStaticMesh(Sheet);
		Piece->SetMaterial(0, Fire);
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Piece->SetCastShadow(false);
		Piece->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		Piece->SetHiddenInGame(true);       // not SetVisibility: the whole gun is shown and hidden with that
		Piece->RegisterComponent();
		if (UMaterialInstanceDynamic* Look = Piece->CreateAndSetMaterialInstanceDynamic(0))
		{
			Look->SetScalarParameterValue(TEXT("Across"), I == 2 ? 1.f : 0.f);
		}
		Flame.Add(Piece);
	}
	ApplyUpgrades();
}

bool UTDPistolComponent::HasPistol() const
{
	const UTDGameInstance* GI = GetWorld() != nullptr ? GetWorld()->GetGameInstance<UTDGameInstance>() : nullptr;
	return GI != nullptr && GI->HasPistol();
}

void UTDPistolComponent::Find()
{
	if (UTDGameInstance* GI = GetWorld()->GetGameInstance<UTDGameInstance>())
	{
		GI->FindPistol();
	}
	Say(LOCTEXT("Found", "A pistol. [1] draws it"));
}

void UTDPistolComponent::ApplyUpgrades()
{
	const TD::Craft::PistolTuning Tune = TD::Craft::PistolFor(TDBench::Finished(this));
	const TD::Gear::PistolSpec Stock;
	Pistol.Spec.SwayDegrees = Stock.SwayDegrees * Tune.Sway;
	Pistol.Spec.bGlowSights = Tune.bGlowSights;
	if (Dots != nullptr)   // the workbench's glow sights: the three dots light up
	{
		Dots->SetScalarParameterValue(TEXT("Glow"), Tune.bGlowSights ? 6.f : 0.f);
	}
}

void UTDPistolComponent::Say(const FText& Text) const
{
	if (Interaction != nullptr)
	{
		Interaction->ShowToast(Text);
	}
}

void UTDPistolComponent::Play(const TSoftObjectPtr<USoundBase>& Sound, float Volume) const
{
	if (USoundBase* Loaded = Sound.LoadSynchronous())
	{
		UGameplayStatics::PlaySound2D(this, Loaded, Volume);
	}
}

FText UTDPistolComponent::Status() const
{
	return FText::Format(LOCTEXT("Status", "Pistol  ·  {0} in the magazine  ·  {1} spare"), Pistol.InMagazine(),
		Inventory != nullptr ? Inventory->Count(ETDItem::Ammo) : 0);
}

void UTDPistolComponent::ToggleDraw()
{
	if (!HasPistol() || (Crafting != nullptr && Crafting->IsOpen()) || (Injury != nullptr && Injury->IsDead()))
	{
		return;
	}
	if (Pistol.IsDrawn())
	{
		Pistol.Holster();
		StowAge = 0.f;   // it goes out of sight when it is back at the hip (MoveGun)
	}
	else
	{
		Pistol.Draw();
		StowAge = -1.f;
		bSlideLocked = Pistol.InMagazine() == 0;   // an empty gun stands open
		Say(Status());
		Shape->SetVisibility(true, true);
		if (Grip != nullptr)
		{
			Grip->SetVisibility(true);
		}
	}
	ReloadSeen = -1.0;
	Play(DrawSound, 0.7f);
	UE_LOG(LogTemp, Display, TEXT("[TD pistol] %s, %d in the magazine"), Pistol.IsDrawn() ? TEXT("drawn") : TEXT("holstered"), Pistol.InMagazine());
}

void UTDPistolComponent::Reload()
{
	if (Inventory == nullptr || !Pistol.IsDrawn())
	{
		return;
	}
	const int32 Spare = Inventory->Count(ETDItem::Ammo);
	bReloadSlideBack = Pistol.InMagazine() == 0;
	Pistol.Spec.ReloadSeconds = TD::Gear::TimesOf(bReloadSlideBack).End;
	if (Pistol.StartReload(Spare) > 0)
	{
		ReloadSeen = 0.0;
	}
	else if (Pistol.GetState() == TD::Gear::PistolState::Ready && Spare == 0 && Pistol.InMagazine() < Pistol.Spec.MagazineSize)
	{
		Say(LOCTEXT("NoRounds", "No spare rounds"));
	}
}

void UTDPistolComponent::Fire()
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (PC == nullptr || !Pistol.IsDrawn() || (Crafting != nullptr && Crafting->IsOpen()) || (Injury != nullptr && Injury->IsDead()))
	{
		return;
	}
	// the aim wanders: worse with no white light to see the sights by, winded, and just after a shot (this one's kick
	// counts against the next)
	const bool bSights = Lamp != nullptr && Lamp->IsVisibleToGlims();
	const bool bWinded = Injury != nullptr && Injury->IsWinded();
	const float Spread = static_cast<float>(Pistol.Spread(bSights, bWinded));
	const TD::Gear::FireResult Result = Pistol.Fire();
	if (Result == TD::Gear::FireResult::Empty)
	{
		Play(DrySound, 0.8f);
		Say(LOCTEXT("Empty", "Empty. [Y] reload"));
		return;
	}
	if (Result != TD::Gear::FireResult::Fired)
	{
		return;
	}
	FVector Eye;
	FRotator Look;
	PC->GetPlayerViewPoint(Eye, Look);
	UTDFearSubsystem::ReportShot(this, Eye);
	const FVector Dir = Dice.VRandCone(Look.Vector(), FMath::DegreesToRadians(Spread));
	const float Range = static_cast<float>(Pistol.Spec.RangeMetres) * 100.f;

	FHitResult Wall;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDPistolShot), false, GetOwner());
	const bool bWall = GetWorld()->LineTraceSingleByChannel(Wall, Eye, Eye + Dir * Range, ECC_Visibility, Params);
	const double Reach = bWall ? Wall.Distance : Range;
	ATDGlim* Hit = nullptr;
	double HitAt = Reach;
	const double O[3] = {Eye.X, Eye.Y, Eye.Z};
	const double D[3] = {Dir.X, Dir.Y, Dir.Z};
	for (TActorIterator<ATDGlim> It(GetWorld()); It; ++It)
	{
		FVector A, B;
		It->GetBodyAxis(A, B);
		const double Pa[3] = {A.X, A.Y, A.Z};
		const double Pb[3] = {B.X, B.Y, B.Z};
		double At = 0.0;
		if (TD::Gear::ShotHitsBody(O, D, Pa, Pb, PistolBodyRadiusCm, Reach, At) && At < HitAt)
		{
			Hit = *It;
			HitAt = At;
		}
	}
	if (Hit != nullptr)
	{
		Hit->Shot();
	}

	// the flash: it lights the rock for an instant, and every Glim in sight of it keeps it a little longer
	FlashWhere = Eye + Look.Vector() * 50.f;
	FlashAge = 0.f;
	Flash->SetIntensity(static_cast<float>(Pistol.Spec.FlashLumens) * (IsInDaylight(Eye) ? PistolFlashByDay : 1.f));
	LightFlame();
	Play(ShotSound);
	SlideAge = 0.f;
	bSlideLocked = Pistol.InMagazine() == 0;   // the last round: the slide stays back
	EjectCase();
	if (bSlideLocked)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD pistol] the last round: the slide stays back"));
	}
	PC->SetControlRotation(PC->GetControlRotation() + FRotator(1.1f, Dice.FRandRange(-0.4f, 0.4f), 0.f));   // the kick
	UE_LOG(LogTemp, Display, TEXT("[TD pistol] shot (%.1f deg of wander%s): %s, %d left"), Spread, bSights ? TEXT("") : TEXT(", sights dark"),
		Hit != nullptr ? *FString::Printf(TEXT("hit %s at %.1f m"), *Hit->GetName(), HitAt / 100.0)
		: bWall ? *FString::Printf(TEXT("rock at %.1f m"), Reach / 100.0) : TEXT("nothing"), Pistol.InMagazine());
	if (PlaytestLog != nullptr)
	{
		PlaytestLog->Mark(TEXT("shot"), Hit != nullptr ? TEXT("hit") : TEXT("miss"));
	}
}

bool UTDPistolComponent::GetFlash(FVector& OutWhere) const
{
	OutWhere = FlashWhere;
	return FlashAge < static_cast<float>(Pistol.Spec.FlashSeconds);
}

bool UTDPistolComponent::IsInDaylight(const FVector& Eye) const
{
	if (UGameplayStatics::GetActorOfClass(this, ATDNightLevel::StaticClass()) != nullptr)
	{
		return false;
	}
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
	{
		const ULightComponent* Sun = It->GetLightComponent();
		if (Sun == nullptr || !Sun->IsVisible() || Sun->Intensity < 2.f)
		{
			continue;
		}
		// open sky above, or the sun itself: not down a hole, not indoors
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(TDPistolDaylight), false, GetOwner());
		return !GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye + FVector(0.0, 0.0, 30000.0), ECC_Visibility, Params)
			|| !GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye - Sun->GetForwardVector() * 30000.0, ECC_Visibility, Params);
	}
	return false;
}

void UTDPistolComponent::LightFlame()
{
	if (Flame.Num() < 3)
	{
		return;
	}
	// no two flashes look alike; the engine's plane is 1 m square and lies flat
	const float Long = Dice.FRandRange(13.f, 21.f), Wide = Dice.FRandRange(7.f, 11.f), Round = Dice.FRandRange(0.f, 180.f), Seed = Dice.FRandRange(0.f, 50.f);
	const FVector Muzzle(15.0f, 0.f, 6.15f);
	for (int32 I = 0; I < 3; ++I)
	{
		UStaticMeshComponent* Piece = Flame[I];
		if (I < 2)   // along the barrel, crossed
		{
			Piece->SetRelativeLocationAndRotation(Muzzle + FVector(0.5f * Long, 0.f, 0.f), FRotator(0.f, 0.f, Round + 90.f * I));
			Piece->SetRelativeScale3D(FVector(0.01f * Long, 0.01f * Wide, 1.f));
		}
		else         // across it, towards the eyes
		{
			Piece->SetRelativeLocationAndRotation(Muzzle + FVector(1.5f, 0.f, 0.f), FRotator(90.f, 0.f, Round));
			Piece->SetRelativeScale3D(FVector(0.0125f * Wide, 0.0125f * Wide, 1.f));
		}
		if (UMaterialInstanceDynamic* Look = Cast<UMaterialInstanceDynamic>(Piece->GetMaterial(0)))
		{
			Look->SetScalarParameterValue(TEXT("Seed"), Seed + 7.f * I);
		}
		Piece->SetHiddenInGame(false);
	}
}

void UTDPistolComponent::PutOutFlame()
{
	for (UStaticMeshComponent* Piece : Flame)
	{
		if (Piece != nullptr && !Piece->bHiddenInGame)
		{
			Piece->SetHiddenInGame(true);
		}
	}
}

void UTDPistolComponent::EjectCase()
{
	if (Shape == nullptr || GetWorld() == nullptr)
	{
		return;
	}
	// out of the port on the right of the slide (blender/rope_gear/pistol.py: 4.8 to 8.6 cm forward, on top), thrown right,
	// up and a little back, as the slide comes back; the shooter's own speed carried with it
	const FTransform Gun = Shape->GetComponentTransform();
	const FVector Port = Gun.TransformPosition(FVector(6.7f, 1.0f, 7.6f));
	const FVector Throw = Gun.TransformVectorNoScale(FVector(-0.25f, 1.0f, 0.75f).GetSafeNormal());
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.Owner = GetOwner();
	if (ATDSpentCase* Case = GetWorld()->SpawnActor<ATDSpentCase>(ATDSpentCase::StaticClass(), Port, FRotator::ZeroRotator, Params))
	{
		Case->Eject(Port, Throw * FMath::FRandRange(260.f, 340.f) + GetOwner()->GetVelocity());
	}
}

void UTDPistolComponent::SetInspect(bool bOn)
{
	bInspect = bOn;
}

void UTDPistolComponent::SetReloadLook(float Seconds, bool bSlideBack)
{
	LookSeconds = Seconds;
	bLookSlideBack = bSlideBack;
	bSlideLocked = Seconds >= 0.f ? bSlideBack && Seconds < TD::Gear::TimesOf(true).SlideGo : Pistol.InMagazine() == 0;
}

void UTDPistolComponent::Hide()
{
	StowAge = -1.f;
	ReloadSeen = -1.0;
	Shape->SetVisibility(false, true);
	if (Grip != nullptr)
	{
		Grip->SetVisibility(false);
	}
}

void UTDPistolComponent::MoveGun(float DeltaTime)
{
	const TD::Gear::PistolState State = Pistol.GetState();
	const bool bReloading = State == TD::Gear::PistolState::Reloading;
	const double Seconds = Pistol.ReloadProgress() * Pistol.Spec.ReloadSeconds;
	if (StowAge >= 0.f)
	{
		StowAge += DeltaTime;
		if (StowAge >= PistolStowSeconds)
		{
			Hide();
		}
	}
	Picture = LookSeconds >= 0.f ? TD::Gear::ReloadAt(LookSeconds, bLookSlideBack)
		: bReloading ? TD::Gear::ReloadAt(Seconds, bReloadSlideBack)
		: StowAge >= 0.f ? TD::Gear::DrawAt(1.0 - StowAge / PistolStowSeconds)
		: TD::Gear::DrawAt(Pistol.DrawProgress());
	ReloadCues(bReloading ? Seconds : -1.0);

	// the view and the steps
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const FRotator Look = Pawn != nullptr ? Pawn->GetControlRotation() : FRotator::ZeroRotator;
	const FRotator Turned = (Look - LastLook).GetNormalized();
	LastLook = Look;
	Trail.X = FMath::Clamp(Trail.X - 0.28 * Turned.Yaw, -3.5, 3.5);
	Trail.Y = FMath::Clamp(Trail.Y - 0.28 * Turned.Pitch, -3.0, 3.0);
	Trail *= FMath::Exp(-9.f * DeltaTime);
	const FVector Speed = GetOwner()->GetVelocity();
	const float Pace = FMath::Abs(Speed.Z) < 30.f ? FMath::Min(static_cast<float>(Speed.Size2D()) / 300.f, 1.3f) : 0.f;
	Stride = FMath::Fmod(Stride + Pace * 300.f * DeltaTime / 75.f * PI, 2.f * PI);   // a step every 75 cm
	const float Afraid = Nerves != nullptr ? Nerves->GetLevel() : 0.f;
	const float Breath = Injury != nullptr && Injury->IsWinded() ? 2.4f : 1.f + 0.9f * Afraid;
	const float Haste = 1.f + 0.6f * Afraid;                                          // he breathes faster too
	BreathClock = FMath::Fmod(BreathClock + DeltaTime * Haste, 10000.f);
	const float Jolt = Nerves != nullptr ? Nerves->GetJolt() : 0.f;
	const FVector Shake = Nerves != nullptr ? 0.75f * Nerves->GetShake(0) + Jolt * FVector(-2.2f, 0.3f, 1.4f) : FVector::ZeroVector;
	const FRotator ShakeTurn = Nerves != nullptr ? Nerves->GetShakeTurn(0) * 0.75f + FRotator(3.6f, -1.5f, 2.f) * Jolt : FRotator::ZeroRotator;
	const TD::Gear::GunOffset Kick = TD::Gear::KickAt(SlideAge);
	const TD::Gear::GunOffset& Move = Picture.Gun;

	const FVector At = PistolHoldAt + FVector(Move.X + Kick.X, Move.Y + Kick.Y, Move.Z + Kick.Z)
		+ FVector(0.f, 0.10f * FMath::Sin(BreathClock * 0.83f), 0.16f * FMath::Sin(BreathClock * 1.45f)) * Breath + Shake
		+ FVector(0.f, 0.45f * FMath::Sin(Stride), -0.38f * FMath::Abs(FMath::Sin(Stride))) * Pace
		+ FVector(0.f, 0.16f * static_cast<float>(Trail.X), 0.16f * static_cast<float>(Trail.Y));
	const FRotator Turn(Move.Pitch + Kick.Pitch + 0.22f * Breath * FMath::Sin(BreathClock * 1.1f + 0.7f) + Trail.Y + ShakeTurn.Pitch,
		Move.Yaw + Kick.Yaw + 0.22f * Breath * FMath::Sin(BreathClock * 0.71f) + Trail.X + ShakeTurn.Yaw,
		Move.Roll + 0.5f * Pace * FMath::Sin(Stride) - 0.35f * Trail.X + ShakeTurn.Roll);
	// TD_PistolLook: side on, on its own
	GunAt = bInspect ? FTransform(FRotator(0.f, -90.f, 0.f), FVector(45.f, -4.f, -3.f)) : FTransform(Turn, At);
	if (SlidePart != nullptr)   // the modelled pistol only: the stand-in blocks stay where they are
	{
		Shape->SetRelativeTransform(GunAt);
	}
}

void UTDPistolComponent::ReloadCues(double Seconds)
{
	if (Seconds < 0.0 || ReloadSeen < 0.0)
	{
		return;
	}
	const TD::Gear::ReloadTimes K = TD::Gear::TimesOf(bReloadSlideBack);
	const double Before = ReloadSeen;
	ReloadSeen = FMath::Max(ReloadSeen, Seconds);
	auto Now = [Before, Seconds](double At) { return Before < At && Seconds >= At; };
	if (Now(K.Catch))
	{
		Play(MagOutSound, 0.8f);
	}
	if (Now(K.Clear) && bReloadSlideBack)
	{
		DropMagazine();
	}
	if (Now(K.Meet))
	{
		Play(MagStartSound, 0.7f);
	}
	if (Now(K.Home - 0.03))
	{
		Play(MagInSound, 0.9f);
	}
	if (bReloadSlideBack && Now(K.SlideGo))
	{
		bSlideLocked = false;   // the thumb has let it go: it runs forward
		Play(SlideSound, 0.9f);
		UE_LOG(LogTemp, Display, TEXT("[TD pistol] the slide runs forward"));
	}
}

void UTDPistolComponent::DropMagazine()
{
	if (MagPart == nullptr || GetWorld() == nullptr)
	{
		return;
	}
	// out of the well at the speed it has fallen to by then; the shooter's own speed carried with it
	const TD::Gear::ReloadTimes K = TD::Gear::TimesOf(true);
	const FTransform Where = MagPart->GetComponentTransform();
	const FVector Out = Where.TransformVectorNoScale(FVector(-TD::Gear::GripRakeTan, 0.0, -1.0).GetSafeNormal());
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.Owner = GetOwner();
	if (ATDDroppedMagazine* Empty = GetWorld()->SpawnActor<ATDDroppedMagazine>(ATDDroppedMagazine::StaticClass(), Where.GetLocation(), Where.Rotator(), Params))
	{
		Empty->Drop(Where, Out * (2.0 * TD::Gear::WellCm / (K.Clear - K.Catch)) + GetOwner()->GetVelocity());
	}
}

void UTDPistolComponent::MoveParts(float DeltaTime)
{
	SlideAge += DeltaTime;
	if (SlidePart != nullptr)
	{
		// back in a fortieth of a second, forward on its spring in about a sixteenth (3.8 cm of travel)
		const float Kick = SlideAge < PistolSlideBackSeconds ? SlideAge / PistolSlideBackSeconds
			: bSlideLocked ? 1.f : FMath::Max(0.f, 1.f - (SlideAge - PistolSlideBackSeconds) / PistolSlideForwardSeconds);
		SlideBack = Kick >= SlideBack ? Kick : FMath::Max(Kick, SlideBack - DeltaTime / PistolSlideForwardSeconds);
		SlidePart->SetRelativeLocation(FVector(-PistolSlideTravelCm * SlideBack, 0.f, 0.f));
	}
	if (MagPart != nullptr)
	{
		const bool bSeen = Picture.Magazine == TD::Gear::MagazineIs::InGun || Picture.Magazine == TD::Gear::MagazineIs::InHand;
		MagPart->SetRelativeTransform(TDPistolGrips::Magazine(Picture, GunAt).GetRelativeTransform(GunAt));
		const bool bOut = Pistol.IsDrawn() || StowAge >= 0.f;
		MagPart->SetVisibility(bOut && bSeen);
		if (RoundPart != nullptr)
		{
			RoundPart->SetRelativeTransform(MagPart->GetRelativeTransform());
			RoundPart->SetVisibility(bOut && bSeen && (Picture.bFresh || Pistol.InMagazine() > 0));
		}
	}
}

void UTDPistolComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	FlashAge += DeltaTime;
	if (Flash != nullptr && Flash->Intensity > 0.f && FlashAge >= PistolFlashLightSeconds)
	{
		Flash->SetIntensity(0.f);
	}
	if (FlashAge >= PistolFlameSeconds)
	{
		PutOutFlame();
	}
	// In the pack, at a bench or swapping a lamp cell, both hands are needed: the pistol goes away, and 1 (which
	// also picks the first upgrade at a bench) doesn't draw it.
	bool bHandsBusy = false;
	// talking: 1-3 pick what Eli says, so they don't draw
	const UTDTalkComponent* Talk = GetOwner()->FindComponentByClass<UTDTalkComponent>();
	const bool bTalking = Talk != nullptr && Talk->IsTalking();
	if (UTDHandsComponent* Hands = GetOwner()->FindComponentByClass<UTDHandsComponent>())
	{
		bHandsBusy = Hands->bWorking || Hands->bAtBench || Hands->bHauling || Hands->Crate >= 0.f;
		if (bHandsBusy && (Pistol.IsDrawn() || StowAge >= 0.f))
		{
			Pistol.Holster();
			Hide();
			UE_LOG(LogTemp, Display, TEXT("[TD pistol] put away: both hands are busy"));
		}
	}
	const int Loaded = Pistol.Tick(DeltaTime);
	MoveGun(DeltaTime);
	MoveParts(DeltaTime);
	if (UTDHandsComponent* Hands = GetOwner()->FindComponentByClass<UTDHandsComponent>())
	{
		Hands->bPistol = (Pistol.IsDrawn() || StowAge >= 0.f) && !bInspect;
		Hands->PistolPicture = Picture;
		Hands->PistolAt = GunAt;
	}
	if (Loaded > 0 && Inventory != nullptr)
	{
		Inventory->Consume(ETDItem::Ammo, Loaded);
		Say(Status());
		UE_LOG(LogTemp, Display, TEXT("[TD pistol] reloaded: %d in the magazine, %d spare"), Pistol.InMagazine(), Inventory->Count(ETDItem::Ammo));
	}
	if (Pistol.IsDrawn() && Injury != nullptr && Injury->IsDead())
	{
		Pistol.Holster();
		Hide();
	}
	const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	const APawn* Pawn = Cast<APawn>(GetOwner());
	if (PC == nullptr || Pawn == nullptr || !Pawn->IsLocallyControlled() || bHandsBusy || bTalking || (Crafting != nullptr && Crafting->IsOpen()))
	{
		return;
	}
	// pad: LT draws and puts it away, RT fires, RB reloads; on the rope those are the brake, the climb and the
	// rebelay (Rope/TDRopeTestHarness), so there the pistol is keyboard and mouse only for now
	const UTDRopeComponent* OnRope = GetOwner()->FindComponentByClass<UTDRopeComponent>();
	const bool bPad = OnRope == nullptr || !OnRope->IsClippedIn();
	if (PC->WasInputKeyJustPressed(EKeys::One) || (bPad && PC->WasInputKeyJustPressed(EKeys::Gamepad_LeftTrigger)))
	{
		ToggleDraw();
	}
	else if (PC->WasInputKeyJustPressed(EKeys::LeftMouseButton) || (bPad && PC->WasInputKeyJustPressed(EKeys::Gamepad_RightTrigger)))
	{
		Fire();
	}
	else if (PC->WasInputKeyJustPressed(EKeys::Y) || (bPad && PC->WasInputKeyJustPressed(EKeys::Gamepad_RightShoulder)))
	{
		Reload();
	}
}

#undef LOCTEXT_NAMESPACE
