// THE DROP - conversations. See TDTalkComponent.h.
#include "Talk/TDTalkComponent.h"

#include "Cast/TDHumanComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/TDInteractionComponent.h"
#include "InputCoreTypes.h"
#include "Rope/TDRopeTestHarness.h"
#include "UI/STDTalk.h"

#define LOCTEXT_NAMESPACE "TDTalk"

namespace
{
	// In [brackets]: something Eli does, not says, so there's no line of his to wait for.
	bool TalkIsAction(const FText& Choice)
	{
		return Choice.ToString().TrimStartAndEnd().StartsWith(TEXT("["));
	}

	// Whoever is at the other end, if they're a person standing there and not a voice on the radio.
	UTDHumanComponent* FaceOf(const AActor* Who)
	{
		return Who != nullptr ? Who->FindComponentByClass<UTDHumanComponent>() : nullptr;
	}
}

UTDTalkComponent::UTDTalkComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	Lines = TSoftObjectPtr<UDataTable>(FSoftObjectPath(TEXT("/Game/TheDrop/Talk/DT_TD_Talk.DT_TD_Talk")));
}

void UTDTalkComponent::EnsureWidget()
{
	if (!Widget.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		SAssignNew(Widget, STDTalk);
		GEngine->GameViewport->AddViewportWidgetContent(Widget.ToSharedRef(), 31);
	}
}

void UTDTalkComponent::Offer(AActor* InWith, FName First)
{
	OfferedBy = InWith;
	OfferedFirst = First;
	OfferLeft = 0.25f;
}

bool UTDTalkComponent::Begin(FName First, AActor* InWith)
{
	const UDataTable* Table = Lines.LoadSynchronous();
	if (Table == nullptr)
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD talk] no line table (%s): run unreal/Python/td_ue_talk.py"), *Lines.ToString());
		return false;
	}
	// Nothing is touched until the first line is known to exist: a conversation already running keeps its lines
	// (Rows) if this one can't begin, and is ended cleanly if it can.
	if (First.IsNone() || Table->FindRow<FTDTalkLine>(First, TEXT("TDTalk"), false) == nullptr)
	{
		UE_LOG(LogTemp, Warning, TEXT("[TD talk] no line called %s: nothing begins"), *First.ToString());
		return false;
	}
	if (Runner.IsTalking())
	{
		Runner.Stop();
	}
	// every line you can get to from the first, numbered in the order they're found
	Names.Reset();
	Rows.Reset();
	const auto IndexOf = [this, Table](FName Name) -> int32
	{
		if (Name.IsNone())
		{
			return -1;
		}
		const int32 Known = Names.IndexOfByKey(Name);
		if (Known != INDEX_NONE)
		{
			return Known;
		}
		const FTDTalkLine* Row = Table->FindRow<FTDTalkLine>(Name, TEXT("TDTalk"), false);
		if (Row == nullptr)
		{
			UE_LOG(LogTemp, Warning, TEXT("[TD talk] no line called %s: the conversation ends there"), *Name.ToString());
			return -1;
		}
		Names.Add(Name);
		Rows.Add(*Row);
		return Names.Num() - 1;
	};
	if (IndexOf(First) < 0)
	{
		return false;
	}
	Nodes.Reset();
	for (int32 I = 0; I < Names.Num(); ++I)   // grows as it goes
	{
		const FTDTalkLine Row = Rows[I];
		TD::Talk::Line Node;
		Node.Seconds = Row.Seconds > 0.f ? Row.Seconds : TD::Talk::ReadingSeconds(Row.Line.ToString().Len());
		Node.bOutcome = !Row.Outcome.IsNone();
		const FText* Choices[TD::Talk::MaxChoices] = {&Row.Choice1, &Row.Choice2, &Row.Choice3};
		const FName Nexts[TD::Talk::MaxChoices] = {Row.Next1, Row.Next2, Row.Next3};
		for (int32 C = 0; C < TD::Talk::MaxChoices && !Choices[C]->IsEmpty(); ++C)
		{
			Node.ChoiceNext[C] = IndexOf(Nexts[C]);
			Node.ChoiceSeconds[C] = TalkIsAction(*Choices[C]) ? 0.0 : TD::Talk::ReadingSeconds(Choices[C]->ToString().Len());
			Node.NumChoices = C + 1;
		}
		Node.Next = Node.NumChoices > 0 ? -1 : IndexOf(Row.Next);
		Nodes.Add(Node);
	}
	With = InWith;
	if (!Runner.Start(Nodes.GetData(), Nodes.Num(), 0))
	{
		return false;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD talk] %s begins (%d lines) with %s"), *First.ToString(), Nodes.Num(), *GetNameSafe(InWith));
	return true;
}

void UTDTalkComponent::Stop()
{
	Runner.Stop();
}

bool UTDTalkComponent::Pick(int32 Index)
{
	return Runner.Choose(Index);
}

void UTDTalkComponent::ShowCurrent()
{
	EnsureWidget();
	const int32 At = Runner.Current();
	if (!Widget.IsValid() || !Rows.IsValidIndex(At))
	{
		return;
	}
	const FTDTalkLine& Row = Rows[At];
	TArray<FText> Choices;
	const FText* All[TD::Talk::MaxChoices] = {&Row.Choice1, &Row.Choice2, &Row.Choice3};
	for (int32 C = 0; C < Nodes[At].NumChoices; ++C)
	{
		Choices.Add(*All[C]);
	}
	Widget->ShowLine(Row.Speaker, Row.Line, Choices);
	bPromptUp = false;
}

void UTDTalkComponent::Heard(TD::Talk::Event Event)
{
	switch (Event)
	{
	case TD::Talk::Event::NewLine:
	{
		ShowCurrent();
		const FTDTalkLine& Row = Rows[Runner.Current()];
		UE_LOG(LogTemp, Display, TEXT("[TD talk] %s: %s"), *Row.Speaker.ToString(), *Row.Line.ToString());
		if (UTDHumanComponent* Face = FaceOf(With.Get()))
		{
			Face->Say(Row.Line.ToString(), Row.Seconds, Row.Mood, Row.Strength);
		}
		if (!Row.Outcome.IsNone())
		{
			UE_LOG(LogTemp, Display, TEXT("[TD talk] outcome: %s"), *Row.Outcome.ToString());
			OnOutcome.Broadcast(Row.Outcome, With.Get());
		}
		break;
	}
	case TD::Talk::Event::Replying:
	{
		const FTDTalkLine& Row = Rows[Runner.Current()];
		const FText* All[TD::Talk::MaxChoices] = {&Row.Choice1, &Row.Choice2, &Row.Choice3};
		const FText& Said = *All[Runner.Picked()];
		UE_LOG(LogTemp, Display, TEXT("[TD talk] Eli: %s"), *Said.ToString());
		if (UTDHumanComponent* Face = FaceOf(With.Get()))
		{
			Face->Hush();
		}
		if (Widget.IsValid() && !TalkIsAction(Said))
		{
			Widget->ShowLine(LOCTEXT("Eli", "Eli"), Said, TArray<FText>());
		}
		break;
	}
	case TD::Talk::Event::Ended:
		if (UTDHumanComponent* Face = FaceOf(With.Get()))
		{
			Face->Hush();
		}
		if (Widget.IsValid())
		{
			Widget->Hide();
		}
		UE_LOG(LogTemp, Display, TEXT("[TD talk] ended"));
		OnEnded.Broadcast(With.Get());
		With = nullptr;
		break;
	default:
		break;
	}
}

void UTDTalkComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const APlayerController* PC = Pawn != nullptr ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	const bool bMine = PC != nullptr && Pawn->IsLocallyControlled();

	if (Runner.IsTalking())
	{
		// walked off, or they've gone
		if (With.IsStale() || (With.IsValid() && FVector::Dist(With->GetActorLocation(), GetOwner()->GetActorLocation()) > WalkAwayRange))
		{
			Runner.Stop();
		}
		else if (bMine)
		{
			if (PC->WasInputKeyJustPressed(EKeys::One) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Left)) { Runner.Choose(0); }
			else if (PC->WasInputKeyJustPressed(EKeys::Two) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Top)) { Runner.Choose(1); }
			else if (PC->WasInputKeyJustPressed(EKeys::Three) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Right)) { Runner.Choose(2); }
			else if (PC->WasInputKeyJustPressed(EKeys::E) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom)) { Runner.Skip(); }
		}
	}
	else
	{
		// someone's willing: "[E] Talk", unless there's something in reach that E is for
		OfferLeft -= DeltaTime;
		const UTDInteractionComponent* Hands = GetOwner()->FindComponentByClass<UTDInteractionComponent>();
		const bool bOffer = OfferLeft > 0.f && OfferedBy.IsValid() && (Hands == nullptr || Hands->GetFocus() == nullptr);
		if (bOffer != bPromptUp)
		{
			EnsureWidget();
			if (Widget.IsValid())
			{
				if (bOffer) { Widget->ShowPrompt(ATDRopeTestHarness::WasPadLast() ? LOCTEXT("TalkPromptPad", "[X]  Talk") : LOCTEXT("TalkPrompt", "[E]  Talk")); }
				else { Widget->Hide(); }
			}
			bPromptUp = bOffer;
		}
		if (bOffer && bMine && (PC->WasInputKeyJustPressed(EKeys::E) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Left)))
		{
			Begin(OfferedFirst, OfferedBy.Get());
		}
	}
	Heard(Runner.Tick(DeltaTime));
}

void UTDTalkComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Widget.IsValid() && GEngine != nullptr && GEngine->GameViewport != nullptr)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Widget.ToSharedRef());
	}
	Widget.Reset();
	Super::EndPlay(Reason);
}

#undef LOCTEXT_NAMESPACE
