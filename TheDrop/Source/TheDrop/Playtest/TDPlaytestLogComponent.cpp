#include "Playtest/TDPlaytestLogComponent.h"

#include "Rope/TDRopeComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "InputCoreTypes.h"
#include "Misc/CommandLine.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"

namespace
{
template <typename E>
FString EnumName(E Value)
{
	return StaticEnum<E>()->GetNameStringByValue(static_cast<int64>(Value));
}

FString CsvSafe(const FString& S)
{
	return S.Replace(TEXT(","), TEXT(";")).Replace(TEXT("\n"), TEXT(" "));
}
} // namespace

UTDPlaytestLogComponent::UTDPlaytestLogComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UTDPlaytestLogComponent::BeginPlay()
{
	Super::BeginPlay();
	AActor* Owner = GetOwner();
	UWorld* World = GetWorld();
	if (!bEnabled || !Owner || !World || !World->IsGameWorld() || FParse::Param(FCommandLine::Get(), TEXT("TDNoPlaytestLog")))
	{
		SetComponentTickEnabled(false);
		return;
	}
	const FString Dir = FPaths::ProjectSavedDir() / TEXT("Playtest");
	IFileManager::Get().MakeDirectory(*Dir, true);
	LogPath = Dir / FString::Printf(TEXT("Session_%s.csv"), *FDateTime::Now().ToString(TEXT("%Y-%m-%d_%H-%M-%S")));
	if (!FFileHelper::SaveStringToFile(TEXT("time_s,event,detail,x_m,y_m,z_m,drop_m,clipped,speed_mps,rope_points_m\n"), *LogPath))
	{
		LogPath.Empty();
		SetComponentTickEnabled(false);
		return;
	}
	StartSeconds = World->GetTimeSeconds();
	StartZ = Owner->GetActorLocation().Z;
	Mark(TEXT("start"), World->GetMapName());

	if (UTDRiggingComponent* Rig = Owner->FindComponentByClass<UTDRiggingComponent>())
	{
		Rig->OnStepStarted.AddDynamic(this, &UTDPlaytestLogComponent::HandleStepStarted);
		Rig->OnStepFinished.AddDynamic(this, &UTDPlaytestLogComponent::HandleStepFinished);
	}
	if (UTDRopeComponent* Rope = Owner->FindComponentByClass<UTDRopeComponent>())
	{
		Rope->OnRopeCaught.AddDynamic(this, &UTDPlaytestLogComponent::HandleRopeCaught);
		Rope->OnRopeDamage.AddDynamic(this, &UTDPlaytestLogComponent::HandleRopeDamage);
		Rope->OnBodyImpact.AddDynamic(this, &UTDPlaytestLogComponent::HandleBodyImpact);
		Rope->OnRopeEnd.AddDynamic(this, &UTDPlaytestLogComponent::HandleRopeEnd);
	}
	if (UTDInjuryComponent* Injury = Owner->FindComponentByClass<UTDInjuryComponent>())
	{
		Injury->OnInjured.AddDynamic(this, &UTDPlaytestLogComponent::HandleInjured);
	}
}

void UTDPlaytestLogComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (!LogPath.IsEmpty() && GetWorld())
	{
		Mark(TEXT("end"), FString::Printf(TEXT("%.0f s played; deepest %.1f m below the start; rope catches %d; impacts %d; injuries %d; rigging steps %d; tester marks %d"),
			GetWorld()->GetTimeSeconds() - StartSeconds, MaxDropM, Catches, Impacts, Injuries, StepsDone, Marks));
		Flush();
	}
	Super::EndPlay(EndPlayReason);
}

void UTDPlaytestLogComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const AActor* Owner = GetOwner();
	if (LogPath.IsEmpty() || !Owner) { return; }

	const UTDRopeComponent* Rope = Owner->FindComponentByClass<UTDRopeComponent>();
	const bool bClipped = Rope && Rope->IsClippedIn();
	if (bClipped != bWasClipped)
	{
		bWasClipped = bClipped;
		Mark(bClipped ? TEXT("clip_in") : TEXT("clip_out"), bClipped ? (Rope->IsOnAscenders() ? TEXT("on ascenders") : TEXT("on descender")) : TEXT(""));
	}

	const APawn* Pawn = Cast<APawn>(Owner);
	const APlayerController* PC = Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	if (PC && (PC->WasInputKeyJustPressed(EKeys::F8) || PC->WasInputKeyJustPressed(EKeys::Gamepad_Special_Right)))
	{
		++Marks;
		Mark(TEXT("tester_mark"), FString::Printf(TEXT("mark %d"), Marks));
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(-1, 2.f, FColor(200, 200, 200), FString::Printf(TEXT("Marked (%d) for the playtest notes"), Marks));
		}
	}

	const double Now = GetWorld()->GetTimeSeconds();
	if (Now >= NextSample)
	{
		NextSample = Now + SampleSeconds;
		Mark(TEXT("sample"), TEXT(""));
	}
}

void UTDPlaytestLogComponent::Mark(const FString& Event, const FString& Detail)
{
	const AActor* Owner = GetOwner();
	const UWorld* World = GetWorld();
	if (LogPath.IsEmpty() || !Owner || !World) { return; }
	const FVector P = Owner->GetActorLocation();
	const UTDRopeComponent* Rope = Owner->FindComponentByClass<UTDRopeComponent>();
	const double DropM = (StartZ - P.Z) / 100.0;
	MaxDropM = FMath::Max(MaxDropM, DropM);
	// Where the rope runs: anchor, every edge or knot it bends round, then the climber ("x y z/x y z/...").
	FString RopeLine;
	if (Rope && Rope->IsClippedIn())
	{
		TArray<FVector> Points;
		Rope->GetRopePoints(Points, 1);
		for (const FVector& R : Points)
		{
			RopeLine += FString::Printf(TEXT("%s%.2f %.2f %.2f"), RopeLine.IsEmpty() ? TEXT("") : TEXT("/"), R.X / 100.0, R.Y / 100.0, R.Z / 100.0);
		}
	}
	Pending.Add(FString::Printf(TEXT("%.1f,%s,%s,%.2f,%.2f,%.2f,%.2f,%d,%.2f,%s\n"), World->GetTimeSeconds() - StartSeconds, *CsvSafe(Event), *CsvSafe(Detail),
		P.X / 100.0, P.Y / 100.0, P.Z / 100.0, DropM, Rope && Rope->IsClippedIn() ? 1 : 0, Owner->GetVelocity().Size() / 100.0, *RopeLine));
	// Write often enough that a crash loses little; marks and injuries straight away.
	if (Pending.Num() >= 12 || Event == TEXT("tester_mark") || Event == TEXT("injury") || Event == TEXT("end"))
	{
		Flush();
	}
}

void UTDPlaytestLogComponent::Flush()
{
	if (Pending.Num() == 0 || LogPath.IsEmpty()) { return; }
	FFileHelper::SaveStringToFile(FString::Join(Pending, TEXT("")), *LogPath, FFileHelper::EEncodingOptions::AutoDetect, &IFileManager::Get(), FILEWRITE_Append);
	Pending.Reset();
}

void UTDPlaytestLogComponent::HandleStepStarted(ETDRigTask Task, ETDRigStep Step)
{
	StepStartSeconds = GetWorld()->GetTimeSeconds();
	Mark(TEXT("rig_start"), EnumName(Task) + TEXT(" ") + EnumName(Step));
}

void UTDPlaytestLogComponent::HandleStepFinished(ETDRigTask Task, ETDRigStep Step)
{
	++StepsDone;
	Mark(TEXT("rig_done"), FString::Printf(TEXT("%s %s after %.1f s"), *EnumName(Task), *EnumName(Step), GetWorld()->GetTimeSeconds() - StepStartSeconds));
}

void UTDPlaytestLogComponent::HandleRopeCaught(float PeakForceNewtons, float FallFactor)
{
	++Catches;
	Mark(TEXT("rope_catch"), FString::Printf(TEXT("peak %.0f N; fall factor %.2f"), PeakForceNewtons, FallFactor));
}

void UTDPlaytestLogComponent::HandleRopeDamage(int32 ContactIndex, float Damage01)
{
	const int32 Band = FMath::Clamp(FMath::FloorToInt32(Damage01 * 4.f), 0, 4);
	if (Band > WearBandLogged.FindRef(ContactIndex))
	{
		WearBandLogged.Add(ContactIndex, Band);
		Mark(TEXT("rope_wear"), FString::Printf(TEXT("edge %d at %.0f%%"), ContactIndex, Damage01 * 100.f));
	}
}

void UTDPlaytestLogComponent::HandleBodyImpact(float SpeedMetersPerSecond, FVector Normal)
{
	if (SpeedMetersPerSecond < MinImpactMps) { return; }
	++Impacts;
	Mark(TEXT("impact"), FString::Printf(TEXT("%.1f m/s%s"), SpeedMetersPerSecond, Normal.Z > 0.7 ? TEXT(" landing") : TEXT(" into rock")));
}

void UTDPlaytestLogComponent::HandleRopeEnd(bool bKnotHeld)
{
	Mark(TEXT("rope_end"), bKnotHeld ? TEXT("stopper knot held") : TEXT("ran off the end"));
}

void UTDPlaytestLogComponent::HandleInjured(ETDInjurySeverity Severity, ETDInjuryCause Cause, float Measure)
{
	++Injuries;
	Mark(TEXT("injury"), FString::Printf(TEXT("%s from %s (%.1f)"), *EnumName(Severity), *EnumName(Cause), Measure));
}
