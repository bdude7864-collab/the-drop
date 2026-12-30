// THE DROP - the workbench in play. See TDWorkbenchActor.h.
#include "Inventory/TDWorkbenchActor.h"

#include "Gear/TDPistolComponent.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "Inventory/TDInventoryComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Playtest/TDPlaytestLogComponent.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "UI/STDWorkbench.h"
#include "UI/TDGameInstance.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "TDWorkbench"

namespace
{
	FString BenchStr(const char* S) { return FString(UTF8_TO_TCHAR(S)); }
}

bool TDBench::HasPistol(const UObject* WorldContext)
{
	const UTDGameInstance* GI = WorldContext != nullptr ? Cast<UTDGameInstance>(UGameplayStatics::GetGameInstance(WorldContext)) : nullptr;
	return GI != nullptr && GI->HasPistol();
}

TD::Craft::Done TDBench::Finished(const UObject* WorldContext)
{
	TD::Craft::Done Result{};
	const UTDGameInstance* GI = WorldContext != nullptr ? Cast<UTDGameInstance>(UGameplayStatics::GetGameInstance(WorldContext)) : nullptr;
	if (GI != nullptr)
	{
		// The rope harness asks every frame: make the names once, not eight strings and name lookups a frame.
		static const TArray<FName> Names = []()
		{
			TArray<FName> Out;
			for (int32 I = 0; I < TD::Craft::NumUpgrades; ++I)
			{
				Out.Add(FName(BenchStr(TD::Craft::Upgrades()[I].Id)));
			}
			return Out;
		}();
		for (int32 I = 0; I < TD::Craft::NumUpgrades; ++I)
		{
			Result[I] = GI->HasUpgrade(Names[I]);
		}
	}
	return Result;
}

ATDWorkbench::ATDWorkbench()
{
	PrimaryActorTick.bCanEverTick = true;
	Bench = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Bench"));
	RootComponent = Bench;
	// A timber trestle bench with a vice, a tool roll and an ammunition tin on its shelf, 1.2 x 0.6 m and 0.9 m
	// high, its origin at the middle of that box (blender/td_camp_props.py, unreal/Python/td_ue_camp_props.py).
	// Without the asset a block that size stands in.
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Model(TEXT("/Game/TheDrop/Props/Camp/SM_TD_Camp_Workbench.SM_TD_Camp_Workbench"));
	bModelled = Model.Succeeded();
	if (bModelled)
	{
		Bench->SetStaticMesh(Model.Object);
	}
	else
	{
		static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
		if (Cube.Succeeded())
		{
			Bench->SetStaticMesh(Cube.Object);
		}
		static ConstructorHelpers::FObjectFinder<UMaterialInterface> Plain(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		if (Plain.Succeeded())
		{
			Bench->SetMaterial(0, Plain.Object);
		}
		Bench->SetRelativeScale3D(FVector(1.2f, 0.6f, 0.9f));
	}
	Bench->SetCollisionProfileName(TEXT("BlockAll"));
	WorkSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Craft/S_TD_Bench_Work.S_TD_Bench_Work"));
	DoneSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/S_TD_Karabiner.S_TD_Karabiner"));
}

FText ATDWorkbench::GetInteractVerb() const
{
	return IsOpen() ? FText::GetEmpty() : LOCTEXT("Use", "Work at");
}

FText ATDWorkbench::GetInteractName() const
{
	return LOCTEXT("Name", "Workbench");
}

void ATDWorkbench::Interact(ATDCharacter* Who)
{
	APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
	if (IsOpen() || PC == nullptr || GEngine == nullptr || GEngine->GameViewport == nullptr)
	{
		return;
	}
	User = Who;
	SAssignNew(Screen, STDWorkbench).OnKey(FTDBenchKey::CreateUObject(this, &ATDWorkbench::HandleKey));
	GEngine->GameViewport->AddViewportWidgetContent(Screen.ToSharedRef(), 40);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Screen);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(false);
	Note = FText::GetEmpty();
	Refresh();
}

void ATDWorkbench::Close()
{
	if (!IsOpen())
	{
		return;
	}
	Working = -1;
	if (GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Screen.ToSharedRef());
	}
	Screen.Reset();
	if (ATDCharacter* Who = User.Get())
	{
		if (UTDHandsComponent* Hands = Who->FindComponentByClass<UTDHandsComponent>())
		{
			Hands->bAtBench = false;
		}
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			PC->SetInputMode(FInputModeGameOnly());
		}
	}
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
	User.Reset();
}

void ATDWorkbench::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	Close();
	Super::EndPlay(EndPlayReason);
}

void ATDWorkbench::Work(int32 Index)
{
	ATDCharacter* Who = User.Get();
	if (!IsOpen() || Who == nullptr || Index < 0 || Index >= TD::Craft::NumUpgrades)
	{
		return;
	}
	Selected = Index;
	if (Working >= 0)
	{
		Say(LOCTEXT("Busy", "Your hands are busy."));
		return;
	}
	const UTDInventoryComponent* Inventory = Who->FindComponentByClass<UTDInventoryComponent>();
	if (Inventory == nullptr)
	{
		return;
	}
	const TD::Craft::BenchRefusal Why = TD::Craft::CheckUpgrade(Inventory->GetStock(), TDBench::Finished(this), Index, TDBench::HasPistol(this));
	if (Why != TD::Craft::BenchRefusal::None)
	{
		Say(FText::FromString(BenchStr(TD::Craft::BenchRefusalText(Why)) + TEXT(".")));
		return;
	}
	Working = Index;
	Elapsed = 0.f;
	Note = FText::GetEmpty();
	if (USoundBase* S = Cast<USoundBase>(WorkSound.TryLoad()))
	{
		UGameplayStatics::PlaySoundAtLocation(this, S, GetActorLocation(), 0.6f);
	}
	Refresh();
}

void ATDWorkbench::HandleKey(const FKey& Key)
{
	const FKey Numbers[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight};
	for (int32 I = 0; I < TD::Craft::NumUpgrades; ++I)
	{
		if (Key == Numbers[I])
		{
			Work(I);
			return;
		}
	}
	if (Key == EKeys::Up || Key == EKeys::W || Key == EKeys::Gamepad_DPad_Up)
	{
		Selected = (Selected + TD::Craft::NumUpgrades - 1) % TD::Craft::NumUpgrades;
		Refresh();
	}
	else if (Key == EKeys::Down || Key == EKeys::S || Key == EKeys::Gamepad_DPad_Down)
	{
		Selected = (Selected + 1) % TD::Craft::NumUpgrades;
		Refresh();
	}
	else if (Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::Gamepad_FaceButton_Bottom)
	{
		Work(Selected);
	}
	else if (Key == EKeys::Tab || Key == EKeys::Escape || Key == EKeys::E || Key == EKeys::Gamepad_FaceButton_Right)
	{
		Close();
	}
}

void ATDWorkbench::BeginPlay()
{
	Super::BeginPlay();
	if (!bModelled)
	{
		if (UMaterialInstanceDynamic* Paint = Bench->CreateAndSetMaterialInstanceDynamic(0))
		{
			Paint->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.09f, 0.06f, 0.035f));   // old stained timber
		}
	}
}

void ATDWorkbench::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ATDCharacter* Who = User.Get();
	if (!IsOpen() || Who == nullptr)
	{
		return;
	}
	if (UTDHandsComponent* Hands = Who->FindComponentByClass<UTDHandsComponent>())
	{
		Hands->bAtBench = true;
	}
	const UTDInjuryComponent* Body = Who->FindComponentByClass<UTDInjuryComponent>();
	const UCharacterMovementComponent* Move = Who->GetCharacterMovement();
	if ((Body != nullptr && Body->IsDead()) || (Move != nullptr && Move->IsFalling()))
	{
		Close();
		return;
	}
	if (Working < 0)
	{
		Screen->SetWork(FText::GetEmpty(), -1.f);
		return;
	}
	const TD::Craft::Upgrade& U = TD::Craft::Upgrades()[Working];
	if (Body != nullptr && Body->IsWinded())
	{
		Working = -1;
		Say(LOCTEXT("Knocked", "The hit knocked it out of your hands."));
		return;
	}
	Elapsed += DeltaSeconds;
	if (Elapsed < U.Seconds)
	{
		Screen->SetWork(FText::Format(LOCTEXT("Working", "FITTING THE {0}"), FText::FromString(BenchStr(U.Name).ToUpper())),
			Elapsed / static_cast<float>(U.Seconds));
		return;
	}
	const int32 Finishing = Working;
	Working = -1;
	UTDInventoryComponent* Inventory = Who->FindComponentByClass<UTDInventoryComponent>();
	UTDGameInstance* GI = Cast<UTDGameInstance>(GetGameInstance());
	if (Inventory == nullptr || GI == nullptr
		|| TD::Craft::CheckUpgrade(Inventory->GetStock(), TDBench::Finished(this), Finishing, TDBench::HasPistol(this)) != TD::Craft::BenchRefusal::None
		|| !Inventory->Consume(ETDItem::Parts, U.Parts))
	{
		Say(LOCTEXT("Short", "Not enough parts to finish it."));
		return;
	}
	GI->AddUpgrade(FName(BenchStr(U.Id)));
	if (UTDHeadLampComponent* Lamp = Who->FindComponentByClass<UTDHeadLampComponent>())
	{
		Lamp->ApplyUpgrades();
	}
	if (UTDPistolComponent* Gun = Who->FindComponentByClass<UTDPistolComponent>())
	{
		Gun->ApplyUpgrades();
	}
	if (UTDPlaytestLogComponent* Log = Who->FindComponentByClass<UTDPlaytestLogComponent>())
	{
		Log->Mark(TEXT("upgrade"), BenchStr(U.Name));
	}
	if (USoundBase* S = Cast<USoundBase>(DoneSound.TryLoad()))
	{
		UGameplayStatics::PlaySoundAtLocation(this, S, GetActorLocation(), 0.8f);
	}
	Say(FText::Format(LOCTEXT("DoneNote", "{0}: done."), FText::FromString(BenchStr(U.Name))));
}

void ATDWorkbench::Say(const FText& Text)
{
	Note = Text;
	Refresh();
}

void ATDWorkbench::Refresh()
{
	const ATDCharacter* Who = User.Get();
	const UTDInventoryComponent* Inventory = Who != nullptr ? Who->FindComponentByClass<UTDInventoryComponent>() : nullptr;
	if (!Screen.IsValid() || Inventory == nullptr)
	{
		return;
	}
	const TD::Craft::Done Finished = TDBench::Finished(this);
	FTDBenchView View;
	View.Parts = FText::Format(LOCTEXT("Parts", "PARTS  {0}"), Inventory->Count(ETDItem::Parts));
	for (int32 I = 0; I < TD::Craft::NumUpgrades; ++I)
	{
		const TD::Craft::Upgrade& U = TD::Craft::Upgrades()[I];
		FTDBenchRow Row;
		if (I == 0 || TD::Craft::Upgrades()[I - 1].For != U.For)
		{
			Row.Group = U.For == TD::Craft::Kit::Lamp ? LOCTEXT("Lamp", "LAMP")
				: U.For == TD::Craft::Kit::RopeKit ? LOCTEXT("Rope", "ROPE KIT") : LOCTEXT("Pistol", "PISTOL");
		}
		Row.Name = FText::FromString(BenchStr(U.Name));
		Row.Effect = FText::FromString(BenchStr(U.Effect));
		Row.Cost = FText::Format(LOCTEXT("Cost", "{0} PARTS  ·  {1} S"), U.Parts, FMath::RoundToInt(static_cast<float>(U.Seconds)));
		const TD::Craft::BenchRefusal Why = TD::Craft::CheckUpgrade(Inventory->GetStock(), Finished, I, TDBench::HasPistol(this));
		Row.bDone = Why == TD::Craft::BenchRefusal::Owned;
		Row.bCanDo = Why == TD::Craft::BenchRefusal::None;
		Row.Status = FText::FromString(BenchStr(TD::Craft::BenchRefusalText(Why)).ToUpper());
		View.Rows.Add(Row);
	}
	View.Note = Note;
	Screen->Show(View, Selected);
}

#undef LOCTEXT_NAMESPACE
