// THE DROP - mission 4.1. See TDMissionSupplies.h.
#include "Mission/TDMissionSupplies.h"

#include "Body/TDColdComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/DecalComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Light.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Rope/TDRopeVisual.h"
#include "TDCharacter.h"
#include "UI/TDGameInstance.h"

namespace
{
	namespace A41 = TD::Mission::Supplies41;
	namespace D41 = TD::Dive;
	namespace W41 = TD::Winding;

	FAutoConsoleCommandWithWorldAndArgs CommandM41(TEXT("TD_M41"), TEXT("Mission 4.1: TD_M41 step | goto <step> | auto [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionSupplies> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m41] no mission 4.1 in this level"));
		}));

	constexpr double Foot41 = 118.0;
	constexpr float SoundTakes41 = 0.36f;                     // s down the shaft
	constexpr double OutOfSight41 = 34.0;                     // m that the hook has to be up
	const FVector Mouth41(0.65, 0.0, -0.4);                   // where the rope goes over the edge

	W41::Load Heavy41(int32 Which)
	{
		W41::Load L;
		if (Which == 5) { L.Kg = 72.0; L.Half = 0.20; L.High = 1.25; L.Area = 0.30; }
		else if (Which == 4) { L.Kg = 24.0; }
		return L;
	}
	const TCHAR* const Called41[] = {TEXT("a small cylinder"), TEXT("a large cylinder"), TEXT("oxygen"), TEXT("a tub of lime"), TEXT("a reel of line"), TEXT("two lamps"), TEXT("a mask")};
}

ATDMissionSupplies::ATDMissionSupplies()
{
	Number = TEXT("4.1");
	Short = TEXT("m41");
	Id = TEXT("M41");
	Sounds = TEXT("Supplies41");
}

void ATDMissionSupplies::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

void ATDMissionSupplies::BeginPlay()
{
	Super::BeginPlay();
	TArray<ATDMissionSpot*> Mine = {AskSpot.Get(), PullSpot.Get(), HookSpot.Get(), TinSpot.Get()};
	for (const TObjectPtr<ATDMissionSpot>& S : KitSpots) { Mine.Add(S.Get()); }
	OwnSpots(Mine);
	for (const TObjectPtr<AActor>& K : Kit) { Homes.Add(K != nullptr ? K->GetActorTransform() : FTransform::Identity); }
	bOnSheet.Init(false, Kit.Num());
	KitAt.Init(0.f, Kit.Num());
	for (AActor* Hidden : {LoadThree.Get(), LoadFour.Get(), LoadFive.Get(), Tin.Get(), LoadGlow.Get()}) { Shown(Hidden, false); }
	for (const TObjectPtr<AActor>& L : MouthLamps) { Shown(L, false); }
	for (ALight* L : {LoadLamp.Get(), MouthLight.Get()}) { if (L != nullptr) { L->GetLightComponent()->SetVisibility(false); } }
	if (PullHandle != nullptr) { HandleHome = PullHandle->GetActorLocation(); }
	if (Drawing != nullptr)
	{
		if (UDecalComponent* D = Drawing->FindComponentByClass<UDecalComponent>()) { Wet = D->CreateDynamicMaterialInstance(); }
		else if (UStaticMeshComponent* M = Drawing->FindComponentByClass<UStaticMeshComponent>()) { Wet = M->CreateDynamicMaterialInstance(0); }
		if (Wet != nullptr) { Wet->SetScalarParameterValue(TEXT("Drawn"), 0.f); }
	}
	Line = TDRopeVisual::Make(this, TEXT("Line41"));
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.1: Lena %s, Dr Shah %s, %d things with %d spots and %d places, drawing %s, plates %s %s, loads %s %s %s, handle %s, tin %s, %d lamps round the mouth"), *GetNameSafe(Lena), *GetNameSafe(Priya),
		Kit.Num(), KitSpots.Num(), KitPlaces.Num(), Wet != nullptr ? TEXT("there") : TEXT("missing"), *GetNameSafe(PlateA), *GetNameSafe(PlateB), *GetNameSafe(LoadThree), *GetNameSafe(LoadFour), *GetNameSafe(LoadFive),
		*GetNameSafe(PullHandle), *GetNameSafe(Tin), MouthLamps.Num());
}

void ATDMissionSupplies::Bound(ATDCharacter* Who)
{
	(void)Who;
	Logic = A41::Mission();
	In = A41::Input();
	LastStep = EStep::Empty;
}

void ATDMissionSupplies::Keep(const FString& What) const
{
	if (UTDGameInstance* Game = GetWorld()->GetGameInstance<UTDGameInstance>()) { Game->Remember(FName(*What)); }
}

// ------------------------------------------------------------------ what goes down
void ATDMissionSupplies::Lay(int32 I, bool bThere)
{
	if (!Kit.IsValidIndex(I) || Kit[I] == nullptr || bOnSheet[I] == bThere) { return; }
	bOnSheet[I] = bThere;
	const bool bSteel = KitIs.IsValidIndex(I) && KitIs[I] <= static_cast<int32>(D41::Item::Oxygen);
	Sound(bSteel ? TEXT("TakeSteel") : TEXT("Take"), Kit[I]->GetActorLocation(), 0.55f, FMath::FRandRange(0.93f, 1.07f));
	if (KitSpots.IsValidIndex(I) && KitSpots[I] != nullptr) { KitSpots[I]->Verb = FText::FromString(bThere ? TEXT("Put back") : TEXT("Lay on the sheet")); }
}

void ATDMissionSupplies::TickKit(float DeltaSeconds)
{
	if (DrawFor >= 0.f && DrawFor < 9.f)
	{
		DrawFor += DeltaSeconds;
		if (Wet != nullptr) { Wet->SetScalarParameterValue(TEXT("Drawn"), FMath::Clamp(DrawFor / 7.5f, 0.f, 1.f)); }
	}
	In.Laid = D41::Plan();
	for (int32 I = 0; I < Kit.Num(); ++I)
	{
		if (Kit[I] == nullptr || !KitIs.IsValidIndex(I)) { continue; }
		const D41::Item What = static_cast<D41::Item>(FMath::Clamp(KitIs[I], 0, static_cast<int32>(D41::Item::Count) - 1));
		if (bOnSheet[I]) { In.Laid[What] += What == D41::Item::Lamp ? 2 : 1; }
		const float To = bOnSheet[I] ? 1.f : 0.f;
		if (KitAt[I] == To || !KitPlaces.IsValidIndex(I)) { continue; }
		const float Was = KitAt[I];
		KitAt[I] = FMath::FInterpConstantTo(Was, To, DeltaSeconds, 2.1f);
		const float S = FMath::SmoothStep(0.f, 1.f, KitAt[I]);
		const FVector Place = Here(KitPlaces[I]);
		const FQuat Lies = FRotator(0.0, GetActorRotation().Yaw + (KitYaws.IsValidIndex(I) ? KitYaws[I] : 0.f), 0.0).Quaternion() * FRotator(Homes[I].Rotator().Pitch, 0.0, Homes[I].Rotator().Roll).Quaternion();
		const FVector At = FMath::Lerp(Homes[I].GetLocation(), Place, S) + FVector(0.0, 0.0, 26.0 * FMath::Sin(PI * S));
		Kit[I]->SetActorLocationAndRotation(At, FQuat::Slerp(Homes[I].GetRotation(), Lies, S), false, nullptr, ETeleportType::TeleportPhysics);
		if (KitSpots.IsValidIndex(I) && KitSpots[I] != nullptr) { KitSpots[I]->SetActorLocation(At + FVector(0.0, 0.0, 9.0)); }
		if (KitAt[I] == To)
		{
			const bool bSteel = What <= D41::Item::Oxygen;
			Sound(To > 0.5f ? (bSteel ? TEXT("LaySteel") : TEXT("Lay")) : TEXT("Back"), At, 0.7f, FMath::FRandRange(0.92f, 1.06f));
		}
	}
	In.Comes = In.Laid;
	for (int32 I = 0; I < static_cast<int32>(D41::Item::Count); ++I) { In.Comes.Has[I] = FMath::Max(0, In.Laid.Has[I] - Broken.Has[I]); }
}

// She comes over to the sheet while he looks somewhere else.
void ATDMissionSupplies::TickLena(const ATDCharacter* Who)
{
	if (bBySheet || LastStep != EStep::Lay || Lena == nullptr) { return; }
	const FVector Eyes = Who->GetPawnViewLocation(), Looks = Who->GetControlRotation().Vector();
	const auto Sees = [&](const FVector& At) { return FVector::DotProduct((At + FVector(0.0, 0.0, 60.0) - Eyes).GetSafeNormal(), Looks) > 0.45; };
	if (Logic.GetClock() < 25.0 && (Sees(Lena->GetActorLocation()) || Sees(Here(LenaBySheet)) || FVector::Dist2D(Eyes, Here(LenaBySheet)) < 90.0)) { return; }
	bBySheet = true;
	Stands(Lena, LenaBySheet, LenaBySheetYaw);
}

// What a fall off a timber costs: of the second bag the lamps and masks, of the steel a cylinder. Three days of soup do not mind.
void ATDMissionSupplies::Breaks()
{
	if (Which < 4) { return; }
	static const D41::Item Bag[] = {D41::Item::Lamp, D41::Item::Mask, D41::Item::Lamp, D41::Item::Reel};
	const D41::Item What = Which == 4 ? Bag[Breaking % 4] : In.Comes[D41::Item::Small] > 0 ? D41::Item::Small : D41::Item::Large;
	++Breaking;
	++Broken[What];
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.1: %s is broken"), UTF8_TO_TCHAR(D41::Name(What)));
}

// ------------------------------------------------------------------ the shaft
void ATDMissionSupplies::ToFoot(ATDCharacter* Who)
{
	bBelow = true;
	In.bAtFoot = true;
	for (AActor* Half : {PlateA.Get(), PlateB.Get()}) { if (Half != nullptr) { Half->SetActorRotation(FRotator(Half == PlateA.Get() ? -104.0 : -104.0, GetActorRotation().Yaw, 0.0)); } }
	Goes(Who, FootAt, FootAt + FVector(1.6, 1.1, 1.7));
	Stands(Lena, LenaBelow, 180.0);
	Stands(Priya, PriyaBelow, 176.0);
	if (Who->HeadLamp != nullptr)
	{
		Who->HeadLamp->SetMode(TD::Gear::LampMode::White);
		Who->HeadLamp->SetDarkestExposure(-1.4f);
	}
	if (Who->Cold != nullptr) { Who->Cold->AirC = 9.f; Who->Cold->WindKmh = 0.f; }
	Underfoot(Who, 3);
}

void ATDMissionSupplies::Comes(int32 No)
{
	// what came before stands with the others by now
	if (AActor* Last = Carried(Which); Last != nullptr && LoadRests.IsValidIndex(Which - 3))
	{
		Last->SetActorLocationAndRotation(Here(LoadRests[Which - 3] + FVector(0.0, 0.0, Heavy41(Which).High)), FRotator(0.0, 40.0 * Which, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
	}
	Which = No;
	Breaking = 0;
	In.bLoose = In.bUp = In.bRead = false;
	bClears = false;
	HookUp = HookMs = 0.0;
	Leans = 0.f;
	Since = -1.0;
	const W41::Shaft Shaft = W41::Brendan();
	if (No == 3) { On = MakeUnique<W41::Rope>(Shaft, Heavy41(No), 90.2, 0.35, 0.5 * PI); }
	else { On = MakeUnique<W41::Rope>(W41::Sent(Shaft, Heavy41(No), 64.0, 88.6, No == 4 ? 0.45 : 0.38, FMath::RandRange(0, 1000))); }
	Shown(Carried(No), true);
	if (AActor* It = Carried(No)) { It->SetActorEnableCollision(false); }
	LampOn(true);
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.1: load %d is on the rope at %.1f m"), No, On->Foot());
}

void ATDMissionSupplies::LampOn(bool bOn) const
{
	Shown(LoadGlow, bOn);
	if (LoadLamp == nullptr) { return; }
	LoadLamp->GetLightComponent()->SetVisibility(bOn);
	LoadLamp->GetLightComponent()->SetIntensity(LoadCandela);
}

void ATDMissionSupplies::Pull()
{
	PullFor = 0.f;
	In.bPulled = true;
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.1: a ring%s"), bAtHandle && BoundTo.IsValid() && BoundTo->Interaction->GetFocus() == nullptr ? TEXT(", looking elsewhere") : TEXT(""));
	Bells.Add(SoundTakes41);
	if (PullHandle != nullptr) { Sound(TEXT("Pull"), PullHandle->GetActorLocation(), 0.8f, FMath::FRandRange(0.95f, 1.05f)); }
	if (On.IsValid() && LastStep >= EStep::Three) { On->Ring(); }
}

void ATDMissionSupplies::TickLoad(float DeltaSeconds, const ATDCharacter* Who)
{
	if (Since >= 0.0) { Since += DeltaSeconds; }
	if (PullFor >= 0.f)
	{
		PullFor += DeltaSeconds;
		const float Dips = PullFor < 0.07f ? PullFor / 0.07f : FMath::Max(0.f, 1.f - (PullFor - 0.07f) / 0.18f);
		if (PullHandle != nullptr) { PullHandle->SetActorLocation(HandleHome - FVector(0.0, 0.0, 8.0 * Dips)); }
		if (Dips <= 0.f && PullFor > 0.1f) { PullFor = -1.f; }
	}
	for (int32 I = Bells.Num() - 1; I >= 0; --I)
	{
		if ((Bells[I] -= DeltaSeconds) <= 0.f) { Sound(TEXT("BellFar"), Here(FVector(0.5, 0.0, -104.0)), 0.9f, 1.f); Bells.RemoveAt(I); }
	}
	if (!On.IsValid()) { return; }
	const bool bCode = LastStep >= EStep::Three, bMine = !In.bLoose;
	AActor* It = Carried(Which);
	for (const W41::Event& E : On->Tick(DeltaSeconds, bMine && LastStep == EStep::Five ? A41::Draught(Since) : 0.0))
	{
		if (E.Is == W41::What::Rang) { if (bCode) { In.Rang = E.Index; UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.1: %d rings"), E.Index); } continue; }
		if (!bMine) { continue; }
		const FVector Where = Here(FVector(On->GetX(), On->GetY(), -On->Foot()));
		const TCHAR* Hears = nullptr;
		switch (E.Is)
		{
		case W41::What::Struck:
			In.bStruck = true;
			Hears = Which == 5 ? TEXT("KnockSteel") : TEXT("Knock");
			if (!bCode) { On->Let(W41::Does::Rests); }                 // without the bell somebody else calls out for him
			break;
		case W41::What::FromBelow: Hears = TEXT("Knock"); break;
		case W41::What::Tipped: In.bTipped = true; Breaks(); Hears = TEXT("Tip"); Leans = 26.f; break;
		case W41::What::Lifted: In.bLifted = true; Hears = TEXT("Scrape"); break;
		case W41::What::Scraped: Hears = TEXT("Scrape"); break;
		case W41::What::Passed: In.bPassed = true; break;
		case W41::What::Landed: In.bLanded = true; Hears = Which == 5 ? TEXT("LandSteel") : TEXT("Land"); break;
		default: break;
		}
		if (Hears != nullptr) { Sound(Hears, Where, FMath::Clamp(0.55f + 0.4f * static_cast<float>(E.Hard), 0.4f, 1.f), FMath::FRandRange(0.95f, 1.05f)); }
		if (E.Is != W41::What::Scraped && E.Is != W41::What::Moves && E.Is != W41::What::Stops)
		{
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.1: load %d %s %d at %.1f m, %.2f"), Which, E.Is == W41::What::Struck ? TEXT("stands on timber") : E.Is == W41::What::Tipped ? TEXT("has fallen off") : E.Is == W41::What::Passed ? TEXT("is past") :
				E.Is == W41::What::Landed ? TEXT("is down") : E.Is == W41::What::Lifted ? TEXT("is off") : TEXT("sticks under"), E.Index, On->Foot(), E.Hard);
		}
	}
	const double High = Heavy41(Which).High;
	In.Depth = On->Foot();
	In.bFree = On->IsStill() && On->SitsOn() < 0 && !On->IsDown();
	In.bStands = On->SitsOn() >= 0;
	In.bUnder = bMine && FVector::Dist2D(Him, FVector(On->GetX(), On->GetY(), 0.0)) < 0.5 && Him.Z < -117.0;
	if (bMine)
	{
		HangsAt = FVector(On->GetX(), On->GetY(), -(On->Foot() - High));
		// on a timber it leans towards the side to which it will go
		Leans = FMath::FInterpTo(Leans, On->SitsOn() >= 0 ? static_cast<float>(4.0 + 12.0 * FMath::Min(On->Slack() / 1.3, 1.0)) : 0.f, DeltaSeconds, On->SitsOn() >= 0 ? 3.f : 1.6f);
		if (It != nullptr) { It->SetActorLocationAndRotation(Here(HangsAt), (FRotator(Leans, GetActorRotation().Yaw, 0.0).Quaternion() * FRotator(0.0, FMath::RadiansToDegrees(On->Turn()), 0.0).Quaternion()).Rotator(), false, nullptr, ETeleportType::TeleportPhysics); }
		// under its foot as long as it hangs, beside it when it stands
		const double Under = On->Foot() + 0.13, Beside = FMath::Clamp((Under - (Foot41 - 0.25)) / 0.25, 0.0, 1.0);
		const FVector Glows = Here(FVector(On->GetX() - 0.34 * Beside, On->GetY() + 0.10 * Beside, -FMath::Min(Under, Foot41 - 0.07)));
		if (LoadLamp != nullptr) { LoadLamp->SetActorLocation(Glows); }
		if (LoadGlow != nullptr) { LoadGlow->SetActorLocation(Glows); }
	}
	else if (bClears)
	{
		HookMs = FMath::Min(HookMs + 1.2 * DeltaSeconds, 4.2);
		HookUp += HookMs * DeltaSeconds;
		if (HookUp > OutOfSight41 && !In.bUp) { In.bUp = true; LampOn(false); }
	}
	if (In.bLoose && In.Rang == 1 && LastStep == EStep::Three) { bClears = true; }
	if (HookSpot != nullptr && bMine) { HookSpot->SetActorLocation(Here(HangsAt + FVector(0.0, 0.0, -0.06))); }

	TArray<FTransform> Pieces;
	const FVector End = bMine ? HangsAt : HangsAt + FVector(0.0, 0.0, 0.25 + HookUp);
	if (bBelow && End.Z < Mouth41.Z - 1.0) { TDRopeVisual::AddRope({Here(End), Here(Mouth41)}, 1.1, Pieces); TDRopeVisual::AddKnot(Here(End + FVector(0.0, 0.0, 0.05)), FVector::UpVector, 1.1, Pieces); }
	TDRopeVisual::Show(Line, Pieces);
	(void)Who;
}

void ATDMissionSupplies::TickMouth(float DeltaSeconds)
{
	if (LitFor < 0.f) { return; }
	const int32 Was = FMath::FloorToInt(LitFor / 0.62f);
	LitFor += DeltaSeconds;
	const int32 Now = FMath::Min(FMath::FloorToInt(LitFor / 0.62f), MouthLamps.Num());
	for (int32 I = Was; I < Now; ++I)
	{
		if (!MouthLamps.IsValidIndex(I)) { continue; }
		Shown(MouthLamps[I], true);
		Sound(TEXT("LampOn"), Here(FVector(0.6, 0.0, -112.0)), 0.35f, FMath::FRandRange(0.92f, 1.08f));
	}
	if (MouthLight != nullptr && MouthLamps.Num() > 0)
	{
		MouthLight->GetLightComponent()->SetVisibility(Now > 0);
		MouthLight->GetLightComponent()->SetIntensity(MouthCandela * Now / MouthLamps.Num());
	}
	In.bLit = LitFor > 0.62f * MouthLamps.Num() + 0.5f;
}

void ATDMissionSupplies::TickSounds()
{
	const float Up = bBelow && DarkFor < 0.f ? 1.f : 0.f;
	const double Wind = bBelow ? A41::Draught(Since) : 0.0;
	const FVector Shaft = Here(FVector(1.2, 0.0, -112.0));
	Loop(TEXT("Shaft/Air"), Shaft, Up * static_cast<float>(FMath::Clamp(Wind / 2.6, 0.0, 1.0)) * 0.45f);
	Loop(TEXT("Shaft/Gale"), Shaft, Up * static_cast<float>(FMath::Clamp(-Wind / 13.0, 0.0, 1.0)), static_cast<float>(0.86 + 0.012 * FMath::Max(-Wind, 0.0)));
	Loop(TEXT("Shaft/Organ"), Here(FVector(0.5, 0.0, -80.0)), Up * static_cast<float>(FMath::Clamp((-Wind - 4.0) / 5.0, 0.0, 1.0)) * 0.32f);
	const double Runs = On.IsValid() && !In.bLoose ? FMath::Abs(On->Runs()) : bClears && !In.bUp ? HookMs : 0.0;
	Loop(TEXT("RopeRuns"), On.IsValid() ? Here(FVector(On->GetX(), On->GetY(), FMath::Max(-On->Foot() + 2.0, -114.0))) : Shaft, Up * static_cast<float>(FMath::Clamp(Runs, 0.0, 1.0)) * 0.5f, static_cast<float>(0.8 + 0.12 * FMath::Min(Runs, 4.0)));
}

// ------------------------------------------------------------------ spots
void ATDMissionSupplies::OpenSpots()
{
	const bool bLays = LastStep == EStep::Lay && bKit;
	for (int32 I = 0; I < KitSpots.Num(); ++I) { Open(KitSpots[I], bLays && KitAt.IsValidIndex(I) && KitAt[I] == (bOnSheet[I] ? 1.f : 0.f)); }
	Open(AskSpot, bLays && bBySheet && !In.bSpoken);
	Open(PullSpot, bBelow && bHandle);
	Open(HookSpot, bBelow && On.IsValid() && On->IsDown() && !In.bLoose && LastStep >= EStep::Three && LastStep <= EStep::Five);
	Open(TinSpot, bGave && !In.bRead && LastStep == EStep::Four);
}

void ATDMissionSupplies::HandleSpot(ATDMissionSpot* Spot)
{
	if (Spot == nullptr) { return; }
	if (const int32 I = KitSpots.IndexOfByKey(Spot); I != INDEX_NONE && bOnSheet.IsValidIndex(I)) { Lay(I, !bOnSheet[I]); }
	else if (Spot == AskSpot)
	{
		In.bAsked = true;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.1: he asks her about %s, %.1f kg"), UTF8_TO_TCHAR(D41::Write(In.Laid).c_str()), In.Laid.Weighs());
	}
	else if (Spot == PullSpot) { Pull(); }
	else if (Spot == HookSpot)
	{
		In.bLoose = true;
		Sound(TEXT("Unhook"), Spot->GetActorLocation(), 0.8f);
		if (AActor* It = Carried(Which)) { It->SetActorEnableCollision(true); }
	}
	else if (Spot == TinSpot) { In.bRead = true; Sound(TEXT("Tin"), Spot->GetActorLocation(), 0.7f); }
}

// ------------------------------------------------------------------ cues
void ATDMissionSupplies::Act(const A41::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A41::CueKind::Say:
	case A41::CueKind::There: Says(Who, Text, false); break;
	case A41::CueKind::Radio:
		Says(Who, Text, true);
		// Moss has passed it on: too late
		if (Text == TEXT("M41_Moss_Relay") && On.IsValid()) { On->Let(W41::Does::Rests); }
		break;
	case A41::CueKind::Prompt: Prompts(Who, Text.Replace(TEXT("{ring}"), TEXT("[E]")), Text.Replace(TEXT("{ring}"), TEXT("(X)"))); break;
	case A41::CueKind::Cup: DrawFor = 0.f; if (Drawing != nullptr) { Sound(TEXT("Cup"), Drawing->GetActorLocation(), 0.6f); } break;
	case A41::CueKind::Kit: bKit = true; break;
	case A41::CueKind::Down:
		Fade(0.f, 1.f, 1.6f, true);
		Card(TEXT("BRENDAN SHAFT\n118 METRES DOWN"));
		DarkFor = 6.5f;
		break;
	case A41::CueKind::Lets: Comes(3); On->Let(W41::Does::Lowers); break;
	case A41::CueKind::Handle: bHandle = true; break;
	case A41::CueKind::Rope: Comes(FCString::Atoi(*Text)); break;
	case A41::CueKind::Tin:
		bGave = true;
		if (Tin != nullptr)
		{
			// what is written on it can be read by whoever stands before him
			const FVector Lies = Here(FVector(HangsAt.X + 0.42, HangsAt.Y - 0.24, -Foot41 + 0.006));
			Tin->SetActorLocationAndRotation(Lies, FRotator(0.0, (Who->GetActorLocation() - Lies).Rotation().Yaw + 9.0, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
		}
		if (TinSpot != nullptr) { TinSpot->SetActorLocation(Here(FVector(HangsAt.X + 0.42, HangsAt.Y - 0.24, -Foot41 + 0.09))); }
		Shown(Tin, true);
		Sound(TEXT("Tin"), Here(FVector(HangsAt.X + 0.42, HangsAt.Y - 0.24, -Foot41)), 0.6f);
		break;
	case A41::CueKind::Lamps: LitFor = 0.f; break;
	case A41::CueKind::Clears: bClears = true; break;
	case A41::CueKind::Air: Since = 0.0; break;
	case A41::CueKind::Answer: Sound(TEXT("Answer"), Here(FVector(0.6, 0.0, -108.0)), 1.f); break;
	case A41::CueKind::Done:
	{
		// if something is missing, they send another one after it
		const D41::Plan Has = D41::Judge(D41::Passage(), In.Comes).bOk ? In.Comes : In.Laid;
		Keep(FString(TEXT("Dive_")) + UTF8_TO_TCHAR(D41::Write(Has).c_str()));
		Keep(TEXT("M41_Blue_watch"));
		Ends(Who, TEXT("LAST SUPPLIES\nEVERYTHING TWICE. AND ONCE MORE."));
		break;
	}
	}
}

void ATDMissionSupplies::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	if (DarkFor >= 0.f)
	{
		DarkFor -= DeltaSeconds;
		if (DarkFor < 3.4f && !bBelow) { ToFoot(Who); }
		if (DarkFor < 0.f) { DarkFor = -1.f; Card(FString()); Fade(1.f, 0.f, 2.2f, false); }
	}
	TickKit(DeltaSeconds);
	TickLena(Who);
	TickLoad(DeltaSeconds, Who);
	TickMouth(DeltaSeconds);
	TickSounds();
	// one hand stays on the handle while he stands at it: he has to look up the shaft when he rings
	if (const bool bAt = bBelow && bHandle && DarkFor < 0.f && HomeIn <= 0.f && FVector::Dist2D(Who->GetActorLocation(), HandleHome) < 130.0; bAt != bAtHandle)
	{
		bAtHandle = bAt;
		if (bAt)
		{
			TWeakObjectPtr<ATDMissionSupplies> Mine(this);
			Who->Interaction->SetFallbackInteract([Mine]() { if (!Mine.IsValid()) { return false; } Mine->Pull(); return true; });
		}
		else { Who->Interaction->ClearFallbackInteract(); }
	}
	In.bNearWire = bBelow && PullHandle != nullptr && FVector::Dist(Who->GetPawnViewLocation(), HandleHome) < 230.0;
	In.bLooksUp = bBelow && Who->GetControlRotation().GetNormalized().Pitch > 50.0 && Him.X < 3.0;
	In.bSpoken = IsSpoken(Who);
	In.bBusy = IsBusy(Who) || DarkFor >= 0.f;
	for (const A41::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	In.bAsked = In.bPulled = In.bStruck = In.bTipped = In.bLifted = In.bPassed = In.bLanded = false;
	In.Rang = 0;
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 4.1 step: %s; %s"), UTF8_TO_TCHAR(A41::StepName(LastStep)), *Tells());
	}
	OpenSpots();
}

// ------------------------------------------------------------------ TD_M41
FString ATDMissionSupplies::Tells() const
{
	return FString::Printf(TEXT("step %s, he at %s, on the sheet %s (%.1f kg, %d wrong), load %d at %.1f m, x %.2f, %s%s%s, broken %s"), UTF8_TO_TCHAR(A41::StepName(Logic.GetStep())), *Him.ToCompactString(), UTF8_TO_TCHAR(D41::Write(In.Laid).c_str()),
		In.Laid.Weighs(), Logic.GetWrong(), Which, On.IsValid() ? On->Foot() : 0.0, On.IsValid() ? On->GetX() : 0.0, On.IsValid() && On->IsStill() ? TEXT("still") : TEXT("moving"), In.bStands ? TEXT(", on a timber") : TEXT(""), In.bLoose ? TEXT(", unhooked") : TEXT(""),
		UTF8_TO_TCHAR(D41::Write(Broken).c_str()));
}

bool ATDMissionSupplies::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep To = A41::StepFromName(TCHAR_TO_UTF8(*Name));
	if (To == EStep::Done) { return false; }
	if (To > EStep::Lay && In.Laid.Weighs() <= 0.0)
	{
		D41::Plan Left = D41::Least(D41::Passage());
		for (int32 I = 0; I < Kit.Num() && KitIs.IsValidIndex(I); ++I)
		{
			const D41::Item What = static_cast<D41::Item>(KitIs[I]);
			if (Left[What] > 0) { Left[What] -= What == D41::Item::Lamp ? 2 : 1; bOnSheet[I] = true; }
		}
	}
	bKit = To >= EStep::Lay;
	if (To > EStep::Empty) { DrawFor = 7.f; }
	if (To == EStep::Lay && Lena != nullptr) { bBySheet = true; Stands(Lena, LenaBySheet, LenaBySheetYaw); }
	if (To > EStep::Send && !bBelow) { ToFoot(Who); }
	else if (To <= EStep::Send) { bBelow = In.bAtFoot = false; Goes(Who, StartAt, SheetAt + FVector(0.0, 0.0, 0.6)); }
	if (To > EStep::Look) { LitFor = 0.62f * MouthLamps.Num(); for (const TObjectPtr<AActor>& L : MouthLamps) { Shown(L, true); } }
	if (To == EStep::Bell || To == EStep::Three)
	{
		Comes(3);
		On->Let(W41::Does::Lowers);
		for (int32 I = 0; I < 400 && On->SitsOn() < 0; ++I) { On->Tick(0.02); }
		On->Let(W41::Does::Rests);
	}
	if (To == EStep::Look || To > EStep::Five)
	{
		Comes(To == EStep::Look ? 4 : 5);
		On = MakeUnique<W41::Rope>(W41::Brendan(), Heavy41(Which), 117.6, 0.0, 0.0);
		On->Let(W41::Does::Lowers);
		for (int32 I = 0; I < 200 && !On->IsDown(); ++I) { On->Tick(0.02); }
		On->Let(W41::Does::Rests);
		In.bLoose = true;
	}
	for (const A41::Cue& C : Logic.GoTo(To)) { Act(C, Who); }
	LastStep = Logic.GetStep();
	return true;
}

int32 ATDMissionSupplies::AutoFrom(const TArray<FString>& Words)
{
	(void)Words;
	AutoTry = 0;
	Knows = W41::Onsetter();
	static const int32 From41[] = {0, 10, 30, 40, 44, 50, 60, 66, 70, 80, 84, 99};
	return From41[static_cast<int32>(Logic.GetStep())];
}

void ATDMissionSupplies::TickAuto(float DeltaSeconds, ATDCharacter* Who)
{
	// whoever stands at the handle rings when it is time, whatever else he does
	const auto Rings = [this, Who]()
	{
		// with the key, as a player does who looks up the shaft
		if (bAtHandle && Who->Interaction->GetFocus() == nullptr) { Who->Interaction->InteractPressed(); Who->Interaction->InteractReleased(); }
		else { Pull(); }
	};
	if (bBelow && On.IsValid() && !In.bLoose && LastStep >= EStep::Three && LastStep <= EStep::Five)
	{
		HeldFor -= DeltaSeconds;
		if (Since >= 0.0 && Since < A41::StillFor + A41::DrinksFor)
		{
			// in the wind he leaves it hanging where it is
			if (!On->IsStill() && HeldFor <= 0.f) { Rings(); HeldFor = 3.f; }
		}
		else
		{
			W41::Rope Tries = *On;
			if (Knows.Tick(DeltaSeconds, Tries)) { Rings(); }
		}
	}
	if (AutoWait > 0.f) { return; }
	using D41::Item;
	// a mistake at a time, then what holds
	static const struct { Item What; int32 Many; bool bAsks; } Tries41[] = {{Item::Large, 2, true}, {Item::Reel, 3, true}, {Item::Small, 2, true}, {Item::Scrubber, 2, false}, {Item::Oxygen, 2, false}, {Item::Lamp, 3, false}, {Item::Mask, 3, true}};
	const FVector ByWall = FootAt;
	const auto Above = [this]() { return Here(FVector(On.IsValid() ? On->GetX() : 0.65, 0.0, On.IsValid() && On->Foot() < 116.0 ? -On->Foot() : -90.0)); };
	switch (AutoStage)
	{
	case 0: if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 40.0)); } AutoNext(4.f); break;
	case 1: AutoShot(TEXT("a table with nothing on it")); AutoNext(1.f); break;
	case 2: if (AutoUntil(DrawFor > 6.f, 90.f)) { if (Drawing != nullptr) { AutoLook(Who, Drawing->GetActorLocation()); } AutoNext(1.2f); } break;
	case 3: AutoShot(TEXT("where the river goes under")); AutoNext(1.f); break;
	case 4: if (AutoUntil(LastStep >= EStep::Lay, 160.f)) { AutoStage = 10; AutoClock = 0.f; } break;
	case 10: if (AutoWalk(Who, FVector(1.0, -1.3, 0.0), 40.0, 12.f)) { AutoNext(0.f); } break;
	case 11: if (AutoWalk(Who, FVector(-1.0, -1.55, 0.0), 40.0, 12.f)) { AutoNext(0.f); } break;
	case 12: if (AutoWalk(Who, SheetAt + FVector(1.45, 0.0, 0.0), 40.0, 25.f)) { AutoLook(Who, Here(SheetAt)); AutoNext(1.5f); } break;
	case 13: AutoShot(TEXT("what they could borrow")); AutoNext(0.5f); break;
	case 14:
	{
		if (AutoTry >= UE_ARRAY_COUNT(Tries41) || LastStep > EStep::Lay) { AutoStage = 30; AutoClock = 0.f; break; }
		int32 Has = 0, Next = INDEX_NONE;
		for (int32 I = 0; I < Kit.Num() && KitIs.IsValidIndex(I); ++I)
		{
			if (KitIs[I] != static_cast<int32>(Tries41[AutoTry].What)) { continue; }
			if (bOnSheet[I]) { ++Has; } else if (Next == INDEX_NONE) { Next = I; }
		}
		if (Has >= Tries41[AutoTry].Many || Next == INDEX_NONE) { AutoNext(0.8f); break; }
		if (AutoClock > 60.f) { UE_LOG(LogTemp, Display, TEXT("[TD m41] auto: cannot lay %s"), Called41[KitIs[Next]]); AutoNext(0.f); break; }
		if (KitSpots.IsValidIndex(Next) && KitSpots[Next] != nullptr && FVector::Dist2D(KitSpots[Next]->GetActorLocation(), Who->GetActorLocation()) > 150.0)
		{
			const FVector Its = Local(KitSpots[Next]->GetActorLocation());
			AutoWalk(Who, FMath::Lerp(Its, SheetAt, FMath::Min(1.0, 0.85 / FMath::Max(FVector::Dist2D(Its, SheetAt), 0.1))) * FVector(1.0, 1.0, 0.0), 30.0, 12.f);
			break;
		}
		if (KitSpots.IsValidIndex(Next) && KitSpots[Next] != nullptr) { AutoLook(Who, KitSpots[Next]->GetActorLocation()); }
		if (AutoPlace++ % 2 == 0) { AutoWait = 0.35f; break; }
		AutoUse(Who, KitSpots.IsValidIndex(Next) ? KitSpots[Next].Get() : nullptr, Called41[KitIs[Next]]);
		AutoWait = 0.75f;
		break;
	}
	case 15: if (!Tries41[AutoTry].bAsks) { ++AutoTry; AutoStage = 14; AutoClock = 0.f; } else { AutoNext(0.f); } break;
	case 16: if (AskSpot == nullptr || AutoWalk(Who, FMath::Lerp(Local(AskSpot->GetActorLocation()), SheetAt, 0.62) * FVector(1.0, 1.0, 0.0), 45.0, 20.f)) { AutoNext(0.4f); } break;
	case 17: if (AutoUntil(!In.bSpoken, 20.f)) { if (AskSpot != nullptr) { AutoLook(Who, AskSpot->GetActorLocation()); } AutoNext(0.5f); } break;
	case 18: AutoUse(Who, AskSpot, TEXT("asks her")); AutoNext(1.5f); break;
	case 19: if (AutoTry == 1 || AutoTry == 6) { AutoLook(Who, Here(SheetAt)); AutoShot(TEXT("on the sheet")); } AutoNext(1.f); break;
	case 20: if (AutoUntil(!In.bSpoken, 25.f)) { ++AutoTry; AutoStage = 14; AutoClock = 0.f; } break;
	case 30: if (AutoUntil(bBelow && DarkFor < 0.f, 120.f)) { AutoStage = 40; AutoClock = 0.f; AutoWait = 2.f; } break;
	case 40: AutoShot(TEXT("the foot of the shaft")); AutoNext(0.5f); break;
	case 41: if (AutoWalk(Who, ByWall, 25.0, 14.f)) { AutoLook(Who, Above()); AutoNext(1.f); } break;
	case 42: if (AutoUntil(In.bStands || LastStep >= EStep::Bell, 60.f)) { AutoLook(Who, Above()); AutoNext(0.6f); } break;
	case 43: AutoShot(TEXT("that was the timber")); AutoNext(1.f); break;
	case 44: if (AutoWalk(Who, ByWall, 25.0, 14.f) && AutoUntil(bHandle, 60.f)) { if (PullHandle != nullptr) { AutoLook(Who, PullHandle->GetActorLocation()); } AutoNext(4.f); } break;
	case 45: AutoShot(TEXT("a wire on the wall")); AutoNext(1.f); break;
	case 46: AutoUse(Who, PullSpot, TEXT("pulls it")); AutoNext(3.f); break;
	case 47: if (AutoUntil(LastStep >= EStep::Three, 90.f)) { AutoStage = 50; AutoClock = 0.f; } break;
	case 50: if (AutoWalk(Who, ByWall, 25.0, 14.f)) { AutoLook(Who, Above()); if (AutoUntil(In.Depth > 100.0, 120.f)) { AutoNext(0.4f); } } break;
	case 51: AutoLook(Who, Above()); AutoShot(TEXT("it swings past the timbers")); AutoNext(0.5f); break;
	case 52: case 62: case 73: AutoLook(Who, Above()); if (AutoUntil(On.IsValid() && On->IsDown(), 260.f)) { AutoNext(1.5f); } break;
	case 53: case 63: case 74: AutoDo(Who, HookSpot, In.bLoose, TEXT("unhooks it"), 1.5f); break;
	case 54: AutoShot(TEXT("the first one is down")); AutoNext(1.f); break;
	case 55: if (AutoUntil(!In.bSpoken, 20.f)) { AutoLook(Who, PullSpot != nullptr ? PullSpot->GetActorLocation() : Above()); AutoNext(0.6f); } break;
	case 56: AutoUse(Who, PullSpot, TEXT("one ring")); AutoNext(2.f); break;
	case 57: if (AutoUntil(LastStep >= EStep::Four, 60.f)) { AutoStage = 60; AutoClock = 0.f; } break;
	case 60: AutoLook(Who, Above()); if (AutoUntil(On.IsValid() && On->IsStill() && In.Depth > 87.0, 60.f)) { AutoNext(0.5f); } break;
	case 61: AutoShot(TEXT("the second, and it swings")); AutoNext(0.5f); break;
	case 64: if (AutoUntil(bGave, 20.f)) { if (Tin != nullptr) { AutoLook(Who, Tin->GetActorLocation()); } AutoNext(1.5f); } break;
	case 65: AutoShot(TEXT("nobody packed that")); AutoStage = 67; AutoClock = 0.f; AutoWait = 1.f; break;
	case 66: AutoStage = 68; break;
	case 67: AutoDo(Who, TinSpot, In.bRead, TEXT("reads the lid"), 2.f); break;
	case 68: if (AutoUntil(LastStep >= EStep::Look, 40.f)) { AutoLook(Who, Here(Mouth41)); if (AutoUntil(In.bLit, 60.f)) { AutoNext(0.6f); } } break;
	case 69: AutoShot(TEXT("nine people at home in bed")); AutoStage = 70; AutoClock = 0.f; AutoWait = 1.f; break;
	case 70: if (AutoUntil(LastStep >= EStep::Five, 90.f)) { AutoLook(Who, Above()); if (AutoUntil(Since > A41::StillFor + 9.0, 140.f)) { AutoNext(0.f); } } break;
	case 71: AutoLook(Who, Above()); AutoShot(TEXT("the steel in the wind")); AutoNext(0.5f); break;
	case 72: if (AutoUntil(Since > A41::StillFor + A41::DrinksFor, 60.f)) { AutoNext(0.f); } break;
	case 75: AutoStage = 80; break;
	case 80: if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 40.0)); } AutoNext(3.f); break;
	case 81: AutoShot(TEXT("she counts")); AutoNext(1.f); break;
	case 82: if (AutoUntil(LastStep >= EStep::Men, 90.f)) { AutoStage = 84; AutoClock = 0.f; } break;
	case 84: if (AutoWalk(Who, ByWall, 25.0, 20.f)) { AutoLook(Who, PullSpot != nullptr ? PullSpot->GetActorLocation() : Above()); AutoNext(18.f); } break;
	case 85: case 86: case 87: AutoUse(Who, PullSpot, TEXT("rings")); AutoNext(0.38f); break;
	case 88: AutoLook(Who, Here(Mouth41)); if (AutoUntil(LastStep >= EStep::Done, 40.f)) { AutoNext(0.4f); } break;
	case 89: AutoStage = 99; break;
	default: AutoEnds(Who, UTF8_TO_TCHAR(A41::StepName(LastStep))); break;
	}
}
