// THE DROP - what his hands do in rope work and what is in them: the bight that he threads into a figure-eight, the karabiner on its way into the bolt, the
// cowstail that holds him there, the ascender that he puts on again further up. The steps and their times are UTDRiggingComponent's; this is how they look.
#include "Body/TDHandsComponent.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Mission/TDAnchorSpot.h"
#include "Mission/TDMasterPoint.h"
#include "Rope/TDRiggingComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeVisual.h"

namespace TDRigHands
{
	constexpr double Thick = 1.05;                 // of the rope
	constexpr double Half = 5.6;                   // from the middle of a tight figure-eight to where the rope leaves it
	constexpr double Gap = 8.5;                    // and on from there to the middle of the fist that holds it
	const FVector Lap(43.0, 1.5, -10.0);           // where he ties: camera space, as his arms are drawn

	double Between(double A, double B, double T) { return FMath::SmoothStep(A, B, T); }
	double Bump(double From, double Long, double T) { return FMath::Sin(UE_DOUBLE_PI * FMath::Clamp((T - From) / Long, 0.0, 1.0)); }

	// Tying, 0 to 1: he gets hold of the loose rope, brings it up, threads the bight through in four goes with a new grip between them, draws the loop out and
	// pulls the knot tight, twice.
	constexpr double Got = 0.08, Up = 0.16, Threaded = 0.68, Drawn = 0.77;
	struct FTying
	{
		double Size = 1.0;       // of the knot
		double Share = 1.0;      // of the way through it that the bight has come
		double Loop = 8.0;       // cm of it beyond the knot
		double Pull = 0.0;       // how hard both fists pull
	};
	FTying TyingAt(double T)
	{
		const double Go = FMath::Clamp((T - Up) / (Threaded - Up), 0.0, 1.0), Turns = 8.0 * UE_DOUBLE_PI;
		FTying Out;
		Out.Share = Go - 0.85 / Turns * FMath::Sin(Turns * Go);
		Out.Loop = 8.0 * Between(Threaded, Drawn, T);
		Out.Size = 2.3 - 0.85 * Between(Drawn, 0.85, T) - 0.45 * Between(0.88, 0.95, T);
		Out.Pull = Bump(Drawn, 0.10, T) + Bump(0.87, 0.10, T);
		return Out;
	}

	// For pictures of it: he looks at what his hands do.
	bool bWatches = false;
	FAutoConsoleCommand Watches(TEXT("TD_WatchHands"), TEXT("He looks at what his hands do in rope work (on, off)"), FConsoleCommandDelegate::CreateLambda([]() { bWatches = !bWatches; }));

	// TD_Spy Bolt_Last 60 20 10 : from a place 60 cm before that thing (its name in the editor), 20 degrees round to its left and 10 above, while he goes
	// on with what he does, and with a small light of its own. Without a name: back to his own eyes.
	void Spy(const TArray<FString>& Args, UWorld* World)
	{
		APlayerController* Player = World != nullptr ? World->GetFirstPlayerController() : nullptr;
		APawn* He = Player != nullptr ? Player->GetPawn() : nullptr;
		if (He == nullptr) { return; }
		Player->SetViewTarget(He);
#if WITH_EDITOR
		const auto Number = [&Args](int32 I, double Otherwise) { return Args.IsValidIndex(I) ? FCString::Atod(*Args[I]) : Otherwise; };
		const auto Look = [&](const FVector& Thing, double Yaw)
		{
			const FVector At = Thing - FVector(0.0, 0.0, Number(4, 0.0)), From = At + FRotator(Number(3, 0.0), Yaw + Number(2, 0.0), 0.0).Vector() * Number(1, 60.0);
			ACameraActor* Camera = World->SpawnActor<ACameraActor>(From, (At - From).Rotation());
			const UCameraComponent* His = He->FindComponentByClass<UCameraComponent>();
			if (Camera == nullptr || His == nullptr) { return; }
			Camera->GetCameraComponent()->PostProcessSettings = His->PostProcessSettings;
			Camera->GetCameraComponent()->PostProcessBlendWeight = His->PostProcessBlendWeight;
			Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
			Camera->GetCameraComponent()->SetFieldOfView(60.f);
			UPointLightComponent* Light = NewObject<UPointLightComponent>(Camera);
			Light->SetupAttachment(Camera->GetRootComponent());
			Light->SetRelativeLocation(FVector(0.0, 25.0, 25.0));
			Light->SetIntensityUnits(ELightUnits::Candelas);
			Light->SetIntensity(static_cast<float>(Number(5, 12.0)));
			Light->SetSourceRadius(2.f);
			Light->RegisterComponent();
			Camera->SetLifeSpan(1.4f);
			Player->SetViewTarget(Camera);
		};
		TArray<FString> Place;
		if (Args.Num() > 0 && Args[0].ParseIntoArray(Place, TEXT("_")) == 3 && Place[0].IsNumeric() && Place[1].IsNumeric() && Place[2].IsNumeric())
		{
			return Look(FVector(FCString::Atod(*Place[0]), FCString::Atod(*Place[1]), FCString::Atod(*Place[2])), 0.0);
		}
		for (TActorIterator<AActor> It(World); Args.Num() > 0 && It; ++It)
		{
			if (It->GetActorLabel() == Args[0]) { return Look(It->GetActorLocation(), It->GetActorRotation().Yaw); }
		}
#endif
	}
	FAutoConsoleCommandWithWorldAndArgs Spies(TEXT("TD_Spy"), TEXT("TD_Spy <name in the editor, or x_y_z> [cm] [degrees round] [degrees up] [cm lower] [candela]: looks at a thing from close by; without a name back to his eyes"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Spy));

	// Rope that hangs from one place to another and is Long.
	void Hang(const FVector& From, const FVector& To, double Long, double DiameterCm, TArray<FTransform>& Pieces)
	{
		constexpr int32 Num = 14;
		const double Span = FVector::Dist(From, To), Sag = Long > Span ? FMath::Sqrt(3.0 * Span * (Long - Span) / 8.0) : 0.0;
		TArray<FVector> Line;
		for (int32 K = 0; K <= Num; ++K)
		{
			const double S = static_cast<double>(K) / Num;
			Line.Add(FMath::Lerp(From, To, S) - FVector(0.0, 0.0, 4.0 * Sag * S * (1.0 - S)));
		}
		TDRopeVisual::AddRope(Line, DiameterCm, Pieces);
	}
}

double UTDHandsComponent::RigShare() const
{
	const double Long = Rigging != nullptr ? Rigging->GetStepDurationSeconds() : 0.0;
	return Long > 0.0 ? FMath::Clamp(Rigging->GetStepElapsedSeconds() / Long, 0.0, 1.0) : 1.0;
}

bool UTDHandsComponent::RigsOut() const
{
	return Rigging != nullptr && Rigging->IsRigging() && Rigging->GetStep() != ETDRigStep::TieKnot && !(Rigging->GetStep() == ETDRigStep::ClipKnot && RigShare() < 0.42);
}

FVector UTDHandsComponent::Within(const FArm& Arm, FVector P) const
{
	const FVector Shoulder = ShoulderOf(Arm);
	const double Reach = Arm.LenU + Arm.LenL + 3.0;
	if (P.X > 25.0)
	{
		const FVector Look = P.GetSafeNormal();
		for (int32 I = 0; I < 200 && FVector::Dist(P, Shoulder) > Reach && P.X > 25.0; ++I) { P -= Look; }
	}
	const FVector Off = P - Shoulder;
	return Off.Size() > Reach ? Shoulder + Off.GetSafeNormal() * Reach : P;
}

FVector UTDHandsComponent::TiesAt() const
{
	// Looking up he leaves his hands before his chest; looking down along himself he holds them further from his face.
	const double Pitch = Camera != nullptr ? FRotator::NormalizeAxis(Camera->GetComponentRotation().Pitch) : 0.0;
	return FRotator(-0.6 * FMath::Max(Pitch, 0.0), 0.0, 0.0).RotateVector(TDRigHands::Lap) + FVector(6.0 * FMath::Clamp(-Pitch / 70.0, 0.0, 1.0), 0.0, 0.0);
}

UTDHandsComponent::FAim UTDHandsComponent::AimSpot(bool bLeftSide) const
{
	using namespace TDHands;
	using namespace TDRigHands;
	const double Side = bLeftSide ? -1.0 : 1.0, N = Narrow(), Now = GetWorld() != nullptr ? GetWorld()->GetTimeSeconds() : 0.0;
	const FArm& Arm = bLeftSide ? Left : Right;
	const AActor* Owner = GetOwner();
	const UTDInteractionComponent* Uses = Owner != nullptr ? Owner->FindComponentByClass<UTDInteractionComponent>() : nullptr;
	const double T = Uses != nullptr ? Uses->GetHoldProgress() : 0.0;
	FAim Out;
	if (const ATDAnchorSpot* Anchor = Cast<ATDAnchorSpot>(RigSpot.Get()); Anchor != nullptr && Camera != nullptr)
	{
		const FVector At = Within(Arm, Seen(Camera->GetComponentTransform().InverseTransformPosition(Anchor->GetActorLocation())));
		const double Wide = FMath::Clamp(static_cast<double>(Anchor->WrapRadiusCm), 2.5, 14.0) * N + 3.0;
		if (Anchor->GetState() == ETDAnchorSpotState::Good)
		{
			// the sling goes round behind it, and its two ends meet in front
			const double Behind = Bump(0.05, 0.5, T), Meets = Between(0.55, 0.72, T);
			Out.Grip = At + FVector(5.0 * Behind - 9.0 * Meets, Side * FMath::Lerp(Wide + 3.0 + 1.5 * Behind, 3.4, Meets), (bLeftSide ? 1.6 : -1.2) * Behind + 0.5 * Side * FMath::Sin(Now * 5.0) * Meets);
			Out.Finger = FVector(1.0, -0.45 * Side, 0.1);
			Out.Palm = FVector(0.0, -Side, -0.25);
			Out.Hold = HoldPinch;
		}
		else
		{
			// he takes hold of it and throws his weight back, twice
			const double Pull = Bump(0.18, 0.32, T) + Bump(0.58, 0.32, T);
			Out.Grip = At + FVector(-4.0 * Pull, Side * Wide, -0.6 * Pull);
			Out.Finger = FVector(1.0, -0.2 * Side, 0.1);
			Out.Palm = FVector(0.0, -Side, -0.1);
			Out.Hold = HoldHandle;
			Out.Loose = 0.2 * (1.0 - Pull);
		}
		return Out;
	}
	if (Cast<ATDMasterPoint>(RigSpot.Get()) != nullptr)
	{
		// one end goes round the other, and then he pulls on them
		const double Turn = 3.0 * UE_DOUBLE_PI * FMath::Clamp(T / 0.8, 0.0, 1.0), Pull = Between(0.82, 0.92, T), Round = 1.0 - Pull;
		if (bLeftSide)
		{
			Out.Grip = TiesAt() + FVector(0.0, -7.5 - 4.0 * Pull + 0.8 * FMath::Sin(Turn), 0.8 * FMath::Cos(Turn));
			Out.Axis = FVector(0.12, 1.0, 0.1);
			Out.Finger = FVector(1.0, 0.1, 0.12);
			Out.Hold = HoldRope;
		}
		else
		{
			Out.Grip = TiesAt() + FVector(2.5 * FMath::Sin(Turn) * Round, 6.5 + 4.0 * Pull + 3.5 * FMath::Cos(Turn) * Round, 4.0 * FMath::Sin(Turn) * Round);
			Out.Finger = FVector(0.62, -0.75, 0.1);
			Out.Palm = FVector(-0.15, -0.35, -0.92);
			Out.Hold = HoldPinch;
		}
		return Out;
	}
	// a gap that he pushes himself through: a palm on either side of it
	Out.Grip = FVector(47.0, 19.0 * Side, -5.0 + 1.2 * FMath::Sin(Now * 1.6 + Side));
	Out.Finger = FVector(0.25, -0.15 * Side, 0.95);
	Out.Palm = FVector(0.95, -0.25 * Side, -0.15);
	Out.Hold = HoldLoose;
	Out.Loose = 0.8f;
	return Out;
}

UTDHandsComponent::FAim UTDHandsComponent::AimRigging(bool bLeftSide) const
{
	using namespace TDHands;
	using namespace TDRigHands;
	if (bRiggingSpot || Rope == nullptr || !Rope->IsClippedIn() || Rigging == nullptr || !Rigging->IsRigging() || Camera == nullptr) { return AimSpot(bLeftSide); }
	const double Side = bLeftSide ? -1.0 : 1.0, N = Narrow(), T = RigShare(), Now = GetWorld()->GetTimeSeconds();
	const FArm& Arm = bLeftSide ? Left : Right;
	const FTransform Eye = Camera->GetComponentTransform(), Hips = Rope->GetHips();
	const FVector Shoulder = ShoulderOf(Arm), Bolt = Rigging->GetBoltWorld();
	const auto View = [&](const FVector& World) { return Within(Arm, Seen(Eye.InverseTransformPosition(World))); };
	// something small between finger and thumb, at arm's length
	const auto Reaches = [&](const FVector& World)
	{
		FAim A;
		A.Grip = View(World);
		A.Finger = (A.Grip - Shoulder).GetSafeNormal() + FVector(0.0, -0.25 * Side, 0.1);
		A.Palm = FVector(0.0, -0.6 * Side, -0.8);
		A.Hold = HoldPinch;
		return A;
	};
	const auto Belt = [&](double X, double Y, double Z) { return Reaches(Hips.TransformPosition(FVector(X, Y, Z))); };
	const FAim Holds = Aim(Rope->IsOnAscenders() ? ETDHandsPose::Ascend : ETDHandsPose::Rope, bLeftSide);      // a hand with nothing else to do holds on
	FAim Out = Holds;
	// from one thing to the next: it opens on the way
	const auto Goes = [&Out](const FAim& To, double S)
	{
		if (S <= 0.0) { return; }
		const FVector Grip = FMath::Lerp(Out.Grip, To.Grip, S);
		const float Loose = FMath::Lerp(Out.Loose, To.Loose, S) + 0.6f * FMath::Sin(UE_PI * S);
		if (S > 0.4) { Out = To; }
		Out.Grip = Grip;
		Out.Loose = Loose;
		Out.bOnRope &= S >= 1.0;
		Out.bBrakes &= S >= 1.0;
	};

	const ETDRigStep Step = Rigging->GetStep();
	switch (Step)
	{
	case ETDRigStep::ClipCowstail:
	case ETDRigStep::ClipSling:
	case ETDRigStep::UnclipFromDeviation:
		if (!bLeftSide)          // from his belt to the bolt, and back to the rope
		{
			Goes(Belt(2.0, 6.0, -2.0), Between(0.0, 0.10, T));
			Goes(Reaches(Bolt + (Hips.GetLocation() - Bolt).GetSafeNormal() * 8.0), Between(0.16, 0.50, T));
			Out.Grip += FVector(0.0, 0.8, 0.5) * Bump(0.56, 0.16, T);                                   // the gate
			Goes(Holds, Between(0.80, 1.0, T));
		}
		break;
	case ETDRigStep::UnclipCowstail:
		if (!bLeftSide)
		{
			Goes(Reaches(Bolt + (Hips.GetLocation() - Bolt).GetSafeNormal() * 8.0), Between(0.0, 0.28, T));
			Out.Grip += FVector(0.0, 0.8, 0.5) * Bump(0.30, 0.16, T);
			Goes(Belt(2.0, 6.0, -2.0), Between(0.48, 0.80, T));
			Goes(Holds, Between(0.86, 1.0, T));
		}
		break;
	case ETDRigStep::ClipRope:
	case ETDRigStep::ReclipBelow:
		if (!bLeftSide)          // the sling's free karabiner, and the rope goes into it
		{
			Goes(Reaches(Bolt - FVector(0.0, 0.0, 52.0)), Between(0.0, 0.25, T));
			Goes(Belt(10.0, 3.0, Step == ETDRigStep::ClipRope ? 42.0 : -16.0), Between(0.32, 0.60, T));
			Out.Grip += FVector(0.0, 0.8, 0.5) * Bump(0.64, 0.16, T);
			Goes(Holds, Between(0.84, 1.0, T));
		}
		break;
	case ETDRigStep::TieKnot:
	{
		const FTying Tie = TyingAt(T);
		FAim Ties;
		if (bLeftSide)           // closed round the two strands
		{
			const double Works = 1.0 - Between(Threaded, Drawn, T);
			Ties.Grip = TiesAt() - FVector(0.0, N * (Half * Tie.Size + Gap + 3.0 * Tie.Pull), 0.0) + Works * FVector(0.5 * FMath::Sin(Now * 2.1), 0.9 * FMath::Sin(Now * 1.7), 0.7 * FMath::Sin(Now * 2.6));
			Ties.Axis = FVector(0.12, 1.0, 0.10);
			Ties.Finger = FVector(1.0, 0.1, 0.12);
			Ties.Hold = HoldRope;
			Ties.Loose = 0.10 + 0.10 * Works * FMath::Sin(Now * 2.9);
		}
		else                     // the bight between finger and thumb, all the way through the knot
		{
			FVector Nose(Half * Tie.Size + Tie.Loop + 3.0 * Tie.Pull, 0.0, 0.0);
			if (T < Threaded)
			{
				TArray<FVector> A, B;
				TDRopeVisual::Eight(FTransform::Identity, Tie.Size, FMath::Max(Tie.Share, 0.04), Thick, A, B);
				Nose = (A.Last() + B.Last()) * 0.5;
			}
			Ties.Grip = TiesAt() + FVector(0.6 * Nose.Z, N * Nose.X, N * Nose.Y);
			Ties.Finger = FVector(0.62, -0.75, 0.12 - 0.05 * Nose.Y);
			Ties.Palm = FVector(-0.15, -0.35, -0.92);
			Ties.Hold = HoldPinch;
			Ties.Loose = 0.35 * FMath::Square(FMath::Cos(4.0 * UE_DOUBLE_PI * FMath::Clamp((T - Up) / (Threaded - Up), 0.0, 1.0))) * (T > Up && T < Threaded ? 1.0 : 0.0);
		}
		Goes(Belt(10.0, 5.0 * Side, -12.0), Between(0.0, 0.06, T));
		Goes(Ties, Between(Got, Up, T));
		break;
	}
	case ETDRigStep::ClipKnot:
	{
		// his right hand fetches the karabiner from his belt and puts it into the loop; then the knot goes up to the bolt, the left hand under it on the rope
		FAim Ties;
		const FVector Down = (Hips.GetLocation() - Bolt).GetSafeNormal();
		Ties.Grip = TiesAt() + FVector(0.0, N * (bLeftSide ? -(Half + Gap) : Half + 8.0), 0.0);
		if (bLeftSide)
		{
			Ties.Axis = FVector(0.12, 1.0, 0.10);
			Ties.Finger = FVector(1.0, 0.1, 0.12);
			Ties.Hold = HoldRope;
			Out = Ties;
			FAim Under = Reaches(Bolt + Down * 11.0 - FVector(0.0, 0.0, 2.0 * Half + 8.0 + Gap));
			Under.Axis = FVector(0.0, 0.1, 1.0);
			Under.Hold = HoldRope;
			Goes(Under, Between(0.42, 0.66, T));
			Goes(Holds, Between(0.84, 1.0, T));
		}
		else
		{
			Ties.Finger = FVector(0.62, -0.75, 0.12);
			Ties.Palm = FVector(-0.15, -0.35, -0.92);
			Ties.Hold = HoldPinch;
			Out = Ties;
			Goes(Belt(2.0, 14.0, 2.0), Between(0.02, 0.14, T));
			Goes(Ties, Between(0.18, 0.31, T));
			Goes(Reaches(Bolt + Down * 9.0), Between(0.42, 0.66, T));
			Out.Grip += FVector(0.0, 0.8, 0.5) * (Bump(0.32, 0.08, T) + Bump(0.70, 0.08, T));
			Goes(Holds, Between(0.84, 1.0, T));
		}
		break;
	}
	case ETDRigStep::TransferDescender:
	case ETDRigStep::RemoveDescender:
	case ETDRigStep::FitDescender:
	case ETDRigStep::SitOnDescender:
	case ETDRigStep::DescenderUnder:
	case ETDRigStep::DownOntoIt:
	{
		// one hand holds it, the other lays the rope round its bobbins
		const double Lays = 2.0 * UE_DOUBLE_PI * 3.0 * T;
		FAim At = Belt(bLeftSide ? 3.0 : 5.0 + 1.5 * FMath::Sin(Lays), bLeftSide ? -5.0 : 5.0 + 2.5 * FMath::Cos(Lays), bLeftSide ? DescenderUpRopeCm : DescenderUpRopeCm + 5.0 * FMath::Sin(Lays));
		Goes(At, Between(0.0, 0.10, T));
		Goes(Holds, Between(bLeftSide ? 0.88 : 0.82, bLeftSide ? 1.0 : 0.94, T));
		break;
	}
	case ETDRigStep::MoveJammerAbove:
	case ETDRigStep::JammerOverLip:
	case ETDRigStep::JammerOverKnot:
	case ETDRigStep::AscendersAbove:
	case ETDRigStep::FitJammer:
		if (bLeftSide)           // off the rope, up past the knot and on again
		{
			Out.Grip += FVector(-6.0, -5.0, 3.0) * JammerOff(T) + FVector(0.0, 0.0, 9.0 * Between(0.25, 0.75, T));
			Out.Loose = 0.f;
			Out.bOnRope = false;
		}
		break;
	case ETDRigStep::FitCroll:
	case ETDRigStep::MoveCrollAbove:
	case ETDRigStep::StandOverLip:
	case ETDRigStep::WeightOnCroll:
	case ETDRigStep::CrollOverKnot:
		if (!bLeftSide)
		{
			Goes(Belt(5.0, 4.0 + 1.5 * FMath::Sin(9.0 * T), CrollUpRopeCm + 2.5 * FMath::Sin(14.0 * T)), Between(0.0, 0.12, T));
			Goes(Holds, Between(0.86, 1.0, T));
		}
		break;
	default:
		break;
	}
	return Out;
}

double UTDHandsComponent::JammerOff(double T)
{
	return FMath::Sin(UE_DOUBLE_PI * FMath::Clamp((T - 0.12) / 0.76, 0.0, 1.0));
}

double UTDHandsComponent::JammerOff() const
{
	if (Rigging == nullptr || !Rigging->IsRigging()) { return 0.0; }
	const ETDRigStep Step = Rigging->GetStep();
	const bool bMoves = Step == ETDRigStep::MoveJammerAbove || Step == ETDRigStep::JammerOverLip || Step == ETDRigStep::JammerOverKnot || Step == ETDRigStep::AscendersAbove;
	return bMoves ? JammerOff(RigShare()) : 0.0;
}

void UTDHandsComponent::WatchRigging(float DeltaTime) const
{
	const APawn* Him = Cast<APawn>(GetOwner());
	APlayerController* Player = Him != nullptr ? Cast<APlayerController>(Him->GetController()) : nullptr;
	if (!TDRigHands::bWatches || Player == nullptr || Camera == nullptr || Rope == nullptr || Rigging == nullptr || !Rigging->IsRigging()) { return; }
	const ETDRigStep Step = Rigging->GetStep();
	const FVector Bolt = Rigging->GetBoltWorld(), Eye = Camera->GetComponentLocation();
	const bool bBolt = Step == ETDRigStep::ClipCowstail || Step == ETDRigStep::UnclipCowstail || Step == ETDRigStep::ClipSling || Step == ETDRigStep::ClipRope || Step == ETDRigStep::ClipKnot;
	FRotator Want = ((bBolt && (Step != ETDRigStep::ClipKnot || RigsOut()) ? Bolt : Rope->GetHips().GetLocation() + FVector(0.0, 0.0, 14.0)) - Eye).Rotation();
	if (!RigsOut()) { Want = FRotator(-14.0, (Bolt - Eye).Rotation().Yaw, 0.0); }
	Want.Pitch = FMath::Clamp(Want.Pitch, -72.0, 60.0);
	Player->SetControlRotation(FMath::RInterpTo(Player->GetControlRotation(), Want, DeltaTime, 5.f));
}

void UTDHandsComponent::DrawRigging()
{
	using namespace TDRigHands;
	TArray<FTransform> Pieces;
	FTransform Krabs[2];
	bool bKrab[2] = {false, false};
	FVector L = FVector::ZeroVector, R = FVector::ZeroVector;
	const bool bFists = Camera != nullptr && GetFist(true, L) && GetFist(false, R);
	const FTransform Cam = Camera != nullptr ? Camera->GetComponentTransform() : FTransform::Identity;
	const FVector Across = Cam.GetUnitAxis(EAxis::Y), Over = Cam.GetUnitAxis(EAxis::Z);
	if (bFists && Rope != nullptr && Rope->IsClippedIn() && Rigging != nullptr && Rigging->IsRigging())
	{
		const ETDRigTask Task = Rigging->GetTask();
		const ETDRigStep Step = Rigging->GetStep();
		const double T = RigShare();
		const FTransform Hips = Rope->GetHips();
		const FVector Bolt = Rigging->GetBoltWorld(), Aside = Hips.GetUnitAxis(EAxis::Y), Home = (Hips.GetLocation() - Bolt).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
		const FVector Eye = Rigging->GetBoltAcross().IsNearlyZero() ? Aside : Rigging->GetBoltAcross(), Flat = (Eye | Aside) < 0.0 ? -Eye : Eye;
		// A karabiner in his right hand with its gate towards the bolt, and then in the bolt itself, to one side of the eye: In, 0 to 1. Gives its far end.
		const auto Carries = [&](int32 Which, double In, double Beside)
		{
			const FVector To = (Bolt - R).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			const FVector Along = FMath::Lerp(-To, Home, In).GetSafeNormal(UE_SMALL_NUMBER, Home), Near = FMath::Lerp(R + To * 8.5, Bolt - Home * 0.5 + (Home ^ Eye).GetSafeNormal() * Beside, In);
			Krabs[Which] = TDRopeVisual::KarabinerAt(Near, Along, FMath::Lerp(Aside, Flat, In).GetSafeNormal(UE_SMALL_NUMBER, Aside));
			bKrab[Which] = true;
			return Near + Along * 11.2;
		};
		if (Task == ETDRigTask::Rebelay || Task == ETDRigTask::RebelayUp)
		{
			const bool bTakes = Step == ETDRigStep::ClipCowstail, bGives = Step == ETDRigStep::UnclipCowstail;
			if ((!bTakes || T > 0.10) && (!bGives || T < 0.80))
			{
				const FVector End = Carries(0, bTakes ? Between(0.52, 0.64, T) : bGives ? 1.0 - Between(0.36, 0.48, T) : 1.0, 0.55);
				const FVector Belt = Hips.TransformPosition(FVector(-3.0, -5.0, -3.0)), Way = (Belt - End).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
				TDRopeVisual::AddRope({End - Way * 0.4, End + Way * 4.0}, 2.0, Pieces);              // a barrel knot sits tight on it
				Hang(End + Way * 4.0, Belt, 58.0, 0.95, Pieces);
			}
		}
		else if (Task == ETDRigTask::Deviation && (Step == ETDRigStep::ClipRope || T > 0.10))
		{
			// the sling: in his hand, in the bolt, and its other end in his hand until the rope runs through it
			const FVector End = Carries(0, Step == ETDRigStep::ClipSling ? Between(0.52, 0.64, T) : 1.0, 0.0);
			const FVector Hung = FMath::Lerp(FVector(End - FVector(0.0, 0.0, 36.0)), R, Step == ETDRigStep::ClipRope ? Between(0.18, 0.28, T) : 0.0);
			const FVector Way = (Hung - End).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
			for (const double Edge : {-0.45, 0.45}) { Hang(End + Aside * Edge, Hung + Aside * Edge, 38.0, 0.8, Pieces); }
			Krabs[1] = TDRopeVisual::KarabinerAt(Hung - Way * 1.0, Way, Aside);
			bKrab[1] = true;
		}
		if (Task == ETDRigTask::Rebelay && ((Step == ETDRigStep::TieKnot && T > Got) || Step == ETDRigStep::ClipKnot))
		{
			const bool bTies = Step == ETDRigStep::TieKnot;
			const FTying Tie = TyingAt(bTies ? T : 1.0);
			TArray<FVector> A, B;
			FVector Stand = L, Lies = Over;            // where the two strands go into his fist, or hang; and across the knot
			if (bTies && T < Threaded)
			{
				const FVector Middle = L + Across * (Half * Tie.Size + Gap + 3.0 * Tie.Pull);
				TDRopeVisual::Eight(FTransform(FRotationMatrix::MakeFromXY(Across, Over).ToQuat(), Middle), Tie.Size, FMath::Max(Tie.Share, 0.04), Thick, A, B);
				const FVector Off = R - (A.Last() + B.Last()) * 0.5;
				for (int32 K = 0; K < A.Num(); ++K)
				{
					const double S = FMath::SmoothStep(0.5, 1.0, static_cast<double>(K) / (A.Num() - 1));
					A[K] += Off * S;
					B[K] += Off * S;
				}
			}
			else
			{
				FVector End = R;                       // of the loop
				const double Long = 2.0 * Half * Tie.Size + Tie.Loop;
				if (!bTies)
				{
					// while his right hand fetches the karabiner, the knot hangs from the left one
					End = FMath::Lerp(R, L + (Across * 0.45 - Over * 0.89) * (Gap + Long), Between(0.02, 0.07, T) * (1.0 - Between(0.27, 0.33, T)));
					if (T > 0.14) { End = FMath::Lerp(End, Carries(1, Between(0.67, 0.76, T), -0.55), Between(0.34, 0.40, T)); }
					Stand = FMath::Lerp(L, End + FMath::Lerp(Home, FVector::DownVector, 0.6).GetSafeNormal() * (Long + Gap), Between(0.80, 0.90, T));
				}
				const FVector X = (End - Stand).GetSafeNormal(UE_SMALL_NUMBER, Across);
				const FTransform Frame(FRotationMatrix::MakeFromXY(X, FMath::Abs(X | Over) > 0.95 ? Across : Over).ToQuat(), End - X * (Half * Tie.Size + Tie.Loop));
				Lies = Frame.GetUnitAxis(EAxis::Y);
				TDRopeVisual::Eight(Frame, Tie.Size, 1.0, Thick, A, B);
				for (int32 K = 1; K <= 6; ++K)         // the loop beyond it
				{
					const double S = K / 6.0;
					const FVector At = Frame.TransformPosition(FVector(Half * Tie.Size + Tie.Loop * S, 0.0, 0.0)), Wide = Lies * (0.57 + 0.9 * FMath::Sin(UE_DOUBLE_PI * FMath::Pow(S, 1.4)));
					A.Add(At + Wide);
					B.Add(At - Wide);
				}
			}
			const FVector One = Stand + Lies * 0.55, Two = Stand - Lies * 0.55;
			A.Insert(One, 0);
			B.Insert(Two, 0);
			TDRopeVisual::AddRope(A, Thick, Pieces);
			TDRopeVisual::AddRope(B, Thick, Pieces);
			TDRopeVisual::AddRope({A.Last(), B.Last()}, Thick, Pieces);
			// one strand comes from his descender, the other is the loose rope
			const FVector From = Hips.TransformPosition(FVector(0.0, 2.0, -7.0)), Loose = Hips.TransformPosition(FVector(8.0, 14.0, -190.0));
			Hang(One, From, FVector::Dist(One, From) * 1.12 + 6.0, Thick, Pieces);
			Hang(Two, Loose, FVector::Dist(Two, Loose) + 5.0, Thick, Pieces);
		}
	}
	else if (const ATDAnchorSpot* Spot = bFists && bRiggingSpot ? Cast<ATDAnchorSpot>(RigSpot.Get()) : nullptr; Spot != nullptr && Spot->GetState() == ETDAnchorSpotState::Good)
	{
		// out of one fist, round behind it and into the other
		const FVector At = Spot->GetActorLocation(), Away = (At - Cam.GetLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector), Beside(-Away.Y, Away.X, 0.0);
		const double Round = FMath::Max(static_cast<double>(Spot->WrapRadiusCm), 2.0) + 0.7;
		TArray<FVector> Line = {L};
		for (int32 K = 0; K <= 8; ++K)
		{
			const double Angle = UE_DOUBLE_PI * K / 8.0;
			Line.Add(At - Beside * (Round * FMath::Cos(Angle)) + Away * (Round * FMath::Sin(Angle)));
		}
		Line.Add(R);
		TDRopeVisual::AddRope(Line, 1.1, Pieces);
	}

	AActor* Owner = GetOwner();
	if (RigRope == nullptr && Pieces.Num() > 0) { RigRope = TDRopeVisual::Make(Owner, TEXT("TDRigRope")); }
	TDRopeVisual::Show(RigRope, Pieces, true);
	for (int32 K = 0; K < 2; ++K)
	{
		if (RigKrab[K] == nullptr && bKrab[K] && Owner != nullptr)
		{
			RigKrab[K] = TDRopeVisual::Karabiner(Owner, Owner->GetRootComponent(), FTransform::Identity);
			if (RigKrab[K] != nullptr)
			{
				RigKrab[K]->SetUsingAbsoluteLocation(true);
				RigKrab[K]->SetUsingAbsoluteRotation(true);
			}
		}
		if (RigKrab[K] == nullptr) { continue; }
		RigKrab[K]->SetVisibility(bKrab[K]);
		if (bKrab[K]) { RigKrab[K]->SetWorldTransform(Krabs[K]); }
	}
}
