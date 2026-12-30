// THE DROP - the backpack in play. See TDCraftingComponent.h.
#include "Inventory/TDCraftingComponent.h"

#include "Body/TDColdComponent.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Body/TDTiredComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Gear/TDHeadLampComponent.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/TDInteractionComponent.h"
#include "Inventory/TDInventoryComponent.h"
#include "Inventory/TDThrownLight.h"
#include "Radio/TDRadioComponent.h"
#include "Radio/TDRadioStations.h"
#include "Kismet/GameplayStatics.h"
#include "Papers/TDPaperJournalComponent.h"
#include "Playtest/TDPlaytestLogComponent.h"
#include "Rope/TDRopeRay.h"
#include "Rope/TDRopeComponent.h"
#include "Sound/SoundBase.h"
#include "UI/STDBackpack.h"
#include "Talk/TDTalkComponent.h"

#define LOCTEXT_NAMESPACE "TDCrafting"

namespace
{
	FText CraftUpper(const FText& T) { return FText::FromString(T.ToString().ToUpper()); }

	FString CraftStr(const char* S) { return FString(UTF8_TO_TCHAR(S)); }

	FText CraftItemName(TD::Craft::Item What) { return TDItems::Name(TDItems::FromCraft(What)); }

	FText CraftCapitalised(const char* Label)
	{
		FString S = CraftStr(Label);
		if (!S.IsEmpty())
		{
			S[0] = FChar::ToUpper(S[0]);
		}
		return FText::FromString(S);
	}

	// What putting a med kit on that injury looks like: "Splinted the broken leg."
	FText CraftTreatedText(const TD::Body::Treatment& T)
	{
		const FText What = FText::FromString(CraftStr(TD::Body::InjuryLabel(T.Was, T.From)));
		if (T.From == TD::Body::Cause::GlassCut)
		{
			return FText::Format(LOCTEXT("Dressed", "Cleaned and dressed the {0}."), What);
		}
		if (T.From == TD::Body::Cause::Landing && T.Was >= TD::Body::Severity::Serious)
		{
			return FText::Format(LOCTEXT("Splinted", "Splinted the {0}."), What);
		}
		return FText::Format(LOCTEXT("Strapped", "Strapped the {0}."), What);
	}
}

UTDCraftingComponent::UTDCraftingComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	OpenSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Papers/S_TD_Paper_Bag.S_TD_Paper_Bag"));
	ClothSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Craft/S_TD_Craft_Cloth.S_TD_Craft_Cloth"));
	TapeSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Craft/S_TD_Craft_Tape.S_TD_Craft_Tape"));
	TreatSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Craft/S_TD_Treat_Wrapper.S_TD_Treat_Wrapper"));
	DoneSound = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Craft/S_TD_Craft_Stow.S_TD_Craft_Stow"));
}

void UTDCraftingComponent::BeginPlay()
{
	Super::BeginPlay();
	AActor* Owner = GetOwner();
	Inventory = Owner->FindComponentByClass<UTDInventoryComponent>();
	Injury = Owner->FindComponentByClass<UTDInjuryComponent>();
	Chill = Owner->FindComponentByClass<UTDColdComponent>();
	Rope = Owner->FindComponentByClass<UTDRopeComponent>();
	Hands = Owner->FindComponentByClass<UTDHandsComponent>();
	Journal = Owner->FindComponentByClass<UTDPaperJournalComponent>();
	PlaytestLog = Owner->FindComponentByClass<UTDPlaytestLogComponent>();
	Lamp = Owner->FindComponentByClass<UTDHeadLampComponent>();
}

void UTDCraftingComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	Close();
	Super::EndPlay(EndPlayReason);
}

FText UTDCraftingComponent::CantOpen() const
{
	if ((Journal != nullptr && Journal->IsOpen()) || (Injury != nullptr && Injury->IsDead()))
	{
		return LOCTEXT("Busy", " ");   // no message: something else has the screen
	}
	return StopReason();
}

FText UTDCraftingComponent::StopReason() const
{
	if (Injury != nullptr && Injury->IsDead())
	{
		return LOCTEXT("Dead", " ");
	}
	const ACharacter* Body = Cast<ACharacter>(GetOwner());
	if (Body != nullptr && Body->GetCharacterMovement() != nullptr && Body->GetCharacterMovement()->IsFalling())
	{
		return LOCTEXT("Falling", "Not while you're falling");
	}
	if (Rope != nullptr && Rope->IsClippedIn() && Rope->IsWeighted())
	{
		return LOCTEXT("Hanging", "Not while you're hanging on the rope");
	}
	return FText::GetEmpty();
}

void UTDCraftingComponent::Open()
{
	if (IsOpen() || Inventory == nullptr)
	{
		return;
	}
	const FText Why = CantOpen();
	if (!Why.IsEmpty())
	{
		if (!Why.ToString().TrimStartAndEnd().IsEmpty())
		{
			if (UTDInteractionComponent* Interaction = GetOwner()->FindComponentByClass<UTDInteractionComponent>())
			{
				Interaction->ShowToast(Why);
			}
		}
		return;
	}
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (GEngine == nullptr || GEngine->GameViewport == nullptr || PC == nullptr)
	{
		return;
	}
	SAssignNew(Screen, STDBackpack).OnKey(FTDBackpackKey::CreateUObject(this, &UTDCraftingComponent::HandleKey));
	GEngine->GameViewport->AddViewportWidgetContent(Screen.ToSharedRef(), 40);
	// Your hands are in the bag: no walking or looking round, but nothing stops, either.
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Screen);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(false);
	Note = FText::GetEmpty();
	PlaySound(OpenSound, 0.8f);
	Refresh();
}

void UTDCraftingComponent::Close()
{
	if (!IsOpen())
	{
		return;
	}
	if (IsWorking())
	{
		Work.Cancel();
		TreatElapsed = -1.f;
	}
	if (GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Screen.ToSharedRef());
	}
	Screen.Reset();
	if (Hands != nullptr)
	{
		Hands->bWorking = false;
	}
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
	{
		PC->SetInputMode(FInputModeGameOnly());
	}
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
	PlaySound(OpenSound, 0.6f);
}

void UTDCraftingComponent::Make(int32 Index)
{
	if (!IsOpen() || Inventory == nullptr || Index < 0 || Index >= TD::Craft::NumRecipes)
	{
		return;
	}
	Selected = Index;
	const TD::Craft::Recipe& R = TD::Craft::Recipes()[Index];
	if (Injury != nullptr && Injury->IsWinded())
	{
		Say(LOCTEXT("Winded", "Still winded: your hands won't do it yet."));
		return;
	}
	if (IsWorking())
	{
		Say(LOCTEXT("HandsBusy", "Your hands are busy."));
		return;
	}
	switch (Work.Start(Inventory->GetStock(), R))
	{
	case TD::Craft::Refusal::None:
		Note = FText::GetEmpty();
		PlaySound(R.Makes == TD::Craft::Item::MedKit || R.Makes == TD::Craft::Item::RedFlare ? ClothSound : TapeSound, 0.8f);
		Refresh();
		break;
	case TD::Craft::Refusal::Full:
		Say(FText::Format(LOCTEXT("Full", "You can't carry another {0}."), CraftItemName(R.Makes)));
		break;
	default:
		Say(FText::Format(LOCTEXT("Missing", "Not enough to make a {0}."), CraftItemName(R.Makes)));
		break;
	}
}

void UTDCraftingComponent::Treat()
{
	if (!IsOpen() || Inventory == nullptr || Injury == nullptr)
	{
		return;
	}
	if (Injury->IsWinded())
	{
		Say(LOCTEXT("WindedTreat", "Still winded: your hands won't do it yet."));
		return;
	}
	if (IsWorking())
	{
		Say(LOCTEXT("HandsBusyTreat", "Your hands are busy."));
		return;
	}
	if (!Injury->GetCondition().CanTreat())
	{
		Say(LOCTEXT("NothingToTreat", "Nothing a med kit would help."));
		return;
	}
	if (Inventory->Count(ETDItem::MedKit) < 1)
	{
		Say(LOCTEXT("NoKit", "No med kit. Make one: 2 cloth and 1 alcohol."));
		return;
	}
	TreatElapsed = 0.f;
	Note = FText::GetEmpty();
	PlaySound(TreatSound, 0.8f);
	Refresh();
}

void UTDCraftingComponent::SetRelay()
{
	if (IsOpen() || Inventory == nullptr || (Injury != nullptr && (Injury->IsDead() || Injury->IsWinded())))
	{
		return;
	}
	UTDInteractionComponent* Interaction = GetOwner()->FindComponentByClass<UTDInteractionComponent>();
	// on the ground a step in front of you; from the rope also on a ledge as far as you can pull yourself in to it; never in the air, never in the wall
	const FVector Ahead = GetOwner()->GetActorForwardVector().GetSafeNormal2D();
	const FVector Chest = GetOwner()->GetActorLocation();
	const bool bHangs = Rope != nullptr && Rope->IsClippedIn() && Rope->IsWeighted();
	FHitResult Ground, Wall;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDRelayGround), false, GetOwner());
	const double Room = TDRopeRay::Meets(GetWorld(), Wall, Chest, Chest + Ahead * 200.0, Params) ? Wall.Distance - 18.0 : 200.0;
	const auto Stands = [&](double Reach)
	{
		const FVector From = Chest + Ahead * Reach;
		return TDRopeRay::Meets(GetWorld(), Ground, From, From - FVector(0.f, 0.f, 260.f), Params) && Ground.ImpactNormal.Z > 0.6;
	};
	double Reach = FMath::Min(70.0, Room);
	bool bGround = Reach > 22.0 && Stands(Reach);
	for (; bHangs && !bGround && Reach < FMath::Min(170.0, Room); )
	{
		Reach += 12.0;
		bGround = Stands(Reach);
		if (bGround && Reach + 20.0 < Room && !Stands(Reach + 20.0)) { bGround = Stands(Reach); }      // a little way in from the edge, if there is room
	}
	if (!bGround && Inventory->Count(ETDItem::RadioRelay) > 0)
	{
		if (Interaction != nullptr)
		{
			Interaction->ShowToast(LOCTEXT("RelayNoGround", "Nothing here to stand it on"));
		}
		return;
	}
	if (!Inventory->Consume(ETDItem::RadioRelay, 1))
	{
		if (Interaction != nullptr)
		{
			Interaction->ShowToast(LOCTEXT("NoRelay", "No radio relays"));
		}
		return;
	}
	const FVector Where = Ground.ImpactPoint + FVector(0.f, 0.f, 12.5f);
	FActorSpawnParameters Spawn;
	Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	if (GetWorld()->SpawnActor<ATDRadioRelay>(Where, FRotator(0.f, GetOwner()->GetActorRotation().Yaw, 0.f), Spawn) == nullptr)
	{
		Inventory->Add(ETDItem::RadioRelay, 1);
		return;
	}
	const UTDRadioComponent* Radio = GetOwner()->FindComponentByClass<UTDRadioComponent>();
	const float Signal = Radio != nullptr ? Radio->GetSignal() : 1.f;
	UE_LOG(LogTemp, Display, TEXT("[TD radio] relay set at %s, signal here %.0f %%"), *Where.ToCompactString(), Signal * 100.f);
	if (Interaction != nullptr)
	{
		Interaction->ShowToast(FText::Format(LOCTEXT("RelaySet", "Relay set. Signal here {0} %"), FMath::RoundToInt(Signal * 100.f)));
	}
	if (PlaytestLog != nullptr)
	{
		PlaytestLog->Mark(TEXT("relay"), FString::Printf(TEXT("%.0f"), Signal * 100.f));
	}
}

void UTDCraftingComponent::Throw(ETDLightKind Kind)
{
	if (IsOpen() || Inventory == nullptr || (Injury != nullptr && Injury->IsDead()))
	{
		return;
	}
	const ETDItem What = Kind == ETDLightKind::RedFlare ? ETDItem::RedFlare : Kind == ETDLightKind::Lure ? ETDItem::Lure
		: ETDItem::RescueFlare;
	UTDInteractionComponent* Interaction = GetOwner()->FindComponentByClass<UTDInteractionComponent>();
	if (Injury != nullptr && Injury->IsWinded())
	{
		return;
	}
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (PC == nullptr || !Inventory->Consume(What, 1))
	{
		if (Interaction != nullptr)
		{
			Interaction->ShowToast(What == ETDItem::RescueFlare ? LOCTEXT("NoRescueFlare", "No rescue flares. They turn up in caches, rarely")
				: FText::Format(LOCTEXT("NoThrowable", "No {0}. Make one in the backpack [Tab]"), TDItems::Name(What)));
		}
		return;
	}
	FVector Eye;
	FRotator Look;
	PC->GetPlayerViewPoint(Eye, Look);
	const FVector Ahead = Look.Vector();
	const FVector From = Eye + Ahead * 35.f - FVector(0.f, 0.f, 12.f);
	ATDThrownLight* Thrown = GetWorld()->SpawnActorDeferred<ATDThrownLight>(ATDThrownLight::StaticClass(),
		FTransform(Look, From), GetOwner(), nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (Thrown == nullptr)
	{
		Inventory->Add(What, 1);
		return;
	}
	Thrown->Setup(Kind);
	UGameplayStatics::FinishSpawningActor(Thrown, FTransform(Look, From));
	// an underarm lob: about 9 m on the flat, further down a shaft
	Thrown->Launch(Ahead * 850.f + FVector(0.f, 0.f, 220.f) + GetOwner()->GetVelocity());
	if (PlaytestLog != nullptr)
	{
		PlaytestLog->Mark(TEXT("throw"), TDItems::Name(What).ToString());
	}
}

void UTDCraftingComponent::Cancel(const FText& Why)
{
	Work.Cancel();
	TreatElapsed = -1.f;
	Say(Why);
}

void UTDCraftingComponent::HandleKey(const FKey& Key)
{
	const int32 NumRecipes = TD::Craft::NumRecipes;
	if (Key == EKeys::One || Key == EKeys::NumPadOne) { Make(0); }
	else if (Key == EKeys::Two || Key == EKeys::NumPadTwo) { Make(1); }
	else if (Key == EKeys::Three || Key == EKeys::NumPadThree) { Make(2); }
	else if (Key == EKeys::Four || Key == EKeys::NumPadFour) { Make(3); }
	else if (Key == EKeys::Up || Key == EKeys::W || Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_LeftStick_Up)
	{
		Selected = (Selected + NumRecipes - 1) % NumRecipes;
		Refresh();
	}
	else if (Key == EKeys::Down || Key == EKeys::S || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::Gamepad_LeftStick_Down)
	{
		Selected = (Selected + 1) % NumRecipes;
		Refresh();
	}
	else if (Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::Gamepad_FaceButton_Bottom) { Make(Selected); }
	else if (Key == EKeys::H || Key == EKeys::Gamepad_FaceButton_Left) { Treat(); }
	else if (Key == EKeys::C || Key == EKeys::Gamepad_LeftShoulder)
	{
		if (Lamp == nullptr || IsWorking() || Lamp->IsSwapping())
		{
			Say(LOCTEXT("HandsBusyCell", "Your hands are busy."));
		}
		else if (!Lamp->StartSwap())
		{
			Say(LOCTEXT("NoSpareCell", "No spare lamp cell."));
		}
		else
		{
			Note = FText::GetEmpty();
			Refresh();
		}
	}
	else if ((Key == EKeys::F8 || Key == EKeys::Gamepad_Special_Right) && PlaytestLog != nullptr) { PlaytestLog->Mark(TEXT("tester_mark"), TEXT("in the backpack")); }
	else if (Key == EKeys::Tab || Key == EKeys::Escape || Key == EKeys::I || Key == EKeys::Gamepad_FaceButton_Right
		|| Key == EKeys::Gamepad_FaceButton_Top)
	{
		Close();
	}
}

void UTDCraftingComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const bool bSwapping = Lamp != nullptr && Lamp->IsSwapping();
	if (Hands != nullptr)
	{
		Hands->bWorking = IsOpen() || bSwapping;
	}
	// In a conversation the pad's Y is the second reply and the keys belong to the talk: no backpack, no throwing
	const UTDTalkComponent* Talk = GetOwner() != nullptr ? GetOwner()->FindComponentByClass<UTDTalkComponent>() : nullptr;
	const bool bTalking = Talk != nullptr && Talk->IsTalking();
	const UTDInteractionComponent* Uses = GetOwner() != nullptr ? GetOwner()->FindComponentByClass<UTDInteractionComponent>() : nullptr;
	const bool bKeysTaken = Uses != nullptr && Uses->AreKeysTaken();
	if (!IsOpen() && !bTalking && !bKeysTaken)
	{
		const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
		const APawn* Pawn = Cast<APawn>(GetOwner());
		if (PC != nullptr && Pawn != nullptr && Pawn->IsLocallyControlled())
		{
			if (PC->WasInputKeyJustPressed(EKeys::Tab) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Top))
			{
				Open();
			}
			else if (PC->WasInputKeyJustPressed(EKeys::G) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left))
			{
				Throw(ETDLightKind::RedFlare);
			}
			else if (PC->WasInputKeyJustPressed(EKeys::T) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Right))
			{
				Throw(ETDLightKind::Lure);
			}
			else if (PC->WasInputKeyJustPressed(EKeys::Q) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Down))
			{
				Throw(ETDLightKind::RescueFlare);
			}
			else if (PC->WasInputKeyJustPressed(EKeys::Z) || PC->WasInputKeyJustPressed(EKeys::Gamepad_LeftShoulder))
			{
				SetRelay();
			}
		}
		return;
	}

	// Pulled away from it: a fall, the rope taking your weight, death.
	const FText Stop = StopReason();
	if (!Stop.IsEmpty())
	{
		Close();
		return;
	}
	if (IsWorking() && Injury != nullptr && Injury->IsWinded())
	{
		Cancel(LOCTEXT("Knocked", "The hit knocked it out of your hands."));
		Refresh();
	}

	const UTDTiredComponent* Tired = GetOwner()->FindComponentByClass<UTDTiredComponent>();
	const float HandSeconds = DeltaTime / ((Chill != nullptr ? Chill->GetHandTime() : 1.f) * (Tired != nullptr ? Tired->GetHandTime() : 1.f));     // cold or tired fingers need longer
	if (Work.IsBusy() && Inventory != nullptr)
	{
		const TD::Craft::Recipe* R = Work.GetRecipe();
		if (Work.Tick(HandSeconds, Inventory->GetStock()))
		{
			PlaySound(DoneSound, 0.8f);
			Say(FText::Format(LOCTEXT("Made", "Made a {0}."), CraftItemName(R->Makes)));
			if (PlaytestLog != nullptr)
			{
				PlaytestLog->Mark(TEXT("craft"), CraftStr(TD::Craft::ItemName(R->Makes)));
			}
			Refresh();
		}
		else if (!Work.IsBusy())
		{
			Say(LOCTEXT("RanOut", "Not enough left to finish it."));
			Refresh();
		}
		else
		{
			Screen->SetWork(FText::Format(LOCTEXT("Making", "MAKING A {0}"), CraftUpper(CraftItemName(R->Makes))),
				static_cast<float>(Work.GetProgress()));
		}
	}
	else if (TreatElapsed >= 0.f && Injury != nullptr && Inventory != nullptr)
	{
		TreatElapsed += HandSeconds;
		const TD::Body::Injury* Next = Injury->GetCondition().NextToTreat();
		if (TreatElapsed >= TreatSeconds)
		{
			TreatElapsed = -1.f;
			if (Next != nullptr && Inventory->Consume(ETDItem::MedKit, 1))
			{
				const TD::Body::Treatment T = Injury->Treat();
				PlaySound(DoneSound, 0.6f);
				Say(CraftTreatedText(T));
				if (PlaytestLog != nullptr)
				{
					PlaytestLog->Mark(TEXT("treat"), CraftStr(TD::Body::InjuryLabel(T.Was, T.From)));
				}
			}
			Refresh();
		}
		else if (Next != nullptr)
		{
			Screen->SetWork(FText::Format(LOCTEXT("Treating", "TREATING THE {0}"),
				CraftUpper(FText::FromString(CraftStr(TD::Body::InjuryLabel(Next->Taken, Next->From))))), TreatElapsed / TreatSeconds);
		}
	}
	if (bSwapping)
	{
		Screen->SetWork(LOCTEXT("SwappingCell", "SWAPPING THE LAMP CELL"), Lamp->GetSwapProgress());
		bShownSwap = true;
	}
	else if (bShownSwap)
	{
		bShownSwap = false;
		Refresh();
	}
	if (!IsWorking() && !bSwapping && Screen.IsValid())
	{
		Screen->SetWork(FText::GetEmpty(), -1.f);
	}
}

void UTDCraftingComponent::Say(const FText& Text)
{
	Note = Text;
	Refresh();
}

void UTDCraftingComponent::Refresh()
{
	if (!Screen.IsValid() || Inventory == nullptr)
	{
		return;
	}
	using namespace TD::Craft;
	const Stock& Have = Inventory->GetStock();
	FTDBackpackView View;
	for (int32 I = 0; I < static_cast<int32>(Item::Num); ++I)
	{
		if (I > static_cast<int32>(Item::Ammo) && I < static_cast<int32>(Item::RescueFlare))
		{
			continue;   // the made things are listed under MAKE
		}
		const Item What = static_cast<Item>(I);
		View.Resources.Add(What == Item::Parts
			? FText::Format(LOCTEXT("PartsCount", "{0}  {1}"), CraftUpper(CraftItemName(What)), Have.Count(What))
			: FText::Format(LOCTEXT("ResCount", "{0}  {1}/{2}"), CraftUpper(CraftItemName(What)), Have.Count(What), Carry(What)));
	}
	for (const Recipe& R : Recipes())
	{
		FTDBackpackRecipe Row;
		Row.Name = CraftItemName(R.Makes);
		Row.Count = FText::Format(LOCTEXT("MadeCount", "{0}/{1}"), Have.Count(R.Makes), Carry(R.Makes));
		FString Needs;
		for (const Need& N : R.Needs)
		{
			if (N.Count > 0)
			{
				FString Name = CraftItemName(N.What).ToString().ToUpper();
				if (N.Count == 1 && N.What == Item::Parts)
				{
					Name = TEXT("PART");
				}
				Needs += FString::Printf(TEXT("%d %s  ·  "), N.Count, *Name);
			}
		}
		Needs += FString::Printf(TEXT("%.0f S"), R.Seconds);
		Row.Needs = FText::FromString(Needs);
		Row.Use = FText::FromString(CraftStr(R.Use));
		Row.bCanMake = Check(Have, R) == Refusal::None;
		View.Recipes.Add(Row);
	}

	if (Injury != nullptr)
	{
		const TD::Body::Condition& C = Injury->GetCondition();
		TArray<FString> InjuryNames;
		for (const TD::Body::Injury& I : C.GetInjuries())
		{
			InjuryNames.Add(CraftCapitalised(TD::Body::InjuryLabel(I.Taken, I.From)).ToString()
				+ (I.bTreated ? LOCTEXT("TreatedTag", " (treated)").ToString() : FString()));
		}
		View.Body = InjuryNames.Num() > 0 ? FText::FromString(FString::Join(InjuryNames, TEXT(", ")) + TEXT("."))
			: C.GetWorst() == TD::Body::Severity::Jolt ? LOCTEXT("JustWinded", "Bruised and winded. Nothing a med kit would help.")
			: LOCTEXT("NoInjuries", "No injuries.");
		const TD::Body::Injury* Next = C.NextToTreat();
		const int32 Kits = Inventory->Count(ETDItem::MedKit);
		View.bCanTreat = Next != nullptr && Kits > 0;
		View.Treat = Next == nullptr ? LOCTEXT("TreatNone", "[H] TREAT  ·  NOTHING TO TREAT")
			: Kits < 1 ? LOCTEXT("TreatNoKit", "[H] TREAT  ·  NO MED KIT")
			: FText::Format(LOCTEXT("TreatNext", "[H] TREAT THE {0}  ·  1 MED KIT  ·  {1} S"),
				CraftUpper(FText::FromString(CraftStr(TD::Body::InjuryLabel(Next->Taken, Next->From)))), FMath::RoundToInt(TreatSeconds));
	}
	if (Lamp != nullptr)
	{
		const int32 Cells = Inventory->Count(ETDItem::Battery);
		View.Lamp = Lamp->Describe();
		View.bCanSwap = Cells > 0 && !Lamp->IsSwapping();
		View.Swap = Cells < 1 ? LOCTEXT("SwapNone", "[C] FRESH CELL  ·  NO SPARE CELLS")
			: FText::Format(LOCTEXT("SwapCell", "[C] FRESH CELL  ·  {0} S  ·  {1} SPARE"),
				FMath::RoundToInt(static_cast<float>(Lamp->GetLamp().Spec.SwapSeconds)), Cells);
	}
	View.Note = Note;
	Screen->Show(View, Selected);
}

void UTDCraftingComponent::PlaySound(const FSoftObjectPath& Sound, float Volume) const
{
	if (USoundBase* S = Cast<USoundBase>(Sound.TryLoad()))
	{
		UGameplayStatics::PlaySound2D(this, S, Volume);
	}
}

#undef LOCTEXT_NAMESPACE
