// THE DROP - what there is to be afraid of. See TDFearSubsystem.h.
#include "Cast/TDFearSubsystem.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/ActorComponent.h"
#include "Creature/TDGlim.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

namespace
{
	constexpr double GlimsAgain = 1.0;          // s between two looks for new Glims
	constexpr double SeenAgain = 0.2;           // and between two looks of one person at them
	constexpr double ScareLasts = 15.0;
	constexpr double GlimsMatter = 45.0;        // m
	constexpr double KnowsWhere = 1.5;          // s: whoever saw it go behind a car knows where it is for a moment

	void SetFear(const TArray<FString>& Args, UWorld* World)
	{
		UTDFearSubsystem* Fear = World != nullptr ? World->GetSubsystem<UTDFearSubsystem>() : nullptr;
		if (Fear == nullptr || Args.Num() == 0)
		{
			return;
		}
		if (Args[0].Equals(TEXT("startle"), ESearchCase::IgnoreCase))
		{
			Fear->StartleAll();
		}
		else
		{
			Fear->Hold(Args[0].IsNumeric() ? FMath::Clamp(FCString::Atof(*Args[0]), 0.f, 1.f) : -1.f);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD fear] %s"), *Args[0]);
	}
	FAutoConsoleCommandWithWorldAndArgs FearCommand(TEXT("TD_Fear"), TEXT("TD_Fear <0-1> holds everybody at that level, TD_Fear off lets go, TD_Fear startle makes them start."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&SetFear));

	const AActor* ActorOf(const UObject* From)
	{
		const UActorComponent* Part = Cast<UActorComponent>(From);
		return Part != nullptr ? Part->GetOwner() : Cast<AActor>(From);
	}

	// What shakes the whole house comes from everywhere: they look up, now here, now there.
	FVector Overhead(const FVector& Eyes, const AActor* Who, double SecondsAgo)
	{
		const int32 Turn = FMath::FloorToInt32(SecondsAgo / 2.2) + (Who != nullptr ? static_cast<int32>(Who->GetUniqueID() % 7) : 0);
		const double Side = FMath::DegreesToRadians((Who != nullptr ? Who->GetActorRotation().Yaw : 0.0) + 55.0 * FMath::Sin(2.4 * Turn + 0.7));
		return Eyes + FVector(260.0 * FMath::Cos(Side), 260.0 * FMath::Sin(Side), 190.0);
	}
}

void UTDFearSubsystem::Add(const UObject* From, const FScare& Scare)
{
	const double Now = GetWorld()->GetTimeSeconds();
	Scares.RemoveAll([Now](const FScare& S) { return Now - S.At > ScareLasts; });
	FScare New = Scare;
	New.At = Now;
	New.By = ActorOf(From);
	Scares.Add(New);
	if (New.bShot || New.Strength >= 0.5f)      // a live wire cracks every few seconds
	{
		UE_LOG(LogTemp, Display, TEXT("[TD fear] %s: %s, %.2f within %.0f m"), *GetNameSafe(New.By.Get()), New.bShot ? TEXT("a shot") : TEXT("a scare"), New.Strength, New.Radius / 100.f);
	}
}

void UTDFearSubsystem::ReportScare(const UObject* From, const FVector& Where, float Strength, float Radius)
{
	const UWorld* World = From != nullptr ? From->GetWorld() : nullptr;
	if (UTDFearSubsystem* Fear = World != nullptr && World->IsGameWorld() ? World->GetSubsystem<UTDFearSubsystem>() : nullptr)
	{
		FScare Scare;
		Scare.Where = Where;
		Scare.Strength = FMath::Clamp(Strength, 0.f, 1.f);
		Scare.Radius = Radius;
		Fear->Add(From, Scare);
	}
}

void UTDFearSubsystem::ReportShot(const UObject* From, const FVector& Where)
{
	const UWorld* World = From != nullptr ? From->GetWorld() : nullptr;
	if (UTDFearSubsystem* Fear = World != nullptr && World->IsGameWorld() ? World->GetSubsystem<UTDFearSubsystem>() : nullptr)
	{
		FScare Scare;
		Scare.Where = Where;
		Scare.Strength = 1.f;
		Scare.bShot = true;
		Fear->Add(From, Scare);
	}
}

const UTDFearSubsystem::FSeen& UTDFearSubsystem::Look(const FVector& Where, const AActor* Who, double Now)
{
	FSeen& Out = Seen.FindOrAdd(Who);
	if (Now - Out.At < SeenAgain)
	{
		return Out;
	}
	const FSeen Before = Out;
	Out = FSeen();
	Out.At = Now;
	UWorld* World = GetWorld();
	if (Now - GlimsAt > GlimsAgain)
	{
		GlimsAt = Now;
		Glims.Reset();
		for (TActorIterator<ATDGlim> It(World); It; ++It)
		{
			Glims.Add(*It);
		}
	}
	// somebody who lies on their back has everything before them
	const bool bStands = Who != nullptr && Who->GetActorUpVector().Z > 0.5;
	double Worst = 0.0;
	for (const TWeakObjectPtr<ATDGlim>& Each : Glims)
	{
		ATDGlim* Glim = Each.Get();
		if (Glim == nullptr || Glim->IsHidden())
		{
			continue;
		}
		const FVector To = Glim->GetActorLocation() + FVector(0.0, 0.0, 15.0) - Where;
		if (To.Size() > GlimsMatter * 100.0)
		{
			continue;
		}
		using TD::Creature::GlimState;
		const GlimState State = Glim->GetState();
		TD::Cast::FearInput In;
		In.GlimMetres = To.Size() / 100.0;
		In.GlimDegrees = bStands ? FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Who->GetActorForwardVector().GetSafeNormal2D(), To.GetSafeNormal2D()), -1.0, 1.0))) : 0.0;
		In.bGlimCharges = State == GlimState::Hunt || State == GlimState::Strike;
		In.bGlimHunts = In.bGlimCharges || State == GlimState::Drawn || State == GlimState::Search;
		const bool bSame = Before.Glim.Get() == Glim;
		In.GlimHeardSeconds = !TD::Cast::HearsGlim(In) ? 0.0 : bSame ? Before.In.GlimHeardSeconds + FMath::Min(Now - Before.At, 1.0) : 0.0;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(TDFearSight), false, Who);
		Params.AddIgnoredActor(Glim);
		FCollisionResponseParams PastPeople;    // nobody is hidden behind somebody else for long
		PastPeople.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
		const double ClearAt = !World->LineTraceTestByChannel(Where, Where + To, ECC_Visibility, Params, PastPeople) ? Now : bSame ? Before.ClearAt : -10.0;
		In.bGlimInSight = Now - ClearAt < KnowsWhere;
		const double Alone = TD::Cast::FearOf(In);
		if (Alone > Worst)
		{
			Worst = Alone;
			Out.In = In;
			Out.Glim = Glim;
			Out.ClearAt = ClearAt;
		}
	}
	if (Out.Glim.IsValid() && TD::Cast::SeesGlim(Out.In) != TD::Cast::SeesGlim(Before.In))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD fear] %s %s a Glim: %.1f m, %.0f degrees round, fear of it %.2f"), *GetNameSafe(Who),
			TD::Cast::SeesGlim(Out.In) ? TEXT("sees") : TEXT("only hears"), Out.In.GlimMetres, Out.In.GlimDegrees, Worst);
	}
	return Out;
}

float UTDFearSubsystem::FearAt(const FVector& Where, const AActor* Who, FVector& OutThreat)
{
	const UWorld* World = GetWorld();
	if (World == nullptr)
	{
		return 0.f;
	}
	const double Now = World->GetTimeSeconds();
	double Worst = 0.12;                        // what is less than this is not worth a look
	const FSeen& Eyes = Look(Where, Who, Now);
	TD::Cast::FearInput In = Eyes.In;
	if (const ATDGlim* Glim = Eyes.Glim.Get())
	{
		const double Alone = TD::Cast::FearOf(In);
		if (Alone > Worst)
		{
			Worst = Alone;
			OutThreat = Glim->GetActorLocation() + FVector(0.0, 0.0, 15.0);
		}
	}
	double Shot = 0.0, Loud = 0.0;
	for (const FScare& S : Scares)
	{
		if (S.By.IsValid() && S.By.Get() == Who)
		{
			continue;
		}
		const double Far = FVector::Dist(S.Where, Where);
		TD::Cast::FearInput One;
		if (S.bShot)
		{
			One.ShotMetres = Far / 100.0;
			One.ShotSecondsAgo = Now - S.At;
		}
		else
		{
			One.Loud = S.Strength * (S.Radius > 0.f ? FMath::Clamp(1.0 - Far / S.Radius, 0.0, 1.0) : 1.0);
			One.LoudSecondsAgo = Now - S.At;
		}
		const double Alone = TD::Cast::FearOf(One);
		double& Best = S.bShot ? Shot : Loud;
		if (Alone > Best)
		{
			Best = Alone;
			In.ShotMetres = S.bShot ? One.ShotMetres : In.ShotMetres;
			In.ShotSecondsAgo = S.bShot ? One.ShotSecondsAgo : In.ShotSecondsAgo;
			In.Loud = S.bShot ? In.Loud : One.Loud;
			In.LoudSecondsAgo = S.bShot ? In.LoudSecondsAgo : One.LoudSecondsAgo;
		}
		if (Alone > Worst)
		{
			Worst = Alone;
			OutThreat = S.bShot || S.Radius > 0.f ? S.Where : Overhead(Where, Who, Now - S.At);
		}
	}
	if (Held >= 0.f)
	{
		// held from the console with nothing there: they look past the player, as if something stood behind them on the right
		const APlayerController* Player = World->GetFirstPlayerController();
		if (Worst <= 0.12 && Player != nullptr && Player->PlayerCameraManager != nullptr)
		{
			const FRotationMatrix Turn(Player->PlayerCameraManager->GetCameraRotation());
			OutThreat = Player->PlayerCameraManager->GetCameraLocation() + Turn.GetUnitAxis(EAxis::Y) * 350.0 - Turn.GetUnitAxis(EAxis::X) * 300.0;
		}
		return Held;
	}
	return static_cast<float>(TD::Cast::FearOf(In));
}
