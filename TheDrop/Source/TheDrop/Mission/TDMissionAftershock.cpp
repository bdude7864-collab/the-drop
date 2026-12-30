// THE DROP - mission 1.6 in a level. See TDMissionAftershock.h.
#include "Mission/TDMissionAftershock.h"

#include "Body/TDHeadMotionComponent.h"
#include "Body/TDInjuryComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Cast/TDFearSubsystem.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Mission/TDCallOutComponent.h"
#include "Mission/TDCallPoint.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"
#include "World/TDDustComponent.h"
#include "World/TDSqueeze.h"

#define LOCTEXT_NAMESPACE "TDMissionAftershock"

namespace
{
	namespace A16 = TD::Mission::Aftershock;

	FAutoConsoleCommandWithWorldAndArgs CommandM16(TEXT("TD_M16"), TEXT("Mission 1.6: TD_M16 step | goto <step> | auto [quit] [from <stage>]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionAftershock> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m16] no mission 1.6 in this level"));
		}));

	const FName Falls16(TEXT("TD_M16_Falls")), Before16(TEXT("TD_M16_Before")), After16(TEXT("TD_M16_After"));
	constexpr double Gravity16 = 981.0;
	constexpr double SlabTakes = 2.5;      // cm the slab comes up while the prop takes it
	constexpr double SlabFalls = 58.0;     // cm it comes down at the end

	struct FNamedSound { const TCHAR* Name; const TCHAR* Path; };
	const FNamedSound Heard16[] = {
		{TEXT("Rattle"), TEXT("Cut/S_TD_Cut_Rattle")}, {TEXT("Roar"), TEXT("Cut/S_TD_Cut_Roar")}, {TEXT("Cracks"), TEXT("Cut/S_TD_Cut_Cracks")}, {TEXT("Glass"), TEXT("Cut/S_TD_Cut_Break_Glass")},
		{TEXT("Alarm"), TEXT("Cut/S_TD_Cut_Alarm")}, {TEXT("Metal"), TEXT("Cut/S_TD_Cut_Knock_Metal")}, {TEXT("Wood"), TEXT("Court/S_TD_Wood_Bang")}, {TEXT("Rocks"), TEXT("Ambience/S_TD_Rockfall_02")},
		{TEXT("Thump1"), TEXT("Bus/S_TD_Rock_Knock_01")}, {TEXT("Thump2"), TEXT("Bus/S_TD_Rock_Knock_02")}, {TEXT("Thump3"), TEXT("Bus/S_TD_Rock_Knock_03")}, {TEXT("Creak1"), TEXT("Bus/S_TD_Bus_Groan_01")},
		{TEXT("Creak2"), TEXT("Bus/S_TD_Bus_Groan_03")}, {TEXT("Scrape"), TEXT("Bus/S_TD_Haul_Scrape")}, {TEXT("Trickle"), TEXT("Bus/S_TD_Rock_Trickle_02")}, {TEXT("Knock"), TEXT("Horror/S_TD_Knock_02")},
		{TEXT("Tape"), TEXT("Craft/S_TD_Craft_Tape")}, {TEXT("Groan"), TEXT("Court/S_TD_Block_Groan_01")}};
}

ATDMissionAftershock::ATDMissionAftershock()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Dust = CreateDefaultSubobject<UTDDustComponent>(TEXT("Dust"));
	Balcony = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(TEXT("/Game/TheDrop/Environment/HalloranCourt/Meshes/SM_HC_Balcony.SM_HC_Balcony")));
}

void ATDMissionAftershock::BeginPlay()
{
	Super::BeginPlay();
	for (const FNamedSound& S : Heard16)
	{
		const FString Path = FString::Printf(TEXT("/Game/TheDrop/Audio/%s"), S.Path);
		Sounds.Add(S.Name, LoadObject<USoundBase>(nullptr, *(Path + TEXT(".") + FPaths::GetBaseFilename(Path))));
	}
	Fade = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fade->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(400.0, 0.0, 0.0);
	A.FalloffDistance = 5000.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;

	for (ATDMissionSpot* Spot : {Stand.Get(), Collar.Get(), PullClear.Get(), Splint.Get(), Strap.Get(), Call.Get(), Lift.Get()})
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionAftershock::HandleSpot);
		Spot->OnHoldProgress.AddUObject(this, &ATDMissionAftershock::HandleHold);
	}
	if (GapOut != nullptr) { GapOut->bOpen = false; GapOut->OnThrough.AddUObject(this, &ATDMissionAftershock::HandleCrawl, false); }
	if (GapIn != nullptr) { GapIn->bOpen = false; GapIn->OnThrough.AddUObject(this, &ATDMissionAftershock::HandleCrawl, true); }
	if (Theo != nullptr) { TheoBase = Theo->GetActorLocation(); Theo->TalkFirst = NAME_None; }
	if (Slab != nullptr) { SlabBase = Slab->GetActorLocation(); }
	if (Prop != nullptr) { Prop->SetActorHiddenInGame(true); Prop->SetActorEnableCollision(false); }
	if (Sled != nullptr) { Sled->SetActorHiddenInGame(true); Sled->SetActorEnableCollision(false); }
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { It->bShowReadout = false; }

	// what will have come down is there already, unseen, as it will lie
	FRandomStream Rand(1626);
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(Falls16)) { continue; }
		FFalling F;
		F.Piece = *It;
		F.To = It->GetActorTransform();
		const FVector Size = It->GetComponentsBoundingBox(true).GetSize();
		const double High = Rand.FRandRange(260.0, 1050.0);
		F.From = FTransform(FQuat(FRotator(Rand.FRandRange(-160.0, 160.0), Rand.FRandRange(-180.0, 180.0), Rand.FRandRange(-160.0, 160.0))), F.To.GetLocation() + FVector(Rand.FRandRange(-70.0, 70.0), Rand.FRandRange(-190.0, -40.0), High), F.To.GetScale3D());
		F.Wait = Rand.FRandRange(0.45f, 2.3f);
		F.Seconds = FMath::Sqrt(2.0 * High / Gravity16);
		F.Weight = FMath::Clamp(static_cast<float>(Size.X * Size.Y * Size.Z / 1.2e6), 0.1f, 1.f);
		It->SetActorHiddenInGame(true);
		It->SetActorEnableCollision(false);
		Falling.Add(F);
	}
	ShowTagged(After16, false);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.6 aftershock: Theo %s, gap %s and %s, %d pieces to fall, way %.0f cm"), *GetNameSafe(Theo), *GetNameSafe(GapOut), *GetNameSafe(GapIn), Falling.Num(), WayLength());
}

void ATDMissionAftershock::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UTDTalkComponent* Talk = BoundTalk.Get()) { Talk->OnOutcome.RemoveAll(this); }
	if (UTDCallOutComponent* Out = BoundCall.Get()) { Out->OnHeard.RemoveAll(this); }
	if (ATDCharacter* Who = BoundTo.Get()) { if (Who->Injury != nullptr) { Who->Injury->ComeTo = nullptr; } }
	Super::EndPlay(EndPlayReason);
}

void ATDMissionAftershock::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	if (UTDTalkComponent* Old = BoundTalk.Get()) { Old->OnOutcome.RemoveAll(this); }
	BoundTalk = Who->Talk.Get();
	if (Who->Talk != nullptr) { Who->Talk->OnOutcome.AddUObject(this, &ATDMissionAftershock::HandleOutcome); }
	BoundCall = Who->CallOut.Get();
	if (Who->CallOut != nullptr) { Who->CallOut->OnHeard.AddUObject(this, &ATDMissionAftershock::HandleHeard); }
	if (Who->Injury != nullptr)
	{
		TWeakObjectPtr<ATDMissionAftershock> Self(this);
		TWeakObjectPtr<ATDCharacter> Body(Who);
		Who->Injury->ComeTo = [Self, Body]() { return Self.IsValid() && Body.IsValid() && Self->ComeTo(Body.Get()); };
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.6 begins with the player at %s"), *Who->GetActorLocation().ToCompactString());
}

bool ATDMissionAftershock::IsUsingPad() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return It->IsUsingPad(); }
	return false;
}

bool ATDMissionAftershock::ComeTo(ATDCharacter* Who)
{
	const FVector Feet = bInside && GapIn != nullptr ? GapIn->GetOutsideFeet() : SafeAt;
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->TeleportTo(Feet + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.0), Who->GetActorRotation(), false, true);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
	{
		if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.8f, FLinearColor::Black, true, false); }
	}
	if (Who->Injury != nullptr) { Who->Injury->Heal(); }
	return true;
}

void ATDMissionAftershock::Sound(USoundBase* What, const FVector& At, float Loud, float Pitch)
{
	if (What != nullptr) { UGameplayStatics::PlaySoundAtLocation(this, What, At, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fade); }
}

void ATDMissionAftershock::ShowTagged(FName Tag, bool bShown)
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(Tag)) { continue; }
		It->SetActorHiddenInGame(!bShown);
		It->SetActorEnableCollision(bShown);
	}
}

// ------------------------------------------------------------------ what he does
void ATDMissionAftershock::HandleOutcome(FName Outcome, AActor* /*With*/)
{
	bAsked |= Outcome == FName(TEXT("M16_Go"));
	bEnded |= Outcome == FName(TEXT("M16_End"));
}

void ATDMissionAftershock::HandleHeard(ATDCallPoint* Point)
{
	if (Point == Knocker && bBlown) { bHeard = true; }
}

void ATDMissionAftershock::HandleCrawl(bool bThrough, bool bOutwards)
{
	if (!bThrough) { return; }
	bInside = !bOutwards;
	bOut |= bOutwards;
	UE_LOG(LogTemp, Display, TEXT("[TD mission] he is %s"), bInside ? TEXT("in the hollow") : TEXT("outside again"));
}

void ATDMissionAftershock::HandleHold(ATDMissionSpot* Spot, float Progress01)
{
	if (Spot == Collar) { WindFor = 0.12f; }
	if (Spot == Call) { CallFor = 0.12f; }
	if (Spot == PullClear && Theo != nullptr && !bClear)
	{
		PullShare = FMath::Max(PullShare, FMath::SmoothStep(0.f, 1.f, Progress01));
		Theo->SetActorLocation(TheoBase + ClearBy * PullShare);
	}
}

void ATDMissionAftershock::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == Stand)
	{
		bStood = true;
		if (Prop != nullptr) { Prop->SetActorHiddenInGame(false); Prop->SetActorEnableCollision(true); }
		Sound(Sounds.FindRef(TEXT("Metal")), Spot->GetActorLocation(), 0.5f, 1.1f);
	}
	else if (Spot == PullClear)
	{
		bClear = true;
		if (Theo != nullptr) { Theo->SetActorLocation(TheoBase + ClearBy); }
	}
	else if (Spot == Splint)
	{
		bSplinted = true;
		Sound(Sounds.FindRef(TEXT("Tape")), Spot->GetActorLocation(), 0.8f);
	}
	else if (Spot == Strap)
	{
		bStrapped = true;
		LayOnSled();
		if (APlayerController* PC = Who != nullptr ? Cast<APlayerController>(Who->GetController()) : nullptr)
		{
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.3f, FLinearColor::Black, false, false); }
		}
	}
	else if (Spot == Lift)
	{
		Pull.Free();
		Sound(Sounds.FindRef(TEXT("Wood")), Spot->GetActorLocation(), 0.35f, 1.2f);
	}
}

// ------------------------------------------------------------------ the ground
void ATDMissionAftershock::Shake(float Strength, float Rise, float Hold, float Fade_)
{
	FShake S;
	S.Strength = Strength;
	S.Rise = FMath::Max(Rise, 0.05f);
	S.Hold = Hold;
	S.Fade = FMath::Max(Fade_, 0.1f);
	Shakes.Add(S);
}

void ATDMissionAftershock::TickShake(float DeltaSeconds, ATDCharacter* Who)
{
	if (Shakes.Num() == 0) { return; }
	ShakeClock += DeltaSeconds;
	float Amp = 0.f;
	for (int32 I = Shakes.Num() - 1; I >= 0; --I)
	{
		FShake& S = Shakes[I];
		S.Age += DeltaSeconds;
		const float After = S.Age - S.Rise - S.Hold;
		const float Now = S.Age < S.Rise ? S.Age / S.Rise : After < 0.f ? 1.f : FMath::Square(FMath::Clamp(1.f - After / S.Fade, 0.f, 1.f));
		Amp = FMath::Max(Amp, S.Strength * Now);
		if (After > S.Fade) { Shakes.RemoveAt(I); }
	}
	const float T = ShakeClock * 2.f * PI;
	const FRotator View(Amp * (0.55f * FMath::Sin(1.3f * T) + 0.34f * FMath::Sin(5.1f * T + 1.2f) + 0.20f * FMath::Sin(8.7f * T + 0.4f)),
		Amp * (0.30f * FMath::Sin(1.1f * T + 0.6f) + 0.18f * FMath::Sin(6.3f * T)), Amp * (0.75f * FMath::Sin(0.9f * T) + 0.24f * FMath::Sin(4.2f * T + 2.f)));
	const FVector2D Eyes(Amp * (1.5f * FMath::Sin(1.2f * T) + 0.5f * FMath::Sin(6.7f * T)), Amp * (1.0f * FMath::Sin(1.7f * T + 1.f) + 0.6f * FMath::Sin(7.9f * T)));
	if (UTDHeadMotionComponent* Head = Who->FindComponentByClass<UTDHeadMotionComponent>())
	{
		Head->SetTremor(Shakes.Num() > 0 ? View : FRotator::ZeroRotator, Shakes.Num() > 0 ? Eyes : FVector2D::ZeroVector);
	}
}

// The balconies of the west column come off the front, the lowest last, and what they break goes with them.
void ATDMissionAftershock::Blow()
{
	if (bBlown) { return; }
	bBlown = true;
	BlownFor = 0.f;
	Shake(1.f, 0.25f, 4.2f, 4.5f);
	const UStaticMesh* Mesh = Balcony.LoadSynchronous();
	TArray<AStaticMeshActor*> Found;
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		if (Mesh != nullptr && It->GetStaticMeshComponent()->GetStaticMesh() == Mesh && Balconies.IsInsideOrOn(It->GetActorLocation()) && !It->ActorHasTag(Falls16)) { Found.Add(*It); }
	}
	Found.Sort([](const AStaticMeshActor& A, const AStaticMeshActor& B) { return A.GetActorLocation().Z < B.GetActorLocation().Z; });
	for (int32 I = 0; I < FMath::Min(Found.Num(), BalconyEnds.Num()); ++I)
	{
		Found[I]->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
		Found[I]->SetActorEnableCollision(false);
		FFalling F;
		F.Piece = Found[I];
		F.From = Found[I]->GetActorTransform();
		F.To = BalconyEnds[I];
		F.Wait = 0.5f + 0.26f * (Found.Num() - 1 - I);
		F.Seconds = FMath::Sqrt(2.0 * FMath::Max(F.From.GetLocation().Z - F.To.GetLocation().Z, 40.0) / Gravity16);
		Falling.Add(F);
	}
	Sound(Sounds.FindRef(TEXT("Cracks")), DoorAt + FVector(0.0, 0.0, 900.0), 1.f);
	if (Sounds.FindRef(TEXT("Roar")) != nullptr) { UGameplayStatics::PlaySound2D(this, Sounds.FindRef(TEXT("Roar")), 0.9f); }
	UTDFearSubsystem::ReportScare(this, DoorAt, 1.f, 6000.f);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] the front comes down: %d balconies, %d pieces in all"), Found.Num(), Falling.Num());
}

void ATDMissionAftershock::TickFalling(float DeltaSeconds)
{
	if (!bBlown) { return; }
	const float Was = BlownFor;
	BlownFor += DeltaSeconds;
	const auto At = [Was, this](float T) { return Was < T && BlownFor >= T; };
	// the cloud comes out of the ground floor first, then over the street and at whoever stands there
	if (At(0.35f)) { Dust->Puff(DoorAt + FVector(-350.0, 60.0, 260.0), FVector(3.6, 1.6, 2.4), 0.5f, 7.f, FVector(0.0, 170.0, 25.0)); }
	if (At(0.9f)) { Sound(Sounds.FindRef(TEXT("Glass")), DoorAt + FVector(-300.0, 0.0, 500.0), 0.9f); }
	if (At(1.0f)) { ShowTagged(Before16, false); }
	if (At(1.2f)) { Dust->Puff(DoorAt + FVector(-150.0, 260.0, 190.0), FVector(7.0, 4.2, 3.4), 1.f, 16.f, FVector(-30.0, 150.0, 20.0)); ShowTagged(After16, true); }
	if (At(1.7f)) { Dust->Puff(DoorAt + FVector(-420.0, 420.0, 230.0), FVector(8.0, 6.0, 3.8), 1.f, 21.f, FVector(-90.0, 120.0, 14.0)); Sound(Sounds.FindRef(TEXT("Rocks")), DoorAt, 1.f, 0.8f); }
	if (At(2.5f)) { Dust->Puff(DoorAt + FVector(120.0, 620.0, 260.0), FVector(11.0, 8.0, 4.6), 0.85f, 28.f, FVector(-40.0, 90.0, 10.0)); Sound(Sounds.FindRef(TEXT("Alarm")), DoorAt + FVector(1900.0, 900.0, 80.0), 0.55f); }
	for (FFalling& F : Falling)
	{
		AActor* Piece = F.Piece.Get();
		if (Piece == nullptr || F.bDown || BlownFor < F.Wait) { continue; }
		const double S = FMath::Clamp((BlownFor - F.Wait) / F.Seconds, 0.f, 1.f);
		Piece->SetActorHiddenInGame(false);
		if (S >= 1.0)
		{
			F.bDown = true;
			Piece->SetActorTransform(F.To);
			Piece->SetActorEnableCollision(true);
			if (F.Weight > 0.25f)
			{
				const TCHAR* Which[] = {TEXT("Thump1"), TEXT("Thump2"), TEXT("Thump3")};
				Sound(Sounds.FindRef(Which[FMath::RandRange(0, 2)]), F.To.GetLocation(), F.Weight, FMath::Lerp(1.05f, 0.62f, F.Weight));
			}
			continue;
		}
		FVector P = FMath::Lerp(F.From.GetLocation(), F.To.GetLocation(), S);
		P.Z = FMath::Lerp(F.From.GetLocation().Z, F.To.GetLocation().Z, S * S);
		Piece->SetActorLocationAndRotation(P, FQuat::Slerp(F.From.GetRotation(), F.To.GetRotation(), S));
	}
}

// ------------------------------------------------------------------ the prop and the slab
void ATDMissionAftershock::TickProp(float DeltaSeconds, ATDCharacter* Who)
{
	WindFor -= DeltaSeconds;
	if (LastStep == EStep::Wind)
	{
		const double Before = Steel.GetTurns();
		Steel.Tick(DeltaSeconds, WindFor > 0.f);
		if (Prop != nullptr && Steel.GetTurns() > Before) { Prop->AddActorLocalRotation(FRotator(0.0, 0.0, 300.0 * (Steel.GetTurns() - Before))); }
		if (const int32 C = Steel.TakeCreak())
		{
			Creaks = C;
			Sound(Sounds.FindRef(C == 1 ? TEXT("Creak1") : TEXT("Creak2")), SlabBase, C == 1 ? 0.55f : 0.85f, C == 1 ? 1.35f : 1.1f);
			Shake(C == 1 ? 0.05f : 0.10f, 0.1f, 0.3f, 0.9f);
			UE_LOG(LogTemp, Display, TEXT("[TD mission] the prop creaks for the %s time, %.1f turns"), C == 1 ? TEXT("first") : TEXT("second"), Steel.GetTurns());
		}
		if (Steel.TakeKick())
		{
			++Kicks;
			Creaks = 0;
			Sound(Sounds.FindRef(TEXT("Metal")), SlabBase, 1.f, 0.8f);
			Shake(0.4f, 0.05f, 0.15f, 1.4f);
			Dust->Puff(SlabBase, FVector(1.5, 1.5, 0.7), 0.4f, 5.f, FVector(0.0, 0.0, -30.0));
			UTDFearSubsystem::ReportScare(this, SlabBase, 0.7f, 900.f);
			UE_LOG(LogTemp, Display, TEXT("[TD mission] the prop kicks out"));
		}
		if (Collar != nullptr)
		{
			Collar->Share = static_cast<float>(Steel.GetLoad());
			Collar->SetEnabled(!Steel.Holds() && !Steel.IsKicked());
		}
	}
	else if (Collar != nullptr) { Collar->SetEnabled(false); }
	if (Slab != nullptr)
	{
		if (SlabGoes > 0.0)
		{
			SlabGoes += DeltaSeconds;
			const double Down = FMath::Min(0.5 * Gravity16 * SlabGoes * SlabGoes, SlabFalls);
			if (Down >= SlabFalls && SlabDown < SlabFalls)
			{
				Sound(Sounds.FindRef(TEXT("Rocks")), SlabBase, 1.f, 0.7f);
				Shake(0.75f, 0.05f, 0.4f, 2.2f);
				Dust->Puff(SlabBase - FVector(0.0, 0.0, 60.0), FVector(3.2, 2.4, 1.4), 0.95f, 14.f, (Way.Num() > 0 ? (Way.Last() - Way[0]).GetSafeNormal() : FVector::ForwardVector) * 120.0);
				if (Prop != nullptr) { Prop->SetActorHiddenInGame(true); Prop->SetActorEnableCollision(false); }
				UTDFearSubsystem::ReportScare(this, SlabBase, 0.9f, 1500.f);
			}
			SlabDown = Down;
		}
		const double Up = (Steel.Holds() || LastStep > EStep::Wind) && SlabGoes <= 0.0 ? SlabTakes : LastStep == EStep::Wind ? SlabTakes * FMath::SmoothStep(0.2, 1.0, Steel.GetLoad()) : 0.0;
		const FVector Want = SlabBase + FVector(0.0, 0.0, Up - SlabDown);
		Slab->SetActorLocation(SlabGoes > 0.0 ? Want : FMath::VInterpTo(Slab->GetActorLocation(), Want, DeltaSeconds, 6.f));
	}
	if (KnocksLeft > 0 && (KnockIn -= DeltaSeconds) <= 0.f)
	{
		KnockIn = 0.62f;
		--KnocksLeft;
		Sound(Sounds.FindRef(TEXT("Knock")), (Sled != nullptr ? Sled->GetActorLocation() : TheoBase) - FVector(0.0, 0.0, 190.0), 1.f, 0.9f);
	}
}

// ------------------------------------------------------------------ the stretcher
double ATDMissionAftershock::WayLength() const
{
	double L = 0.0;
	for (int32 I = 1; I < Way.Num(); ++I) { L += FVector::Dist(Way[I - 1], Way[I]); }
	return L;
}

FVector ATDMissionAftershock::OnWay(double AtCm, FVector* OutAlong) const
{
	if (Way.Num() < 2) { return Way.Num() == 1 ? Way[0] : FVector::ZeroVector; }
	double Left = FMath::Max(AtCm, 0.0);
	for (int32 I = 1; I < Way.Num(); ++I)
	{
		const double Long = FVector::Dist(Way[I - 1], Way[I]);
		if (Left <= Long || I == Way.Num() - 1)
		{
			if (OutAlong != nullptr) { *OutAlong = (Way[I] - Way[I - 1]).GetSafeNormal(); }
			return FMath::Lerp(Way[I - 1], Way[I], FMath::Clamp(Left / FMath::Max(Long, 1.0), 0.0, 1.0));
		}
		Left -= Long;
	}
	return Way.Last();
}

void ATDMissionAftershock::PlaceSled(double AtCm)
{
	if (Sled == nullptr || Way.Num() < 2) { return; }
	// its two ends lie on the way, so it turns in the bends as something two metres long does
	const FVector Foot = OnWay(FMath::Max(AtCm - 75.0, 0.0)), Head = OnWay(AtCm + 75.0);
	FVector Along = Head - Foot;
	if (Along.SizeSquared() < 400.0) { OnWay(AtCm, &Along); }
	const double Over = SledComes >= 0.0 ? 0.0 : 11.0 * FMath::Exp(-FMath::Square((AtCm - CatchesAt - 14.0) / 24.0)) * (Pull.IsCaught() ? 0.0 : LastStep >= EStep::Pull ? 1.0 : 0.0);
	Sled->SetActorLocationAndRotation(OnWay(AtCm) + FVector(0.0, 0.0, Over), Along.Rotation());
}

void ATDMissionAftershock::LayOnSled()
{
	if (Theo == nullptr || Sled == nullptr) { return; }
	Theo->SetActorEnableCollision(false);
	Theo->AttachToActor(Sled, FAttachmentTransformRules::KeepWorldTransform);
	Theo->SetActorRelativeTransform(OnSled);
}

void ATDMissionAftershock::CarryOut()
{
	if (bCarried || Sled == nullptr) { return; }
	bCarried = true;
	Sled->SetActorTransform(SledOutside);
	Sled->SetActorEnableCollision(true);
	if (Theo != nullptr) { Theo->SetActorEnableCollision(true); }      // he wants a word: one has to be able to look at him
}

void ATDMissionAftershock::TickSled(float DeltaSeconds, ATDCharacter* Who)
{
	CallFor -= DeltaSeconds;
	const double Long = WayLength();
	if (LastStep == EStep::Strap && Sled != nullptr && Sled->IsHidden() && !Logic.HasMoreToSay())
	{
		Sled->SetActorHiddenInGame(false);
		SledComes = Long;
		Sound(Sounds.FindRef(TEXT("Scrape")), Way.Num() > 0 ? Way.Last() : TheoBase, 0.7f);
	}
	if (SledComes >= 0.0)
	{
		SledComes -= 135.0 * DeltaSeconds;
		PlaceSled(FMath::Max(SledComes, 0.0));
		if (SledComes < 0.0) { Sound(Sounds.FindRef(TEXT("Thump3")), TheoBase, 0.4f, 1.2f); }
	}
	if (Strap != nullptr) { Strap->SetEnabled(LastStep == EStep::Strap && !bStrapped && Sled != nullptr && !Sled->IsHidden() && SledComes < 0.0); }
	if (LastStep == EStep::Pull && Sled != nullptr)
	{
		if (Pull.GetShare() <= 0.0 && Pull.GetAt() <= 0.0 && !Pull.IsThere()) { if (PullBegun != 1) { PullBegun = 1; Pull.Begin(Long, CatchesAt); } }
		const bool bWas = Pull.IsCaught();
		Pull.Tick(DeltaSeconds, CallFor > 0.f, FVector::Dist2D(Who->GetActorLocation(), Sled->GetActorLocation()));
		if (Pull.TakePull()) { Sound(Sounds.FindRef(TEXT("Scrape")), Sled->GetActorLocation(), 0.75f, FMath::FRandRange(0.92f, 1.08f)); }
		if (!bWas && Pull.IsCaught()) { Sound(Sounds.FindRef(TEXT("Wood")), Sled->GetActorLocation(), 0.8f); Shake(0.08f, 0.05f, 0.1f, 0.5f); }
		PlaceSled(Pull.GetAt());
	}
	if (Call != nullptr)
	{
		Call->Share = static_cast<float>(Pull.GetShare());
		Call->SetEnabled(LastStep == EStep::Pull && !Pull.IsCaught() && !Pull.IsThere());
	}
	if (Lift != nullptr) { Lift->SetEnabled(LastStep == EStep::Pull && Pull.IsCaught()); }
	if (LastStep == EStep::Out && GapIn != nullptr && GapIn->IsBusy())
	{
		CrawlFor += DeltaSeconds;
		if (CrawlFor > GapIn->Seconds * 0.5f) { CarryOut(); }
	}
	if (LastStep > EStep::Out) { CarryOut(); }
}

// ------------------------------------------------------------------ the mission
void ATDMissionAftershock::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr) { return; }
	BindTo(Who);
	const FVector At = Who->GetActorLocation();
	if (!bInside && Hollow.IsValid && Hollow.IsInsideOrOn(At)) { bInside = !bOut; }

	A16::Input In;
	In.ToFront = FVector::Dist2D(At, DoorAt) / 100.0;
	In.bHeard = bHeard;
	In.bInside = bInside;
	In.ToTheo = Theo != nullptr ? FVector::Dist(At, Theo->GetActorLocation()) / 100.0 : 100.0;
	In.bAsked = bAsked;
	In.bStood = bStood;
	In.Creaks = Creaks;
	In.Kicks = Kicks;
	In.bHolds = Steel.Holds();
	In.bClear = bClear;
	In.bSplinted = bSplinted;
	In.bStrapped = bStrapped;
	In.Share = Pull.GetShare();
	In.bCaught = Pull.IsCaught();
	In.bThere = Pull.IsThere();
	In.bOut = bOut;
	In.bEnded = bEnded;
	In.bSpoken = (Who->Radio != nullptr && Who->Radio->IsTalking()) || KnocksLeft > 0;
	const FString Up = Who->Interaction != nullptr ? Who->Interaction->GetToast().ToString() : FString();
	In.bBusy = (Who->Talk != nullptr && Who->Talk->IsTalking()) || (Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract()) || (!Up.IsEmpty() && Up != LastPrompt)
		|| (Who->CallOut != nullptr && Who->CallOut->IsCallingOrListening()) || SledComes >= 0.0;
	const std::vector<A16::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.6 step: %s; %.1f m from the door, %s, signal %.2f"), UTF8_TO_TCHAR(A16::StepName(LastStep)), In.ToFront, bInside ? TEXT("inside") : TEXT("outside"), Who->Radio != nullptr ? Who->Radio->GetSignal() : -1.f);
	}
	for (const A16::Cue& Cue : Cues) { Act(Cue, Who); }

	if (Who->CallOut != nullptr) { Who->CallOut->SetCallEnabled(LastStep >= EStep::Listen && LastStep <= EStep::Reach); }
	if (Knocker != nullptr) { Knocker->bEnabled = LastStep == EStep::Listen || LastStep == EStep::Gap; }
	if (GapOut != nullptr) { GapOut->bOpen = LastStep == EStep::Listen || LastStep == EStep::Gap; }
	if (GapIn != nullptr) { GapIn->bOpen = LastStep == EStep::Out && !bOut; }
	if (Theo != nullptr) { Theo->TalkFirst = LastStep == EStep::Word && !bAsked ? FName(TEXT("M16_Theo_01")) : LastStep == EStep::Last && !bEnded && !Logic.HasMoreToSay() ? FName(TEXT("M16_Theo_11")) : NAME_None; }
	if (Stand != nullptr) { Stand->SetEnabled(LastStep == EStep::Prop && !bStood); }
	if (PullClear != nullptr) { PullClear->SetEnabled(LastStep == EStep::Clear && !bClear); }
	if (Splint != nullptr) { Splint->SetEnabled(LastStep == EStep::Splint && !bSplinted); }
	TickShake(DeltaSeconds, Who);
	TickFalling(DeltaSeconds);
	TickProp(DeltaSeconds, Who);
	TickSled(DeltaSeconds, Who);

	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits)
			{
				UE_LOG(LogTemp, Display, TEXT("[TD m16] auto: does not go on to the next mission"));
				if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 2.f, FLinearColor::Black, true, false); }
			}
			else if (!Game->MissionDone(TEXT("M16"), 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionAftershock::Act(const A16::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A16::CueKind::Radio:
	case A16::CueKind::Say:
		if (Who->Radio != nullptr)
		{
			// in the hollow a voice comes through the gap when the radio does not come through the wall
			const bool bAloud = Cue.Kind == A16::CueKind::Say || (bInside && Who->Radio->GetSignal() < 0.35f);
			const bool bOk = bAloud ? Who->Radio->SayAloud(FName(*Text)) : Who->Radio->Say(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), bAloud ? TEXT("aloud") : TEXT("radio"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A16::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A16::CueKind::Clicks:
		if (Who->Radio != nullptr) { Who->Radio->WorkKey(FMath::RoundToInt32(Cue.Number)); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] somebody works the key, %d times"), FMath::RoundToInt32(Cue.Number));
		break;
	case A16::CueKind::Knocks:
		KnocksLeft = FMath::RoundToInt32(Cue.Number);
		KnockIn = 0.f;
		if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(LOCTEXT("Under", "Three knocks. From under the floor"), 4.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] knocks from under the floor: %d"), KnocksLeft);
		break;
	case A16::CueKind::Tremble:
		Shake(static_cast<float>(Cue.Number), 0.8f, 1.4f, 2.2f);
		if (Sounds.FindRef(TEXT("Rattle")) != nullptr) { UGameplayStatics::PlaySound2D(this, Sounds.FindRef(TEXT("Rattle")), FMath::Clamp(0.4f + 0.6f * static_cast<float>(Cue.Number), 0.f, 1.f)); }
		if (bInside)
		{
			Sound(Sounds.FindRef(TEXT("Trickle")), Who->GetActorLocation() + FVector(0.0, 0.0, 60.0), 0.9f);
			Dust->Puff(Who->GetPawnViewLocation() + Who->GetControlRotation().Vector() * 160.0 + FVector(0.0, 0.0, 30.0), FVector(1.6, 1.6, 0.9), 0.35f, 7.f, FVector(0.0, 0.0, -30.0));
		}
		UTDFearSubsystem::ReportScare(this, Who->GetActorLocation(), 0.3f + 0.5f * static_cast<float>(Cue.Number), 4000.f);
		break;
	case A16::CueKind::Blow:
		Blow();
		break;
	case A16::CueKind::Slab:
		SlabGoes = 0.001;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] the slab comes down behind them"));
		break;
	case A16::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 1.6 done"));
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 1.8f, FLinearColor::Black, true, true); }
		}
		HomeIn = 2.8f;
		break;
	}
}

// ------------------------------------------------------------------ TD_M16
void ATDMissionAftershock::Command(const TArray<FString>& Args)
{
	const FString What = Args.Num() > 0 ? Args[0].ToLower() : FString();
	ATDCharacter* Who = BoundTo.Get();
	if (What == TEXT("auto"))
	{
		bAuto = true;
		bQuits = Args.Contains(TEXT("quit"));
		bOver = Args.Contains(TEXT("over"));
		const int32 First = Args.Find(TEXT("from"));
		AutoStage = First != INDEX_NONE && Args.IsValidIndex(First + 1) ? FCString::Atoi(*Args[First + 1]) : 0;
		AutoWait = 3.f;
		AutoClock = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m16] auto: on"));
		return;
	}
	if (What == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep Step = A16::StepFromName(TCHAR_TO_UTF8(*Args[1].ToLower()));
		if (Step > EStep::Shake && !bBlown) { Blow(); }
		bHeard = Step > EStep::Listen;
		const bool bIn = Step > EStep::Gap && Step < EStep::Last;
		if (bIn && GapIn != nullptr) { AutoAt(Who, GapIn->GetOutsideFeet(), Theo != nullptr ? Theo->GetActorLocation() : GapIn->GetOutsideFeet()); }
		bInside = bIn;
		bAsked = Step > EStep::Word;
		bStood = Step > EStep::Prop;
		if (bStood && Prop != nullptr) { Prop->SetActorHiddenInGame(false); }
		bClear = Step > EStep::Clear;
		if (bClear && Theo != nullptr) { Theo->SetActorLocation(TheoBase + ClearBy); }
		bSplinted = Step > EStep::Splint;
		if (bSplinted && Splint != nullptr) { ShowTagged(Splint->RevealTag, true); }
		bStrapped = Step > EStep::Strap;
		if (bStrapped && Sled != nullptr) { Sled->SetActorHiddenInGame(false); PlaceSled(0.0); LayOnSled(); }
		bOut = Step > EStep::Out;
		const std::vector<A16::Cue> Cues = Logic.GoTo(Step);
		LastStep = Logic.GetStep();
		for (const A16::Cue& Cue : Cues) { if (Cue.Kind != A16::CueKind::Done) { Act(Cue, Who); } }
	}
	UE_LOG(LogTemp, Display, TEXT("[TD m16] step: %s; inside %d, prop %.1f turns, load %.2f, stretcher %.0f of %.0f cm"), UTF8_TO_TCHAR(A16::StepName(Logic.GetStep())), bInside ? 1 : 0, Steel.GetTurns(), Steel.GetLoad(), Pull.GetAt(), WayLength());
}

void ATDMissionAftershock::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m16] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionAftershock::AutoLook(ATDCharacter* Who, const FVector& At) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((At - Who->GetPawnViewLocation()).Rotation()); }
}

void ATDMissionAftershock::AutoAt(ATDCharacter* Who, const FVector& Feet, const FVector& LookAt) const
{
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->SetActorLocation(Feet + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 6.0), false, nullptr, ETeleportType::TeleportPhysics);
	if (Hollow.IsInsideOrOn(Feet)) { Who->Crouch(); }
	AutoLook(Who, LookAt);
}

// The whole mission by itself, through the functions the keys use. Outside he is put where he has to be; in the hollow he walks.
void ATDMissionAftershock::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f || Who->Interaction == nullptr) { return; }
	if (Who->Talk != nullptr && Who->Talk->IsTalking())
	{
		Who->Talk->Pick(0);
		AutoWait = 0.8f;
		return;
	}
	const auto Use = [this, Who](AActor* Target, const TCHAR* What)
	{
		const bool bSeen = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m16] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
	};
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.25f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m16] auto: NOT there after %.0f s, step %s"), Longest, UTF8_TO_TCHAR(A16::StepName(LastStep))); }
		return true;
	};
	// one step, and what is in the way when he gets nowhere
	const auto Walk = [this, Who](const FVector& To)
	{
		const FVector Here = Who->GetActorLocation();
		const FVector Dir = (To - Here).GetSafeNormal2D();
		Who->AddMovementInput(Dir, 1.f);
		if (FVector::Dist2D(Here, WalkedFrom) > 12.0) { WalkedFrom = Here; WalkedAt = AutoClock; }
		if (AutoClock < WalkedAt) { WalkedAt = AutoClock; }
		if (AutoClock - WalkedAt > 2.f)
		{
			WalkedAt = AutoClock;
			FHitResult Hit;
			const FCollisionQueryParams Params(SCENE_QUERY_STAT(TDAutoFeet), false, Who);
			GetWorld()->SweepSingleByChannel(Hit, Here + FVector(0.0, 0.0, 4.0), Here + Dir * 40.0 + FVector(0.0, 0.0, 4.0), FQuat::Identity, ECC_Pawn, Who->GetCapsuleComponent()->GetCollisionShape(), Params);
			UE_LOG(LogTemp, Display, TEXT("[TD m16] feet: held at %s (%s) by %s at %s"), *Here.ToCompactString(), Who->bIsCrouched ? TEXT("crouched") : TEXT("upright"), Hit.GetActor() != nullptr ? *Hit.GetActor()->GetName() : TEXT("nothing"), *Hit.ImpactPoint.ToCompactString());
		}
	};
	const auto WalkTo = [this, Who, Walk](const FVector& To, double Near)
	{
		const FVector Here = Who->GetActorLocation();
		if (FVector::Dist2D(Here, To) < Near) { return true; }
		if (AutoClock > 14.f)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD m16] feet: STUCK at %s, %.0f cm from %s"), *Here.ToCompactString(), FVector::Dist2D(Here, To), *To.ToCompactString());
			AutoShot(TEXT("stuck"));
			AutoAt(Who, To, To + (To - Here).GetSafeNormal2D() * 200.0);
			return true;
		}
		if (bInside && !Who->bIsCrouched) { Who->Crouch(); }
		Walk(To);
		return false;
	};
	const auto Once = [this](const TCHAR* What) { if (ShotStage != AutoStage) { ShotStage = AutoStage; AutoShot(What); } };      // while it waits for something
	const FVector TheoAt = Theo != nullptr ? Theo->GetActorLocation() : FVector::ZeroVector;
	switch (AutoStage)
	{
	case 0: AutoShot(TEXT("the start")); AutoNext(8.f); break;
	case 1: AutoAt(Who, DoorAt + FVector(-300.0, 690.0, 10.0), DoorAt + FVector(-250.0, 0.0, 420.0)); AutoNext(0.8f); break;
	case 2: AutoShot(TEXT("the front before")); AutoNext(0.1f); break;
	case 3:      // the fall itself, a picture every third of a second
		AutoLook(Who, DoorAt + FVector(-250.0, 0.0, 380.0));
		if (bBlown && BlownFor < 4.f)
		{
			if (FMath::FloorToInt32(BlownFor / 0.35f) != FMath::FloorToInt32((BlownFor - DeltaSeconds) / 0.35f)) { AutoShot(TEXT("it comes down")); }
			break;
		}
		if (!bBlown && AutoClock < 60.f) { break; }
		AutoNext(6.f);
		break;
	case 4: AutoShot(TEXT("the dust")); AutoNext(0.1f); break;
	case 5: if (Until(LastStep >= EStep::Listen, 90.f)) { AutoShot(TEXT("the front after")); AutoNext(1.f); } break;
	case 6: AutoAt(Who, DoorAt + FVector(-300.0, 520.0, 10.0), GapOut != nullptr ? GapOut->GetActorLocation() : DoorAt); AutoNext(1.2f); break;
	case 7: AutoShot(TEXT("the heap")); if (Who->CallOut != nullptr) { Who->CallOut->CallOut(true); } AutoNext(1.f); break;
	case 8: if (Until(bHeard, 14.f)) { AutoNext(3.f); } break;
	case 9:
		if (GapOut != nullptr) { AutoAt(Who, GapOut->GetOutsideFeet(), GapOut->GetActorLocation()); }
		AutoNext(6.f);
		break;
	case 10: AutoShot(TEXT("the gap")); Use(GapOut, TEXT("crawl in")); AutoNext(0.9f); break;
	case 11: AutoShot(TEXT("into the dark")); AutoNext(0.1f); break;
	case 12: if (Until(bInside, 12.f)) { if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); } AutoNext(1.6f); } break;
	case 13: AutoLook(Who, OnWay(WayLength() * 0.3) + FVector(0.0, 0.0, 60.0)); AutoNext(0.6f); break;
	case 14: AutoShot(TEXT("the hollow")); AutoNext(0.1f); break;
	case 15: AutoLook(Who, OnWay(WayLength() * 0.4) + FVector(0.0, 0.0, 70.0)); if (WalkTo(OnWay(CatchesAt), 45.0)) { AutoNext(0.4f); } break;
	case 16: AutoShot(TEXT("at the frame")); AutoNext(0.1f); break;
	case 17: AutoLook(Who, TheoAt + FVector(0.0, 0.0, 20.0)); if (WalkTo(OnWay(90.0), 45.0)) { AutoNext(0.6f); } break;
	case 18: AutoLook(Who, TheoAt + FVector(0.0, 0.0, 15.0)); AutoShot(TEXT("Theo")); AutoNext(5.f); break;
	case 19: if (Until(LastStep >= EStep::Word, 12.f)) { AutoLook(Who, TheoAt); Use(Theo, TEXT("talk to Theo")); AutoNext(1.5f); } break;
	case 20: if (Until(bAsked, 40.f)) { if (Stand != nullptr) { AutoLook(Who, Stand->GetActorLocation()); } AutoNext(1.2f); } break;
	case 21: AutoShot(TEXT("the prop on the floor")); Use(Stand, TEXT("stand the prop")); AutoNext(1.f); break;
	case 22: if (Until(LastStep >= EStep::Wind, 8.f) && (Collar == nullptr || WalkTo(Collar->GetActorLocation(), 150.0))) { if (Collar != nullptr) { AutoLook(Who, Collar->GetActorLocation()); } AutoNext(1.f); } break;
	case 23: AutoShot(TEXT("the collar")); Use(Collar, TEXT("wind")); AutoNext(0.1f); break;
	case 24:     // stops at the second creak; "over": winds on once until it kicks out, and begins again
		if (bOver)
		{
			if (Kicks == 0 && AutoClock < 25.f) { break; }
			bOver = false;
			Who->Interaction->StopHold(true);
			AutoShot(TEXT("it has kicked out"));
			AutoStage = 20;
			AutoNext(6.f);
			break;
		}
		if (Creaks < 2 && AutoClock < 25.f) { break; }
		Who->Interaction->StopHold(true);
		AutoNext(2.2f);
		break;
	case 25: Once(TEXT("it holds")); if (Until(LastStep >= EStep::Clear, 8.f)) { if (PullClear != nullptr) { AutoLook(Who, PullClear->GetActorLocation()); } AutoNext(4.f); } break;
	case 26: Use(PullClear, TEXT("pull him clear")); AutoNext(5.f); break;
	case 27: if (Splint == nullptr || WalkTo(Splint->GetActorLocation(), 130.0)) { if (Splint != nullptr) { AutoLook(Who, Splint->GetActorLocation()); } AutoNext(4.5f); } break;
	case 28: AutoShot(TEXT("his leg")); Use(Splint, TEXT("splint")); AutoNext(5.5f); break;
	case 29: Once(TEXT("the splint")); if (Until(LastStep == EStep::Strap && Sled != nullptr && !Sled->IsHidden() && SledComes < 0.0, 30.f)) { if (Strap != nullptr) { AutoLook(Who, Strap->GetActorLocation()); } AutoNext(1.2f); } break;
	case 30: AutoShot(TEXT("the stretcher has come in")); Use(Strap, TEXT("strap him on")); AutoNext(4.6f); break;
	case 31: if (Until(LastStep >= EStep::Pull, 8.f)) { AutoAt(Who, OnWay(0.0) - (OnWay(120.0) - OnWay(0.0)).GetSafeNormal() * 60.0, Sled != nullptr ? Sled->GetActorLocation() : TheoAt); Who->Crouch(); AutoNext(1.4f); } break;
	case 32: AutoShot(TEXT("on the stretcher")); if (Call != nullptr) { AutoLook(Who, Call->GetActorLocation()); } AutoNext(0.5f); break;
	case 33: Use(Call, TEXT("pull")); AutoNext(0.1f); break;
	case 34:
		if (Sled != nullptr)
		{
			AutoLook(Who, Sled->GetActorLocation() + FVector(0.0, 0.0, 25.0));
			if (FVector::Dist2D(Who->GetActorLocation(), Sled->GetActorLocation()) > 150.0) { Walk(Sled->GetActorLocation()); }
		}
		if (!Pull.IsCaught() && AutoClock < 40.f) { break; }
		AutoShot(TEXT("caught on the frame"));
		AutoNext(9.f);
		break;
	case 35: if (Lift != nullptr) { AutoLook(Who, Lift->GetActorLocation()); } AutoNext(1.f); break;
	case 36: Use(Lift, TEXT("lift it over")); AutoNext(4.f); break;
	case 37: Use(Call, TEXT("pull on")); AutoNext(0.1f); break;
	case 38:
		if (Sled != nullptr)
		{
			AutoLook(Who, Sled->GetActorLocation() + FVector(0.0, 0.0, 25.0));
			if (FVector::Dist2D(Who->GetActorLocation(), Sled->GetActorLocation()) > 150.0) { Walk(Sled->GetActorLocation()); }
		}
		if (AutoClock > 3.f && AutoClock - DeltaSeconds <= 3.f) { AutoShot(TEXT("the ground again")); }
		if (!Pull.IsThere() && AutoClock < 40.f) { break; }
		AutoShot(TEXT("at the gap"));
		AutoNext(3.f);
		break;
	case 39: AutoLook(Who, SlabBase); AutoNext(0.7f); break;
	case 40: AutoShot(TEXT("behind them")); if (GapIn != nullptr) { AutoLook(Who, GapIn->GetActorLocation()); } AutoNext(1.f); break;
	case 41: Use(GapIn, TEXT("crawl out")); AutoNext(1.f); break;
	case 42: if (Until(bOut, 12.f)) { AutoLook(Who, TheoAt + FVector(0.0, 0.0, 20.0)); AutoNext(5.f); } break;
	case 43: AutoShot(TEXT("outside")); AutoAt(Who, TheoAt + FVector(-60.0, 130.0, -40.0), TheoAt + FVector(0.0, 0.0, 10.0)); AutoNext(1.5f); break;
	case 44: Once(TEXT("Theo outside")); if (Until(LastStep == EStep::Last && !Logic.HasMoreToSay(), 15.f)) { AutoNext(0.8f); } break;
	case 45: Use(Theo, TEXT("a word")); AutoNext(2.f); break;
	case 46: if (Until(LastStep == EStep::Done, 40.f)) { AutoNext(4.5f); } break;
	default:
		UE_LOG(LogTemp, Display, TEXT("[TD m16] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A16::StepName(LastStep)), AutoShots);
		bAuto = false;
		if (APlayerController* PC = bQuits ? Cast<APlayerController>(Who->GetController()) : nullptr) { PC->ConsoleCommand(TEXT("quit")); }
		break;
	}
}

#undef LOCTEXT_NAMESPACE
