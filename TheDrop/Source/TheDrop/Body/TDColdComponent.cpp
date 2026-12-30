// THE DROP - see TDColdComponent.h.
#include "Body/TDColdComponent.h"

#include "Body/TDHandsComponent.h"

#include "Camp/TDCamp.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Interaction/TDInteractionComponent.h"
#include "Playtest/TDPlaytestLogComponent.h"
#include "Rope/TDRopeComponent.h"
#include "TDCharacter.h"
#include "UI/TDGameInstance.h"

#define LOCTEXT_NAMESPACE "TDCold"

namespace
{
constexpr float LookEvery = 0.5f;          // s between two looks at what is round him
constexpr float FullEffort = 600.f;        // cm/s on foot: a walk (150) is 0.25, which he can keep up for an hour, a jog (330) 0.55
constexpr float ClimbEffort = 0.8f;        // on the ascenders, while he gains height
constexpr float RainFrom = 0.2f;           // less than this is damp air, not rain

const TCHAR* StageName(TD::Body::ColdStage S)
{
	return S == TD::Body::ColdStage::Fine ? TEXT("fine") : S == TD::Body::ColdStage::Shivering ? TEXT("shivering")
		: S == TD::Body::ColdStage::Clumsy ? TEXT("clumsy") : TEXT("failing");
}
}

UTDColdComponent::UTDColdComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UTDColdComponent::BeginPlay()
{
	Super::BeginPlay();
	// From one mission into the next he stays as he was; the first one begins a fresh night.
	const UTDGameInstance* Game = GetWorld() != nullptr ? GetWorld()->GetGameInstance<UTDGameInstance>() : nullptr;
	if (Game != nullptr && Game->KeptCold.IsSet() && !GetWorld()->GetMapName().Contains(TEXT("Graybridge")))
	{
		Cold.Load(Game->KeptCold.GetValue());
		UE_LOG(LogTemp, Display, TEXT("[TD cold] as before: %s"), *Describe());
	}
}

void UTDColdComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	const ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	UTDGameInstance* Game = GetWorld() != nullptr ? GetWorld()->GetGameInstance<UTDGameInstance>() : nullptr;
	if (Game != nullptr && Who != nullptr && (EndPlayReason == EEndPlayReason::LevelTransition || EndPlayReason == EEndPlayReason::Destroyed))      // the engine takes the player away before the level goes
	{
		Game->KeptCold = Cold.Save();
	}
	Super::EndPlay(EndPlayReason);
}

void UTDColdComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	LookIn -= DeltaTime;
	if (LookIn <= 0.f)
	{
		Place = LookRound(LookEvery - LookIn);
		LookIn = LookEvery;
	}
	Cold.Tick(DeltaTime, Place);
	TD::Body::ColdStage News = TD::Body::ColdStage::Fine;
	if (Cold.TakeNews(News))
	{
		Speak(News);
	}
}

TD::Body::ColdPlace UTDColdComponent::LookRound(float Seconds)
{
	TD::Body::ColdPlace P;
	P.AirC = AirC;
	const ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	const UWorld* World = GetWorld();
	if (Who == nullptr || World == nullptr)
	{
		return P;
	}
	const FVector Now = Who->GetActorLocation();
	const float Speed = bHasLast ? static_cast<float>(FVector::Dist(Now, LastAt)) / FMath::Max(Seconds, 0.01f) : 0.f;
	const float Climbed = bHasLast ? static_cast<float>(Now.Z - LastAt.Z) / FMath::Max(Seconds, 0.01f) : 0.f;
	LastAt = Now;
	bHasLast = true;
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn())
	{
		P.Effort = Climbed > 4.f ? ClimbEffort : 0.1f;       // hanging there is no work
	}
	else if (Speed < 1500.f)                                 // faster than that he was put somewhere else
	{
		P.Effort = FMath::Clamp(Speed / FullEffort, 0.f, 1.f);
	}
	if (Who->Hands != nullptr && Who->Hands->bHauling)
	{
		P.Effort = FMath::Max<double>(P.Effort, Who->Hands->HaulWork);
	}

	P.WaterCm = Who->GetWadeDepth();
	if (const UTDGameInstance* Game = World->GetGameInstance<UTDGameInstance>())
	{
		P.bRain = Game->GetRain() * (1.f - Game->GetRainShelter()) > RainFrom;
		P.WindKmh = WindKmh * (1.f - Game->GetRainShelter());
	}
	for (TActorIterator<ATDCamp> It(World); It && !P.bStove; ++It)
	{
		P.bStove = FVector::Dist(It->GetActorLocation(), Now) < CampCm;
	}
	return P;
}

void UTDColdComponent::Speak(TD::Body::ColdStage Stage) const
{
	const ATDCharacter* Who = Cast<ATDCharacter>(GetOwner());
	if (Who == nullptr)
	{
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD cold] %s"), *Describe());
	if (Who->PlaytestLog != nullptr)
	{
		Who->PlaytestLog->Mark(TEXT("cold"), StageName(Stage));
	}
	FText Line;
	switch (Stage)
	{
	case TD::Body::ColdStage::Fine:
		Line = LOCTEXT("Warm", "ELI: That's better. I can feel my fingers again.");
		break;
	case TD::Body::ColdStage::Shivering:
		Line = Cold.GetWet() > 0.4 ? LOCTEXT("Soaked", "ELI: Soaked through. Keep moving.") : LOCTEXT("Shivers", "ELI: Can't stop shivering. Keep moving.");
		break;
	case TD::Body::ColdStage::Clumsy:
		Line = LOCTEXT("Clumsy", "ELI: Can't feel my fingers. I need to get warm.");
		break;
	default:
		Line = LOCTEXT("Failing", "ELI: My hands won't close. I've got to get out of this.");
		break;
	}
	if (Who->Interaction != nullptr)
	{
		Who->Interaction->ShowToast(Line, 4.5f);
	}
}

void UTDColdComponent::Set(float CoreC, float Wet)
{
	TD::Body::ColdSave To;
	To.CoreC = CoreC;
	To.Wet = Wet;
	Cold.Load(To);
}

void UTDColdComponent::WarmUp()
{
	Cold.Reset();
}

void UTDColdComponent::PassAtCamp(double Hours)
{
	if (Hours > 0.0)
	{
		Cold.Reset();
		TD::Body::ColdStage Discarded = TD::Body::ColdStage::Fine;
		while (Cold.TakeNews(Discarded)) {}
	}
}

FString UTDColdComponent::Describe() const
{
	return FString::Printf(TEXT("%s: core %.2f C, wet %.2f, shivers %.2f, hands take %.2f times as long, rope work at %.0f %%; air %.0f C, wind %.0f km/h, water %.0f cm, effort %.2f%s%s"),
		StageName(Cold.GetStage()), Cold.GetCore(), Cold.GetWet(), Cold.GetShiver(), Cold.GetHandTime(), 100.0 * Cold.GetRopeSpeed(),
		Place.AirC, Place.WindKmh, Place.WaterCm, Place.Effort, Place.bRain ? TEXT(", rain") : TEXT(""), Place.bStove ? TEXT(", at a camp") : TEXT(""));
}

#undef LOCTEXT_NAMESPACE
