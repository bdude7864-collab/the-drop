// THE DROP - mission 3.3 in its level. See TDMissionLena.h.
#include "Mission/TDMissionLena.h"

#include "Body/TDColdComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Gear/TDHeadLampComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/TDInteractionComponent.h"
#include "Mission/TDMissionSpot.h"
#include "Mission/TDPerson.h"
#include "Talk/TDTalkComponent.h"
#include "TDCharacter.h"

namespace
{
	namespace A33 = TD::Mission::Lena;

	FAutoConsoleCommandWithWorldAndArgs CommandM33(TEXT("TD_M33"), TEXT("Mission 3.3: TD_M33 step | goto <step> | auto [quit] [rude]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ATDMissionLena> It(World); World != nullptr && It; ++It)
			{
				It->Command(Args);
				return;
			}
			UE_LOG(LogTemp, Display, TEXT("[TD m33] no mission 3.3 in this level"));
		}));

	constexpr double OnePump33 = 42.0, TwoPumps33 = 84.0;           // litres a second
	constexpr double Rises33 = 28.0;                                // s until all of the second pump's water is here
	constexpr double DropAt33 = -1.2, NetAt33 = 12.3;               // m from the first post
	constexpr double Half33 = 0.45;                                 // of the channel's width
	enum Seen33 { Mug33, Jars33, Sign33, Nail33, Plate33, Slate33 };
	const double Near33[] = {2.6, 2.2, 2.4, 3.4, 4.0, 2.4};         // m
}

ATDMissionLena::ATDMissionLena()
{
	Number = TEXT("3.3");
	Short = TEXT("m33");
	Id = TEXT("M33");
	Sounds = TEXT("Cabin");
	HerPlaces = {FVector(8.6, -16.8, 1.35), FVector(11.8, -26.0, 1.6), FVector(9.2, -10.4, 1.3)};
}

void ATDMissionLena::Tick(float DeltaSeconds) { Super::Tick(DeltaSeconds); }

void ATDMissionLena::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UTDTalkComponent* Talk = BoundTalk.Get()) { Talk->OnOutcome.RemoveAll(this); Talk->OnEnded.RemoveAll(this); }
	Super::EndPlay(Reason);
}

void ATDMissionLena::BeginPlay()
{
	Super::BeginPlay();
	OwnSpots({KnockSpot.Get(), DoorSpot.Get(), JarSpot.Get(), WatchSpot.Get(), ThrowSpot.Get(), FirstSpot.Get(), SecondSpot.Get(), StaffSpot.Get(), WriteSpot.Get(), NetSpot.Get(), BucketSpot.Get()});
	Deep = TD::Water::DeepFor(Channel, OnePump33);
	Way = FMath::Max(1.0, FVector::Dist2D(VanAt, CabinAt));
	Shown(Lena, false);
	Shown(Drifting, false);
	Shown(Label, false);
	ShowFloats();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.3: Moss %s, Lena %s, door %s, water %s, float %s, %d in the bucket, %d in the net, %d places for her, %d things to look at"), *GetNameSafe(Moss), *GetNameSafe(Lena), *GetNameSafe(Door),
		*GetNameSafe(Water), *GetNameSafe(Drifting), BucketFloats.Num(), NetFloats.Num(), HerPlaces.Num(), LooksOf.Num());
}

void ATDMissionLena::Bound(ATDCharacter* Who)
{
	Logic = A33::Mission();
	Underfoot(Who, 6);
	if (UTDTalkComponent* Talk = BoundTalk.Get()) { Talk->OnOutcome.RemoveAll(this); Talk->OnEnded.RemoveAll(this); }
	BoundTalk = Who->Talk;
	if (Who->Talk != nullptr)
	{
		Who->Talk->OnOutcome.AddUObject(this, &ATDMissionLena::HandleOutcome);
		Who->Talk->OnEnded.AddUObject(this, &ATDMissionLena::HandleEnded);
	}
	if (Who->HeadLamp != nullptr) { Who->HeadLamp->SetMode(TD::Gear::LampMode::Off); }
	if (Who->Cold != nullptr) { Who->Cold->AirC = -4.f; Who->Cold->WindKmh = 3.f; }
}

void ATDMissionLena::Toast(const FString& Text, float Seconds) const
{
	const ATDCharacter* Who = BoundTo.Get();
	if (Who != nullptr && Who->Interaction != nullptr) { Who->Interaction->ShowToast(FText::FromString(Text), Seconds); }
}

FVector ATDMissionLena::FloatAt(double Along, double Side) const { return FirstPost + FVector(Half33 * Side, Along, Deep - Channel.Falls * Along); }

// ------------------------------------------------------------------ what he uses
void ATDMissionLena::HandleSpot(ATDMissionSpot* Spot)
{
	ATDCharacter* Who = BoundTo.Get();
	if (Spot == nullptr || Who == nullptr) { return; }
	const FVector Where = Spot->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.3 used: %s"), *Spot->SpotId.ToString());
	if (Spot == KnockSpot) { bKnocked = true; UsedUp(Spot); Sound(TEXT("Knock"), Where, 0.9f); }
	else if (Spot == DoorSpot)
	{
		// the first push shows that it is not locked; whoever pushes again goes in
		if (!bDoorTried) { bDoorTried = true; DoorTo = 7.f; Sound(TEXT("Latch"), Where, 0.8f); }
		else { DoorTo = 84.f; UsedUp(Spot); Sound(TEXT("Door"), Where, 0.9f); }
	}
	else if (Spot == JarSpot) { bFourteen = true; UsedUp(Spot); Shown(Label, true); Sound(TEXT("Label"), Where, 0.7f); }
	else if (Spot == WatchSpot)
	{
		bWatch = true;
		UsedUp(Spot);
		Shown(Watch, false);
		Hands = Bucket;
		Bucket = 0;
		ShowFloats();
		Sound(TEXT("Watch"), Where, 0.8f);
	}
	else if (Spot == ThrowSpot) { Throw(Who); }
	else if (Spot == FirstSpot)
	{
		StartedAt = Clock;
		Sound(TEXT("Click"), Who->GetPawnViewLocation(), 0.7f);
		if (LastStep == EStep::Second) { Says(Who, TEXT("M33_Eli_Now"), false); }
	}
	else if (Spot == SecondSpot && StartedAt >= 0.f)
	{
		const double Took = Clock - StartedAt;
		StartedAt = -1.f;
		bVoid = true;                                    // this float has done its work
		Sound(TEXT("Click"), Who->GetPawnViewLocation(), 0.7f, 0.94f);
		Runs.Add(Took, Float.HasHung());
		if (Float.HasHung()) { ++HungTimes; }
		if (Runs.HasOdd()) { ++OddTimes; }
		Toast(FString::Printf(TEXT("%.1f seconds"), Took), 3.f);
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.3: %.2f s from post to post, the float %s; %d count, their mean %.2f"), Took, Float.HasHung() ? TEXT("hung on the wall") : TEXT("went freely"), Runs.GetGood(), Runs.Mean());
	}
	else if (Spot == StaffSpot) { bStaff = true; UsedUp(Spot); }
	else if (Spot == WriteSpot)
	{
		bLine = true;
		UsedUp(Spot);
		Sound(TEXT("Chalk"), Where, 0.8f);
		if (UStaticMeshComponent* Row = SlateToday != nullptr ? SlateToday->GetStaticMeshComponent() : nullptr)
		{
			Row->SetCustomPrimitiveDataFloat(0, static_cast<float>(Runs.Mean()));
			Row->SetCustomPrimitiveDataFloat(1, 10.f);
			Row->SetCustomPrimitiveDataFloat(2, 10.8f);
		}
	}
	else if (Spot == NetSpot) { Hands += Net; Net = 0; ShowFloats(); Sound(TEXT("Net"), Where, 0.8f); }
	else if (Spot == BucketSpot && LastStep == EStep::Second && Hands == 0) { --Bucket; Hands = 1; ShowFloats(); Sound(TEXT("Bucket"), Where, 0.6f); }
	else if (Spot == BucketSpot) { Bucket += Hands; Hands = 0; ShowFloats(); Sound(TEXT("Bucket"), Where, 0.8f); }
}

void ATDMissionLena::OpenSpots(const ATDCharacter* Who)
{
	const bool bBefore = LastStep < EStep::Lena, bFree = !bUnderWay && InFor < 0.f;
	Open(KnockSpot, LastStep == EStep::Path || LastStep == EStep::Cabin);
	Open(DoorSpot, LastStep == EStep::Cabin && bKnocked && !IsSpoken(Who));
	Open(JarSpot, LastStep == EStep::Cabin && bSeen[Jars33]);
	Open(WatchSpot, LastStep == EStep::Float);
	Open(ThrowSpot, bFree && Hands > 0 && bWatch && ((LastStep == EStep::Float && !Runs.IsDone()) || (LastStep == EStep::Second && Deep > 0.14 && !bTimedAgain)));
	Open(FirstSpot, bUnderWay && !bVoid && StartedAt < 0.f && Float.GetAlong() < 1.6);
	Open(SecondSpot, bUnderWay && !bVoid && StartedAt >= 0.f && LastStep == EStep::Float && Float.GetAlong() > TD::Water::Between - 3.5);
	Open(StaffSpot, LastStep == EStep::Float && bWatch && !bUnderWay);
	Open(WriteSpot, LastStep == EStep::Float && Runs.IsDone() && bStaff);
	Open(NetSpot, bFree && Net > 0 && (LastStep == EStep::Float || LastStep == EStep::Second));
	// back into it before he meets her, and one of them out of it again when she wants to time it too
	const bool bTakes = LastStep == EStep::Second && Hands == 0 && Net == 0 && Bucket > 0 && !bUnderWay && !bTimedAgain;
	if (BucketSpot != nullptr && bTakes) { BucketSpot->Verb = FText::FromString(TEXT("Take")); BucketSpot->SpotName = FText::FromString(TEXT("a float out of the bucket")); }
	Open(BucketSpot, bFree && (bTakes || (Hands > 0 && bLine && bBefore)));
}

// ------------------------------------------------------------------ the floats and the water
void ATDMissionLena::ShowFloats()
{
	for (int32 I = 0; I < BucketFloats.Num(); ++I) { Shown(BucketFloats[I], I < Bucket); }
	for (int32 I = 0; I < NetFloats.Num(); ++I) { Shown(NetFloats[I], I < Net); }
}

// Where he looks is where it lands, across the channel; a hand is not a machine.
void ATDMissionLena::Throw(ATDCharacter* Who)
{
	const FVector Eye = Local(Who->GetPawnViewLocation()), At = FloatAt(DropAt33, 0.0);
	const FVector Look = GetActorTransform().InverseTransformVector(Who->GetControlRotation().Vector()).GetSafeNormal();
	double Side = 0.0;
	if (Look.Z < -0.05) { Side = (Eye.X + Look.X * (Eye.Z - At.Z) / -Look.Z - At.X) / Half33; }
	Side = FMath::Clamp(Side + FMath::FRandRange(-0.12f, 0.12f), -1.0, 1.0);
	--Hands;
	++Dropped;
	Float.Drop(DropAt33, Side, 7919u * static_cast<uint32>(Dropped) + static_cast<uint32>(FMath::RandRange(1, 100000)));
	bUnderWay = true;
	bVoid = false;
	StartedAt = -1.f;
	Shown(Drifting, true);
	Sound(TEXT("Plop"), Here(FloatAt(DropAt33, Side)), 0.9f, FMath::FRandRange(0.95f, 1.06f));
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.3: float %d at %.2f of the way to the wall"), Dropped, Side);
}

void ATDMissionLena::TickFloat(float DeltaSeconds, ATDCharacter* Who)
{
	Clock += DeltaSeconds;
	if (!bUnderWay) { return; }
	Float.Tick(DeltaSeconds, Channel, Deep);
	const double Along = Float.GetAlong();
	if (Drifting != nullptr)
	{
		const double Bob = 0.004 * FMath::Sin(5.3 * Clock) + 0.003 * FMath::Sin(8.9 * Clock);
		Drifting->SetActorLocationAndRotation(Here(FloatAt(Along, Float.GetSide()) + FVector(0.0, 0.0, Bob)), FRotator(6.0 * FMath::Sin(4.1 * Clock), GetActorRotation().Yaw + FMath::RadiansToDegrees(Float.GetTurn()), 5.0 * FMath::Cos(3.7 * Clock)));
	}
	if (!bVoid && ((StartedAt < 0.f && Along > 1.6) || Along > TD::Water::Between + 1.6))
	{
		bVoid = true;
		StartedAt = -1.f;
		if (LastStep == EStep::Float) { Toast(TEXT("It has gone past the post. That one does not count."), 3.5f); }
	}
	// she stops the watch at the moment at which it passes
	if (LastStep == EStep::Second && StartedAt >= 0.f && Along >= TD::Water::Between)
	{
		bTimedAgain = bVoid = true;
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.3: the two of them: %.2f s, %.3f m deep, %.0f litres a second"), Clock - StartedAt, Deep, TD::Water::Flow(Channel, Deep));
		StartedAt = -1.f;
		Sound(TEXT("Click"), Lena != nullptr ? Lena->GetActorLocation() : Here(FloatAt(Along, 0.0)), 0.7f);
	}
	if (Along >= NetAt33)
	{
		bUnderWay = false;
		StartedAt = -1.f;
		Shown(Drifting, false);
		++Net;
		ShowFloats();
	}
	(void)Who;
}

void ATDMissionLena::TickWater(float DeltaSeconds)
{
	const double Wanted = bPumpTwo ? 2.0 : 1.0;
	Pumps = FMath::FInterpConstantTo(Pumps, Wanted, static_cast<double>(DeltaSeconds), 1.0 / Rises33);
	Deep = TD::Water::DeepFor(Channel, OnePump33 + (Pumps - 1.0) * (TwoPumps33 - OnePump33));
	if (Water != nullptr)
	{
		const FVector Lies = Water->GetActorLocation();                  // only its height is mine
		Water->SetActorLocation(FVector(Lies.X, Lies.Y, Here(FVector(0.0, 0.0, FirstPost.Z + Deep)).Z));
	}
	const double Fast = TD::Water::Top(Channel, Deep);
	Loop(TEXT("Channel"), Here(FirstPost + FVector(0.0, -2.6, 0.2)), static_cast<float>(0.55 + 0.45 * (Pumps - 1.0)), static_cast<float>(0.94 + 0.35 * (Fast - 0.55)));
	Loop(TEXT("Channel2"), Here(FirstPost + FVector(0.0, 6.0, 0.2)), static_cast<float>(0.30 + 0.50 * (Pumps - 1.0)), static_cast<float>(0.90 + 0.35 * (Fast - 0.55)));
	Loop(TEXT("River"), Here(FVector(FMath::Clamp(Him.X, -40.0, 40.0), 6.0, 0.4)), 0.55f);
	Loop(TEXT("Birds"), Here(FVector(Him.X - 9.0, Him.Y - 14.0, 9.0)), InFor >= 0.f ? 0.12f : 0.60f);
	Loop(TEXT("Reeds"), Here(FVector(Him.X + 4.0, Him.Y + 5.0, 1.8)), InFor >= 0.f ? 0.05f : 0.40f);
	Loop(TEXT("Stove"), Here(FVector(2.2, -3.8, 2.0)), 0.5f);
	for (AActor* S : Steam)
	{
		if (S == nullptr) { continue; }
		const FVector* Was = SteamSize.Find(S);
		const FVector Size = Was != nullptr ? *Was : SteamSize.Add(S, S->GetActorScale3D());
		S->SetActorScale3D(FVector(Size.X, Size.Y, Size.Z * (1.0 + 0.7 * (Pumps - 1.0))));
	}
}

// ------------------------------------------------------------------ what he looks at
void ATDMissionLena::Look(float DeltaSeconds, const ATDCharacter* Who)
{
	const FVector Eye = Who->GetPawnViewLocation(), At = Who->GetControlRotation().Vector();
	for (int32 I = 0; I < LooksOf.Num() && I < 6; ++I)
	{
		if (bSeen[I] || LooksOf[I] == nullptr) { continue; }
		const FVector To = LooksOf[I]->GetActorLocation() - Eye;
		const bool bLooks = To.Size() < Near33[I] * 100.0 && FVector::DotProduct(To.GetSafeNormal(), At) > 0.94;
		SeenFor[I] = bLooks ? SeenFor[I] + DeltaSeconds : 0.f;
		if (SeenFor[I] > 0.6f)
		{
			bSeen[I] = true;
			UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.3: he has looked at %s"), *LooksOf[I]->GetName());
		}
	}
	const FVector In = Local(Eye);
	bInside = bInside || (InFor < 0.f && LastStep <= EStep::Float && In.X > InsideFrom.X && In.X < InsideTo.X && In.Y > InsideFrom.Y && In.Y < InsideTo.Y && In.Z > InsideFrom.Z && In.Z < InsideTo.Z);
}

// ------------------------------------------------------------------ Lena
bool ATDMissionLena::OutOfSight(const ATDCharacter* Who, const FVector& Metres) const
{
	const FVector To = Here(Metres + FVector(0.0, 0.0, 1.2)) - Who->GetPawnViewLocation();
	return FVector::DotProduct(To.GetSafeNormal2D(), Who->GetControlRotation().Vector().GetSafeNormal2D()) < 0.35;
}

// She does not walk up: he turns round, and she stands there. Of her places the nearest one that he does not see.
void ATDMissionLena::Appears(ATDCharacter* Who)
{
	int32 Best = INDEX_NONE;
	double Nearest = 1.0e9;
	for (int32 I = 0; I < HerPlaces.Num(); ++I)
	{
		const double D = FVector::Dist2D(HerPlaces[I], Him);
		if (D > 2.6 && D < Nearest && OutOfSight(Who, HerPlaces[I])) { Best = I; Nearest = D; }
	}
	if (Best == INDEX_NONE) { return; }
	const FVector P = HerPlaces[Best];
	Stands(Lena, P, FMath::RadiansToDegrees(FMath::Atan2(Him.Y - P.Y, Him.X - P.X)));
	Shown(Lena, true);
	bHere = true;
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.3: she stands at %s, %.1f m behind him, points %d"), *P.ToCompactString(), Nearest, Trust.GetPoints());
}

void ATDMissionLena::TickHer(float DeltaSeconds, ATDCharacter* Who)
{
	if (LastStep >= EStep::Lena && !bHere) { Appears(Who); }
	if (LastStep == EStep::Second && bHere && Deep > 0.13 && HerTime <= 0.f && Lena != nullptr)
	{
		HerTime = 1.f;
		Lena->GoTo(Here(HerPost));
	}
	(void)DeltaSeconds;
}

void ATDMissionLena::HandleOutcome(FName Outcome, AActor* /*With*/)
{
	FString Name = Outcome.ToString();
	if (!Name.RemoveFromStart(TEXT("M33_"))) { return; }
	TD::Mission::Word Word;
	if (TD::Mission::WordFromName(TCHAR_TO_UTF8(*Name), Word)) { Trust.Hear(Word); }
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.3: %s; she makes that %d"), *Name, Trust.GetPoints());
}

void ATDMissionLena::HandleEnded(AActor* /*With*/)
{
	if (TalkNow == TEXT("M33_T_M1")) { bCounted = true; }
	else if (TalkNow == TEXT("M33_T_Y1") || TalkNow == TEXT("M33_T_X1")) { bAsked = true; }
	Next = UTF8_TO_TCHAR(Trust.Left().c_str());
	UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.3: the talk %s is over; still to show: %s"), *TalkNow, Next.IsEmpty() ? TEXT("nothing") : *Next);
	TalkNow.Reset();
}

// ------------------------------------------------------------------ in
void ATDMissionLena::TickIn(float DeltaSeconds, ATDCharacter* Who)
{
	if (bWantsIn)
	{
		WantsFor += DeltaSeconds;
		if (WantsFor > 1.4f && InFor < 0.f)
		{
			InFor = 0.f;
			DoorTo = DoorNow = 0.f;
			Goes(Who, TableAt, MapAt);
			Stands(Lena, HerTable, -90.0);
			Shown(Lena, true);
			bHere = true;
			Fade(1.f, 0.f, 1.6f, false);
			Sound(TEXT("Door"), Here(CabinAt + FVector(0.0, 1.6, 1.0)), 0.7f);
			if (Who->Cold != nullptr) { Who->Cold->AirC = 17.f; Who->Cold->WindKmh = 0.f; }
		}
		if (InFor >= 0.f)
		{
			InFor += DeltaSeconds;
			if (InFor > 2.2f) { bAtTable = true; }
		}
	}
	if (bBoots && Lena != nullptr && HerTime < 2.f)
	{
		HerTime = 2.f;
		Lena->GoTo(Here(NailAt));
	}
	if (bBoots && Lena != nullptr && Helmet != nullptr && FVector::Dist2D(Lena->GetActorLocation(), Here(NailAt)) < 70.0 && !Helmet->IsHidden())
	{
		Shown(Helmet, false);
		Sound(TEXT("Helmet"), Here(NailAt + FVector(0.0, 0.0, 1.6)), 0.8f);
	}
}

// ------------------------------------------------------------------ every frame
void ATDMissionLena::TickStage(float DeltaSeconds, ATDCharacter* Who)
{
	TickWater(DeltaSeconds);
	TickFloat(DeltaSeconds, Who);
	Look(DeltaSeconds, Who);
	TickHer(DeltaSeconds, Who);
	TickIn(DeltaSeconds, Who);
	OpenSpots(Who);
	if (Door != nullptr && !FMath::IsNearlyEqual(DoorNow, DoorTo, 0.05f))
	{
		DoorNow = FMath::FInterpTo(DoorNow, DoorTo, DeltaSeconds, 3.2f);
		Door->SetActorRelativeRotation(FRotator(0.0, DoorNow, 0.0));
	}

	A33::Input In;
	In.bOut = FVector::Dist2D(Him, VanAt) > 4.5;
	In.Path = FMath::Clamp(1.0 - (FVector::Dist2D(Him, CabinAt) - 4.0) / FMath::Max(1.0, Way - 4.0), 0.0, 1.0);
	In.bKnocked = bKnocked;
	In.bMug = bSeen[Mug33];
	In.bJars = bSeen[Jars33];
	In.bFourteen = bFourteen;
	In.bSign = bSeen[Sign33];
	In.bHelmet = bSeen[Nail33];
	In.bDoorTried = bDoorTried;
	In.bInside = bInside;
	In.bDitch = FVector::Dist2D(Him, WallAt) < 7.0;
	In.bPlate = bSeen[Plate33];
	In.bSlate = bSeen[Slate33];
	In.Good = Runs.GetGood();
	In.Hung = HungTimes;
	In.Odd = OddTimes;
	In.bStaff = bStaff;
	In.bLine = bLine;
	In.bFloatsBack = Bucket == 3 && bLine;
	In.bCarries = Hands > 0;
	In.Timing = 1 - static_cast<int32>(TD::Water::Judge(Runs.Mean(), TD::Water::Between / TD::Water::Top(Channel, TD::Water::DeepFor(Channel, OnePump33))));
	In.bTalking = Who->Talk != nullptr && Who->Talk->IsTalking();
	In.Next = TCHAR_TO_UTF8(*Next);
	In.Deep = Deep;
	In.bTimedAgain = bTimedAgain;
	In.bAtTable = bAtTable;
	In.bCounted = bCounted;
	In.bComes = Trust.Comes();
	In.bAsked = bAsked;
	In.bBusy = IsBusy(Who);
	In.bSpoken = IsSpoken(Who);
	for (const A33::Cue& C : Logic.Tick(DeltaSeconds, In)) { Act(C, Who); }
	if (Logic.GetStep() != LastStep)
	{
		LastStep = Logic.GetStep();
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.3 step: %s; %s"), UTF8_TO_TCHAR(A33::StepName(LastStep)), *Tells());
	}
}

void ATDMissionLena::Act(const A33::Cue& Cue, ATDCharacter* Who)
{
	const FString Text = UTF8_TO_TCHAR(Cue.Text.c_str());
	switch (Cue.Kind)
	{
	case A33::CueKind::Say:
	case A33::CueKind::Hers: Says(Who, Text, false); break;
	case A33::CueKind::Radio: Says(Who, Text, true); break;
	case A33::CueKind::Prompt: Prompts(Who, Text, UTF8_TO_TCHAR(Cue.PadText.c_str())); break;
	case A33::CueKind::LenaComes:
		Trust.Begin(!bInside && DoorTo < 40.f, Bucket == 3, 1 - static_cast<int32>(TD::Water::Judge(Runs.Mean(), TD::Water::Between / TD::Water::Top(Channel, Deep))));
		Next = UTF8_TO_TCHAR(Trust.Left().c_str());
		bHere = false;
		break;
	case A33::CueKind::Talk:
		TalkNow = Text;
		if (Who->Talk == nullptr || !Who->Talk->Begin(FName(*Text), Lena))
		{
			UE_LOG(LogTemp, Warning, TEXT("[TD mission] 3.3: the talk %s is not in the table"), *Text);
			HandleEnded(nullptr);
		}
		break;
	case A33::CueKind::PumpTwo: bPumpTwo = true; Trust.HearFebruary(); Sound(TEXT("Surge"), Here(WallAt), 1.f); break;
	case A33::CueKind::GoIn: bWantsIn = true; WantsFor = 0.f; Fade(0.f, 1.f, 1.3f, true); break;
	case A33::CueKind::Boots: bBoots = true; break;
	case A33::CueKind::Done:
		UE_LOG(LogTemp, Display, TEXT("[TD mission] 3.3 done; points %d, she %s"), Trust.GetPoints(), Trust.Comes() ? TEXT("comes") : TEXT("stays"));
		Ends(Who, TEXT("FINDING LENA\nFOUR DEGREES IN THE RIVER, TEN POINT EIGHT IN THE DITCH"));
		break;
	}
}

// ------------------------------------------------------------------ TD_M33
FString ATDMissionLena::Tells() const
{
	return FString::Printf(TEXT("step %s, he at %s, %d times (%.2f s), floats: %d in hand, %d in the net, %d in the bucket, water %.3f m, points %d, still to show: %s"), UTF8_TO_TCHAR(A33::StepName(Logic.GetStep())), *Him.ToCompactString(),
		Runs.GetGood(), Runs.Mean(), Hands, Net, Bucket, Deep, Trust.GetPoints(), *Next);
}

bool ATDMissionLena::GoesTo(const FString& Name, ATDCharacter* Who)
{
	const EStep To = A33::StepFromName(TCHAR_TO_UTF8(*Name));
	if (To == EStep::Done) { return false; }
	if (To > EStep::Cabin) { bKnocked = true; }
	if (To > EStep::Ditch) { for (bool& B : bSeen) { B = true; } }
	if (To > EStep::Float)
	{
		Runs.Clear();
		for (const double T : {18.0, 18.3, 18.4}) { Runs.Add(T, false); }
		bWatch = bStaff = bLine = true;
		Bucket = 3;
		Hands = 0;
		ShowFloats();
	}
	if (To > EStep::Lena) { Trust.Begin(true, true, 1); Next = UTF8_TO_TCHAR(Trust.Left().c_str()); }
	if (To > EStep::Talk) { Trust.Hear(TD::Mission::Word::Fact); Trust.Hear(TD::Mission::Word::ShowTag); Trust.Hear(TD::Mission::Word::ShowGirl); Next.Reset(); }
	if (To > EStep::Second) { bPumpTwo = bTimedAgain = true; Pumps = 2.0; }
	const FVector AtSlate = FirstPost + FVector(-2.4, -0.4, 0.2);
	const FVector At = To == EStep::Van ? VanAt + FVector(1.6, 0.6, 0.0) : To == EStep::Path ? VanAt + FVector(6.0, 4.0, 0.0) : To == EStep::Cabin ? CabinAt + FVector(0.0, -2.4, 0.0) : To == EStep::Ditch ? WallAt + FVector(-4.0, 1.0, 0.1) : AtSlate;
	Goes(Who, At, To <= EStep::Path ? CabinAt + FVector(0.0, 0.0, 1.6) : To == EStep::Cabin ? CabinAt + FVector(0.0, 1.6, 1.5) : LooksOf.IsValidIndex(Slate33) && LooksOf[Slate33] != nullptr ? Local(LooksOf[Slate33]->GetActorLocation()) : WallAt);
	for (const A33::Cue& C : Logic.GoTo(To)) { Act(C, Who); }
	LastStep = Logic.GetStep();
	return true;
}

int32 ATDMissionLena::AutoFrom(const TArray<FString>& Words)
{
	bAutoRude = Words.Contains(TEXT("rude"));
	static const int32 From33[] = {0, 4, 8, 20, 26, 44, 48, 54, 62, 99};
	return From33[static_cast<int32>(Logic.GetStep())];
}

void ATDMissionLena::TickAuto(float /*DeltaSeconds*/, ATDCharacter* Who)
{
	if (AutoWait > 0.f) { return; }
	const auto At = [this](int32 I) { return LooksOf.IsValidIndex(I) && LooksOf[I] != nullptr ? LooksOf[I]->GetActorLocation() : Here(CabinAt); };
	const auto Before = [this](const AActor* What, const FVector& Off) { const FVector P = What != nullptr ? Local(What->GetActorLocation()) : CabinAt; return FVector(P.X + Off.X, P.Y + Off.Y, CabinAt.Z); };
	// he goes up to it, looks, and waits until it counts as seen
	const auto See = [this, Who, &At, &Before](int32 I, const FVector& From, const TCHAR* What)
	{
		if (bSeen[I] || AutoClock > 22.f)
		{
			if (!bSeen[I]) { UE_LOG(LogTemp, Display, TEXT("[TD m33] auto: %s NOT seen, he at %s"), What, *Him.ToCompactString()); }
			AutoNext(0.8f);
			return;
		}
		if (AutoWalk(Who, Before(LooksOf.IsValidIndex(I) ? LooksOf[I].Get() : nullptr, From), 40.0, 18.f)) { AutoLook(Who, At(I)); }
	};
	// a talk: the first answer, or the rude ones; and time enough to read
	if (Who->Talk != nullptr && Who->Talk->IsTalking())
	{
		if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 62.0)); }
		if (AutoClock > 0.f) { if (!Who->Talk->Pick(bAutoRude ? 1 : 0)) { Who->Talk->Pick(0); } AutoWait = 1.6f; }
		return;
	}
	// what he throws goes where he looks: first the look, then the hand
	const auto Aims = [this, Who](ATDMissionSpot* Spot, const TCHAR* What, float After)
	{
		if (Spot == nullptr) { return; }
		AutoLook(Who, Spot->GetActorLocation());
		if (AutoPlace == 0) { AutoPlace = 1; AutoWait = 0.4f; return; }
		AutoPlace = 0;
		AutoUse(Who, Spot, What);
		AutoWait = After;
	};
	switch (AutoStage)
	{
	case 0: AutoLook(Who, VanLabel != nullptr ? VanLabel->GetActorLocation() : Here(VanAt)); AutoNext(3.f); break;
	case 1: AutoShot(TEXT("a jam label")); AutoNext(2.f); break;
	case 2: if (AutoUntil(!IsSpoken(Who) && AutoClock > 16.f, 60.f)) { AutoNext(0.5f); } break;
	case 3: AutoStage = 4; AutoClock = 0.f; break;
	case 4: if (AutoWalk(Who, FMath::Lerp(VanAt, CabinAt, 0.45), 120.0, 60.f, 0.8f)) { AutoLook(Who, Here(CabinAt + FVector(0.0, 2.0, 1.6))); AutoNext(1.f); } break;
	case 5: AutoShot(TEXT("light, and birds")); AutoNext(7.f); break;
	case 6: if (AutoWalk(Who, CabinAt + FVector(-3.2, -5.5, 0.0), 60.0, 60.f, 0.8f)) { AutoLook(Who, Here(CabinAt + FVector(-6.6, 0.8, 1.6))); AutoNext(1.f); } break;
	case 7: AutoShot(TEXT("a jumper that stands")); AutoNext(4.f); break;
	case 8: if (AutoWalk(Who, CabinAt, 40.0, 30.f)) { AutoDo(Who, KnockSpot, bKnocked, TEXT("knocks"), 1.f); } break;
	case 9: See(Mug33, FVector(-0.6, -0.9, 0.0), TEXT("the mug")); break;
	case 10: AutoShot(TEXT("still hot")); AutoNext(4.f); break;
	case 11: See(Jars33, FVector(0.0, -1.0, 0.0), TEXT("the jars")); break;
	case 12: AutoShot(TEXT("eleven, twelve, thirteen, fifteen")); AutoNext(3.f); break;
	case 13: AutoDo(Who, JarSpot, bFourteen, TEXT("the label on its jar"), 1.f); break;
	case 14: See(Sign33, FVector(-0.4, -1.0, 0.0), TEXT("the sign")); break;
	case 15: if (AutoWalk(Who, CabinAt, 40.0, 20.f)) { AutoDo(Who, DoorSpot, bDoorTried, TEXT("the door"), 4.f); } break;
	case 16: if (bAutoRude && DoorTo < 40.f) { AutoDo(Who, DoorSpot, false, TEXT("goes in"), 1.f); --AutoStage; ++AutoStage; break; } if (bAutoRude && !bInside && AutoClock < 14.f) { AutoWalk(Who, FVector(0.2, -5.6, CabinAt.Z), 40.0, 12.f); break; } AutoNext(1.f); break;
	case 17: AutoLook(Who, At(Nail33)); AutoShot(TEXT("through the window")); AutoNext(1.f); break;
	case 18: if (!bAutoRude || AutoWalk(Who, CabinAt + FVector(0.0, -1.6, 0.0), 40.0, 14.f)) { AutoNext(0.5f); } break;
	case 19: AutoStage = 20; AutoClock = 0.f; break;
	case 20:
		if (AutoPlace == 0) { if (AutoWalk(Who, FVector(9.0, -14.0, 0.0), 80.0, 40.f)) { AutoPlace = 1; AutoClock = 0.f; } }
		else if (AutoWalk(Who, WallAt + FVector(-3.6, 1.6, 0.0), 60.0, 20.f)) { AutoLook(Who, Here(WallAt)); AutoNext(1.f); }
		break;
	case 21: AutoShot(TEXT("a ditch that steams")); AutoNext(1.f); break;
	case 22: See(Plate33, FVector(-1.4, 1.8, 0.0), TEXT("the plate")); break;
	case 23: See(Slate33, FVector(-0.9, -0.7, 0.0), TEXT("the slate")); break;
	case 24: AutoShot(TEXT("today is empty")); AutoNext(1.f); break;
	case 25: if (AutoUntil(LastStep >= EStep::Float, 50.f)) { AutoStage = 26; AutoClock = 0.f; } break;
	case 26: AutoDo(Who, WatchSpot, bWatch, TEXT("the watch and the floats"), 1.f); break;
	case 27:
		// one time after the other, until three count
		if (Runs.IsDone()) { AutoNext(0.5f); break; }
		if (AutoClock > 200.f) { UE_LOG(LogTemp, Display, TEXT("[TD m33] auto: NOT three times, %s"), *Tells()); AutoNext(0.5f); break; }
		if (Hands == 0 && !bUnderWay) { if (AutoWalk(Who, FVector(FirstPost.X - 1.2, FirstPost.Y + NetAt33 - 0.4, 0.0), 40.0, 40.f)) { AutoUse(Who, NetSpot, TEXT("the floats out of the net")); AutoWait = 1.f; } break; }
		if (!bUnderWay) { if (AutoWalk(Who, FVector(FirstPost.X - 1.1, FirstPost.Y + DropAt33 + 0.3, 0.0), 24.0, 40.f)) { Aims(ThrowSpot, TEXT("a float"), 0.6f); } break; }
		if (StartedAt < 0.f && !bVoid) { AutoWalk(Who, FVector(FirstPost.X - 1.1, FirstPost.Y, 0.0), 26.0, 40.f); if (Float.GetAlong() > -0.05) { AutoUse(Who, FirstSpot, TEXT("start")); AutoWait = 0.8f; } break; }
		if (!bVoid) { if (Float.GetAlong() > 4.0 && AutoShots < 14 && Runs.GetGood() == 0) { AutoShot(TEXT("from post to post")); } AutoWalk(Who, FVector(FirstPost.X - 1.1, FirstPost.Y + TD::Water::Between, 0.0), 26.0, 200.f); if (Float.GetAlong() > TD::Water::Between - 0.05) { AutoUse(Who, SecondSpot, TEXT("stop")); AutoWait = 1.f; } }
		break;
	case 28: if (AutoWalk(Who, StaffSpot != nullptr ? Before(StaffSpot, FVector(-1.3, 0.0, 0.0)) : FirstPost, 30.0, 30.f)) { AutoDo(Who, StaffSpot, bStaff, TEXT("the staff"), 1.f); } break;
	case 29: AutoShot(TEXT("ten centimetres")); AutoNext(1.f); break;
	case 30: if (AutoWalk(Who, WriteSpot != nullptr ? Before(WriteSpot, FVector(-0.9, -0.7, 0.0)) : FirstPost, 30.0, 40.f)) { AutoDo(Who, WriteSpot, bLine, TEXT("today's line"), 1.6f); } break;
	case 31: AutoShot(TEXT("that's today")); AutoNext(1.f); break;
	case 32: if (bAutoRude) { AutoStage = 36; break; } if (Net == 0 && !bUnderWay) { AutoNext(0.f); break; } if (bUnderWay) { break; } if (AutoWalk(Who, FVector(FirstPost.X - 1.2, FirstPost.Y + NetAt33 - 0.4, 0.0), 40.0, 40.f)) { AutoDo(Who, NetSpot, Net == 0, TEXT("the floats out of the net"), 0.6f); } break;
	case 33: if (AutoWalk(Who, BucketSpot != nullptr ? Before(BucketSpot, FVector(-0.8, 0.7, 0.0)) : FirstPost, 30.0, 40.f)) { AutoDo(Who, BucketSpot, Bucket == 3, TEXT("back in the bucket"), 0.6f); } break;
	case 34: AutoStage = 36; AutoClock = 0.f; break;
	case 36: if (AutoUntil(LastStep >= EStep::Lena, 80.f)) { AutoStage = 44; AutoClock = 0.f; } break;
	case 44: if (AutoUntil(bHere, 20.f)) { AutoNext(4.f); } break;
	case 45: if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 62.0)); } AutoNext(1.6f); break;
	case 46: AutoShot(TEXT("the top of a river is always in a hurry")); AutoNext(1.f); break;
	case 47: AutoStage = 48; AutoClock = 0.f; break;
	case 48: if (AutoUntil(LastStep >= EStep::Second, 200.f)) { AutoLook(Who, StaffSpot != nullptr ? StaffSpot->GetActorLocation() : Here(FirstPost)); AutoStage = 54; AutoClock = 0.f; AutoWait = 2.f; } break;
	case 54: if (AutoUntil(Deep > 0.142, 60.f)) { AutoNext(0.5f); } break;
	case 55: AutoShot(TEXT("that's not one pump")); AutoNext(1.f); break;
	case 56:
		if (bTimedAgain) { AutoNext(1.f); break; }
		if (AutoClock > 120.f) { UE_LOG(LogTemp, Display, TEXT("[TD m33] auto: NOT timed again, %s"), *Tells()); AutoNext(1.f); break; }
		if (Hands == 0 && !bUnderWay && Net == 0) { if (AutoWalk(Who, BucketSpot != nullptr ? Before(BucketSpot, FVector(-0.8, 0.7, 0.0)) : FirstPost, 30.0, 40.f)) { AutoUse(Who, BucketSpot, TEXT("a float out of the bucket")); AutoWait = 1.f; } break; }
		if (Hands == 0 && !bUnderWay) { if (AutoWalk(Who, FVector(FirstPost.X - 1.2, FirstPost.Y + NetAt33 - 0.4, 0.0), 40.0, 40.f)) { AutoUse(Who, NetSpot, TEXT("the floats out of the net")); AutoWait = 1.f; } break; }
		if (!bUnderWay) { if (AutoWalk(Who, FVector(FirstPost.X - 1.1, FirstPost.Y + DropAt33 + 0.3, 0.0), 24.0, 40.f)) { Aims(ThrowSpot, TEXT("a float for her"), 0.6f); } break; }
		if (StartedAt < 0.f && !bVoid) { AutoWalk(Who, FVector(FirstPost.X - 1.1, FirstPost.Y, 0.0), 26.0, 40.f); if (Float.GetAlong() > -0.05) { AutoUse(Who, FirstSpot, TEXT("now!")); AutoWait = 0.8f; } }
		break;
	case 57: if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 62.0)); } AutoNext(16.f); break;
	case 58: AutoShot(TEXT("February")); AutoNext(1.f); break;
	case 59: if (AutoUntil(bAtTable, 90.f)) { AutoStage = 62; AutoClock = 0.f; AutoWait = 1.f; } break;
	case 62: AutoLook(Who, Here(MapAt)); AutoNext(8.f); break;
	case 63: AutoShot(TEXT("white paper")); AutoNext(1.f); break;
	case 64: if (AutoUntil(bAsked, 160.f)) { if (Lena != nullptr) { AutoLook(Who, Lena->GetActorLocation() + FVector(0.0, 0.0, 50.0)); } AutoNext(3.f); } break;
	case 65: AutoShot(TEXT("where's my other boot")); AutoNext(1.f); break;
	case 66: if (AutoUntil(HomeIn > 0.f, 60.f)) { AutoNext(8.f); } break;
	default: if (AutoStage < 99) { AutoStage = 99; AutoPlace = 0; } AutoEnds(Who, UTF8_TO_TCHAR(A33::StepName(LastStep))); break;
	}
}
