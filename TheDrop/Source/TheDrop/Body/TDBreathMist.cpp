// THE DROP - see TDBreathMist.h.
#include "Body/TDBreathMist.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
TAutoConsoleVariable<float> CVarMist(TEXT("TD_Mist"), 1.f, TEXT("How strongly breath shows in the cold air: 0 not at all, 1 as it should be."));

constexpr float CalmBreath = 4.2f;        // s for one breath in and out
constexpr float ScaredBreath = 1.3f;
constexpr float SeenFrom = 1300.f;        // cm: farther off nobody sees it
constexpr float LitFully = 38.f;          // cm from the lamp: up to here a wisp has all of its light
constexpr float FirstSize = 5.f;          // cm across at the lips
constexpr float LastSize = 34.f;
constexpr float OutUntil[3] = {0.05f, 0.14f, 0.24f};      // of the breath: when each of the three wisps leaves
}

UTDBreathMist::UTDBreathMist()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void UTDBreathMist::Start(FMouth InMouth, bool bInOwn)
{
	Mouth = MoveTemp(InMouth);
	bOwn = bInOwn;
	Phase = FMath::FRand();
	Given = 3;                             // the breath he is in is not seen: it began before
	AActor* Who = GetOwner();
	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UMaterialInterface* Look = LoadObject<UMaterialInterface>(nullptr, bOwn ? TEXT("/Game/TheDrop/Fx/M_TD_Breath_Own.M_TD_Breath_Own")
		: TEXT("/Game/TheDrop/Fx/M_TD_Breath.M_TD_Breath"), nullptr, LOAD_NoWarn);
	if (Who == nullptr || Plane == nullptr || Look == nullptr || Cards.Num() > 0)
	{
		return;
	}
	for (int32 I = 0; I < Most; ++I)
	{
		UStaticMeshComponent* Card = NewObject<UStaticMeshComponent>(Who, NAME_None, RF_Transient);
		Card->SetStaticMesh(Plane);
		Card->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Card->SetCastShadow(false);
		Card->SetCanEverAffectNavigation(false);
		Card->bReceivesDecals = false;
		Card->SetUsingAbsoluteLocation(true);
		Card->SetUsingAbsoluteRotation(true);
		Card->SetUsingAbsoluteScale(true);
		Card->SetVisibility(false);
		Card->RegisterComponent();
		UMaterialInstanceDynamic* Paint = UMaterialInstanceDynamic::Create(Look, this);
		Paint->SetScalarParameterValue(TEXT("Cell"), static_cast<float>(I % 4));
		Card->SetMaterial(0, Paint);
		Cards.Add(Card);
		Paints.Add(Paint);
	}
	SetComponentTickEnabled(true);
}

void UTDBreathMist::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	for (UStaticMeshComponent* Card : Cards)
	{
		if (Card != nullptr)
		{
			Card->DestroyComponent();
		}
	}
	Cards.Reset();
	Paints.Reset();
	Super::EndPlay(EndPlayReason);
}

void UTDBreathMist::Puff(const FVector& At, const FVector& Forward, float Fear, int32 Which)
{
	int32 Free = 0;
	for (int32 I = 0; I < Most; ++I)
	{
		if (Wisps[I].Life <= 0.f)
		{
			Free = I;
			break;
		}
		Free = Wisps[I].Age / Wisps[I].Life > Wisps[Free].Age / FMath::Max(Wisps[Free].Life, 0.01f) ? I : Free;      // else the oldest one
	}
	FWisp& W = Wisps[Free];
	W.At = At;
	W.Speed = Forward * (62.f - 12.f * Which + 60.f * Fear) * FMath::FRandRange(0.85f, 1.15f) + FMath::VRand() * 5.f + Carry;
	W.Age = 0.f;
	W.Life = FMath::FRandRange(1.15f, 1.7f) * (1.f - 0.25f * Fear);
	W.Size = FMath::FRandRange(0.85f, 1.2f);
	W.Strength = (1.f - 0.18f * Which) * FMath::FRandRange(0.75f, 1.f) * (0.75f + 0.35f * Fear);
	W.Roll = FMath::FRandRange(0.f, 360.f);
	W.Spin = FMath::FRandRange(-24.f, 24.f);
}

FLinearColor UTDBreathMist::OwnLight(bool& bByLamp) const
{
	bByLamp = false;
	// His lamp sits a hand's breadth above his mouth: the wisps are what it lights first. In candela per square metre, as if they were solid.
	const UTDHeadLampComponent* Lamp = GetOwner() != nullptr ? GetOwner()->FindComponentByClass<UTDHeadLampComponent>() : nullptr;
	// without it, what light there is around him: that of the sky over him, which gets less in the evening and is not there below
	if (!Sky.IsValid())
	{
		for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It) { Sky = It->GetLightComponent(); }
	}
	const float Around = FMath::Clamp(Sky.IsValid() && Sky->IsVisible() ? 0.12f * Sky->Intensity : 0.f, 0.004f, 0.5f);
	const FLinearColor Dim(Around, Around * 1.08f, Around * 1.26f);
	if (Lamp == nullptr || Lamp->IsSwapping() || Lamp->IsSuppressedForSleep() || Lamp->GetLamp().IsDead())
	{
		return Dim;
	}
	bByLamp = Lamp->GetLamp().GetMode() == TD::Gear::LampMode::White || Lamp->GetLamp().GetMode() == TD::Gear::LampMode::Red;
	switch (Lamp->GetLamp().GetMode())
	{
	case TD::Gear::LampMode::White: return FLinearColor(11.5f, 10.8f, 9.9f);          // the lamp's own white; it was cooler than that, and blue smoke against black
	case TD::Gear::LampMode::Red: return FLinearColor(7.f, 0.55f, 0.2f);
	default: return Dim;
	}
}

void UTDBreathMist::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (Eye == nullptr || Cards.Num() < Most || DeltaTime <= 0.f)
	{
		return;
	}
	const FVector EyeAt = Eye->GetCameraLocation();
	const float Shown = FMath::Clamp(CVarMist.GetValueOnGameThread(), 0.f, 3.f);
	FVector At = FVector::ZeroVector, Forward = FVector::ForwardVector;
	float Fear = 0.f;
	const bool bHere = Shown > 0.f && Mouth && Mouth(At, Forward, Fear) && FVector::DistSquared(At, EyeAt) < FMath::Square(SeenFrom);
	Fear = FMath::Clamp(Fear, 0.f, 1.f);
	if (bHere)
	{
		const FVector Moved = bHasLast ? (At - LastMouth) / DeltaTime : FVector::ZeroVector;
		Carry = FMath::Lerp(Carry, Moved.SizeSquared() < FMath::Square(900.0) ? Moved : FVector::ZeroVector, FMath::Min(1.f, 8.f * DeltaTime));
		LastMouth = At;
	}
	bHasLast = bHere;

	Phase += DeltaTime / FMath::Lerp(CalmBreath, ScaredBreath, FMath::Clamp(1.25f * Fear, 0.f, 1.f));
	if (Phase >= 1.f)
	{
		Phase = FMath::Frac(Phase);
		Given = 0;
	}
	while (Given < 3 && Phase >= OutUntil[Given])
	{
		if (bHere)
		{
			Puff(At, Forward, Fear, Given);
		}
		++Given;
	}

	bool bByLamp = false;
	const FLinearColor Light = bOwn ? OwnLight(bByLamp) : FLinearColor::White;
	const float Mine = bOwn ? 0.4f : 1.f;      // one looks through one's own: it is thinner that way, and it must not hide what he does
	for (int32 I = 0; I < Most; ++I)
	{
		FWisp& W = Wisps[I];
		UStaticMeshComponent* Card = Cards[I];
		if (Card == nullptr || W.Life <= 0.f)
		{
			continue;
		}
		W.Age += DeltaTime;
		const float K = W.Age / W.Life;
		if (K >= 1.f)
		{
			W.Life = 0.f;
			Card->SetVisibility(false);
			continue;
		}
		W.Speed *= FMath::Exp(-2.6f * DeltaTime);
		W.Speed.Z += 34.f * DeltaTime;          // it is warm: it rises
		W.At += W.Speed * DeltaTime;
		W.Roll += W.Spin * DeltaTime;
		const float Across = W.Size * FMath::Lerp(FirstSize, LastSize, FMath::Pow(K, 0.6f));
		const FVector ToEye = (EyeAt - W.At).GetSafeNormal();
		const FVector Side = FVector::CrossProduct(FVector::UpVector, ToEye).GetSafeNormal();
		const FVector Up = Side.IsNearlyZero() ? FVector::ForwardVector : FVector::CrossProduct(ToEye, Side);
		const float R = FMath::DegreesToRadians(W.Roll);
		Card->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZX(ToEye, Side * FMath::Cos(R) + Up * FMath::Sin(R)).ToQuat(), W.At, FVector(Across / 100.f)));
		Paints[I]->SetScalarParameterValue(TEXT("Alpha"), Shown * Mine * W.Strength * FMath::SmoothStep(0.f, 0.14f, K) * FMath::Pow(1.f - K, 1.5f));
		// what the lamp gives falls off with the square of the way: a wisp that has drifted out is a haze and no lamp shade
		const float Near = bByLamp ? FMath::Min(1.f, FMath::Square(LitFully / FMath::Max(1.f, static_cast<float>(FVector::Dist(EyeAt, W.At))))) : 1.f;
		Paints[I]->SetVectorParameterValue(TEXT("Light"), Light * Near);
		Card->SetVisibility(true);
	}
}
