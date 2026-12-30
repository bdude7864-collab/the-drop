// THE DROP - see TDCutscene.h.
#include "Scene/TDCutscene.h"

#include "ContentStreaming.h"
#include "Animation/AnimSequenceBase.h"
#include "Camera/PlayerCameraManager.h"
#include "CineCameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/LightComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/SkyLight.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Scene/STDCutText.h"
#include "Scene/TDCutRoom.h"
#include "Sound/SoundBase.h"
#include "UI/TDGameInstance.h"

namespace
{
constexpr float CutSkipHold = 1.1f;         // s a key has to be held
constexpr float CutArriveAt = 0.5f;        // s into the black: the textures of the first picture are fetched
constexpr float CutLongestWait = 2.5f;     // s, no longer than this
constexpr float CutSensorWidth = 36.f;      // mm
const TCHAR* CutWeather = TEXT("/Game/TheDrop/Materials/MPC_TD_Weather.MPC_TD_Weather");

void Lit(AActor* Actor, bool bLit)
{
	if (Actor != nullptr)
	{
		Actor->SetActorHiddenInGame(!bLit);
	}
}

void CutCommand(const TArray<FString>& Args, UWorld* World)
{
	for (TActorIterator<ATDCutscene> It(World); It; ++It)
	{
		const bool bHold = Args.Num() > 0 && Args[0].Equals(TEXT("hold"), ESearchCase::IgnoreCase);
		const int32 At = bHold ? 1 : 0;
		It->Play(Args.Num() > At ? FCString::Atof(*Args[At]) : 0.f, bHold);
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD cut] there is no cutscene in this level"));
}
FAutoConsoleCommandWithWorldAndArgs CutCommandHook(TEXT("TD_Cut"), TEXT("TD_Cut [seconds] plays the level's cutscene, TD_Cut hold <seconds> shows one moment of it"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CutCommand));

// Power that fails: never a smooth fade. 0 to 1 of the way, with a few short returns.
float Failing(float Share, float Seed)
{
	if (Share >= 1.f)
	{
		return 1.f;
	}
	const float Back = FMath::Sin(Share * 41.f + Seed * 7.f) + FMath::Sin(Share * 67.f + Seed * 13.f);
	return FMath::Clamp(Share + (Back > 0.55f ? 0.65f : Back < -1.1f ? -0.5f : 0.f), 0.f, 1.f);
}
}

ATDCutscene::ATDCutscene()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	Camera = CreateDefaultSubobject<UCineCameraComponent>(TEXT("Camera"));
	RootComponent = Camera;
	Camera->bConstrainAspectRatio = false;
	Camera->SetMobility(EComponentMobility::Movable);
}

void ATDCutscene::BeginPlay()
{
	Super::BeginPlay();
	Lay();
	if (bPlayAtStart && Reel.Num() > 0)
	{
		TakePlayer(true);
		Wait = BlackFirst;
		Waited = 0.f;
	}
}

void ATDCutscene::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Words.IsValid() && GetWorld() != nullptr && GetWorld()->GetGameViewport() != nullptr)
	{
		GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(Words.ToSharedRef());
	}
	Words.Reset();
	Super::EndPlay(Reason);
}

float ATDCutscene::CueTime(const FTDCutCue& Cue) const
{
	float Begin = 0.f;
	if (!Cue.Shot.IsNone())
	{
		for (const FTDCutShot& S : Shots)
		{
			if (S.Name == Cue.Shot)
			{
				break;
			}
			Begin += S.Seconds;
		}
	}
	return Begin + Cue.Time;
}

void ATDCutscene::Lay()
{
	Reel.Clear();
	uint32 Seed = 11;
	for (const FTDCutShot& S : Shots)
	{
		TD::Scene::ShotSpec Spec;
		Spec.Seconds = S.Seconds;
		Spec.Hand = S.Hand;
		Spec.FadeIn = S.FadeIn;
		Spec.FadeOut = S.FadeOut;
		Spec.Seed = Seed++;
		TArray<TD::Scene::ShotKey> Keys;
		for (const FTDCutKey& K : S.Keys)
		{
			TD::Scene::ShotKey New;
			New.Time = K.Time;
			New.At = {K.At.X, K.At.Y, K.At.Z};
			New.LookAt = {K.LookAt.X, K.LookAt.Y, K.LookAt.Z};
			New.Fov = K.Fov;
			New.Roll = K.Roll;
			Keys.Add(New);
		}
		if (!Reel.Add(Spec, Keys.GetData(), Keys.Num()))
		{
			UE_LOG(LogTemp, Warning, TEXT("[TD cut] the shot %s cannot be used: %d keys, %.1f s"), *S.Name.ToString(), Keys.Num(), S.Seconds);
			Reel.Clear();
			return;
		}
	}
	Order.Reset();
	for (int32 I = 0; I < Cues.Num(); ++I)
	{
		Order.Add(I);
	}
	Order.StableSort([this](int32 A, int32 B) { return CueTime(Cues[A]) < CueTime(Cues[B]); });
	for (TActorIterator<ATDCutRoom> It(GetWorld()); It; ++It)
	{
		Room = *It;
		break;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD cut] %d shots, %.1f s, %d cues, %s"), static_cast<int32>(Reel.Num()), Reel.GetSeconds(), Cues.Num(), Room.IsValid() ? TEXT("with the room") : TEXT("no room"));
}

// Takes away what is not there in this story; again after a restart does no harm.
void ATDCutscene::Clear()
{
	if (bCleared || (NotThere.Num() > 0 && !GetWorld()->AreAlwaysLoadedLevelsLoaded()))
	{
		return;
	}
	bCleared = true;
	int32 Gone = 0;
	for (TActorIterator<AActor> It(GetWorld()); It && NotThere.Num() > 0; ++It)
	{
		if (It->GetLevel() == GetLevel() || It->GetRootComponent() == nullptr || It->IsHidden())
		{
			continue;
		}
		const FVector Middle = It->GetComponentsBoundingBox(true).GetCenter();
		if (NotThere.ContainsByPredicate([&Middle](const FBox& B) { return B.IsInsideOrOn(Middle); }))
		{
			It->SetActorHiddenInGame(true);
			It->SetActorEnableCollision(false);
			++Gone;
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD cut] %d things are not there"), Gone);
}

void ATDCutscene::TakePlayer(bool bTake)
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (PC == nullptr)
	{
		return;
	}
	if (ACharacter* Who = Cast<ACharacter>(PC->GetPawn()))
	{
		Who->SetActorHiddenInGame(bTake);
		Who->SetActorEnableCollision(!bTake);
		if (bTake)
		{
			Who->GetCharacterMovement()->DisableMovement();
		}
		TInlineComponentArray<UActorComponent*> Parts(Who);
		for (UActorComponent* Part : Parts)
		{
			// what draws prompts, breathes, steps or hangs lamps on him
			if (!Part->IsA<UCharacterMovementComponent>() && !Part->IsA<UPrimitiveComponent>())
			{
				Part->SetComponentTickEnabled(!bTake);
			}
			if (ULightComponent* Light = Cast<ULightComponent>(Part); Light != nullptr && bTake)
			{
				Light->SetVisibility(false);
			}
		}
	}
	PC->SetIgnoreMoveInput(bTake);
	PC->SetIgnoreLookInput(bTake);
	if (bTake)
	{
		PC->SetViewTarget(this);
		if (PC->PlayerCameraManager != nullptr)
		{
			PC->PlayerCameraManager->SetManualCameraFade(1.f, FLinearColor::Black, false);
		}
		if (!Words.IsValid() && GetWorld()->GetGameViewport() != nullptr)
		{
			SAssignNew(Words, STDCutText);
			GetWorld()->GetGameViewport()->AddViewportWidgetContent(Words.ToSharedRef(), 40);
		}
	}
}

void ATDCutscene::Play(float From, bool bHold)
{
	Lay();
	if (Reel.Num() == 0)
	{
		return;
	}
	TakePlayer(true);
	Sinking.Reset();
	GoingOut.Reset();
	Dimming.Reset();
	Turning.Reset();
	Clear();
	NextCue = 0;
	while (NextCue < Order.Num() && CueTime(Cues[Order[NextCue]]) < From - 0.01f)
	{
		if (Cues[Order[NextCue]].Do == ETDCut::Show)
		{
			Do(Cues[Order[NextCue]]);
		}
		++NextCue;
	}
	Wait = -1.f;
	Clock = From;
	Reel.Play(From);
	bRunning = !bHold;
	bHolding = bHold;
	bOver = false;
	bThere = bThere && From <= 0.f;
	Show(Reel.Get());
	bThere = false;
	UE_LOG(LogTemp, Display, TEXT("[TD cut] plays from %.1f s%s"), From, bHold ? TEXT(", held") : TEXT(""));
}

void ATDCutscene::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Wait >= 0.f)
	{
		Clear();
		StandBehindBlack();
		const bool bArrive = Waited < CutArriveAt && Waited + DeltaSeconds >= CutArriveAt;
		Wait -= DeltaSeconds;
		Waited += DeltaSeconds;
		if (bArrive)
		{
			// by now the streaming knows the level and where the camera stands: all of it at once, nobody sees the picture stop behind the black
			const double From = FPlatformTime::Seconds();
			const int32 Missing = IStreamingManager::Get().StreamAllResources(CutLongestWait);
			UE_LOG(LogTemp, Display, TEXT("[TD cut] the textures of the first picture took %.2f s, %d still on their way"), FPlatformTime::Seconds() - From, Missing);
		}
		if (Wait < 0.f)
		{
			const UTDGameInstance* Game = Cast<UTDGameInstance>(GetGameInstance());
			if (Game != nullptr && Game->IsWarmingUp())
			{
				Wait = 0.f;
				return;
			}
			Play(0.f, false);
		}
		return;
	}
	if (bHolding)
	{
		Show(Reel.Get());
		return;
	}
	if (!bRunning)
	{
		return;
	}
	const float Dt = FMath::Min(DeltaSeconds, 0.1f);      // a hitch does not swallow a shot
	Clock += Dt;
	SinceCut += Dt;
	while (NextCue < Order.Num() && CueTime(Cues[Order[NextCue]]) <= Clock)
	{
		Do(Cues[Order[NextCue]]);
		++NextCue;
	}
	Work(Dt);
	Reel.Tick(Dt);
	Show(Reel.Get());
	SkipKey(Dt);
	if (!Reel.IsPlaying())
	{
		End();
	}
}

// The camera stands where the film begins while it is still black, so that the textures of that place are there when it is not.
void ATDCutscene::StandBehindBlack()
{
	Reel.Play(0.f);
	TD::Scene::CameraPose First = Reel.Get();
	First.Black = 1.0;
	First.bCut = false;
	Show(First);
	bThere = true;
}

void ATDCutscene::Show(const TD::Scene::CameraPose& Pose)
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!Shots.IsValidIndex(Pose.Shot) || PC == nullptr)
	{
		return;
	}
	const FTDCutShot& S = Shots[Pose.Shot];
	FTransform At(FRotator(Pose.Pitch, Pose.Yaw, Pose.Roll), FVector(Pose.At.X, Pose.At.Y, Pose.At.Z));
	if (S.RoomShare > 0.f && Room.IsValid())
	{
		At = Room->Carry(At, S.RoomShare);
	}
	SetActorLocationAndRotation(At.GetLocation(), At.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);

	Camera->Filmback.SensorWidth = CutSensorWidth;
	Camera->Filmback.SensorHeight = CutSensorWidth * 9.f / 16.f;
	Camera->SetCurrentFocalLength(CutSensorWidth * 0.5f / FMath::Tan(FMath::DegreesToRadians(static_cast<float>(Pose.Fov) * 0.5f)));
	Camera->SetCurrentAperture(S.Aperture);
	Camera->FocusSettings.FocusMethod = ECameraFocusMethod::Manual;
	const FVector Looked = S.Keys.Num() > 0 ? S.Keys.Last().LookAt : FVector::ZeroVector;
	Camera->FocusSettings.ManualFocusDistance = S.Focus > 0.f ? S.Focus : FMath::Max(10.f, FVector::Dist(FVector(Pose.At.X, Pose.At.Y, Pose.At.Z), Looked));
	FPostProcessSettings& Look = Camera->PostProcessSettings;
	Look.bOverride_ColorGain = S.Exposure != 0.f;             // on top of the level's own exposure, whatever that is
	Look.ColorGain = FVector4(1.0, 1.0, 1.0, FMath::Pow(2.f, S.Exposure));
	// the eye does not have to get used to every new picture
	Look.bOverride_AutoExposureSpeedUp = Look.bOverride_AutoExposureSpeedDown = true;
	SinceCut = Pose.bCut ? 0.f : SinceCut;
	Look.AutoExposureSpeedUp = Look.AutoExposureSpeedDown = Clock < 1.f || SinceCut < 0.4f ? 100.f : FMath::Max(S.Eye, 0.02f);
	if (Room.IsValid())
	{
		Room->bHeard = S.RoomShare > 0.f;
	}
	if (PC->GetViewTarget() != this)
	{
		PC->SetViewTarget(this);
	}
	if (PC->PlayerCameraManager != nullptr)
	{
		PC->PlayerCameraManager->SetManualCameraFade(S.bBlack ? 1.f : static_cast<float>(Pose.Black), FLinearColor::Black, false);
		if (Pose.bCut && !bThere)
		{
			PC->PlayerCameraManager->SetGameCameraCutThisFrame();
		}
	}
	if (Pose.bCut)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD cut] %.1f s: %s"), Clock, *S.Name.ToString());
	}
}

void ATDCutscene::Do(const FTDCutCue& Cue)
{
	UWorld* World = GetWorld();
	TArray<AActor*> Meant;
	if (!Cue.Tag.IsNone())
	{
		UGameplayStatics::GetAllActorsWithTag(this, Cue.Tag, Meant);
	}
	switch (Cue.Do)
	{
	case ETDCut::Animate:
		for (AActor* A : Meant)
		{
			TInlineComponentArray<USkeletalMeshComponent*> Bodies(A);
			for (USkeletalMeshComponent* Body : Bodies)
			{
				if (UAnimationAsset* Move = Cue.Asset != nullptr ? Cast<UAnimationAsset>(Cue.Asset) : Body->AnimationData.AnimToPlay.Get())
				{
					Body->PlayAnimation(Move, false);
					Body->SetPlayRate(Cue.Amount > 0.f ? Cue.Amount : 1.f);
				}
			}
		}
		break;
	case ETDCut::Sink:
		for (AActor* A : Meant)
		{
			Sinking.Add({A, A->GetActorTransform(), Cue.Amount, FRotator(Cue.Where.X, Cue.Where.Y, Cue.Where.Z), FMath::Max(Cue.Seconds, 0.1f), 0.f});
		}
		break;
	case ETDCut::LampsOut:
	{
		float Farthest = 1.f;
		for (const AActor* A : Meant)
		{
			Farthest = FMath::Max(Farthest, static_cast<float>(FVector::Dist2D(A->GetActorLocation(), Cue.Where)));
		}
		for (AActor* A : Meant)
		{
			const float Share = static_cast<float>(FVector::Dist2D(A->GetActorLocation(), Cue.Where)) / Farthest;
			GoingOut.Add({A, Share * Cue.Seconds + FMath::FRandRange(0.f, 0.35f), FMath::FRandRange(0.25f, 0.7f), FMath::FRand() * 10.f});
		}
		break;
	}
	case ETDCut::Lights:
		for (AActor* A : Meant)
		{
			TInlineComponentArray<ULightComponent*> Lamps(A);
			for (ULightComponent* Light : Lamps)
			{
				Dimming.Add({Light, nullptr, Light->Intensity, Light->Intensity * Cue.Amount, FMath::Max(Cue.Seconds, 0.05f), 0.f, FMath::FRand() * 10.f});
			}
		}
		break;
	case ETDCut::Glow:
		for (AActor* A : Meant)
		{
			const float Seed = FMath::FRand() * 10.f;
			TInlineComponentArray<UMeshComponent*> Parts(A);
			for (UMeshComponent* M : Parts)
			{
				for (int32 I = 0; I < M->GetNumMaterials(); ++I)
				{
					if (UMaterialInstanceDynamic* Mat = M->CreateDynamicMaterialInstance(I))
					{
						float Was = 1.f;
						Mat->GetScalarParameterValue(TEXT("Glow"), Was);
						Dimming.Add({nullptr, Mat, Was, Cue.Amount, FMath::Max(Cue.Seconds, 0.05f), 0.f, Seed});
					}
				}
			}
		}
		break;
	case ETDCut::Blackout:
	case ETDCut::Weather:
		if (UMaterialParameterCollection* Weather = LoadObject<UMaterialParameterCollection>(nullptr, CutWeather))
		{
			FTurning T;
			T.bFails = Cue.Do == ETDCut::Blackout;
			T.Name = T.bFails ? FName(TEXT("Blackout")) : Cue.Tag;
			World->GetParameterCollectionInstance(Weather)->GetScalarParameterValue(T.Name, T.From);
			T.To = Cue.Amount;
			T.Seconds = FMath::Max(Cue.Seconds, 0.01f);
			Turning.RemoveAll([&T](const FTurning& Old) { return Old.Name == T.Name; });
			Turning.Add(T);
		}
		break;
	case ETDCut::Haze:
		if (Fogs.Num() == 0)
		{
			for (TActorIterator<AExponentialHeightFog> It(World); It; ++It)
			{
				if (UExponentialHeightFogComponent* Fog = It->GetComponent())
				{
					Fogs.Add({Fog, Fog->FogDensity});
				}
			}
		}
		HazeFrom = HazeNow;
		HazeTo = FMath::Max(Cue.Amount, 0.f);
		HazeSeconds = FMath::Max(Cue.Seconds, 0.01f);
		HazeAge = 0.f;
		break;
	case ETDCut::Sky:
		if (Skies.Num() == 0)
		{
			for (TActorIterator<ASkyLight> It(World); It; ++It)
			{
				if (USkyLightComponent* Light = It->GetLightComponent())
				{
					Skies.Add({Light, Light->Intensity});
				}
			}
		}
		for (const FSkyShine& S : Skies)
		{
			if (USkyLightComponent* Light = S.Light.Get())
			{
				Light->SetIntensity(S.Usual * FMath::Max(Cue.Amount, 0.f));
			}
		}
		break;
	case ETDCut::Show:
		for (AActor* A : Meant)
		{
			A->SetActorHiddenInGame(Cue.Amount <= 0.f);
		}
		break;
	case ETDCut::Sound:
		if (USoundBase* Sound = Cast<USoundBase>(Cue.Asset))
		{
			UAudioComponent* C = Cue.Where.IsZero() ? UGameplayStatics::CreateSound2D(this, Sound, FMath::Max(Cue.Amount, 0.01f))
				: UGameplayStatics::SpawnSoundAtLocation(this, Sound, Cue.Where, FRotator::ZeroRotator, FMath::Max(Cue.Amount, 0.01f));
			if (C != nullptr)
			{
				if (Cue.Seconds > 0.f)
				{
					C->FadeIn(Cue.Seconds, 1.f);
				}
				else if (!C->IsPlaying())
				{
					C->Play();
				}
				Playing.Add(C);
				PlayingTags.Add(Cue.Tag);
			}
		}
		break;
	case ETDCut::Hush:
		for (int32 I = 0; I < Playing.Num(); ++I)
		{
			if (Playing[I] != nullptr && (Cue.Tag.IsNone() || PlayingTags[I] == Cue.Tag))
			{
				Playing[I]->FadeOut(FMath::Max(Cue.Seconds, 0.05f), 0.f);
			}
		}
		break;
	case ETDCut::Jolt:
		Reel.Jolt(Cue.Amount, Cue.Seconds);
		break;
	case ETDCut::Words:
		if (Words.IsValid())
		{
			Words->Say(Cue.Text, Cue.Seconds);
		}
		break;
	case ETDCut::RoomTilt:
		if (Room.IsValid())
		{
			Room->Tilt(Cue.Amount, Cue.Seconds, Cue.Where.X > 0.0);
		}
		break;
	case ETDCut::RoomLoose:
		if (Room.IsValid())
		{
			Room->SetLoose();
		}
		break;
	case ETDCut::RoomShake:
		if (Room.IsValid())
		{
			Room->Tremble(Cue.Amount, Cue.Seconds);
		}
		break;
	case ETDCut::RoomDark:
		if (Room.IsValid())
		{
			Room->GoDark(Cue.Seconds);
		}
		break;
	default:
		break;
	}
}

// What goes on over several frames.
void ATDCutscene::Work(float DeltaSeconds)
{
	for (int32 I = Sinking.Num() - 1; I >= 0; --I)
	{
		FSinking& S = Sinking[I];
		S.Age += DeltaSeconds;
		const float U = FMath::Min(S.Age / S.Seconds, 1.f);
		const float Far = U * U * (1.f + 0.12f * FMath::Sin(9.f * U));      // it sticks, and goes on
		if (AActor* A = S.Actor.Get())
		{
			A->SetActorLocationAndRotation(S.From.GetLocation() - FVector(0.f, 0.f, S.Down * Far), S.From.GetRotation() * (S.Lean * (U * FMath::Sqrt(U))).Quaternion());
		}
		if (U >= 1.f)
		{
			Sinking.RemoveAtSwap(I);
		}
	}
	for (int32 I = GoingOut.Num() - 1; I >= 0; --I)
	{
		FGoingOut& G = GoingOut[I];
		const float Before = G.At;
		G.At -= DeltaSeconds;
		if (G.At > 0.f)
		{
			continue;
		}
		if (-G.At >= G.Flicker)
		{
			Lit(G.Actor.Get(), false);
			GoingOut.RemoveAtSwap(I);
		}
		else
		{
			Lit(G.Actor.Get(), Before > 0.f ? false : FMath::Sin((G.Seed - G.At) * 38.f) + FMath::Sin((G.Seed - G.At) * 61.f) > 0.2f);
		}
	}
	for (int32 I = Dimming.Num() - 1; I >= 0; --I)
	{
		FDimming& D = Dimming[I];
		D.Age += DeltaSeconds;
		const float U = FMath::Min(D.Age / D.Seconds, 1.f);
		if (ULightComponent* Light = D.Light.Get())
		{
			Light->SetIntensity(FMath::Lerp(D.From, D.To, Failing(U, D.Seed)));
		}
		if (UMaterialInstanceDynamic* Mat = D.Mat.Get())
		{
			Mat->SetScalarParameterValue(TEXT("Glow"), FMath::Lerp(D.From, D.To, Failing(U, D.Seed)));
		}
		if (U >= 1.f)
		{
			Dimming.RemoveAtSwap(I);
		}
	}
	if (HazeAge >= 0.f)
	{
		HazeAge += DeltaSeconds;
		const float U = FMath::Min(HazeAge / HazeSeconds, 1.f);
		HazeNow = FMath::Lerp(HazeFrom, HazeTo, U);
		for (const FFog& F : Fogs)
		{
			if (UExponentialHeightFogComponent* Fog = F.Fog.Get())
			{
				Fog->SetFogDensity(F.Usual * HazeNow);
			}
		}
		HazeAge = U >= 1.f ? -1.f : HazeAge;
	}
	UMaterialParameterCollection* Weather = Turning.Num() > 0 ? LoadObject<UMaterialParameterCollection>(nullptr, CutWeather) : nullptr;
	for (int32 I = Turning.Num() - 1; I >= 0 && Weather != nullptr; --I)
	{
		FTurning& T = Turning[I];
		T.Age += DeltaSeconds;
		const float U = FMath::Min(T.Age / T.Seconds, 1.f);
		GetWorld()->GetParameterCollectionInstance(Weather)->SetScalarParameterValue(T.Name, FMath::Lerp(T.From, T.To, T.bFails ? Failing(U, 3.f) : U));
		if (U >= 1.f)
		{
			Turning.RemoveAtSwap(I);
		}
	}
}

void ATDCutscene::SkipKey(float DeltaSeconds)
{
	const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (PC == nullptr || !Words.IsValid())
	{
		return;
	}
	const bool bDown = PC->IsInputKeyDown(EKeys::E) || PC->IsInputKeyDown(EKeys::SpaceBar) || PC->IsInputKeyDown(EKeys::Enter) || PC->IsInputKeyDown(EKeys::Escape)
		|| PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Bottom);
	Skip = bDown ? Skip + DeltaSeconds : FMath::Max(0.f, Skip - 2.f * DeltaSeconds);
	SkipShown = bDown ? 2.f : FMath::Max(0.f, SkipShown - DeltaSeconds);
	Words->SetSkip(SkipShown > 0.f, FMath::Clamp(Skip / CutSkipHold, 0.f, 1.f));
	if (Skip >= CutSkipHold)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD cut] skipped at %.1f s"), Clock);
		End();
	}
}

void ATDCutscene::End()
{
	if (bOver)
	{
		return;
	}
	bOver = true;
	bRunning = false;
	Reel.Stop();
	for (UAudioComponent* C : Playing)
	{
		if (C != nullptr)
		{
			C->FadeOut(1.2f, 0.f);
		}
	}
	if (Words.IsValid())
	{
		Words->SetSkip(false, 0.f);
	}
	const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (PC != nullptr && PC->PlayerCameraManager != nullptr)
	{
		PC->PlayerCameraManager->SetManualCameraFade(1.f, FLinearColor::Black, false);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD cut] over, then: %s"), ThenOpen.IsEmpty() ? TEXT("nothing") : *ThenOpen);
	if (!ThenOpen.IsEmpty())
	{
		if (UTDGameInstance* Game = Cast<UTDGameInstance>(GetGameInstance()))
		{
			// it is black already; and in a small build, in which nothing comes after the film, it must not stay so
			if (!Game->TravelTo(ThenOpen, 0.01f)) { Game->TD_End(); }
		}
	}
}
