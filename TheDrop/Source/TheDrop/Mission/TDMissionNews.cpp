// THE DROP - mission 3.7 in its two places. See TDMissionNews.h.
#include "Mission/TDMissionNews.h"
#include "Body/TDHandsComponent.h"

#include "Components/CapsuleComponent.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Light.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "TDCharacter.h"
#include "UI/TDGameInstance.h"

namespace
{
	namespace A37 = TD::Mission::News37;
	namespace S37 = TD::Story;

	FAutoConsoleCommandWithWorldAndArgs CommandM37(TEXT("TD_M37"), TEXT("Mission 3.7: TD_M37 step | goto <step> | auto [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionNews> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m37] no mission 3.7 in this level"));
		}));

	const TCHAR* const LaidAs37 = TEXT("Story_Laid_");
	const TCHAR* const FaceAs37 = TEXT("Story_Face_");
	constexpr const char* Usual37 = "core+gauge|bolt+report|paper+rope";      // for a level that is opened by itself

	constexpr float Reaches37 = 0.24f, Lays37 = 0.45f;      // s until his hand is at the thing, and s that it stays with it when he lays it down

	// Half the size of a thing, the way it lies on the table.
	FVector Half37(const AActor* Thing, FVector& OutMiddle)
	{
		const UStaticMeshComponent* Body = Thing != nullptr ? Thing->FindComponentByClass<UStaticMeshComponent>() : nullptr;
		if (Body == nullptr || Body->GetStaticMesh() == nullptr) { OutMiddle = FVector::ZeroVector; return FVector(5.0, 5.0, 0.5); }
		const FBox Box = Body->GetStaticMesh()->GetBoundingBox();
		OutMiddle = Box.GetCenter();
		return Box.GetExtent() * Thing->GetActorScale3D().GetAbs();
	}

	// How a hand has something that is there: by the edge on the hand's own side, the thumb on what was its upper side when it lay on the table.
	UTDHandsComponent::FTask ByItsEdge37(const AActor* Thing, const FTransform& There, const FVector& Side, const FVector& Up)
	{
		FVector Middle;
		const FVector Half = Half37(Thing, Middle), X = There.GetUnitAxis(EAxis::X), Y = There.GetUnitAxis(EAxis::Y);
		const bool bX = FMath::Abs(X | Side) > FMath::Abs(Y | Side);
		const FVector Edge = (bX ? X : Y) * (((bX ? X : Y) | Side) < 0.0 ? -1.0 : 1.0);
		const double Out = bX ? Half.X : Half.Y;
		UTDHandsComponent::FTask Task;
		Task.bOn = true;
		Task.At = There.TransformPosition(Middle) + Edge * FMath::Max(Out - 2.4, 0.4 * Out);
		Task.Thumb = There.GetUnitAxis(EAxis::Z);
		Task.Points = Up * 0.3 - Edge;
		Task.Loose = static_cast<float>(FMath::Clamp((2.0 * Half.Z - 0.4) / 6.0, 0.0, 0.8));
		return Task;
	}
}

ATDMissionNews::ATDMissionNews()
{
	Number = TEXT("3.7");
	Short = TEXT("m37");
	Id = TEXT("M37");
	Sounds = TEXT("Story37");
	for (int32& L : LiesOn) { L = -1; }
}

void ATDMissionNews::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

void ATDMissionNews::BeginPlay()
{
	Super::BeginPlay();
	TArray<ATDMissionSpot*> Mine = {BackSpot.Get()};
	for (const TArray<TObjectPtr<ATDMissionSpot>>* Some : {&ThingSpots, &SheetSpots, &FaceSpots})
	{
		for (const TObjectPtr<ATDMissionSpot>& S : *Some) { Mine.Add(S.Get()); }
	}
	OwnSpots(Mine);
	for (const TObjectPtr<AActor>& T : Things) { Homes.Add(T != nullptr ? T->GetActorTransform() : FTransform::Identity); }
	for (const TObjectPtr<AActor>& S : Sheets) { Shown(S, false); }
	for (const TObjectPtr<AActor>& W : Watchers) { Shown(W, false); }
	for (int32 I = 0; I < FMath::Min(3, Watchers.Num()); ++I) { if (Watchers[I] != nullptr) { Stops(Watchers[I]); } }      // they have been there before him
	for (const TObjectPtr<ALight>& L : RimLamps) { if (L != nullptr) { L->GetLightComponent()->SetVisibility(false); } }
	if (Lamp != nullptr) { Lamp->GetLightComponent()->SetVisibility(false); }
	for (TActorIterator<APostProcessVolume> It(GetWorld()); It; ++It)
	{
		if (It->GetLevel() == GetLevel() && It->Settings.bOverride_AutoExposureBias && (Eye == nullptr || It->Priority > Eye->Priority)) { Eye = *It; EyeBias = It->Settings.AutoExposureBias; }
	}
	if (Telly != nullptr)
	{
		if (UStaticMeshComponent* Glass = Telly->FindComponentByClass<UStaticMeshComponent>())
		{
			const int32 I = Glass->GetMaterialIndex(ScreenSlot);
			if (I != INDEX_NONE) { Screen = Glass->CreateDynamicMaterialInstance(I); }
		}
	}
	ShowPicture(TEXT("Before"));
	if (TellyLight != nullptr) { TellyCandela = TellyLight->GetLightComponent()->Intensity; }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.7, %s: Hana %s, %d things, %d sheets, %d places, %d faces, lamp %s, telly %s with %d pictures, %d to watch it, %d lamps on the rim"), bStreet ? TEXT("the stall") : TEXT("the crypt"),
		*GetNameSafe(Hana), Things.Num(), Sheets.Num(), Places.Num(), FaceSpots.Num(), *GetNameSafe(Lamp), Screen != nullptr ? TEXT("there") : TEXT("missing"), Pictures.Num(), Watchers.Num(), RimLamps.Num());
}

void ATDMissionNews::Bound(ATDCharacter* Who)
{
	Logic = A37::Mission();
	In = A37::Input();
	Recall();
	if (bStreet)
	{
		for (const A37::Cue& C : Logic.GoTo(EStep::Stall)) { if (C.Kind != A37::CueKind::Later) { Act(C, Who); } }
		LastStep = Logic.GetStep();
	}
}

void ATDMissionNews::Keep(const TCHAR* What) const
{
	if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(FName(What)); }
}

// What 2.4 has brought back decides what lies on the table; what lay on the sheets and who said it decides what runs at the stall. The last of several counts.
void ATDMissionNews::Recall()
{
	Table = S37::Table();
	TD::Mission::Evidence::Set Brought;
	bool bBrought = false;
	std::string Laid = Usual37;
	const UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>();
	for (const FName& Name : Game != nullptr ? Game->GetRemembered() : TArray<FName>())
	{
		FString Rest = Name.ToString();
		if (Rest.RemoveFromStart(TEXT("Evidence_"))) { Brought = TD::Mission::Evidence::Set::Read(TCHAR_TO_UTF8(*Rest)); bBrought = true; }
		else if (Rest.RemoveFromStart(LaidAs37)) { Laid = TCHAR_TO_UTF8(*Rest.ToLower()); }
		else if (Rest.RemoveFromStart(FaceAs37))
		{
			for (int32 I = 0; I < static_cast<int32>(EFace::Count); ++I) { if (Rest == UTF8_TO_TCHAR(A37::Name(static_cast<EFace>(I)))) { In.Chosen = static_cast<EFace>(I); } }
		}
	}
	if (bBrought && !bStreet) { Table.Bring(Brought); }
	if (bStreet && !Table.Read(Laid)) { Table.Read(Usual37); }
	if (!bStreet) { In.Chosen = EFace::Count; }
	for (int32 I = 0; I < Things.Num() && I < S37::Things; ++I) { Shown(Things[I], Table.Has(static_cast<S37::Thing>(I))); }
}

// ------------------------------------------------------------------ the table
int32 ATDMissionNews::Count(int32 Sheet) const
{
	int32 N = 0;
	for (const int32 L : LiesOn) { N += L >= 0 && L / 2 == Sheet ? 1 : 0; }
	return N;
}

void ATDMissionNews::OpenSpots(const ATDCharacter* Who)
{
	(void)Who;
	const bool bTable = LastStep == EStep::Table && bSheets && GoesBack < 0;
	for (int32 I = 0; I < ThingSpots.Num() && I < S37::Things; ++I) { Open(ThingSpots[I], bTable && InHandNow < 0 && Table.Has(static_cast<S37::Thing>(I))); }
	for (int32 I = 0; I < SheetSpots.Num(); ++I) { Open(SheetSpots[I], bTable && InHandNow >= 0 && Count(I) < 2); }
	Open(BackSpot, bTable && InHandNow >= 0);
	for (ATDMissionSpot* S : FaceSpots) { Open(S, LastStep == EStep::Face && bFaces && In.Chosen == EFace::Count); }
}

void ATDMissionNews::TakeUp(int32 Thing)
{
	if (LiesOn[Thing] >= 0) { Table.Clear(static_cast<S37::Sentence>(LiesOn[Thing] / 2)); LiesOn[Thing] = -1; }
	InHandNow = Thing;
	HeldFor = 0.f;
	In.Up = static_cast<S37::Thing>(Thing);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.7: he has %s in his hand"), UTF8_TO_TCHAR(S37::Name(In.Up)));
}

void ATDMissionNews::LayDown(int32 Sheet)
{
	const int32 Thing = InHandNow;
	LetGo = InHandNow;
	HeldFor = 0.f;
	InHandNow = -1;
	int32 Other = -1;
	for (int32 I = 0; I < S37::Things; ++I) { if (LiesOn[I] >= 0 && LiesOn[I] / 2 == Sheet) { Other = I; } }
	LiesOn[Thing] = 2 * Sheet + (Other >= 0 && LiesOn[Other] % 2 == 0 ? 1 : 0);
	if (Other < 0) { return; }
	In.Try.A = static_cast<S37::Thing>(Other);
	In.Try.B = static_cast<S37::Thing>(Thing);
	In.Was = Table.Lay(static_cast<S37::Sentence>(Sheet), In.Try.A, In.Try.B);
	In.bTried = true;
	if (In.Was != S37::Verdict::Stands) { GoesBack = Thing; BackIn = 1.5f; }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.7: %s and %s under \"%s\": %s, %d stand"), UTF8_TO_TCHAR(S37::Name(In.Try.A)), UTF8_TO_TCHAR(S37::Name(In.Try.B)), UTF8_TO_TCHAR(S37::Name(static_cast<S37::Sentence>(Sheet))),
		In.Was == S37::Verdict::Stands ? TEXT("stands") : In.Was == S37::Verdict::SameHand ? TEXT("the same hand") : In.Was == S37::Verdict::OnlyUs ? TEXT("only they say so") : In.Was == S37::Verdict::SaysNothing ? TEXT("says nothing") : TEXT("no"),
		Table.Standing());
}

void ATDMissionNews::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	const FVector Where = Spot->GetActorLocation();
	if (const int32 I = ThingSpots.IndexOfByKey(Spot); I != INDEX_NONE && I < S37::Things && InHandNow < 0) { TakeUp(I); Sound(TEXT("Take"), Where, 0.6f, FMath::FRandRange(0.94f, 1.06f)); }
	else if (const int32 S = SheetSpots.IndexOfByKey(Spot); S != INDEX_NONE && S < S37::Sentences && InHandNow >= 0) { LayDown(S); Sound(TEXT("Lay"), Where, 0.7f, FMath::FRandRange(0.92f, 1.04f)); }
	else if (Spot == BackSpot && InHandNow >= 0) { LetGo = InHandNow; HeldFor = 0.f; InHandNow = -1; Sound(TEXT("Lay"), Where, 0.6f); }
	else if (const int32 F = FaceSpots.IndexOfByKey(Spot); F != INDEX_NONE && F < static_cast<int32>(EFace::Count))
	{
		In.Chosen = static_cast<EFace>(F);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.7: %s says it"), UTF8_TO_TCHAR(A37::Name(In.Chosen)));
	}
}

// Before his eyes, a forearm away and a little to the right, and tilted towards him the way one holds something that one looks at.
// The core he holds much nearer, with the end that has the lines in the middle: they lie a millimetre and a half apart.
FTransform ATDMissionNews::InHand(const ATDCharacter* Who, int32 Thing) const
{
	const FRotator View = Who->GetControlRotation();
	const bool bStone = LastStep == EStep::Lamp;
	const FQuat Eyes = View.Quaternion(), Faces = FRotator(0.0, GetActorRotation().Yaw + TableFaces, 0.0).Quaternion();
	const FQuat Tilt = FRotator(bStone ? 90.0 : 58.0, 0.0, 0.0).Quaternion();                      // what lay on its back stands up before him
	const FQuat Lies = Homes.IsValidIndex(Thing) ? Faces.Inverse() * Homes[Thing].GetRotation() : FQuat::Identity;
	return FTransform(Eyes * Tilt * Lies, Who->GetPawnViewLocation() + Eyes.RotateVector(bStone ? FVector(15.0, -3.6, -0.6) : FVector(50.0, 13.0, -17.0)), Homes.IsValidIndex(Thing) ? Homes[Thing].GetScale3D() : FVector::OneVector);
}

// Low and to the right, what is small nearer than a sheet of paper; the rope with its whipped end in his fingers and the cut one before his eyes.
FTransform ATDMissionNews::BeforeHim(const ATDCharacter* Who, int32 Thing) const
{
	const FTransform World = InHand(Who, Thing), Eyes(Who->GetControlRotation(), Who->GetPawnViewLocation());
	FTransform Out = World.GetRelativeTransform(Eyes);
	if (LastStep == EStep::Lamp && Who->Hands != nullptr) { Out.SetLocation(Who->Hands->AsSeen(Out.GetLocation())); return Out; }
	if (Thing == static_cast<int32>(S37::Thing::Rope)) { Out.SetRotation(Out.GetRotation() * FQuat(FVector::UpVector, UE_DOUBLE_PI)); }
	FVector Middle;
	const FVector Half = Half37(Things[Thing], Middle);
	const double Wide = 2.0 * FMath::Max(Half.X, Half.Y);
	Out.SetLocation(FVector(FMath::Clamp(38.0 + 0.6 * Wide, 42.0, 56.0), 5.0 + 0.3 * Wide, -8.0 - 0.22 * Wide));
	return Out;
}

// The right hand fetches a thing from the table, holds it by its edge and lays it down again; the core he holds in the left one, or the hand would be before the lines.
void ATDMissionNews::TickHands(const ATDCharacter* Who)
{
	if (Who->Hands == nullptr) { return; }
	UTDHandsComponent::FTask Two[2];
	const int32 Its = InHandNow >= 0 ? InHandNow : HeldFor < Lays37 ? LetGo : -1;
	if (Things.IsValidIndex(Its) && Things[Its] != nullptr && Homes.IsValidIndex(Its))
	{
		const bool bStone = LastStep == EStep::Lamp;
		const double Side = bStone ? -1.0 : 1.0;
		UTDHandsComponent::FTask& Mine = Two[bStone ? 0 : 1];
		if (Its == InHandNow && Things[Its]->GetAttachParentActor() != nullptr)
		{
			Mine = ByItsEdge37(Things[Its], BeforeHim(Who, Its), FVector::RightVector * Side, FVector::UpVector);
			Mine.bInView = true;
		}
		else
		{
			const FQuat Eyes = Who->GetControlRotation().Quaternion();
			Mine = ByItsEdge37(Things[Its], Things[Its]->GetActorTransform(), Eyes.GetRightVector() * Side, Eyes.GetUpVector());
		}
	}
	Who->Hands->Tasks[0] = Two[0];
	Who->Hands->Tasks[1] = Two[1];
}

void ATDMissionNews::TickThings(float DeltaSeconds, const ATDCharacter* Who)
{
	HeldFor += DeltaSeconds;
	if (GoesBack >= 0)
	{
		BackIn -= DeltaSeconds;
		if (BackIn <= 0.f) { LiesOn[GoesBack] = -1; Sound(TEXT("Lay"), Homes[GoesBack].GetLocation(), 0.5f); GoesBack = -1; }
	}
	for (int32 I = 0; I < Things.Num() && I < S37::Things; ++I)
	{
		AActor* T = Things[I];
		if (T == nullptr || !Homes.IsValidIndex(I)) { continue; }
		FTransform To = Homes[I];
		if (I == InHandNow && Who->Hands != nullptr)
		{
			const bool bStone = LastStep == EStep::Lamp;
			if (HeldFor < Reaches37 && !bStone) { continue; }      // his hand is still on its way
			Who->Hands->Takes(T);
			USceneComponent* Root = T->GetRootComponent();
			To = BeforeHim(Who, I);
			FTransform Now(FMath::QInterpTo(Root->GetRelativeRotation().Quaternion(), To.GetRotation(), DeltaSeconds, 9.f), FMath::VInterpTo(Root->GetRelativeLocation(), To.GetLocation(), DeltaSeconds, 9.f), Root->GetRelativeScale3D());
			// and it stays between his fingers, wherever they are
			if (FVector Pinch; Who->Hands->GetPinch(bStone, Pinch))
			{
				const FVector Edge = ByItsEdge37(T, To, FVector::RightVector * (bStone ? -1.0 : 1.0), FVector::UpVector).At;
				Now.AddToTranslation((Pinch - Now.TransformPosition(To.InverseTransformPosition(Edge))) * FMath::SmoothStep(Reaches37, Reaches37 + 0.25f, HeldFor));
			}
			Root->SetRelativeLocationAndRotation(Now.GetLocation(), Now.GetRotation());
			continue;
		}
		if (Who->Hands != nullptr) { Who->Hands->LetsGo(T); }
		if (Places.IsValidIndex(LiesOn[I]))
		{
			// as high over the table as it lay before
			const FVector At = Here(Places[LiesOn[I]]);
			To.SetLocation(FVector(At.X, At.Y, At.Z + Homes[I].GetLocation().Z - Here(FVector(0.0, 0.0, Places[LiesOn[I]].Z)).Z));
		}
		constexpr float Speed = 8.f;
		if (!T->GetActorTransform().Equals(To, 0.05f))
		{
			T->SetActorLocationAndRotation(FMath::VInterpTo(T->GetActorLocation(), To.GetLocation(), DeltaSeconds, Speed), FMath::QInterpTo(T->GetActorQuat(), To.GetRotation(), DeltaSeconds, Speed), false, nullptr, ETeleportType::TeleportPhysics);
		}
		if (I != InHandNow && ThingSpots.IsValidIndex(I) && ThingSpots[I] != nullptr) { ThingSpots[I]->SetActorLocation(To.GetLocation()); }
	}
}

// ------------------------------------------------------------------ the core in her lamp
void ATDMissionNews::TickStone(float DeltaSeconds, const ATDCharacter* Who)
{
	Shows = 0.0;
	// the eye gets used to a white stone close before it, and the cellar behind it goes dark
	EyeDown = FMath::FInterpTo(EyeDown, LastStep == EStep::Lamp && bLight && In.bInLight ? 3.5f : 0.f, DeltaSeconds, 2.f);
	if (Eye != nullptr && !bStreet) { Eye->Settings.AutoExposureBias = EyeBias - EyeDown; }
	const int32 Core = static_cast<int32>(S37::Thing::Core);
	if (LastStep != EStep::Lamp || !Things.IsValidIndex(Core) || Things[Core] == nullptr || Lamp == nullptr) { return; }
	InHandNow = Core;
	const FTransform Held = InHand(Who, Core);
	const FVector ToLamp = Lamp->GetActorLocation() - Held.GetLocation(), Side = Held.TransformVectorNoScale(StoneLies).GetSafeNormal();
	const double Lies = ToLamp.GetSafeNormal() | Side;
	In.bInLight = ToLamp.Size() < 340.0 && (-ToLamp.GetSafeNormal() | Lamp->GetActorForwardVector()) > 0.88;      // 28 degrees either way
	if (Lies > 0.0 && In.bInLight) { Shows = S37::Rake(FMath::RadiansToDegrees(FMath::Asin(FMath::Min(Lies, 1.0)))); }
	In.Seen = Shows > S37::RakeGood ? In.Seen + DeltaSeconds : FMath::Max(0.0, In.Seen - 0.5 * DeltaSeconds);
}

// ------------------------------------------------------------------ the stall
void ATDMissionNews::ShowPicture(const FString& Line)
{
	if (Screen == nullptr) { return; }
	FString Key = Line;
	Key.RemoveFromStart(TEXT("M37_Tv_"));
	Key.RemoveFromStart(TEXT("M37_"));
	const TObjectPtr<UTexture>* Its = Pictures.Find(FName(*Key));
	if (Its == nullptr) { Its = Pictures.Find(bLive ? FName(TEXT("Live")) : FName(TEXT("Evening"))); }
	if (Its != nullptr && *Its != nullptr) { Screen->SetTextureParameterValue(TEXT("Picture"), *Its); }
	Screen->SetScalarParameterValue(TEXT("Brightness"), ScreenNits);
}

void ATDMissionNews::Stops(AActor* Watcher) const
{
	Shown(Watcher, true);
	UCapsuleComponent* Body = NewObject<UCapsuleComponent>(Watcher);
	Body->SetupAttachment(Watcher->GetRootComponent());
	Body->InitCapsuleSize(21.f, 84.f);
	Body->SetRelativeLocation(FVector(0.0, 0.0, 85.0));
	Body->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Body->SetCollisionResponseToAllChannels(ECR_Ignore);
	Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Body->RegisterComponent();
}

void ATDMissionNews::TickStall(float DeltaSeconds, const ATDCharacter* Who)
{
	if (!bStreet) { return; }
	if (TalksFor > 0.f && (TalksFor -= DeltaSeconds) <= 0.f)
	{
		for (const TObjectPtr<UMaterialInstanceDynamic>& D : Talking) { D->SetScalarParameterValue(TEXT("Speaks"), 0.f); }
		Talking.Reset();
	}
	if (TellyLight != nullptr)
	{
		// a picture that moves is never as bright as the one before it
		Flicker += DeltaSeconds;
		const float Now = 0.82f + 0.10f * FMath::PerlinNoise1D(Flicker * 7.3f) + 0.16f * FMath::PerlinNoise1D(Flicker * 1.1f + 40.f);
		TellyLight->GetLightComponent()->SetIntensity(TellyCandela * Now);
	}
	In.bThere = FVector::Dist2D(Him, StallAt) < 2.6;
	if (StoodFor >= 0.f)
	{
		StoodFor += DeltaSeconds;
		const int32 N = FMath::Min(Watchers.Num(), S37::Crowd(StoodFor));
		const FVector Eyes = Who->GetPawnViewLocation(), View = Who->GetViewRotation().Vector();
		for (int32 I = 0; I < N; ++I)
		{
			// they come while he looks at something else
			if (Watchers[I] == nullptr || !Watchers[I]->IsHidden()) { continue; }
			const FVector To = Watchers[I]->GetActorLocation() - Eyes;
			if (To.SizeSquared2D() > 1.0e4 && (To.GetSafeNormal2D() | View.GetSafeNormal2D()) < 0.45) { Stops(Watchers[I]); }
		}
	}
	if (RimFor >= 0.f)
	{
		RimFor += DeltaSeconds;
		// one after the other, as a row of lamps does whose starters are not all as good
		for (int32 I = 0; I < RimLamps.Num(); ++I)
		{
			if (RimLamps[I] == nullptr || RimFor < 0.35f * I || RimLamps[I]->GetLightComponent()->IsVisible()) { continue; }
			RimLamps[I]->GetLightComponent()->SetVisibility(true);
			if (UStaticMeshComponent* Glass = RimMasts.IsValidIndex(I) && RimMasts[I] != nullptr ? RimMasts[I]->FindComponentByClass<UStaticMeshComponent>() : nullptr) { Glass->SetCustomPrimitiveDataFloat(0, RimGlow); }
		}
	}
}

// ------------------------------------------------------------------ what the rules want
void ATDMissionNews::Act(const A37::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A37::CueKind::Say:
	case A37::CueKind::There:
		Says(Who, Text, false);
		// the woman and the man who stop at the stall are still figures; their heads move while they speak
		if (const int32 I = Text == TEXT("M37_Woman_Name") ? 0 : Text == TEXT("M37_Man_Under") ? 1 : INDEX_NONE; Watchers.IsValidIndex(I) && Watchers[I] != nullptr)
		{
			if (UStaticMeshComponent* Mesh = Watchers[I]->FindComponentByClass<UStaticMeshComponent>())
			{
				Talking.Reset();
				for (int32 S = 0; S < Mesh->GetNumMaterials(); ++S) { if (UMaterialInstanceDynamic* D = Mesh->CreateDynamicMaterialInstance(S)) { D->SetScalarParameterValue(TEXT("Speaks"), 1.f); Talking.Add(D); } }
				TalksFor = 3.4f;
			}
		}
		break;
	case A37::CueKind::Tv: ShowPicture(Text); Says(Who, Text, false); if (StoodFor < 0.f) { StoodFor = 0.f; } break;
	case A37::CueKind::Prompt: Prompts(Who, Text, Text); break;
	case A37::CueKind::Sheets: bSheets = true; for (const TObjectPtr<AActor>& S : Sheets) { Shown(S, true); } Sound(TEXT("Sheets"), Sheets.Num() > 1 && Sheets[1] != nullptr ? Sheets[1]->GetActorLocation() : GetActorLocation(), 0.8f); break;
	case A37::CueKind::Faces: bFaces = true; break;
	case A37::CueKind::Light:
		bLight = true;
		for (const TObjectPtr<ALight>& L : Lanterns) { if (L != nullptr) { L->GetLightComponent()->SetVisibility(false); } }
		for (const TObjectPtr<AActor>& G : LanternGlass)
		{
			if (UStaticMeshComponent* Glass = G != nullptr ? G->FindComponentByClass<UStaticMeshComponent>() : nullptr) { Glass->SetCustomPrimitiveDataFloat(0, 0.f); }
		}
		if (UStaticMeshComponent* Its = LampGlass != nullptr ? LampGlass->FindComponentByClass<UStaticMeshComponent>() : nullptr) { Its->SetCustomPrimitiveDataFloat(0, 9000.f); }
		if (Lamp != nullptr) { Lamp->GetLightComponent()->SetVisibility(true); Lamp->GetLightComponent()->SetIntensity(LampCandela); Sound(TEXT("LampOn"), Lamp->GetActorLocation(), 0.8f); }
		break;
	case A37::CueKind::Later:
		if (bStreet) { break; }
		Keep(*(FString(LaidAs37) + UTF8_TO_TCHAR(Table.Write().c_str())));
		Keep(*(FString(FaceAs37) + UTF8_TO_TCHAR(A37::Name(In.Chosen))));
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.7: on to the stall with %s, said by %s"), UTF8_TO_TCHAR(Table.Write().c_str()), UTF8_TO_TCHAR(A37::Name(In.Chosen)));
		Ends(Who, TEXT("SIX O'CLOCK"));
		break;
	case A37::CueKind::Live: bLive = true; ShowPicture(TEXT("Live")); break;
	case A37::CueKind::Lamps: RimFor = 0.f; Sound(TEXT("RimOn"), Here(RimAt), 1.f); break;
	case A37::CueKind::Done:
		Keep(TEXT("M37_Five_days"));
		Ends(Who, TEXT("THE STORY BREAKS\nFIVE DAYS"));
		break;
	}
}

void ATDMissionNews::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	TickThings(DeltaSeconds, Who);
	TickStone(DeltaSeconds, Who);
	TickHands(Who);
	TickStall(DeltaSeconds, Who);
	if (!bStreet && LastStep >= EStep::Stall) { OpenSpots(Who); return; }        // it goes on in another place
	for (int32 I = 0; I < S37::Sentences; ++I)
	{
		In.Laid[I] = Table.Get(static_cast<S37::Sentence>(I));
		In.bOpen[I] = Table.CanStillStand(static_cast<S37::Sentence>(I));
	}
	In.bSpoken = IsSpoken(Who);
	In.bBusy = IsBusy(Who);
	for (const A37::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	In.bTried = false;
	In.Up = S37::Thing::Count;
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		if (LastStep != EStep::Lamp) { InHandNow = -1; }
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.7 step: %s; %s"), UTF8_TO_TCHAR(A37::StepName(LastStep)), *Tells());
	}
	OpenSpots(Who);
}

// ------------------------------------------------------------------ TD_M37
FString ATDMissionNews::Tells() const
{
	return FString::Printf(TEXT("step %s, he at %s, in his hand %s, on the sheets %s, %d stand, %d refused, face %s, lines %.2f for %.1f s"), UTF8_TO_TCHAR(A37::StepName(Logic.GetStep())), *Him.ToString(),
		UTF8_TO_TCHAR((InHandNow >= 0 ? S37::Name(static_cast<S37::Thing>(InHandNow)) : "nothing")), UTF8_TO_TCHAR(Table.Write().c_str()), Table.Standing(), Table.Doubts(), UTF8_TO_TCHAR(A37::Name(In.Chosen)), Shows, In.Seen);
}

bool ATDMissionNews::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep To = A37::StepFromName(TCHAR_TO_UTF8(*Name));
	if (To == EStep::Done || (To >= EStep::Stall) != bStreet) { return false; }
	if (To > EStep::Table && !bStreet)
	{
		Table.Read(Usual37);
		for (int32 I = 0; I < S37::Sentences; ++I)
		{
			const S37::Pair P = Table.Get(static_cast<S37::Sentence>(I));
			LiesOn[static_cast<int32>(P.A)] = 2 * I;
			LiesOn[static_cast<int32>(P.B)] = 2 * I + 1;
		}
	}
	if (To > EStep::Face && In.Chosen == EFace::Count) { In.Chosen = EFace::Priya; }
	if (To == EStep::Answer) { StoodFor = 90.f; }
	for (const A37::Cue& C : Logic.GoTo(To)) { Act(C, Who); }
	LastStep = Logic.GetStep();
	return true;
}

int32 ATDMissionNews::AutoFrom(const TArray<FString>& Words)
{
	(void)Words;
	AutoTry = 0;
	static const int32 From37[] = {0, 10, 30, 40, 60, 70, 99};
	return From37[static_cast<int32>(Logic.GetStep())];
}

void ATDMissionNews::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	if (AutoWait > 0.f && AutoStage != 40) { return; }           // at 40 he turns round all the time
	using S37::Thing;
	// first a mistake of each kind, then what stands
	static const struct { Thing What; int32 Sheet; } Plan37[] = {{Thing::Rope, 2}, {Thing::Film, 2}, {Thing::Notebook, 0}, {Thing::Slate, 0}, {Thing::Core, 0}, {Thing::Bolt, 1}, {Thing::Report, 1}, {Thing::Paper, 2}};
	const FVector AtTable = Places.Num() > 2 ? FVector(Places[2].X, Places[2].Y + 0.75, 0.0) : FVector::ZeroVector;
	switch (AutoStage)
	{
	case 0: if (Hana != nullptr) { AutoLook(Who, Hana->GetActorLocation() + FVector(0.0, 0.0, 30.0)); } AutoNext(4.f); break;
	case 1: AutoShot(TEXT("Hana Lee")); AutoNext(1.f); break;
	case 2: if (AutoUntil(LastStep >= EStep::Table, 120.f)) { AutoStage = 10; AutoClock = 0.f; } break;
	case 10: if (AutoWalk(Who, AtTable, 24.0, 20.f)) { AutoLook(Who, Here(Places.Num() > 3 ? (Places[2] + Places[3]) * 0.5 : AtTable)); AutoNext(1.5f); } break;
	case 11: AutoShot(TEXT("three sentences")); AutoNext(0.5f); break;
	case 12:
	{
		if (LastStep > EStep::Table || AutoTry >= UE_ARRAY_COUNT(Plan37)) { AutoStage = 20; AutoClock = 0.f; break; }
		const int32 What = static_cast<int32>(Plan37[AutoTry].What);
		AutoDo(Who, ThingSpots.IsValidIndex(What) ? ThingSpots[What].Get() : nullptr, InHandNow == What, TEXT("takes it up"), 2.6f);
		break;
	}
	case 13: if (AutoTry == 0 || AutoTry == 4) { AutoShot(TEXT("in his hand")); } AutoNext(0.4f); break;
	case 14:
	{
		const int32 Sheet = Plan37[AutoTry].Sheet;
		AutoDo(Who, SheetSpots.IsValidIndex(Sheet) ? SheetSpots[Sheet].Get() : nullptr, InHandNow < 0, TEXT("lays it down"), 3.4f);
		break;
	}
	case 15: ++AutoTry; AutoStage = 12; AutoClock = 0.f; break;
	case 20: AutoLook(Who, Here(Places.Num() > 3 ? (Places[2] + Places[3]) * 0.5 : AtTable)); AutoNext(1.f); break;
	case 21: AutoShot(TEXT("who else says so")); AutoNext(1.f); break;
	case 22: if (AutoUntil(LastStep >= EStep::Face, 60.f)) { AutoStage = 30; AutoClock = 0.f; } break;
	case 30: if (AutoUntil(bFaces, 60.f)) { AutoNext(1.f); } break;
	case 31: AutoShot(TEXT("who says it")); AutoNext(0.5f); break;
	case 32: AutoDo(Who, FaceSpots.IsValidIndex(0) ? FaceSpots[0].Get() : nullptr, In.Chosen != EFace::Count, TEXT("asks her"), 2.f); break;
	case 33: if (AutoUntil(LastStep >= EStep::Lamp, 60.f)) { AutoStage = 40; AutoClock = 0.f; } break;
	case 40:
		// turns round until the lines can be seen
		if (Shows < S37::RakeGood)
		{
			if (AController* Mine = Who->GetController()) { FRotator View = Mine->GetControlRotation(); View.Yaw += 24.0 * DeltaSeconds; View.Pitch = -6.0; Mine->SetControlRotation(View); }
			AutoUntil(false, 40.f);
		}
		else if (In.Seen > 1.6) { AutoNext(0.f); }
		break;
	case 41: AutoShot(TEXT("don't breathe")); AutoNext(1.f); break;
	case 42: if (AutoUntil(LastStep >= EStep::Stall, 60.f)) { AutoStage = 90; AutoClock = 0.f; } break;
	case 60: AutoShot(TEXT("the cabbages")); AutoNext(1.f); break;
	case 61: if (AutoWalk(Who, StallAt, 40.0, 30.f)) { if (Telly != nullptr) { AutoLook(Who, Telly->GetActorLocation() + FVector(0.0, 0.0, 16.0)); } AutoNext(12.f); } break;
	case 62: AutoShot(TEXT("six o'clock")); AutoNext(30.f); break;
	case 63: AutoShot(TEXT("thirty people")); AutoNext(1.f); break;
	case 64: if (AutoUntil(LastStep >= EStep::Answer, 160.f)) { AutoStage = 70; AutoClock = 0.f; } break;
	case 70: if (AutoUntil(bLive, 40.f)) { AutoNext(3.f); } break;
	case 71: AutoShot(TEXT("he understands everybody")); AutoNext(1.f); break;
	case 72: if (AutoUntil(RimFor > 2.f, 90.f)) { AutoLook(Who, Here(RimAt)); AutoNext(1.5f); } break;
	case 73: AutoShot(TEXT("all the lamps on the rim")); AutoNext(1.f); break;
	case 74: AutoLook(Who, Here(FVector(-4.0, 0.3, 1.45))); AutoNext(1.6f); break;
	case 75: AutoShot(TEXT("a street full of people")); AutoNext(1.f); break;
	case 76: if (AutoUntil(LastStep >= EStep::Done, 90.f)) { AutoStage = 90; AutoClock = 0.f; } break;
	default: AutoEnds(Who, UTF8_TO_TCHAR(A37::StepName(LastStep))); break;
	}
}
