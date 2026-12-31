// THE DROP - game instance and loading screen. See TDGameInstance.h.
#include "UI/TDGameInstance.h"

#include "Scene/TDCutscene.h"
#include "UI/STDLoadingScreen.h"
#include "UI/STDEndCard.h"
#include "UI/STDHomeScreen.h"
#include "UI/STDPauseMenu.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Inventory/TDCraftingComponent.h"
#include "Inventory/TDWorkbenchActor.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Papers/TDPaperJournalComponent.h"
#include "Papers/TDPaperTypes.h"
#include "Settings/TDQuality.h"
#include "Settings/TDSettings.h"
#include "UnrealClient.h"
#include "UI/TDProgressSave.h"
#include "Styling/CoreStyle.h"
#include "UI/TDFonts.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#include "Misc/ConfigCacheIni.h"
#include "Body/TDTiredComponent.h"
#include "Camp/TDCamp.h"
#include "Sound/AmbientSound.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Interaction/TDInteractionComponent.h"
#include "Mission/TDMissionRow.h"
#include "Mission/TDPerson.h"
#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Playtest/TDPlaytestLogComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Engine/AssetManager.h"
#include "Engine/DataTable.h"
#include "Engine/Texture2D.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Misc/PackageName.h"
#include "MoviePlayer.h"
#include "UObject/UObjectGlobals.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#include "TextureCompiler.h"
#endif
#include "EngineUtils.h"
#include "Engine/LevelStreaming.h"
#include "Engine/World.h"
#include "TimerManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Engine/PostProcessVolume.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"

UTDGameInstance::UTDGameInstance()
{
	DefaultImage = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(TEXT("/Game/TheDrop/UI/Loading/T_TD_Loading_Drone.T_TD_Loading_Drone")));

	FTDLoadingSpot Court;
	Court.Map = TEXT("L_HalloranCourt");
	Court.Place = TEXT("HALLORAN COURT");
	Court.Depth = TEXT("SURFACE  ·  0 M");
	Court.DepthMetres = 0.f;
	Court.Image = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(TEXT("/Game/TheDrop/UI/Loading/T_TD_Loading_Street.T_TD_Loading_Street")));
	Spots.Add(Court);

	FTDLoadingSpot Lab;
	Lab.Map = TEXT("L_M0_RopeLab");
	Lab.Place = TEXT("ROPE LAB");
	Lab.Depth = TEXT("TRAINING TOWER  ·  50 M");
	Lab.Image = DefaultImage;
	Spots.Add(Lab);

	// the missions (Mission/TDMissionRow)
	FTDLoadingSpot Bridge;
	Bridge.Map = TEXT("L_M1_Graybridge");
	Bridge.Place = TEXT("GRAYBRIDGE");
	Bridge.Depth = TEXT("UNDER THE ROAD BRIDGE  \u00B7  30 M UP");
	Bridge.bNoPicture = true;
	Spots.Add(Bridge);

	// the cutscene between the missions 1.1 and 1.2
	FTDLoadingSpot Collapse;
	Collapse.Map = TEXT("L_C_Collapse");
	Collapse.Place = TEXT("LOW BANK");
	Collapse.Depth = TEXT("HALLORAN ROAD  \u00B7  A MINUTE EARLIER");
	Collapse.bNoPicture = true;
	Spots.Add(Collapse);

	FTDLoadingSpot Edge;
	Edge.Map = TEXT("L_M1_TheEdge");
	Edge.Place = TEXT("HALLORAN ROAD");
	Edge.Depth = TEXT("THE EDGE  \u00B7  0 M");
	Edge.Image = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(TEXT("/Game/TheDrop/UI/Loading/T_TD_Loading_Road.T_TD_Loading_Road")));
	Spots.Add(Edge);

	FTDLoadingSpot Hanging;
	Hanging.Map = TEXT("L_M1_TheCourt");
	Hanging.Place = TEXT("HALLORAN COURT");
	Hanging.Depth = TEXT("OVER THE EDGE  \u00B7  0 M");
	Hanging.Image = DefaultImage;
	Spots.Add(Hanging);

	FTDLoadingSpot Bus;
	Bus.Map = TEXT("L_M1_Bus41");
	Bus.Place = TEXT("BUS 41");
	Bus.Depth = TEXT("ON THE RUBBLE  \u00B7  57 M");
	Bus.DepthMetres = 57.f;
	Bus.bNoPicture = true;
	Spots.Add(Bus);

	FTDLoadingSpot DeadAir;
	DeadAir.Map = TEXT("L_M1_DeadAir");
	DeadAir.Place = TEXT("DEAD AIR");
	DeadAir.Depth = TEXT("WHERE THE BUS WAS  \u00B7  57 M");
	DeadAir.DepthMetres = 57.f;
	DeadAir.bNoPicture = true;
	Spots.Add(DeadAir);

	FTDLoadingSpot Aftershock;
	Aftershock.Map = TEXT("L_M1_Aftershock");
	Aftershock.Place = TEXT("AFTERSHOCK");
	Aftershock.Depth = TEXT("HALLORAN COURT  \u00B7  STREET LEVEL");
	Aftershock.DepthMetres = 0.f;
	Aftershock.bNoPicture = true;
	Spots.Add(Aftershock);

	FTDLoadingSpot Shop;
	Shop.Map = TEXT("L_M1_CornerShop");
	Shop.Place = TEXT("THE CORNER SHOP");
	Shop.Depth = TEXT("DALTON STREET, OR SOME OF IT  \u00B7  90 M");
	Shop.DepthMetres = 90.f;
	Shop.bNoPicture = true;
	Spots.Add(Shop);

	FTDLoadingSpot Cordon;
	Cordon.Map = TEXT("L_M1_Cordon");
	Cordon.Place = TEXT("CORDON");
	Cordon.Depth = TEXT("HALLORAN ROAD  \u00B7  THREE MORNINGS LATER");
	Cordon.bNoPicture = true;
	Spots.Add(Cordon);

	FTDLoadingSpot Permit;
	Permit.Map = TEXT("L_M2_Permit");
	Permit.Place = TEXT("KEEL STREET");
	Permit.Depth = TEXT("MULTI-STOREY CAR PARK  \u00B7  DECK C");
	Permit.bNoPicture = true;
	Spots.Add(Permit);

	FTDLoadingSpot Below;
	Below.Map = TEXT("L_M2_StreetBelow");
	Below.Place = TEXT("DALTON STREET");
	Below.Depth = TEXT("THE NEXT MORNING  \u00B7  90 M");
	Below.bNoPicture = true;
	Spots.Add(Below);

	FTDLoadingSpot Under;
	Under.Map = TEXT("L_M2_UnderPavement");
	Under.Place = TEXT("DALTON STREET");
	Under.Depth = TEXT("HALF PAST SIX  \u00B7  90 M");
	Under.bNoPicture = true;
	Spots.Add(Under);

	FTDLoadingSpot LowBank;
	LowBank.Map = TEXT("L_M2_OldLowBank");
	LowBank.Place = TEXT("LOW BANK ROW");
	LowBank.Depth = TEXT("ON NO MAP SINCE 1894  \u00B7  108 M");
	LowBank.bNoPicture = true;
	Spots.Add(LowBank);

	FTDLoadingSpot BadAir;
	BadAir.Map = TEXT("L_M2_BadAir");
	BadAir.Place = TEXT("LOW BANK MINE");
	BadAir.Depth = TEXT("THE GLASS IS FALLING  \u00B7  111 M");
	BadAir.bNoPicture = true;
	Spots.Add(BadAir);

	FTDLoadingSpot Pulse;
	Pulse.Map = TEXT("L_M2_FloodPulse");
	Pulse.Place = TEXT("LOW BANK MINE");
	Pulse.Depth = TEXT("NUMBER THREE LEVEL  \u00B7  181 M");
	Pulse.bNoPicture = true;
	Spots.Add(Pulse);

	// Real single-rope technique. Every one of these is something the game makes you do.
	Tips = {
		TEXT("Tie a stopper knot in the end of every rope. Nobody abseils off the end on purpose."),
		TEXT("A rebelay keeps the rope off a rub point. Leave a small loop of slack above the knot."),
		TEXT("A loaded descender won't come off the rope. Stand on something before you unclip."),
		TEXT("Edges cut ropes. A deviation pulls the rope clear of one without a knot."),
		TEXT("Hang still before you rig. Your cowstail goes into the bolt before anything else."),
		TEXT("Lock off your descender before you take your brake hand off the rope."),
		TEXT("Check every anchor before you trust it with your weight."),
		TEXT("Screw every gate shut. A karabiner that is open is not a karabiner."),
		TEXT("Most accidents happen on the way out, when you are cold, wet and tired."),
	};
	DeepTips = {
		TEXT("Red light doesn't wake them. White light does. Your lamp has both."),
		TEXT("A shot is a flash of white light. Every Glim in the passage saw it."),
		TEXT("Looters listen for footsteps. Walk on rock, not on scree."),
		TEXT("Cloth and alcohol make a lure. Throw it where you aren't."),
		TEXT("Batteries are weight and weight is speed. Carry what the next pitch needs."),
		TEXT("The water comes up in pulses. When it goes quiet, climb."),
		TEXT("Read everything. The people who came down before you left more than litter."),
	};

	auto Card = [](const TCHAR* Id, const TCHAR* Kicker, const TCHAR* Caption, const TCHAR* Texture, bool bAfterGlim)
	{
		FTDLoadingCard C;
		C.Id = Id;
		C.Kicker = Kicker;
		C.Caption = Caption;
		C.Image = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(FString::Printf(TEXT("/Game/TheDrop/UI/Loading/%s.%s"), Texture, Texture)));
		C.bAfterGlim = bAfterGlim;
		return C;
	};
	Evidence = {
		Card(TEXT("Courier"), TEXT("EVIDENCE  \u00B7  THE GRAYBRIDGE COURIER"),
			TEXT("The day the wells started, three years ago. Pinned up behind the counter at Okafor's Corner Shop."),
			TEXT("T_TD_Loading_Ev_Courier"), false),
		Card(TEXT("Report1894"), TEXT("EVIDENCE  \u00B7  MINE INSPECTOR'S REPORT, 1894"),
			TEXT("Hollis told them the water was falling and the village wasn't safe. Mine office, Old Low Bank."),
			TEXT("T_TD_Loading_Ev_Report1894"), false),
		Card(TEXT("LenaNotes"), TEXT("EVIDENCE  \u00B7  LENA WARD'S FIELD NOTEBOOK"),
			TEXT("Sealed in a bag and wedged in a crack above the river."),
			TEXT("T_TD_Loading_Ev_LenaNotes"), false),
		Card(TEXT("CarrickMemo"), TEXT("EVIDENCE  \u00B7  CARRICK DEVELOPMENT, INTERNAL"),
			TEXT("Leaked to Hana Lee at WGBR 9 News."),
			TEXT("T_TD_Loading_Ev_CarrickMemo"), false),
		Card(TEXT("Diary1893"), TEXT("EVIDENCE  \u00B7  A MINER'S DIARY, 1893"),
			TEXT("Found under a pew in the miners' chapel, Old Low Bank."),
			TEXT("T_TD_Loading_Ev_Diary1893"), true),
	};
	Glimpses = {
		Card(TEXT("GlimDark"), TEXT("DOUSE YOUR GLIM"),
			TEXT("If it's glowing, it's close. Lamp off or to red, and keep still."),
			TEXT("T_TD_Loading_Glimpse_Dark"), true),
		Card(TEXT("GlimRed"), TEXT("DOUSE YOUR GLIM"),
			TEXT("Glims can't see red light. On red, you can pass one at arm's length."),
			TEXT("T_TD_Loading_Glimpse_Red"), true),
		Card(TEXT("GlimWhite"), TEXT("DOUSE YOUR GLIM"),
			TEXT("A white lamp carries a long way down here, and they come to it."),
			TEXT("T_TD_Loading_Glimpse_White"), true),
	};
}

namespace
{
	class FTDPauseInputProcessor : public IInputProcessor
	{
	public:
		explicit FTDPauseInputProcessor(UTDGameInstance* InOwner) : Owner(InOwner) {}

		virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}

		virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& InKeyEvent) override
		{
			UTDGameInstance* GI = Owner.Get();
			if (GI == nullptr || InKeyEvent.IsRepeat())
			{
				return false;
			}
			const FKey Key = InKeyEvent.GetKey();
			if (Key == EKeys::Tilde || Key == EKeys::F10)
			{
				return false;
			}
			if (GI->IsPauseOpen())
			{
				GI->PressPauseKey(Key);
				return true;
			}
			if (Key == EKeys::Escape || Key == EKeys::Gamepad_Special_Right)
			{
				if (GI->CanOpenPauseFromInput())
				{
					GI->OpenPauseMenu();
					return true;
				}
				return false;
			}
			return false;
		}

	private:
		TWeakObjectPtr<UTDGameInstance> Owner;
	};
}

void UTDGameInstance::Init()
{
	Super::Init();
	LoadProgress();
	FTDSettings::Startup();
	if (!IsRunningDedicatedServer() && FSlateApplication::IsInitialized())
	{
		PauseInputProcessor = MakeShared<FTDPauseInputProcessor>(this);
		FSlateApplication::Get().RegisterInputPreProcessor(PauseInputProcessor, 0);
	}
	PreLoadHandle = FCoreUObjectDelegates::PreLoadMap.AddUObject(this, &UTDGameInstance::BeginLoadingScreen);
	PostLoadHandle = FCoreUObjectDelegates::PostLoadMapWithWorld.AddUObject(this, &UTDGameInstance::EndLoadingScreen);
	// The home screen comes up once the first map has loaded and the player is in it (not in Play-in-Editor, where
	// TD_Home shows it; -TDNoHome skips it for scripted tests).
	bHomeWanted = !IsRunningDedicatedServer() && !GIsEditor && !FParse::Param(FCommandLine::Get(), TEXT("TDNoHome"));
	HomeTicker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UTDGameInstance::TickHome));
	if (bHomeWanted && !HomeEliHuman.IsNull())
	{
		// he comes in along with the first map, not as a stutter after it
		const TArray<FSoftObjectPath> Paths = {HomeEliHuman, HomeEliKit, HomeEliHelmet, HomeEliIdle};
		HomeEliLoading = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths, FStreamableDelegate());
	}
}

void UTDGameInstance::Shutdown()
{
	if (PauseInputProcessor.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(PauseInputProcessor);
	}
	PauseInputProcessor.Reset();
	if (Pause.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Pause.ToSharedRef());
	}
	Pause.Reset();
	StopRainSound();
	FTDSettings::Shutdown();
	FTSTicker::GetCoreTicker().RemoveTicker(HomeTicker);
	if (Home.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Home.ToSharedRef());
	}
	Home.Reset();
	FCoreUObjectDelegates::PreLoadMap.Remove(PreLoadHandle);
	FCoreUObjectDelegates::PostLoadMapWithWorld.Remove(PostLoadHandle);
	Super::Shutdown();
}

// ------------------------------------------------------------------ home screen
void UTDGameInstance::TD_Home()
{
	bHomeWanted = true;
}

void UTDGameInstance::TD_HomeFish()
{
	if (Home.IsValid())
	{
		Home->PokeFish();
	}
	else
	{
		UE_LOG(LogTemp, Display, TEXT("[TD home] no home screen up: TD_Home first"));
	}
}

void UTDGameInstance::TD_HomeKey(const FString& Key)
{
	if (!Home.IsValid())
	{
		UE_LOG(LogTemp, Display, TEXT("[TD home] no home screen up: TD_Home first"));
		return;
	}
	if (Key.Equals(TEXT("page0"), ESearchCase::IgnoreCase) || Key.Equals(TEXT("tab0"), ESearchCase::IgnoreCase))
	{
		Home->OpenSettingsPage(0);
		UE_LOG(LogTemp, Display, TEXT("[TD home] opened settings page 0"));
		return;
	}
	if (Key.Equals(TEXT("page1"), ESearchCase::IgnoreCase) || Key.Equals(TEXT("tab1"), ESearchCase::IgnoreCase))
	{
		Home->OpenSettingsPage(1);
		UE_LOG(LogTemp, Display, TEXT("[TD home] opened settings page 1"));
		return;
	}
	if (Key.Equals(TEXT("page2"), ESearchCase::IgnoreCase) || Key.Equals(TEXT("tab2"), ESearchCase::IgnoreCase))
	{
		Home->OpenSettingsPage(2);
		UE_LOG(LogTemp, Display, TEXT("[TD home] opened settings page 2"));
		return;
	}
	const FKey Pressed = Key.Equals(TEXT("up"), ESearchCase::IgnoreCase) ? EKeys::Up
		: Key.Equals(TEXT("down"), ESearchCase::IgnoreCase) ? EKeys::Down
		: Key.Equals(TEXT("left"), ESearchCase::IgnoreCase) ? EKeys::Left
		: Key.Equals(TEXT("right"), ESearchCase::IgnoreCase) ? EKeys::Right
		: Key.Equals(TEXT("q"), ESearchCase::IgnoreCase) ? EKeys::Q
		: Key.Equals(TEXT("e"), ESearchCase::IgnoreCase) ? EKeys::E
		: Key.Equals(TEXT("tab"), ESearchCase::IgnoreCase) ? EKeys::Tab
		: Key.Equals(TEXT("back"), ESearchCase::IgnoreCase) ? EKeys::BackSpace
		: Key.Equals(TEXT("esc"), ESearchCase::IgnoreCase) ? EKeys::Escape
		: Key.Equals(TEXT("pad"), ESearchCase::IgnoreCase) ? EKeys::Gamepad_FaceButton_Bottom      // the A button: from here on a pad is used
		: EKeys::Enter;
	ATDRopeTestHarness::NotePressed(Pressed);
	Home->Press(Pressed);
	UE_LOG(LogTemp, Display, TEXT("[TD home] pressed %s"), *Pressed.ToString());
}

void UTDGameInstance::TD_HomeStage(float X, float Y, float Z, float Pitch, float Yaw, float Fov, float EliX, float EliY, float EliYaw)
{
	HomeCameraLocation = FVector(X, Y, Z);
	HomeCameraRotation = FRotator(Pitch, Yaw, 0.f);
	HomeCameraFov = FMath::Clamp(Fov, 10.f, 120.f);
	HomeEliLocation = FVector(EliX, EliY, HomeEliLocation.Z);
	HomeEliYaw = EliYaw;
	UE_LOG(LogTemp, Display, TEXT("[TD home] stage: camera %s %s, %.0f degrees, Eli %s yaw %.0f"), *HomeCameraLocation.ToString(), *HomeCameraRotation.ToString(),
		HomeCameraFov, *HomeEliLocation.ToString(), HomeEliYaw);
	if (Home.IsValid())
	{
		PlaceHomeCamera();
	}
	else
	{
		bHomeWanted = true;
	}
}

void UTDGameInstance::HomeFish()
{
	USoundBase* Sound = Cast<USoundBase>(HomeFishSound.TryLoad());
	if (Sound != nullptr)
	{
		UGameplayStatics::PlaySound2D(GetWorld(), Sound, 1.f);
		UE_LOG(LogTemp, Display, TEXT("[TD home] the fish: played %s"), *Sound->GetName());
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD home] the fish has no sound (%s): run unreal/Python/td_ue_home.py"), *HomeFishSound.ToString());
	}
}

bool UTDGameInstance::TickHome(float DeltaTime)
{
	TickWarmUp();
	if (RealLater.Num() > 0)
	{
		const double Now = FPlatformTime::Seconds();
		for (int32 I = 0; I < RealLater.Num(); )
		{
			if (Now >= RealLater[I].RunAt)
			{
				const FString Cmd = RealLater[I].Command;
				RealLater.RemoveAt(I);
				if (APlayerController* LocalPC = GetFirstLocalPlayerController())
				{
					LocalPC->ConsoleCommand(Cmd);
				}
				else if (GEngine != nullptr)
				{
					GEngine->Exec(GetWorld(), *Cmd);
				}
			}
			else
			{
				++I;
			}
		}
	}

	TickWeather(DeltaTime);
	UWorld* World = GetWorld();
	APlayerController* PC = World != nullptr ? World->GetFirstPlayerController() : nullptr;
	APawn* CurPawn = PC != nullptr ? PC->GetPawn() : nullptr;
	if (PC != nullptr && (SettingsAppliedPC.Get() != PC || SettingsAppliedPawn.Get() != CurPawn))
	{
		SettingsAppliedPC = PC;
		SettingsAppliedPawn = CurPawn;
		FTDSettings::ApplyToPlayer(PC);
	}
	if (bWakeAtCampOnLoad && World != nullptr && World->HasBegunPlay() && CurPawn != nullptr && !bShowing)
	{
		bWakeAtCampOnLoad = false;
		WakeAtCamp(CurPawn);
	}
	if (bHomeWanted && !Home.IsValid())
	{
		if (World != nullptr && World->HasBegunPlay() && PC != nullptr && PC->GetPawn() != nullptr && !bShowing && !bTravelling
			&& !GetMoviePlayer()->IsMovieCurrentlyPlaying() && GEngine != nullptr && GEngine->GameViewport != nullptr)
		{
			ShowHomeScreen();
		}
		return true;
	}
	ACameraActor* Cam = HomeCamera.Get();
	if (Cam == nullptr)
	{
		return true;
	}
	HomeTime += DeltaTime;
	ATDPerson* Eli = HomeEli.Get();
	if (Home.IsValid())
	{
		// a slow drift, as if the camera were held by someone standing very still
		const double T = HomeTime;
		const FVector Drift(FMath::Sin(T * 0.061) * 170.0, FMath::Sin(T * 0.047 + 1.3) * 110.0, FMath::Sin(T * 0.037 + 0.4) * 30.0);
		const double Turn = FMath::Sqrt(FMath::Clamp(static_cast<double>(HomeCameraDrift), 0.0, 1.0));
		Cam->SetActorLocation(HomeCameraLocation + Drift * HomeCameraDrift);
		Cam->SetActorRotation(HomeCameraRotation + FRotator(FMath::Sin(T * 0.053) * 0.6, FMath::Sin(T * 0.041 + 2.0) * 0.9, 0.0) * Turn);
		if (Eli != nullptr)
		{
			const FVector Face = Eli->GetActorLocation() + FVector(0.0, 0.0, 78.0);
			Cam->GetCameraComponent()->PostProcessSettings.DepthOfFieldFocalDistance =
				static_cast<float>(FMath::Max((Face - Cam->GetActorLocation()) | Cam->GetActorForwardVector(), 50.0));
		}
	}
	else if (HomeCameraKillAt >= 0.0 && HomeTime > HomeCameraKillAt)
	{
		EndHomeCamera();
	}
	else
	{
		if (Eli != nullptr && PC != nullptr && PC->PlayerCameraManager != nullptr
			&& FVector::Dist2D(PC->PlayerCameraManager->GetCameraLocation(), Eli->GetActorLocation()) < 70.0)
		{
			Eli->SetActorHiddenInGame(true);          // the camera flies past him, never through him
		}
		if (HomeCameraKillAt >= 0.0 && HomeTime > HomeCameraKillAt - 0.5 && HomeHiddenPawn.IsValid())
		{
			HomeHiddenPawn->SetActorHiddenInGame(false);   // the camera has arrived in his eyes: the hands belong to it again
			HomeHiddenPawn.Reset();
		}
	}
	return true;
}

void UTDGameInstance::EndHomeCamera()
{
	if (ACameraActor* Cam = HomeCamera.Get())
	{
		Cam->Destroy();
	}
	if (ATDPerson* Eli = HomeEli.Get())
	{
		Eli->Destroy();
	}
	if (APawn* Pawn = HomeHiddenPawn.Get())
	{
		Pawn->SetActorHiddenInGame(false);
	}
	HomeCamera.Reset();
	HomeEli.Reset();
	HomeHiddenPawn.Reset();
	HomeCameraKillAt = -1.0;
}

void UTDGameInstance::PlaceHomeCamera()
{
	EndHomeCamera();
	UWorld* World = GetWorld();
	APlayerController* PC = World->GetFirstPlayerController();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	ACameraActor* Cam = World->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), HomeCameraLocation, HomeCameraRotation, Params);
	if (Cam != nullptr)
	{
		Cam->GetCameraComponent()->SetFieldOfView(HomeCameraFov);
		Cam->GetCameraComponent()->SetConstraintAspectRatio(false);
		if (HomeCameraFstop > 0.f)
		{
			FPostProcessSettings& Lens = Cam->GetCameraComponent()->PostProcessSettings;
			Lens.bOverride_DepthOfFieldFocalDistance = true;
			Lens.bOverride_DepthOfFieldFstop = true;
			Lens.bOverride_DepthOfFieldSensorWidth = true;
			Lens.DepthOfFieldFocalDistance = 100000.f;
			Lens.DepthOfFieldFstop = HomeCameraFstop;
			Lens.DepthOfFieldSensorWidth = 36.f;
		}
		HomeCamera = Cam;
		HomeTime = 0.0;
		PC->SetViewTargetWithBlend(Cam, 0.f);
	}
	if (HomeEliHuman.IsNull())
	{
		return;
	}
	FVector At = HomeEliLocation;
	FHitResult Ground;
	if (World->LineTraceSingleByChannel(Ground, At + FVector(0.0, 0.0, 150.0), At - FVector(0.0, 0.0, 400.0), ECC_Visibility))
	{
		At.Z = Ground.ImpactPoint.Z;
	}
	const FTransform Place(FRotator(0.f, HomeEliYaw, 0.f), At + FVector(0.0, 0.0, 90.0));
	if (ATDPerson* Eli = World->SpawnActorDeferred<ATDPerson>(ATDPerson::StaticClass(), Place, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
	{
		Eli->Human = TSoftClassPtr<AActor>(HomeEliHuman);
		Eli->Kit = TSoftObjectPtr<USkeletalMesh>(HomeEliKit);
		Eli->Helmet = TSoftObjectPtr<UStaticMesh>(HomeEliHelmet);
		Eli->Idle = TSoftObjectPtr<UAnimSequence>(HomeEliIdle);
		Eli->FinishSpawning(Place);
		Eli->SetActorEnableCollision(false);
		HomeEli = Eli;
		HomeEliLoading.Reset();
	}
	if (APawn* Pawn = PC->GetPawn())
	{
		Pawn->SetActorHiddenInGame(true);          // he can't stand in the street twice
		HomeHiddenPawn = Pawn;
	}
	float Sun = 0.f;
	for (TActorIterator<ADirectionalLight> It(World); It; ++It)
	{
		Sun = FMath::Max(Sun, It->GetLightComponent() != nullptr && It->GetLightComponent()->IsVisible() ? It->GetLightComponent()->Intensity : 0.f);
	}
	if (Cam != nullptr && HomeEli.IsValid() && HomeFillShare > 0.f && Sun > 0.f)
	{
		URectLightComponent* Fill = NewObject<URectLightComponent>(Cam, TEXT("HomeFill"));
		const FVector Beside = HomeCameraLocation + HomeCameraRotation.RotateVector(FVector(30.0, -95.0, 25.0));
		const FVector Face = At + FVector(0.0, 0.0, 168.0);
		Fill->SetMobility(EComponentMobility::Movable);
		Fill->SetIntensityUnits(ELightUnits::Candelas);
		Fill->SetIntensity(Sun * HomeFillShare * static_cast<float>(FVector::DistSquared(Beside, Face)) / 10000.f);      // lux at his face x metres squared
		Fill->SetSourceWidth(70.f);
		Fill->SetSourceHeight(70.f);
		Fill->SetAttenuationRadius(static_cast<float>(FVector::Dist(Beside, Face)) + 60.f);                             // him, not the street behind him
		Fill->SetLightColor(FLinearColor(1.f, 0.96f, 0.90f));
		Fill->SetCastShadows(false);
		Fill->SetIndirectLightingIntensity(0.f);
		Fill->SetVolumetricScatteringIntensity(0.f);
		Fill->SetupAttachment(Cam->GetCameraComponent());
		Fill->RegisterComponent();
		Fill->SetWorldLocationAndRotation(Beside, (Face - Beside).Rotation());
		UE_LOG(LogTemp, Display, TEXT("[TD home] Eli stands at %s; the sun has %.1f lux, the fill %.1f cd"), *At.ToString(), Sun, Fill->Intensity);
	}
}

void UTDGameInstance::ShowHomeScreen()
{
	if (Pause.IsValid())
	{
		ClosePauseMenu(false);
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	bHomeWanted = false;
	PlaceHomeCamera();
	SAssignNew(Home, STDHomeScreen)
		.HasProgress(FoundPapers.Num() > 0 || FoundEvidence.Num() > 0 || bMetGlim || !Mission.IsNone())
		.OnAction(FTDHomeAction::CreateUObject(this, &UTDGameInstance::HomeAction))
		.OnFish(FSimpleDelegate::CreateUObject(this, &UTDGameInstance::HomeFish));
	GEngine->GameViewport->AddViewportWidgetContent(Home.ToSharedRef(), 100);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Home);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(true);
	UE_LOG(LogTemp, Display, TEXT("[TD home] home screen up (%d papers found)"), FoundPapers.Num());
}

void UTDGameInstance::CloseHomeScreen()
{
	if (Home.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Home.ToSharedRef());
	}
	Home.Reset();
	if (APlayerController* PC = GetWorld() != nullptr ? GetWorld()->GetFirstPlayerController() : nullptr)
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
	}
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
}

void UTDGameInstance::HomeAction(int32 Action)
{
	UWorld* World = GetWorld();
	APlayerController* PC = World != nullptr ? World->GetFirstPlayerController() : nullptr;
	if (Action == 2)
	{
		UKismetSystemLibrary::QuitGame(World, PC, EQuitPreference::Quit, false);
		return;
	}
	CloseHomeScreen();
	if (Action == 1)
	{
		// a new descent: the papers go and the story starts over, on the bridge at two in the morning
		TD_ResetProgress();
		if (!OpenFirstMission())
		{
			UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this)));
		}
		return;
	}
	// continue: to the last mission reached; without one, from the street view down into Eli's eyes
	if (OpenLastMission())
	{
		return;
	}
	if (PC != nullptr && PC->GetPawn() != nullptr)
	{
		PC->SetViewTargetWithBlend(PC->GetPawn(), 2.2f, VTBlend_EaseInOut, 2.5f);
	}
	HomeCameraKillAt = HomeTime + 2.6;
	UE_LOG(LogTemp, Display, TEXT("[TD home] continue"));
}

static const TCHAR* ProgressSlot = TEXT("TD_Progress");

void UTDGameInstance::LoadProgress()
{
	FoundEvidence.Reset();
	FoundPapers.Reset();
	Upgrades.Reset();
	bMetGlim = false;
	CampLevel.Reset();
	CampName.Reset();
	CampWake = FTransform::Identity;
	bHasPistol = false;
	Mission = NAME_None;
	Remembered.Reset();
	if (const UTDProgressSave* Save = Cast<UTDProgressSave>(UGameplayStatics::LoadGameFromSlot(ProgressSlot, 0)))
	{
		FoundEvidence.Append(Save->FoundEvidence);
		FoundPapers = Save->FoundPapers;
		Upgrades = Save->Upgrades;
		bMetGlim = Save->bMetGlim;
		CampLevel = Save->CampLevel;
		CampName = Save->CampName;
		CampWake = Save->CampWake;
		bHasPistol = Save->bHasPistol;
		Mission = Save->Mission;
		Remembered = Save->Remembered;
		UE_LOG(LogTemp, Display, TEXT("[TD progress] save read: %d papers, %d documents, %d upgrades, mission %s"), FoundPapers.Num(),
			FoundEvidence.Num(), Upgrades.Num(), *Mission.ToString());
	}
}

void UTDGameInstance::SaveProgress() const
{
	UTDProgressSave* Save = Cast<UTDProgressSave>(UGameplayStatics::CreateSaveGameObject(UTDProgressSave::StaticClass()));
	if (Save != nullptr)
	{
		Save->FoundEvidence = FoundEvidence.Array();
		Save->FoundPapers = FoundPapers;
		Save->Upgrades = Upgrades;
		Save->bMetGlim = bMetGlim;
		Save->CampLevel = CampLevel;
		Save->CampName = CampName;
		Save->CampWake = CampWake;
		Save->bHasPistol = bHasPistol;
		Save->Mission = Mission;
		Save->Remembered = Remembered;
		if (!UGameplayStatics::SaveGameToSlot(Save, ProgressSlot, 0))
		{
			// nothing else would say so: the progress lives on in memory but won't be there next launch
			UE_LOG(LogTemp, Error, TEXT("[TD progress] could not write the %s save: progress this session may be lost"), ProgressSlot);
		}
	}
}

void UTDGameInstance::FindEvidence(const FString& Id)
{
	bool bAdded = false;
	for (const FTDLoadingCard& C : Evidence)
	{
		if (C.Id.Equals(Id, ESearchCase::IgnoreCase) && !FoundEvidence.Contains(C.Id))
		{
			FoundEvidence.Add(C.Id);
			bAdded = true;
		}
	}
	if (bAdded)
	{
		SaveProgress();
	}
}

void UTDGameInstance::MarkGlimMet()
{
	if (!bMetGlim)
	{
		bMetGlim = true;
		SaveProgress();
	}
}

void UTDGameInstance::TD_FindEvidence(const FString& Id)
{
	for (const FTDLoadingCard& C : Evidence)
	{
		if (Id.Equals(TEXT("All"), ESearchCase::IgnoreCase) || C.Id.Equals(Id, ESearchCase::IgnoreCase))
		{
			FindEvidence(C.Id);
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD loading] evidence found: %d of %d"), FoundEvidence.Num(), Evidence.Num());
}

void UTDGameInstance::TD_MeetGlim()
{
	MarkGlimMet();
	UE_LOG(LogTemp, Display, TEXT("[TD loading] met a Glim: glimpses unlocked"));
}

float UTDGameInstance::GetStoryProgress() const
{
	const UDataTable* Table = TDPapers::Table();
	const int32 PaperTotal = Table != nullptr ? FMath::Max(1, Table->GetRowMap().Num()) : 16;
	const float Papers = float(FoundPapers.Num()) / float(PaperTotal);
	const float Documents = Evidence.Num() > 0 ? float(FoundEvidence.Num()) / float(Evidence.Num()) : 0.f;
	return FMath::Clamp(0.55f * Papers + 0.25f * Documents + (bMetGlim ? 0.2f : 0.f), 0.f, 1.f);
}

bool UTDGameInstance::FindPaper(FName Id)
{
	if (Id.IsNone() || FoundPapers.Contains(Id))
	{
		return false;
	}
	FoundPapers.Add(Id);
	SaveProgress();
	UE_LOG(LogTemp, Display, TEXT("[TD papers] found %s (%d so far)"), *Id.ToString(), FoundPapers.Num());
	return true;
}

void UTDGameInstance::AddUpgrade(FName Id)
{
	if (!Id.IsNone() && !Upgrades.Contains(Id))
	{
		Upgrades.Add(Id);
		SaveProgress();
		UE_LOG(LogTemp, Display, TEXT("[TD bench] upgrade done: %s (%d)"), *Id.ToString(), Upgrades.Num());
	}
}

void UTDGameInstance::ReachCamp(const ATDCamp* Camp, APawn* Who)
{
	if (Camp == nullptr)
	{
		return;
	}
	const FString Level = UGameplayStatics::GetCurrentLevelName(Camp);
	const FTransform Wake = Camp->GetWakeTransform();
	if (Level == CampLevel && Wake.GetLocation().Equals(CampWake.GetLocation(), 50.f))
	{
		return;   // already your camp
	}
	CampLevel = Level;
	CampName = Camp->CampName.ToString();
	CampWake = Wake;
	SaveProgress();
	UE_LOG(LogTemp, Display, TEXT("[TD camp] made camp: %s in %s, you come to at %s"), *CampName, *CampLevel,
		*Wake.GetLocation().ToCompactString());
	if (Who != nullptr)
	{
		if (UTDInteractionComponent* Interaction = Who->FindComponentByClass<UTDInteractionComponent>())
		{
			Interaction->ShowToast(FText::Format(NSLOCTEXT("TDCamp", "CampMade", "{0}: your camp now"), Camp->CampName));
		}
		if (UTDPlaytestLogComponent* Log = Who->FindComponentByClass<UTDPlaytestLogComponent>())
		{
			Log->Mark(TEXT("camp"), CampName);
		}
	}
}

void UTDGameInstance::SaveAtCamp(const ATDCamp* Camp, APawn* Who)
{
	if (Camp != nullptr)
	{
		CampLevel = UGameplayStatics::GetCurrentLevelName(Camp);
		CampName = Camp->CampName.ToString();
		CampWake = Camp->GetWakeTransform();
	}
	SaveProgress();
	UE_LOG(LogTemp, Display, TEXT("[TD camp] saved at camp: %s in %s"),
		CampName.IsEmpty() ? TEXT("(current)") : *CampName,
		CampLevel.IsEmpty() ? *UGameplayStatics::GetCurrentLevelName(this) : *CampLevel);
	if (Who != nullptr)
	{
		if (UTDPlaytestLogComponent* Log = Who->FindComponentByClass<UTDPlaytestLogComponent>())
		{
			Log->Mark(TEXT("sleep_save"), CampName.IsEmpty() ? TEXT("camp") : CampName);
		}
	}
}

void UTDGameInstance::FindPistol()
{
	if (!bHasPistol)
	{
		bHasPistol = true;
		SaveProgress();
		UE_LOG(LogTemp, Display, TEXT("[TD pistol] found: yours from here on"));
	}
}

bool UTDGameInstance::WakeAtCamp(APawn* Who)
{
	if (Who == nullptr || CampLevel.IsEmpty() || CampLevel != UGameplayStatics::GetCurrentLevelName(Who))
	{
		return false;
	}
	// off any rope first: you come to on the ground at the camp, not hanging where you were caught
	if (UTDRopeComponent* Rope = Who->FindComponentByClass<UTDRopeComponent>())
	{
		if (Rope->IsClippedIn())
		{
			Rope->ClipOut();
		}
	}
	if (ACharacter* Body = Cast<ACharacter>(Who))
	{
		Body->GetCharacterMovement()->StopMovementImmediately();
	}
	Who->SetActorLocationAndRotation(CampWake.GetLocation(), FRotator(0.f, CampWake.Rotator().Yaw, 0.f), false, nullptr,
		ETeleportType::TeleportPhysics);
	if (AController* Controller = Who->GetController())
	{
		Controller->SetControlRotation(FRotator(-8.f, CampWake.Rotator().Yaw, 0.f));
	}
	UE_LOG(LogTemp, Display, TEXT("[TD camp] came to at %s"), *CampName);
	if (UTDPlaytestLogComponent* Log = Who->FindComponentByClass<UTDPlaytestLogComponent>())
	{
		Log->Mark(TEXT("came_to"), CampName);
	}
	return true;
}

void UTDGameInstance::TD_ResetProgress()
{
	FoundEvidence.Reset();
	FoundPapers.Reset();
	Upgrades.Reset();
	CampLevel.Reset();
	CampName.Reset();
	bHasPistol = false;
	bMetGlim = false;
	Mission = NAME_None;
	Remembered.Reset();
	SaveProgress();
	UE_LOG(LogTemp, Display, TEXT("[TD loading] progress reset"));
}

void UTDGameInstance::Remember(FName What)
{
	if (What.IsNone() || Remembered.Contains(What)) { return; }
	Remembered.Add(What);
	SaveProgress();
	UE_LOG(LogTemp, Display, TEXT("[TD progress] remembered: %s"), *What.ToString());
}

FString UTDGameInstance::RecallAfter(const TCHAR* First) const
{
	for (const FName What : Remembered)
	{
		FString Line = What.ToString();
		if (Line.RemoveFromStart(First)) { return Line; }
	}
	return FString();
}

void UTDGameInstance::ForgetAfter(const TCHAR* First)
{
	Remembered.RemoveAll([First](FName What) { return What.ToString().StartsWith(First); });
}

void UTDGameInstance::TD_NextLoadingCard(const FString& Id)
{
	ForcedCard = Id.IsEmpty() ? TEXT("Tip") : Id;
	UE_LOG(LogTemp, Display, TEXT("[TD loading] next loading card: %s"), *ForcedCard);
}

const FTDLoadingCard* UTDGameInstance::PickCard()
{
	if (!ForcedCard.IsEmpty())
	{
		const FString Want = ForcedCard;
		ForcedCard.Reset();
		const FTDLoadingCard* Found = Evidence.FindByPredicate([&Want](const FTDLoadingCard& C) { return C.Id.Equals(Want, ESearchCase::IgnoreCase); });
		if (Found == nullptr)
		{
			Found = Glimpses.FindByPredicate([&Want](const FTDLoadingCard& C) { return C.Id.Equals(Want, ESearchCase::IgnoreCase); });
		}
		LastCard = Found != nullptr ? Found->Id : FString();
		return Found;
	}
	TArray<const FTDLoadingCard*> Found, Seen;
	for (const FTDLoadingCard& C : Evidence)
	{
		if (FoundEvidence.Contains(C.Id) && (!C.bAfterGlim || bMetGlim))
		{
			Found.Add(&C);
		}
	}
	if (bMetGlim)
	{
		for (const FTDLoadingCard& C : Glimpses)
		{
			Seen.Add(&C);
		}
	}
	// Never the same card twice in a row while there is another one to show.
	auto From = [this](TArray<const FTDLoadingCard*>& Pool) -> const FTDLoadingCard*
	{
		if (Pool.Num() > 1)
		{
			Pool.RemoveAll([this](const FTDLoadingCard* C) { return C->Id == LastCard; });
		}
		const FTDLoadingCard* C = Pool[FMath::RandRange(0, Pool.Num() - 1)];
		LastCard = C->Id;
		return C;
	};
	const float Roll = FMath::FRand();
	if (Seen.Num() > 0 && Roll < GlimpseShare)
	{
		return From(Seen);
	}
	if (Found.Num() > 0 && Roll < GlimpseShare + EvidenceShare)
	{
		return From(Found);
	}
	LastCard.Reset();
	return nullptr;
}

const FTDLoadingSpot* UTDGameInstance::FindSpot(const FString& MapName) const
{
	const FString Short = FPackageName::GetShortName(MapName);
	return Spots.FindByPredicate([&Short](const FTDLoadingSpot& Spot) { return Spot.Map.Equals(Short, ESearchCase::IgnoreCase); });
}

void UTDGameInstance::BeginLoadingScreen(const FString& MapName)
{
	UTDQuality::LampsFor(MapName);
	if (Pause.IsValid())
	{
		ClosePauseMenu(false);
	}
	// The editor (PIE) has no movie player; a dedicated server has no screen.
	if (IsRunningDedicatedServer() || !IsMoviePlayerEnabled() || bShowing)
	{
		return;
	}

	const FTDLoadingSpot* Spot = FindSpot(MapName);
	const FTDLoadingCard* Card = PickCard();
	const TSoftObjectPtr<UTexture2D> Art = (Card != nullptr && !Card->Image.IsNull()) ? Card->Image
		: (Spot != nullptr && Spot->bNoPicture) ? TSoftObjectPtr<UTexture2D>()
		: ((Spot != nullptr && !Spot->Image.IsNull()) ? Spot->Image : DefaultImage);
	LoadingImage = Art.IsNull() ? nullptr : Art.LoadSynchronous();
	LoadingBrush = FSlateBrush();
	if (LoadingImage != nullptr)
	{
#if WITH_EDITOR
		// Editor binaries (a -game run from the editor) build textures asynchronously: finish this one before its size is
		// read and it is drawn from the loading thread. Cooked builds already have it.
		UTexture* Texture = LoadingImage;
		FTextureCompilingManager::Get().FinishCompilation({Texture});
#endif
		const int32 Width = LoadingImage->GetSizeX();
		const int32 Height = LoadingImage->GetSizeY();
		LoadingBrush.SetResourceObject(LoadingImage);
		// The brush size sets the aspect the scale box fills with; the key art is 1920x1080 if the size isn't known yet.
		LoadingBrush.ImageSize = (Width > 0 && Height > 0) ? FVector2D(Width, Height) : FVector2D(1920.0, 1080.0);
	}

	// How far into the story the player is, or how deep they are going, whichever is further: the screen gets colder,
	// darker and less steady with it.
	const float DepthMetres = Spot != nullptr ? Spot->DepthMetres : 0.f;
	const float Progress = FMath::Max(GetStoryProgress(), FMath::Clamp(DepthMetres / 650.f, 0.f, 1.f));

	// A different tip from last time (a card brings its own caption instead). Deeper tips join once the story is under way.
	FString Tip = Card != nullptr ? Card->Caption : FString();
	TArray<FString> Pool = Tips;
	if (Progress >= 0.25f || bMetGlim)
	{
		Pool.Append(DeepTips);
	}
	if (Card == nullptr && Pool.Num() > 0)
	{
		int32 Pick = FMath::RandRange(0, Pool.Num() - 1);
		if (Pool.Num() > 1 && Pick == LastTip)
		{
			Pick = (Pick + 1) % Pool.Num();
		}
		LastTip = Pick;
		Tip = Pool[Pick];
	}

	// On a tip screen, the last paper the player read is pinned in the corner.
	LoadingPaperImage = nullptr;
	LoadingPaperBrush = FSlateBrush();
	FText PaperTitle;
	const UDataTable* PaperTable = TDPapers::Table();
	const int32 PapersTotal = PaperTable != nullptr ? PaperTable->GetRowMap().Num() : 16;
	if (Card == nullptr && FoundPapers.Num() > 0)
	{
		if (const FTDPaperRow* Row = TDPapers::Find(FoundPapers.Last()))
		{
			LoadingPaperImage = Row->Image.IsNull() ? nullptr : Row->Image.LoadSynchronous();
			if (LoadingPaperImage != nullptr)
			{
#if WITH_EDITOR
				UTexture* PaperTexture = LoadingPaperImage;
				FTextureCompilingManager::Get().FinishCompilation({PaperTexture});
#endif
				const int32 PW = LoadingPaperImage->GetSizeX();
				const int32 PH = LoadingPaperImage->GetSizeY();
				LoadingPaperBrush.SetResourceObject(LoadingPaperImage);
				LoadingPaperBrush.ImageSize = (PW > 0 && PH > 0) ? FVector2D(PW, PH) : FVector2D(1240.0, 1754.0);
				PaperTitle = Row->Title;
			}
		}
	}

	FLoadingScreenAttributes Screen;
	Screen.bAutoCompleteWhenLoadingCompletes = true;
	Screen.bMoviesAreSkippable = false;
	Screen.bWaitForManualStop = false;
	Screen.MinimumLoadingScreenDisplayTime = MinimumLoadingScreenSeconds;
	Screen.WidgetLoadingScreen = SNew(STDLoadingScreen)
		.Image(LoadingImage != nullptr ? &LoadingBrush : nullptr)
		.Place(FText::FromString(Spot != nullptr ? Spot->Place : FPackageName::GetShortName(MapName)))
		.Depth(FText::FromString(Spot != nullptr ? Spot->Depth : FString()))
		.Kicker(FText::FromString(Card != nullptr ? Card->Kicker : FString()))
		.Tip(FText::FromString(Tip))
		.Progress(Progress)
		.DepthMetres(DepthMetres)
		.GlimMet(bMetGlim)
		.Paper(LoadingPaperImage != nullptr ? &LoadingPaperBrush : nullptr)
		.PaperTitle(PaperTitle)
		.PapersFound(FoundPapers.Num())
		.PapersTotal(PapersTotal);

	IGameMoviePlayer* Player = GetMoviePlayer();
	Player->SetupLoadingScreen(Screen);
	// The movie player's own PreLoadMap hook ran before this one (it binds first), so start it here.
	if (!Player->IsMovieCurrentlyPlaying())
	{
		Player->PlayMovie();
	}
	bShowing = Player->IsMovieCurrentlyPlaying();
	UE_LOG(LogTemp, Display, TEXT("[TD loading] %s: %s, card %s, progress %.2f, papers %d"), *MapName,
		bShowing ? TEXT("loading screen up") : TEXT("movie player did not start"), Card != nullptr ? *Card->Id : TEXT("tip"),
		Progress, FoundPapers.Num());
}

void UTDGameInstance::EndLoadingScreen(UWorld* LoadedWorld)
{
	if (bShowing)
	{
		bShowing = false;
		if (LoadedWorld != nullptr)
		{
			// The city streams in under a mission's level: the screen stays until it is there too.
			if (!LoadedWorld->AreAlwaysLoadedLevelsLoaded())
			{
				LoadedWorld->FlushLevelStreaming(EFlushLevelStreamingType::Full);
			}
#if WITH_EDITOR
			// An uncooked game still builds meshes and textures while it runs. On the way from one mission to the next they
			// get up to 20 s behind the screen; a level started directly comes up as fast as it did.
			const double Until = FPlatformTime::Seconds() + 20.0;
			while (bTravelling && FAssetCompilingManager::Get().GetNumRemainingAssets() > 0 && FPlatformTime::Seconds() < Until)
			{
				FAssetCompilingManager::Get().ProcessAsyncTasks(true);
				FPlatformProcess::Sleep(0.02f);
			}
#endif
		}
		// Blocks until the map is in and the minimum time has passed; the screen keeps animating on its own thread.
		GetMoviePlayer()->WaitForMovieToFinish();
		LoadingImage = nullptr;
		LoadingBrush = FSlateBrush();
		LoadingPaperImage = nullptr;
		LoadingPaperBrush = FSlateBrush();
	}
	LevelStarted(LoadedWorld);
}

// ------------------------------------------------------------------ the missions in a row
namespace
{
	constexpr float ArriveBlackSeconds = 0.8f;   // black a little longer: the sky light, the textures and the eye settle
	constexpr float ArriveFadeSeconds = 1.4f;
	const TCHAR* const WarmSection = TEXT("TheDrop.SeenHere");      // the levels this computer has drawn before

	FString MissionLevelPath(const FString& Level)
	{
		return FPackageName::IsShortPackageName(Level) ? TEXT("/Game/TheDrop/Maps/") + Level : Level;
	}
}

void UTDGameInstance::WarmUp(const FString& Level)
{
	if (Warm.IsValid())
	{
		EndWarmUp();
	}
	bool bSeen = false;
	if (GIsEditor || GConfig == nullptr || GEngine == nullptr || GEngine->GameViewport == nullptr
		|| (GConfig->GetBool(WarmSection, *Level, bSeen, GGameUserSettingsIni) && bSeen))
	{
		return;
	}
	const float S = FTDSettings::GetWordSizeScale();
	Warm = SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush")).ColorAndOpacity(FLinearColor::Black)
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				SNew(STextBlock).Text(NSLOCTEXT("TDWarm", "Title", "FIRST TIME DOWN HERE")).Font(TDFonts::Mono(13.f * S, true, 260)).ColorAndOpacity(FLinearColor(0.89f, 0.42f, 0.13f))
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 14.f, 0.f, 0.f)
			[
				SNew(STextBlock).Text(NSLOCTEXT("TDWarm", "Words", "Your graphics card is getting this place ready. It can take half a minute, and it only happens once."))
					.Font(TDFonts::Body(20.f * S, true)).ColorAndOpacity(FLinearColor(0.72f, 0.69f, 0.62f))
			]
		];
	GEngine->GameViewport->AddViewportWidgetContent(Warm.ToSharedRef(), 200);
	GEngine->GameViewport->bDisableWorldRendering = true;
	WarmLevel = Level;
	WarmFrames = WarmCalm = 0;
	WarmFrom = WarmLast = FPlatformTime::Seconds();
}

void UTDGameInstance::TickWarmUp()
{
	if (!Warm.IsValid())
	{
		return;
	}
	const double Now = FPlatformTime::Seconds();
	const double Took = Now - WarmLast;
	WarmLast = Now;
	if (++WarmFrames == 4 && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->bDisableWorldRendering = false;      // the words are on the screen by now
	}
	WarmCalm = WarmFrames > 5 && Took < 0.2 ? WarmCalm + 1 : 0;
	if (WarmCalm >= 8 || Now - WarmFrom > 90.0)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD loading] the first picture of %s took %.1f s"), *WarmLevel, Now - WarmFrom);
		GConfig->SetBool(WarmSection, *WarmLevel, true, GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
		EndWarmUp();
	}
}

void UTDGameInstance::EndWarmUp()
{
	if (GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->bDisableWorldRendering = false;
		if (Warm.IsValid())
		{
			GEngine->GameViewport->RemoveViewportWidgetContent(Warm.ToSharedRef());
		}
	}
	Warm.Reset();
}

void UTDGameInstance::LevelStarted(UWorld* World)
{
	const bool bArrived = bTravelling;
	bTravelling = false;
	if (World == nullptr || !World->IsGameWorld())
	{
		return;
	}
	if (!WITH_EDITOR && GEngine != nullptr)
	{
		GEngine->Exec(World, TEXT("DisableAllScreenMessages"));      // the engine's own notes in red are for us, not for whoever plays it
	}
	const FString Level = UGameplayStatics::GetCurrentLevelName(World);
	WarmUp(Level);
	if (const TD::Mission::RowMission* Here = TD::Mission::MissionInLevel(TCHAR_TO_UTF8(*Level)))
	{
		int32 In = 0;
		for (const ULevelStreaming* Streamed : World->GetStreamingLevels())
		{
			In += Streamed != nullptr && Streamed->IsLevelVisible();
		}
		UE_LOG(LogTemp, Display, TEXT("[TD travel] mission %s starts in %s, %d of %d streamed levels in"), UTF8_TO_TCHAR(Here->Id), *Level,
			In, World->GetStreamingLevels().Num());
		const FName Id(UTF8_TO_TCHAR(Here->Id));
		if (Mission != Id)
		{
			Mission = Id;
			SaveProgress();
			UE_LOG(LogTemp, Display, TEXT("[TD progress] mission %s saved"), *Mission.ToString());
		}
	}

	if (APlayerCameraManager* Eyes = bArrived ? UGameplayStatics::GetPlayerCameraManager(World, 0) : nullptr)
	{
		Eyes->SetManualCameraFade(1.f, FLinearColor::Black, false);            // from the very first frame
		Eyes->StartCameraFade(1.f, 1.f, ArriveBlackSeconds, FLinearColor::Black, true, true);
		FTimerHandle Handle;
		World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(Eyes, [Eyes]()
		{
			Eyes->StartCameraFade(1.f, 0.f, ArriveFadeSeconds, FLinearColor::Black, true, false);
		}), ArriveBlackSeconds, false);
	}

	for (int32 I = 0; I < InLevel.Num(); )
	{
		if (FPackageName::GetShortName(InLevel[I].Level).Equals(Level, ESearchCase::IgnoreCase))
		{
			const FString Line = InLevel[I].Command;
			const float Delay = FMath::Max(InLevel[I].Seconds, 0.01f);
			InLevel.RemoveAt(I);
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [this, Line]()
			{
				if (APlayerController* PC = GetFirstLocalPlayerController())
				{
					PC->ConsoleCommand(Line);
				}
			}), Delay, false);
		}
		else
		{
			++I;
		}
	}
}

bool UTDGameInstance::TravelTo(const FString& Level, float FadeSeconds)
{
	UWorld* World = GetWorld();
	if (World == nullptr || bTravelling)
	{
		return false;
	}
	const FString Path = MissionLevelPath(Level);
	if (!FPackageName::DoesPackageExist(Path))
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD travel] there is no level %s: staying here"), *Path);
		return false;
	}
	bTravelling = true;
	UE_LOG(LogTemp, Display, TEXT("[TD travel] to %s, black in %.1f s"), *Path, FadeSeconds);
	if (APlayerController* PC = World->GetFirstPlayerController())
	{
		PC->SetIgnoreMoveInput(true);
		PC->SetIgnoreLookInput(true);
		if (PC->PlayerCameraManager != nullptr)
		{
			// from how dark it is already: after the last words of a mission it is black, and must not flash up again
			const float Dark = PC->PlayerCameraManager->bEnableFading ? FMath::Clamp(PC->PlayerCameraManager->FadeAmount, 0.f, 1.f) : 0.f;
			PC->PlayerCameraManager->StartCameraFade(Dark, 1.f, FadeSeconds, FLinearColor::Black, true, true);
		}
	}
	// the timers are the game's, not the level's: this one must not go off in another level
	FTimerHandle Handle;
	World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [this, Path, From = TWeakObjectPtr<UWorld>(World)]()
	{
		if (From.Get() == GetWorld())
		{
			UGameplayStatics::OpenLevel(this, FName(*Path));
		}
		else
		{
			bTravelling = false;
		}
	}), FMath::Max(FadeSeconds, 0.01f), false);
	return true;
}

bool UTDGameInstance::MissionDone(FName Id, float WaitSeconds)
{
	const TD::Mission::RowMission* Next = TD::Mission::MissionAfter(TCHAR_TO_UTF8(*Id.ToString()));
	if (Next == nullptr)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD travel] mission %s done, and none after it: staying here"), *Id.ToString());
		return false;
	}
	const FString Path = MissionLevelPath(UTF8_TO_TCHAR(Next->Level));
	if (!FPackageName::DoesPackageExist(Path))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD travel] mission %s done, but %s has no level yet (%s): staying here"), *Id.ToString(),
			UTF8_TO_TCHAR(Next->Id), *Path);
		return false;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD travel] mission %s done: on to %s in %.1f s"), *Id.ToString(), UTF8_TO_TCHAR(Next->Id), WaitSeconds);
	UWorld* World = GetWorld();
	if (World == nullptr || WaitSeconds <= 0.f)
	{
		return TravelTo(Path);
	}
	FTimerHandle Handle;
	World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [this, Path, From = TWeakObjectPtr<UWorld>(World)]()
	{
		if (From.Get() == GetWorld())
		{
			TravelTo(Path);
		}
	}), WaitSeconds, false);
	return true;
}

bool UTDGameInstance::OpenFirstMission()
{
	return TravelTo(UTF8_TO_TCHAR(TD::Mission::MissionRow().front().Level));
}

bool UTDGameInstance::OpenLastMission()
{
	const TD::Mission::RowMission* Last = TD::Mission::FindMission(TCHAR_TO_UTF8(*Mission.ToString()));
	return Last != nullptr && TD::Mission::MissionInLevel(TCHAR_TO_UTF8(*UGameplayStatics::GetCurrentLevelName(this))) != Last
		&& TravelTo(UTF8_TO_TCHAR(Last->Level));
}

void UTDGameInstance::TD_Mission(const FString& What)
{
	const TD::Mission::RowMission* There = TD::Mission::FindMission(TCHAR_TO_UTF8(*What.ToUpper()));
	const bool bOk = What.IsEmpty() ? true
		: What.Equals(TEXT("new"), ESearchCase::IgnoreCase) ? OpenFirstMission()
		: What.Equals(TEXT("continue"), ESearchCase::IgnoreCase) ? OpenLastMission()
		: What.Equals(TEXT("done"), ESearchCase::IgnoreCase) ? MissionDone(Mission)
		: There != nullptr && TravelTo(UTF8_TO_TCHAR(There->Level));
	const TD::Mission::RowMission* Next = TD::Mission::MissionAfter(TCHAR_TO_UTF8(*Mission.ToString()));
	UE_LOG(LogTemp, Display, TEXT("[TD travel] TD_Mission %s%s: at %s, next %s"), *What, bOk ? TEXT("") : TEXT(" (nothing done)"),
		*Mission.ToString(), Next != nullptr ? UTF8_TO_TCHAR(Next->Id) : TEXT("none"));
}

void UTDGameInstance::TD_In(const FString& Level, float Seconds, const FString& Command)
{
	FTDInLevel Later;
	Later.Level = Level;
	Later.Seconds = Seconds;
	Later.Command = Command.Replace(TEXT("+"), TEXT(" "));
	InLevel.Add(Later);
}

void UTDGameInstance::TD_Quality(const FString& Preset)
{
	ETDQuality Quality;
	if (UTDQuality::FromString(Preset, Quality))
	{
		UTDQuality::Apply(Quality, true);
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD quality] on: %s (TD_Quality Low|Medium|High|Epic)"), UTDQuality::ToString(UTDQuality::Current()));
}


namespace
{
	constexpr float WeatherEaseSeconds = 4.f;
	constexpr float RainShelterTraceCm = 4000.f;       // ~40 m straight up from the camera
	constexpr float RainShelterTraceInterval = 0.2f;   // 5 times a second
	constexpr float RainShelterFadeSeconds = 0.5f;     // open <-> under crossfade
}

void UTDGameInstance::StopRainSound()
{
	if (RainOpenAudio != nullptr)
	{
		RainOpenAudio->Stop();
		RainOpenAudio = nullptr;
	}
	if (RainUnderAudio != nullptr)
	{
		RainUnderAudio->Stop();
		RainUnderAudio = nullptr;
	}
	bRainShelterInit = false;
}

void UTDGameInstance::TD_Weather(const FString& Mode, float Amount)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	FString Token = Mode.TrimStartAndEnd();
	FString Extra;
	if (Token.Split(TEXT(" "), &Token, &Extra))
	{
		Token.TrimStartAndEndInline();
		Extra.TrimStartAndEndInline();
		if (Amount < 0.f && !Extra.IsEmpty())
		{
			LexFromString(Amount, *Extra);
		}
	}
	if (Token.IsEmpty())
	{
		UE_LOG(LogTemp, Display, TEXT("[TD weather] wetness %.2f, puddles %.2f, gloom %.2f, rain %.2f, night %.2f, blackout %.2f (TD_Weather dry|damp|rain [0..1]|night [0..1])"),
			WeatherCur.Wetness, WeatherCur.Puddles, WeatherCur.Gloom, WeatherCur.Rain, WeatherCur.Night, WeatherCur.Blackout);
		return;
	}

	const bool bDry = Token.Equals(TEXT("dry"), ESearchCase::IgnoreCase);
	const bool bDampOnly = Token.Equals(TEXT("damp"), ESearchCase::IgnoreCase);
	const bool bRain = Token.Equals(TEXT("rain"), ESearchCase::IgnoreCase);
	const bool bNight = Token.Equals(TEXT("night"), ESearchCase::IgnoreCase);
	if (!bDry && !bDampOnly && !bRain && !bNight)
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD weather] unknown '%s' (use TD_Weather dry|damp|rain [0..1]|night [0..1])"), *Token);
		return;
	}

	if (WeatherWorld.Get() != World)
	{
		StopRainSound();
		WeatherDry.Reset();
		WeatherPP.Reset();
		WeatherCur = FTDWeatherValues{};
		bWeatherEasing = false;
		bWeatherLeaveLightsAlone = false;
		WeatherWorld = World;
	}
	for (auto It = WeatherDry.CreateIterator(); It; ++It)
	{
		if (!It->Key.IsValid())
		{
			It.RemoveCurrent();
		}
	}

	UMaterialParameterCollection* Mpc = WeatherMpc.Get();
	if (Mpc == nullptr)
	{
		Mpc = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/TheDrop/Materials/MPC_TD_Weather.MPC_TD_Weather"), nullptr, LOAD_NoWarn);
		WeatherMpc = Mpc;
	}
	if (Mpc == nullptr)
	{
		UE_LOG(LogTemp, Warning, TEXT("TD_Weather: no MPC_TD_Weather (run td_ue_textured_materials.py)"));
	}
	else if (WeatherDry.Num() == 0 && !bWeatherEasing)
	{
		// Start the first ease from whatever the MPC currently holds in this world.
		if (UMaterialParameterCollectionInstance* Inst = World->GetParameterCollectionInstance(Mpc))
		{
			Inst->GetScalarParameterValue(TEXT("Wetness"), WeatherCur.Wetness);
			Inst->GetScalarParameterValue(TEXT("Puddles"), WeatherCur.Puddles);
			Inst->GetScalarParameterValue(TEXT("Gloom"), WeatherCur.Gloom);
			Inst->GetScalarParameterValue(TEXT("Rain"), WeatherCur.Rain);
			Inst->GetScalarParameterValue(TEXT("Night"), WeatherCur.Night);
			Inst->GetScalarParameterValue(TEXT("Blackout"), WeatherCur.Blackout);
		}
	}

	if (bNight)
	{
		// only the night dome over the city, for testing it: the lights, the wet and the rain stay as they are
		WeatherCur.Night = Amount < 0.f ? 1.f : FMath::Clamp(Amount, 0.f, 1.f);
		WeatherFrom.Night = WeatherTarget.Night = WeatherCur.Night;
		UMaterialParameterCollectionInstance* Inst = WeatherInstance(World);
		const bool bSet = Inst != nullptr && Inst->SetScalarParameterValue(TEXT("Night"), WeatherCur.Night);
		UE_LOG(LogTemp, Display, TEXT("[TD weather] night %.2f%s"), WeatherCur.Night, bSet ? TEXT("") : TEXT(": MPC_TD_Weather has no Night scalar"));
		return;
	}

	// The first call keeps what the level had, so "dry" can always put it back even if called mid-ease.
	// In a night level (ATDNightLevel), leave the level's own lights, fog and post-process untouched.
	int32 Changed = 0;
	if (!bWeatherLeaveLightsAlone)
	{
		auto RememberDry = [this](UActorComponent* C, float A, float B, const FLinearColor& Color)
		{
			if (!WeatherDry.Contains(C))
			{
				FTDDryLight D;
				D.A = A;
				D.B = B;
				D.Color = Color;
				WeatherDry.Add(C, D);
			}
		};
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			TInlineComponentArray<UActorComponent*> Comps(*It);
			for (UActorComponent* C : Comps)
			{
				if (UDirectionalLightComponent* Sun = Cast<UDirectionalLightComponent>(C))
				{
					RememberDry(Sun, Sun->Intensity, Sun->LightSourceAngle, Sun->GetLightColor());
					++Changed;
				}
				else if (USkyLightComponent* Sky = Cast<USkyLightComponent>(C))
				{
					RememberDry(Sky, Sky->Intensity, 0.f, Sky->GetLightColor());
					++Changed;
				}
				else if (UExponentialHeightFogComponent* Fog = Cast<UExponentialHeightFogComponent>(C))
				{
					RememberDry(Fog, Fog->FogDensity, Fog->StartDistance, Fog->FogInscatteringLuminance);
					++Changed;
				}
			}
		}
	}

	const bool bDamp = !bDry;
	const float RainAmount = bRain ? (Amount < 0.f ? 1.f : FMath::Clamp(Amount, 0.f, 1.f)) : 0.f;
	WeatherFrom = WeatherCur;
	WeatherTarget.Wetness = bDamp ? 0.85f : 0.f;
	WeatherTarget.Puddles = bDamp ? 0.6f : 0.f;
	WeatherTarget.Gloom = bDamp ? 1.f : 0.f;
	WeatherTarget.Rain = RainAmount;
	WeatherTarget.Night = WeatherCur.Night;
	WeatherTarget.Blackout = WeatherCur.Blackout;
	WeatherEaseElapsed = 0.f;
	bWeatherEasing = true;

	// Low key: drained of colour, and the eye opens a third of a stop under the cloud dome. Blended by Gloom.
	if (!bWeatherLeaveLightsAlone && bDamp && !WeatherPP.IsValid())
	{
		FActorSpawnParameters P;
		P.ObjectFlags |= RF_Transient;
		if (APostProcessVolume* V = World->SpawnActor<APostProcessVolume>(P))
		{
			V->bUnbound = true;
			V->Priority = 50.f;
			V->BlendWeight = FMath::Clamp(WeatherCur.Gloom, 0.f, 1.f);
			V->Settings.bOverride_AutoExposureBias = true;
			V->Settings.AutoExposureBias = 0.35f;
			V->Settings.bOverride_ColorSaturation = true;
			V->Settings.ColorSaturation = FVector4(0.78, 0.8, 0.84, 1.0);
			WeatherPP = V;
		}
	}

	if (bRain)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD weather] rain %.2f: easing over %.1f s (%d lights and fogs)"), RainAmount, WeatherEaseSeconds, Changed);
	}
	else
	{
		UE_LOG(LogTemp, Display, TEXT("[TD weather] %s: easing over %.1f s (%d lights and fogs)"), bDamp ? TEXT("damp") : TEXT("dry"), WeatherEaseSeconds, Changed);
	}
}

void UTDGameInstance::SetWeatherImmediate(float InWetness, float InPuddles, float InGloom, float InRain, float InNight, float InBlackout, bool bLeaveLightsAlone)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	if (WeatherWorld.Get() != World)
	{
		StopRainSound();
		WeatherDry.Reset();
		WeatherPP.Reset();
		WeatherWorld = World;
	}
	bWeatherLeaveLightsAlone = bLeaveLightsAlone;
	if (bWeatherLeaveLightsAlone)
	{
		if (APostProcessVolume* Old = WeatherPP.Get())
		{
			Old->Destroy();
			WeatherPP.Reset();
		}
	}
	UMaterialParameterCollection* Mpc = WeatherMpc.Get();
	if (Mpc == nullptr)
	{
		Mpc = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/TheDrop/Materials/MPC_TD_Weather.MPC_TD_Weather"), nullptr, LOAD_NoWarn);
		WeatherMpc = Mpc;
	}
	WeatherCur.Wetness = InWetness;
	WeatherCur.Puddles = InPuddles;
	WeatherCur.Gloom = InGloom;
	WeatherCur.Rain = FMath::Clamp(InRain, 0.f, 1.f);
	WeatherCur.Night = InNight;
	WeatherCur.Blackout = InBlackout;
	WeatherFrom = WeatherCur;
	WeatherTarget = WeatherCur;
	WeatherEaseElapsed = WeatherEaseSeconds;
	bWeatherEasing = false;
	ApplyWeather(World);
	UpdateRainSound(World, 0.f);
}

// The world's live copy of MPC_TD_Weather, or null without the asset.
UMaterialParameterCollectionInstance* UTDGameInstance::WeatherInstance(UWorld* World)
{
	UMaterialParameterCollection* Mpc = WeatherMpc.Get();
	if (Mpc == nullptr)
	{
		Mpc = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/TheDrop/Materials/MPC_TD_Weather.MPC_TD_Weather"), nullptr, LOAD_NoWarn);
		WeatherMpc = Mpc;
	}
	return Mpc != nullptr && World != nullptr ? World->GetParameterCollectionInstance(Mpc) : nullptr;
}

void UTDGameInstance::SetWeatherPlace(const FVector& HoleCentre, float CityYaw)
{
	UMaterialParameterCollectionInstance* Inst = WeatherInstance(GetWorld());
	const bool bSet = Inst != nullptr && Inst->SetVectorParameterValue(TEXT("HoleCentre"), FLinearColor(
		static_cast<float>(HoleCentre.X), static_cast<float>(HoleCentre.Y), static_cast<float>(HoleCentre.Z), CityYaw));
	if (!bSet && !bWarnedNoHoleParam)
	{
		bWarnedNoHoleParam = true;
		UE_LOG(LogTemp, Warning, TEXT("[TD weather] MPC_TD_Weather has no HoleCentre vector parameter yet"));
	}
}

void UTDGameInstance::SetBlackout(float Blackout01)
{
	WeatherCur.Blackout = FMath::Clamp(Blackout01, 0.f, 1.f);
	WeatherFrom.Blackout = WeatherTarget.Blackout = WeatherCur.Blackout;
	UMaterialParameterCollectionInstance* Inst = WeatherInstance(GetWorld());
	if ((Inst == nullptr || !Inst->SetScalarParameterValue(TEXT("Blackout"), WeatherCur.Blackout)) && !bWarnedNoBlackoutParam)
	{
		bWarnedNoBlackoutParam = true;
		UE_LOG(LogTemp, Warning, TEXT("[TD weather] MPC_TD_Weather has no Blackout scalar parameter yet"));
	}
}

void UTDGameInstance::SetListeningDuck(float LinearGain)
{
	RainListeningDuck = FMath::Clamp(LinearGain, 0.f, 1.f);
	if (UWorld* World = GetWorld())
	{
		UpdateRainSound(World, 0.f);
	}
}

void UTDGameInstance::SetSleepAudioMuffle(float Muffle01)
{
	const float M = FMath::Clamp(Muffle01, 0.f, 1.f);
	RainSleepDuck = FMath::Lerp(1.f, 0.22f, M);
	UWorld* World = GetWorld();

	auto MuffleRain = [M](UAudioComponent* AC)
	{
		if (AC == nullptr)
		{
			return;
		}
		if (M > 0.01f)
		{
			AC->SetLowPassFilterEnabled(true);
			AC->SetLowPassFilterFrequency(FMath::Lerp(14000.f, 440.f, M));
		}
		else
		{
			AC->SetLowPassFilterFrequency(20000.f);
			AC->SetLowPassFilterEnabled(false);
		}
	};
	MuffleRain(RainOpenAudio);
	MuffleRain(RainUnderAudio);
	if (World != nullptr)
	{
		UpdateRainSound(World, 0.f);
	}

	if (M > 0.01f && World != nullptr)
	{
		auto ApplyMuffle = [this, M](UAudioComponent* AC)
		{
			if (AC == nullptr || !AC->IsPlaying())
			{
				return;
			}
			if (!SleepMuffledAudio.Contains(AC))
			{
				FSavedSleepAudio Saved;
				Saved.Volume = AC->VolumeMultiplier;
				Saved.LowPassHz = AC->LowPassFilterFrequency;
				Saved.bLowPass = AC->bEnableLowPassFilter;
				SleepMuffledAudio.Add(AC, Saved);
			}
			const FSavedSleepAudio& Orig = SleepMuffledAudio[AC];
			AC->SetLowPassFilterEnabled(true);
			AC->SetLowPassFilterFrequency(FMath::Lerp(Orig.bLowPass ? Orig.LowPassHz : 16000.f, 440.f, M));
			AC->SetVolumeMultiplier(Orig.Volume * FMath::Lerp(1.f, 0.25f, M));
		};
		for (TActorIterator<AAmbientSound> It(World); It; ++It)
		{
			ApplyMuffle(It->GetAudioComponent());
		}
		for (TActorIterator<ATDCamp> It(World); It; ++It)
		{
			TInlineComponentArray<UAudioComponent*> Comps(*It);
			for (UAudioComponent* AC : Comps)
			{
				ApplyMuffle(AC);
			}
		}
	}
	else if (M <= 0.01f && SleepMuffledAudio.Num() > 0)
	{
		for (const TPair<TWeakObjectPtr<UAudioComponent>, FSavedSleepAudio>& Pair : SleepMuffledAudio)
		{
			if (UAudioComponent* AC = Pair.Key.Get())
			{
				AC->SetVolumeMultiplier(Pair.Value.Volume);
				AC->SetLowPassFilterFrequency(Pair.Value.LowPassHz);
				AC->SetLowPassFilterEnabled(Pair.Value.bLowPass);
			}
		}
		SleepMuffledAudio.Reset();
	}
}

void UTDGameInstance::ApplyWeather(UWorld* World)
{
	if (UMaterialParameterCollection* Mpc = WeatherMpc.Get())
	{
		if (UMaterialParameterCollectionInstance* Inst = World->GetParameterCollectionInstance(Mpc))
		{
			Inst->SetScalarParameterValue(TEXT("Wetness"), WeatherCur.Wetness);
			Inst->SetScalarParameterValue(TEXT("Puddles"), WeatherCur.Puddles);
			Inst->SetScalarParameterValue(TEXT("Gloom"), WeatherCur.Gloom);
			if (!Inst->SetScalarParameterValue(TEXT("Rain"), WeatherCur.Rain) && (WeatherTarget.Rain > 0.f || WeatherCur.Rain > 0.f) && !bWarnedNoRainParam)
			{
				bWarnedNoRainParam = true;
				UE_LOG(LogTemp, Warning, TEXT("[TD weather] MPC_TD_Weather has no Rain scalar parameter yet"));
			}
			if (WeatherCur.Night > 0.f && !Inst->SetScalarParameterValue(TEXT("Night"), WeatherCur.Night) && !bWarnedNoNightParam)
			{
				bWarnedNoNightParam = true;
				UE_LOG(LogTemp, Warning, TEXT("[TD weather] MPC_TD_Weather has no Night scalar parameter yet"));
			}
			else if (WeatherCur.Night <= 0.f)
			{
				Inst->SetScalarParameterValue(TEXT("Night"), 0.f);
			}
			if (WeatherCur.Blackout > 0.f && !Inst->SetScalarParameterValue(TEXT("Blackout"), WeatherCur.Blackout) && !bWarnedNoBlackoutParam)
			{
				bWarnedNoBlackoutParam = true;
				UE_LOG(LogTemp, Warning, TEXT("[TD weather] MPC_TD_Weather has no Blackout scalar parameter yet"));
			}
			else if (WeatherCur.Blackout <= 0.f)
			{
				Inst->SetScalarParameterValue(TEXT("Blackout"), 0.f);
			}
		}
	}

	if (bWeatherLeaveLightsAlone)
	{
		return;
	}

	// The cloud dome (its material follows Gloom) has the brightness and the tint of an overcast sky, and the sky light's
	// real-time capture sees it, so these only take the sun away and thicken the air (numbers measured in the game).
	const float G = FMath::Clamp(WeatherCur.Gloom, 0.f, 1.f);
	for (const TPair<TWeakObjectPtr<UActorComponent>, FTDDryLight>& Pair : WeatherDry)
	{
		UActorComponent* C = Pair.Key.Get();
		if (C == nullptr)
		{
			continue;
		}
		const FTDDryLight& D = Pair.Value;
		if (UDirectionalLightComponent* Sun = Cast<UDirectionalLightComponent>(C))
		{
			Sun->SetIntensity(FMath::Lerp(D.A, D.A * 0.03f, G));                             // behind thick cloud
			Sun->SetLightSourceAngle(FMath::Lerp(D.B, 30.f, G));                             // shadows all but gone
			Sun->SetLightColor(FMath::Lerp(D.Color, FLinearColor(0.80f, 0.86f, 0.95f), G));  // cold daylight
		}
		else if (USkyLightComponent* Sky = Cast<USkyLightComponent>(C))
		{
			Sky->SetIntensity(D.A);
			Sky->SetLightColor(FMath::Lerp(D.Color, FLinearColor::White, G));                // the dome brings the tint
		}
		else if (UExponentialHeightFogComponent* Fog = Cast<UExponentialHeightFogComponent>(C))
		{
			// wet air: the far streets go grey, falling rain closes them in; the haze starts 5 m off, in the cloud's grey
			Fog->SetFogDensity(FMath::Lerp(D.A, D.A * FMath::Lerp(2.5f, 5.f, FMath::Clamp(WeatherCur.Rain, 0.f, 1.f)), G));
			Fog->SetStartDistance(FMath::Lerp(D.B, 500.f, G));
			Fog->SetFogInscatteringColor(FMath::Lerp(D.Color, FLinearColor(0.72f, 0.76f, 0.80f), G));
		}
	}

	if (APostProcessVolume* V = WeatherPP.Get())
	{
		V->BlendWeight = G;
		if (!bWeatherEasing && G <= 0.001f)
		{
			V->Destroy();
			WeatherPP.Reset();
		}
	}
}

void UTDGameInstance::UpdateRainSound(UWorld* World, float DeltaTime)
{
	const float RainLevel = FMath::Clamp(WeatherCur.Rain, 0.f, 1.f);
	if (RainLevel <= 0.002f && WeatherTarget.Rain <= 0.f)
	{
		StopRainSound();
		return;
	}

	if (!bTriedRainOpen)
	{
		bTriedRainOpen = true;
		RainOpenSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Weather/S_TD_Rain_Open.S_TD_Rain_Open"), nullptr, LOAD_NoWarn);
		if (RainOpenSound == nullptr)
		{
			UE_LOG(LogTemp, Warning, TEXT("[TD weather] missing rain sound /Game/TheDrop/Audio/Weather/S_TD_Rain_Open"));
		}
	}
	if (!bTriedRainUnder)
	{
		bTriedRainUnder = true;
		RainUnderSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Weather/S_TD_Rain_Under.S_TD_Rain_Under"), nullptr, LOAD_NoWarn);
		if (RainUnderSound == nullptr)
		{
			UE_LOG(LogTemp, Warning, TEXT("[TD weather] missing rain sound /Game/TheDrop/Audio/Weather/S_TD_Rain_Under"));
		}
	}

	// Trace straight up ~40 m from the camera a few times a second to tell clear sky from a roof overhead.
	RainTraceCountdown -= DeltaTime;
	if (!bRainShelterInit || RainTraceCountdown <= 0.f)
	{
		RainTraceCountdown = RainShelterTraceInterval;
		const APlayerController* PC = World->GetFirstPlayerController();
		const AActor* ViewTarget = PC != nullptr ? PC->GetViewTarget() : nullptr;
		const APawn* Pawn = PC != nullptr ? PC->GetPawn() : nullptr;
		FVector CamLoc = FVector::ZeroVector;
		bool bHaveCam = false;
		if (PC != nullptr && PC->PlayerCameraManager != nullptr)
		{
			CamLoc = PC->PlayerCameraManager->GetCameraLocation();
			bHaveCam = true;
		}
		else if (Pawn != nullptr)
		{
			CamLoc = Pawn->GetPawnViewLocation();
			bHaveCam = true;
		}
		if (bHaveCam)
		{
			FCollisionQueryParams Params(SCENE_QUERY_STAT(TDRainShelter), false);
			if (Pawn != nullptr)
			{
				Params.AddIgnoredActor(Pawn);
			}
			if (ViewTarget != nullptr)
			{
				Params.AddIgnoredActor(ViewTarget);
			}
			FHitResult Hit;
			const FVector From = CamLoc + FVector(0.f, 0.f, 15.f);
			const bool bUnder = World->LineTraceSingleByChannel(Hit, From, From + FVector(0.f, 0.f, RainShelterTraceCm), ECC_Visibility, Params);
			if (!bRainShelterInit)
			{
				bRainShelterInit = true;
				bRainSheltered = bUnder;
				RainShelterMix = bUnder ? 1.f : 0.f;
				UE_LOG(LogTemp, Display, TEXT("[TD weather] rain shelter: %s"), bUnder ? TEXT("under roof") : TEXT("open sky"));
			}
			else if (bUnder != bRainSheltered)
			{
				bRainSheltered = bUnder;
				UE_LOG(LogTemp, Display, TEXT("[TD weather] rain shelter: %s"), bUnder ? TEXT("under roof") : TEXT("open sky"));
			}
		}
	}

	const float TargetMix = bRainSheltered ? 1.f : 0.f;
	RainShelterMix = FMath::FInterpConstantTo(RainShelterMix, TargetMix, DeltaTime, 1.f / RainShelterFadeSeconds);

	auto DriveLoop = [World](USoundBase* Sound, TObjectPtr<UAudioComponent>& Comp, float Volume)
	{
		if (Sound == nullptr)
		{
			return;
		}
		if (Volume <= 0.002f)
		{
			if (Comp != nullptr && Comp->IsPlaying())
			{
				Comp->Stop();
			}
			return;
		}
		if (Comp == nullptr)
		{
			Comp = UGameplayStatics::CreateSound2D(World, Sound, Volume, 1.f, 0.f, nullptr, false, false);
			if (Comp == nullptr)
			{
				return;
			}
		}
		if (!Comp->IsPlaying())
		{
			Comp->Play();
		}
		Comp->SetVolumeMultiplier(Volume);
	};
	DriveLoop(RainOpenSound, RainOpenAudio, RainLevel * (1.f - RainShelterMix) * RainListeningDuck * RainSleepDuck);
	DriveLoop(RainUnderSound, RainUnderAudio, RainLevel * RainShelterMix * RainListeningDuck * RainSleepDuck);
}

void UTDGameInstance::TickWeather(float DeltaTime)
{
	UWorld* World = GetWorld();
	if (World == nullptr || !World->IsGameWorld() || World->IsPaused())
	{
		return;
	}
	if (WeatherWorld.IsValid() && WeatherWorld.Get() != World)
	{
		StopRainSound();
		WeatherDry.Reset();
		WeatherPP.Reset();
		WeatherCur = FTDWeatherValues{};
		WeatherTarget = FTDWeatherValues{};
		bWeatherEasing = false;
		bWeatherLeaveLightsAlone = false;
		WeatherWorld.Reset();
		return;
	}
	if (!bWeatherEasing && WeatherCur.Rain <= 0.002f && WeatherTarget.Rain <= 0.f
		&& (RainOpenAudio == nullptr || !RainOpenAudio->IsPlaying())
		&& (RainUnderAudio == nullptr || !RainUnderAudio->IsPlaying()))
	{
		return;
	}

	if (bWeatherEasing)
	{
		WeatherEaseElapsed += FMath::Max(0.f, DeltaTime);
		const float Raw = FMath::Clamp(WeatherEaseElapsed / WeatherEaseSeconds, 0.f, 1.f);
		const float Alpha = FMath::SmoothStep(0.f, 1.f, Raw);
		WeatherCur.Wetness = FMath::Lerp(WeatherFrom.Wetness, WeatherTarget.Wetness, Alpha);
		WeatherCur.Puddles = FMath::Lerp(WeatherFrom.Puddles, WeatherTarget.Puddles, Alpha);
		WeatherCur.Gloom = FMath::Lerp(WeatherFrom.Gloom, WeatherTarget.Gloom, Alpha);
		WeatherCur.Rain = FMath::Lerp(WeatherFrom.Rain, WeatherTarget.Rain, Alpha);
		if (Raw >= 1.f)
		{
			bWeatherEasing = false;
			UE_LOG(LogTemp, Display, TEXT("[TD weather] settled: wetness %.2f, puddles %.2f, gloom %.2f, rain %.2f"),
				WeatherCur.Wetness, WeatherCur.Puddles, WeatherCur.Gloom, WeatherCur.Rain);
		}
		ApplyWeather(World);
	}
	UpdateRainSound(World, DeltaTime);
}

// ------------------------------------------------------------------ pause menu and settings
void UTDGameInstance::SetRainPausedMuffle(bool bMuffled)
{
	if (bRainPausedMuffle == bMuffled)
	{
		return;
	}
	bRainPausedMuffle = bMuffled;
	auto ApplyToRain = [bMuffled](UAudioComponent* AC)
	{
		if (AC == nullptr)
		{
			return;
		}
		if (bMuffled && AC->IsPlaying())
		{
			AC->SetUISound(true);
			AC->SetLowPassFilterEnabled(true);
			AC->SetLowPassFilterFrequency(480.f);
			AC->SetVolumeMultiplier(AC->VolumeMultiplier * 0.38f);
		}
		else if (!bMuffled)
		{
			AC->SetLowPassFilterFrequency(20000.f);
			AC->SetLowPassFilterEnabled(false);
			AC->SetUISound(false);
		}
	};
	ApplyToRain(RainOpenAudio);
	ApplyToRain(RainUnderAudio);
	if (!bMuffled)
	{
		if (UWorld* World = GetWorld())
		{
			UpdateRainSound(World, 0.f);
		}
	}
}

bool UTDGameInstance::CanOpenPauseFromInput() const
{
	UWorld* World = GetWorld();
	if (World == nullptr || !World->IsGameWorld() || !World->HasBegunPlay() || World->IsPaused())
	{
		return false;
	}
	if (Pause.IsValid() || Home.IsValid() || End.IsValid() || bHomeWanted || bShowing || bTravelling)
	{
		return false;
	}
	if (IsMoviePlayerEnabled() && GetMoviePlayer()->IsMovieCurrentlyPlaying())
	{
		return false;
	}
	APlayerController* PC = World->GetFirstPlayerController();
	APawn* Pawn = PC != nullptr ? PC->GetPawn() : nullptr;
	if (PC == nullptr || Pawn == nullptr)
	{
		return false;
	}
	if (const UTDPaperJournalComponent* Journal = Pawn->FindComponentByClass<UTDPaperJournalComponent>())
	{
		if (Journal->IsOpen())
		{
			return false;
		}
	}
	if (const UTDCraftingComponent* Crafting = Pawn->FindComponentByClass<UTDCraftingComponent>())
	{
		if (Crafting->IsOpen())
		{
			return false;
		}
	}
	if (const UTDTiredComponent* Tired = Pawn->FindComponentByClass<UTDTiredComponent>())
	{
		if (Tired->IsSleeping())
		{
			return false;
		}
	}
	for (TActorIterator<ATDWorkbench> It(World); It; ++It)
	{
		if (It->IsOpen())
		{
			return false;
		}
	}
	if (TActorIterator<ATDCutscene>(World))
	{
		return false;        // holding the same key skips it
	}
	return true;
}

void UTDGameInstance::OpenPauseMenu()
{
	if (Pause.IsValid() || !CanOpenPauseFromInput())
	{
		return;
	}
	UWorld* World = GetWorld();
	APlayerController* PC = World != nullptr ? World->GetFirstPlayerController() : nullptr;
	if (World == nullptr || PC == nullptr || GEngine == nullptr || GEngine->GameViewport == nullptr)
	{
		return;
	}

	const FString MapShort = UGameplayStatics::GetCurrentLevelName(World);
	const FTDLoadingSpot* Spot = FindSpot(MapShort);
	FString Kicker;
	if (Spot != nullptr)
	{
		Kicker = Spot->Depth.IsEmpty() ? Spot->Place : FString::Printf(TEXT("%s   \u00B7   %s"), *Spot->Place, *Spot->Depth);
	}
	else
	{
		Kicker = MapShort.ToUpper();
	}

	SetRainPausedMuffle(true);
	FTDSettings::SetPausedAudioMuffle(true, World);
	UGameplayStatics::SetGamePaused(World, true);

	SAssignNew(Pause, STDPauseMenu)
		.PlaceKicker(FText::FromString(Kicker))
		.HasCamp(HasCamp())
		.OnAction(FTDPauseAction::CreateUObject(this, &UTDGameInstance::PauseAction));
	GEngine->GameViewport->AddViewportWidgetContent(Pause.ToSharedRef(), 110);
	if (const APawn* Who = PC->GetPawn())
	{
		if (UTDInteractionComponent* Interaction = Who->FindComponentByClass<UTDInteractionComponent>())
		{
			Interaction->SetScreenShown(false);
		}
	}

	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Pause);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(true);
	UE_LOG(LogTemp, Display, TEXT("[TD pause] paused in %s (camp: %s)"), *MapShort, HasCamp() ? *CampName : TEXT("none"));
}

void UTDGameInstance::ClosePauseMenu(bool bRestoreGameInput)
{
	if (Pause.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Pause.ToSharedRef());
	}
	const bool bWasOpen = Pause.IsValid();
	Pause.Reset();

	UWorld* World = GetWorld();
	if (World != nullptr && World->IsGameWorld())
	{
		UGameplayStatics::SetGamePaused(World, false);
	}
	if (const APawn* Who = World != nullptr ? UGameplayStatics::GetPlayerPawn(World, 0) : nullptr)
	{
		if (UTDInteractionComponent* Interaction = Who->FindComponentByClass<UTDInteractionComponent>())
		{
			Interaction->SetScreenShown(true);
		}
	}
	FTDSettings::SetPausedAudioMuffle(false, World);
	SetRainPausedMuffle(false);

	if (bRestoreGameInput && World != nullptr)
	{
		if (APlayerController* PC = World->GetFirstPlayerController())
		{
			PC->SetInputMode(FInputModeGameOnly());
			PC->SetShowMouseCursor(false);
		}
		if (FSlateApplication::IsInitialized())
		{
			FSlateApplication::Get().SetAllUserFocusToGameViewport();
		}
	}
	if (bWasOpen)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD pause] resumed"));
	}
}

void UTDGameInstance::PressPauseKey(const FKey& Key)
{
	if (Pause.IsValid())
	{
		Pause->Press(Key);
	}
}

void UTDGameInstance::PauseAction(int32 Action)
{
	UWorld* World = GetWorld();
	APlayerController* PC = World != nullptr ? World->GetFirstPlayerController() : nullptr;
	if (Action == 0)
	{
		ClosePauseMenu(true);
		return;
	}
	if (Action == 1)
	{
		ClosePauseMenu(true);
		if (!HasCamp() || World == nullptr)
		{
			return;
		}
		const FString Here = UGameplayStatics::GetCurrentLevelName(World);
		if (CampLevel.Equals(Here, ESearchCase::IgnoreCase))
		{
			if (PC != nullptr && WakeAtCamp(PC->GetPawn()))
			{
				if (PC->PlayerCameraManager != nullptr)
				{
					PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.7f, FLinearColor::Black, true, false);
				}
			}
		}
		else
		{
			bWakeAtCampOnLoad = true;
			if (!TravelTo(CampLevel, 0.8f))
			{
				bWakeAtCampOnLoad = false;
			}
		}
		return;
	}
	if (Action == 2)
	{
		ClosePauseMenu(false);
		GoHome();
	}
}

void UTDGameInstance::GoHome()
{
	UWorld* World = GetWorld();
	APlayerController* PC = World != nullptr ? World->GetFirstPlayerController() : nullptr;
	if (World == nullptr)
	{
		return;
	}
	const FString Here = UGameplayStatics::GetCurrentLevelName(World);
	if (Here.Equals(TEXT("L_HalloranCourt"), ESearchCase::IgnoreCase))
	{
		if (PC != nullptr)
		{
			PC->ResetIgnoreInputFlags();
			if (PC->PlayerCameraManager != nullptr)
			{
				PC->PlayerCameraManager->StopCameraFade();
			}
		}
		ShowHomeScreen();
	}
	else if (FPackageName::DoesPackageExist(TEXT("/Game/TheDrop/Maps/L_HalloranCourt")))
	{
		bHomeWanted = true;
		if (!HomeEliHuman.IsNull() && !HomeEliLoading.IsValid())
		{
			const TArray<FSoftObjectPath> Paths = { HomeEliHuman, HomeEliKit, HomeEliHelmet, HomeEliIdle };
			HomeEliLoading = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths, FStreamableDelegate());
		}
		if (!TravelTo(TEXT("L_HalloranCourt"), 0.8f))
		{
			bHomeWanted = false;
			ShowHomeScreen();
		}
	}
	else
	{
		ShowHomeScreen();
	}
}

void UTDGameInstance::TD_End()
{
	UWorld* World = GetWorld();
	APlayerController* PC = World != nullptr ? World->GetFirstPlayerController() : nullptr;
	if (End.IsValid())
	{
		EndCardDone();      // a second time: on, as with a key
		return;
	}
	if (PC == nullptr || GEngine == nullptr || GEngine->GameViewport == nullptr)
	{
		GoHome();
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD travel] that was the last mission there is"));
	// the small public build ends with the film after the first mission: nobody has heard anything knock yet
	const bool bAfterFilm = UGameplayStatics::GetCurrentLevelName(this).Equals(TEXT("L_C_Collapse"), ESearchCase::IgnoreCase);
	SAssignNew(End, STDEndCard)
		.Kicker(bAfterFilm ? NSLOCTEXT("TDEnd", "KickerEarly", "THE DROP  \u00B7  EARLY BUILD") : NSLOCTEXT("TDEnd", "Kicker", "THE DROP  \u00B7  PLAYTEST"))
		.Title(NSLOCTEXT("TDEnd", "Title", "TO BE CONTINUED"))
		.Words(bAfterFilm ? NSLOCTEXT("TDEnd", "WordsEarly", "Half of Low Bank has just gone down a hole.\nSomebody has to go in after it, and you have the rope.") : NSLOCTEXT("TDEnd", "Words", "This is as far as the rope goes for now.\nThe knocking under the floor has not stopped."))
		.Ask(bAfterFilm ? NSLOCTEXT("TDEnd", "AskEarly", "This is as far as the early build goes. The rest is being made.\nThank you for playing.") : NSLOCTEXT("TDEnd", "Ask", "Thank you for going down there.\nPlease tell whoever gave you this build what was tense,\nwhat was confusing, and where you got stuck."))
		.Key(NSLOCTEXT("TDEnd", "Key", "ANY KEY"))
		.OnDone(FSimpleDelegate::CreateUObject(this, &UTDGameInstance::EndCardDone));
	GEngine->GameViewport->AddViewportWidgetContent(End.ToSharedRef(), 120);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(End);
	PC->SetInputMode(Mode);
}

void UTDGameInstance::EndCardDone()
{
	if (End.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(End.ToSharedRef());
	}
	End.Reset();
	if (APlayerController* PC = GetWorld() != nullptr ? GetWorld()->GetFirstPlayerController() : nullptr)
	{
		PC->SetInputMode(FInputModeGameOnly());
	}
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
	GoHome();
}

void UTDGameInstance::TD_Pause(const FString& Action)
{
	const FString Cmd = Action.TrimStartAndEnd();
	if (Cmd.IsEmpty() || Cmd.Equals(TEXT("toggle"), ESearchCase::IgnoreCase))
	{
		if (Pause.IsValid())
		{
			ClosePauseMenu(true);
		}
		else
		{
			OpenPauseMenu();
		}
		return;
	}
	if (Cmd.Equals(TEXT("open"), ESearchCase::IgnoreCase))
	{
		OpenPauseMenu();
		return;
	}
	if (Cmd.Equals(TEXT("resume"), ESearchCase::IgnoreCase) || Cmd.Equals(TEXT("close"), ESearchCase::IgnoreCase))
	{
		ClosePauseMenu(true);
		return;
	}
	if (Cmd.Equals(TEXT("shot"), ESearchCase::IgnoreCase))
	{
		FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
		UE_LOG(LogTemp, Display, TEXT("[TD pause] requested screenshot (UI included)"));
		return;
	}
	if (Cmd.Equals(TEXT("status"), ESearchCase::IgnoreCase))
	{
		UWorld* W = GetWorld();
		APlayerController* PC = W != nullptr ? W->GetFirstPlayerController() : nullptr;
		APawn* P = PC != nullptr ? PC->GetPawn() : nullptr;
		UE_LOG(LogTemp, Display, TEXT("[TD pause] status: menu=%d worldPaused=%d settings=%d time=%.3f loc=%s"),
			Pause.IsValid() ? 1 : 0,
			(W != nullptr && W->IsPaused()) ? 1 : 0,
			(Pause.IsValid() && Pause->IsSettingsOpen()) ? 1 : 0,
			W != nullptr ? W->GetTimeSeconds() : 0.f,
			P != nullptr ? *P->GetActorLocation().ToCompactString() : TEXT("none"));
		return;
	}
	if (Cmd.Equals(TEXT("esc"), ESearchCase::IgnoreCase) || Cmd.Equals(TEXT("start"), ESearchCase::IgnoreCase))
	{
		const FKey SimKey = Cmd.Equals(TEXT("start"), ESearchCase::IgnoreCase) ? EKeys::Gamepad_Special_Right : EKeys::Escape;
		if (FSlateApplication::IsInitialized())
		{
			const uint32 KeyCode = SimKey == EKeys::Escape ? 27u : 0u;
			FKeyEvent DownEvent(SimKey, FModifierKeysState(), 0, false, KeyCode, KeyCode);
			FSlateApplication::Get().ProcessKeyDownEvent(DownEvent);
			FKeyEvent UpEvent(SimKey, FModifierKeysState(), 0, false, KeyCode, KeyCode);
			FSlateApplication::Get().ProcessKeyUpEvent(UpEvent);
			UE_LOG(LogTemp, Display, TEXT("[TD pause] synthesized %s -> menu=%d"), *SimKey.ToString(), Pause.IsValid() ? 1 : 0);
		}
		return;
	}
	if (!Pause.IsValid())
	{
		UE_LOG(LogTemp, Display, TEXT("[TD pause] pause menu is not open (use TD_Pause open first)"));
		return;
	}
	if (Cmd.Equals(TEXT("page0"), ESearchCase::IgnoreCase) || Cmd.Equals(TEXT("tab0"), ESearchCase::IgnoreCase))
	{
		Pause->OpenSettingsPage(0);
		return;
	}
	if (Cmd.Equals(TEXT("page1"), ESearchCase::IgnoreCase) || Cmd.Equals(TEXT("tab1"), ESearchCase::IgnoreCase))
	{
		Pause->OpenSettingsPage(1);
		return;
	}
	if (Cmd.Equals(TEXT("page2"), ESearchCase::IgnoreCase) || Cmd.Equals(TEXT("tab2"), ESearchCase::IgnoreCase))
	{
		Pause->OpenSettingsPage(2);
		return;
	}
	const FKey Pressed = Cmd.Equals(TEXT("up"), ESearchCase::IgnoreCase) ? EKeys::Up
		: Cmd.Equals(TEXT("down"), ESearchCase::IgnoreCase) ? EKeys::Down
		: Cmd.Equals(TEXT("left"), ESearchCase::IgnoreCase) ? EKeys::Left
		: Cmd.Equals(TEXT("right"), ESearchCase::IgnoreCase) ? EKeys::Right
		: Cmd.Equals(TEXT("q"), ESearchCase::IgnoreCase) ? EKeys::Q
		: Cmd.Equals(TEXT("e"), ESearchCase::IgnoreCase) ? EKeys::E
		: Cmd.Equals(TEXT("back"), ESearchCase::IgnoreCase) ? EKeys::BackSpace
		: EKeys::Enter;
	Pause->Press(Pressed);
	UE_LOG(LogTemp, Display, TEXT("[TD pause] pressed %s"), *Pressed.ToString());
}

void UTDGameInstance::TD_Set(const FString& Name, const FString& Value)
{
	FString Summary;
	const bool bOk = FTDSettings::ApplyConsoleSet(Name, Value, GetWorld(), Summary);
	if (bOk)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD settings] %s"), *Summary);
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD settings] %s"), *Summary);
	}
}

void UTDGameInstance::TD_RealLater(float Seconds, const FString& Command)
{
	FTDRealLaterCmd Entry;
	Entry.RunAt = FPlatformTime::Seconds() + FMath::Max(0.0, static_cast<double>(Seconds));
	Entry.Command = Command.Replace(TEXT("+"), TEXT(" "));
	RealLater.Add(Entry);
}
