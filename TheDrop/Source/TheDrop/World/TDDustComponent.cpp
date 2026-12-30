// THE DROP - dust that something throws up. See TDDustComponent.h.
#include "World/TDDustComponent.h"

#include "Components/ExponentialHeightFogComponent.h"
#include "Components/LocalFogVolumeComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	constexpr int32 DustMaxClouds = 14;
	constexpr float DustPerMetre = 1.1f;   // how much light a metre of a wall of dust (peak 1) takes: one sees three or four metres into it
	constexpr float DustSpreads = 0.05f;   // by how much of itself a cloud grows in a second
}

UTDDustComponent::UTDDustComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void UTDDustComponent::BeginPlay()
{
	Super::BeginPlay();
	Round = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));                 // 1 m across; only its bounds count
	Skin = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Fx/M_TD_Dust.M_TD_Dust"));       // unreal/Python/td_ue_dust.py
}

bool UTDDustComponent::HasVolumeFog() const
{
	static const IConsoleVariable* Quality = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VolumetricFog"));
	if (Quality == nullptr || Quality->GetInt() == 0) { return false; }
	for (TActorIterator<AExponentialHeightFog> It(GetWorld()); It; ++It)
	{
		if (It->GetComponent() != nullptr && It->GetComponent()->bEnableVolumetricFog) { return true; }
	}
	return false;
}

void UTDDustComponent::Puff(const FVector& At, const FVector& SizeM, float Peak, float Life, const FVector& Drift)
{
	if (GetOwner() == nullptr)
	{
		return;
	}
	if (Clouds.Num() >= DustMaxClouds)
	{
		if (Clouds[0] != nullptr) { Clouds[0]->DestroyComponent(); }
		Clouds.RemoveAt(0);
		State.RemoveAt(0);
	}
	if (Round != nullptr && Skin != nullptr && HasVolumeFog())
	{
		UStaticMeshComponent* Ball = NewObject<UStaticMeshComponent>(GetOwner(), NAME_None, RF_Transient);
		Ball->SetMobility(EComponentMobility::Movable);
		Ball->SetStaticMesh(Round);
		Ball->SetMaterial(0, Skin);
		Ball->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Ball->SetGenerateOverlapEvents(false);
		Ball->SetCanEverAffectNavigation(false);
		Ball->SetCastShadow(false);
		Ball->bAffectDistanceFieldLighting = false;
		Ball->bAffectDynamicIndirectLighting = false;
		Ball->bVisibleInRayTracing = false;
		Ball->SetWorldLocation(At);
		Ball->SetWorldScale3D(SizeM * 2.0);
		Ball->RegisterComponent();
		if (UMaterialInstanceDynamic* M = Ball->CreateDynamicMaterialInstance(0))
		{
			M->SetScalarParameterValue(TEXT("Dens"), 0.f);
			M->SetVectorParameterValue(TEXT("Mid"), FLinearColor(At.X, At.Y, At.Z, FMath::FRand() * 97.f));
		}
		Clouds.Add(Ball);
	}
	else
	{
		ULocalFogVolumeComponent* F = NewObject<ULocalFogVolumeComponent>(GetOwner(), NAME_None, RF_Transient);
		F->SetMobility(EComponentMobility::Movable);
		F->SetWorldLocation(At);
		F->SetWorldScale3D(SizeM * (100.0 / ULocalFogVolumeComponent::GetBaseVolumeSize()));      // the engine's own is a ball of five metres each way
		F->RegisterComponent();
		F->SetFogAlbedo(FLinearColor(0.48f, 0.455f, 0.41f));    // limestone dust with a lot of soot and brick in it: paler than this it is a white wall in the floodlights
		F->SetFogPhaseG(0.45f);                                    // dust throws light forward: it glows in a beam
		F->SetHeightFogFalloff(300.f);
		F->SetRadialFogExtinction(0.f);
		F->SetHeightFogExtinction(0.f);
		Clouds.Add(F);
	}
	FCloud& C = State.AddDefaulted_GetRef();
	C.Size = SizeM;
	C.Rise = FMath::Clamp(0.2f * static_cast<float>(SizeM.GetMax()), 0.35f, 1.6f);      // a small one is there at once, one as large as a house rolls out
	C.Life = FMath::Max(Life, C.Rise + 0.1f);
	C.Peak = Peak;
	C.Drift = Drift;
	SetComponentTickEnabled(true);
}

void UTDDustComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	for (int32 I = Clouds.Num() - 1; I >= 0; --I)
	{
		USceneComponent* F = Clouds[I];
		FCloud& C = State[I];
		C.Age += DeltaTime;
		if (F == nullptr || C.Age >= C.Life)
		{
			if (F != nullptr) { F->DestroyComponent(); }
			Clouds.RemoveAt(I);
			State.RemoveAt(I);
			continue;
		}
		// up fast, then thinning out as it settles; spreading and drifting on as it goes
		const float Up = FMath::Clamp(C.Age / C.Rise, 0.f, 1.f);
		const float Settle = FMath::Clamp(1.f - (C.Age - C.Rise) / (C.Life - C.Rise), 0.f, 1.f);
		const float D = C.Peak * Up * Settle * Settle;
		F->SetWorldLocation(F->GetComponentLocation() + C.Drift * (DeltaTime * Settle));
		F->SetWorldScale3D(F->GetComponentScale() * (1.f + DustSpreads * DeltaTime));
		if (ULocalFogVolumeComponent* Fog = Cast<ULocalFogVolumeComponent>(F))
		{
			Fog->SetRadialFogExtinction(D);
			Fog->SetHeightFogExtinction(D * 0.5f);
		}
		else if (UStaticMeshComponent* Ball = Cast<UStaticMeshComponent>(F))
		{
			if (UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(Ball->GetMaterial(0)))
			{
				// it bursts out of where it was thrown up and is as large as it was meant to be when it is at its thickest
				const float Out = FMath::Lerp(0.45f, 1.f, FMath::InterpEaseOut(0.f, 1.f, Up, 2.f));
				const FVector At = F->GetComponentLocation(), Half = F->GetComponentScale() * (50.0 * Out);
				FLinearColor Mid;
				M->GetVectorParameterValue(TEXT("Mid"), Mid);
				M->SetVectorParameterValue(TEXT("Mid"), FLinearColor(At.X, At.Y, At.Z, Mid.A));
				M->SetVectorParameterValue(TEXT("Size"), FLinearColor(Half.X, Half.Y, Half.Z, C.Age));
				M->SetScalarParameterValue(TEXT("Grown"), Half.X / FMath::Max(100.0 * C.Size.X, 1.0));
				M->SetScalarParameterValue(TEXT("Dens"), D * DustPerMetre);
			}
		}
	}
	if (Clouds.Num() == 0)
	{
		SetComponentTickEnabled(false);
	}
}
