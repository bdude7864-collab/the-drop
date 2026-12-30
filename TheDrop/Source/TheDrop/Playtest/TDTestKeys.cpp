// THE DROP - TD_Key E 4.5: presses a key as the player would, and lets it go after so many seconds. The scripted runs use things directly (StartInteractOn), so they do not see what goes wrong
// between a key and the thing: on the rope E also let the rope run, and nobody could have set a bolt there.
#include "CoreMinimal.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "TimerManager.h"

#if !UE_BUILD_SHIPPING
namespace TDTestKeys
{
	void Sends(APlayerController* PC, const FKey& Key, EInputEvent What)
	{
		PC->InputKey(FInputKeyEventArgs(nullptr, FInputDeviceId::CreateFromInternalId(0), Key, What, FPlatformTime::Cycles64()));
	}

	void Presses(const TArray<FString>& Args, UWorld* World)
	{
		const FKey Key(Args.Num() > 0 ? FName(*Args[0]) : NAME_None);
		APlayerController* PC = World != nullptr ? World->GetFirstPlayerController() : nullptr;
		if (PC == nullptr || !Key.IsValid())
		{
			UE_LOG(LogTemp, Warning, TEXT("[TD key] TD_Key <key as the engine names it: E, F, LeftShift, Gamepad_LeftTrigger> <seconds>"));
			return;
		}
		const float Long = Args.Num() > 1 ? FMath::Max(0.05f, FCString::Atof(*Args[1])) : 0.1f;
		Sends(PC, Key, IE_Pressed);
		UE_LOG(LogTemp, Display, TEXT("[TD key] %s down for %.1f s"), *Key.ToString(), Long);
		FTimerHandle Timer;
		World->GetTimerManager().SetTimer(Timer, FTimerDelegate::CreateWeakLambda(PC, [PC, Key]()
		{
			Sends(PC, Key, IE_Released);
			UE_LOG(LogTemp, Display, TEXT("[TD key] %s up"), *Key.ToString());
		}), Long, false);
	}

	FAutoConsoleCommandWithWorldAndArgs Command(TEXT("TD_Key"), TEXT("TD_Key <key> <seconds>: presses a key as the player would, and lets it go again"), FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Presses));
}
#endif