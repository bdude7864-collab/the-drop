#include "Mission/TDBlinker.h"

#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"

ATDBlinker::ATDBlinker()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ATDBlinker::BeginPlay()
{
	Super::BeginPlay();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(Tag))
		{
			continue;
		}
		TArray<ULightComponent*> Found;
		It->GetComponents<ULightComponent>(Found);
		for (ULightComponent* L : Found)
		{
			Lights.Add(L);
			LightOn.Add(L->Intensity);
		}
		TArray<UStaticMeshComponent*> Meshes;
		It->GetComponents<UStaticMeshComponent>(Meshes);
		for (UStaticMeshComponent* M : Meshes)
		{
			const int32 Index = M->GetMaterialIndex(Slot);
			if (Index != INDEX_NONE)
			{
				if (UMaterialInstanceDynamic* Mid = M->CreateDynamicMaterialInstance(Index))
				{
					Glows.Add(Mid);
				}
			}
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD blink] %s: %d light(s), %d lens(es) tagged %s, every %.1f s%s"), *GetName(), Lights.Num(), Glows.Num(),
		*Tag.ToString(), Period, bFailing ? TEXT(", the battery failing") : TEXT(""));
}

void ATDBlinker::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double T = GetWorld()->GetTimeSeconds() / FMath::Max(Period, 0.1f);
	const int32 Now = FMath::FloorToInt32(T);
	if (Now != Beat)
	{
		Beat = Now;
		// a fixed sequence from the beat number, so it's the same every run: about one in nine missed, one in five weak
		const uint32 H = uint32(Beat) * 2654435761u;
		const float R = float((H >> 8) & 0xFFFF) / 65535.f;
		BeatLevel = !bFailing ? 1.f : R < 0.11f ? 0.f : R < 0.31f ? 0.35f : 1.f;
	}
	const float Phase = float(T - Now);
	const float Want = Phase < OnFraction ? BeatLevel : 0.f;
	if (!FMath::IsNearlyEqual(Want, Level))
	{
		Apply(Want);
	}
}

void ATDBlinker::Apply(float NewLevel)
{
	Level = NewLevel;
	for (int32 i = 0; i < Lights.Num(); ++i)
	{
		if (IsValid(Lights[i]))
		{
			Lights[i]->SetIntensity(LightOn[i] * Level);
		}
	}
	for (UMaterialInstanceDynamic* Mid : Glows)
	{
		if (IsValid(Mid))
		{
			Mid->SetScalarParameterValue(TEXT("Glow"), FMath::Lerp(GlowOff, GlowOn, Level));
		}
	}
}
