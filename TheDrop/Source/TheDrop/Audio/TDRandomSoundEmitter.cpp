// THE DROP - sounds that happen on their own now and then. See TDRandomSoundEmitter.h.
#include "Audio/TDRandomSoundEmitter.h"

#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

ATDRandomSoundEmitter::ATDRandomSoundEmitter()
{
	PrimaryActorTick.bCanEverTick = false;
	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	Area->SetBoxExtent(FVector(2000.0, 2000.0, 1000.0));
	Area->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Area->SetGenerateOverlapEvents(false);
	Area->ShapeColor = FColor(255, 140, 40);
	RootComponent = Area;
}

void ATDRandomSoundEmitter::BeginPlay()
{
	Super::BeginPlay();
	if (Sounds.Num() == 0)
	{
		// Found by name at Play, not in the constructor, so re-importing the sounds never fights a rooted asset.
		for (int32 I = 1; I <= 20; ++I)
		{
			const FString Name = FString::Printf(TEXT("%s_%02d"), *SoundPath, I);
			const FString Object = FString::Printf(TEXT("%s.%s"), *Name, *FPaths::GetBaseFilename(Name));
			if (USoundBase* Sound = LoadObject<USoundBase>(nullptr, *Object, nullptr, LOAD_Quiet | LOAD_NoWarn))
			{
				Sounds.Add(Sound);
			}
		}
	}
	Attenuation = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& Settings = Attenuation->Attenuation;
	Settings.bAttenuate = true;
	Settings.bSpatialize = true;
	Settings.AttenuationShape = EAttenuationShape::Sphere;
	Settings.AttenuationShapeExtents = FVector(InnerRadius, 0.0, 0.0);
	Settings.FalloffDistance = FalloffDistance;
	Settings.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	Settings.bAttenuateWithLPF = true;   // far away, the air has taken the highs
	Settings.LPFRadiusMin = InnerRadius;
	Settings.LPFRadiusMax = InnerRadius + FalloffDistance;
	Settings.LPFFrequencyAtMin = 20000.f;
	Settings.LPFFrequencyAtMax = 2500.f;
	ScheduleNext();
}

void ATDRandomSoundEmitter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorldTimerManager().ClearTimer(Timer);
	Super::EndPlay(EndPlayReason);
}

void ATDRandomSoundEmitter::ScheduleNext()
{
	const float Wait = FMath::FRandRange(FMath::Min(MinInterval, MaxInterval), FMath::Max(MinInterval, MaxInterval));
	GetWorldTimerManager().SetTimer(Timer, this, &ATDRandomSoundEmitter::PlayOne, FMath::Max(Wait, 0.5f), false);
}

void ATDRandomSoundEmitter::PlayOne()
{
	const UWorld* World = GetWorld();
	if (Sounds.Num() > 0 && World != nullptr && World->IsGameWorld())
	{
		int32 Index = FMath::RandRange(0, Sounds.Num() - 1);
		if (Sounds.Num() > 1 && Index == Last)
		{
			Index = (Last + 1 + FMath::RandRange(0, Sounds.Num() - 2)) % Sounds.Num();   // anything but the last one
		}
		Last = Index;
		const FVector Extent = Area->GetScaledBoxExtent();
		const FVector Local(FMath::FRandRange(-Extent.X, Extent.X), FMath::FRandRange(-Extent.Y, Extent.Y), FMath::FRandRange(-Extent.Z, Extent.Z));
		const FVector Where = Area->GetComponentTransform().TransformPositionNoScale(Local);
		UGameplayStatics::PlaySoundAtLocation(this, Sounds[Index], Where, FRotator::ZeroRotator,
			FMath::FRandRange(MinVolume, MaxVolume), FMath::FRandRange(MinPitch, MaxPitch), 0.f, Attenuation);
		++Played;
	}
	ScheduleNext();
}
