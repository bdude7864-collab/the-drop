// THE DROP - numbers that shine back, see the header.
#include "Mission/TDNumberDots.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Gear/TDHeadLampComponent.h"
#include "TDCharacter.h"

void UTDNumberDots::Begin(const TArray<TObjectPtr<AActor>>& InTags, int32 InOnTheWay, AActor* NotInTheWay)
{
	Dots = InTags;
	OnTheWay = InOnTheWay;
	Ignores = NotInTheWay;
	Glow.Init(-1.f, Dots.Num());
	Seen.Init(false, Dots.Num());
}

void UTDNumberDots::Look(float DeltaSeconds, const ATDCharacter* Who, int32 Next, bool bCounts)
{
	if (Who == nullptr || Dots.IsEmpty()) { return; }
	const bool bLamp = Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() != TD::Gear::LampMode::Off;
	const FVector Eye = Who->GetPawnViewLocation(), Way = Who->GetControlRotation().Vector();
	// is anything in the way? A few of them at a time
	for (int32 N = 0; N < FMath::Min(4, Dots.Num()); ++N)
	{
		LookAt = (LookAt + 1) % Dots.Num();
		const AActor* Tag = Dots[LookAt];
		if (Tag == nullptr) { continue; }
		const FVector At = Tag->GetActorLocation() + Tag->GetActorForwardVector() * 3.0;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(TDNumberDots), false, Who);
		Params.AddIgnoredActor(Tag);
		if (const AActor* Not = Ignores.Get()) { Params.AddIgnoredActor(Not); }
		FHitResult Hit;
		Seen[LookAt] = FVector::Dist(Eye, At) < 8000.0 && !GetWorld()->LineTraceSingleByChannel(Hit, Eye, At, ECC_Visibility, Params);
	}
	const int32 Want = Next > 0 ? Next : GetFound() + 1;
	double WantRatio = 0.0, WantOff = 90.0;
	for (int32 I = 0; I < Dots.Num(); ++I)
	{
		const AActor* Tag = Dots[I];
		if (Tag == nullptr) { continue; }
		const FVector To = Tag->GetActorLocation() - Eye;
		const double Metres = FMath::Max(0.2, To.Size() / 100.0);
		const double Off = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(To.GetSafeNormal(), Way), -1.0, 1.0)));
		const double Side = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(-To.GetSafeNormal(), Tag->GetActorForwardVector()), -1.0, 1.0)));
		const double Candela = bLamp ? LampCandela * (1.0 - FMath::SmoothStep(7.0, 36.0, Off)) : 0.0;
		const double Shine = Seen[I] ? FMath::Min(TD::Mission::DotShine(Metres, LampOverEyes, Candela, Side), 6000.0) : 0.0;
		const double Ratio = Shine > 0.0 ? Shine / FMath::Max(TD::Mission::RockShine(Metres, Candela), 1.0e-6) : 0.0;
		if (FMath::Abs(Shine - Glow[I]) > 0.04 * FMath::Max(Glow[I], 4.f))
		{
			Glow[I] = static_cast<float>(Shine);
			if (UStaticMeshComponent* Disc = Tag->FindComponentByClass<UStaticMeshComponent>()) { Disc->SetCustomPrimitiveDataFloat(1, Glow[I]); }
		}
		const int32 Number = I + 1;
		if (I >= OnTheWay)
		{
			if (bCounts && Ratio > 12.0 && Off < 24.0) { Lit.Add(I); }
			continue;
		}
		if (Number > Stood && Seen[I] && Off < 40.0 && FMath::Abs(To.Z) < 140.0 && FVector::Dist2D(Tag->GetActorLocation(), Who->GetActorLocation()) < 150.0)
		{
			Stood = Number;
			Found = FMath::Max(Found, Stood);
			Finder.Reset();
			UE_LOG(LogTemp, Display, TEXT("[TD dots] he stands at number %d"), Number);
		}
		if (Number == Want) { WantRatio = Ratio; WantOff = Off; }
	}
	if (Want > GetFound() && Want <= OnTheWay && Finder.Tick(DeltaSeconds, WantRatio, WantOff))
	{
		Found = Want;
		Finder.Reset();
		UE_LOG(LogTemp, Display, TEXT("[TD dots] his lamp has found number %d, %.0f times as bright as the rock"), Want, WantRatio);
	}
}
