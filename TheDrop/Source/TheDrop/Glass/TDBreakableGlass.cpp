// THE DROP - breakable window glass. See TDBreakableGlass.h and TDGlassFracture.h.
#include "Glass/TDBreakableGlass.h"

#include "Glass/TDGlassField.h"

#include "Glass/TDGlassFracture.h"
#include "Body/TDInjuryComponent.h"
#include "Cast/TDFearSubsystem.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Math/RandomStream.h"
#include "ProceduralMeshComponent.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

#include <algorithm>

namespace TDGlassUnits
{
constexpr double GlassDensity = 2500.0;   // kg/m^3, soda-lime glass
constexpr double CmPerM = 100.0;
} // namespace TDGlassUnits

namespace TDGlassMesh
{
// Outline vertex I of Piece at depth Y (cm), in pane space (cm), pulled ShrinkCm in toward the piece's centroid and
// tilted by Tilt about it, relative to Origin.
FVector PiecePoint(const TD::Glass::Shard& Piece, int32 I, double Y, double Thick, double ShrinkCm, const FQuat& Tilt, const FVector& Origin)
{
	const FVector C(Piece.Centroid.X * 100.0, Thick * 0.5, Piece.Centroid.Y * 100.0);
	const TD::Glass::Vec2& Q = Piece.Outline[static_cast<size_t>(I)];
	FVector V(Q.X * 100.0, Y, Q.Y * 100.0);
	const FVector In(C.X - V.X, 0.0, C.Z - V.Z);
	const double Len = In.Size();
	if (ShrinkCm > 0.0 && Len > ShrinkCm * 2.0)
	{
		V += In / Len * ShrinkCm;
	}
	return C + Tilt.RotateVector(V - C) - Origin;
}

// Piece as an extruded prism: inner face, outer face, edges. The first 2N vertices it adds are the two faces, which
// make its collision hull.
void AppendPiece(const TD::Glass::Shard& Piece, double W, double H, double Thick, double ShrinkCm, const FQuat& Tilt, const FVector& Origin,
	TArray<FVector>& Verts, TArray<int32>& Tris, TArray<FVector>& Normals, TArray<FVector2D>& UVs)
{
	const int32 N = static_cast<int32>(Piece.Outline.size());
	const int32 Start = Verts.Num();
	const FVector Back = Tilt.RotateVector(FVector(0.0, -1.0, 0.0));
	const FVector Front = Tilt.RotateVector(FVector(0.0, 1.0, 0.0));
	for (int32 Face = 0; Face < 2; ++Face)
	{
		for (int32 I = 0; I < N; ++I)
		{
			Verts.Add(PiecePoint(Piece, I, Face == 0 ? 0.0 : Thick, Thick, ShrinkCm, Tilt, Origin));
			Normals.Add(Face == 0 ? Back : Front);
			UVs.Add(FVector2D(Piece.Outline[I].X / W, 1.0 - Piece.Outline[I].Y / H));
		}
	}
	for (int32 I = 1; I + 1 < N; ++I)
	{
		Tris.Append({Start, Start + I, Start + I + 1});              // inner face (looking along -Y the outline is counter-clockwise)
		Tris.Append({Start + N, Start + N + I + 1, Start + N + I});   // outer face, wound the other way
	}
	for (int32 I = 0; I < N; ++I)
	{
		const int32 J = (I + 1) % N;
		const FVector A = Verts[Start + I];
		const FVector B = Verts[Start + J];
		const FVector BOut = Verts[Start + N + J];
		const FVector AOut = Verts[Start + N + I];
		const FVector Side = FVector::CrossProduct(B - A, Front).GetSafeNormal();
		const int32 Base = Verts.Num();
		Verts.Append({A, B, BOut, AOut});
		Normals.Append({Side, Side, Side, Side});
		UVs.Append({FVector2D(0, 0), FVector2D(1, 0), FVector2D(1, 1), FVector2D(0, 1)});
		Tris.Append({Base, Base + 2, Base + 1, Base, Base + 3, Base + 2});
	}
}

bool OnPaneEdge(const TD::Glass::Vec2& A, const TD::Glass::Vec2& B, double W, double H)
{
	constexpr double E = 1e-4;
	return (FMath::Abs(A.X) < E && FMath::Abs(B.X) < E) || (FMath::Abs(A.X - W) < E && FMath::Abs(B.X - W) < E)
		|| (FMath::Abs(A.Y) < E && FMath::Abs(B.Y) < E) || (FMath::Abs(A.Y - H) < E && FMath::Abs(B.Y - H) < E);
}

// Fine lines along a piece's broken edges, just proud of both faces: a fracture surface catches the light, so cracks
// read as thin bright lines (dark ones in shadow). Edges along the frame aren't cracks and get none.
void AppendCrackLines(const TD::Glass::Shard& Piece, double W, double H, double Thick, double ShrinkCm, const FQuat& Tilt, const FVector& Origin,
	double LineCm, TArray<FVector>& Verts, TArray<int32>& Tris, TArray<FVector>& Normals, TArray<FVector2D>& UVs)
{
	const int32 N = static_cast<int32>(Piece.Outline.size());
	for (int32 Face = 0; Face < 2; ++Face)
	{
		const double Y = Face == 0 ? -0.03 : Thick + 0.03;
		const FVector Normal = Tilt.RotateVector(FVector(0.0, Face == 0 ? -1.0 : 1.0, 0.0));
		for (int32 I = 0; I < N; ++I)
		{
			const int32 J = (I + 1) % N;
			if (OnPaneEdge(Piece.Outline[I], Piece.Outline[J], W, H))
			{
				continue;
			}
			const FVector A = PiecePoint(Piece, I, Y, Thick, ShrinkCm, Tilt, Origin);
			const FVector B = PiecePoint(Piece, J, Y, Thick, ShrinkCm, Tilt, Origin);
			const FVector Across = FVector::CrossProduct(B - A, Normal).GetSafeNormal() * (LineCm * 0.5);
			const int32 Base = Verts.Num();
			Verts.Append({A - Across, B - Across, B + Across, A + Across});
			Normals.Append({Normal, Normal, Normal, Normal});
			UVs.Append({FVector2D(0, 0), FVector2D(1, 0), FVector2D(1, 1), FVector2D(0, 1)});
			Tris.Append({Base, Base + 1, Base + 2, Base, Base + 2, Base + 3});
		}
	}
}
} // namespace TDGlassMesh

ATDBreakableGlass::ATDBreakableGlass()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;   // only ticks while shards are settling

	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Pane = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Pane"));
	Pane->SetupAttachment(Root);
	Pane->SetCollisionProfileName(TEXT("BlockAll"));
	Pane->SetNotifyRigidBodyCollision(true);
	Pane->SetGenerateOverlapEvents(false);

	Reach = CreateDefaultSubobject<UBoxComponent>(TEXT("Reach"));
	Reach->SetupAttachment(Root);
	Reach->SetCollisionProfileName(TEXT("OverlapOnlyPawn"));
	Reach->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);      // it is only there to notice him: looks, shots and prompts go through it to the glass
	Reach->SetGenerateOverlapEvents(true);
	Reach->SetCanEverAffectNavigation(false);
	Reach->bDrawOnlyIfSelected = true;   // 244 outlines all over the facades otherwise

	Room = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Room"));
	Room->SetupAttachment(Root);
	Room->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Room->SetCastShadow(false);
	Room->SetCanEverAffectNavigation(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Pane->SetStaticMesh(Cube.Object);
	}
	static ConstructorHelpers::FObjectFinder<USoundBase> Crash(TEXT("/Game/TheDrop/Audio/S_TD_GlassBreak.S_TD_GlassBreak"));
	if (Crash.Succeeded())
	{
		BreakSound = Crash.Object;
	}
	// The glass and room materials are not looked up here: a constructor lookup roots the asset for the whole editor
	// session, and the material scripts (td_ue_glass_place.py) rebuild these two in place, which a rooted material
	// can't survive. LayOut() loads the defaults instead when a pane has none.
}

void ATDBreakableGlass::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	LayOut();
}

void ATDBreakableGlass::BeginPlay()
{
	Super::BeginPlay();
	// Panes saved in a level before a component was added don't have it laid out yet.
	LayOut();
	Reach->OnComponentBeginOverlap.AddUniqueDynamic(this, &ATDBreakableGlass::HandleReach);
	if (GetWorld() != nullptr && GetWorld()->IsGameWorld())
	{
		ApplyStartState();
		if (UTDGlassField* Field = GetWorld()->GetSubsystem<UTDGlassField>())
		{
			Field->Add(this);
		}
	}
}

UStaticMeshComponent* ATDBreakableGlass::WholePane() const
{
	return !bBroken && StartState == ETDPaneStart::Intact && !IsHidden() ? Pane.Get() : nullptr;
}

UProceduralMeshComponent* ATDBreakableGlass::PaintedRoom() const
{
	return !bRealRoom && RoomMaterial != nullptr && !IsHidden() ? Room.Get() : nullptr;
}

void ATDBreakableGlass::ApplyStartState()
{
	// Same depth wear as the walls: square root of depth below the street over the full 650 m, plus the story bias.
	ETDPaneStart State = StartAs;
	const uint32 Seed = GetTypeHash(GetActorLocation().GridSnap(1.0));
	if (State == ETDPaneStart::FromDepth)
	{
		double SurfaceZ = 0.0;
		double FullDepthM = 650.0;
		if (const UMaterialParameterCollection* Numbers = LoadObject<UMaterialParameterCollection>(nullptr,
			TEXT("/Game/TheDrop/Materials/MPC_TD_World.MPC_TD_World"), nullptr, LOAD_Quiet | LOAD_NoWarn))
		{
			if (const FCollectionScalarParameter* P = Numbers->GetScalarParameterByName(TEXT("SurfaceZ"))) { SurfaceZ = P->DefaultValue; }
			if (const FCollectionScalarParameter* P = Numbers->GetScalarParameterByName(TEXT("FullWearDepth"))) { FullDepthM = P->DefaultValue; }
		}
		const FVector Centre = GetActorTransform().TransformPosition(FVector(WidthCm * 0.5f, 0.f, HeightCm * 0.5f));
		const double DepthM = FMath::Max(0.0, (SurfaceZ - Centre.Z) / TDGlassUnits::CmPerM);
		const double Wear = FMath::Clamp(FMath::Sqrt(FMath::Clamp(DepthM / FMath::Max(FullDepthM, 1.0), 0.0, 1.0)) + WearBias, 0.0, 1.0);
		switch (TD::Glass::StartState(Wear, Seed))
		{
		case TD::Glass::PaneStart::Cracked: State = ETDPaneStart::Cracked; break;
		case TD::Glass::PaneStart::Holed: State = ETDPaneStart::Holed; break;
		case TD::Glass::PaneStart::Gone: State = ETDPaneStart::Gone; break;
		default: State = ETDPaneStart::Intact; break;
		}
	}
	StartState = State;
	if (State == ETDPaneStart::Intact)
	{
		return;
	}

	// Where it was struck, long ago: somewhere in the middle of the pane.
	FRandomStream Rand(static_cast<int32>(Seed & 0x7fffffff));
	const double W = WidthCm / TDGlassUnits::CmPerM;
	const double H = HeightCm / TDGlassUnits::CmPerM;
	const double Thick = ThicknessCm;
	const TD::Glass::Vec2 Hit{Rand.FRandRange(0.25f, 0.75f) * W, Rand.FRandRange(0.25f, 0.75f) * H};
	std::vector<TD::Glass::Shard> Pieces = TD::Glass::Fracture(W, H, Hit, Seed);
	if (State != ETDPaneStart::Cracked)
	{
		// Holed: only what the putty holds is left. Gone: a sliver or two at most.
		Pieces.erase(std::remove_if(Pieces.begin(), Pieces.end(), [](const TD::Glass::Shard& P) { return !P.bStaysInFrame; }), Pieces.end());
		if (State == ETDPaneStart::Gone)
		{
			std::sort(Pieces.begin(), Pieces.end(), [](const TD::Glass::Shard& A, const TD::Glass::Shard& B) { return A.Area < B.Area; });
			Pieces.resize(FMath::Min<size_t>(Pieces.size(), static_cast<size_t>(Rand.RandRange(0, 2))));
		}
	}

	if (!Pieces.empty())
	{
		if (CrackMaterial == nullptr)
		{
			CrackMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Materials/HC/M_TD_GlassCrack.M_TD_GlassCrack"), nullptr, LOAD_Quiet | LOAD_NoWarn);
		}
		TArray<FVector> Verts, LineVerts, Normals, LineNormals;
		TArray<int32> Tris, LineTris;
		TArray<FVector2D> UVs, LineUVs;
		TArray<TArray<FVector>> Hulls;
		const double Shrink = State == ETDPaneStart::Cracked ? 0.04 : 0.0;   // cm: a hairline gap between cracked pieces
		const float MaxTilt = State == ETDPaneStart::Cracked ? 0.35f : 1.2f;   // degrees: settled pieces sit a little off true
		for (const TD::Glass::Shard& Piece : Pieces)
		{
			const FQuat Tilt = FRotator(0.f, Rand.FRandRange(-MaxTilt, MaxTilt), Rand.FRandRange(-MaxTilt, MaxTilt)).Quaternion();
			const int32 First = Verts.Num();
			TDGlassMesh::AppendPiece(Piece, W, H, Thick, Shrink, Tilt, FVector::ZeroVector, Verts, Tris, Normals, UVs);
			TDGlassMesh::AppendCrackLines(Piece, W, H, Thick, Shrink, Tilt, FVector::ZeroVector, 0.12, LineVerts, LineTris, LineNormals, LineUVs);
			TArray<FVector>& Hull = Hulls.AddDefaulted_GetRef();
			for (int32 I = 0; I < 2 * static_cast<int32>(Piece.Outline.size()); ++I)
			{
				Hull.Add(Verts[First + I]);
			}
		}
		Remains = NewObject<UProceduralMeshComponent>(this, TEXT("Remains"));
		Remains->SetupAttachment(GetRootComponent());
		Remains->SetCastShadow(false);
		Remains->SetCanEverAffectNavigation(false);
		Remains->CreateMeshSection(0, Verts, Tris, Normals, UVs, TArray<FColor>(), TArray<FProcMeshTangent>(), false);
		Remains->SetMaterial(0, GlassMaterial);
		if (LineVerts.Num() > 0)
		{
			Remains->CreateMeshSection(1, LineVerts, LineTris, LineNormals, LineUVs, TArray<FColor>(), TArray<FProcMeshTangent>(), false);
			Remains->SetMaterial(1, CrackMaterial != nullptr ? CrackMaterial.Get() : GlassMaterial.Get());
		}
		if (State == ETDPaneStart::Cracked)
		{
			Remains->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // the pane itself still takes the hits
		}
		else
		{
			Remains->bUseComplexAsSimpleCollision = false;
			for (const TArray<FVector>& Hull : Hulls)
			{
				Remains->AddCollisionConvexMesh(Hull);
			}
			Remains->SetCollisionProfileName(TEXT("BlockAll"));   // jagged pieces still in the putty
		}
		Remains->RegisterComponent();
	}

	Pane->SetVisibility(false);
	if (State != ETDPaneStart::Cracked)
	{
		// Broken long ago: nothing left to break, nothing falling, no sound.
		bBroken = true;
		bSettled = true;
		Pane->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Reach->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
}

void ATDBreakableGlass::LayOut()
{
	if (GlassMaterial == nullptr)
	{
		GlassMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Materials/HC/M_TD_WindowGlass.M_TD_WindowGlass"), nullptr, LOAD_NoWarn);
	}
	if (RoomMaterial == nullptr && !bRealRoom)
	{
		RoomMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Materials/HC/M_TD_WindowRoom.M_TD_WindowRoom"), nullptr, LOAD_NoWarn);
	}
	if (GlassMaterial != nullptr)
	{
		Pane->SetMaterial(0, GlassMaterial);
	}
	// The engine cube is 100 cm, centred: scale it to the pane and move it so the actor sits on its corner.
	const FVector Centre(WidthCm * 0.5f, ThicknessCm * 0.5f, HeightCm * 0.5f);
	Pane->SetRelativeScale3D(FVector(WidthCm / 100.f, ThicknessCm / 100.f, HeightCm / 100.f));
	Pane->SetRelativeLocation(Centre);
	Reach->SetRelativeLocation(Centre);
	Reach->SetBoxExtent(FVector(WidthCm * 0.5f, BodyReachCm, HeightCm * 0.5f));
	BuildRoom();
}

void ATDBreakableGlass::BuildRoom()
{
	if (bRealRoom)
	{
		Room->ClearAllMeshSections();   // a room that was drawn before the property was set goes as well
		Room->SetVisibility(false);
		return;
	}
	// A room that fits a storey (2.7 m floor to ceiling in the shader), 2.6-4.2 m wide with the window in the middle
	// of its outside wall and 3-5.5 m deep. The seed decides; both sashes of a window share it.
	const int32 Seed = RoomSeed != 0 ? RoomSeed : static_cast<int32>(GetTypeHash(GetActorLocation().GridSnap(50.0)) % 100000u) + 1;
	FRandomStream Rand(Seed);
	const float W = WidthCm / 100.f;
	const float H = HeightCm / 100.f;
	const float OpeningW = OpeningWidthCm > 0.f ? OpeningWidthCm / 100.f : W;
	const float Left = OpeningLeftCm / 100.f;
	const float RoomW = FMath::Max(OpeningW + 0.8f, Rand.FRandRange(2.6f, 4.2f));
	const float RoomD = Rand.FRandRange(3.0f, 5.5f);
	const float Sill = SillAboveFloorCm / 100.f;
	const float Top = WindowTopAboveFloorCm > 0.f ? WindowTopAboveFloorCm / 100.f : Sill + H;
	const float BottomCm = WindowBottomAboveFloorCm > 0.f ? WindowBottomAboveFloorCm : SillAboveFloorCm;
	const FVector2D R1(Sill, static_cast<float>(Seed % 997));   // small, so the shader's hash keeps its precision
	const FVector2D R2(RoomW, 0.5f * (RoomW - OpeningW));       // the opening sits in the middle of the room's outer wall
	const FVector2D R3(RoomD, Top);
	TArray<FColor> Colors;
	Colors.Init(FColor(static_cast<uint8>(FMath::Clamp(FMath::RoundToInt(BottomCm), 0, 255)), 0, 0, 255), 4);

	constexpr float Inside = -1.f;   // cm behind the glass's inner face
	const TArray<FVector> Verts = {FVector(0.0, Inside, 0.0), FVector(WidthCm, Inside, 0.0), FVector(WidthCm, Inside, HeightCm), FVector(0.0, Inside, HeightCm)};
	const TArray<int32> Tris = {0, 2, 1, 0, 3, 2};   // facing the street (+Y)
	TArray<FVector> Normals;
	Normals.Init(FVector(0.0, 1.0, 0.0), 4);
	const TArray<FVector2D> UV0 = {FVector2D(Left, 0.0), FVector2D(Left + W, 0.0), FVector2D(Left + W, H), FVector2D(Left, H)};
	TArray<FVector2D> UV1, UV2, UV3;
	UV1.Init(R1, 4);
	UV2.Init(R2, 4);
	UV3.Init(R3, 4);
	TArray<FProcMeshTangent> Tangents;
	Tangents.Init(FProcMeshTangent(1.f, 0.f, 0.f), 4);
	Room->CreateMeshSection(0, Verts, Tris, Normals, UV0, UV1, UV2, UV3, Colors, Tangents, false);
	if (RoomMaterial != nullptr)
	{
		Room->SetMaterial(0, RoomMaterial);
	}
	Room->SetVisibility(RoomMaterial != nullptr);   // no room material: no grey card behind the glass
}

void ATDBreakableGlass::NotifyHit(UPrimitiveComponent* MyComp, AActor* Other, UPrimitiveComponent* OtherComp, bool bSelfMoved,
	FVector HitLocation, FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit)
{
	Super::NotifyHit(MyComp, Other, OtherComp, bSelfMoved, HitLocation, HitNormal, NormalImpulse, Hit);
	if (MyComp == Pane)
	{
		TryBreakFrom(Other, OtherComp, HitLocation);
	}
}

void ATDBreakableGlass::HandleReach(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	if (Cast<APawn>(OtherActor) == nullptr)
	{
		return;
	}
	// Where the body meets the glass: its centre pushed onto the pane, kept inside it.
	const FTransform& T = GetActorTransform();
	FVector Local = T.InverseTransformPosition(OtherActor->GetActorLocation());
	Local.X = FMath::Clamp(Local.X, 5.0, static_cast<double>(WidthCm) - 5.0);
	Local.Y = 0.0;
	Local.Z = FMath::Clamp(Local.Z, 5.0, static_cast<double>(HeightCm) - 5.0);
	TryBreakFrom(OtherActor, OtherComp, T.TransformPosition(Local));
}

void ATDBreakableGlass::TryBreakFrom(AActor* Other, UPrimitiveComponent* OtherComp, const FVector& Where)
{
	if (bBroken || Other == nullptr)
	{
		return;
	}
	// Speed into the pane and the mass behind it. Bodies are soft and need far more energy than hard objects.
	const FVector Velocity = Other->GetVelocity();
	const double Into = FMath::Abs(FVector::DotProduct(Velocity, GetActorRightVector())) / TDGlassUnits::CmPerM;   // m/s
	const bool bBody = Cast<APawn>(Other) != nullptr;
	double MassKg = 85.0;
	if (!bBody && OtherComp != nullptr && OtherComp->IsSimulatingPhysics())
	{
		MassKg = OtherComp->GetMass();
	}
	const double Energy = 0.5 * MassKg * Into * Into;
	const double Weakness = Remains != nullptr ? 0.3 : 1.0;   // already cracked right across: it gives way easily
	if (Energy >= Weakness * (bBody ? BodyBreakEnergyJoules : BreakEnergyJoules))
	{
		Break(Where, Velocity);
		if (bBody)
		{
			if (UTDInjuryComponent* Injury = Other->FindComponentByClass<UTDInjuryComponent>())
			{
				Injury->CutByGlass(static_cast<float>(Into));   // the glass cuts whoever goes through it
			}
		}
	}
}

float ATDBreakableGlass::TakeDamage(float DamageAmount, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	const float Taken = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (!bBroken && DamageAmount > 0.f)
	{
		const FVector Centre = GetActorTransform().TransformPosition(FVector(WidthCm * 0.5f, 0.f, HeightCm * 0.5f));
		const FVector From = DamageCauser != nullptr ? DamageCauser->GetActorLocation() : Centre - GetActorRightVector() * 100.f;
		Break(Centre, (Centre - From).GetSafeNormal() * 300.f);
	}
	return Taken;
}

void ATDBreakableGlass::Break(FVector ImpactWorld, FVector Push)
{
	if (bBroken)
	{
		return;
	}
	bBroken = true;
	if (Remains != nullptr)
	{
		Remains->DestroyComponent();   // a cracked pane giving way: its pieces go with the rest
		Remains = nullptr;
	}
	Pane->SetVisibility(false);
	Pane->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Reach->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (UTDGlassField* Field = GetWorld() != nullptr ? GetWorld()->GetSubsystem<UTDGlassField>() : nullptr)
	{
		Field->Struck(this);
	}

	// Impact in pane coordinates (m).
	const FTransform& T = GetActorTransform();
	const FVector Local = T.InverseTransformPosition(ImpactWorld);
	const double W = WidthCm / TDGlassUnits::CmPerM;
	const double H = HeightCm / TDGlassUnits::CmPerM;
	const double Thick = ThicknessCm;   // cm, mesh space
	const uint32 Seed = GetTypeHash(GetName()) ^ static_cast<uint32>(FMath::RoundToInt(Local.X * 7.0 + Local.Z * 131.0));
	const std::vector<TD::Glass::Shard> Pieces = TD::Glass::Fracture(W, H, TD::Glass::Vec2{Local.X / 100.0, Local.Z / 100.0}, Seed);

	const FVector PushDir = Push.GetSafeNormal();
	const double PushSpeed = FMath::Min(Push.Size(), 600.0);   // cm/s
	for (const TD::Glass::Shard& Piece : Pieces)
	{
		UProceduralMeshComponent* Shard = NewObject<UProceduralMeshComponent>(this);
		Shard->SetupAttachment(GetRootComponent());
		const FVector Centroid(Piece.Centroid.X * 100.0, Thick * 0.5, Piece.Centroid.Y * 100.0);
		Shard->SetRelativeLocation(Centroid);

		// Extrude the outline: inner face, outer face, edges. Vertices relative to the centroid.
		TArray<FVector> Verts;
		TArray<int32> Tris;
		TArray<FVector> Normals;
		TArray<FVector2D> UVs;
		const int32 N = static_cast<int32>(Piece.Outline.size());
		TDGlassMesh::AppendPiece(Piece, W, H, Thick, 0.0, FQuat::Identity, Centroid, Verts, Tris, Normals, UVs);
		Shard->CreateMeshSection(0, Verts, Tris, Normals, UVs, TArray<FColor>(), TArray<FProcMeshTangent>(), false);
		if (GlassMaterial != nullptr)
		{
			Shard->SetMaterial(0, GlassMaterial);
		}

		TArray<FVector> Hull;
		for (int32 I = 0; I < 2 * N; ++I) { Hull.Add(Verts[I]); }
		Shard->bUseComplexAsSimpleCollision = false;
		Shard->AddCollisionConvexMesh(Hull);
		Shard->RegisterComponent();
		Shards.Add(Shard);

		if (Piece.bStaysInFrame)
		{
			Shard->SetCollisionProfileName(TEXT("BlockAll"));   // a jagged piece still in the putty
			continue;
		}
		Shard->SetCollisionProfileName(TEXT("PhysicsActor"));
		Shard->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);   // shards don't shove the player around
		Shard->SetSimulatePhysics(true);
		const double MassKg = TDGlassUnits::GlassDensity * Piece.Area * (Thick / TDGlassUnits::CmPerM);
		Shard->SetMassOverrideInKg(NAME_None, static_cast<float>(FMath::Max(MassKg, 0.005)), true);
		// Pieces near the hit get thrown along with it; the rest mostly drop out of the frame.
		const double Dist = FVector::Dist(FVector(Local.X, 0.0, Local.Z), FVector(Centroid.X, 0.0, Centroid.Z));
		const double Fall = FMath::Exp(-Dist / 25.0);
		const FVector Random(FMath::FRandRange(-20.f, 20.f), FMath::FRandRange(-20.f, 20.f), FMath::FRandRange(-10.f, 30.f));
		Shard->SetPhysicsLinearVelocity(PushDir * PushSpeed * (0.3 + 0.7 * Fall) + Random);
		Shard->SetPhysicsAngularVelocityInDegrees(FVector(FMath::FRandRange(-180.f, 180.f), FMath::FRandRange(-180.f, 180.f), FMath::FRandRange(-180.f, 180.f)));
	}

	if (BreakSound != nullptr)
	{
		UGameplayStatics::PlaySoundAtLocation(this, BreakSound, ImpactWorld);
	}
	UTDFearSubsystem::ReportScare(this, ImpactWorld, 0.55f, 1400.f);
	BrokenAt = GetWorld() != nullptr ? GetWorld()->GetTimeSeconds() : 0.f;
	SetActorTickEnabled(true);
	UE_LOG(LogTemp, Display, TEXT("[TD glass] %s broke at (%.0f, %.0f) cm on the pane: %d shards, push %.0f cm/s"),
		*GetName(), Local.X, Local.Z, static_cast<int32>(Pieces.size()), PushSpeed);
}

void ATDBreakableGlass::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// After the shards have come to rest, stop simulating them: broken glass on the floor costs nothing.
	if (!bBroken || bSettled || GetWorld() == nullptr || GetWorld()->GetTimeSeconds() - BrokenAt < 20.f)
	{
		return;
	}
	for (UProceduralMeshComponent* Shard : Shards)
	{
		if (Shard != nullptr && Shard->IsSimulatingPhysics())
		{
			Shard->SetSimulatePhysics(false);
			Shard->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		}
	}
	bSettled = true;
	SetActorTickEnabled(false);
}
