// THE DROP - what every mission's actor needs. See TDMissionStage.h.
#include "Mission/TDMissionStage.h"

#include "Body/TDFootstepComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Materials/MaterialInterface.h"
#include "Components/DecalComponent.h"
#include "Body/TDHeadMotionComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeRay.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "UI/TDFonts.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Text/STextBlock.h"

// "auto ... on": the words of a run by script that goes on through the places and missions after this one, as long as the game is open
static FString GAutoOnStage;

ATDMissionStage::ATDMissionStage()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void ATDMissionStage::BeginPlay()
{
	Super::BeginPlay();
	Fades = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fades->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(400.0, 0.0, 0.0);
	A.FalloffDistance = 9000.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
}

void ATDMissionStage::EndPlay(const EEndPlayReason::Type Reason)
{
	Card(FString());
	if (UTDHeadMotionComponent* Feet = BoundFeet.Get()) { Feet->OnFootDown.RemoveAll(this); }
	Super::EndPlay(Reason);
}

void ATDMissionStage::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr || Who->Interaction == nullptr) { return; }
	Him = Local(Who->GetActorLocation() - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
	if (BoundTo.Get() != Who)
	{
		BoundTo = Who;
		Bound(Who);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] %s begins with the player at %s"), *Number, *Him.ToCompactString());
	}
	// a run by script that was begun with "on" goes on by itself in the next place, and in the next mission
	if (!bAuto && !GAutoOnStage.IsEmpty() && (AutoClock += DeltaSeconds) > 6.f)
	{
		TArray<FString> Words;
		GAutoOnStage.ParseIntoArrayWS(Words);
		UE_LOG(LogTemp, Display, TEXT("[TD auto] goes on: %s, in %s"), *Number, *GetWorld()->GetMapName());
		Command(Words);
	}
	TickStage(DeltaSeconds, Who);
	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD %s] auto: does not go on to the next mission"), *Short); }
			else if (!NextPlace.IsEmpty()) { Game->TravelTo(NextPlace, 0.f); }
			else if (!Game->MissionDone(*Id, 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto)
	{
		if (SnapIn > 0.f)
		{
			SnapIn -= DeltaSeconds;
			if (SnapIn <= 0.f) { FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true); }
			return;
		}
		AutoWait -= DeltaSeconds;
		AutoClock += DeltaSeconds;
		TickAuto(DeltaSeconds, Who);
	}
}

// ------------------------------------------------------------------ spots and things
void ATDMissionStage::OwnSpots(const TArray<ATDMissionSpot*>& All)
{
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionStage::HandleSpot);
	}
}

void ATDMissionStage::Open(ATDMissionSpot* Spot, bool bWanted)
{
	if (Spot == nullptr) { return; }
	const bool bMay = DarkFor < 0.f && HomeIn <= 0.f && !Used.Contains(Spot);
	bool bOn = bWanted && bMay;
	if (!bOn && bMay && Spot->bEnabled && !Spot->bHoldsOn)
	{
		// what he has begun he may finish: a line that starts meanwhile does not take it out of his hands
		const ATDCharacter* Who = BoundTo.Get();
		bOn = Who != nullptr && Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract() && Who->Interaction->GetFocus() == Spot;
	}
	if (Spot->bEnabled != bOn) { Spot->SetEnabled(bOn); }
}

void ATDMissionStage::Shown(AActor* What, bool bThere) const
{
	if (What == nullptr) { return; }
	What->SetActorHiddenInGame(!bThere);
	What->SetActorEnableCollision(bThere);
	// what hangs on it goes with it, and only what went with it comes back with it
	TArray<AActor*> With;
	What->GetAttachedActors(With, true, true);
	for (AActor* A : With)
	{
		if (!bThere && !A->IsHidden()) { WentWith.Add(A); A->SetActorHiddenInGame(true); }
		else if (bThere && WentWith.Remove(A) > 0) { A->SetActorHiddenInGame(false); }
	}
}

// ------------------------------------------------------------------ sounds
USoundBase* ATDMissionStage::Load(const FString& Name)
{
	TObjectPtr<USoundBase>* Known = Heard.Find(Name);
	if (Known == nullptr)
	{
		// "Splash" is this mission's own, "River/Splash" another one's
		FString Of = Sounds, What = Name;
		Name.Split(TEXT("/"), &Of, &What);
		const FString File = FString::Printf(TEXT("S_TD_%s_%s"), *Of, *What);
		Known = &Heard.Add(Name, LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/%s/%s.%s"), *Of, *File, *File), nullptr, LOAD_Quiet | LOAD_NoWarn));
		if (*Known == nullptr)
		{
			// the oldest folders (Creature) do not have their own name in those of their sounds
			*Known = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/%s/S_TD_%s.S_TD_%s"), *Of, *What, *What), nullptr, LOAD_Quiet | LOAD_NoWarn);
		}
		if (*Known == nullptr) { UE_LOG(LogTemp, Warning, TEXT("[TD mission] %s: no sound %s"), *Number, *Name); }
	}
	return *Known;
}

void ATDMissionStage::Sound(const TCHAR* Name, const FVector& Where, float Loud, float Pitch)
{
	if (USoundBase* S = Load(Name)) { UGameplayStatics::PlaySoundAtLocation(this, S, Where, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fades); }
}

void ATDMissionStage::Underfoot(ATDCharacter* Who, int32 Count)
{
	if (Who == nullptr || Who->Footsteps == nullptr) { return; }
	TArray<TObjectPtr<USoundBase>> Steps;
	for (int32 I = 1; I <= Count; ++I) { if (USoundBase* S = Load(FString::Printf(TEXT("Step_%d"), I))) { Steps.Add(S); } }
	if (Steps.Num() < 2) { return; }
	Who->Footsteps->WalkSounds = Steps;
	Who->Footsteps->JogSounds = Steps;
}

void ATDMissionStage::Loop(FName Name, const FVector& Where, float Volume, float Pitch)
{
	TObjectPtr<UAudioComponent>* C = Loops.Find(Name);
	if (C == nullptr)
	{
		if (Volume < 0.004f) { return; }
		USoundBase* S = Load(Name.ToString());
		if (S == nullptr) { Loops.Add(Name, nullptr); return; }
		C = &Loops.Add(Name, UGameplayStatics::SpawnSoundAtLocation(this, S, Where, FRotator::ZeroRotator, FMath::Max(Volume, 0.001f), Pitch, FMath::FRandRange(0.f, 2.f), Fades, nullptr, false));
	}
	if (*C == nullptr) { return; }
	(*C)->SetWorldLocation(Where);
	(*C)->SetVolumeMultiplier(FMath::Max(Volume, 0.001f));
	(*C)->SetPitchMultiplier(Pitch);
}

// ------------------------------------------------------------------ people
void ATDMissionStage::Goes(ATDCharacter* Who, const FVector& M, const FVector& LooksAt) const
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->SetActorLocation(Here(M) + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.0), false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((Here(LooksAt) - Who->GetPawnViewLocation()).Rotation()); }
}

// ------------------------------------------------------------------ boots in the gypsum of the great room
void ATDMissionStage::LeavesPrints(ATDCharacter* Who, double Floor)
{
	const TCHAR* Boot = TEXT("/Game/TheDrop/Props/Cathedral34/Materials/MI_Cathedral34_Print");
	PrintLeft = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("%sL"), Boot), nullptr, LOAD_NoWarn | LOAD_Quiet);
	PrintRight = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("%sR"), Boot), nullptr, LOAD_NoWarn | LOAD_Quiet);
	PrintsTo = Floor + 1.2;
	if (UTDHeadMotionComponent* Feet = BoundFeet.Get()) { Feet->OnFootDown.RemoveAll(this); }
	BoundFeet = Who->HeadMotion.Get();
	if (Who->HeadMotion != nullptr) { Who->HeadMotion->OnFootDown.AddUniqueDynamic(this, &ATDMissionStage::HandleFootDown); }
}

void ATDMissionStage::Print(const FVector& At, double Yaw, bool bLeftFoot)
{
	UMaterialInterface* Boot = bLeftFoot ? PrintLeft : PrintRight;
	if (Boot == nullptr) { return; }
	const FRotator Down(-90.0, Yaw + (bLeftFoot ? -6.0 : 6.0), 0.0);
	const FVector Where = Here(At);
	if (Prints.Num() >= 420)
	{
		UDecalComponent* Old = Prints[PrintNext];
		PrintNext = (PrintNext + 1) % Prints.Num();
		if (Old != nullptr) { Old->SetWorldLocationAndRotation(Where, Down); Old->SetDecalMaterial(Boot); }
		return;
	}
	UDecalComponent* New = UGameplayStatics::SpawnDecalAtLocation(this, Boot, FVector(14.0, 7.5, 18.0), Where, Down);
	if (New == nullptr) { return; }
	New->SetFadeScreenSize(0.0015f);
	New->SetSortOrder(Prints.Num() % 7);
	Prints.Add(New);
}

void ATDMissionStage::HandleFootDown(bool bLeftFoot, float /*Speed*/)
{
	const ATDCharacter* Who = BoundTo.Get();
	if (Who == nullptr || Him.Z > PrintsTo) { return; }
	const FVector Going = Who->GetVelocity().GetSafeNormal2D();
	const double Yaw = Going.IsNearlyZero() ? Who->GetActorRotation().Yaw : Going.Rotation().Yaw;
	const FVector Aside = GetActorTransform().InverseTransformVectorNoScale(FRotator(0.0, Yaw + (bLeftFoot ? -90.0 : 90.0), 0.0).Vector());
	Print(Him + Aside * 0.105 + FVector(0.0, 0.0, 0.02), Yaw, bLeftFoot);
}

// Somebody has come this way while it was dark.
void ATDMissionStage::Walked(const FVector& From, const FVector& To)
{
	const FVector Route = To - From;
	const double Long = Route.Size2D(), Yaw = GetActorTransform().TransformVectorNoScale(Route).Rotation().Yaw;
	const FVector Aside = FVector(-Route.Y, Route.X, 0.0).GetSafeNormal();
	bool bLeft = false;
	for (double At = 0.3; At < Long; At += FMath::FRandRange(0.56, 0.68))
	{
		bLeft = !bLeft;
		FVector Sole = From + Route * (At / Long) + Aside * ((bLeft ? -0.10 : 0.10) + FMath::FRandRange(-0.03, 0.03));
		// the floor has waves, and stones lie on it
		FHitResult Ground;
		FCollisionQueryParams Not(SCENE_QUERY_STAT(TDWalked), true);
		if (const ATDCharacter* Who = BoundTo.Get()) { Not.AddIgnoredActor(Who); }
		if (TDRopeRay::Meets(GetWorld(), Ground, Here(Sole + FVector(0.0, 0.0, 1.6)), Here(Sole - FVector(0.0, 0.0, 1.6)), Not))
		{
			if (Ground.ImpactNormal.Z < 0.85) { continue; }
			Sole.Z = Local(Ground.ImpactPoint).Z;
		}
		Print(Sole + FVector(0.0, 0.0, 0.02), Yaw + FMath::FRandRange(-7.0, 7.0), bLeft);
	}
}

void ATDMissionStage::Stands(ATDPerson* Which, const FVector& M, double Yaw) const
{
	if (Which == nullptr) { return; }
	Which->Stay();
	Which->SetActorLocationAndRotation(Here(M) + FVector(0.0, 0.0, 92.0), FRotator(0.0, GetActorRotation().Yaw + Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
}

FVector ATDMissionStage::Grounded(const FVector& M, double Up, double Down) const
{
	FHitResult Ground;
	FCollisionQueryParams Not(SCENE_QUERY_STAT(TDGrounded), true);
	if (const ATDCharacter* Who = BoundTo.Get()) { Not.AddIgnoredActor(Who); }
	for (TActorIterator<ATDPerson> It(GetWorld()); It; ++It) { Not.AddIgnoredActor(*It); }
	const bool bMet = TDRopeRay::Meets(GetWorld(), Ground, Here(M + FVector(0.0, 0.0, Up)), Here(M - FVector(0.0, 0.0, Down)), Not) && Ground.ImpactNormal.Z > 0.6;
	return bMet ? FVector(M.X, M.Y, Local(Ground.ImpactPoint).Z) : M;
}

void ATDMissionStage::Says(ATDCharacter* Who, const FString& Line, bool bRadio)
{
	if (Who->Radio == nullptr) { return; }
	const bool bOk = bRadio ? Who->Radio->Say(FName(*Line)) : Who->Radio->SayAloud(FName(*Line));
	UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), bRadio ? TEXT("radio") : TEXT("aloud"), *Line, bOk ? TEXT("") : TEXT(": not in the line table"));
}

void ATDMissionStage::Prompts(ATDCharacter* Who, const FString& Keys, const FString& Pad)
{
	LastPrompt = IsUsingPad() && !Pad.IsEmpty() ? Pad : Keys;
	Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
}

bool ATDMissionStage::IsSpoken(const ATDCharacter* Who) const { return Who->Radio != nullptr && Who->Radio->IsTalking(); }

bool ATDMissionStage::IsBusy(const ATDCharacter* Who) const
{
	const FString Toast = Who->Interaction->GetToast().ToString();
	return Who->Interaction->IsHoldingInteract() || (!Toast.IsEmpty() && Toast != LastPrompt);
}

ATDRopeTestHarness* ATDMissionStage::Harness() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return *It; }
	return nullptr;
}

bool ATDMissionStage::IsUsingPad() const
{
	const ATDRopeTestHarness* H = Harness();
	return H != nullptr && H->IsUsingPad();
}

// ------------------------------------------------------------------ black, and words on it
void ATDMissionStage::Fade(float From, float To, float Seconds, bool bHold)
{
	const ATDCharacter* Who = BoundTo.Get();
	APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
	if (PC != nullptr && PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(From, To, Seconds, FLinearColor::Black, false, bHold); }
}

void ATDMissionStage::Card(const FString& Text)
{
	UGameViewportClient* View = GetWorld() != nullptr ? GetWorld()->GetGameViewport() : nullptr;
	if (View == nullptr) { return; }
	if (Text.IsEmpty())
	{
		if (CardWidget.IsValid()) { View->RemoveViewportWidgetContent(CardWidget.ToSharedRef()); }
		CardWidget.Reset();
		CardText.Reset();
		return;
	}
	if (!CardWidget.IsValid())
	{
		CardWidget = SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
			[
				SAssignNew(CardText, STextBlock).Font(TDFonts::Title(26.f, 220)).Justification(ETextJustify::Center).ColorAndOpacity(FLinearColor(0.62f, 0.60f, 0.55f, 1.f))
			];
		CardWidget->SetVisibility(EVisibility::HitTestInvisible);
		View->AddViewportWidgetContent(CardWidget.ToSharedRef(), 40);
	}
	CardText->SetText(FText::FromString(Text));
}

void ATDMissionStage::Ends(ATDCharacter* Who, const FString& Text, float After)
{
	Fade(0.f, 1.f, 3.2f, true);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->SetIgnoreMoveInput(true); }
	Card(Text);
	HomeIn = After;
}

// ------------------------------------------------------------------ the console
void ATDMissionStage::Command(const TArray<FString>& Args)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Args.Num() == 0 || Args[0] == TEXT("step")) { UE_LOG(LogTemp, Display, TEXT("[TD %s] he at %s, %s"), *Short, *Him.ToCompactString(), *Tells()); return; }
	if (Args[0] == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const bool bOk = GoesTo(Args[1], Who);
		UE_LOG(LogTemp, Display, TEXT("[TD %s] goto %s%s"), *Short, *Args[1], bOk ? TEXT("") : TEXT(": no such step"));
		return;
	}
	if (Args[0] == TEXT("auto"))
	{
		bAuto = true;
		bQuits = Args.Contains(TEXT("quit"));
		bKeys = Args.Contains(TEXT("keys"));
		AutoStage = AutoFrom(Args);
		AutoClock = AutoWait = 0.f;
		GAutoOnStage = Args.Contains(TEXT("on")) ? FString::Join(Args, TEXT(" ")) : FString();
		UE_LOG(LogTemp, Display, TEXT("[TD %s] auto from stage %d"), *Short, AutoStage);
	}
}

// ------------------------------------------------------------------ the automatic player
void ATDMissionStage::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD %s] shot %d: %s"), *Short, AutoShots, What);
	SnapIn = 0.6f;                                                 // once his head is still
}

void ATDMissionStage::AutoLook(ATDCharacter* Who, const FVector& Where) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((Where - Who->GetPawnViewLocation()).Rotation()); }
}

bool ATDMissionStage::AutoUntil(bool bThere, float Longest)
{
	if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
	if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD %s] auto: NOT there after %.0f s, stage %d, %s"), *Short, Longest, AutoStage, *Tells()); }
	return true;
}

bool ATDMissionStage::AutoUse(ATDCharacter* Who, AActor* Target, const TCHAR* What)
{
	const bool bShows = Target != nullptr && Who->Interaction->GetFocus() == Target;
	const FString Why = bShows ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
	// With the word "keys" he uses it as a player does. Only then does one see what else that key sets off (TD_Key, Playtest/TDTestKeys.cpp).
	const ATDMissionSpot* Spot = Cast<ATDMissionSpot>(Target);
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (bKeys && bShows && PC != nullptr && Spot != nullptr && !Spot->bHoldsOn)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD %s] auto: %s: by the key, %.1f s"), *Short, What, Spot->HoldSeconds);
		PC->ConsoleCommand(FString::Printf(TEXT("TD_Key E %.2f"), Spot->HoldSeconds + 0.4f));
		return true;
	}
	const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
	UE_LOG(LogTemp, Display, TEXT("[TD %s] auto: %s: %s, the prompt %s%s"), *Short, What, bOk ? TEXT("begun") : TEXT("refused"), bShows ? TEXT("was up") : TEXT("was NOT up"), *Why);
	return bOk;
}

bool ATDMissionStage::AutoWalk(ATDCharacter* Who, const FVector& Feet, double NearCm, float Longest, float Pace)
{
	const FVector To = Here(Feet), From = Who->GetActorLocation();
	const double Left = FVector::Dist2D(From, To);
	if (Left < NearCm) { return true; }
	if (!To.Equals(AutoGoal, 1.0)) { AutoGoal = To; AutoBest = Left + 10.0; AutoStill = 0.f; bAutoGave = false; AutoSince = AutoClock; }
	AutoSince = FMath::Min(AutoSince, AutoClock);
	if (bAutoGave) { return true; }                          // he was put there once: something keeps him a little off it
	AutoStill = Left < AutoBest - 4.0 ? 0.f : AutoStill + GetWorld()->GetDeltaSeconds();
	AutoBest = FMath::Min(AutoBest, Left);
	if (AutoStill > 1.6f / FMath::Max(Pace, 0.2f)) { Who->Jump(); AutoStill = 0.f; }
	if (AutoClock - AutoSince > Longest)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD %s] feet: STUCK at %s, %.0f cm from %s"), *Short, *Him.ToCompactString(), Left, *Feet.ToCompactString());
		AutoShot(TEXT("stuck"));
		// what stops him, and what is under the goal: its height is often only written down roughly
		FHitResult Hit;
		const FCollisionQueryParams Q(SCENE_QUERY_STAT(TDAutoFeet), false, Who);
		const FVector Lift(0.0, 0.0, 4.0);
		if (GetWorld()->SweepSingleByChannel(Hit, From + Lift, From + Lift + (To - From).GetSafeNormal2D() * 40.0, FQuat::Identity, ECC_Pawn, Who->GetCapsuleComponent()->GetCollisionShape(), Q))
		{
			UE_LOG(LogTemp, Display, TEXT("[TD %s] feet: held by %s at %s"), *Short, Hit.GetActor() != nullptr ? *Hit.GetActor()->GetActorNameOrLabel() : TEXT("nothing"), *Local(Hit.ImpactPoint).ToCompactString());
		}
		const double Over = FMath::Max(Feet.Z, Him.Z) + 1.2;
		FHitResult Under;
		const bool bGround = TDRopeRay::Meets(GetWorld(), Under, Here(FVector(Feet.X, Feet.Y, Over)), Here(FVector(Feet.X, Feet.Y, Over - 9.0)), Q);
		const FVector Put(Feet.X, Feet.Y, bGround ? Local(Under.ImpactPoint).Z : FMath::Abs(Feet.Z - Him.Z) < 0.6 ? Feet.Z : Him.Z + 0.1);
		Goes(Who, Put, Put + GetActorForwardVector() + FVector(0.0, 0.0, 1.5));
		bAutoGave = true;
		return true;
	}
	AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 14.0));
	Who->AddMovementInput((To - From).GetSafeNormal2D(), Pace);
	return false;
}

// Looks at it, uses it, waits until it is done.
void ATDMissionStage::AutoDo(ATDCharacter* Who, ATDMissionSpot* Spot, bool bDone, const TCHAR* What, float After)
{
	if (bDone) { AutoNext(After); return; }
	if (AutoClock > 24.f) { UE_LOG(LogTemp, Display, TEXT("[TD %s] auto: %s: NOT done, stage %d"), *Short, What, AutoStage); AutoNext(0.f); return; }
	if (Who->Interaction->IsHoldingInteract()) { AutoWait = 0.2f; return; }
	if (Spot != nullptr) { AutoLook(Who, Spot->GetActorLocation()); }
	if (AutoPlace++ % 2 == 0) { AutoWait = 0.5f; return; }
	AutoUse(Who, Spot, What);
	AutoWait = 0.6f;
}

void ATDMissionStage::AutoEnds(ATDCharacter* Who, const TCHAR* At)
{
	if (AutoPlace == 0)
	{
		UE_LOG(LogTemp, Display, TEXT("[TD %s] auto: finished at: %s, %d shots"), *Short, At, AutoShots);
		AutoPlace = 1;
		AutoWait = 4.f;
		return;
	}
	bAuto = false;
	if (bQuits) { if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ConsoleCommand(TEXT("quit")); } }
}
