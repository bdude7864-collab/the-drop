// THE DROP - thrown lights. See TDThrownLight.h.
#include "Inventory/TDThrownLight.h"

#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	constexpr float SpentLingerSeconds = 120.f;   // a burnt-out can lies where it fell for a while
	constexpr float LureFlashPeriod = 0.7f;
	constexpr float LureFlashOn = 0.12f;
	constexpr float LitEndGlow = 40.f;            // how bright the lens, bulb or flame end is at full burn
}

ATDThrownLight::ATDThrownLight()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	RootComponent = Body;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> RedFlareMesh(TEXT("/Game/TheDrop/Props/Lights/SM_TD_Light_RedFlare.SM_TD_Light_RedFlare"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> LureMesh(TEXT("/Game/TheDrop/Props/Lights/SM_TD_Light_Lure.SM_TD_Light_Lure"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> RescueMesh(TEXT("/Game/TheDrop/Props/Lights/SM_TD_Light_RescueFlare.SM_TD_Light_RescueFlare"));
	Tin = Cylinder.Succeeded() ? Cylinder.Object : nullptr;
	RedFlareModel = RedFlareMesh.Succeeded() ? RedFlareMesh.Object : nullptr;
	LureModel = LureMesh.Succeeded() ? LureMesh.Object : nullptr;
	RescueFlareModel = RescueMesh.Succeeded() ? RescueMesh.Object : nullptr;
	Body->SetMobility(EComponentMobility::Movable);
	Body->SetCollisionProfileName(TEXT("PhysicsActor"));
	Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);   // a small can: it neither knocks you nor trips you
	Body->BodyInstance.bUseCCD = true;
	Body->SetCanEverAffectNavigation(false);

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Body);
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetUsingAbsoluteScale(true);
	Light->IntensityUnits = ELightUnits::Lumens;
	Light->Intensity = 0.f;
	Light->AttenuationRadius = 1600.f;
	Light->SourceRadius = 3.f;
	Light->CastShadows = true;
	Setup(ETDLightKind::RedFlare);
}

const TCHAR* ATDThrownLight::KindName() const
{
	return Kind == ETDLightKind::RedFlare ? TEXT("red flare") : Kind == ETDLightKind::RescueFlare ? TEXT("rescue flare") : TEXT("lure");
}

void ATDThrownLight::Setup(ETDLightKind InKind)
{
	Kind = InKind;
	UStaticMesh* Model = Kind == ETDLightKind::RedFlare ? RedFlareModel.Get() : Kind == ETDLightKind::RescueFlare ? RescueFlareModel.Get() : LureModel.Get();
	bModelled = Model != nullptr;
	Body->SetStaticMesh(bModelled ? Model : Tin.Get());
	Body->SetRelativeScale3D(bModelled ? FVector::OneVector : FVector(0.045f, 0.045f, 0.12f));   // the stand-in: a tin 4.5 cm across, 12 cm long
	// its light sits inside it: the model's rims and lens would throw wedges of shadow from it that a real one doesn't
	Body->SetCastShadow(!bModelled);
	if (Kind == ETDLightKind::RedFlare)
	{
		BurnSeconds = 90.f;
		PeakLumens = 1800.f;
		Light->SetLightColor(FLinearColor(1.f, 0.09f, 0.035f));
	}
	else if (Kind == ETDLightKind::RescueFlare)
	{
		// a pyrotechnic flame: fierce, pink-red with a white-hot heart, a minute of it
		BurnSeconds = 60.f;
		PeakLumens = 4000.f;
		Light->SetLightColor(FLinearColor(1.f, 0.24f, 0.17f));
	}
	else
	{
		BurnSeconds = 40.f;
		PeakLumens = 650.f;
		Light->SetLightColor(FLinearColor(1.f, 0.86f, 0.66f));   // a warm torch bulb: white to a Glim
	}
}

void ATDThrownLight::BeginPlay()
{
	Super::BeginPlay();
	Body->SetMassOverrideInKg(NAME_None, Kind != ETDLightKind::Lure ? 0.35f : 0.25f, true);
	if (bModelled)
	{
		for (const TCHAR* Slot : {TEXT("M_TD_Light_RedLens"), TEXT("M_TD_Light_Bulb"), TEXT("M_TD_Light_Flame")})
		{
			const int32 Index = Body->GetMaterialIndex(Slot);
			if (Index != INDEX_NONE)
			{
				LitEnd = Body->CreateAndSetMaterialInstanceDynamic(Index);
				break;
			}
		}
	}
	else if (UMaterialInstanceDynamic* Paint = Body->CreateAndSetMaterialInstanceDynamic(0))
	{
		Paint->SetVectorParameterValue(TEXT("Color"), Kind == ETDLightKind::RedFlare ? FLinearColor(0.18f, 0.03f, 0.02f)
			: Kind == ETDLightKind::RescueFlare ? FLinearColor(0.45f, 0.06f, 0.03f) : FLinearColor(0.03f, 0.03f, 0.035f));
	}
	// A flare is struck and then hisses the whole time it burns; the lure's relay clicks with every flash.
	FSoundAttenuationSettings Falloff;
	Falloff.bAttenuate = true;
	Falloff.bSpatialize = true;
	Falloff.AttenuationShapeExtents = FVector(150.f, 0.f, 0.f);
	Falloff.FalloffDistance = 2200.f;
	auto Attach = [this, &Falloff](const TCHAR* Path, float Volume) -> UAudioComponent*
	{
		USoundBase* Sound = Cast<USoundBase>(FSoftObjectPath(Path).TryLoad());
		UAudioComponent* Audio = Sound != nullptr ? UGameplayStatics::SpawnSoundAttached(Sound, Body, NAME_None, FVector::ZeroVector,
			EAttachLocation::KeepRelativeOffset, true, Volume, 1.f, 0.f, nullptr, nullptr, false) : nullptr;
		if (Audio != nullptr)
		{
			Audio->AdjustAttenuation(Falloff);
		}
		return Audio;
	};
	if (Kind != ETDLightKind::Lure)
	{
		const bool bRescue = Kind == ETDLightKind::RescueFlare;
		Attach(TEXT("/Game/TheDrop/Audio/Craft/S_TD_Flare_Strike.S_TD_Flare_Strike"), bRescue ? 1.f : 0.8f);
		Hiss = Attach(TEXT("/Game/TheDrop/Audio/Craft/S_TD_Flare_Loop.S_TD_Flare_Loop"), bRescue ? 0.8f : 0.55f);
	}
	else
	{
		Hiss = Attach(TEXT("/Game/TheDrop/Audio/Craft/S_TD_Lure_Click.S_TD_Lure_Click"), 0.5f);
		if (Hiss != nullptr)
		{
			Hiss->Stop();
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD light] %s lit at %s, burns %.0f s%s"), KindName(), *GetActorLocation().ToString(), BurnSeconds,
		!bModelled ? TEXT(" (the plain tin: no model)") : LitEnd != nullptr ? TEXT("") : TEXT(" (no lit end found on the model)"));
}

void ATDThrownLight::Launch(const FVector& Velocity)
{
	Body->SetSimulatePhysics(true);
	Body->SetPhysicsLinearVelocity(Velocity);
	Body->SetPhysicsAngularVelocityInDegrees(FVector(FMath::FRandRange(-540.f, 540.f), FMath::FRandRange(-540.f, 540.f), 0.f));
}

void ATDThrownLight::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	float Lumens = 0.f;
	if (Age < BurnSeconds)
	{
		if (Kind != ETDLightKind::Lure)
		{
			// catches over half a second, burns with a ragged flicker, sputters for its last 8 s
			const float Catch = FMath::Clamp(Age / 0.6f, 0.15f, 1.f);
			const float Dying = FMath::Clamp((BurnSeconds - Age) / 8.f, 0.12f, 1.f);
			const float Flicker = 0.80f + 0.20f * FMath::PerlinNoise1D(Age * 9.f) + 0.06f * FMath::PerlinNoise1D(Age * 31.f);
			Lumens = PeakLumens * Catch * Dying * Flicker;
		}
		else
		{
			const float InCycle = FMath::Fmod(Age, LureFlashPeriod);
			Lumens = InCycle < LureFlashOn ? PeakLumens : 0.f;
			if (Age >= NextClick)
			{
				NextClick = Age - InCycle + LureFlashPeriod;
				if (Hiss != nullptr)
				{
					Hiss->Play();
				}
			}
		}
	}
	else if (!bLogged)
	{
		bLogged = true;
		if (Hiss != nullptr)
		{
			Hiss->FadeOut(1.5f, 0.f);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD light] %s burnt out at %s"), KindName(), *GetActorLocation().ToString());
	}
	Light->SetIntensity(Lumens);
	if (LitEnd != nullptr)
	{
		LitEnd->SetScalarParameterValue(TEXT("Glow"), PeakLumens > 0.f ? LitEndGlow * Lumens / PeakLumens : 0.f);
	}
	if (Age > BurnSeconds + SpentLingerSeconds)
	{
		Destroy();
	}
}

void ATDThrownLight::GetLights(const UWorld* World, TArray<ATDThrownLight*>& Out)
{
	Out.Reset();
	if (World == nullptr)
	{
		return;
	}
	for (TActorIterator<ATDThrownLight> It(World); It; ++It)
	{
		if (It->IsLit())
		{
			Out.Add(*It);
		}
	}
}
