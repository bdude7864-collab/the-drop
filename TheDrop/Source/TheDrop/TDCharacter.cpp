// THE DROP - player character base class.
#include "TDCharacter.h"

#include "Rope/TDRopeComponent.h"
#include "Rope/TDRiggingComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Mission/TDMissionBridge.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Mission/TDCallOutComponent.h"
#include "Mission/TDSetPieceTaken.h"
#include "World/TDSlideZone.h"
#include "World/TDTipSlab.h"
#include "World/TDEmergencyLights.h"
#include "Body/TDLookCloserComponent.h"
#include "Body/TDColdComponent.h"
#include "Body/TDGasMonitorComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Body/TDHeadMotionComponent.h"
#include "Creature/TDJumpscareComponent.h"
#include "Body/TDFootstepComponent.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDNerveComponent.h"
#include "Body/TDTiredComponent.h"
#include "Interaction/TDInteractionComponent.h"
#include "Inventory/TDInventoryComponent.h"
#include "Inventory/TDCraftingComponent.h"
#include "Inventory/TDLootContainer.h"
#include "Inventory/TDThrownLight.h"
#include "Camp/TDCamp.h"
#include "Radio/TDRadioComponent.h"
#include "Radio/TDRadioStations.h"
#include "Gear/TDPistolComponent.h"
#include "Inventory/TDWorkbenchActor.h"
#include "Creature/TDGlim.h"
#include "Creature/TDLooter.h"
#include "Talk/TDTalkComponent.h"
#include "Gear/TDHeadLampComponent.h"
#include "Papers/TDPaperJournalComponent.h"
#include "Papers/TDPaperTypes.h"
#include "Playtest/TDPlaytestLogComponent.h"
#include "UI/TDGameInstance.h"
#include "Engine/DataTable.h"
#include "CollisionQueryParams.h"
#include "Components/CapsuleComponent.h"
#include "EnhancedInputComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "GameFramework/PlayerController.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "UObject/ConstructorHelpers.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"

ATDCharacter::ATDCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	PrimaryActorTick.bCanEverTick = true;   // the mantle moves the body in Tick

	Rope = CreateDefaultSubobject<UTDRopeComponent>(TEXT("Rope"));
	Rigging = CreateDefaultSubobject<UTDRiggingComponent>(TEXT("Rigging"));
	Injury = CreateDefaultSubobject<UTDInjuryComponent>(TEXT("Injury"));
	HeadMotion = CreateDefaultSubobject<UTDHeadMotionComponent>(TEXT("HeadMotion"));
	Hands = CreateDefaultSubobject<UTDHandsComponent>(TEXT("Hands"));
	Hands->SetupAttachment(GetCapsuleComponent());
	Nerves = CreateDefaultSubobject<UTDNerveComponent>(TEXT("Nerves"));
	Cold = CreateDefaultSubobject<UTDColdComponent>(TEXT("Cold"));
	Tired = CreateDefaultSubobject<UTDTiredComponent>(TEXT("Tired"));
	Footsteps = CreateDefaultSubobject<UTDFootstepComponent>(TEXT("Footsteps"));
	Jumpscare = CreateDefaultSubobject<UTDJumpscareComponent>(TEXT("Jumpscare"));
	Interaction = CreateDefaultSubobject<UTDInteractionComponent>(TEXT("Interaction"));
	Inventory = CreateDefaultSubobject<UTDInventoryComponent>(TEXT("Inventory"));
	Journal = CreateDefaultSubobject<UTDPaperJournalComponent>(TEXT("Journal"));
	Crafting = CreateDefaultSubobject<UTDCraftingComponent>(TEXT("Crafting"));
	HeadLamp = CreateDefaultSubobject<UTDHeadLampComponent>(TEXT("HeadLamp"));
	LookCloser = CreateDefaultSubobject<UTDLookCloserComponent>(TEXT("LookCloser"));
	Gas = CreateDefaultSubobject<UTDGasMonitorComponent>(TEXT("Gas"));
	Radio = CreateDefaultSubobject<UTDRadioComponent>(TEXT("Radio"));
	Pistol = CreateDefaultSubobject<UTDPistolComponent>(TEXT("Pistol"));
	Talk = CreateDefaultSubobject<UTDTalkComponent>(TEXT("Talk"));
	CallOut = CreateDefaultSubobject<UTDCallOutComponent>(TEXT("CallOut"));
	PlaytestLog = CreateDefaultSubobject<UTDPlaytestLogComponent>(TEXT("PlaytestLog"));

	// Default crouch action (created by td_ue_setup_character.py); a Blueprint can still override it.
	static ConstructorHelpers::FObjectFinder<UInputAction> CrouchActionFinder(TEXT("/Game/TheDrop/Input/IA_Crouch.IA_Crouch"));
	if (CrouchActionFinder.Succeeded())
	{
		CrouchAction = CrouchActionFinder.Object;
	}
	static ConstructorHelpers::FObjectFinder<UInputAction> JogActionFinder(TEXT("/Game/TheDrop/Input/IA_Jog.IA_Jog"));
	if (JogActionFinder.Succeeded())
	{
		JogAction = JogActionFinder.Object;
	}
	static ConstructorHelpers::FObjectFinder<UInputAction> InteractFinder(TEXT("/Game/TheDrop/Input/IA_Interact.IA_Interact"));
	if (InteractFinder.Succeeded())
	{
		InteractAction = InteractFinder.Object;
	}
	static ConstructorHelpers::FObjectFinder<UInputAction> JournalFinder(TEXT("/Game/TheDrop/Input/IA_Journal.IA_Journal"));
	if (JournalFinder.Succeeded())
	{
		JournalAction = JournalFinder.Object;
	}

	// A real body instead of the template's (6 m/s walk, 0.9 m jump, steering and braking in mid-air).
	// td_ue_setup_character.py copies these into BP_FirstPersonCharacter so the Blueprint doesn't override them.
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->GetNavAgentPropertiesRef().bCanCrouch = true;
		Move->MaxWalkSpeed = WalkSpeed;
		Move->MaxWalkSpeedCrouched = CrouchSpeed;
		Move->MaxAcceleration = 800.f;              // walking pace in about 0.2 s, a jog in 0.4 s
		Move->BrakingDecelerationWalking = 800.f;
		Move->JumpZVelocity = 300.f;                // a 46 cm standing jump with a harness and kit on
		Move->AirControl = 0.05f;                   // in the air you can only shift your weight...
		Move->BrakingDecelerationFalling = 0.f;     // ...and you keep your speed: no braking in mid-air
		Move->FallingLateralFriction = 0.f;
		Move->Mass = 85.f;                          // the same body as on the rope (UTDRopeComponent::ClimberMassKg)
		Move->SetCrouchedHalfHeight(60.f);          // a crouch-walk is about 1.2 m tall, not the template's 0.8 m crawl
	}
	CrouchedEyeHeight = 45.f;                       // 1.05 m above the soles (UTDHeadMotionComponent::CrouchedEyeHeight)
}

void ATDCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (EnhancedInput != nullptr && CrouchAction != nullptr)
	{
		EnhancedInput->BindAction(CrouchAction, ETriggerEvent::Started, this, &ATDCharacter::OnCrouchStarted);
		EnhancedInput->BindAction(CrouchAction, ETriggerEvent::Completed, this, &ATDCharacter::OnCrouchCompleted);
	}
	if (EnhancedInput != nullptr && JogAction != nullptr)
	{
		EnhancedInput->BindAction(JogAction, ETriggerEvent::Started, this, &ATDCharacter::OnJogStarted);
		EnhancedInput->BindAction(JogAction, ETriggerEvent::Completed, this, &ATDCharacter::OnJogCompleted);
	}
	if (EnhancedInput != nullptr && InteractAction != nullptr)
	{
		EnhancedInput->BindAction(InteractAction, ETriggerEvent::Started, this, &ATDCharacter::OnInteract);
		EnhancedInput->BindAction(InteractAction, ETriggerEvent::Completed, this, &ATDCharacter::OnInteractReleased);
		EnhancedInput->BindAction(InteractAction, ETriggerEvent::Canceled, this, &ATDCharacter::OnInteractReleased);
	}
	if (EnhancedInput != nullptr && JournalAction != nullptr)
	{
		EnhancedInput->BindAction(JournalAction, ETriggerEvent::Started, this, &ATDCharacter::OnJournal);
	}
}

void ATDCharacter::OnInteract(const FInputActionValue& Value)
{
	if (Interaction != nullptr)
	{
		Interaction->InteractPressed();
	}
}

void ATDCharacter::OnInteractReleased(const FInputActionValue& Value)
{
	if (Interaction != nullptr)
	{
		Interaction->InteractReleased();
	}
}

void ATDCharacter::OnJournal(const FInputActionValue& Value)
{
	if (Journal != nullptr)
	{
		Journal->ToggleJournal();
	}
}

void ATDCharacter::TD_ReadPaper(const FString& Id)
{
	if (Journal != nullptr)
	{
		Journal->Collect(FName(*Id));
	}
}

void ATDCharacter::TD_GiveAllPapers()
{
	UTDGameInstance* GI = GetGameInstance<UTDGameInstance>();
	UDataTable* Table = TDPapers::Table();
	if (GI != nullptr && Table != nullptr)
	{
		for (const FName& Id : Table->GetRowNames())
		{
			GI->FindPaper(Id);
		}
	}
}

void ATDCharacter::TD_Journal()
{
	if (Journal != nullptr)
	{
		Journal->ToggleJournal();
	}
}

void ATDCharacter::TD_Inventory()
{
	if (Inventory != nullptr)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD inventory] %s"), *Inventory->Describe());
	}
}

void ATDCharacter::TD_Give(const FString& Item, int32 Count)
{
	if (Inventory == nullptr)
	{
		return;
	}
	const UEnum* Items = StaticEnum<ETDItem>();
	if (Item.Equals(TEXT("all"), ESearchCase::IgnoreCase))
	{
		for (int32 I = 0; I <= static_cast<int32>(ETDItem::Ammo); ++I)
		{
			Inventory->Add(static_cast<ETDItem>(I), TDItems::Carry(static_cast<ETDItem>(I)) == 999 ? 20 : 99);
		}
	}
	else
	{
		const int64 Value = Items->GetValueByNameString(Item);
		if (Value == INDEX_NONE)
		{
			UE_LOG(LogTemp, Warning, TEXT("[TD inventory] no item called %s"), *Item);
			return;
		}
		Inventory->Add(static_cast<ETDItem>(Value), Count);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD inventory] %s"), *Inventory->Describe());
}

void ATDCharacter::TD_Hurt(float SpeedIntoGlassMps)
{
	if (Injury != nullptr)
	{
		Injury->CutByGlass(SpeedIntoGlassMps);
	}
}

void ATDCharacter::TD_Backpack(const FString& Action)
{
	if (Crafting == nullptr)
	{
		return;
	}
	if (Action.Equals(TEXT("close"), ESearchCase::IgnoreCase))
	{
		Crafting->Close();
		return;
	}
	Crafting->Open();
	if (Action.Equals(TEXT("treat"), ESearchCase::IgnoreCase))
	{
		Crafting->Treat();
	}
	else if (Action.IsNumeric())
	{
		Crafting->Make(FCString::Atoi(*Action) - 1);
	}
}

void ATDCharacter::TD_Lamp(const FString& Mode)
{
	if (HeadLamp == nullptr)
	{
		return;
	}
	if (Mode.Equals(TEXT("swap"), ESearchCase::IgnoreCase))
	{
		HeadLamp->StartSwap();
		return;
	}
	if (Mode.Equals(TEXT("why"), ESearchCase::IgnoreCase))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD lamp] %s"), *HeadLamp->WhyDim());
		return;
	}
	HeadLamp->SetMode(Mode.Equals(TEXT("white"), ESearchCase::IgnoreCase) ? TD::Gear::LampMode::White
		: Mode.Equals(TEXT("red"), ESearchCase::IgnoreCase) ? TD::Gear::LampMode::Red : TD::Gear::LampMode::Off);
}

void ATDCharacter::TD_DarkEV(float EV)
{
	if (HeadLamp != nullptr)
	{
		HeadLamp->SetDarkestExposure(EV);
		UE_LOG(LogTemp, Display, TEXT("[TD lamp] darkest exposure EV %.1f"), EV);
	}
}

void ATDCharacter::TD_GlimGlow(float Lumens, float Forward, float Up, float Radius)
{
	for (TActorIterator<ATDGlim> It(GetWorld()); It; ++It)
	{
		It->SetGlow(Lumens, FVector(Forward, 0.f, Up), Radius);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD glim] glow %.2f lm at %.0f forward, %.0f up, from a %.0f cm ball"), Lumens, Forward, Up, Radius);
}

void ATDCharacter::TD_Throw(const FString& What)
{
	if (Crafting != nullptr)
	{
		Crafting->Throw(What.Equals(TEXT("lure"), ESearchCase::IgnoreCase) ? ETDLightKind::Lure
			: What.Equals(TEXT("rescue"), ESearchCase::IgnoreCase) ? ETDLightKind::RescueFlare : ETDLightKind::RedFlare);
	}
}

void ATDCharacter::TD_Cache(bool bJammed)
{
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	const FVector Where = GetActorLocation() + GetActorForwardVector() * 80.f - FVector(0.f, 0.f, 85.f);
	if (ATDLootContainer* Can = GetWorld()->SpawnActor<ATDLootContainer>(Where, GetActorRotation(), Params))
	{
		Can->bJammed = bJammed;
		Can->Interact(this);
	}
}

void ATDCharacter::TD_PistolCache()
{
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	const FVector Where = GetActorLocation() + GetActorForwardVector() * 80.f - FVector(0.f, 0.f, 85.f);
	if (ATDLootContainer* Can = GetWorld()->SpawnActor<ATDLootContainer>(Where, GetActorRotation(), Params))
	{
		Can->bHoldsPistol = true;
		Can->Interact(this);
	}
}

void ATDCharacter::TD_Radio(const FString& LineId)
{
	if (Radio == nullptr)
	{
		return;
	}
	if (LineId.Equals(TEXT("test"), ESearchCase::IgnoreCase))
	{
		Radio->SayText(NSLOCTEXT("TDRadio", "TestWho", "Radio"), NSLOCTEXT("TDRadio", "TestLine", "Radio check. One, two, three."));
		return;
	}
	Radio->Say(FName(*LineId));
}

void ATDCharacter::TD_Pistol()
{
	if (Pistol == nullptr)
	{
		return;
	}
	Pistol->Find();
	if (Inventory != nullptr)
	{
		Inventory->Add(ETDItem::Ammo, 15);
	}
	if (!Pistol->IsDrawn())
	{
		Pistol->ToggleDraw();
	}
}

void ATDCharacter::TD_PistolLook()
{
	if (Pistol != nullptr)
	{
		Pistol->SetInspect(!Pistol->IsInspecting());
	}
}

void ATDCharacter::TD_Shoot(const FString& At)
{
	if (Pistol == nullptr)
	{
		return;
	}
	if (At.Equals(TEXT("glim"), ESearchCase::IgnoreCase) && GetController() != nullptr)
	{
		const ATDGlim* Nearest = nullptr;
		for (TActorIterator<ATDGlim> It(GetWorld()); It; ++It)
		{
			if (Nearest == nullptr || FVector::DistSquared(It->GetActorLocation(), GetActorLocation())
				< FVector::DistSquared(Nearest->GetActorLocation(), GetActorLocation()))
			{
				Nearest = *It;
			}
		}
		if (Nearest != nullptr)
		{
			FVector Tail, Snout, Eye;
			FRotator Look;
			Nearest->GetBodyAxis(Tail, Snout);
			GetController()->GetPlayerViewPoint(Eye, Look);
			GetController()->SetControlRotation(((Tail + Snout) * 0.5f - Eye).Rotation());
			// the view turns on the next frame: fire then, down the sights as the player would see them
			GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [this]()
			{
				if (Pistol != nullptr)
				{
					Pistol->Fire();
				}
			}));
			return;
		}
	}
	Pistol->Fire();
}

void ATDCharacter::TD_Reload()
{
	if (Pistol != nullptr)
	{
		Pistol->Reload();
	}
}

void ATDCharacter::TD_ReloadLook(float Seconds, int32 RoundsLeft)
{
	if (Pistol != nullptr)
	{
		Pistol->SetReloadLook(Seconds, RoundsLeft == 0);
	}
}

void ATDCharacter::TD_Relay()
{
	if (Crafting != nullptr)
	{
		Crafting->SetRelay();
	}
}

void ATDCharacter::TD_RadioBase()
{
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	// 1.5 m ahead, standing on the ground you're standing on (its origin is the middle of a 3 m mast)
	const FVector Where = GetActorLocation() + LookingAlong() * 150.f
		+ FVector(0.f, 0.f, 150.f - GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	if (GetWorld()->SpawnActor<ATDRadioBase>(Where, FRotator::ZeroRotator, Params) != nullptr && Radio != nullptr)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD radio] base set at %s, signal here %.0f %%"), *Where.ToCompactString(), Radio->GetSignal() * 100.f);
	}
}

void ATDCharacter::TD_Camp()
{
	const FVector Where = GetActorLocation() + GetActorForwardVector() * 200.f
		- FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const FTransform At(FRotator(0.f, GetActorRotation().Yaw + 180.f, 0.f), Where);
	if (ATDCamp* Camp = GetWorld()->SpawnActorDeferred<ATDCamp>(ATDCamp::StaticClass(), At, nullptr, nullptr,
		ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn))
	{
		Camp->CampName = NSLOCTEXT("TDCamp", "TestCamp", "Test camp");
		UGameplayStatics::FinishSpawningActor(Camp, At);
	}
}

void ATDCharacter::TD_Bench(int32 Upgrade)
{
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	const FVector Where = GetActorLocation() + GetActorForwardVector() * 130.f - FVector(0.f, 0.f, 45.f);
	if (ATDWorkbench* Bench = GetWorld()->SpawnActor<ATDWorkbench>(Where, GetActorRotation(), Params))
	{
		Bench->Interact(this);
		if (Upgrade > 0)
		{
			Bench->Work(Upgrade - 1);
		}
	}
}

void ATDCharacter::TD_Glim(float Metres)
{
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	const FVector Ahead = LookingAlong();
	const FVector Where = GetActorLocation() + Ahead * Metres * 100.f;
	GetWorld()->SpawnActor<ATDGlim>(Where, (-Ahead).Rotation(), Params);
}

void ATDCharacter::TD_Talk(const FString& First)
{
	// with whoever is near enough (a looter, one of the crew), else with nobody
	AActor* Near = nullptr;
	for (TActorIterator<ATDLooter> It(GetWorld()); It; ++It)
	{
		if (FVector::Dist(It->GetActorLocation(), GetActorLocation()) <= It->TalkRange)
		{
			Near = *It;
			break;
		}
	}
	for (TActorIterator<ATDPerson> It(GetWorld()); It && Near == nullptr; ++It)
	{
		Near = FVector::Dist(It->GetActorLocation(), GetActorLocation()) <= 400.f ? *It : nullptr;
	}
	if (!Talk->Begin(FName(*First), Near))
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD talk] couldn't begin %s"), *First);
	}
}

void ATDCharacter::TD_Say(int32 Number)
{
	if (!Talk->Pick(Number - 1))
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD talk] no choice %d to pick just now"), Number);
	}
}

void ATDCharacter::TD_Use(const FString& What)
{
	AActor* Best = nullptr;
	double BestD = FMath::Square(400.0);
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		const ITDInteractable* Thing = Cast<ITDInteractable>(*It);
		if (Thing == nullptr || Thing->GetInteractVerb().IsEmpty())
		{
			continue;
		}
		const FString Names = Thing->GetInteractVerb().ToString() + TEXT(" ") + Thing->GetInteractName().ToString() + TEXT(" ") + It->GetClass()->GetName();
		const double D = FVector::DistSquared(It->GetActorLocation(), GetActorLocation());
		if (D < BestD && (What.IsEmpty() || Names.Contains(What)))
		{
			BestD = D;
			Best = *It;
		}
	}
	const bool bOk = Best != nullptr && Interaction != nullptr && Interaction->StartInteractOn(Best, true);
	UE_LOG(LogTemp, Display, TEXT("[TD use] %s: %s"), Best != nullptr ? *Best->GetName() : TEXT("nothing here"), bOk ? TEXT("begun") : TEXT("no"));
}

void ATDCharacter::TD_Walk(float Metres, float DegreesRight)
{
	DevWalkAlong = LookingAlong().RotateAngleAxis(DegreesRight, FVector::UpVector);
	DevWalkLeft = FMath::Max(0.f, Metres) * 100.f;
	DevWalkTime = 0.f;
	UE_LOG(LogTemp, Display, TEXT("[TD walk] %.1f m from %s"), Metres, *GetActorLocation().ToCompactString());
}

void ATDCharacter::TD_SetPiece()
{
	int32 N = 0;
	for (TActorIterator<ATDSetPieceTaken> It(GetWorld()); It; ++It)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD set piece] %s: you are at %s in its frame"), *It->GetName(), *It->PlayerLocal().ToCompactString());
		It->Fire();
		++N;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD set piece] %d let go"), N);
}

void ATDCharacter::TD_Slide(const FString& What)
{
	ATDSlideZone* Best = nullptr;
	double BestD = 1e18;
	for (TActorIterator<ATDSlideZone> It(GetWorld()); It; ++It)
	{
		const double D = FVector::DistSquared(It->GetActorLocation(), GetActorLocation());
		if (D < BestD)
		{
			BestD = D;
			Best = *It;
		}
	}
	if (Best == nullptr)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD slide] no debris slope in this level"));
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD slide] %s, %.0f m away; you are at %s in its frame"), *Best->GetName(), FMath::Sqrt(BestD) / 100.0,
		*Best->PlayerLocal().ToCompactString());
	if (What.Equals(TEXT("trickle"), ESearchCase::IgnoreCase))
	{
		Best->Trickle();
	}
	else
	{
		Best->Slide();
	}
}

void ATDCharacter::TD_Tip()
{
	ATDTipSlab* Best = nullptr;
	double BestD = 1e18;
	for (TActorIterator<ATDTipSlab> It(GetWorld()); It; ++It)
	{
		const double D = FVector::DistSquared(It->GetActorLocation(), GetActorLocation());
		if (D < BestD && !It->IsDown())
		{
			BestD = D;
			Best = *It;
		}
	}
	if (Best == nullptr)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD tip] no slab left to tip in this level"));
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD tip] %s, %.0f m away"), *Best->GetName(), FMath::Sqrt(BestD) / 100.0);
	Best->Tip();
}

void ATDCharacter::TD_Cold(float CoreC, float Wet)
{
	if (Cold == nullptr)
	{
		return;
	}
	if (CoreC > 0.f)
	{
		Cold->Set(CoreC, Wet);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD cold] %s"), *Cold->Describe());
}

void ATDCharacter::TD_Tired(float Breath, float AwakeHours, float Hunger, float Thirst)
{
	if (Tired == nullptr)
	{
		return;
	}
	if (Breath >= 0.f)
	{
		Tired->Set(Breath, AwakeHours, Hunger, Thirst);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD tired] %s"), *Tired->Describe());
}

void ATDCharacter::TD_Sleep(const FString& Arg)
{
	if (Tired == nullptr)
	{
		return;
	}
	if (Arg.Equals(TEXT("blink"), ESearchCase::IgnoreCase))
	{
		Tired->TriggerBlinkNow();
		UE_LOG(LogTemp, Display, TEXT("[TD sleep] triggered slow blink (%s)"), *Tired->Describe());
		return;
	}
	Tired->TrySleepFromConsole();
}

void ATDCharacter::TD_Gas(const FString& What, float Value)
{
	if (Gas == nullptr)
	{
		return;
	}
	if (What.Equals(TEXT("dose"), ESearchCase::IgnoreCase))
	{
		Gas->SetDose(Value);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD gas] breathing %.1f ppm, dose %.0f of %.0f ppm-min, LEL %.1f %%"),
		Gas->GetPpm(), Gas->GetDose(), Gas->BlackoutDose, Gas->GetLel());
}

void ATDCharacter::TD_Call()
{
	if (CallOut != nullptr)
	{
		CallOut->CallOut(true);
	}
}

void ATDCharacter::TD_Beacons(const FString& Mode)
{
	const bool bHasArg = Mode.Equals(TEXT("steady"), ESearchCase::IgnoreCase) || Mode.Equals(TEXT("turn"), ESearchCase::IgnoreCase);
	const bool bWantSteady = Mode.Equals(TEXT("steady"), ESearchCase::IgnoreCase);
	int32 Count = 0;
	for (TActorIterator<ATDEmergencyLights> It(GetWorld()); It; ++It)
	{
		if (bHasArg)
		{
			It->SetSteady(bWantSteady);
		}
		++Count;
		UE_LOG(LogTemp, Display, TEXT("[TD beacons] %s: %s (%.0f rpm)"), *It->GetName(), It->bSteady ? TEXT("steady") : TEXT("turn"), It->Rpm);
	}
	if (Count == 0)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD beacons] no ATDEmergencyLights in this level"));
	}
}

void ATDCharacter::TD_M11(const FString& What)
{
	for (TActorIterator<ATDMissionBridge> It(GetWorld()); It; ++It)
	{
		if (What.Equals(TEXT("collapse"), ESearchCase::IgnoreCase))
		{
			It->Collapse();
		}
		else if (What.Equals(TEXT("van"), ESearchCase::IgnoreCase))
		{
			ATDMissionSpot* Van = It->FindVan();
			const bool bOwn = Van != nullptr;
			if (!bOwn)
			{
				Van = GetWorld()->SpawnActor<ATDMissionSpot>(GetActorLocation() + LookingAlong() * 100.f, FRotator::ZeroRotator);
				Van->SpotId = TEXT("Van");
				Van->Verb = FText::FromString(TEXT("Get in"));
				Van->HoldSeconds = 1.f;
				Van->OpenLevel = TEXT("L_C_Collapse");
			}
			Van->SetEnabled(true);          // as if he were off the rope
			const bool bHeld = Interaction != nullptr && Interaction->StartInteractOn(Van, true);
			UE_LOG(LogTemp, Display, TEXT("[TD mission] the van (%s): %s"), bOwn ? TEXT("the level's") : TEXT("one put here"),
				bHeld ? TEXT("holding E") : TEXT("nothing to use yet"));
		}
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.1 is at: %s"), *It->GetStepText());
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] mission 1.1 is not in this level"));
}

void ATDCharacter::TD_Rope(const FString& Mode, float Seconds)
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It)
	{
		const bool bOk = It->ScriptRope(Mode, Seconds);
		UE_LOG(LogTemp, Display, TEXT("[TD rope] scripted %s %.1f s%s, at %s"), *Mode, Seconds, bOk ? TEXT("") : TEXT(": unknown, use clip|down|up|lip|out"),
			*GetActorLocation().ToCompactString());
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD rope] no rope test harness in this level"));
}

void ATDCharacter::TD_Turn(float DegreesRight, float DegreesUp)
{
	if (AController* Mine = GetController())
	{
		FRotator Look = Mine->GetControlRotation();
		Look.Yaw += DegreesRight;
		Look.Pitch = FMath::Clamp(FRotator::NormalizeAxis(Look.Pitch) + DegreesUp, -85.f, 85.f);
		Mine->SetControlRotation(Look);
	}
}

FVector ATDCharacter::LookingAlong() const
{
	// where the eyes point, flat: the body can still be turned another way just after a move or a console teleport
	const FVector Along = GetControlRotation().Vector().GetSafeNormal2D();
	return Along.IsNearlyZero() ? GetActorForwardVector().GetSafeNormal2D() : Along;
}

void ATDCharacter::TD_Looter(float Metres, float DegreesRight)
{
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	const FVector Ahead = LookingAlong().RotateAngleAxis(DegreesRight, FVector::UpVector);
	const FVector Where = GetActorLocation() + Ahead * Metres * 100.f + FVector(0.f, 0.f, 30.f);
	GetWorld()->SpawnActor<ATDLooter>(Where, Ahead.Rotation(), Params);
	UE_LOG(LogTemp, Display, TEXT("[TD looter] put %.0f m ahead of you: you're at %s, he's at %s"), Metres,
		*GetActorLocation().ToCompactString(), *Where.ToCompactString());
}

void ATDCharacter::TD_Later(float DelaySeconds, const FString& Command)
{
	const FString Line = Command.Replace(TEXT("+"), TEXT(" "));
	TWeakObjectPtr<ATDCharacter> Self(this);
	FTimerHandle Handle;
	GetWorldTimerManager().SetTimer(Handle, [Self, Line]()
	{
		if (Self.IsValid())
		{
			if (APlayerController* PC = Cast<APlayerController>(Self->GetController()))
			{
				PC->ConsoleCommand(Line);
			}
		}
	}, FMath::Max(DelaySeconds, 0.01f), false);
}

void ATDCharacter::TD_Shot(float DelaySeconds)
{
	FTimerHandle Handle;
	GetWorldTimerManager().SetTimer(Handle, []() { FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true); },
		FMath::Max(DelaySeconds, 0.01f), false);
}

void ATDCharacter::OnCrouchStarted(const FInputActionValue& Value)
{
	if (WadeDepthCm > 70.f)
	{
		return;   // past the thigh you'd have your face in the water
	}
	Crouch();
}

void ATDCharacter::OnCrouchCompleted(const FInputActionValue& Value)
{
	UnCrouch();
}

void ATDCharacter::OnJogStarted(const FInputActionValue& Value)
{
	bWantsToJog = true;
}

void ATDCharacter::OnJogCompleted(const FInputActionValue& Value)
{
	bWantsToJog = false;
}

void ATDCharacter::LetsGoOfKeys()
{
	bWantsToJog = false;
	UnCrouch();
	if (Interaction != nullptr) { Interaction->InteractReleased(); }
}

void ATDCharacter::UpdateMoveSpeed()
{
	UCharacterMovementComponent* Move = GetCharacterMovement();
	if (Move == nullptr)
	{
		return;
	}
	// Where you're heading against where you're facing: 1 straight ahead, 0 sideways, -1 backwards.
	const FVector Heading = Move->GetCurrentAcceleration().GetSafeNormal2D();
	const FVector Facing = GetActorForwardVector().GetSafeNormal2D();
	const double Ahead = Heading.IsNearlyZero() ? 1.0 : FVector::DotProduct(Heading, Facing);
	const double Direction = Ahead >= 0.0 ? FMath::Lerp(0.85, 1.0, Ahead) : FMath::Lerp(0.85, 0.65, -Ahead);

	bJogging = bWantsToJog && !bIsCrouched && Ahead > 0.7 && WadeDepthCm < 60.f    // no jogging past the knee
		&& (Tired == nullptr || !Tired->IsSpent());                               // nor without breath
	const float Hurt = (Injury != nullptr ? Injury->GetMoveSpeedMultiplier() : 1.f) * WadeSpeed * (Gas != nullptr ? Gas->GetSpeedMultiplier() : 1.f);
	Move->MaxWalkSpeed = (bJogging ? JogSpeed : WalkSpeed) * static_cast<float>(Direction) * Hurt;
	Move->MaxWalkSpeedCrouched = CrouchSpeed * static_cast<float>(Direction) * Hurt;
}

void ATDCharacter::SetWading(float DepthCm, float SpeedMultiplier)
{
	WadeDepthCm = FMath::Max(DepthCm, 0.f);
	WadeSpeed = FMath::Clamp(SpeedMultiplier, 0.05f, 1.f);
}

void ATDCharacter::Jump()
{
	if (bMantling || WadeDepthCm > 95.f)
	{
		return;   // waist deep, there's nothing to jump with
	}
	if (Talk != nullptr && Talk->IsTalking())
	{
		return;   // the pad's A moves a conversation on: it mustn't also jump or start a mantle
	}
	if (TryStartMantle())
	{
		return;
	}
	Super::Jump();
}

bool ATDCharacter::TryStartMantle()
{
	UCharacterMovementComponent* Move = GetCharacterMovement();
	UCapsuleComponent* Capsule = GetCapsuleComponent();
	UWorld* World = GetWorld();
	if (!bCanMantle || bIsCrouched || Move == nullptr || Capsule == nullptr || World == nullptr)
	{
		return false;
	}
	const bool bOnRope = Rope != nullptr && Rope->IsClippedIn();
	if (bOnRope && !bMantleOffRope)
	{
		return false;   // the rope owns movement
	}
	const bool bFallingSlowly = Move->IsFalling() && Move->Velocity.Z > -MantleMaxFallSpeed;
	if (!bOnRope && !Move->IsMovingOnGround() && !bFallingSlowly)
	{
		return false;
	}

	const float Radius = Capsule->GetScaledCapsuleRadius();
	const float HalfHeight = Capsule->GetScaledCapsuleHalfHeight();
	const FVector Center = GetActorLocation();
	const double FeetZ = Center.Z - HalfHeight;
	FVector Forward = GetActorForwardVector();
	Forward.Z = 0.0;
	if (!Forward.Normalize())
	{
		return false;
	}

	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDMantle), false, this);

	// 1. A wall face ahead that is at least MantleMinHeight tall, roughly facing us.
	const FVector WallStart(Center.X, Center.Y, FeetZ + MantleMinHeight);
	const FVector WallEnd = WallStart + Forward * (Radius + MantleReach);
	FHitResult Wall;
	if (!World->SweepSingleByChannel(Wall, WallStart, WallEnd, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(10.f), Params)
		|| Wall.bStartPenetrating
		|| FMath::Abs(Wall.ImpactNormal.Z) > 0.3
		|| FVector::DotProduct(Wall.ImpactNormal, -Forward) < 0.5)
	{
		return false;
	}

	// 2. The top of that wall: walkable and within reach. A trace that starts inside a taller wall finds nothing.
	const FVector Into = Wall.ImpactPoint + Forward * 15.0;
	const FVector TopStart(Into.X, Into.Y, FeetZ + MantleMaxHeight + 5.0);
	const FVector TopEnd(Into.X, Into.Y, FeetZ + MantleMinHeight - 5.0);
	FHitResult Top;
	if (!World->LineTraceSingleByChannel(Top, TopStart, TopEnd, ECC_Pawn, Params) || Top.bStartPenetrating || !Move->IsWalkable(Top))
	{
		return false;
	}
	const double LedgeZ = Top.ImpactPoint.Z;
	const double LedgeHeight = LedgeZ - FeetZ;
	if (LedgeHeight < MantleMinHeight - 5.0 || LedgeHeight > MantleMaxHeight)
	{
		return false;
	}

	// 3. Room to stand up there, and a clear path straight up and then forward over the lip.
	const double Ahead = Radius + 10.0;
	const FVector End(Wall.ImpactPoint.X + Forward.X * Ahead, Wall.ImpactPoint.Y + Forward.Y * Ahead, LedgeZ + HalfHeight + 2.0);
	const FVector Mid(Center.X, Center.Y, End.Z);
	if (World->OverlapBlockingTestByChannel(End, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, HalfHeight), Params))
	{
		return false;
	}
	const FCollisionShape Slim = FCollisionShape::MakeCapsule(FMath::Max(Radius - 3.f, 5.f), FMath::Max(HalfHeight - 3.f, 10.f));
	FHitResult Blocked;
	if (World->SweepSingleByChannel(Blocked, Center, Mid, FQuat::Identity, ECC_Pawn, Slim, Params)
		|| World->SweepSingleByChannel(Blocked, Mid, End, FQuat::Identity, ECC_Pawn, Slim, Params))
	{
		return false;
	}

	// 4. Go. A higher ledge is a longer haul: about 0.55 s at 50 cm, 0.75 s at 1 m, 1.1 s at 1.9 m.
	MantleStart = Center;
	MantleMid = Mid;
	MantleEnd = End;
	MantleTime = 0.f;
	MantleDuration = 0.35f + 0.4f * static_cast<float>(LedgeHeight / 100.0);
	bMantling = true;
	if (bOnRope)
	{
		Rope->ClipOut();       // over the lip: off the rope and onto your feet
	}
	Move->StopMovementImmediately();
	Move->DisableMovement();   // MOVE_None: input and gravity stay out of it until we land on the ledge
	return true;
}

void ATDCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateMoveSpeed();
	if (DevWalkLeft > 0.f)
	{
		AddMovementInput(DevWalkAlong, 1.f);
		DevWalkLeft -= static_cast<float>(GetVelocity().Size2D()) * DeltaSeconds;
		DevWalkTime += DeltaSeconds;
		if (DevWalkLeft <= 0.f || DevWalkTime > 60.f)
		{
			DevWalkLeft = 0.f;
			UE_LOG(LogTemp, Display, TEXT("[TD walk] stopped at %s after %.1f s"), *GetActorLocation().ToCompactString(), DevWalkTime);
		}
	}
	if (!bMantling)
	{
		return;
	}
	if (Rope != nullptr && Rope->IsClippedIn())
	{
		bMantling = false;   // clipped in mid-haul: the rope takes over movement
		return;
	}

	MantleTime += DeltaSeconds;
	const float Alpha = FMath::Clamp(MantleTime / FMath::Max(MantleDuration, 0.01f), 0.f, 1.f);
	constexpr float UpShare = 0.6f;   // haul up first, then roll forward over the lip
	const FVector Pos = Alpha < UpShare
		? FMath::InterpEaseInOut(MantleStart, MantleMid, Alpha / UpShare, 2.f)
		: FMath::InterpEaseInOut(MantleMid, MantleEnd, (Alpha - UpShare) / (1.f - UpShare), 2.f);
	SetActorLocation(Pos, false, nullptr, ETeleportType::None);

	if (Alpha >= 1.f)
	{
		bMantling = false;
		if (UCharacterMovementComponent* Move = GetCharacterMovement())
		{
			Move->SetMovementMode(MOVE_Walking);
		}
	}
}

void ATDCharacter::TD_Jumpscare(float Delay, int32 Hold, float Pitch, float Yaw, float Roll, float Distance)
{
	if (Jumpscare == nullptr)
	{
		return;
	}
	if (Pitch < 999.f || Yaw < 999.f || Roll < 999.f)
	{
		Jumpscare->HeadRotation = FRotator(Pitch < 999.f ? Pitch : Jumpscare->HeadRotation.Pitch,
			Yaw < 999.f ? Yaw : Jumpscare->HeadRotation.Yaw, Roll < 999.f ? Roll : Jumpscare->HeadRotation.Roll);
	}
	if (Distance > 0.f)
	{
		Jumpscare->EndDistance = Distance;
	}
	Jumpscare->Play(Delay, Hold != 0);
}

void ATDCharacter::TD_Spawn(const FString& Pad)
{
	// the green pads in td_m0_ropelab.py, in Unreal cm (Blender Y flipped), 1 m above the pad, and which way to face
	struct FPad { const TCHAR* Name; FVector At; float Yaw; };
	static const FPad Pads[] = {
		{TEXT("deck"), FVector(0.0, -200.0, 5104.0), -90.f},     // on the tower, facing the S1 edge
		{TEXT("ground"), FVector(0.0, 1400.0, 104.0), -90.f},    // the start, facing the tower
		{TEXT("rim"), FVector(-3000.0, 0.0, 1604.0), 0.f},       // the haul station rim
	};
	if (Rope != nullptr && Rope->IsClippedIn())
	{
		UE_LOG(LogTemp, Display, TEXT("TD_Spawn: unclip first"));
		return;
	}
	for (const FPad& P : Pads)
	{
		if (Pad.Equals(P.Name, ESearchCase::IgnoreCase))
		{
			TeleportTo(P.At, FRotator(0.f, P.Yaw, 0.f));
			if (AController* C = GetController())
			{
				C->SetControlRotation(FRotator(0.f, P.Yaw, 0.f));
			}
			return;
		}
	}
	UE_LOG(LogTemp, Display, TEXT("TD_Spawn: deck, ground or rim"));
}

void ATDCharacter::TD_ShowSuit()
{
	if (Hands == nullptr)
	{
		UE_LOG(LogTemp, Display, TEXT("TD_ShowSuit: no hands"));
		return;
	}
	Hands->LogSuit();
}

void ATDCharacter::TD_Hands(const FString& Pose, float FeedCmS)
{
	if (Hands == nullptr)
	{
		return;
	}
	const FString P = Pose.ToLower();
	Hands->ForcedPose = P == TEXT("rope") ? ETDHandsPose::Rope : P == TEXT("ascend") ? ETDHandsPose::Ascend
		: P == TEXT("rig") ? ETDHandsPose::Rig : P == TEXT("haul") ? ETDHandsPose::Haul : P == TEXT("crate") ? ETDHandsPose::Crate : P == TEXT("down") ? ETDHandsPose::Down : ETDHandsPose::Auto;
	Hands->PreviewFeedCmS = FeedCmS;
}
