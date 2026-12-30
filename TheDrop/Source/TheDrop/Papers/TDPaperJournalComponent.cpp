// THE DROP - collected papers and the reading screen.
#include "Papers/TDPaperJournalComponent.h"

#include "Papers/TDPaperTypes.h"
#include "UI/STDPaperReader.h"
#include "UI/TDGameInstance.h"
#include "Interaction/TDInteractionComponent.h"
#include "Components/AudioComponent.h"
#include "Engine/DataTable.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Settings/TDSettings.h"
#include "Sound/SoundBase.h"

#define LOCTEXT_NAMESPACE "TDPapers"

UDataTable* TDPapers::Table()
{
	static TSoftObjectPtr<UDataTable> Path(FSoftObjectPath(TEXT("/Game/TheDrop/Papers/DT_TD_Papers.DT_TD_Papers")));
	return Path.LoadSynchronous();
}

const FTDPaperRow* TDPapers::Find(FName Id)
{
	UDataTable* T = Id.IsNone() ? nullptr : Table();
	return T != nullptr ? T->FindRow<FTDPaperRow>(Id, TEXT("TDPapers"), false) : nullptr;
}

UTDPaperJournalComponent::UTDPaperJournalComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	const FString Dir = TEXT("/Game/TheDrop/Audio/Papers/");
	auto At = [&Dir](const TCHAR* Name) { return FSoftObjectPath(Dir + Name + TEXT(".") + Name); };
	PickupSounds.Add(TEXT("New"), At(TEXT("S_TD_Paper_Pickup")));
	PickupSounds.Add(TEXT("Old"), At(TEXT("S_TD_Paper_Old")));
	PickupSounds.Add(TEXT("Bag"), At(TEXT("S_TD_Paper_Bag")));
	PickupSounds.Add(TEXT("Metal"), At(TEXT("S_TD_Plate_Scrape")));
	PutAwaySound = At(TEXT("S_TD_Paper_PutAway"));
	PageSound = At(TEXT("S_TD_Journal_Page"));
	FoundSting = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Music/MUS_PaperFound.MUS_PaperFound"));
	ReadingBed = FSoftObjectPath(TEXT("/Game/TheDrop/Audio/Music/MUS_ReadingBed_Loop.MUS_ReadingBed_Loop"));
}

void UTDPaperJournalComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (IsOpen())
	{
		Close();
	}
	Super::EndPlay(EndPlayReason);
}

void UTDPaperJournalComponent::Play(const FSoftObjectPath& Sound, float Volume) const
{
	if (USoundBase* S = Cast<USoundBase>(Sound.TryLoad()))
	{
		UGameplayStatics::PlaySound2D(this, S, Volume, 1.f, 0.f, nullptr, nullptr, true);   // a UI sound: plays while paused
	}
}

UAudioComponent* UTDPaperJournalComponent::Start(const FSoftObjectPath& Sound, float Volume, float FadeIn, bool bIsVoice)
{
	USoundBase* S = Cast<USoundBase>(Sound.TryLoad());
	if (S == nullptr)
	{
		return nullptr;
	}
	UAudioComponent* AC = UGameplayStatics::CreateSound2D(this, S, Volume, 1.f, 0.f, nullptr, false, false);
	if (AC != nullptr)
	{
		if (bIsVoice)
		{
			AC->SoundClassOverride = FTDSettings::GetVoiceSoundClass();
		}
		AC->bIsUISound = true;
		AC->FadeIn(FadeIn, Volume);
	}
	return AC;
}

void UTDPaperJournalComponent::Collect(FName PaperId)
{
	const FTDPaperRow* Row = TDPapers::Find(PaperId);
	UTDGameInstance* GI = GetOwner()->GetGameInstance<UTDGameInstance>();
	const bool bNew = GI != nullptr && GI->FindPaper(PaperId);
	if (Row != nullptr)
	{
		if (const FSoftObjectPath* Pickup = PickupSounds.Find(Row->Handling))
		{
			Play(*Pickup);
		}
		if (bNew && GI != nullptr && !Row->EvidenceCard.IsEmpty())
		{
			GI->FindEvidence(Row->EvidenceCard);    // the loading screen may now show it
		}
	}
	if (bNew)
	{
		Play(FoundSting, 0.8f);
	}
	Open(PaperId);
}

void UTDPaperJournalComponent::BuildList()
{
	List.Reset();
	const UTDGameInstance* GI = GetOwner()->GetGameInstance<UTDGameInstance>();
	if (GI == nullptr)
	{
		return;
	}
	for (const FName& Id : GI->GetFoundPapers())
	{
		if (TDPapers::Find(Id) != nullptr)
		{
			List.Add(Id);
		}
	}
	List.Sort([](const FName& A, const FName& B)
	{
		return TDPapers::Find(A)->Order < TDPapers::Find(B)->Order;
	});
}

void UTDPaperJournalComponent::Open(FName PaperId)
{
	BuildList();
	if (List.Num() == 0)
	{
		if (UTDInteractionComponent* Interaction = GetOwner()->FindComponentByClass<UTDInteractionComponent>())
		{
			Interaction->ShowToast(LOCTEXT("NoPapers", "No papers yet"));
		}
		return;
	}
	int32 Index = PaperId.IsNone() ? INDEX_NONE : List.IndexOfByKey(PaperId);
	if (Index == INDEX_NONE)
	{
		// Newest find: the last entry in pickup order.
		const UTDGameInstance* GI = GetOwner()->GetGameInstance<UTDGameInstance>();
		Index = GI != nullptr && GI->GetFoundPapers().Num() > 0 ? List.IndexOfByKey(GI->GetFoundPapers().Last()) : 0;
		Index = FMath::Max(Index, 0);
	}

	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!Reader.IsValid())
	{
		if (GEngine == nullptr || GEngine->GameViewport == nullptr || PC == nullptr)
		{
			return;
		}
		SAssignNew(Reader, STDPaperReader)
			.OnClose(FTDPaperReaderClose::CreateUObject(this, &UTDPaperJournalComponent::Close))
			.OnStep(FTDPaperReaderStep::CreateUObject(this, &UTDPaperJournalComponent::Step));
		GEngine->GameViewport->AddViewportWidgetContent(Reader.ToSharedRef(), 50);

		FInputModeUIOnly Mode;
		Mode.SetWidgetToFocus(Reader);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
		PC->SetInputMode(Mode);
		PC->SetShowMouseCursor(false);
		UGameplayStatics::SetGamePaused(this, true);
		Bed = Start(ReadingBed, 0.45f, 1.5f);
		if (PaperId.IsNone())
		{
			Play(PageSound);
		}
	}
	ShowIndex(Index);
}

void UTDPaperJournalComponent::Close()
{
	if (!Reader.IsValid())
	{
		return;
	}
	if (GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Reader.ToSharedRef());
	}
	Reader.Reset();
	if (Bed != nullptr)
	{
		Bed->FadeOut(0.6f, 0.f);
		Bed = nullptr;
	}
	if (VoiceLine != nullptr)
	{
		VoiceLine->Stop();
		VoiceLine = nullptr;
	}
	Pages.Reset();
	Play(PutAwaySound);

	UGameplayStatics::SetGamePaused(this, false);
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
	{
		PC->SetInputMode(FInputModeGameOnly());
	}
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
}

void UTDPaperJournalComponent::ToggleJournal()
{
	if (IsOpen())
	{
		Close();
	}
	else
	{
		Open();
	}
}

void UTDPaperJournalComponent::Step(int32 Direction)
{
	if (List.Num() < 2)
	{
		return;
	}
	Play(PageSound);
	ShowIndex((Current + Direction + List.Num()) % List.Num());
}

void UTDPaperJournalComponent::ShowIndex(int32 Index)
{
	if (!Reader.IsValid() || !List.IsValidIndex(Index))
	{
		return;
	}
	Current = Index;
	const FTDPaperRow* Row = TDPapers::Find(List[Index]);
	const UDataTable* T = TDPapers::Table();
	if (Row == nullptr || T == nullptr)
	{
		return;
	}

	FTDPaperView View;
	View.Kicker = FText::Format(Row->bEvidence ? LOCTEXT("KickerEv", "PAPER {0} / {1}     EVIDENCE") : LOCTEXT("Kicker", "PAPER {0} / {1}"),
		FText::FromString(FString::Printf(TEXT("%02d"), Row->Order)), FText::AsNumber(T->GetRowMap().Num()));
	View.Title = Row->Title;
	View.Where = FText::Format(LOCTEXT("Where", "Found: {0}"), Row->Where);
	View.Author = Row->Author;
	View.Body = Row->Body;
	if (UTexture2D* Page = Row->Image.LoadSynchronous())
	{
		Pages.AddUnique(Page);
		Page->SetForceMipLevelsToBeResident(60.f);   // the full page, not a streamed-down mip
		View.Brush = MakeShared<FSlateBrush>();
		View.Brush->SetResourceObject(Page);
		View.Brush->ImageSize = FVector2D(Page->GetSizeX(), Page->GetSizeY());
		View.Brush->DrawAs = ESlateBrushDrawType::Image;
	}
	Reader->Show(View, Index, List.Num());

	if (VoiceLine != nullptr)
	{
		VoiceLine->Stop();
		VoiceLine = nullptr;
	}
	if (bReadAloud && !Row->Voice.IsNull())
	{
		VoiceLine = Start(Row->Voice.ToSoftObjectPath(), 1.f, 0.05f, true);
	}
}

#undef LOCTEXT_NAMESPACE
