// THE DROP - writes the frame rate into the log while somebody, or a script, plays: TD_Fps 10 puts down a line every ten seconds, TD_Fps 0 stops it.
#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "DynamicRHI.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"
#include "RenderTimer.h"

namespace TDFrameLog
{
	struct FState
	{
		FTSTicker::FDelegateHandle Handle;
		TArray<float> Frames;
		double Seconds = 0.0, Every = 10.0, Game = 0.0, Draw = 0.0, Gpu = 0.0;
	};
	FState S;

	void Clear()
	{
		S.Frames.Reset();
		S.Seconds = S.Game = S.Draw = S.Gpu = 0.0;
	}

	bool Tick(float Delta)
	{
		// the frame in which a level was loaded says nothing about the level
		if (Delta > 1.f) { Clear(); return true; }
		S.Frames.Add(Delta);
		S.Seconds += Delta;
		S.Game += FPlatformTime::ToMilliseconds(GGameThreadTime);
		S.Draw += FPlatformTime::ToMilliseconds(GRenderThreadTime);
		S.Gpu += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0));
		if (S.Seconds < S.Every) { return true; }
		const int32 N = S.Frames.Num();
		S.Frames.Sort([](float A, float B) { return A > B; });
		const float Worst = S.Frames[FMath::Min(N / 100, N - 1)];
		const UWorld* World = GWorld;
		const APlayerController* PC = World != nullptr ? World->GetFirstPlayerController() : nullptr;
		const FVector At = PC != nullptr && PC->GetPawn() != nullptr ? PC->GetPawn()->GetActorLocation() : FVector::ZeroVector;
		UE_LOG(LogTemp, Display, TEXT("[TD fps] %.1f, the slowest hundredth %.1f; game %.1f, draw %.1f, gpu %.1f ms; %s at %.0f %.0f %.0f"), N / S.Seconds, 1.f / FMath::Max(Worst, 0.0001f), S.Game / N, S.Draw / N, S.Gpu / N,
			World != nullptr ? *World->GetMapName() : TEXT("no level"), At.X, At.Y, At.Z);
		Clear();
		return true;
	}

	void Command(const TArray<FString>& Args)
	{
		FTSTicker::GetCoreTicker().RemoveTicker(S.Handle);
		S.Handle.Reset();
		Clear();
		S.Every = Args.Num() > 0 ? FCString::Atod(*Args[0]) : 10.0;
		if (S.Every > 0.0) { S.Handle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&Tick)); }
	}

	FAutoConsoleCommand Fps(TEXT("TD_Fps"), TEXT("TD_Fps <seconds>: writes the frame rate into the log that often; 0 stops it"), FConsoleCommandWithArgsDelegate::CreateStatic(&Command));
}
