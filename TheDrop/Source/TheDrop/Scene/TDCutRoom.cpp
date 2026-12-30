// THE DROP - see TDCutRoom.h.
#include "Scene/TDCutRoom.h"

#include "Components/LightComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"

namespace
{
constexpr float RoomGravity = 981.f;
constexpr float KnockAgain = 0.16f;       // s between two sounds of the same thing
constexpr float KnockFrom = 70.f;         // cm/s: softer than this nobody hears in all that noise
constexpr float KnockLoud = 0.5f;
constexpr float BreakLoud = 0.75f;

float RoomNoise(float T, float Seed)
{
	return 0.5f * FMath::Sin(T * 57.f + Seed) + 0.3f * FMath::Sin(T * 83.f + 2.3f * Seed) + 0.2f * FMath::Sin(T * 121.f + 4.1f * Seed);
}
}

ATDCutRoom::ATDCutRoom()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	Axis = CreateDefaultSubobject<USceneComponent>(TEXT("Axis"));
	Axis->SetMobility(EComponentMobility::Movable);
	RootComponent = Axis;
}

void ATDCutRoom::BeginPlay()
{
	Super::BeginPlay();
	Gather();
}

void ATDCutRoom::Gather()
{
	TArray<AActor*> Found;
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("Cut_Root"), Found);
	bGathered = Found.Num() > 0;
	if (!bGathered)
	{
		return;                 // the room's level is not in yet: Tick asks again
	}
	{
		SetActorLocationAndRotation(Found[0]->GetActorLocation(), Found[0]->GetActorRotation());
		if (USceneComponent* Root = Found[0]->GetRootComponent())
		{
			Root->SetMobility(EComponentMobility::Movable);
			Found[0]->AttachToActor(this, FAttachmentTransformRules::KeepWorldTransform);
		}
	}
	Upright = GetActorTransform();
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("Cut_Room"), Found);
	const int32 Walls = Found.Num();
	for (AActor* A : Found)
	{
		if (A != this && A->GetRootComponent() != nullptr && A->GetAttachParentActor() == nullptr)
		{
			A->GetRootComponent()->SetMobility(EComponentMobility::Movable);
			A->AttachToActor(this, FAttachmentTransformRules::KeepWorldTransform);
		}
	}
	// the middle of the room, for what "into the room" means
	FVector Middle = GetActorLocation();
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("Cut_Loose"), Found);
	if (Found.Num() > 0)
	{
		Middle = FVector::ZeroVector;
		for (const AActor* A : Found)
		{
			Middle += A->GetActorLocation() / Found.Num();
		}
	}
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("Cut_Door"), Found);
	for (AActor* A : Found)
	{
		FDoor D;
		D.Actor = A;
		D.Closed = A->GetActorTransform().GetRelativeTransform(Upright);
		const FBox Box = A->GetComponentsBoundingBox(true);
		D.Reach = A->GetActorTransform().InverseTransformVectorNoScale(Box.GetCenter() - A->GetActorLocation());
		const FVector Arm = Box.GetCenter() - A->GetActorLocation();
		D.Side = (FVector::CrossProduct(A->GetActorUpVector(), Arm) | (Middle - Box.GetCenter())) > 0.0 ? 1.f : -1.f;
		Doors.Add(D);
	}
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("Cut_Lamp"), Found);
	for (AActor* A : Found)
	{
		FLamp L;
		L.Actor = A;
		L.Hook = A->GetActorTransform().GetRelativeTransform(Upright);
		L.LastAt = A->GetActorLocation();
		Lamps.Add(L);
	}
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("Cut_Loose"), Found);
	for (AActor* A : Found)
	{
		TInlineComponentArray<UPrimitiveComponent*> Parts(A);
		for (UPrimitiveComponent* P : Parts)
		{
			if (P == A->GetRootComponent())
			{
				P->SetMobility(EComponentMobility::Movable);
				P->SetNotifyRigidBodyCollision(true);
				P->OnComponentHit.AddDynamic(this, &ATDCutRoom::HandleHit);
				Loose.Add(P);
			}
		}
	}
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("Cut_Shard"), Found);
	for (AActor* A : Found)
	{
		A->SetActorHiddenInGame(true);
		Shards.Add(A);
	}
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("Cut_Water"), Found);
	const auto OwnMaterials = [](AActor* A, TArray<TObjectPtr<UMaterialInstanceDynamic>>& Into)
	{
		TInlineComponentArray<UMeshComponent*> Parts(A);
		for (UMeshComponent* M : Parts)
		{
			for (int32 I = 0; I < M->GetNumMaterials(); ++I)
			{
				if (UMaterialInstanceDynamic* Mat = M->CreateDynamicMaterialInstance(I))
				{
					Into.Add(Mat);
				}
			}
		}
	};
	for (AActor* A : Found)
	{
		Waters.Add(A);
		OwnMaterials(A, Water);
	}
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("Cut_Glow"), Found);
	for (AActor* A : Found)
	{
		OwnMaterials(A, Glows);
	}
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("Cut_Light"), Found);
	TArray<AActor*> Lit = Found;
	for (const FLamp& L : Lamps)
	{
		Lit.AddUnique(L.Actor.Get());
	}
	for (AActor* A : Lit)
	{
		TInlineComponentArray<ULightComponent*> Parts(A);
		for (ULightComponent* Part : Parts)
		{
			Lights.Add({Part, Part->Intensity, FMath::FRand() * 10.f});
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[TD cut] the room: %d parts, %d loose things, %d doors, %d lamps, %d lights, %d waters, %d shards"), Walls, Loose.Num(), Doors.Num(), Lamps.Num(),
		Lights.Num(), Waters.Num(), Shards.Num());
}

void ATDCutRoom::Tilt(float ToDegrees, float Seconds, bool bFalls)
{
	From = Angle;
	To = ToDegrees;
	TiltSeconds = FMath::Max(Seconds, 0.05f);
	TiltAge = 0.f;
	bFalling = bFalls;
}

void ATDCutRoom::SetLoose()
{
	bLoose = true;
	LooseAt = Clock;
	for (const TWeakObjectPtr<UPrimitiveComponent>& Each : Loose)
	{
		if (UPrimitiveComponent* P = Each.Get())
		{
			P->SetSimulatePhysics(true);
			P->SetAngularDamping(0.35f);
			P->SetLinearDamping(0.05f);
		}
	}
}

void ATDCutRoom::Tremble(float ToHere, float Seconds)
{
	TrembleFrom = Trembling;
	TrembleTo = ToHere;
	TrembleSeconds = FMath::Max(Seconds, 0.05f);
	TrembleAge = 0.f;
}

void ATDCutRoom::GoDark(float Seconds)
{
	DarkSeconds = FMath::Max(Seconds, 0.05f);
	DarkAge = 0.f;
}

void ATDCutRoom::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bGathered)
	{
		Gather();
	}
	const float Dt = FMath::Min(DeltaSeconds, 0.05f);
	Clock += Dt;
	if (TiltAge >= 0.f)
	{
		TiltAge += Dt;
		const float U = FMath::Min(TiltAge / TiltSeconds, 1.f);
		Angle = FMath::Lerp(From, To, bFalling ? U * U : U * U * (3.f - 2.f * U));
		if (U >= 1.f)
		{
			TiltAge = -1.f;
			if (bFalling)
			{
				Shudder = FMath::Clamp(FMath::Abs(To - From) / 8.f, 0.3f, 1.f);
			}
		}
	}
	if (TrembleAge >= 0.f)
	{
		TrembleAge += Dt;
		const float U = FMath::Min(TrembleAge / TrembleSeconds, 1.f);
		Trembling = FMath::Lerp(TrembleFrom, TrembleTo, U);
		TrembleAge = U >= 1.f ? -1.f : TrembleAge;
	}
	Shudder *= FMath::Exp(-3.6f * Dt);

	// the whole room, about its axis; what shakes it is small, or everything in it would fly
	const float Shiver = 0.055f * Trembling + 0.60f * Shudder;
	const FQuat Turn = FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Angle + Shiver * RoomNoise(Clock, 1.f))) * FQuat(FVector::RightVector, FMath::DegreesToRadians(0.4f * Shiver * RoomNoise(Clock, 5.f)));
	const FVector Off(0.f, 0.25f * Shiver * RoomNoise(Clock, 9.f), 0.35f * Shiver * RoomNoise(Clock, 13.f));
	SetActorLocationAndRotation(Upright.GetLocation() + Upright.TransformVectorNoScale(Off), Upright.GetRotation() * Turn, false, nullptr, ETeleportType::None);
	const FTransform Now = GetActorTransform();

	for (FDoor& D : Doors)
	{
		AActor* A = D.Actor.Get();
		if (A == nullptr)
		{
			continue;
		}
		const FTransform Hinge = D.Closed * Now;
		if (FMath::Abs(Angle) > DoorHolds || D.Angle > 0.f)
		{
			// gravity turns it about its upright edge, as far as that edge is not upright any more
			const FVector Pin = Hinge.GetUnitAxis(EAxis::Z);
			const FQuat Open(Pin, FMath::DegreesToRadians(D.Side * D.Angle));
			const FVector Arm = Open.RotateVector(Hinge.TransformVectorNoScale(D.Reach));
			const float Long = FMath::Max(static_cast<float>(Arm.Size()), 5.f);
			const float Pull = static_cast<float>(FVector::CrossProduct(Arm, FVector(0.f, 0.f, -RoomGravity)) | Pin) * D.Side / (1.33f * Long * Long);
			D.Speed += (FMath::RadiansToDegrees(Pull) + 900.f * Shudder * FMath::FRandRange(0.f, 1.f)) * Dt;
			D.Speed *= FMath::Exp(-0.9f * Dt);
			D.Angle += D.Speed * Dt;
			if (D.Angle < 0.f || D.Angle > DoorOpens)
			{
				D.Angle = FMath::Clamp(D.Angle, 0.f, DoorOpens);
				D.Speed *= -0.32f;
			}
		}
		A->SetActorLocationAndRotation(Hinge.GetLocation(), FQuat(Hinge.GetUnitAxis(EAxis::Z), FMath::DegreesToRadians(D.Side * D.Angle)) * Hinge.GetRotation(), false, nullptr, ETeleportType::None);
	}

	for (FLamp& L : Lamps)
	{
		AActor* A = L.Actor.Get();
		if (A == nullptr)
		{
			continue;
		}
		const FTransform Hook = L.Hook * Now;
		const FVector At = Hook.GetLocation();
		const FVector Velocity = Dt > 0.f ? (At - L.LastAt) / Dt : FVector::ZeroVector;
		const FVector Pushed = Dt > 0.f ? (Velocity - L.LastVelocity) / Dt : FVector::ZeroVector;
		L.LastAt = At;
		L.LastVelocity = Velocity;
		const FVector2D Shove(0.9f * Trembling * RoomNoise(0.21f * Clock, 3.f), 0.9f * Trembling * RoomNoise(0.19f * Clock, 7.f));
		const FVector2D Away(FMath::Clamp(Pushed.X, -2500.0, 2500.0), FMath::Clamp(Pushed.Y, -2500.0, 2500.0));
		L.Speed += (-(RoomGravity / Cable) * FVector2D(FMath::Sin(L.Swing.X), FMath::Sin(L.Swing.Y)) - Away / Cable + Shove) * Dt;
		L.Speed *= FMath::Exp(-0.22f * Dt);
		L.Swing += L.Speed * Dt;
		L.Swing.X = FMath::Clamp(L.Swing.X, -1.1, 1.1);
		L.Swing.Y = FMath::Clamp(L.Swing.Y, -1.1, 1.1);
		L.Turn += 6.f * Trembling * RoomNoise(0.05f * Clock, 2.f) * Dt;
		const FVector Down = FVector(FMath::Tan(L.Swing.X), FMath::Tan(L.Swing.Y), -1.0).GetSafeNormal();
		const FQuat Plumb = FQuat::FindBetweenNormals(FVector(0.f, 0.f, -1.f), Down);
		const float Yaw = static_cast<float>((L.Hook.GetRotation() * Upright.GetRotation()).Rotator().Yaw);
		A->SetActorLocationAndRotation(At, Plumb * FRotator(0.f, Yaw + L.Turn, 0.f).Quaternion(), false, nullptr, ETeleportType::None);
	}

	for (UMaterialInstanceDynamic* Mat : Water)
	{
		if (Mat != nullptr)
		{
			Mat->SetScalarParameterValue(TEXT("Shake"), FMath::Clamp(Trembling + Shudder, 0.f, 1.f));
		}
	}
	for (const TWeakObjectPtr<AActor>& Each : Waters)
	{
		if (AActor* A = Each.Get(); A != nullptr && !A->IsHidden() && (A->GetActorUpVector().Z < 0.80 || (A->GetAttachParentActor() != nullptr && A->GetAttachParentActor()->IsHidden())))
		{
			A->SetActorHiddenInGame(true);      // spilt
		}
	}

	if (DarkAge >= 0.f)
	{
		DarkAge += Dt;
		const float U = FMath::Min(DarkAge / DarkSeconds, 1.f);
		for (FLight& L : Lights)
		{
			if (ULightComponent* Light = L.Light.Get())
			{
				const float T = DarkAge + L.Seed;
				const bool bOn = U < 1.f && FMath::Sin(T * 31.f) + FMath::Sin(T * 53.f) > -1.1f + 2.4f * U;
				Light->SetIntensity(L.Bright * (bOn ? 1.f - 0.45f * U : 0.02f * (1.f - U)));
			}
		}
		const float T = DarkAge + (Lights.Num() > 0 ? Lights[0].Seed : 0.f);
		const bool bLit = U < 1.f && FMath::Sin(T * 31.f) + FMath::Sin(T * 53.f) > -1.1f + 2.4f * U;
		for (UMaterialInstanceDynamic* Mat : Glows)
		{
			if (Mat != nullptr)
			{
				Mat->SetScalarParameterValue(TEXT("Glow"), bLit ? 1.f - 0.45f * U : 0.02f * (1.f - U));
			}
		}
		if (U >= 1.f)
		{
			DarkAge = -1.f;
		}
	}
	for (const TWeakObjectPtr<UPrimitiveComponent>& Each : Loose)
	{
		if (UPrimitiveComponent* P = Each.Get())
		{
			LastSpeed.Add(Each, P->GetPhysicsLinearVelocity());      // before this frame's physics: a hit reports what is left afterwards
		}
	}
}

void ATDCutRoom::HandleHit(UPrimitiveComponent* Mine, AActor* Other, UPrimitiveComponent* OtherPart, FVector Impulse, const FHitResult& Hit)
{
	if (!bLoose || Mine == nullptr || Mine->GetOwner() == nullptr)
	{
		return;
	}
	const FVector* Was = LastSpeed.Find(Mine);
	const FVector Before = Was != nullptr ? *Was : Mine->GetPhysicsLinearVelocity();
	const float Hard = static_cast<float>(FMath::Abs((Before - (OtherPart != nullptr ? OtherPart->GetPhysicsLinearVelocity() : FVector::ZeroVector)) | Hit.ImpactNormal));
	const float NowIs = GetWorld()->GetTimeSeconds();
	float& Last = LastKnock.FindOrAdd(Mine, -1.f);
	if (Hard < KnockFrom || NowIs - Last < KnockAgain)
	{
		return;
	}
	Last = NowIs;
	AActor* Thing = Mine->GetOwner();
	const bool bBrittle = Thing->ActorHasTag(TEXT("China")) || Thing->ActorHasTag(TEXT("Glass"));
	const bool bBreaks = bBrittle && Hard > BreakSpeed;
	FName Kind;
	for (const TCHAR* K : {TEXT("China"), TEXT("Glass"), TEXT("Metal"), TEXT("Wood"), TEXT("Soft")})
	{
		Kind = Thing->ActorHasTag(K) ? FName(K) : Kind;
	}
	UE_LOG(LogTemp, Verbose, TEXT("[TD knock] %.2f %s %s %.0f"), Clock - LooseAt, bBreaks ? TEXT("breaks") : TEXT("knocks"), *Kind.ToString(), Hard);      // tools/mix_cut_sound.py
	if (bBreaks)
	{
		Shatter(Thing, Hit.ImpactPoint, Before);
		return;
	}
	for (const TPair<FName, TObjectPtr<USoundBase>>& K : Knocks)
	{
		if (bHeard && K.Value != nullptr && Thing->ActorHasTag(K.Key))
		{
			UGameplayStatics::PlaySoundAtLocation(this, K.Value, Hit.ImpactPoint, KnockLoud * FMath::Clamp(Hard / 420.f, 0.08f, 1.f), FMath::FRandRange(0.88f, 1.14f));
			break;
		}
	}
}

void ATDCutRoom::Shatter(AActor* Thing, const FVector& Where, const FVector& Velocity)
{
	for (const TPair<FName, TObjectPtr<USoundBase>>& K : Breaks)
	{
		if (bHeard && K.Value != nullptr && Thing->ActorHasTag(K.Key))
		{
			UGameplayStatics::PlaySoundAtLocation(this, K.Value, Where, BreakLoud, FMath::FRandRange(0.9f, 1.12f));
			break;
		}
	}
	Thing->SetActorHiddenInGame(true);
	Thing->SetActorEnableCollision(false);
	if (UPrimitiveComponent* Body = Cast<UPrimitiveComponent>(Thing->GetRootComponent()))
	{
		Body->SetSimulatePhysics(false);
	}
	for (int32 I = 0; I < 5 && Shards.Num() > 0; ++I)
	{
		AActor* Piece = Shards[NextShard % Shards.Num()].Get();
		if (++NextShard > Shards.Num() || Piece == nullptr)
		{
			return;      // each piece is thrown once
		}
		UPrimitiveComponent* Body = Cast<UPrimitiveComponent>(Piece->GetRootComponent());
		if (Body == nullptr)
		{
			continue;
		}
		Body->SetMobility(EComponentMobility::Movable);
		Piece->SetActorHiddenInGame(false);
		Piece->SetActorLocationAndRotation(Where + FMath::VRand() * 4.f + FVector(0.f, 0.f, 4.f), FRotator(FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f), 0.f), false, nullptr,
			ETeleportType::ResetPhysics);
		Body->SetCollisionProfileName(TEXT("PhysicsActor"));
		Body->SetSimulatePhysics(true);
		Body->SetPhysicsLinearVelocity(0.35f * Velocity + FVector(FMath::FRandRange(-110.f, 110.f), FMath::FRandRange(-110.f, 110.f), FMath::FRandRange(40.f, 170.f)));
		Body->SetPhysicsAngularVelocityInDegrees(FMath::VRand() * 700.f);
	}
}
