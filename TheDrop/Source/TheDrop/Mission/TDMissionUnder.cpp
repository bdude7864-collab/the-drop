// THE DROP - mission 2.3 in a level. See TDMissionUnder.h.
#include "Mission/TDMissionUnder.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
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
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Mission/TDPlan.h"
#include "Radio/TDRadioComponent.h"
#include "Rope/TDRopeComponent.h"
#include "Rope/TDRopeTestHarness.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TDCharacter.h"
#include "Talk/TDTalkComponent.h"
#include "UI/TDGameInstance.h"
#include "UnrealClient.h"

namespace
{
	namespace A23 = TD::Mission::Under;
	namespace K23 = TD::Mission::Knock;

	FAutoConsoleCommandWithWorldAndArgs CommandM23(TEXT("TD_M23"), TEXT("Mission 2.3: TD_M23 step | goto <step> | auto [quit] [from <stage>]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionUnder> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m23] no mission 2.3 in this level"));
		}));

	constexpr float Snug = 14.f;            // cm of slack that he leaves himself while he works at the edge
	constexpr double Stride = 38.0;         // cm between two feet on the boards
	constexpr float Stuck = 1.7f;           // s that a leg is through
	constexpr int32 Post = static_cast<int32>(A23::Tie::Post), Black = static_cast<int32>(A23::Tie::Beam), CarTie = static_cast<int32>(A23::Tie::Car);

	uint32 Mixed(int32 I) { return static_cast<uint32>(I + 4099) * 2654435761u >> 7; }
}

ATDMissionUnder::ATDMissionUnder()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Ground = CreateDefaultSubobject<UBoxComponent>(TEXT("Ground"));
	Ground->SetupAttachment(RootComponent);
	Ground->SetCollisionProfileName(TEXT("BlockAll"));
	for (int32 I = 0; I < 6; ++I)
	{
		UInstancedStaticMeshComponent* It = CreateDefaultSubobject<UInstancedStaticMeshComponent>(*FString::Printf(TEXT("Boards%d"), I));
		It->SetupAttachment(RootComponent);
		It->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Laid.Add(It);
	}
}

void ATDMissionUnder::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	LayBoards();
}

FVector ATDMissionUnder::OnBoards(double Along, double Across) const
{
	return BoardsAt + FRotator(0.0, BoardsYaw, 0.0).RotateVector(FVector(Along, Across, 0.0) * 100.0);
}

FTransform ATDMissionUnder::BoardAt(int32 Board) const
{
	const uint32 H = Mixed(Board);
	const TD::Mission::Boards::Floor F;
	const double Yaw = BoardsYaw + (H % 2 == 0 ? 0.0 : 180.0) + 0.05 * (static_cast<int32>(H / 2 % 25) - 12);
	return FTransform(FRotator(0.0, Yaw, 0.0), OnBoards((Board + 0.5) * F.Board, 0.0) + FVector(0.0, 0.0, 0.04 * (static_cast<int32>(H / 64 % 17) - 8)), BoardScale);
}

// The same boards every time: which are rotten is the rule's to say, what they look like leaves a doubt.
void ATDMissionUnder::LayBoards()
{
	WhichBoard.Reset();
	const float Long = 9.f * static_cast<float>(BoardsBehind + BoardsAhead);
	Ground->SetWorldLocationAndRotation(OnBoards(0.09 * (BoardsAhead - BoardsBehind), 0.0) - FVector(0.0, 0.0, 10.0), FRotator(0.0, BoardsYaw, 0.0));
	Ground->SetBoxExtent(FVector(Long, 120.f, 10.f));
	for (int32 I = 0; I < Laid.Num(); ++I)
	{
		const TArray<TObjectPtr<UStaticMesh>>& From = I < 4 ? WholeBoards : RottenBoards;
		const int32 At = I < 4 ? I : I - 4;
		Laid[I]->ClearInstances();
		Laid[I]->SetWorldTransform(FTransform::Identity);
		Laid[I]->SetStaticMesh(From.IsValidIndex(At) ? From[At].Get() : From.Num() > 0 ? From[0].Get() : nullptr);
	}
	if (BoardsAt.IsZero()) { return; }
	for (int32 B = -BoardsBehind; B < BoardsAhead; ++B)
	{
		const uint32 H = Mixed(B * 7 + 3);
		const bool bLooksRotten = Boards.IsRotten(B) ? H % 100 < 78 : H % 100 < 12;
		const int32 C = bLooksRotten ? 4 + static_cast<int32>(H / 100 % 2) : static_cast<int32>(H / 100 % 4);
		WhichBoard.Add(B, FIntPoint(C, Laid[C]->AddInstance(BoardAt(B), true)));
	}
}

void ATDMissionUnder::BeginPlay()
{
	Super::BeginPlay();
	LayBoards();
	Fade = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& A = Fade->Attenuation;
	A.bAttenuate = true;
	A.bSpatialize = true;
	A.AttenuationShape = EAttenuationShape::Sphere;
	A.AttenuationShapeExtents = FVector(260.0, 0.0, 0.0);
	A.FalloffDistance = 7000.f;
	A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;

	TArray<ATDMissionSpot*> All = {StoneSpot.Get(), BrickSpot.Get(), ClipSpot.Get(), WipeSpot.Get(), LampSpot.Get()};
	for (const TArray<TObjectPtr<ATDMissionSpot>>* Some : {&RopeSpots, &TieSpots, &SlabSpots, &SignSpots})
	{
		for (const TObjectPtr<ATDMissionSpot>& S : *Some) { All.Add(S.Get()); }
	}
	for (ATDMissionSpot* Spot : All)
	{
		if (Spot == nullptr) { continue; }
		Spot->SetEnabled(false);
		Spot->OnUsed.AddUObject(this, &ATDMissionUnder::HandleSpot);
	}
	for (int32 I = 0; I < TieSpots.Num(); ++I) { NameTie(I); }
	for (AActor* It : TieRopes) { Shown(It, false); }
	for (AActor* It : {Stone.Get(), Brick.Get(), Guard.Get()}) { Shown(It, false); }
	for (AActor* It : LampThings) { Shown(It, false); }
	if (Car != nullptr) { CarWas = Car->GetActorLocation(); }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3 under the pavement: Priya %s, %d ropes, %d things to tie to, %d slabs, %d signs, %d boards"), *GetNameSafe(Priya), RopeSpots.Num(), TieSpots.Num(), SlabSpots.Num(), SignSpots.Num(), WhichBoard.Num());
}

void ATDMissionUnder::BindTo(ATDCharacter* Who)
{
	if (BoundTo.Get() == Who) { return; }
	BoundTo = Who;
	A23::Packs Have;
	const UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>();
	const FString Line = Game != nullptr ? Game->RecallAfter(TEXT("Plan_")) : FString();
	if (!Line.IsEmpty())
	{
		namespace P = TD::Mission::Plan;
		const P::Tables T = P::AsWritten(TCHAR_TO_UTF8(*Line));
		const P::Choice C = P::Read(T, TCHAR_TO_UTF8(*Line));
		for (size_t I = 0; I < T.Things.size() && I < C.Has.size(); ++I) { if (T.Things[I].Id == "Relay") { Have.bRelay = C.Has[I] != P::Carrier::Stays; } }
		Have.bMoss = C.bMoss;
	}
	Logic = A23::Mission(Have);
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); }      // the white lights are gone, and so is every other
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3 begins with the player at %s; relay %d"), *Who->GetActorLocation().ToCompactString(), Have.bRelay);
}

bool ATDMissionUnder::IsUsingPad() const
{
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { return It->IsUsingPad(); }
	return false;
}

void ATDMissionUnder::Shown(AActor* What, bool bThere) const
{
	if (What == nullptr) { return; }
	What->SetActorHiddenInGame(!bThere);
	What->SetActorEnableCollision(bThere);
	TArray<AActor*> On;
	What->GetAttachedActors(On);
	for (AActor* Other : On) { Other->SetActorHiddenInGame(!bThere); }
	TArray<ULightComponent*> Shine;
	What->GetComponents(Shine);
	for (ULightComponent* C : Shine) { C->SetVisibility(bThere); }
}

void ATDMissionUnder::Sound(const TCHAR* Path, const FVector& At, float Loud, float Pitch)
{
	const FString Name = FPaths::GetCleanFilename(Path);
	TObjectPtr<USoundBase>* Known = Heard.Find(Path);
	if (Known == nullptr)
	{
		Known = &Heard.Add(Path, LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Audio/%s.%s"), Path, *Name), nullptr, LOAD_Quiet | LOAD_NoWarn));
		if (*Known == nullptr) { UE_LOG(LogTemp, Warning, TEXT("[TD mission] 2.3: no sound %s"), Path); }
	}
	if (*Known != nullptr) { UGameplayStatics::PlaySoundAtLocation(this, *Known, At, FRotator::ZeroRotator, Loud, Pitch, 0.f, Fade); }
}

// ------------------------------------------------------------------ what he does
void ATDMissionUnder::NameTie(int32 I) const
{
	ATDMissionSpot* Spot = TieSpots.IsValidIndex(I) ? TieSpots[I].Get() : nullptr;
	if (Spot == nullptr) { return; }
	static const TCHAR* const Names[] = {TEXT("the lamp post"), TEXT("the black beam"), TEXT("the car")};
	static const TCHAR* const Ropes[] = {TEXT("the rope at the lamp post"), TEXT("the rope at the beam"), TEXT("the rope at the car")};
	const bool bTied = Ties.Get(I) == K23::Set::State::Tied;
	Spot->Verb = FText::FromString(bTied ? TEXT("Lean back into") : Ties.HasHit(I) ? TEXT("Tie the rope to") : TEXT("Knock on"));
	Spot->SpotName = FText::FromString(bTied ? Ropes[I] : Names[I]);
}

// First the hammer, then the rope, then his weight.
void ATDMissionUnder::UseTie(int32 I)
{
	const FVector At = TieSpots[I]->GetActorLocation();
	ATDCharacter* Who = BoundTo.Get();
	if (!Ties.HasHit(I))
	{
		const K23::Answer Says = Ties.HitIt(I);
		bBeamHit = bBeamHit || I == Black;
		Sound(Says == K23::Answer::Rings ? TEXT("Cordon/S_TD_Cordon_Ring") : TEXT("Cut/S_TD_Cut_Knock_Soft"), At, 1.f, Says == K23::Answer::Rings ? (I == Post ? 0.62f : 0.95f) : 0.7f);
		if (Who != nullptr && Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(UTF8_TO_TCHAR(K23::Caption(Says))), 2.6f); }
	}
	else if (Ties.Get(I) == K23::Set::State::Free)
	{
		Ties.Tie(I);
		if (TieRopes.IsValidIndex(I)) { Shown(TieRopes[I], true); }
		Sound(TEXT("Craft/S_TD_Craft_Cloth"), At, 0.8f, 1.1f);
	}
	else
	{
		const K23::Pull Is = Ties.TryIt(I);
		Sound(TEXT("S_TD_RopeCreak_03"), At, 1.f, 0.9f);
		if (Is == K23::Pull::Gives)
		{
			bBeamGone = bBeamGone || I == Black;
			if (TieRopes.IsValidIndex(I)) { Shown(TieRopes[I], false); }
			if (I == Black && BeamEnd != nullptr) { Drop(BeamEnd, 60.f); }
			Sound(TEXT("Court/S_TD_Wood_Bang"), At, 0.9f, 0.7f);
			Sound(TEXT("Bus/S_TD_Rock_Trickle_02"), At, 1.f, 1.1f);
		}
		if (Is == K23::Pull::Rolls)
		{
			bCarRolled = true;
			CarFor = 0.f;
			Sound(TEXT("Cut/S_TD_Cut_Knock_Metal"), At, 1.f, 0.6f);
		}
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3: his weight on %d: %s"), I, Is == K23::Pull::Holds ? TEXT("it holds") : Is == K23::Pull::Gives ? TEXT("it gives") : TEXT("it comes along"));
	}
	NameTie(I);
}

void ATDMissionUnder::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	const FVector At = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3 used: %s"), *Spot->SpotId.ToString());
	const auto Is = [Spot](const TArray<TObjectPtr<ATDMissionSpot>>& Some) { return Some.IndexOfByPredicate([Spot](const TObjectPtr<ATDMissionSpot>& S) { return S.Get() == Spot; }); };
	if (Spot == StoneSpot)
	{
		++Stones;
		if (Stone != nullptr)
		{
			Shown(Stone, true);
			Stone->SetActorLocation(OpenAt + FVector(0.0, 0.0, 75.0));
			Drop(Stone, 240.f);
		}
		return;
	}
	if (const int32 I = Is(RopeSpots); I != INDEX_NONE)
	{
		if (RopeThings.IsValidIndex(RopeTaken)) { Shown(RopeThings[RopeTaken], true); }
		RopeTaken = I;
		if (RopeThings.IsValidIndex(I)) { Shown(RopeThings[I], false); }
		Sound(TEXT("Craft/S_TD_Craft_Cloth"), At, 0.9f, 0.9f);
		return;
	}
	if (const int32 I = Is(TieSpots); I != INDEX_NONE) { UseTie(I); return; }
	if (Spot == BrickSpot)
	{
		Used.Add(Spot);
		Ties.Chock(CarTie);
		Shown(Brick, true);
		Sound(TEXT("Bus/S_TD_Rock_Knock_01"), At, 0.8f, 1.2f);
		return;
	}
	if (const int32 I = Is(SlabSpots); I != INDEX_NONE)
	{
		Used.Add(Spot);
		++Opened;
		if (SlabThings.IsValidIndex(I)) { Drop(SlabThings[I], 34.f + 9.f * I); }
		Sound(TEXT("Bus/S_TD_Rock_Knock_02"), At, 1.f, 0.7f);
		Sound(TEXT("Ambience/S_TD_Rockfall_03"), At, 0.8f, 1.f);
		return;
	}
	if (Spot == ClipSpot && Who->Rope->IsClippedIn())
	{
		// sits down on the edge and lets the rope have him, or climbs out over it again
		bOut = Who->Rope->IsWeighted();
		OverFor = 0.f;
		OverFrom = Who->GetActorLocation();
		if (!bOut) { RoadAt = OverFrom; }
		OverTo = bOut ? (RoadAt.IsZero() || RoadAt.Z < OpenAt.Z + 60.0 ? Spot->GetActorLocation() + FVector(0.0, 0.0, 110.0) : RoadAt) : OpenAt - FVector(0.0, 0.0, 60.0);
		Sound(TEXT("Cut/S_TD_Cut_Cracks"), At, 0.4f, 1.4f);
		return;
	}
	if (Spot == ClipSpot)
	{
		const double Longest = Logic.RopeLength(RopeTaken) - TD::Mission::Fall::ForAnchors;
		Who->Rope->RopeLengthCm = static_cast<float>(FMath::Max(Longest, 5.0) * 100.0);
		Who->Rope->bStopperKnot = true;
		Who->Rope->ClipIn(AnchorAt, static_cast<float>(FVector::Dist(AnchorAt, Who->GetActorLocation())) + Snug);
		Sound(TEXT("Craft/S_TD_Lamp_Switch"), At, 0.8f, 0.8f);
		return;
	}
	if (Spot == WipeSpot)
	{
		Used.Add(Spot);
		bWiped = true;
		Shown(BeamMud, false);
		Sound(TEXT("Cordon/S_TD_Cordon_Mud_01"), At, 1.f);
		return;
	}
	if (Spot == LampSpot)
	{
		Used.Add(Spot);
		bLamp = true;
		for (AActor* It : LampThings) { Shown(It, true); }
		Sound(TEXT("Craft/S_TD_Lamp_Switch"), At, 0.9f, 0.9f);
		return;
	}
	if (const int32 I = Is(SignSpots); I != INDEX_NONE && I < A23::Signs)
	{
		Used.Add(Spot);
		bRead[I] = true;
		if (SignMuds.IsValidIndex(I)) { Shown(SignMuds[I], false); }
		Sound(I == 1 ? TEXT("Cordon/S_TD_Cordon_Mud_02") : TEXT("Cordon/S_TD_Cordon_Mud_03"), At, 1.f);
	}
}

void ATDMissionUnder::OpenSpots(const ATDCharacter* Who)
{
	const auto Set = [this](ATDMissionSpot* Spot, bool bOpen)
	{
		const bool bWant = bOpen && !Used.Contains(Spot);
		if (Spot != nullptr && Spot->bEnabled != bWant) { Spot->SetEnabled(bWant); }
	};
	const bool bClipped = Who->Rope->IsClippedIn();
	const bool bAbove = Who->GetActorLocation().Z > OpenAt.Z - 100.0;
	const bool bShort = LastStep == EStep::Down && bAbove && !bClipped && !Logic.Reaches(RopeTaken);
	Set(StoneSpot, LastStep == EStep::Stone && RopeTaken < 0);
	for (int32 I = 0; I < RopeSpots.Num(); ++I) { Set(RopeSpots[I], (LastStep == EStep::Stone && Logic.GetLanded() > 0 && RopeTaken != I) || (bShort && RopeTaken != I)); }
	for (int32 I = 0; I < TieSpots.Num(); ++I)
	{
		const K23::Set::State S = Ties.Get(I);
		Set(TieSpots[I], LastStep == EStep::Anchor && (S == K23::Set::State::Free || S == K23::Set::State::Tied) && !(I == CarTie && bCarRolled && !Ties.IsChocked(I)) && !Ties.IsGood());
	}
	Set(BrickSpot, LastStep == EStep::Anchor && bCarRolled);
	for (ATDMissionSpot* Spot : SlabSpots) { Set(Spot, LastStep == EStep::Open && bAbove && (Opened == 0 || bClipped)); }
	const bool bEdge = bClipped && LastStep == EStep::Down && OverFor < 0.f;
	Set(ClipSpot, (LastStep == EStep::Open || LastStep == EStep::Down) && bAbove && (bEdge || (!bClipped && (Opened > 0 || LastStep == EStep::Down))));
	if (ClipSpot != nullptr)
	{
		const bool bHangs = Who->Rope->IsWeighted();
		ClipSpot->Verb = FText::FromString(!bClipped ? TEXT("Clip in") : (bHangs ? TEXT("Climb out") : TEXT("Sit down")));
		ClipSpot->SpotName = FText::FromString(!bClipped ? TEXT("to the rope") : (bHangs ? TEXT("onto the road") : TEXT("on the edge, and over")));
	}
	Set(WipeSpot, LastStep >= EStep::Down && !bWiped);
	Set(LampSpot, bDown && LastStep >= EStep::Below);
	for (ATDMissionSpot* Spot : SignSpots) { Set(Spot, LastStep >= EStep::Below && LastStep < EStep::Done); }
	const bool bGuard = Opened > 0 && !bClipped && bAbove;
	if (Guard != nullptr && Guard->GetActorEnableCollision() != bGuard) { Guard->SetActorEnableCollision(bGuard); }
}

// ------------------------------------------------------------------ what falls, what gives, who comes
void ATDMissionUnder::Drop(AActor* What, float Spin)
{
	if (What == nullptr) { return; }
	What->SetActorEnableCollision(false);
	FFalls F;
	F.What = What;
	F.From = What->GetActorTransform();
	FVector Half;
	What->GetActorBounds(false, F.Middle, Half);
	F.Turns = FVector(Spin, -0.6 * Spin, 0.3 * Spin);
	Falling.RemoveAll([What](const FFalls& Other) { return Other.What == What; });
	Falling.Add(F);
}

void ATDMissionUnder::TickFalling(float DeltaSeconds)
{
	for (FFalls& F : Falling)
	{
		F.For += DeltaSeconds;
		AActor* It = F.What.Get();
		if (It == nullptr) { continue; }
		const FQuat Turn = FRotator(F.Turns.X * F.For, F.Turns.Z * F.For, F.Turns.Y * F.For).Quaternion();
		const FVector Down(0.0, 0.0, -0.5 * 981.0 * F.For * F.For);
		It->SetActorLocationAndRotation(F.Middle + Turn.RotateVector(F.From.GetLocation() - F.Middle) + Down, Turn * F.From.GetRotation());
		if (F.For > 1.92f) { Shown(It, false); }
	}
	Falling.RemoveAll([](const FFalls& F) { return !F.What.IsValid() || F.For > 1.92f; });
	if (CarFor >= 0.f && Car != nullptr)
	{
		CarFor += DeltaSeconds;
		Car->SetActorLocation(CarWas + CarRolls * FMath::InterpEaseOut(0.f, 1.f, FMath::Min(CarFor / 0.7f, 1.f), 2.f));
		if (CarFor > 0.7f) { CarFor = -1.f; }
	}
}

// Over the edge and back, with his hands: first down onto the seat of his trousers, then into the middle under the knot.
void ATDMissionUnder::TickOver(ATDCharacter* Who, float DeltaSeconds)
{
	if (OverFor < 0.f) { return; }
	constexpr float Takes = 1.7f;
	OverFor += DeltaSeconds;
	const float A = FMath::Clamp(OverFor / Takes, 0.f, 1.f);
	const float Side = FMath::SmoothStep(0.25f, 0.95f, bOut ? 1.f - A : A);
	const float Low = FMath::SmoothStep(0.f, 0.4f, bOut ? 1.f - A : A) * 0.4f + FMath::SmoothStep(0.4f, 1.f, bOut ? 1.f - A : A) * 0.6f;
	const FVector& Up = bOut ? OverTo : OverFrom;
	const FVector& Down = bOut ? OverFrom : OverTo;
	Who->SetActorLocation(FVector(FMath::Lerp(Up.X, Down.X, Side), FMath::Lerp(Up.Y, Down.Y, Side), FMath::Lerp(Up.Z, Down.Z, Low)), false, nullptr, ETeleportType::TeleportPhysics);
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->Rope->SlackenFromHere(bOut ? Snug : 2.f);
	if (A < 1.f) { return; }
	OverFor = -1.f;
	++Overs;
	Who->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3: %s"), bOut ? TEXT("out on the road again") : TEXT("over the edge"));
}

void ATDMissionUnder::TickBoards(ATDCharacter* Who, float DeltaSeconds)
{
	APlayerController* PC = Cast<APlayerController>(Who->GetController());
	if (StuckFor > 0.f && (StuckFor -= DeltaSeconds) <= 0.f && PC != nullptr) { PC->SetIgnoreMoveInput(false); }
	const FVector At = Who->GetActorLocation();
	const FVector Feet = At - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	if (LastStep < EStep::Below || Who->Rope->IsClippedIn() || !Who->GetCharacterMovement()->IsMovingOnGround() || FMath::Abs(Feet.Z - BoardsAt.Z) > 40.0) { return; }
	const FVector Local = FRotator(0.0, BoardsYaw, 0.0).UnrotateVector(Feet - BoardsAt) / 100.0;
	Walked = FMath::Max(Walked, Local.X);
	if (FVector::Dist2D(At, StepWas) < Stride) { return; }
	StepWas = At;
	if (FMath::Abs(Local.Y) > 1.15 || !Boards.Step(Local.X, Local.Y)) { return; }
	++Through;
	const int32 Board = Boards.BoardAt(Local.X);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3: board %d gives, %.2f m along, %.2f across"), Board, Local.X, Local.Y);
	if (const FIntPoint* Where = WhichBoard.Find(Board))
	{
		FTransform Gone = BoardAt(Board);
		if (BoardHole != nullptr)
		{
			AStaticMeshActor* Broken = GetWorld()->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), Gone.GetLocation(), FRotator(0.0, BoardsYaw + (Local.Y < 0.0 ? 180.0 : 0.0), 0.0));
			if (Broken != nullptr)
			{
				Broken->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
				Broken->GetStaticMeshComponent()->SetStaticMesh(BoardHole);
				Broken->SetActorEnableCollision(false);
			}
		}
		Gone.SetScale3D(FVector(0.001));
		Laid[Where->X]->UpdateInstanceTransform(Where->Y, Gone, true, true);
	}
	Sound(TEXT("Court/S_TD_Wood_Bang"), Feet, 1.f, 0.85f);
	Sound(TEXT("Cut/S_TD_Cut_Cracks"), Feet, 1.f, 0.8f);
	StuckFor = Stuck;
	Who->GetCharacterMovement()->StopMovementImmediately();
	if (PC != nullptr)
	{
		PC->SetIgnoreMoveInput(true);
		PC->SetControlRotation(PC->GetControlRotation() + FRotator(-22.0, 0.0, Local.Y < 0.0 ? -4.0 : 4.0));
	}
}

void ATDMissionUnder::TickHer(const ATDCharacter* Who, float DeltaSeconds)
{
	if (Priya == nullptr) { bDown = bDown || bComes; return; }
	if (!bComes || bDown) { return; }
	// she comes down behind him, when he does not look
	ComesFor += DeltaSeconds;
	const FVector To = HerFoot - Who->GetPawnViewLocation();
	const bool bLooks = (To.GetSafeNormal2D() | Who->GetControlRotation().Vector().GetSafeNormal2D()) > 0.35;
	if (ComesFor < 6.f || (bLooks && ComesFor < 18.f)) { return; }
	bDown = true;
	Priya->Stay();
	Priya->SetActorLocation(HerFoot + FVector(0.0, 0.0, 90.0));
	Shown(Priya, true);
	Priya->Follow(TFunction<double(const FVector&)>());
	if (UCapsuleComponent* Body = Priya->FindComponentByClass<UCapsuleComponent>()) { Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore); }      // the boards are narrow
	Sound(TEXT("S_TD_RopeCreak_02"), HerFoot + FVector(0.0, 0.0, 150.0), 0.9f);
	Sound(TEXT("Footsteps/S_TD_Step_Walk_03"), HerFoot, 1.f, 0.8f);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3: she is down"));
}

// The shaft's own walls and loose blocks run through both ends of the old street. They belong to the court's level, which streams in and is never changed: so they go here.
void ATDMissionUnder::PitAway()
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		TInlineComponentArray<UStaticMeshComponent*> Shapes(*It);
		for (UStaticMeshComponent* C : Shapes)
		{
			const FString Name = GetNameSafe(C->GetStaticMesh());
			if (Name.StartsWith(TEXT("SM_Hole_Wall_D")) && C->IsVisible())
			{
				C->SetVisibility(false);
				C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				++PitGone;
			}
			else if (UInstancedStaticMeshComponent* Many = Name.StartsWith(TEXT("SM_Hole_Rock_")) ? Cast<UInstancedStaticMeshComponent>(C) : nullptr)
			{
				TArray<int32> Low;
				FTransform At;
				for (int32 I = 0; I < Many->GetInstanceCount(); ++I) { if (Many->GetInstanceTransform(I, At, true) && At.GetLocation().Z < BoardsAt.Z + 1100.0) { Low.Add(I); } }
				if (Low.Num() == 0) { continue; }
				Many->RemoveInstances(Low);
				PitGone += Low.Num();
			}
		}
	}
}

// ------------------------------------------------------------------ every frame
void ATDMissionUnder::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ATDCharacter* Who = PC != nullptr ? Cast<ATDCharacter>(PC->GetPawn()) : nullptr;
	if (Who == nullptr || Who->Rope == nullptr) { return; }
	BindTo(Who);
	const FVector At = Who->GetActorLocation();
	const FVector Feet = At - FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const bool bRope = Who->Rope->IsClippedIn();
	const bool bStands = bRope ? !Who->Rope->IsWeighted() : Who->GetCharacterMovement()->IsMovingOnGround();
	if (bRope != bWasClipped)
	{
		bWasClipped = bRope;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3: %s, %.1f m under the road"), bRope ? TEXT("clipped in") : TEXT("off the rope"), (OpenAt.Z - Feet.Z) / 100.0);
	}

	A23::Input In;
	In.bAtCrack = FVector::Dist2D(At, OpenAt) < 300.0;
	In.Stones = Stones;
	In.Rope = RopeTaken;
	In.Anchors = &Ties;
	In.bBeamHit = bBeamHit;
	In.bBeamGone = bBeamGone;
	In.bCarRolled = bCarRolled;
	In.Open = Opened;
	In.bClipped = bRope;
	In.bOnRope = bRope && Who->Rope->IsWeighted() && FVector::Dist2D(At, OpenAt) < 400.0;
	In.Depth = FMath::Max(0.0, (OpenAt.Z - Feet.Z) / 100.0);
	In.bWiped = bWiped;
	In.bFeet = bStands && FMath::Abs(Feet.Z - BoardsAt.Z) < 60.0;
	In.bOff = In.bFeet && !bRope;
	In.Through = Through;
	In.Walked = Walked;
	In.bHerDown = bDown;
	In.bLamp = bLamp;
	for (int32 I = 0; I < A23::Signs; ++I) { In.bRead[I] = bRead[I]; }
	In.bSpoken = Who->Radio != nullptr && Who->Radio->IsTalking();
	const FString Toast = Who->Interaction != nullptr ? Who->Interaction->GetToast().ToString() : FString();
	In.bBusy = (Who->Talk != nullptr && Who->Talk->IsTalking()) || (Who->Interaction != nullptr && Who->Interaction->IsHoldingInteract()) || (!Toast.IsEmpty() && Toast != LastPrompt);
	const std::vector<A23::Cue> Cues = Logic.Tick(DeltaSeconds, In);
	if (Logic.GetStep() != LastStep || !bStarted)
	{
		bStarted = true;
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3 step: %s; stones %d, rope %d, tied %d of which %d hold, %d slabs down, through %d times"), UTF8_TO_TCHAR(A23::StepName(LastStep)), Stones, RopeTaken, Ties.Tied(), Ties.Proven(), Opened, Through);
		if (LastStep == EStep::Down && Priya != nullptr && !bComes) { Priya->GoTo(HerEdge); }
	}
	for (const A23::Cue& Cue : Cues) { Act(Cue, Who); }
	// up there the rope goes with him, so that a step over the edge is a step and no fall
	if (bRope && bStands && OverFor < 0.f && At.Z > OpenAt.Z && FVector::Dist(At, AnchorAt) < 420.0) { Who->Rope->SlackenFromHere(Snug); }
	// down here there is no town that lights the clouds: his eyes open further
	if (const bool bDeep = Who->GetActorLocation().Z < BoardsAt.Z + 600.0; bDeep != bDarkEye && Who->HeadLamp != nullptr)
	{
		bDarkEye = bDeep;
		Who->HeadLamp->SetDarkestExposure(bDeep ? -1.2f : 0.5f);
	}
	if ((PitIn -= DeltaSeconds) <= 0.f)
	{
		const int32 Was = PitGone;
		PitAway();
		PitIn = PitGone > 0 && PitGone == Was ? 1.0e9f : 2.f;
		if (PitGone != Was) { UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3: %d pieces of the pit out of the old street"), PitGone); }
	}
	TickOver(Who, DeltaSeconds);
	OpenSpots(Who);
	TickFalling(DeltaSeconds);
	TickBoards(Who, DeltaSeconds);
	TickHer(Who, DeltaSeconds);
	if (HomeIn > 0.f && (HomeIn -= DeltaSeconds) <= 0.f)
	{
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>())
		{
			if (bAuto && bQuits) { UE_LOG(LogTemp, Display, TEXT("[TD m23] auto: does not go on to the next mission")); }
			else if (!Game->MissionDone(TEXT("M23"), 0.f)) { Game->TD_End(); }
		}
	}
	if (bAuto) { TickAuto(DeltaSeconds, Who); }
}

void ATDMissionUnder::Act(const A23::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A23::CueKind::Radio:
	case A23::CueKind::Say:
		if (Who->Radio != nullptr)
		{
			const bool bAloud = Cue.Kind == A23::CueKind::Say;
			const bool bOk = bAloud ? Who->Radio->SayAloud(FName(*Text)) : Who->Radio->Say(FName(*Text));
			UE_LOG(LogTemp, Display, TEXT("[TD mission] %s %s%s"), bAloud ? TEXT("aloud") : TEXT("radio"), *Text, bOk ? TEXT("") : TEXT(": not in the line table"));
		}
		break;
	case A23::CueKind::Prompt:
		LastPrompt = IsUsingPad() && !Cue.PadText.empty() ? FString(UTF8_TO_TCHAR(Cue.PadText.c_str())) : Text;
		if (Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(LastPrompt), 7.f); }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] prompt: %s"), *LastPrompt);
		break;
	case A23::CueKind::Touch:
		Sound(TEXT("Bus/S_TD_Rock_Knock_04"), OpenAt - FVector(0.0, 0.0, 90.0), 0.7f, 1.3f);
		break;
	case A23::CueKind::Land:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3: %s lands"), Cue.Number < 0.5 ? TEXT("the stone") : TEXT("a slab"));
		if (Cue.Number < 0.5) { Sound(TEXT("Cut/S_TD_Cut_Knock_Wood"), BoardsAt, 1.f, 0.75f); }
		else
		{
			Sound(TEXT("Court/S_TD_Wood_Bang"), BoardsAt, 1.f, 0.6f);
			Sound(TEXT("Ambience/S_TD_Rockfall_01"), BoardsAt, 1.f, 0.8f);
		}
		break;
	case A23::CueKind::Come:
		bComes = true;
		Shown(Priya, false);
		break;
	case A23::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 2.3 done; through %d times, the beam %s"), Through, bWiped ? TEXT("read") : TEXT("not read"));
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(TEXT("LowBankRow")); }
		if (APlayerController* PC = Cast<APlayerController>(Who->GetController()))
		{
			if (PC->PlayerCameraManager != nullptr) { PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 2.6f, FLinearColor::Black, true, true); }
			PC->SetIgnoreMoveInput(true);
		}
		HomeIn = 3.4f;
		break;
	}
}

// ------------------------------------------------------------------ TD_M23
void ATDMissionUnder::Command(const TArray<FString>& Args)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Args.Num() == 0 || Args[0] == TEXT("step"))
	{
		UE_LOG(LogTemp, Display, TEXT("[TD m23] step %s; stones %d, rope %d, tied %d, hold %d, slabs %d, along %.1f m"), UTF8_TO_TCHAR(A23::StepName(Logic.GetStep())), Stones, RopeTaken, Ties.Tied(), Ties.Proven(), Opened, Walked);
		return;
	}
	if (Args[0] == TEXT("goto") && Args.Num() > 1 && Who != nullptr)
	{
		const EStep To = A23::StepFromName(TCHAR_TO_UTF8(*Args[1]));
		if (To == EStep::Done) { UE_LOG(LogTemp, Display, TEXT("[TD m23] no step called %s"), *Args[1]); return; }
		if (Who->Rope->IsClippedIn()) { Who->Rope->ClipOut(); }
		const double Half = Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		if (To > EStep::Stone) { RopeTaken = 1; }
		if (To > EStep::Anchor)
		{
			for (const int32 I : {Post, CarTie})
			{
				Ties.HitIt(I);
				Ties.Tie(I);
				Ties.Chock(I);
				Ties.TryIt(I);
				if (TieRopes.IsValidIndex(I)) { Shown(TieRopes[I], true); }
			}
			Shown(Brick, true);
		}
		if (To > EStep::Open)
		{
			Opened = A23::Slabs;
			for (AActor* It : SlabThings) { Shown(It, false); }
			Shown(BeamEnd, false);
		}
		const FVector Feet = To > EStep::Down ? OnBoards(0.0, 0.0) : OpenAt + FVector(Way.Num() > 0 ? Way[0] - OpenAt : FVector(200.0, 0.0, 0.0)).GetSafeNormal2D() * 190.0 + FVector(0.0, 0.0, 30.0);
		Who->GetCharacterMovement()->StopMovementImmediately();
		Who->SetActorLocation(Feet + FVector(0.0, 0.0, Half + 8.0), false, nullptr, ETeleportType::TeleportPhysics);
		if (To > EStep::Below) { bComes = true; ComesFor = 100.f; }
		for (const A23::Cue& Cue : Logic.GoTo(To)) { Act(Cue, Who); }
		LastStep = Logic.GetStep();
		if (To == EStep::Down && ClipSpot != nullptr) { HandleSpot(ClipSpot); }
		return;
	}
	if (Args[0] == TEXT("auto"))
	{
		bAuto = true;
		bQuits = Args.Contains(TEXT("quit"));
		bAutoShort = Args.Contains(TEXT("short"));
		const int32 From = Args.IndexOfByKey(TEXT("from"));
		AutoStage = Args.IsValidIndex(From + 1) && From != INDEX_NONE ? FCString::Atoi(*Args[From + 1]) : 0;
		AutoWait = 1.f;
		AutoClock = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD m23] auto from stage %d"), AutoStage);
	}
}

void ATDMissionUnder::AutoShot(const TCHAR* What)
{
	++AutoShots;
	UE_LOG(LogTemp, Display, TEXT("[TD m23] shot %d: %s"), AutoShots, What);
	FScreenshotRequest::RequestScreenshot(TEXT("TD_Shot"), true, true);
}

void ATDMissionUnder::AutoLook(ATDCharacter* Who, const FVector& At) const
{
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation((At - Who->GetPawnViewLocation()).Rotation()); }
}

// The whole mission by itself, through the functions the keys use.
void ATDMissionUnder::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	AutoWait -= DeltaSeconds;
	AutoClock += DeltaSeconds;
	if (AutoWait > 0.f || Who->Interaction == nullptr) { return; }
	const auto Until = [this](bool bThere, float Longest)
	{
		if (!bThere && AutoClock < Longest) { AutoWait = 0.2f; return false; }
		if (!bThere) { UE_LOG(LogTemp, Display, TEXT("[TD m23] auto: NOT there after %.0f s, step %s"), Longest, UTF8_TO_TCHAR(A23::StepName(LastStep))); }
		return true;
	};
	const auto Use = [this, Who](AActor* Target, const TCHAR* What)
	{
		const bool bSeen = Target != nullptr && Who->Interaction->GetFocus() == Target;
		const FString Why = bSeen ? FString() : TEXT(": ") + Who->Interaction->WhyNot(Target);
		const bool bOk = Target != nullptr && Who->Interaction->StartInteractOn(Target, true);
		UE_LOG(LogTemp, Display, TEXT("[TD m23] auto: %s: %s, the prompt %s%s"), What, bOk ? TEXT("begun") : TEXT("refused"), bSeen ? TEXT("was up") : TEXT("was NOT up"), *Why);
	};
	const auto WalkTo = [this, Who, DeltaSeconds](const FVector& To, double Near, float Longest)
	{
		const FVector Here = Who->GetActorLocation();
		const double Left = FVector::Dist2D(Here, To);
		if (Left < Near) { return true; }
		if (!To.Equals(AutoGoal, 1.0)) { AutoGoal = To; AutoBest = Left + 10.0; AutoStill = 0.f; }
		AutoStill = Left < AutoBest - 4.0 ? 0.f : AutoStill + DeltaSeconds;
		AutoBest = FMath::Min(AutoBest, Left);
		if (AutoStill > 1.2f) { Who->Jump(); AutoStill = 0.f; }
		if (AutoClock > Longest)
		{
			FHitResult Hit;
			const FCollisionQueryParams Params(SCENE_QUERY_STAT(TDAutoFeet23), false, Who);
			const FVector Step(0.0, 0.0, 4.0);
			GetWorld()->SweepSingleByChannel(Hit, Here + Step, Here + (To - Here).GetSafeNormal2D() * 40.0 + Step, FQuat::Identity, ECC_Pawn, Who->GetCapsuleComponent()->GetCollisionShape(), Params);
			UE_LOG(LogTemp, Display, TEXT("[TD m23] feet: STUCK at %s, %.0f cm from %s, held by %s at %s"), *Here.ToCompactString(), Left, *To.ToCompactString(), Hit.GetActor() != nullptr ? *Hit.GetActor()->GetActorNameOrLabel() : TEXT("nothing"), *Hit.ImpactPoint.ToCompactString());
			AutoShot(TEXT("stuck"));
			Who->SetActorLocation(To + FVector(0.0, 0.0, Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 10.0), false, nullptr, ETeleportType::TeleportPhysics);
			return true;
		}
		AutoLook(Who, FVector(To.X, To.Y, Who->GetPawnViewLocation().Z - 12.0));
		Who->AddMovementInput((To - Here).GetSafeNormal2D(), 1.f);
		return false;
	};
	const auto Go = [&](const AActor* To, double Stand)
	{
		if (To == nullptr) { return true; }
		const FVector Aim = To->GetActorLocation();
		return WalkTo(Aim + (Who->GetActorLocation() - Aim).GetSafeNormal2D() * (Stand - 15.0), 25.0, 14.f);
	};
	const auto Eyes = [&](const AActor* To) { if (To != nullptr) { AutoLook(Who, To->GetActorLocation()); } };
	// the Nth of his ways; true once he has come to its end
	const auto Along = [&](int32 Which)
	{
		int32 I = 0;
		for (int32 N = 0; N < Which && I < Way.Num(); ++I) { N += Way[I].IsZero() ? 1 : 0; }
		I += AutoPlace;
		if (!Way.IsValidIndex(I) || Way[I].IsZero()) { AutoPlace = 0; return true; }
		if (WalkTo(Way[I], 55.0, 16.f)) { ++AutoPlace; AutoClock = 0.f; }
		return false;
	};
	ATDRopeTestHarness* Harness = nullptr;
	for (TActorIterator<ATDRopeTestHarness> It(GetWorld()); It; ++It) { Harness = *It; break; }
	const bool bRope = Who->Rope->IsClippedIn();
	const double Depth = (OpenAt.Z - Who->GetActorLocation().Z + Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) / 100.0;
	const bool bHands = Who->Interaction->IsHoldingInteract();
	// goes to a spot and uses it until it has done what it is for
	const auto Do = [&](ATDMissionSpot* S, bool bDone, const TCHAR* What, float Then, bool bWalk = true)
	{
		if (bDone) { AutoNext(Then); return; }
		if (bHands) { AutoWait = 0.2f; return; }
		if (AutoClock > 26.f) { UE_LOG(LogTemp, Display, TEXT("[TD m23] auto: %s: NOT done after %.0f s"), What, AutoClock); AutoNext(0.1f); return; }
		if (bWalk && !Go(S, 105.0)) { return; }
		Eyes(S);
		if (S != nullptr && S->bEnabled) { Use(S, What); }
		AutoWait = 1.f;
	};
	const auto Tie = [&](int32 I) { return TieSpots.IsValidIndex(I) ? TieSpots[I].Get() : nullptr; };
	using ETied = K23::Set::State;
	switch (AutoStage)
	{
	case 0: AutoShot(TEXT("the morning")); AutoNext(1.f); break;
	case 1: if (Along(0)) { AutoLook(Who, OpenAt); AutoNext(1.f); } break;
	case 2: AutoShot(TEXT("the crack breathes")); AutoNext(0.5f); break;
	case 3: if (Until(LastStep >= EStep::Stone, 40.f)) { AutoNext(4.f); } break;
	case 4: Do(StoneSpot, Stones > 0, TEXT("a stone"), 0.4f); break;
	case 5: AutoLook(Who, OpenAt); if (Until(Logic.GetLanded() > 0, 8.f)) { AutoNext(14.f); } break;
	case 6: if (Along(1)) { AutoNext(0.4f); } break;
	case 7: AutoShot(TEXT("three ropes")); AutoNext(0.5f); break;
	case 8: Do(RopeSpots.IsValidIndex(1) ? RopeSpots[bAutoShort ? 0 : 1].Get() : nullptr, RopeTaken == (bAutoShort ? 0 : 1), bAutoShort ? TEXT("twenty metres, too short") : TEXT("thirty metres"), 1.f); break;
	case 9: if (Until(LastStep >= EStep::Anchor, 40.f)) { AutoNext(1.f); } break;
	case 10: if (Along(2)) { AutoNext(0.4f); } break;
	case 11: Do(Tie(Black), Ties.Get(Black) == ETied::Gone, TEXT("the beam"), 1.f); if (Ties.Get(Black) == ETied::Tied && !bHands && AutoPlace == 0) { AutoPlace = 1; AutoShot(TEXT("the beam looks good")); } break;
	case 12: AutoShot(TEXT("the beam was not")); AutoNext(0.5f); break;
	case 13: if (Along(3)) { AutoNext(0.4f); } break;
	case 14: Do(Tie(Post), Ties.Get(Post) == ETied::Proven, TEXT("the lamp post"), 1.f); break;
	case 15: if (Along(4)) { AutoNext(0.4f); } break;
	case 16: Do(Tie(CarTie), bCarRolled, TEXT("the car"), 1.2f); break;
	case 17: Do(BrickSpot, Ties.IsChocked(CarTie), TEXT("a brick"), 1.f); break;
	case 18: Do(Tie(CarTie), Ties.Get(CarTie) == ETied::Proven, TEXT("the car, once more"), 1.f); break;
	case 19: if (Until(LastStep >= EStep::Open, 30.f)) { AutoNext(0.5f); } break;
	case 20: if (Along(5)) { AutoLook(Who, OpenAt); AutoNext(1.f); } break;
	case 21: AutoShot(TEXT("two that hold")); AutoNext(0.5f); break;
	case 22: Do(SlabSpots.IsValidIndex(0) ? SlabSpots[0].Get() : nullptr, Opened > 0, TEXT("the first slab"), 5.f, false); break;
	case 23: AutoLook(Who, OpenAt); AutoNext(1.f); break;
	case 24: AutoShot(TEXT("the road is open")); AutoNext(6.f); break;
	case 25: Do(ClipSpot, bRope, TEXT("clip in"), 1.f, false); break;
	case 26: case 28: case 30: if (Along(6 + (AutoStage - 26) / 2)) { AutoNext(0.4f); } break;
	case 27: case 29: case 31:
	{
		const int32 I = 1 + (AutoStage - 27) / 2;
		Do(SlabSpots.IsValidIndex(I) ? SlabSpots[I].Get() : nullptr, Opened > I, TEXT("another slab"), 2.4f, false);
		break;
	}
	case 32: if (Along(9)) { AutoLook(Who, OpenAt - FVector(0.0, 0.0, 200.0)); AutoNext(1.f); } break;
	case 33: AutoShot(TEXT("down there")); if (Until(LastStep >= EStep::Down, 30.f)) { AutoNext(1.f); } break;
	case 34:
		// over the edge, out on the road again, and over it for good
		if (OverFor >= 0.f || bHands) { AutoWait = 0.3f; break; }
		if (Overs >= 3) { AutoNext(1.5f); break; }
		if (AutoClock > 40.f) { UE_LOG(LogTemp, Display, TEXT("[TD m23] auto: the edge: NOT done, %d of 3"), Overs); AutoNext(0.1f); break; }
		Eyes(ClipSpot);
		if (ClipSpot != nullptr && ClipSpot->bEnabled) { Use(ClipSpot, Who->Rope->IsWeighted() ? TEXT("out again") : TEXT("over the edge")); }
		AutoWait = 1.f;
		break;
	case 35: AutoLook(Who, OpenAt - FVector(0.0, 0.0, 380.0)); if (Harness != nullptr) { Harness->ScriptRope(TEXT("down"), 0.35f); } if (Depth > 4.2 || AutoClock > 40.f) { AutoNext(1.5f); } else { AutoWait = 0.4f; } break;
	case 36: if (WipeSpot != nullptr) { AutoLook(Who, WipeSpot->GetActorLocation()); } AutoNext(1.f); break;
	case 37: AutoShot(TEXT("mud on a beam")); AutoNext(0.5f); break;
	case 38: Do(WipeSpot, bWiped, TEXT("wipe it"), 1.5f, false); break;
	case 39:
		if (AutoPlace == 0) { ++AutoPlace; if (WipeSpot != nullptr) { AutoLook(Who, WipeSpot->GetActorLocation()); } AutoWait = 0.8f; break; }
		AutoShot(TEXT("1891"));
		AutoNext(9.f);
		break;
	case 40: if (Harness != nullptr) { Harness->ScriptRope(TEXT("down"), 0.4f); } if (Depth > 9.0 || AutoClock > 60.f) { AutoNext(1.f); } else { AutoWait = 0.4f; } break;
	case 41: AutoLook(Who, OnBoards(9.0, -1.0) + FVector(0.0, 0.0, 200.0)); AutoNext(1.f); break;
	case 42: AutoShot(TEXT("nothing round him")); AutoNext(0.3f); break;
	case 43:
		if (bAutoShort && RopeTaken == 0 && AutoClock > 30.f) { AutoShot(TEXT("the knot")); AutoNext(2.f); AutoStage = 70; break; }
		if (Harness != nullptr) { Harness->ScriptRope(TEXT("down"), 0.4f); } if (!Who->Rope->IsWeighted() || AutoClock > 90.f) { AutoNext(1.f); } else { AutoWait = 0.4f; }
		break;
	case 44: if (Harness != nullptr) { Harness->ScriptRope(TEXT("down"), 1.6f); } AutoNext(2.f); break;
	case 45: if (bRope && Harness != nullptr) { Harness->ScriptRope(TEXT("out"), 0.f); } AutoNext(1.f); break;
	case 46: if (Until(LastStep >= EStep::Below, 12.f)) { AutoLook(Who, OnBoards(8.0, 0.0)); AutoNext(2.f); } break;
	case 47: AutoShot(TEXT("a pavement")); AutoNext(3.f); break;
	case 48:
	{
		// beside the nails, until one gives
		const double Next = (AutoPlace + 1) * 0.5;
		if (Through > 0 || AutoPlace > 9) { AutoNext(0.4f); break; }
		if (WalkTo(OnBoards(Next, 0.45), 24.0, 4.f)) { ++AutoPlace; AutoClock = 0.f; }
		break;
	}
	case 49: AutoShot(TEXT("through")); AutoNext(3.f); break;
	case 50: if (StuckFor <= 0.f && WalkTo(OnBoards(FMath::Max(Walked, 1.0), 0.0), 18.0, 5.f)) { AutoNext(0.4f); } break;
	case 51: if (WalkTo(OnBoards(6.4, 0.0), 30.0, 16.f)) { AutoLook(Who, OnBoards(12.0, 0.0)); AutoNext(1.f); } break;
	case 52: AutoShot(TEXT("where the nails are")); AutoNext(0.5f); break;
	case 53: if (Until(bDown, 30.f)) { AutoNext(1.f); } break;
	case 54: if (Priya != nullptr) { AutoLook(Who, Priya->GetActorLocation() + FVector(0.0, 0.0, 58.0)); } AutoNext(1.f); break;
	case 55: AutoShot(TEXT("she is down")); AutoNext(0.5f); break;
	case 56:
		if (AutoPlace == 0) { if (Until(LastStep >= EStep::Signs, 60.f)) { ++AutoPlace; AutoClock = 0.f; } break; }
		if (LampSpot == nullptr) { AutoNext(0.5f); break; }
		if (bLamp && AutoPlace == 1) { ++AutoPlace; AutoLook(Who, OnBoards(12.0, -0.9) + FVector(0.0, 0.0, 190.0)); AutoWait = 2.5f; break; }
		if (AutoPlace == 2) { AutoShot(TEXT("a street lamp")); AutoNext(1.f); break; }
		Do(LampSpot, false, TEXT("the lantern"), 1.f);
		break;
	case 57: case 58: case 59:
	{
		const int32 I = AutoStage - 57;
		if (bRead[I] && SignSpots.IsValidIndex(I))
		{
			if (AutoPlace == 0) { ++AutoPlace; AutoLook(Who, SignSpots[I]->GetActorLocation()); AutoWait = 0.7f; break; }
			AutoShot(TEXT("a sign, read"));
			AutoNext(2.5f);
			break;
		}
		Do(SignSpots.IsValidIndex(I) ? SignSpots[I].Get() : nullptr, bRead[I], TEXT("a sign"), 2.5f);
		break;
	}
	case 60:
		// back along the nails in the middle
		if (AutoPlace == 0) { if (WalkTo(OnBoards(8.6, 0.0), 20.0, 12.f)) { ++AutoPlace; AutoClock = 0.f; } break; }
		if (WalkTo(OnBoards(6.0, 0.0), 30.0, 12.f)) { AutoLook(Who, OnBoards(11.0, -1.6) + FVector(0.0, 0.0, 260.0)); AutoNext(1.f); }
		break;
	case 61: AutoShot(TEXT("Low Bank Row")); AutoNext(0.5f); break;
	// the rope was too short: up again to the edge, out, the longer one, and over
	case 70:
		if (Harness != nullptr) { Harness->ScriptRope(TEXT("up"), 0.5f); }
		if (Depth < 1.7 || AutoClock > 150.f) { UE_LOG(LogTemp, Display, TEXT("[TD m23] auto: up at the edge after %.0f s, %.1f m under it"), AutoClock, Depth); AutoNext(1.f); } else { AutoWait = 0.45f; }
		break;
	case 71:
		if (OverFor >= 0.f || bHands) { AutoWait = 0.3f; break; }
		if (!Who->Rope->IsWeighted() && Depth < 0.6) { AutoNext(1.f); break; }
		if (AutoClock > 30.f) { UE_LOG(LogTemp, Display, TEXT("[TD m23] auto: out of the hole: NOT done")); AutoNext(0.1f); break; }
		Eyes(ClipSpot);
		if (ClipSpot != nullptr && ClipSpot->bEnabled) { Use(ClipSpot, TEXT("out onto the road")); }
		AutoWait = 1.f;
		break;
	case 72: if (bRope && Harness != nullptr) { Harness->ScriptRope(TEXT("out"), 0.f); AutoWait = 0.6f; } else { AutoNext(1.f); } break;
	case 73: Do(RopeSpots.IsValidIndex(1) ? RopeSpots[1].Get() : nullptr, RopeTaken == 1, TEXT("thirty metres now"), 1.f); break;
	case 74: Do(ClipSpot, bRope, TEXT("clip in again"), 1.f); break;
	case 75: Overs = 2; AutoNext(0.5f); AutoStage = 34; break;
	case 62: if (Until(LastStep >= EStep::Done, 60.f)) { AutoNext(4.f); } break;
	default:
		UE_LOG(LogTemp, Display, TEXT("[TD m23] auto: finished at: %s, %d shots"), UTF8_TO_TCHAR(A23::StepName(LastStep)), AutoShots);
		bAuto = false;
		if (bQuits) { if (APlayerController* PC = Cast<APlayerController>(Who->GetController())) { PC->ConsoleCommand(TEXT("quit")); } }
		break;
	}
}
