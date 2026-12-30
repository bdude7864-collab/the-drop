// THE DROP - the map table of the Rim Base. See TDPlanTable.h.
#include "Mission/TDPlanTable.h"

#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "UI/STDPlanTable.h"
#include "UI/TDGameInstance.h"

#define LOCTEXT_NAMESPACE "TDPlanTableActor"

namespace Plan = TD::Mission::Plan;

namespace
{
	const TCHAR* const KeptAs = TEXT("Plan_");      // in the save: "Plan_1-|2112..."

	FAutoConsoleCommandWithWorldAndArgs CommandPlan(TEXT("TD_Plan"), TEXT("The map table: TD_Plan open | close | solve | key <W|S|A|D|Q|E|Enter|Tab> ... | say"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* PC = World != nullptr ? World->GetFirstPlayerController() : nullptr;
			ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
			TActorIterator<ATDPlanTable> It(World);
			ATDPlanTable* Table = It ? *It : World != nullptr && Who != nullptr ? World->SpawnActor<ATDPlanTable>(Who->GetActorLocation(), FRotator::ZeroRotator) : nullptr;
			if (Table == nullptr || Args.Num() == 0) { return; }
			if (Args[0] == TEXT("open")) { Table->Open(Who); }
			if (Args[0] == TEXT("close")) { Table->Close(); }
			if (Args[0] == TEXT("solve")) { Table->Solve(); }
			if (Args[0] == TEXT("key")) { for (int32 I = 1; I < Args.Num(); ++I) { Table->Press(FKey(*Args[I])); } }
			std::string Wrong;
			for (const Plan::Problem& P : Table->Desk.Ask()) { Wrong += Plan::Says(Table->Desk.T, P).Line + " / "; }
			UE_LOG(LogTemp, Display, TEXT("[TD plan] %s; row %d; %s"), UTF8_TO_TCHAR(Plan::Write(Table->Desk.C).c_str()), Table->Desk.Where(), Wrong.empty() ? TEXT("holds") : UTF8_TO_TCHAR(Wrong.c_str()));
		}));
}

ATDPlanTable::ATDPlanTable()
{
	SpotId = TEXT("Plan");
	Verb = LOCTEXT("Verb", "Look at");
	SpotName = LOCTEXT("Name", "the plan");
	HoldSeconds = 0.f;
	BoxHalf = FVector(75.f, 40.f, 22.f);
}

void ATDPlanTable::BeginPlay()
{
	Super::BeginPlay();
	if (Picture == nullptr) { Picture = LoadObject<UTexture2D>(nullptr, TEXT("/Game/TheDrop/UI/Plan/T_Plan_Table.T_Plan_Table"), nullptr, LOAD_Quiet | LOAD_NoWarn); }
	for (int32 I = 1; I <= 3; ++I)
	{
		const FString Path = FString::Printf(TEXT("/Game/TheDrop/Audio/Permit/S_TD_Permit_Pencil_%02d.S_TD_Permit_Pencil_%02d"), I, I);
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn)) { Strokes.Add(S); }
	}
	if (const UTDGameInstance* Game = GetGameInstance<UTDGameInstance>())
	{
		const FString Line = Game->RecallAfter(KeptAs);
		if (!Line.IsEmpty()) { Desk.C = Plan::Read(Desk.T, TCHAR_TO_UTF8(*Line)); }
	}
}

void ATDPlanTable::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	Close();
	Super::EndPlay(EndPlayReason);
}

void ATDPlanTable::Interact(ATDCharacter* Who)
{
	Open(Who);
}

void ATDPlanTable::Open(ATDCharacter* Who)
{
	APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
	if (IsOpen() || PC == nullptr || GEngine == nullptr || GEngine->GameViewport == nullptr) { return; }
	User = Who;
	SAssignNew(Screen, STDPlanTable).Picture(Picture).OnKey(FTDPlanKey::CreateUObject(this, &ATDPlanTable::Press));
	GEngine->GameViewport->AddViewportWidgetContent(Screen.ToSharedRef(), 40);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Screen);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(false);
	OpenFor = 0.f;
	Screen->SetRenderOpacity(0.f);
	Screen->Sign(Names);
	Refresh();
}

void ATDPlanTable::Close()
{
	if (!IsOpen()) { return; }
	if (GEngine != nullptr && GEngine->GameViewport != nullptr) { GEngine->GameViewport->RemoveViewportWidgetContent(Screen.ToSharedRef()); }
	Screen.Reset();
	if (const ATDCharacter* Who = User.Get())
	{
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->SetInputMode(FInputModeGameOnly()); }
	}
	if (FSlateApplication::IsInitialized()) { FSlateApplication::Get().SetAllUserFocusToGameViewport(); }
	User.Reset();
}

void ATDPlanTable::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (SignedFor >= 0.f)
	{
		SignedFor += DeltaSeconds;
		const int32 Now = SignedFor > 2.5f ? 3 : SignedFor > 1.5f ? 2 : 1;
		if (Now != Names)
		{
			Names = Now;
			Scratch(0.6f);
			if (IsOpen()) { Screen->Sign(Names); Refresh(); }
		}
		if (SignedFor > 6.5f)
		{
			SignedFor = -1.f;
			Close();
		}
	}
	if (!IsOpen()) { return; }
	OpenFor += DeltaSeconds;
	Screen->SetRenderOpacity(FMath::Clamp(OpenFor / 0.28f, 0.f, 1.f));
	if (SaidFor > 0.f && (SaidFor -= DeltaSeconds) <= 0.f) { Screen->Say(FText::GetEmpty(), FText::GetEmpty()); }
}

void ATDPlanTable::Refresh()
{
	if (IsOpen()) { Screen->Show(Desk, bPad); }
}

void ATDPlanTable::Scratch(float Loud)
{
	if (Strokes.Num() > 0) { UGameplayStatics::PlaySound2D(this, Strokes[FMath::RandRange(0, Strokes.Num() - 1)], Loud, FMath::FRandRange(0.94f, 1.06f)); }
}

void ATDPlanTable::Press(const FKey& Key)
{
	if (!IsOpen()) { return; }
	bPad = Key.IsGamepadKey();
	if (Key == EKeys::Tab || Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right) { Close(); return; }
	if (bAgreed) { Refresh(); return; }
	const bool bGo = Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::Gamepad_FaceButton_Bottom;
	const std::string Before = Plan::Write(Desk.C);
	if (Key == EKeys::Up || Key == EKeys::W || Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_LeftStick_Up) { Desk.Go(-1); }
	else if (Key == EKeys::Down || Key == EKeys::S || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::Gamepad_LeftStick_Down) { Desk.Go(1); }
	else if (Key == EKeys::Q || Key == EKeys::PageUp || Key == EKeys::Gamepad_LeftShoulder) { Desk.Jump(-1); }
	else if (Key == EKeys::E || Key == EKeys::PageDown || Key == EKeys::Gamepad_RightShoulder) { Desk.Jump(1); }
	else if (Key == EKeys::Left || Key == EKeys::A || Key == EKeys::Gamepad_DPad_Left || Key == EKeys::Gamepad_LeftStick_Left) { Desk.Turn(-1); }
	else if (bGo && Desk.Here().What == Plan::Row::Kind::Sign) { Ask(); return; }
	else if (bGo || Key == EKeys::Right || Key == EKeys::D || Key == EKeys::Gamepad_DPad_Right || Key == EKeys::Gamepad_LeftStick_Right) { Desk.Turn(1); }
	else { return; }
	if (Plan::Write(Desk.C) != Before)
	{
		Scratch();
		// what was said about it was about another plan
		SaidFor = FMath::Min(SaidFor, 1.2f);
	}
	Refresh();
}

void ATDPlanTable::Ask()
{
	const std::vector<Plan::Problem> Wrong = Desk.Ask();
	const Plan::Remark R = Wrong.empty() ? Plan::Agreed() : Plan::Says(Desk.T, Wrong.front());
	const FText Who = FText::FromString(UTF8_TO_TCHAR(R.Who.c_str())), Line = FText::FromString(UTF8_TO_TCHAR(R.Line.c_str()));
	UE_LOG(LogTemp, Display, TEXT("[TD plan] signed: %s; %d wrong; %s: %s"), UTF8_TO_TCHAR(Plan::Write(Desk.C).c_str()), static_cast<int32>(Wrong.size()), *Who.ToString(), *Line.ToString());
	if (IsOpen()) { Screen->Say(Who, Line); }
	SaidFor = 3.f + 0.055f * Line.ToString().Len();
	if (Wrong.empty())
	{
		bAgreed = true;
		SignedFor = 0.f;
		if (UTDGameInstance* Game = GetGameInstance<UTDGameInstance>())
		{
			Game->ForgetAfter(KeptAs);
			Game->Remember(FName(*(FString(KeptAs) + UTF8_TO_TCHAR(Plan::Write(Desk.C).c_str()))));
		}
	}
	Refresh();
	OnAsked.Broadcast(static_cast<int32>(Wrong.size()));
}

void ATDPlanTable::Solve()
{
	using K = Plan::Row::Kind;
	const auto Set = [this](Plan::Row Row, TFunctionRef<bool()> Is)
	{
		Desk.Put(Row);
		for (int32 I = 0; I < 12 && !Is(); ++I) { Desk.Turn(1); }
	};
	const int32 Cut = static_cast<int32>(Desk.T.Ropes.size()) > 5 ? 2 : -1;      // the sixty that is a forty now
	Set({K::When, 0}, [this] { return Desk.C.Window == 1; });
	for (int32 I = 0; I < 5; ++I)
	{
		const Plan::Carrier Who = I == 2 || I == 3 ? Plan::Carrier::Eli : Plan::Carrier::Priya;
		Set({K::Thing, I}, [this, I, Who] { return Desk.C.Has[static_cast<size_t>(I)] == Who; });
	}
	Set({K::Thing, 5}, [this] { return Desk.C.Has[5] == Plan::Carrier::Eli; });
	Set({K::Line, 0}, [this] { return Desk.C.RopeFor[0] == 4; });
	Set({K::Line, 1}, [this] { return Desk.C.RopeFor[1] == 1; });
	Set({K::Line, 2}, [this, Cut] { return Desk.C.RopeFor[2] == (Cut >= 0 ? Cut : 2); });
	Set({K::Bearer, 1}, [this] { return Desk.C.RopeWith[1] == Plan::Carrier::Priya; });
	Set({K::Bearer, 2}, [this] { return Desk.C.RopeWith[2] == Plan::Carrier::Eli; });
	Desk.Put({K::Sign, 0});
	Refresh();
}

#undef LOCTEXT_NAMESPACE
