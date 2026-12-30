// THE DROP - a gap one climbs through. See TDSqueeze.h.
#include "World/TDSqueeze.h"

#include "Camera/PlayerCameraManager.h"
#include "CollisionQueryParams.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Glass/TDBreakableGlass.h"
#include "Interaction/TDInteractionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Rope/TDRopeComponent.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "TimerManager.h"

#define LOCTEXT_NAMESPACE "TDSqueeze"

ATDSqueeze::ATDSqueeze()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetupAttachment(Root);
	Box->SetHiddenInGame(true);
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Box->SetCollisionObjectType(ECC_WorldDynamic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Box->SetCanEverAffectNavigation(false);
	GapName = LOCTEXT("Gap", "Gap");
}

void ATDSqueeze::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(BoxHalf);
}

void ATDSqueeze::BeginPlay()
{
	Super::BeginPlay();
	Box->SetBoxExtent(BoxHalf);
	OutsideWorld = GetActorTransform().TransformPosition(OutsideFeet);
	Rustle = LoadObject<USoundBase>(nullptr, TEXT("/Game/TheDrop/Audio/Bus/S_TD_Squeeze.S_TD_Squeeze"), nullptr, LOAD_NoWarn);
	if (IsPaneWhole())
	{
		// what one looks at is the glass, not the gap behind it: the box reaches round the pane
		FBox Round(-BoxHalf, BoxHalf);
		for (const FVector& Corner : { FVector::ZeroVector, FVector(Pane->WidthCm, 0.0, 0.0), FVector(0.0, 0.0, Pane->HeightCm), FVector(Pane->WidthCm, 0.0, Pane->HeightCm) })
		{
			Round += FBox::BuildAABB(GetActorTransform().InverseTransformPosition(Pane->GetActorTransform().TransformPosition(Corner)), FVector(6.0));
		}
		Box->SetBoxExtent(Round.GetExtent());
		Box->SetRelativeLocation(Round.GetCenter());
	}
}

bool ATDSqueeze::IsPaneWhole() const
{
	return Pane != nullptr && !Pane->IsBroken();
}

bool ATDSqueeze::IsOutside(const ATDCharacter* Who) const
{
	const FVector At = GetActorTransform().InverseTransformPosition(Who->GetActorLocation());
	return FVector::DistSquared(At, OutsideNow()) <= FVector::DistSquared(At, InsideFeet);
}

FText ATDSqueeze::GetInteractVerb() const
{
	if (bOpen && IsPaneWhole())
	{
		return LOCTEXT("Break", "Knock out");
	}
	const ATDCharacter* Who = Cast<ATDCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (Who == nullptr || !CanUse())
	{
		return FText::GetEmpty();
	}
	if (Other != nullptr) { return Other->IsBusy() ? FText::GetEmpty() : LOCTEXT("Crawl", "Crawl through"); }
	return IsOutside(Who) ? LOCTEXT("In", "Climb in") : LOCTEXT("Out", "Climb out");
}

FText ATDSqueeze::GetInteractName() const
{
	return bOpen && !IsBusy() ? GapName : FText::GetEmpty();
}

void ATDSqueeze::Interact(ATDCharacter* Who)
{
	if (Who == nullptr || !bOpen || IsBusy())
	{
		return;
	}
	if (IsPaneWhole())
	{
		const FVector Middle = Pane->GetActorTransform().TransformPosition(FVector(Pane->WidthCm * 0.5, 0.0, Pane->HeightCm * 0.45));
		const FVector In = GetActorTransform().TransformVectorNoScale(InsideFeet - OutsideNow()).GetSafeNormal2D();
		Pane->Break(Middle, (IsOutside(Who) ? In : -In) * 260.0);
		UE_LOG(LogTemp, Display, TEXT("[TD squeeze] the pane of %s is out"), *GapName.ToString());
		OnBroken.Broadcast();
		return;
	}
	if (Who->Rope != nullptr && Who->Rope->IsClippedIn())
	{
		if (Who->Interaction != nullptr)
		{
			Who->Interaction->ShowToast(LOCTEXT("Rope", "Not with the rope on."), 2.4f);
		}
		return;
	}
	bIn = Other != nullptr || IsOutside(Who);
	From = GetActorTransform().InverseTransformPosition(Who->GetPawnViewLocation());
	Time = 0.f;
	bRustled = false;
	Mover = Who;
	if (UCharacterMovementComponent* Move = Who->GetCharacterMovement())
	{
		Move->StopMovementImmediately();
		Move->DisableMovement();           // no input and no gravity until his feet are down on the other side
	}
	UE_LOG(LogTemp, Display, TEXT("[TD squeeze] %s through %s"), bIn ? TEXT("in") : TEXT("out"), *GapName.ToString());
}

// The way of the eyes, 0 to 1: from where they were over the points of the gap to where they are when he stands again.
FVector ATDSqueeze::EyeAt(float Alpha) const
{
	const ATDCharacter* Who = Mover.Get();
	const double Half = Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector EyeOff = Who->GetPawnViewLocation() - Who->GetActorLocation();
	const FTransform Here = GetActorTransform();
	TArray<FVector, TInlineAllocator<8>> Way;
	Way.Add(From);
	for (int32 i = 0; i < Eyes.Num(); ++i)
	{
		Way.Add(Eyes[bIn ? i : Eyes.Num() - 1 - i]);
	}
	Way.Add(Here.InverseTransformPosition(Here.TransformPosition(bIn ? InsideFeet : OutsideNow()) + FVector(0.0, 0.0, Half + 2.0) + EyeOff));
	double Total = 0.0;
	for (int32 i = 1; i < Way.Num(); ++i)
	{
		Total += FVector::Dist(Way[i - 1], Way[i]);
	}
	double Left = Total * Alpha;
	for (int32 i = 1; i < Way.Num(); ++i)
	{
		const double Long = FVector::Dist(Way[i - 1], Way[i]);
		if (Left <= Long || i == Way.Num() - 1)
		{
			// a soft bend at the points: the neighbours pull a little
			const double U = FMath::Clamp(Left / FMath::Max(Long, 1.0), 0.0, 1.0);
			const FVector& A = Way[FMath::Max(i - 2, 0)];
			const FVector& D = Way[FMath::Min(i + 1, Way.Num() - 1)];
			return FMath::CubicInterp(Way[i - 1], (Way[i] - A) * 0.5, Way[i], (D - Way[i - 1]) * 0.5, U);
		}
		Left -= Long;
	}
	return Way.Last();
}

void ATDSqueeze::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Mover.IsValid())
	{
		return;
	}
	ATDCharacter* Who = Mover.Get();
	Time += DeltaSeconds;
	if (Other != nullptr)
	{
		TickCrawl(Who);
		return;
	}
	const float Alpha = FMath::Clamp(Time / FMath::Max(Seconds, 0.1f), 0.f, 1.f);
	const FVector EyeOff = Who->GetPawnViewLocation() - Who->GetActorLocation();
	// slow at the sill, where a leg has to come over
	const float Along = FMath::InterpEaseInOut(0.f, 1.f, Alpha, 1.7f);
	Who->SetActorLocation(GetActorTransform().TransformPosition(EyeAt(Along)) - EyeOff, false, nullptr, ETeleportType::None);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
	{
		if (Alpha < 0.6f)
		{
			// the head turns to where he is going; the mouse still moves it
			FVector Dir = GetActorTransform().TransformVectorNoScale(bIn ? InsideFeet - OutsideNow() : OutsideNow() - InsideFeet);
			FRotator Want = Dir.Rotation();
			Want.Pitch = FMath::Clamp(Want.Pitch, -30.0, 20.0);
			const FRotator Now = PC->GetControlRotation();
			PC->SetControlRotation(FMath::RInterpTo(Now, FRotator(Want.Pitch, Want.Yaw, Now.Roll), DeltaSeconds, 3.5f));
		}
	}
	if (!bRustled && Alpha > 0.2f)
	{
		bRustled = true;
		if (Rustle != nullptr)
		{
			UGameplayStatics::PlaySoundAtLocation(this, Rustle, Who->GetActorLocation(), 0.8f);
		}
	}
	if (Alpha >= 1.f)
	{
		Land();
	}
}

FVector ATDSqueeze::CrawlEye(const ATDCharacter* Who, float Share) const
{
	const FTransform Here = GetActorTransform();
	const FVector EyeOff = Who->GetPawnViewLocation() - Who->GetActorLocation();
	const bool bMine = Mover.Get() == Who;
	TArray<FVector, TInlineAllocator<8>> Way;
	Way.Add(bMine ? Here.TransformPosition(From) : Here.TransformPosition(OutsideFeet) + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.0) + EyeOff);
	for (const FVector& E : Eyes) { Way.Add(Here.TransformPosition(E)); }
	if (Way.Num() < 2) { Way.Add(Here.TransformPosition(InsideFeet)); }
	const float At = FMath::Clamp(Share, 0.f, 1.f) * (Way.Num() - 1);
	const int32 i = FMath::Min(FMath::FloorToInt32(At), Way.Num() - 2);
	return FMath::Lerp(Way[i], Way[i + 1], FMath::SmoothStep(0.0, 1.0, static_cast<double>(At - i)));
}

// Half of it here, half of it at the other end, black in between. On hands and knees: the head goes from side to side a little.
void ATDSqueeze::TickCrawl(ATDCharacter* Who)
{
	const float Half = FMath::Max(Seconds, 1.f) * 0.5f;
	const bool bThere = Time >= Half;
	const ATDSqueeze* End = bThere ? Other.Get() : this;
	const float Share = bThere ? 1.f - FMath::Clamp((Time - Half) / Half, 0.f, 1.f) : FMath::Clamp(Time / Half, 0.f, 1.f);
	const FVector EyeOff = Who->GetPawnViewLocation() - Who->GetActorLocation();
	const float Crawl = FMath::Sin(Time * 5.2f) * 2.4f * FMath::Clamp(Share * 3.f, 0.f, 1.f);
	const FVector Look = End->GetActorTransform().TransformVectorNoScale(End->InsideFeet - End->OutsideFeet).GetSafeNormal() * (bThere ? -1.0 : 1.0);
	Who->SetActorLocation(End->CrawlEye(Who, Share) - EyeOff + FVector::CrossProduct(Look, FVector::UpVector) * Crawl, false, nullptr, ETeleportType::TeleportPhysics);
	if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
	{
		const FRotator Now = PC->GetControlRotation();
		FRotator Want = Look.Rotation();
		Want.Pitch = FMath::Clamp(Want.Pitch, -25.0, 15.0);
		const bool bJustThere = bThere && !bRustled;
		PC->SetControlRotation(bJustThere ? FRotator(Want.Pitch, Want.Yaw, Now.Roll) : FMath::RInterpTo(Now, FRotator(Want.Pitch, Want.Yaw, Now.Roll), GetWorld()->GetDeltaSeconds(), 2.5f));
		if (PC->PlayerCameraManager != nullptr)
		{
			if (Time - GetWorld()->GetDeltaSeconds() <= 0.f) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, Half * 0.9f, FLinearColor::Black, false, true); }
			if (bJustThere) { PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, Half * 0.9f, FLinearColor::Black, false, false); }
		}
		if (bJustThere)
		{
			bRustled = true;
			if (Rustle != nullptr) { UGameplayStatics::PlaySoundAtLocation(this, Rustle, Who->GetActorLocation(), 0.9f); }
		}
	}
	if (Time >= 2.f * Half)
	{
		ATDSqueeze* Into = Other.Get();
		Mover.Reset();
		Into->Mover = Who;
		Into->bIn = false;                 // his feet go to that end's OutsideFeet
		Into->Land();
		// he comes out of it on his knees, and gets up as soon as there is room over him
		Who->Crouch();
		FTimerHandle Up;
		TWeakObjectPtr<ATDCharacter> Body(Who);
		GetWorldTimerManager().SetTimer(Up, FTimerDelegate::CreateLambda([Body]() { if (Body.IsValid()) { Body->UnCrouch(); } }), 0.6f, false);
		OnThrough.Broadcast(true);
	}
}

void ATDSqueeze::Land()
{
	ATDCharacter* Who = Mover.Get();
	const double Half = Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FVector Feet = bIn ? GetActorTransform().TransformPosition(InsideFeet) : GetOutsideFeet();
	// the ground there may be a slab or rubble: his feet go where it is
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TDSqueezeFeet), false, Who);
	FHitResult Under;
	if (GetWorld()->SweepSingleByChannel(Under, Feet + FVector(0.0, 0.0, 70.0), Feet - FVector(0.0, 0.0, 160.0), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(20.f), Params)
		&& !Under.bStartPenetrating)
	{
		Feet = FVector(Feet.X, Feet.Y, Under.Location.Z - 20.0);
	}
	Who->SetActorLocation(Feet + FVector(0.0, 0.0, Half + 3.0), false, nullptr, ETeleportType::None);
	if (UCharacterMovementComponent* Move = Who->GetCharacterMovement())
	{
		Move->SetMovementMode(MOVE_Walking);
	}
	Mover.Reset();
	UE_LOG(LogTemp, Display, TEXT("[TD squeeze] he stands %s at %s"), bIn ? TEXT("inside") : TEXT("outside"), *Who->GetActorLocation().ToCompactString());
	OnThrough.Broadcast(bIn);
}

#undef LOCTEXT_NAMESPACE
