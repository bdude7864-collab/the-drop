// THE DROP - somebody who has to be looked over. See TDCasualty.h.
#include "Mission/TDCasualty.h"

#include "Animation/AnimationAsset.h"
#include "Cast/TDHumanComponent.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Mission/TDPerson.h"
#include "ReferenceSkeleton.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"

#define LOCTEXT_NAMESPACE "TDCasualty"

namespace
{
	using EAsk = TD::Mission::TriageAsk;

	constexpr double CasualtyNearCm = 250.0;

	// red, yellow and green as they are printed: worn, not glowing
	const FLinearColor CasualtyColours[] = {FLinearColor(0.02f, 0.02f, 0.02f), FLinearColor(0.42f, 0.012f, 0.010f), FLinearColor(0.62f, 0.36f, 0.012f), FLinearColor(0.018f, 0.20f, 0.045f)};

	// Where a bone is while the body stands in its rest pose (the body's own space).
	bool CasualtyRest(const USkeletalMeshComponent* Body, FName Bone, FTransform& Out)
	{
		const USkeletalMesh* Mesh = Body != nullptr ? Body->GetSkeletalMeshAsset() : nullptr;
		const int32 Index = Mesh != nullptr ? Mesh->GetRefSkeleton().FindBoneIndex(Bone) : INDEX_NONE;
		if (Index == INDEX_NONE)
		{
			return false;
		}
		Out = FTransform::Identity;
		for (int32 I = Index; I != INDEX_NONE; I = Mesh->GetRefSkeleton().GetParentIndex(I))
		{
			Out = Out * Mesh->GetRefSkeleton().GetRefBonePose()[I];
		}
		return true;
	}

	FAutoConsoleCommandWithWorldAndArgs CasualtyCommand(TEXT("TD_Band"), TEXT("TD_Band <name> <1-3>: looks them over and puts that band on."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDCasualty> It(World); World != nullptr && It; ++It)
			{
				if (Args.Num() > 1 && It->CasualtyId.ToString().Equals(Args[0], ESearchCase::IgnoreCase))
				{
					It->Skip(FCString::Atoi(*Args[1]));
				}
				UE_LOG(LogTemp, Display, TEXT("[TD triage] %s: band %d, right is %d%s"), *It->CasualtyId.ToString(), It->GetBand(), It->GetRightBand(), It->IsBleeding() ? TEXT(", bleeding") : TEXT(""));
			}
		}));
}

ATDCasualty::ATDCasualty()
{
	PrimaryActorTick.bCanEverTick = true;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	RootComponent = Box;
	Box->SetHiddenInGame(true);
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetCollisionObjectType(ECC_WorldDynamic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Box->SetCanEverAffectNavigation(false);
	BandMesh = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(TEXT("/Game/TheDrop/Props/Rescue/SM_Triage_Band.SM_Triage_Band")));
	TourniquetMesh = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(TEXT("/Game/TheDrop/Props/Rescue/SM_Tourniquet.SM_Tourniquet")));
}

void ATDCasualty::BeginPlay()
{
	Super::BeginPlay();
	Box->SetBoxExtent(BoxHalf);
	TD::Mission::TriageFacts Facts;
	Facts.bWalks = bWalks;
	Facts.bBleeds = bBleeds;
	Facts.bTalks = bTalks;
	Facts.bPenetrating = bPenetrating;
	Facts.bBreathes = bBreathes;
	Facts.BleedMinutes = BleedMinutes;
	Logic.Begin(Facts);
	if (Person != nullptr)
	{
		// round the chest of somebody who sits, and in front of what the person's own capsule catches
		SetActorLocationAndRotation(Person->GetActorTransform().TransformPosition(FVector(14.0, 0.0, 22.0)), Person->GetActorRotation());
		AttachToActor(Person, FAttachmentTransformRules::KeepWorldTransform);
		BandOn = Make(BandMesh, TEXT("Band"));
		TourniquetOn = bBleeds ? Make(TourniquetMesh, TEXT("Tourniquet")) : nullptr;
	}
	UE_LOG(LogTemp, Display, TEXT("[TD triage] %s is %s: right is %d"), *CasualtyId.ToString(), *GetNameSafe(Person), Logic.GetRightBand());
}

UStaticMeshComponent* ATDCasualty::Make(const TSoftObjectPtr<UStaticMesh>& Mesh, const TCHAR* Name)
{
	UStaticMesh* M = Mesh.LoadSynchronous();
	if (M == nullptr)
	{
		return nullptr;
	}
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Person, Name);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(M);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->SetupAttachment(Person->GetRootComponent());
	C->RegisterComponent();
	C->SetVisibility(false);
	return C;
}

// Round the limb between two bones, so far along it, its axis along the limb.
bool ATDCasualty::PlaceOn(UStaticMeshComponent* What, const TCHAR* From, const TCHAR* To, float Along01, float OffCm) const
{
	UTDHumanComponent* Human = Person != nullptr ? Person->FindComponentByClass<UTDHumanComponent>() : nullptr;
	if (What == nullptr || Human == nullptr)
	{
		return false;
	}
	TArray<USkeletalMeshComponent*> Bodies;
	Person->GetComponents(Bodies, true);
	FTransform A, B;
	for (const USkeletalMeshComponent* Body : Bodies)
	{
		if (CasualtyRest(Body, FName(From), A) && CasualtyRest(Body, FName(To), B))
		{
			const FVector Limb = B.GetLocation() - A.GetLocation(), Dir = Limb.GetSafeNormal();
			// the mesh's own Z is the axis of its ring; what is outside on it (+X: the rod, the lettering) looks forward
			const FQuat Turn = FRotationMatrix::MakeFromZX(Dir, FVector(0.0, 1.0, 0.0)).ToQuat();
			Human->Fix(What, FName(From), FTransform(Turn, A.GetLocation() + Limb * Along01 + Dir * OffCm));
			What->SetVisibility(true);
			return true;
		}
	}
	return false;
}

bool ATDCasualty::CanUse() const
{
	return bUsable && Person != nullptr && !Person->IsHidden() && Person->TalkFirst.IsNone();
}

FText ATDCasualty::GetInteractVerb() const
{
	if (!CanUse() || IsLookedOver())
	{
		return FText::GetEmpty();
	}
	return Logic.NeedsHands() ? LOCTEXT("Stop", "Stop the bleeding") : LOCTEXT("Look", "Look over");
}

FText ATDCasualty::GetInteractName() const
{
	return CanUse() && Person != nullptr ? Person->PersonName : FText::GetEmpty();
}

float ATDCasualty::GetInteractHoldSeconds() const
{
	if (Logic.NeedsHands())
	{
		return static_cast<float>(4.0 * (1.0 - Logic.GetPressing())) + 0.05f;
	}
	// as many questions as there are until the hands have something to do
	const int32 At = static_cast<int32>(Logic.GetAsk());
	const int32 To = static_cast<int32>(bBleeds && Logic.IsBleeding() && Logic.GetAsk() <= EAsk::Bleeding ? EAsk::Talking : EAsk::Done);
	return FMath::Max(0.1f, 0.6f * (To - At - static_cast<float>(Logic.GetAsking()))) + 0.05f;
}

void ATDCasualty::Told()
{
	EAsk What;
	bool bYes = false;
	while (Logic.TakeAnswer(What, bYes))
	{
		const auto Line = [this, bYes](const FText& Ask, const FText& More)
		{
			FString S = Ask.ToString() + (bYes ? TEXT(" Yes.") : TEXT(" No."));
			if (!More.IsEmpty()) { S += TEXT(" ") + More.ToString(); }
			Answers.Add(S);
			ShownFor = 0.f;
			LineIn = 0.f;
			UE_LOG(LogTemp, Display, TEXT("[TD triage] %s: %s"), *CasualtyId.ToString(), *S);
		};
		switch (What)
		{
		case EAsk::Walking: Line(LOCTEXT("Walking", "Walking?"), LookWalk); break;
		case EAsk::Bleeding: Line(LOCTEXT("Bleeding", "Bleeding badly?"), LookBleed); break;
		case EAsk::Talking: Line(LOCTEXT("Talking", "Talking?"), LookTalk); break;
		case EAsk::Penetrating: Line(LOCTEXT("Penetrating", "Hit in the chest or belly?"), FText::GetEmpty()); break;
		case EAsk::Breathing: Line(LOCTEXT("Breathing", "Breathing?"), FText::GetEmpty()); break;
		default: break;
		}
	}
}

void ATDCasualty::ShowAnswers(ATDCharacter* Who, float Seconds) const
{
	if (Who == nullptr || Who->Interaction == nullptr || Answers.Num() == 0)
	{
		return;
	}
	// the last two answers: they come quicker than one reads five
	FString S;
	for (int32 I = FMath::Max(0, Answers.Num() - 2); I < Answers.Num(); ++I) { S += (S.IsEmpty() ? TEXT("") : TEXT("   ")) + Answers[I]; }
	Who->Interaction->ShowToast(FText::FromString(S), Seconds);
}

void ATDCasualty::Interact(ATDCharacter* Who)
{
	if (!CanUse())
	{
		return;
	}
	// the hold's clock and the questions' own do not agree to the frame: what was begun is done
	const bool bHands = bForHands && Logic.NeedsHands();
	for (int32 I = 0; I < 400 && (bHands ? Logic.NeedsHands() : Logic.GetAsk() != EAsk::Done && !Logic.NeedsHands()); ++I)
	{
		Logic.Tick(1.0 / 60.0, !bHands, bHands);
	}
	Told();
	if (bHands)
	{
		ShowTourniquet();
		if (Who != nullptr && Who->Interaction != nullptr) { Who->Interaction->ShowToast(LOCTEXT("Holds", "It holds. The time goes on the white tab"), 3.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD triage] %s: the tourniquet is on, %.0f %% left of him"), *CasualtyId.ToString(), 100.0 * Logic.GetStrength());
	}
	else
	{
		ShowAnswers(Who, 4.5f);
	}
	LineIn = 2.6f;
}

void ATDCasualty::ShowTourniquet()
{
	PlaceOn(TourniquetOn, bHurtLeft ? TEXT("thigh_l") : TEXT("thigh_r"), bHurtLeft ? TEXT("calf_l") : TEXT("calf_r"), 0.56f, 0.f);
}

void ATDCasualty::PutBand(int32 Band)
{
	if (Band < 1 || Band > 3 || Logic.GetBand() == Band)
	{
		return;
	}
	Logic.SetBand(Band);
	if (Logic.GetBand() != Band)
	{
		return;
	}
	if (PlaceOn(BandOn, bBandLeft ? TEXT("lowerarm_l") : TEXT("lowerarm_r"), bBandLeft ? TEXT("hand_l") : TEXT("hand_r"), 1.f, -1.2f))
	{
		const int32 Slot = BandOn->GetMaterialIndex(TEXT("M_Fire_LensBand"));
		if (UMaterialInstanceDynamic* M = BandOn->CreateDynamicMaterialInstance(FMath::Max(Slot, 0))) { M->SetVectorParameterValue(TEXT("Colour"), CasualtyColours[Band]); }
	}
	if (USoundBase* Tear = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Bus/S_TD_Squeeze.S_TD_Squeeze"), nullptr, LOAD_Quiet | LOAD_NoWarn))
	{
		UGameplayStatics::PlaySoundAtLocation(this, Tear, GetActorLocation(), 0.35f, 1.7f);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD triage] %s: band %d%s"), *CasualtyId.ToString(), Band, Band == Logic.GetRightBand() ? TEXT("") : TEXT(", which is not the right one"));
	OnBand.Broadcast(this, Band);
}

void ATDCasualty::Skip(int32 Band)
{
	if (Person != nullptr) { Person->TalkFirst = NAME_None; }
	for (int32 I = 0; I < 1200 && !IsLookedOver(); ++I) { Logic.Tick(1.0 / 60.0, true, Logic.NeedsHands()); }
	Told();
	if (bBleeds) { ShowTourniquet(); }
	PutBand(Band);
}

bool ATDCasualty::IsLookedAt(const ATDCharacter* Who) const
{
	const APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr;
	if (PC == nullptr)
	{
		return false;
	}
	FVector Eyes;
	FRotator Look;
	PC->GetPlayerViewPoint(Eyes, Look);
	const FVector To = GetActorLocation() - Eyes;
	return To.Size() < CasualtyNearCm && (To.GetSafeNormal() | Look.Vector()) > 0.80;
}

void ATDCasualty::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const bool bCan = CanUse();
	const bool bWants = bCan && !IsLookedOver();
	if ((Box->GetCollisionEnabled() == ECollisionEnabled::QueryOnly) != bWants)
	{
		Box->SetCollisionEnabled(bWants ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
	}
	Logic.Tick(DeltaSeconds, bHeld && !bForHands, bHeld && bForHands);
	Told();
	ATDCharacter* Who = Cast<ATDCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
	if (bHeld)
	{
		ShowAnswers(Who, 2.5f);
	}
	bHeld = false;
	LineIn -= DeltaSeconds;

	if (bBleeds && !bQuiet && Logic.GetStrength() < 0.35 && Person != nullptr)
	{
		// he has lost too much: he goes quiet, but he does not go
		bQuiet = true;
		FTDRestingMood Mood;
		Mood.Mood = ETDMood::Tired;
		Mood.Strength = 1.f;
		if (UTDHumanComponent* Human = Person->FindComponentByClass<UTDHumanComponent>()) { Human->SetRestingMood(Mood); }
		UE_LOG(LogTemp, Display, TEXT("[TD triage] %s has gone quiet"), *CasualtyId.ToString());
	}

	const bool bLooks = bCan && IsLookedOver() && IsLookedAt(Who) && (Who->Talk == nullptr || !Who->Talk->IsTalking());
	ShownFor = bLooks == bWasLookedAt ? ShownFor + DeltaSeconds : 0.f;
	bWasLookedAt = bLooks;
	if (!bLooks || Who->Interaction == nullptr)
	{
		return;
	}
	const APlayerController* PC = Cast<APlayerController>(Who->GetController());
	Who->Interaction->TakeKeys();
	const FKey Keys[3][3] = {{EKeys::One, EKeys::NumPadOne, EKeys::Gamepad_FaceButton_Left}, {EKeys::Two, EKeys::NumPadTwo, EKeys::Gamepad_FaceButton_Top}, {EKeys::Three, EKeys::NumPadThree, EKeys::Gamepad_FaceButton_Bottom}};
	for (int32 I = 0; I < 3; ++I)
	{
		if (PC->WasInputKeyJustPressed(Keys[I][0]) || PC->WasInputKeyJustPressed(Keys[I][1]) || PC->WasInputKeyJustPressed(Keys[I][2]))
		{
			PutBand(I + 1);
			LineIn = 0.f;
			ShownFor = 0.f;
		}
	}
	// a band that is on is only talked about for a moment
	if (LineIn <= 0.f && (Logic.GetBand() == 0 || ShownFor < 3.f))
	{
		LineIn = 0.25f;
		const FText Names[] = {FText::GetEmpty(), LOCTEXT("Red", "First"), LOCTEXT("Yellow", "Next"), LOCTEXT("Green", "Can wait")};
		Who->Interaction->ShowToast(Logic.GetBand() == 0 ? LOCTEXT("Which", "Which band?   1 red, first   2 yellow, next   3 green, can wait")
			: FText::Format(LOCTEXT("On", "{0}: {1}.   1, 2 or 3 puts on another"), Person->PersonName, Names[Logic.GetBand()]), 0.8f);
	}
}

#undef LOCTEXT_NAMESPACE
