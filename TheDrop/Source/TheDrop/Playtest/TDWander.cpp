// THE DROP - plays like somebody who does not know the game: walks about, looks round, presses what one presses, and writes down what goes wrong on the way.
// TD_Wander 60       for a minute; TD_Wander 60 7 with the same dice as last time; TD_Wander 0 stops it.
// It notices: where he cannot get away any more, where he falls and for how long, where there is no ground, what his eyes stand in, where one sees out of the world, and where the picture stood still.
#include "CoreMinimal.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/PrimitiveComponent.h"
#include "Containers/Ticker.h"
#include "Engine/HitResult.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"

namespace TDWander
{
	struct FKeyDown { FKey Key; double Until = 0.0; };

	struct FState
	{
		FTSTicker::FDelegateHandle Handle;
		FRandomStream Dice;
		TArray<FKeyDown> Down;
		double Clock = 0.0, End = 0.0, BeatEnds = 0.0, NextHand = 0.0, NextCheck = 0.0;
		float TurnYaw = 0.f, TurnPitch = 0.f;           // degrees a second in this beat
		bool bWalks = false;
		FVector Last = FVector::ZeroVector, BeatFrom = FVector::ZeroVector, Pocket = FVector::ZeroVector;
		double PocketSince = 0.0, FallFrom = 0.0;
		bool bFalls = false;
		int32 Tried = 0, Keys = 0, Notes = 0, Rays = 0, Out = 0, Hitches = 0;
		double Walked = 0.0, Worst = 0.0;
		double Asked = 0.0, Got = 0.0, LastYaw = 0.0, Gain = 6.0;       // how far the mouse was to turn him, how far it did, and how much mouse a degree takes
		TSet<FString> Said;
	};
	FState S;

	APlayerController* Player()
	{
		return GWorld != nullptr ? GWorld->GetFirstPlayerController() : nullptr;
	}

	/** A thing worth looking at, once for each place: Key says what counts as the same thing. */
	void Note(const FString& Key, const FString& Text)
	{
		if (S.Said.Contains(Key) || S.Said.Num() > 60) { return; }
		S.Said.Add(Key);
		++S.Notes;
		UE_LOG(LogTemp, Display, TEXT("[TD wander] %.0f s: %s"), S.Clock, *Text);
	}

	FString Place(const FVector& P)
	{
		return FString::Printf(TEXT("%.0f %.0f %.0f"), P.X, P.Y, P.Z);
	}

	FString Cell(const FVector& P, double Size)
	{
		return FString::Printf(TEXT("%d %d %d"), FMath::RoundToInt32(P.X / Size), FMath::RoundToInt32(P.Y / Size), FMath::RoundToInt32(P.Z / Size));
	}

	void Send(APlayerController* PC, const FKey& Key, bool bPressed)
	{
		// what is open in front of him (a paper, the journal, the bench) gets the key as from a keyboard, otherwise the game gets it itself: its window need not be the one in front
		if (FSlateApplication::IsInitialized() && !Key.IsMouseButton())
		{
			const TSharedPtr<SWidget> Focus = FSlateApplication::Get().GetUserFocusedWidget(0);
			if (Focus.IsValid() && Focus->GetType() != FName(TEXT("SViewport")) && PC->bShowMouseCursor)
			{
				const FKeyEvent Event(Key, FModifierKeysState(), 0, false, 0, 0);
				if (bPressed) { FSlateApplication::Get().ProcessKeyDownEvent(Event); } else { FSlateApplication::Get().ProcessKeyUpEvent(Event); }
				return;
			}
		}
		PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bPressed ? IE_Pressed : IE_Released, bPressed ? 1.f : 0.f));
	}

	void Hold(APlayerController* PC, const FKey& Key, double Seconds)
	{
		for (FKeyDown& K : S.Down) { if (K.Key == Key) { K.Until = FMath::Max(K.Until, S.Clock + Seconds); return; } }
		S.Down.Add({Key, S.Clock + Seconds});
		++S.Keys;
		Send(PC, Key, true);
	}

	void Release(APlayerController* PC, bool bAll)
	{
		for (int32 I = S.Down.Num() - 1; I >= 0; --I)
		{
			if (!bAll && S.Clock < S.Down[I].Until) { continue; }
			const FKey Key = S.Down[I].Key;
			S.Down.RemoveAt(I);
			if (PC != nullptr) { Send(PC, Key, false); }
		}
	}

	/** What he does for the next one to four seconds. */
	void Beat(APlayerController* PC, const FVector& At, bool bBlocked)
	{
		const float Long = S.Dice.FRandRange(1.2f, 3.6f);
		S.BeatEnds = S.Clock + Long;
		S.BeatFrom = At;
		S.TurnYaw = S.TurnPitch = 0.f;
		const float What = S.Dice.FRand();
		S.bWalks = bBlocked || What < 0.72f;
		if (S.bWalks)
		{
			// out of a corner: turn first, by a good deal, and then go
			S.TurnYaw = bBlocked ? S.Dice.FRandRange(50.f, 140.f) * (S.Dice.FRand() < 0.5f ? -1.f : 1.f) / Long : S.Dice.FRandRange(-22.f, 22.f);
			const float Way = S.Dice.FRand();
			if (Way < 0.90f) { Hold(PC, EKeys::W, Long); }
			if (Way > 0.78f) { Hold(PC, S.Dice.FRand() < 0.5f ? EKeys::A : EKeys::D, Long); }
			if (Way > 0.93f) { Hold(PC, EKeys::S, Long); }
			if (S.Dice.FRand() < 0.12f) { Hold(PC, EKeys::LeftControl, Long); }
			if (S.Dice.FRand() < 0.10f) { Hold(PC, EKeys::SpaceBar, 0.1); }
		}
		else
		{
			S.TurnYaw = S.Dice.FRandRange(-150.f, 150.f) / Long;
			S.TurnPitch = S.Dice.FRandRange(-45.f, 45.f) / Long;
			if (S.Dice.FRand() < 0.15f) { Hold(PC, EKeys::RightMouseButton, 0.8 * Long); }
		}
		// the head comes back to the level by itself, as it does with people
		const float Pitch = FRotator::NormalizeAxis(PC->GetControlRotation().Pitch);
		if (FMath::Abs(Pitch) > 25.f && S.bWalks) { S.TurnPitch = -0.8f * Pitch / Long; }
	}

	void Hands(APlayerController* PC)
	{
		S.NextHand = S.Clock + S.Dice.FRandRange(1.0f, 3.5f);
		const float What = S.Dice.FRand();
		if (What < 0.45f) { Hold(PC, EKeys::E, 0.12); }
		else if (What < 0.68f) { Hold(PC, EKeys::E, S.Dice.FRandRange(1.0f, 5.0f)); }
		else
		{
			const FKey Other[] = {EKeys::F, EKeys::R, EKeys::B, EKeys::H, EKeys::L, EKeys::One, EKeys::Two, EKeys::Three, EKeys::F, EKeys::H, EKeys::LeftMouseButton, EKeys::G};
			const FKey Key = Other[S.Dice.RandHelper(UE_ARRAY_COUNT(Other))];
			Hold(PC, Key, Key == EKeys::F ? S.Dice.FRandRange(0.1f, 3.0f) : 0.12);
		}
	}

	void Check(APlayerController* PC, ACharacter* He, const FVector& At)
	{
		UWorld* World = He->GetWorld();
		FCollisionQueryParams Q(FName(TEXT("TDWander")), true, He);
		FVector Eye;
		FRotator Look;
		PC->GetPlayerViewPoint(Eye, Look);

		// ground
		FHitResult Hit;
		if (!World->LineTraceSingleByChannel(Hit, At, At - FVector(0.0, 0.0, 60000.0), ECC_Visibility, Q)) { Note(TEXT("ground ") + Cell(At, 500.0), TEXT("no ground under him at ") + Place(At)); }
		const UCharacterMovementComponent* Move = He->GetCharacterMovement();
		const bool bFalls = Move != nullptr && Move->MovementMode == MOVE_Falling;
		if (bFalls && !S.bFalls) { S.FallFrom = At.Z; }
		if (!bFalls && S.bFalls && S.FallFrom - At.Z > 300.0) { Note(TEXT("fall ") + Cell(At, 300.0), FString::Printf(TEXT("fell %.1f m, to %s"), (S.FallFrom - At.Z) / 100.0, *Place(At))); }
		S.bFalls = bFalls;

		// a pocket he does not get out of: he tries, on his own feet, and stays within half a metre
		if (FVector::Dist(At, S.Pocket) > 50.0) { S.Pocket = At; S.PocketSince = S.Clock; S.Tried = 0; }
		else if (S.Clock - S.PocketSince > 20.0 && S.Tried >= 6)
		{
			const bool bMay = Move != nullptr && Move->MovementMode == MOVE_Walking && Move->GetMaxSpeed() > 1.f && !PC->IsMoveInputIgnored() && !PC->bShowMouseCursor;
			Note((bMay ? TEXT("stuck ") : TEXT("held ")) + Cell(At, 150.0), FString::Printf(TEXT("%s at %s after %d tries in %.0f s (movement %d, %.0f cm/s, input %s)"), bMay ? TEXT("STUCK") : TEXT("kept in his place"), *Place(At),
				S.Tried, S.Clock - S.PocketSince, Move != nullptr ? static_cast<int32>(Move->MovementMode) : -1, Move != nullptr ? Move->GetMaxSpeed() : 0.f, PC->IsMoveInputIgnored() ? TEXT("ignored") : TEXT("taken")));
		}

		// what his eyes stand in
		TArray<FOverlapResult> In;
		if (World->OverlapMultiByObjectType(In, Eye, FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllStaticObjects), FCollisionShape::MakeSphere(3.f), Q))
		{
			for (const FOverlapResult& O : In)
			{
				if (O.Component.IsValid() && O.Component->IsVisible()) { Note(TEXT("eyes ") + O.Component->GetPathName(), FString::Printf(TEXT("his eyes stand in %s of %s at %s"), *O.Component->GetName(), *GetNameSafe(O.GetActor()), *Place(Eye))); }
			}
		}

		// does one see out of the world
		for (int32 I = 0; I < 6; ++I)
		{
			const FVector Way = (Look + FRotator(S.Dice.FRandRange(-26.f, 26.f), S.Dice.FRandRange(-44.f, 44.f), 0.f)).Vector();
			++S.Rays;
			if (World->LineTraceSingleByChannel(Hit, Eye, Eye + Way * 60000.0, ECC_Visibility, Q)) { continue; }
			// the sky over the ground, or over the mouth of the hole, is no hole in the world
			if (Way.Z > 0.0 && (Eye.Z > -200.0 || FVector2D::Distance(FVector2D(Eye - Way * (Eye.Z / Way.Z)), FVector2D(7930.0, -3126.0)) < 4000.0)) { continue; }
			++S.Out;
			Note(TEXT("out ") + Cell(Eye, 800.0) + Cell(Way, 0.5), FString::Printf(TEXT("sees out from %s, yaw %.0f, pitch %.0f"), *Place(Eye), Way.Rotation().Yaw, Way.Rotation().Pitch));
		}
	}

	void Stop(const TCHAR* Why)
	{
		Release(Player(), true);
		FTSTicker::GetCoreTicker().RemoveTicker(S.Handle);
		S.Handle.Reset();
		UE_LOG(LogTemp, Display, TEXT("[TD wander] %s after %.0f s: went %.0f m, %d keys, %d things noticed, %d of %d looks went out of the world, %d times the picture stood still, at worst for %.0f ms"), Why, S.Clock, S.Walked / 100.0, S.Keys, S.Notes,
			S.Out, S.Rays, S.Hitches, S.Worst * 1000.0);
	}

	bool Tick(float Delta)
	{
		APlayerController* PC = Player();
		ACharacter* He = PC != nullptr ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
		if (Delta > 0.12f && S.Clock > 1.0)
		{
			++S.Hitches;
			S.Worst = FMath::Max(S.Worst, static_cast<double>(Delta));
		}
		S.Clock += FMath::Min(Delta, 0.25f);
		if (S.Clock >= S.End) { Stop(TEXT("done")); return false; }
		if (He == nullptr) { S.Down.Reset(); S.Last = FVector::ZeroVector; return true; }

		const FVector At = He->GetActorLocation();
		if (S.Last.IsZero()) { S.Last = S.BeatFrom = S.Pocket = At; S.PocketSince = S.Clock; }
		const double Step = FVector::Dist2D(At, S.Last);
		if (Step < 300.0) { S.Walked += Step; }
		S.Last = At;

		Release(PC, false);
		if (S.Clock >= S.BeatEnds)
		{
			const bool bBlocked = S.bWalks && FVector::Dist2D(At, S.BeatFrom) < 25.0;
			if (S.bWalks) { ++S.Tried; }
			Beat(PC, At, bBlocked);
		}
		if (S.Clock >= S.NextHand) { Hands(PC); }
		if (S.TurnYaw != 0.f) { PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX, IE_Axis, static_cast<float>(S.TurnYaw * Delta * S.Gain), 1)); }
		if (S.TurnPitch != 0.f) { PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseY, IE_Axis, static_cast<float>(S.TurnPitch * Delta * S.Gain), 1)); }
		S.Asked += FMath::Abs(S.TurnYaw * Delta);
		S.Got += FMath::Abs(FRotator::NormalizeAxis(PC->GetControlRotation().Yaw - S.LastYaw));
		S.LastYaw = PC->GetControlRotation().Yaw;
		if (S.Asked > 60.0)
		{
			if (S.Got > 1.0) { S.Gain = FMath::Clamp(S.Gain * FMath::Clamp(S.Asked / S.Got, 0.3, 3.0), 0.5, 400.0); }
			S.Asked = S.Got = 0.0;
		}
		if (S.Clock >= S.NextCheck) { S.NextCheck = S.Clock + 0.25; Check(PC, He, At); }
		return true;
	}

	void Command(const TArray<FString>& Args)
	{
		if (S.Handle.IsValid()) { Stop(TEXT("stopped")); }
		const double Seconds = Args.Num() > 0 ? FCString::Atod(*Args[0]) : 60.0;
		if (Seconds <= 0.0) { return; }
		S = FState();
		S.End = Seconds;
		const int32 Seed = Args.Num() > 1 ? FCString::Atoi(*Args[1]) : FMath::Rand();
		S.Dice.Initialize(Seed);
		S.Handle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&Tick));
		UE_LOG(LogTemp, Display, TEXT("[TD wander] begins, dice %d, %s"), Seed, GWorld != nullptr ? *GWorld->GetMapName() : TEXT("no level"));
	}

	FAutoConsoleCommand Wander(TEXT("TD_Wander"), TEXT("TD_Wander <seconds> [dice]: plays like somebody who does not know the game and writes down where he is stuck, falls, or sees out of the world"), FConsoleCommandWithArgsDelegate::CreateStatic(&Command));
}
