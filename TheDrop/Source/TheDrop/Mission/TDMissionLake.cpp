// THE DROP - mission 4.3. See TDMissionLake.h.
#include "Mission/TDMissionLake.h"

#include "Animation/AnimSequence.h"
#include "Body/TDColdComponent.h"
#include "Body/TDHandsComponent.h"
#include "Body/TDNerveComponent.h"
#include "Cast/TDHumanComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Mission/TDPerson.h"
#include "Rope/TDRopeTestHarness.h"
#include "TDCharacter.h"
#include "TextureResource.h"
#include "UI/TDGameInstance.h"

namespace
{
	namespace A43 = TD::Mission::Well43;
	namespace P43 = TD::Peephole;

	FAutoConsoleCommandWithWorldAndArgs CommandM43(TEXT("TD_M43"), TEXT("Mission 4.3: TD_M43 step | goto <step> | auto [seen | shown] [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionLake> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m43] no mission 4.3 in this level"));
		}));

	constexpr int32 LitX43 = 56, LitY43 = 28;
	constexpr double Eye43 = 0.23, Hangs43 = 0.72, Hugs43 = 0.45, Steel43 = 0.203, ThinX43 = 0.55, ThinEnd43 = 1.62;      // m
	constexpr double FallsFrom43 = 11.4, FallsFor43 = 1.525;                                                                // m, s
	constexpr float Gravity43 = 9.81f;

	FString Keyed43(const FString& Text, bool bPad)
	{
		static const TCHAR* const Names[][3] = {{TEXT("{use}"), TEXT("[E]"), TEXT("(X)")}, {TEXT("{lamp}"), TEXT("[L]"), TEXT("D-pad up:")}, {TEXT("{left}"), TEXT("[A]"), TEXT("Left stick left")}, {TEXT("{right}"), TEXT("[D]"), TEXT("right")},
			{TEXT("{up}"), TEXT("[W]"), TEXT("Left stick up")}, {TEXT("{down}"), TEXT("[S]"), TEXT("down")}};
		FString Out = Text;
		for (const TCHAR* const* N : Names) { Out = Out.Replace(N[0], bPad ? N[2] : N[1]); }
		return Out;
	}
	bool IsLampOn43(const ATDCharacter* Who) { return Who->HeadLamp != nullptr && Who->HeadLamp->GetLamp().GetMode() != TD::Gear::LampMode::Off; }

	UTexture2D* NewMap43(int32 W, int32 H, TextureFilter Filter)
	{
		UTexture2D* T = UTexture2D::CreateTransient(W, H, PF_G8);
		T->SRGB = false;
		T->Filter = Filter;
		T->AddressX = T->AddressY = TA_Clamp;
		T->NeverStream = true;
		T->UpdateResource();
		return T;
	}
	void Writes43(UTexture2D* T, const TArray<uint8>& Bytes, int32 W, int32 H)
	{
		if (T == nullptr || T->GetResource() == nullptr || Bytes.Num() != W * H) { return; }
		uint8* Copy = new uint8[Bytes.Num()];
		FMemory::Memcpy(Copy, Bytes.GetData(), Bytes.Num());
		FUpdateTextureRegion2D* Region = new FUpdateTextureRegion2D(0, 0, 0, 0, W, H);
		T->UpdateTextureRegions(0, 1, Region, W, 1, Copy, [](uint8* Data, const FUpdateTextureRegion2D* R) { delete[] Data; delete R; });
	}
	double Between43(double A, double B) { return FMath::Abs(FRotator::NormalizeAxis(A - B)); }
}

ATDMissionLake::ATDMissionLake()
{
	Number = TEXT("4.3");
	Short = TEXT("m43");
	Id = TEXT("M43");
	Sounds = TEXT("Lake43");
	Pupils = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Pupils"));
	Pupils->bUnbound = true;
	Pupils->Priority = 60.f;
	EyeLight = CreateDefaultSubobject<USpotLightComponent>(TEXT("EyeLight"));
	EyeLight->SetVisibility(false);
	EyeLight->SetCastShadows(true);
	EyeLight->SetAttenuationRadius(900.f);
	EyeLight->SetInnerConeAngle(14.f);
	EyeLight->SetOuterConeAngle(static_cast<float>(P43::Camera::Half) + 3.f);
	EyeLight->SetSourceRadius(1.8f);
	EyeLight->SetIntensityUnits(ELightUnits::Candelas);
	EyeLight->SetLightColor(FLinearColor(0.82f, 0.92f, 1.f));
	if (RootComponent != nullptr) { Pupils->SetupAttachment(RootComponent); EyeLight->SetupAttachment(RootComponent); }
}

void ATDMissionLake::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

UStaticMeshComponent* ATDMissionLake::Piece(const TCHAR* Name, const TCHAR* Folder)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetUsingAbsoluteLocation(true);
	C->SetUsingAbsoluteRotation(true);
	C->SetUsingAbsoluteScale(true);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Props/%s/SM_%s_%s.SM_%s_%s"), Folder, Folder, Name, Folder, Name), nullptr, LOAD_NoWarn | LOAD_Quiet));
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	C->SetVisibility(false);
	return C;
}

void ATDMissionLake::BeginPlay()
{
	Super::BeginPlay();
	Sky = MakeUnique<TD::Stars::Sky>(MapSize.X, MapSize.Y, 21.0, LitX43, LitY43, 43u);
	Reader = MakeUnique<TD::Record::Reader>(Story);
	LitMap = NewMap43(LitX43, LitY43, TF_Bilinear);
	GlassMap = NewMap43(TD::Record::Glass::Wide, TD::Record::Glass::High, TF_Nearest);
	for (const TObjectPtr<AActor>& A : Lights)
	{
		TArray<UStaticMeshComponent*> Parts;
		if (A != nullptr) { A->GetComponents(Parts); }
		for (UStaticMeshComponent* M : Parts)
		{
			for (int32 I = 0; I < M->GetNumMaterials(); ++I)
			{
				UMaterialInstanceDynamic* D = M->CreateDynamicMaterialInstance(I);
				if (D == nullptr) { continue; }
				D->SetTextureParameterValue(TEXT("Lit"), LitMap);
				D->SetVectorParameterValue(TEXT("Frame"), FLinearColor(GetActorLocation()));
				LightLooks.Add(D);
				if (A == Water) { WaterLook = D; }
			}
		}
	}
	Open = Piece(TEXT("Box_Open"));
	Wheel = Piece(TEXT("Wheel"));
	Memory = Piece(TEXT("Card"));
	Push = Piece(TEXT("Button"));
	EyeMesh = Piece(TEXT("Eye"));
	EyeCable = Piece(TEXT("Cable"));
	if (const int32 I = Open->GetMaterialIndex(TEXT("Glass")); I != INDEX_NONE)
	{
		Glass = UMaterialInstanceDynamic::Create(GlassLook != nullptr ? GlassLook.Get() : Open->GetMaterial(I), this);
		Open->SetMaterial(I, Glass);
		Glass->SetTextureParameterValue(TEXT("Dots"), GlassMap);
	}
	if (const int32 I = EyeMesh->GetMaterialIndex(TEXT("Lamp")); I != INDEX_NONE) { EyeGlow = EyeMesh->CreateDynamicMaterialInstance(I); }
	for (int32 I = 0; I < 14; ++I)
	{
		static const TCHAR* const Names[] = {TEXT("Plate_A"), TEXT("Plate_B"), TEXT("Plate_C"), TEXT("Plate_D"), TEXT("Plate_E")};
		PlateMeshes.Add(Piece(Names[I % 5]));
		Plates.Add(FPlate());
	}
	DropMeshes = NewObject<UInstancedStaticMeshComponent>(this, TEXT("Drops43"));
	DropMeshes->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	if (UMaterialInterface* Wet = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Props/Lake43/M_Lake43_Drop.M_Lake43_Drop"), nullptr, LOAD_NoWarn | LOAD_Quiet)) { DropMeshes->SetMaterial(0, Wet); }
	DropMeshes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	DropMeshes->SetCastShadow(false);
	DropMeshes->SetUsingAbsoluteLocation(true);
	DropMeshes->SetUsingAbsoluteRotation(true);
	DropMeshes->SetupAttachment(RootComponent);
	DropMeshes->RegisterComponent();
	CollarsLeft = Collars.Num();
	int32 Made = 0;
	for (const UStaticMeshComponent* C : {Open.Get(), Wheel.Get(), Memory.Get(), EyeMesh.Get(), EyeCable.Get(), PlateMeshes[0].Get()}) { Made += C->GetStaticMesh() != nullptr ? 1 : 0; }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.3: Lena %s, %d looks with lights in them, water %s, %d collars, box %s, glass %s, %d of 6 things"), *GetNameSafe(Lena), LightLooks.Num(), WaterLook != nullptr ? TEXT("there") : TEXT("missing"), Collars.Num(),
		*GetNameSafe(Box), Glass != nullptr ? TEXT("there") : TEXT("missing"), Made);
}

void ATDMissionLake::Bound(ATDCharacter* Who)
{
	Logic = A43::Mission();
	In = A43::Input();
	LastStep = EStep::Float;
	Body = EBody::Swims;
	At = StartAt;
	Flow = FVector::ZeroVector;
	if (ATDRopeTestHarness* Rig = Harness()) { Rig->SetActorTickEnabled(false); }      // there is no rope here, and its keys are needed
	if (Who->Cold != nullptr) { Who->Cold->AirC = 8.f; Who->Cold->WindKmh = 0.f; }
	if (Who->Hands != nullptr) { Who->Hands->Dives(true); }
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::White); Who->HeadLamp->SetDarkestExposure(-1.4f); }
	Who->GetCharacterMovement()->StopMovementImmediately();
	Who->GetCharacterMovement()->DisableMovement();
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(FRotator(2.0, GetActorRotation().Yaw + 10.0, 0.0)); }
	EyesEV = LampEV;
	Fade(1.f, 0.f, 3.5f, false);
}

// ------------------------------------------------------------------ what he presses
void ATDMissionLake::ReadKeys(ATDCharacter* Who)
{
	Keys = FKeys();
	const bool bPress = bPressed;
	bPressed = false;
	const APlayerController* PC = Cast<APlayerController>(Who->GetController());
	float Clicks = 0.f;
	if (bAuto)
	{
		Keys = Script;
		Script.bUse = false;
	}
	else if (PC != nullptr)
	{
		const auto Is = [PC](const FKey& A, const FKey& B) { return PC->IsInputKeyDown(A) || PC->IsInputKeyDown(B) ? 1.f : 0.f; };
		const auto Stick = [PC](const FKey& A) { const float X = PC->GetInputAnalogKeyState(A); return FMath::Abs(X) > 0.2f ? X : 0.f; };
		Keys.Ahead = FMath::Clamp(Is(EKeys::W, EKeys::Up) - Is(EKeys::S, EKeys::Down) + Stick(EKeys::Gamepad_LeftY), -1.f, 1.f);
		Keys.Aside = FMath::Clamp(Is(EKeys::D, EKeys::Right) - Is(EKeys::A, EKeys::Left) + Stick(EKeys::Gamepad_LeftX), -1.f, 1.f);
		Clicks = (PC->WasInputKeyJustPressed(EKeys::MouseScrollUp) ? 1.f : 0.f) - (PC->WasInputKeyJustPressed(EKeys::MouseScrollDown) ? 1.f : 0.f);
		Keys.bUse = bPress;
		HeldFor = bDown ? HeldFor + GetWorld()->GetDeltaSeconds() : 0.f;
		Keys.bHeld = bDown && HeldFor > 0.12f;
	}
	Who->Interaction->TakeKeys();                                        // the pistol, the pack and the rope leave the keys alone
	if (!Who->Interaction->IsHoldingInteract())
	{
		TWeakObjectPtr<ATDMissionLake> Self(this);
		Who->Interaction->SetFallbackInteract([Self]() { if (!Self.IsValid()) { return false; } Self->bPressed = true; Self->bDown = true; return true; }, [Self]() { if (Self.IsValid()) { Self->bDown = false; } });
	}
	if (!bReads || DarkFor >= 0.f) { return; }
	// the box: a wheel, closer and further away, and a mark
	const double Was = Reader->At();
	if (Clicks != 0.f) { for (int32 I = 0; I < 5; ++I) { Reader->Turn(0.05, Clicks); } }
	Reader->Turn(GetWorld()->GetDeltaSeconds(), Keys.Aside);
	const bool bZoom = FMath::Abs(Keys.Ahead) > 0.5f;
	if (bZoom && !bZoomed) { Reader->Zoom(Keys.Ahead > 0.f ? 1 : -1); Sound(TEXT("Button"), Who->GetPawnViewLocation(), 0.45f, 1.1f); GlassIn = 0.f; }
	bZoomed = bZoom;
	const double Went = Reader->At() - Was;
	WheelAt += static_cast<float>(Went / Reader->Shows() * 900.0);
	if (FMath::Abs(WheelAt - LastTurn) > 14.f) { LastTurn = WheelAt; Sound(TEXT("WheelTick"), Who->GetPawnViewLocation(), 0.35f, FMath::FRandRange(0.95f, 1.05f)); }
	if (Keys.bUse && !In.bFound)
	{
		const bool bHit = Reader->Press();
		PushedFor = 0.22f;
		Sound(TEXT("Button"), Who->GetPawnViewLocation(), 0.8f);
		GlassIn = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.3: a mark at day %.1f, %.0f days on the glass: %s"), Reader->At(), Reader->Shows(), bHit ? TEXT("that is where it begins") : TEXT("no"));
	}
}

void ATDMissionLake::Rumble(float Strength, float Seconds) const
{
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC != nullptr && IsUsingPad()) { PC->PlayDynamicForceFeedback(Strength, Seconds, true, true, true, true); }
}

bool ATDMissionLake::LooksAt(const ATDCharacter* Who, const FVector& M, double Degrees) const
{
	return FVector::DotProduct((Here(M) - Who->GetPawnViewLocation()).GetSafeNormal(), Who->GetControlRotation().Vector()) > FMath::Cos(FMath::DegreesToRadians(Degrees));
}

// ------------------------------------------------------------------ where he is
void ATDMissionLake::Takes(ATDCharacter* Who, double Degrees)
{
	Body = EBody::AtPipe;
	Angle = Degrees;
	Off = FMath::Max(Hangs43, FVector2D(At.X, At.Y).Size());
	Flow = FVector::ZeroVector;
	AwayFor = 0.f;
	Sound(TEXT("Clank"), Here(Round(Angle, Steel43, 0.2)), 0.8f, FMath::FRandRange(0.95f, 1.05f));
	Rumble(0.4f, 0.12f);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.3: his hand is on it, at %.0f degrees"), Angle);
	(void)Who;
}

void ATDMissionLake::TickBody(float DeltaSeconds, ATDCharacter* Who)
{
	Bob += DeltaSeconds;
	const double Yaw = Who->GetControlRotation().Yaw - GetActorRotation().Yaw;
	const FVector Ahead = FRotator(0.0, Yaw, 0.0).Vector(), Side = FRotator(0.0, Yaw + 90.0, 0.0).Vector();
	const bool bFree = !bReads && DarkFor < 0.f && LastStep != EStep::Done;
	FVector Want = bFree ? (Ahead * Keys.Ahead + Side * Keys.Aside).GetClampedToMaxSize(1.0) : FVector::ZeroVector;
	if (Body == EBody::Swims)
	{
		const double Pull = 0.62 * (Keys.Ahead < 0.f ? 0.6 : 1.0) * (0.86 + 0.14 * FMath::Sin(Bob * 2.4));
		Flow = FMath::VInterpTo(Flow, Want * Pull, DeltaSeconds, 1.1f);
		At += Flow * DeltaSeconds;
		// both pipes are in the way, and so is the wall
		const auto Out = [this](double X, double R)
		{
			const FVector2D D(At.X - X, At.Y);
			if (const double Far = D.Size(); Far < R && Far > 1.0e-3) { At.X = X + D.X / Far * R; At.Y = D.Y / Far * R; }
		};
		Out(0.0, 0.50);
		Out(ThinX43, 0.34);
		const double Edge = FMath::Sqrt(FMath::Square((At.X - MapMiddle.X) / (0.5 * MapSize.X)) + FMath::Square((At.Y - MapMiddle.Y) / (0.5 * MapSize.Y)));
		if (Edge > 0.93) { At.X = MapMiddle.X + (At.X - MapMiddle.X) * 0.93 / Edge; At.Y = MapMiddle.Y + (At.Y - MapMiddle.Y) * 0.93 / Edge; }
		if (Want.Size() > 0.3 && (StrokeIn -= DeltaSeconds) <= 0.f)
		{
			StrokeIn = FMath::FRandRange(1.15f, 1.45f);
			Sound(*FString::Printf(TEXT("Stroke_%d"), FMath::RandRange(1, 3)), Who->GetPawnViewLocation() - Want * 90.0, 0.55f, FMath::FRandRange(0.93f, 1.07f));
			Splashes(FVector2D(At.X - Want.X * 0.5, At.Y - Want.Y * 0.5), 0.03f);
		}
		if (Keys.bUse && FVector2D(At.X, At.Y).Size() < 1.25 && bFree) { Takes(Who, FMath::RadiansToDegrees(FMath::Atan2(At.Y, At.X))); }
	}
	else
	{
		const bool bBoth = (LastStep == EStep::Kick || LastStep == EStep::Eye) && Keys.bHeld && !bShowsBox && !(LastStep == EStep::Eye && bMayShow);
		In.bHolds = LastStep == EStep::Kick && bBoth;
		Off = FMath::FInterpTo(Off, bBoth ? Hugs43 : Hangs43, static_cast<double>(DeltaSeconds), bBoth ? 6.0 : 3.0);
		const FVector Radial = Round(Angle, 1.0, 0.0), Along(-Radial.Y, Radial.X, 0.0);
		const double Fast = bBoth ? 0.16 : 0.46;
		Flow = FMath::VInterpTo(Flow, Along * FVector::DotProduct(Want, Along) * Fast, DeltaSeconds, 3.f);
		Angle += FMath::RadiansToDegrees(FVector::DotProduct(Flow, Along) * DeltaSeconds / Off);
		Angle = FRotator::NormalizeAxis(Angle);
		if (FMath::Abs(Angle) < 41.0) { Angle = Angle < 0.0 ? -41.0 : 41.0; Flow = FVector::ZeroVector; }      // the thin one
		At = Round(Angle, Off, 0.0);
		AwayFor = FVector::DotProduct(Want, Radial) > 0.7 ? AwayFor + DeltaSeconds : 0.f;
		if (AwayFor > 0.9f && LastStep < EStep::Box) { Body = EBody::Swims; }
	}
	SinkFor = FMath::Max(-1.f, SinkFor - DeltaSeconds);
	Shook = FMath::FInterpTo(Shook, bPumps && Body == EBody::AtPipe ? static_cast<float>(Lime.Shakes()) : 0.f, DeltaSeconds, 5.f);
	const double Sinks = SinkFor > 0.f ? 0.36 * FMath::Sin(PI * SinkFor / 1.7) : 0.0;
	const double Z = Eye43 + 0.020 * FMath::Sin(Bob * 1.05) + 0.009 * FMath::Sin(Bob * 1.73 + 1.0) - Sinks + 0.0022 * Shook * FMath::Sin(Bob * 91.0);
	const FVector M(At.X + 0.0018 * Shook * FMath::Sin(Bob * 77.0), At.Y + 0.0018 * Shook * FMath::Sin(Bob * 83.0 + 2.0), Z);
	Who->SetActorLocation(Here(M) - (Who->GetPawnViewLocation() - Who->GetActorLocation()), false, nullptr, ETeleportType::None);
	if (Shook > 0.2f) { Rumble(0.35f * Shook, 0.1f); }
}

// ------------------------------------------------------------------ the lights, and his eyes
void ATDMissionLake::TickLights(float DeltaSeconds, const ATDCharacter* Who)
{
	const bool bLamp = IsLampOn43(Who);
	In.bLamp = bLamp;
	if (bLamp != bLastLamp) { bLastLamp = bLamp; UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.3: lamp %s, %.0f per cent of the lights"), bLamp ? TEXT("on") : TEXT("off"), 100.0 * Sky->Share()); }
	const FVector Looks = GetActorTransform().InverseTransformVectorNoScale(Who->GetControlRotation().Vector());
	Sky->Tick(DeltaSeconds, bLamp, TD::Rope::Vec3(At.X - MapMiddle.X, At.Y - MapMiddle.Y, Eye43), TD::Rope::Vec3(Looks.X, Looks.Y, Looks.Z));
	His.Tick(DeltaSeconds, bLamp);
	In.Dark = His.Dark();
	In.Share = Sky->Share();
	In.bLooksUp = Who->GetControlRotation().GetNormalized().Pitch > 22.0;
	if (FMath::Abs(In.Share - LastShare) > 1.0e-5 || bLamp)
	{
		LastShare = In.Share;
		TArray<uint8> Bytes;
		Bytes.SetNumUninitialized(LitX43 * LitY43);
		for (int32 Y = 0; Y < LitY43; ++Y) { for (int32 X = 0; X < LitX43; ++X) { Bytes[Y * LitX43 + X] = static_cast<uint8>(FMath::Clamp(255.0 * Sky->Lit(X, Y) + 0.5, 0.0, 255.0)); } }
		Writes43(LitMap, Bytes, LitX43, LitY43);
	}
	EyesEV = FMath::FInterpTo(EyesEV, bLamp ? LampEV : FMath::Lerp(1.2f, DarkEV, static_cast<float>(His.Dark())), DeltaSeconds, bLamp ? 5.f : 2.2f);
	Pupils->Settings.bOverride_AutoExposureMinBrightness = Pupils->Settings.bOverride_AutoExposureMaxBrightness = true;
	Pupils->Settings.AutoExposureMinBrightness = Pupils->Settings.AutoExposureMaxBrightness = EyesEV;
}

// ------------------------------------------------------------------ the box
void ATDMissionLake::TickBox(float DeltaSeconds, const ATDCharacter* Who)
{
	const FVector View = Who->GetPawnViewLocation();
	if (bBoxFree && !In.bBox && Body == EBody::AtPipe && Keys.bUse)
	{
		if (const FVector There = Round(BoxAt, 0.36, 0.05); Between43(Angle, BoxAt) < 42.0 || (LooksAt(Who, There, 24.0) && FVector::Dist(At, There) < 1.0)) { In.bBox = true; Sound(TEXT("BoxTake"), Here(There), 0.9f); }
	}
	In.bTurned = bReads && TD::Record::Now(Story) - Reader->At() > 4.0;
	In.bSteps = bReads && Reader->Shows() <= 30.5 && Reader->At() - 0.5 * Reader->Shows() < 530.0;
	In.bFound = Reader->HasFound();
	In.Tried = Reader->Tried();

	const bool bWantsShow = bMayShow && Keys.bHeld && Body == EBody::AtPipe && LastStep == EStep::Eye;
	if (bWantsShow != bShowsBox) { bShowsBox = bWantsShow; Sound(TEXT("BoxTake"), View, 0.4f, 1.1f); }
	Lifts = FMath::FInterpTo(Lifts, bShowsBox ? 1.f : 0.f, DeltaSeconds, 4.f);
	ShowsFor = bShowsBox ? ShowsFor + DeltaSeconds : 0.f;
	const bool bThere = bReads || bHerBox || Lifts > 0.05f;
	Open->SetVisibility(bThere);
	Wheel->SetVisibility(bThere);
	Push->SetVisibility(bThere);
	Memory->SetVisibility(bThere && !(LastStep > EStep::Read || (LastStep == EStep::Read && !bReads)));
	Shown(Box, !bThere);
	if (!bThere) { return; }
	FVector Spot, Faces, Top = FVector::UpVector;
	if (bHerBox && Lena != nullptr)
	{
		// between the two of them, turned so that both can read it
		const FVector Ahead = FRotator(0.0, LenaYaw, 0.0).Vector();
		Spot = Here(LenaAt + Ahead * 0.33 + FVector(0.0, 0.0, 0.21));
		Faces = (0.62 * (View - Spot).GetSafeNormal() + 0.38 * (Here(LenaAt + FVector(0.0, 0.0, 0.42)) - Spot).GetSafeNormal()).GetSafeNormal();
	}
	else
	{
		const FRotator Flat(0.0, Who->GetControlRotation().Yaw, 0.0);
		const FVector Low = View + Flat.RotateVector(FVector(33.0, 0.0, -17.0 + 0.4 * FMath::Sin(Bob * 1.1f)));
		const P43::Vec3 E = Eye.At();
		const FVector ToEye = (Here(FVector(E.X, E.Y, E.Z)) - View).GetSafeNormal();
		const FVector High = View + ToEye.GetSafeNormal2D() * 42.0 + FVector(0.0, 0.0, 15.0);
		Spot = FMath::Lerp(Low, High, Lifts);
		Faces = FMath::Lerp((View - Spot).GetSafeNormal(), (Here(FVector(E.X, E.Y, E.Z)) - Spot).GetSafeNormal(), Lifts).GetSafeNormal();
	}
	const FRotator Turn = FRotationMatrix::MakeFromZX(Faces, Top).Rotator();
	Open->SetWorldLocationAndRotation(Spot, Turn, false, nullptr, ETeleportType::TeleportPhysics);
	// the wheel, the button and the card have places of their own in it, and the wheel and the button move
	const FTransform In43(Turn, Spot);
	PushedFor = FMath::Max(0.f, PushedFor - DeltaSeconds);
	Wheel->SetWorldLocationAndRotation(In43.TransformPosition(FVector(1.20, 7.55, -0.20)), In43.GetRotation() * FQuat(FVector(0.0, 0.0, 1.0), FMath::DegreesToRadians(static_cast<double>(WheelAt))), false, nullptr, ETeleportType::TeleportPhysics);
	Push->SetWorldLocationAndRotation(In43.TransformPosition(FVector(-2.70, 6.50, PushedFor > 0.f ? -0.15 : 0.0)), Turn, false, nullptr, ETeleportType::TeleportPhysics);
	Memory->SetWorldLocationAndRotation(In43.TransformPosition(FVector(-4.60, -1.40, -0.50)), Turn, false, nullptr, ETeleportType::TeleportPhysics);
	if ((GlassIn -= DeltaSeconds) <= 0.f)
	{
		GlassIn = 0.07f;
		Dots.Clear();
		Reader->Show(Dots);
		constexpr int32 W = TD::Record::Glass::Wide, H = TD::Record::Glass::High;
		TArray<uint8> Bytes;
		Bytes.SetNumUninitialized(W * H);
		for (int32 Y = 0; Y < H; ++Y) { for (int32 X = 0; X < W; ++X) { Bytes[Y * W + X] = Dots.Is(X, Y) ? 255 : 0; } }
		Writes43(GlassMap, Bytes, W, H);
	}
}

// ------------------------------------------------------------------ his hands
void ATDMissionLake::TickHands(const ATDCharacter* Who)
{
	if (Who->Hands == nullptr) { return; }
	UTDHandsComponent::FTask Left, Right;
	const FVector View = Who->GetPawnViewLocation();
	const FRotator Flat(0.0, Who->GetControlRotation().Yaw, 0.0);
	if ((bReads || Lifts > 0.05f) && Open->GetStaticMesh() != nullptr)
	{
		const FTransform T = Open->GetComponentTransform();
		Left.bOn = Right.bOn = true;
		Left.At = T.TransformPosition(FVector(-5.0, -11.5, -2.0));
		Right.At = T.TransformPosition(FVector(-5.0, 11.5, -2.0));
		Left.Loose = Right.Loose = 0.45f;
	}
	else if (Body == EBody::AtPipe)
	{
		// one hand on the steel, or both arms round it
		const bool bBoth = Off < 0.60;
		const double Side = Flat.RotateVector(FVector::RightVector) | GetActorTransform().TransformVectorNoScale(FVector(-FMath::Sin(FMath::DegreesToRadians(Angle)), FMath::Cos(FMath::DegreesToRadians(Angle)), 0.0));
		const double Hand = Side > 0.0 ? 1.0 : -1.0;
		const double Wide = bBoth ? 96.0 : 34.0;
		Left.bOn = true;
		Left.At = Here(Round(Angle - Hand * Wide, Steel43 + 0.035, bBoth ? 0.30 : 0.22));
		Left.Loose = 0.3f;
		if (bBoth)
		{
			Right.bOn = true;
			Right.At = Here(Round(Angle + Hand * Wide, Steel43 + 0.035, 0.16));
			Right.Loose = 0.3f;
		}
	}
	(void)View;
	Who->Hands->Tasks[0] = Left;
	Who->Hands->Tasks[1] = Right;
}

// ------------------------------------------------------------------ Lena
void ATDMissionLake::Dresses()
{
	if (bDressed || Lena == nullptr || Lena->GetHuman() == nullptr || !Lena->GetHuman()->IsDressed()) { return; }
	bDressed = true;
	const auto Cloth = [](const TCHAR* Name) { return LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Characters/Lena/Kit/%s.%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet); };
	const auto Thing = [](const TCHAR* Of, const TCHAR* Name) { return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/TheDrop/Props/%s/SM_%s_%s.SM_%s_%s"), Of, Of, Name, Of, Name), nullptr, LOAD_NoWarn | LOAD_Quiet); };
	UTDHumanComponent* Her = Lena->GetHuman();
	Her->Also(TEXT("DiveFins"), Cloth(TEXT("SKM_Lena_Fins")));
	Her->Also(TEXT("DiveLoop"), Cloth(TEXT("SKM_Lena_LoopDown")));
	Her->Hang(TEXT("DiveHelmet"), Thing(TEXT("Sump42"), TEXT("Dive_Helmet")), TEXT("head"));
	Her->Hang(TEXT("DiveBottle"), Thing(TEXT("Supplies41"), TEXT("Small")), TEXT("spine_03"), FTransform(FRotator(2.52, 9.28, 180.0), FVector(-16.04, -3.19, -17.35)));
}

void ATDMissionLake::Poses(UAnimSequence* Loop, float Rate)
{
	if (Lena == nullptr || Loop == nullptr || Posed.Get() == Loop || Lena->GetHuman() == nullptr) { return; }
	Posed = Loop;
	Lena->GetHuman()->Play(Loop, Rate, 0.9f, FMath::FRand());
}

void ATDMissionLake::Places(const FVector& Chest, double Yaw, float Speed)
{
	const float Share = Speed > 0.f && Lena != nullptr && !Lena->IsHidden() ? 1.f - FMath::Exp(-Speed * GetWorld()->GetDeltaSeconds()) : 1.f;
	LenaAt = FMath::Lerp(LenaAt, Chest, Share);
	LenaYaw = FRotator::NormalizeAxis(LenaYaw + FRotator::NormalizeAxis(Yaw - LenaYaw) * Share);
	const FQuat Q = GetActorQuat() * FRotator(0.0, LenaYaw, 0.0).Quaternion();
	// a person's loops lie 90 cm under the middle of the actor; those of the water have their origin in her chest
	if (Lena != nullptr) { Lena->SetActorLocationAndRotation(Here(LenaAt) + FVector(0.0, 0.0, 90.0), Q, false, nullptr, ETeleportType::TeleportPhysics); }
}

void ATDMissionLake::TickLena(float DeltaSeconds, const ATDCharacter* Who)
{
	Dresses();
	if (Lena == nullptr) { return; }
	const FVector Mine(At.X, At.Y, 0.0);
	const double Lap = -0.10 + 0.018 * FMath::Sin(Bob * 1.05 + 0.8);
	const auto Yaws = [](const FVector& From, const FVector& To) { return (To - From).Rotation().Yaw; };
	const bool bFirst = Lena->IsHidden();
	(void)DeltaSeconds;
	(void)Who;
	switch (LastStep)
	{
	case EStep::Float:
	case EStep::Stars:
	{
		const FVector Chest = StartAt + FVector(1.25, 0.85, Lap);
		Places(FVector(Chest.X, Chest.Y, Lap), Yaws(Chest, Mine), bFirst ? 0.f : 1.4f);
		Poses(Floats);
		break;
	}
	case EStep::Dark:
	{
		// beside him, and a little behind: he is the one who has to find it
		const FVector To = (-Mine).GetSafeNormal2D(), Side(-To.Y, To.X, 0.0);
		const double Near = FMath::Clamp((Mine.Size2D() - 1.0) / 3.0, 0.0, 1.0);
		const FVector Chest = Mine + Side * 1.35 - To * (0.4 + 0.5 * Near);
		const bool bGoes = Flow.Size2D() > 0.12;
		Places(FVector(Chest.X, Chest.Y, bGoes ? -0.08 : Lap), bGoes ? To.Rotation().Yaw : Yaws(Chest, FVector::ZeroVector), 0.9f);
		Poses(bGoes && Backs != nullptr ? Backs : Floats);
		break;
	}
	case EStep::Kick:
	{
		const double Hers = Between43(Angle + 78.0, 0.0) > 46.0 ? Angle + 78.0 : Angle - 78.0;
		const FVector Chest = Round(Hers, 0.51, Lap);
		Places(Chest, Yaws(Chest, FVector::ZeroVector), 2.6f);
		Poses(Hugs != nullptr ? Hugs : Floats);
		break;
	}
	case EStep::Eye:
	{
		// where the pipe is between her and it
		const double Hers = Between43(Angle, 180.0) < 50.0 ? (Angle > 0.0 ? 180.0 + 52.0 : 180.0 - 52.0) : 180.0;
		const FVector Chest = Round(Hers, 0.53, Lap);
		Places(Chest, Yaws(Chest, FVector::ZeroVector), 1.6f);
		Poses(Hugs != nullptr ? Hugs : Floats);
		break;
	}
	default:
	{
		const double Hers = Between43(Angle + 66.0, 0.0) > 46.0 ? Angle + 66.0 : Angle - 66.0;
		const FVector Chest = Round(Hers, 0.92, Lap);
		Places(Chest, Yaws(Chest, LastStep == EStep::Pipe ? FVector::ZeroVector : FMath::Lerp(Mine, FVector::ZeroVector, 0.2)), 1.5f);
		Poses(bHerBox && Holds != nullptr ? Holds : Floats);
		break;
	}
	}
	if (bFirst) { Shown(Lena, true); }
}

// ------------------------------------------------------------------ what comes down
void ATDMissionLake::Splashes(const FVector2D& Where, float Big)
{
	if (WaterLook != nullptr)
	{
		static const TCHAR* const Names[] = {TEXT("Ring0"), TEXT("Ring1"), TEXT("Ring2"), TEXT("Ring3"), TEXT("Ring4"), TEXT("Ring5")};
		WaterLook->SetVectorParameterValue(Names[RingNext], FLinearColor(static_cast<float>(Where.X * 100.0), static_cast<float>(Where.Y * 100.0), GetWorld()->GetTimeSeconds(), Big));
		RingNext = (RingNext + 1) % 6;
	}
	const int32 Count = FMath::Min(150 - Drops.Num(), FMath::RoundToInt32(6.f + 90.f * Big));
	for (int32 I = 0; I < Count; ++I)
	{
		const float Way = 6.2831853f * FMath::FRand(), Up = FMath::FRandRange(0.6f, 1.f) * (1.0f + 5.2f * FMath::Sqrt(Big)), Aside = FMath::FRandRange(0.15f, 0.5f) * Up;
		FDrop D;
		D.At = FVector(Where.X + 0.3 * Big * FMath::Cos(Way), Where.Y + 0.3 * Big * FMath::Sin(Way), 0.01);
		D.V = FVector(Aside * FMath::Cos(Way), Aside * FMath::Sin(Way), Up);
		D.Size = FMath::FRandRange(0.0025f, 0.0045f + 0.02f * Big);
		D.Left = 2.f;
		Drops.Add(D);
	}
}

void ATDMissionLake::TickDrops(float DeltaSeconds)
{
	for (int32 I = Drops.Num() - 1; I >= 0; --I)
	{
		FDrop& D = Drops[I];
		D.V.Z -= Gravity43 * DeltaSeconds;
		D.At += D.V * DeltaSeconds;
		D.Left -= DeltaSeconds;
		if (D.At.Z < 0.0 || D.Left < 0.f) { Drops.RemoveAtSwap(I); }
	}
	if (Drops.Num() == 0 && DropMeshes->GetInstanceCount() == 0) { return; }
	DropMeshes->ClearInstances();
	TArray<FTransform> All;
	for (const FDrop& D : Drops) { All.Add(FTransform(FQuat::Identity, Here(D.At), FVector(D.Size, D.Size, D.Size * (1.0 + 0.25 * D.V.Size())))); }
	if (All.Num() > 0) { DropMeshes->AddInstances(All, false, true); }
}

void ATDMissionLake::TickLime(float DeltaSeconds, const ATDCharacter* Who)
{
	In.bHit = false;
	In.bShakes = bPumps && !Lime.IsOver();
	if (!bPumps) { return; }
	KickFor += DeltaSeconds;
	for (const P43::Rim& R : Lime.Falls(FallsFor43))
	{
		for (int32 I = 0; I < Plates.Num(); ++I)
		{
			FPlate& P = Plates[I];
			if (P.For >= 0.f) { continue; }
			const FVector Way = FVector(R.X, R.Y, 0.0).GetSafeNormal();
			P.For = 0.f;
			P.Big = static_cast<float>(R.Big);
			P.From = Way * 0.32 + FVector(0.0, 0.0, FallsFrom43);
			P.To = FVector(R.X, R.Y, 0.0);
			P.Spin = FRotator(FMath::FRandRange(-240.0, 240.0), FMath::FRandRange(-160.0, 160.0), FMath::FRandRange(-240.0, 240.0));
			PlateMeshes[I]->SetVisibility(true);
			PlateMeshes[I]->SetWorldScale3D(FVector(FMath::Clamp(P.Big / 0.28f, 0.45f, 1.5f)));
			break;
		}
		if ((CreakIn -= 1.f) <= 0.f)
		{
			CreakIn = 2.f;
			Sound(*FString::Printf(TEXT("Crack_%d"), FMath::RandRange(1, 3)), Here(FVector(0.0, 0.0, 7.0)), 0.9f, FMath::FRandRange(0.92f, 1.08f));
			// the collar it has come from is gone, from the top down; the two lowest hold
			if (CollarsLeft > 2 && R.Big > 0.18) { --CollarsLeft; Shown(Collars[CollarsLeft], false); }
		}
	}
	for (int32 I = 0; I < Plates.Num(); ++I)
	{
		FPlate& P = Plates[I];
		if (P.For < 0.f) { continue; }
		P.For += DeltaSeconds;
		const double Share = P.For / FallsFor43;
		FVector M = FMath::Lerp(P.From, P.To, Share);
		M.Z = FallsFrom43 - 0.5 * Gravity43 * P.For * P.For;
		PlateMeshes[I]->SetWorldLocationAndRotation(Here(M), P.Spin * P.For, false, nullptr, ETeleportType::TeleportPhysics);
		if (M.Z < -0.25) { P.For = -1.f; PlateMeshes[I]->SetVisibility(false); }
	}
	bool bHit = false;
	for (const P43::Rim& R : Lime.Tick(DeltaSeconds, At.X, At.Y, bHit))
	{
		Splashes(FVector2D(R.X, R.Y), static_cast<float>(R.Big));
		Sound(*FString::Printf(TEXT("Plunge_%d"), FMath::RandRange(1, 4)), Here(FVector(R.X, R.Y, 0.05)), FMath::Clamp(0.5f + 1.4f * static_cast<float>(R.Big), 0.5f, 1.f), FMath::Clamp(1.25f - static_cast<float>(R.Big), 0.8f, 1.2f));
	}
	In.bHit = bHit && SinkFor < 0.f;
	(void)Who;
}

// ------------------------------------------------------------------ what comes down the thin pipe
void ATDMissionLake::TickEye(float DeltaSeconds, const ATDCharacter* Who)
{
	if (!bEye) { return; }
	const P43::Does Was = Eye.GetDoes();
	const double Turned = Eye.Yaw();
	Eye.Tick(DeltaSeconds, P43::Vec3(At.X, At.Y, 0.2), 2.0 * Steel43, In.bLamp, bShowsBox && ShowsFor > 0.8f);
	In.bSees = Eye.Sees();
	In.bSeen = Eye.HasSeen();
	In.bShown = Eye.WasShown();
	In.bGone = Eye.GetDoes() == P43::Does::Gone;
	if (Eye.GetDoes() != Was) { UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.3: the camera now does %d, seen %d, shown %d; he is at %.0f degrees"), static_cast<int32>(Eye.GetDoes()), In.bSeen ? 1 : 0, In.bShown ? 1 : 0, Angle); }
	ServoFor = FMath::Abs(FRotator::NormalizeAxis(Eye.Yaw() - Turned)) > 2.0 * DeltaSeconds ? 0.15f : FMath::Max(0.f, ServoFor - DeltaSeconds);
	const P43::Vec3 E = Eye.At();
	const bool bIn = E.Z > ThinEnd43 + 0.05;                             // still inside the pipe
	const bool bLives = Eye.GetDoes() != P43::Does::Waits && Eye.GetDoes() != P43::Does::Gone;
	const FVector Lens = Here(FVector(E.X, E.Y, E.Z));
	const double Yaw = GetActorRotation().Yaw + Eye.Yaw();
	EyeMesh->SetVisibility(bLives && !bIn);
	EyeCable->SetVisibility(bLives && !bIn);
	EyeLight->SetVisibility(bLives && E.Z < 13.0);
	EyeMesh->SetWorldLocationAndRotation(Lens, FRotator(0.0, Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
	EyeCable->SetWorldLocationAndRotation(Lens + FVector(0.0, 0.0, 20.0), FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
	if (bIn)
	{
		// a light in the pipe
		EyeLight->SetWorldLocationAndRotation(Here(FVector(ThinX43, 0.0, ThinEnd43 - 0.03)), FRotator(-90.0, 0.0, 0.0));
		EyeLight->SetIntensity(static_cast<float>(46.0 / (1.0 + 0.6 * FMath::Square(E.Z - ThinEnd43))));
	}
	else
	{
		const FRotator Looks(-Eye.Tilt(), Yaw, 0.0);
		EyeLight->SetWorldLocationAndRotation(Lens + Looks.Vector() * 3.0, Looks);
		EyeLight->SetIntensity(46.f);
	}
	if (EyeGlow != nullptr) { EyeGlow->SetScalarParameterValue(TEXT("Glow"), 1.f); }
	(void)Who;
}

void ATDMissionLake::TickSounds(float DeltaSeconds, const ATDCharacter* Who)
{
	const float Loud = DarkFor >= 0.f ? 0.25f : 1.f;
	const FVector View = Who->GetPawnViewLocation();
	Loop(TEXT("Lake"), View, 0.8f * Loud);
	const double Far = FVector2D(At.X, At.Y).Size();
	Loop(TEXT("Pipe"), Here(FVector(0.0, 0.0, 1.2)), Loud * static_cast<float>(FMath::Clamp(1.25 - Far / 46.0, 0.25, 1.0)));
	Loop(TEXT("Sing"), Here(FVector(0.0, 0.0, 1.0)), bPumps ? static_cast<float>(Lime.Shakes()) : 0.f, bPumps ? 0.88f + 0.12f * static_cast<float>(Lime.Shakes()) : 1.f);
	const P43::Vec3 E = Eye.At();
	const bool bRuns = bEye && (Eye.GetDoes() == P43::Does::Comes || Eye.GetDoes() == P43::Does::Goes);
	Loop(TEXT("Cable"), Here(FVector(ThinX43, 0.0, FMath::Min(E.Z, 6.0))), bRuns ? 0.8f : 0.f, Eye.GetDoes() == P43::Does::Goes && Eye.HasSeen() ? 1.25f : 1.f);
	Loop(TEXT("Servo"), Here(FVector(E.X, E.Y, E.Z)), ServoFor > 0.f ? 0.7f : 0.f);
	if ((LapIn -= DeltaSeconds) <= 0.f)
	{
		LapIn = FMath::FRandRange(1.6f, 3.6f);
		Sound(*FString::Printf(TEXT("Lap_%d"), FMath::RandRange(1, 3)), View + FVector(FMath::FRandRange(-40.f, 40.f), FMath::FRandRange(-40.f, 40.f), -20.0), 0.4f, FMath::FRandRange(0.9f, 1.1f));
	}
	if ((DripIn -= DeltaSeconds) <= 0.f)
	{
		DripIn = FMath::FRandRange(1.8f, 6.5f);
		const FVector2D W(At.X + FMath::FRandRange(-22.f, 22.f), At.Y + FMath::FRandRange(-22.f, 22.f));
		Sound(*FString::Printf(TEXT("Drip_%d"), FMath::RandRange(1, 3)), Here(FVector(W.X, W.Y, 0.0)), 0.8f, FMath::FRandRange(0.85f, 1.15f));
	}
}

// ------------------------------------------------------------------ what the rules say
void ATDMissionLake::Act(const A43::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A43::CueKind::Say:
	case A43::CueKind::There: Says(Who, Text, false); break;
	case A43::CueKind::Prompt: Prompts(Who, Keyed43(Text, false), Keyed43(Text, true)); break;
	case A43::CueKind::Box: bBoxFree = true; break;
	case A43::CueKind::Reader: bReads = true; Sound(TEXT("BoxOpen"), Who->GetPawnViewLocation(), 0.9f); break;
	case A43::CueKind::Takes: bReads = false; bHerBox = true; Sound(TEXT("CardOut"), Who->GetPawnViewLocation(), 0.7f); break;
	case A43::CueKind::Pump:
		bPumps = true;
		bHerBox = false;
		KickFor = 0.f;
		Lime.Begin(7u);
		Sound(TEXT("PumpOn"), Here(FVector(0.0, 0.0, 0.8)), 1.f);
		Rumble(0.9f, 0.5f);
		break;
	case A43::CueKind::Still: bPumps = false; Sound(TEXT("PumpOff"), Here(FVector(0.0, 0.0, 0.8)), 0.9f); break;
	case A43::CueKind::Struck:
		SinkFor = 1.7f;
		Fade(0.92f, 0.f, 1.3f, false);
		Sound(TEXT("Helmet"), Who->GetPawnViewLocation(), 1.f);
		Rumble(1.f, 0.5f);
		break;
	case A43::CueKind::Camera: bEye = true; Eye.Begin(); break;
	case A43::CueKind::Shows: bMayShow = true; break;
	case A43::CueKind::Beeps:
		Story.LastUpM = 0.04;
		Reader = MakeUnique<TD::Record::Reader>(Story);
		for (int32 I = 0; I < 4; ++I) { Reader->Zoom(1); }
		bMayShow = false;
		bHerBox = true;
		GlassIn = 0.f;
		Sound(TEXT("Beep"), Who->GetPawnViewLocation(), 0.8f);
		break;
	case A43::CueKind::Done:
		if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(Logic.WasShown() ? TEXT("M43_Shown") : Logic.WasSeen() ? TEXT("M43_Seen") : TEXT("M43_Hid")); }
		Ends(Who, TEXT("DW-3\nFOUR CENTIMETRES IN TEN MINUTES"));
		break;
	}
}

void ATDMissionLake::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	if (DarkFor >= 0.f && (DarkFor -= DeltaSeconds) < 0.f) { DarkFor = -1.f; }
	ReadKeys(Who);
	In.bHolds = false;
	TickBody(DeltaSeconds, Who);
	TickLights(DeltaSeconds, Who);
	TickBox(DeltaSeconds, Who);
	TickEye(DeltaSeconds, Who);
	TickLime(DeltaSeconds, Who);
	TickHands(Who);
	TickLena(DeltaSeconds, Who);
	TickDrops(DeltaSeconds);
	TickSounds(DeltaSeconds, Who);

	In.Far = FVector2D(At.X, At.Y).Size();
	In.bTouches = Body == EBody::AtPipe;
	In.bSpoken = IsSpoken(Who);
	In.bBusy = IsBusy(Who) || DarkFor >= 0.f;
	for (const A43::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.3 step: %s; %s"), UTF8_TO_TCHAR(A43::StepName(LastStep)), *Tells());
	}
}

// ------------------------------------------------------------------ TD_M43
FString ATDMissionLake::Tells() const
{
	return FString::Printf(TEXT("step %s, %s at %.1f, %.1f (%.0f degrees round it, %.2f m off), lamp %s, his eyes %.2f, lights %.2f, EV %.1f, day %.1f of %.1f with %.0f on the glass, hits %d, camera %d"), UTF8_TO_TCHAR(A43::StepName(Logic.GetStep())),
		Body == EBody::Swims ? TEXT("swims") : TEXT("on the pipe"), At.X, At.Y, Angle, Off, In.bLamp ? TEXT("on") : TEXT("off"), In.Dark, In.Share, EyesEV, Reader->At(), TD::Record::Now(Story), Reader->Shows(), Logic.GetHits(), static_cast<int32>(Eye.GetDoes()));
}

bool ATDMissionLake::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep Next = A43::StepFromName(TCHAR_TO_UTF8(*Name));
	if (Next == EStep::Done) { return false; }
	bBoxFree = bReads = bMayShow = bHerBox = bEye = bPumps = bShowsBox = false;
	In = A43::Input();
	Lime = P43::Rims();
	Eye = P43::Camera();
	Story = TD::Record::Story();
	Reader = MakeUnique<TD::Record::Reader>(Story);
	for (FPlate& P : Plates) { P.For = -1.f; }
	for (const TObjectPtr<UStaticMeshComponent>& M : PlateMeshes) { M->SetVisibility(false); }
	for (const TObjectPtr<AActor>& C : Collars) { Shown(C, true); }
	CollarsLeft = Collars.Num();
	EyeLight->SetVisibility(false);
	EyeMesh->SetVisibility(false);
	EyeCable->SetVisibility(false);
	const bool bLamp = Next == EStep::Float || (Next >= EStep::Pipe && Next < EStep::Eye);
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(bLamp && Next != EStep::Pipe ? TD::Gear::LampMode::White : TD::Gear::LampMode::Off); }
	if (Next <= EStep::Dark) { Body = EBody::Swims; At = StartAt; }
	else { At = Round(Next == EStep::Pipe || Next == EStep::Box ? -152.0 : BoxAt, Hangs43, 0.0); Takes(Who, Next == EStep::Pipe || Next == EStep::Box ? -152.0 : BoxAt); }
	if (Next > EStep::Stars) { for (int32 I = 0; I < 200; ++I) { His.Tick(0.1, false); } }
	if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(FRotator(0.0, GetActorRotation().Yaw + (-At).Rotation().Yaw, 0.0)); }
	for (const A43::Cue& C : Logic.GoTo(Next)) { Act(C, Who); }
	LastStep = Logic.GetStep();
	return true;
}

int32 ATDMissionLake::AutoFrom(const TArray<FString>& Words)
{
	Script = FKeys();
	AutoPlace = 0;
	Tilts = Words.Contains(TEXT("shown")) ? 2.f : Words.Contains(TEXT("seen")) ? 1.f : 0.f;
	static const int32 From43[] = {0, 10, 20, 30, 40, 50, 60, 70, 80};
	return From43[FMath::Min(static_cast<int32>(Logic.GetStep()), 8)];
}

void ATDMissionLake::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	const auto Turns = [&](double Yaw, double Pitch, float Speed) { if (AController* Mine = Who->GetController()) { Mine->SetControlRotation(FMath::RInterpTo(Mine->GetControlRotation(), FRotator(Pitch, GetActorRotation().Yaw + Yaw, 0.0), DeltaSeconds, Speed)); } };
	const auto Lamp = [&](bool bOn) { if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(bOn ? TD::Gear::LampMode::White : TD::Gear::LampMode::Off); } };
	const double ToPipe = (-At).Rotation().Yaw;
	Script.Ahead = Script.Aside = 0.f;
	if (LastStep == EStep::Dark && Body == EBody::Swims)
	{
		if (AutoStage != 24) { Turns(ToPipe, In.Far > 6.0 ? 27.0 : 40.0, 1.5f); }
		Script.Ahead = 1.f;
		if (In.Far < 1.2) { Script.bUse = true; }
	}
	if (AutoStage == 45 && Body == EBody::AtPipe)
	{
		// round to the box
		const double Way = FRotator::NormalizeAxis(BoxAt - Angle);
		const bool bUp = Angle < 0.0 ? false : Way > 0.0;            // never past the thin one: over 180
		Turns(ToPipe, -12.0, 4.f);
		Script.Aside = Between43(Angle, BoxAt) < 14.0 ? 0.f : bUp ? -1.f : 1.f;
	}
	if ((LastStep == EStep::Kick && AutoStage >= 60) || (LastStep == EStep::Eye && AutoStage == 73)) { Script.bHeld = true; }
	else { Script.bHeld = false; }
	if (LastStep == EStep::Eye && Body == EBody::AtPipe && AutoStage >= 70 && AutoStage < 79)
	{
		// behind it, or in the open
		const double Goal = Tilts > 0.5f ? 62.0 : 176.0;
		Turns(Tilts > 0.5f ? (FVector(ThinX43, 0.0, 0.0) - At).Rotation().Yaw : ToPipe, Tilts > 0.5f ? 30.0 : 8.0, 3.f);
		const FVector Along(-FMath::Sin(FMath::DegreesToRadians(Angle)), FMath::Cos(FMath::DegreesToRadians(Angle)), 0.0);
		const double Way = FRotator::NormalizeAxis(Goal - Angle);
		const double Right = FVector::DotProduct(FRotator(0.0, Who->GetControlRotation().Yaw - GetActorRotation().Yaw + 90.0, 0.0).Vector(), Along);
		if (FMath::Abs(Way) > 8.0 && FMath::Abs(Right) > 0.3) { Script.Aside = Way * Right > 0.0 ? 1.f : -1.f; }
		if (Tilts > 1.5f && Eye.GetDoes() >= P43::Does::Looks && bMayShow) { Script.bHeld = true; }
	}
	if (AutoWait > 0.f) { return; }
	switch (AutoStage)
	{
	case 0: Turns(20.0, 3.0, 50.f); AutoNext(4.f); break;
	case 1: AutoShot(TEXT("a lamp, and nothing")); AutoNext(1.f); break;
	case 2: if (AutoUntil(Logic.GetClock() > 9.5, 40.f)) { AutoNext(0.f); } break;
	case 3: Lamp(false); AutoNext(1.5f); break;
	case 4: AutoStage = 10; break;
	case 10: AutoShot(TEXT("and nothing without it")); Turns(ToPipe, 26.0, 60.f); AutoNext(8.f); break;
	case 11: AutoShot(TEXT("give it a minute")); AutoNext(9.f); break;
	case 12: AutoShot(TEXT("is that the sky")); Turns(ToPipe, 2.0, 60.f); AutoNext(1.5f); break;
	case 13: AutoShot(TEXT("and the same ones again in the water")); Turns(ToPipe, 26.0, 60.f); AutoNext(1.f); break;
	case 14: if (AutoUntil(LastStep >= EStep::Dark, 90.f)) { AutoStage = 20; AutoClock = 0.f; } break;
	case 20: AutoNext(9.f); break;
	case 21: AutoShot(TEXT("where there are none")); AutoNext(6.f); break;
	case 22: Lamp(true); AutoNext(2.6f); break;
	case 23: AutoShot(TEXT("he has put them out")); Lamp(false); AutoNext(4.5f); break;
	case 24: AutoShot(TEXT("one at a time")); AutoNext(0.f); break;
	case 25: if (AutoUntil(In.Far < 9.0, 160.f)) { AutoNext(0.f); } break;
	case 26: AutoShot(TEXT("the pipe against the lights")); AutoNext(0.f); break;
	case 27: if (AutoUntil(LastStep >= EStep::Pipe, 60.f)) { AutoStage = 30; AutoClock = 0.f; } break;
	case 30: AutoNext(3.5f); break;
	case 31: Lamp(true); Turns(ToPipe, 24.0, 60.f); AutoNext(2.5f); break;
	case 32: AutoShot(TEXT("D W three")); AutoNext(6.f); break;
	case 33: Turns(ToPipe, 58.0, 60.f); AutoNext(1.5f); break;
	case 34: AutoShot(TEXT("a collar for every change of oil")); Turns(ToPipe, 10.0, 60.f); AutoNext(1.f); break;
	case 35: if (AutoUntil(LastStep >= EStep::Box, 60.f)) { AutoStage = 40; AutoClock = 0.f; } break;
	case 40: AutoNext(2.f); break;
	case 41: AutoStage = 45; AutoClock = 0.f; break;
	case 45: if (AutoUntil(Between43(Angle, BoxAt) < 16.0, 25.f)) { AutoNext(0.8f); } break;
	case 46: AutoLook(Who, Here(Round(BoxAt, 0.36, 0.03))); AutoNext(0.8f); break;
	case 47: AutoShot(TEXT("this is a lunch box")); Script.bUse = true; AutoNext(8.f); break;
	case 48: Turns(ToPipe, 70.0, 60.f); AutoNext(8.f); break;
	case 49: AutoShot(TEXT("how far up is the top")); AutoStage = 51; AutoClock = 0.f; break;
	case 50: AutoStage = 51; break;
	case 51: if (AutoUntil(bReads, 90.f)) { AutoNext(1.5f); } break;
	case 52: Turns(ToPipe, -26.0, 60.f); AutoNext(1.f); break;
	case 53: AutoShot(TEXT("eighteen months")); AutoNext(0.5f); break;
	case 54:
		// closer twice, back to where it begins, and a mark
		if (Reader->Shows() > 31.0) { Script.Ahead = FMath::Fmod(AutoClock, 0.8f) < 0.4f ? 1.f : 0.f; }
		else if (FMath::Abs(Reader->At() - 531.0) > 0.8) { Script.Aside = Reader->At() > 531.0 ? (Reader->At() > 534.0 ? -1.f : -0.35f) : 0.35f; }
		else { AutoNext(1.2f); break; }
		if (AutoClock > 60.f) { UE_LOG(LogTemp, Display, TEXT("[TD m43] auto: does not find day 531, he is at %.1f"), Reader->At()); AutoNext(0.f); }
		break;
	case 55: AutoShot(TEXT("after this there are no more stairs")); Script.bUse = true; AutoNext(2.f); break;
	case 56: if (AutoUntil(LastStep >= EStep::Kick, 120.f)) { AutoStage = 60; AutoClock = 0.f; } break;
	case 60: Turns(ToPipe, 20.0, 60.f); AutoNext(1.f); break;
	case 61: if (AutoUntil(KickFor > 7.f, 30.f)) { AutoNext(0.f); } break;
	case 62: AutoShot(TEXT("both arms round him")); AutoNext(6.f); break;
	case 63: Turns(ToPipe + 95.0, 4.0, 60.f); AutoNext(1.2f); break;
	case 64: AutoShot(TEXT("what comes down")); Turns(ToPipe, 10.0, 60.f); AutoNext(1.f); break;
	case 65: if (AutoUntil(LastStep >= EStep::Eye, 90.f)) { Lamp(false); AutoStage = 70; AutoClock = 0.f; } break;
	case 70: if (AutoUntil(bEye && Eye.At().Z < 4.0, 60.f)) { AutoNext(0.f); } break;
	case 71: AutoShot(TEXT("a light in the thin pipe")); AutoNext(0.f); break;
	case 72: if (AutoUntil(Eye.GetDoes() >= P43::Does::Looks, 60.f)) { AutoNext(3.f); } break;
	case 73: AutoShot(TEXT("it looks round")); AutoNext(9.f); break;
	case 74: AutoShot(Tilts > 1.5f ? TEXT("let him read it") : Tilts > 0.5f ? TEXT("it is looking at me") : TEXT("the pipe between them")); AutoNext(0.f); break;
	case 75: if (AutoUntil(LastStep >= EStep::Point, 120.f)) { AutoStage = 80; AutoClock = 0.f; } break;
	case 80: Lamp(true); AutoNext(4.f); break;
	case 81: if (Lena != nullptr) { AutoLook(Who, Here(LenaAt + FVector(0.0, 0.0, 0.28))); } AutoNext(2.5f); break;
	case 82: AutoShot(TEXT("it has gone up")); AutoNext(0.f); break;
	case 83: if (AutoUntil(LastStep >= EStep::Done, 90.f)) { AutoNext(0.4f); } break;
	default: AutoEnds(Who, UTF8_TO_TCHAR(A43::StepName(LastStep))); break;
	}
}
