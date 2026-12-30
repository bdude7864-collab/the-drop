// THE DROP - one of our people in the world. See TDHumanComponent.h.
#include "Cast/TDHumanComponent.h"

#include "Body/TDBreathMist.h"

#include "Algo/Find.h"
#include "Animation/AnimSequence.h"
#include "Body/TDWearComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Cast/TDBodyAnim.h"
#include "Cast/TDFaceAnim.h"
#include "Cast/TDFearSubsystem.h"
#include "Components/LODSyncComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GroomAsset.h"
#include "GroomComponent.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "DynamicRHI.h"
#include "ReferenceSkeleton.h"
#include "Scalability.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "TimerManager.h"
#include "UObject/UObjectIterator.h"

namespace
{
	const FName HeadBone(TEXT("head"));

	// A MetaHuman's Blueprint names its parts the same way for everybody.
	USceneComponent* PartNamed(const AActor* Human, const FString& Name)
	{
		TInlineComponentArray<USceneComponent*> Parts;
		Human->GetComponents(Parts);
		USceneComponent* const* Found = Parts.FindByPredicate([&Name](const USceneComponent* P) { return P->GetName().StartsWith(Name); });
		return Found != nullptr ? *Found : nullptr;
	}

	// Where a bone sits in the mesh's own space before anything moves it.
	FTransform RestOf(const USkeletalMesh& Mesh, FName Bone)
	{
		const FReferenceSkeleton& Skeleton = Mesh.GetRefSkeleton();
		FTransform At = FTransform::Identity;
		for (int32 I = Skeleton.FindBoneIndex(Bone); I != INDEX_NONE; I = Skeleton.GetParentIndex(I))
		{
			At = At * Skeleton.GetRefBonePose()[I];
		}
		return At;
	}

	// How much of a feeling people let others see when nothing says so.
	constexpr float PlainStrength = 0.6f;

	// How far a pillow bends the neck forward, degrees (as in AS_TD_Ana_Idle).
	constexpr double OnPillow = -19.0;

	// s. There are no recordings yet; one that begins with the line's subtitle would have to bring this breath along.
	constexpr float BreathBeforeWords = 0.28f;

	TD::Cast::Mood MoodOf(ETDMood Mood)
	{
		return Mood == ETDMood::Unset ? TD::Cast::Mood::Calm : static_cast<TD::Cast::Mood>(static_cast<uint8>(Mood) - 1);
	}
	static_assert(static_cast<int32>(ETDMood::Relieved) == TD::Cast::NumMoods, "The two lists of moods have to match.");

	// s of the clip in which somebody starts: until then they stand as if struck, and if there is reason to they go over into the
	// scared loop from there.
	constexpr float StartHolds = 0.45f;

	// How much of its words a mouth makes that says them under its breath.
	constexpr double MurmurSize = 0.42;

	struct FTDUsual
	{
		const TCHAR* Name = nullptr;
		FTDRestingMood Mood;
		const TCHAR* Murmur = nullptr;
	};

	// Our people, by the name of their MetaHuman (BP_Ruiz_C). A level can say otherwise for the mood of each of them (ATDPerson).
	const FTDUsual& UsualOf(const UClass* Human)
	{
		static const FTDUsual All[] = {
			{TEXT("Ruiz"), {ETDMood::Stern, 0.50f, ETDMood::Tired, 0.45f}},       // twenty years of this
			{TEXT("Moss"), {ETDMood::Worried, 0.55f, ETDMood::Unset, 0.f}},
			{TEXT("Hale"), {ETDMood::Tired, 0.45f, ETDMood::Stern, 0.12f}},
			{TEXT("Osei"), {ETDMood::Tired, 0.30f, ETDMood::Worried, 0.12f}},
			{TEXT("Ana"), {ETDMood::Pain, 0.60f, ETDMood::Tired, 0.15f}, TEXT("One. Two. Three. Four. Five.")},      // she counts to keep calm
			{TEXT("Looter"), {ETDMood::Worried, 0.40f, ETDMood::Tired, 0.25f}},
			{TEXT("Callum"), {ETDMood::Afraid, 0.45f, ETDMood::Worried, 0.30f}},
			{TEXT("Joyce"), {ETDMood::Pain, 0.42f, ETDMood::Tired, 0.40f}},        // seventy-one, and not one to make a fuss
			{TEXT("Gareth"), {ETDMood::Pain, 0.70f, ETDMood::Tired, 0.40f}},
			{TEXT("Okafor"), {ETDMood::Stern, 0.22f, ETDMood::Tired, 0.28f}},      // he is closed, and has been up since four
			{TEXT("Carrick"), {ETDMood::Calm, 0.55f, ETDMood::Relieved, 0.45f}},    // nothing here can cost him anything
			{TEXT("Lyle"), {ETDMood::Tired, 0.60f, ETDMood::Worried, 0.25f}},
			{TEXT("Priya"), {ETDMood::Calm, 0.40f, ETDMood::Tired, 0.24f}},
			{TEXT("Eli"), {ETDMood::Worried, 0.20f, ETDMood::Tired, 0.20f}}};
		static const FTDUsual Anybody{};
		const FString Name = GetNameSafe(Human);
		const FTDUsual* Found = Algo::FindByPredicate(All, [&Name](const FTDUsual& U) { return Name.Contains(U.Name); });
		return Found != nullptr ? *Found : Anybody;
	}

	// 1: whoever walks writes down every tick where the balls of their feet are, to see whether they slide
	TAutoConsoleVariable<int32> LogSteps(TEXT("td.LogSteps"), 0, TEXT("Writes the feet of whoever walks to the log"));

	// What else was made for the same body lies beside its loop under the same name with another ending: AS_TD_Ruiz_Officer_Idle,
	// AS_TD_Ruiz_Officer_Scared. Nothing if there is no such clip.
	UAnimSequence* ClipBeside(const UAnimSequence* Loop, const TCHAR* Ending)
	{
		FString Path;
		if (Loop == nullptr || !Loop->GetOutermost()->GetName().Split(TEXT("_"), &Path, nullptr, ESearchCase::CaseSensitive, ESearchDir::FromEnd))
		{
			return nullptr;
		}
		Path = Path + TEXT("_") + Ending;
		return FPackageName::DoesPackageExist(Path) ? LoadObject<UAnimSequence>(nullptr, *(Path + TEXT(".") + FPackageName::GetShortName(Path))) : nullptr;
	}

	// TD_Mood Pain 0.8 : whoever is within 5 m of the camera feels this from now on. With words after it they say them and feel it
	// while they do. TD_Mood alone gives everybody back what they usually feel.
	void ShowMood(const TArray<FString>& Args, UWorld* World)
	{
		const APlayerController* Player = World != nullptr ? World->GetFirstPlayerController() : nullptr;
		if (Player == nullptr || Player->PlayerCameraManager == nullptr)
		{
			return;
		}
		FTDRestingMood Mood;
		if (Args.Num() > 0)
		{
			const int64 Value = StaticEnum<ETDMood>()->GetValueByNameString(Args[0]);
			Mood.Mood = Value != INDEX_NONE ? static_cast<ETDMood>(Value) : ETDMood::Unset;
			Mood.Strength = Args.Num() > 1 ? FCString::Atof(*Args[1]) : PlainStrength;
		}
		TArray<FString> Words = Args;
		Words.RemoveAt(0, FMath::Min(2, Words.Num()));
		for (TObjectIterator<UTDHumanComponent> It; It; ++It)
		{
			if (It->GetWorld() == World && FVector::Dist(It->GetComponentLocation() + FVector(0.0, 0.0, 90.0), Player->PlayerCameraManager->GetCameraLocation()) < 500.0)
			{
				if (Words.Num() > 0)
				{
					It->Say(FString::Join(Words, TEXT(" ")), 0.f, Mood.Mood, Mood.Strength);
				}
				else
				{
					It->SetRestingMood(Mood);
				}
				UE_LOG(LogTemp, Display, TEXT("[TD mood] %s: %s %.2f %s"), *GetNameSafe(It->GetOwner()), *StaticEnum<ETDMood>()->GetNameStringByValue(static_cast<int64>(Mood.Mood)),
					Mood.Strength, *FString::Join(Words, TEXT(" ")));
			}
		}
	}

	// The player's eyes are not simply above his middle: they lean out when he looks down. So he is moved until they are where they
	// should be.
	void HoldEyesAt(APlayerController* Player, FVector Eyes, int32 Times)
	{
		APawn* Pawn = Player->GetPawn();
		if (Pawn == nullptr || Player->PlayerCameraManager == nullptr || Times <= 0)
		{
			return;
		}
		Pawn->SetActorLocation(Pawn->GetActorLocation() + Eyes - Player->PlayerCameraManager->GetCameraLocation(), false, nullptr, ETeleportType::TeleportPhysics);
		FTimerHandle Again;
		Player->GetWorldTimerManager().SetTimer(Again, FTimerDelegate::CreateWeakLambda(Player, [Player, Eyes, Times]() { HoldEyesAt(Player, Eyes, Times - 1); }), 0.15f, false);
	}

	// TD_Close Ruiz 115 20 5 : before the face of somebody, this many centimetres away, 20 degrees round to their right and 5 above.
	void GoClose(const TArray<FString>& Args, UWorld* World)
	{
		APlayerController* Player = World != nullptr ? World->GetFirstPlayerController() : nullptr;
		if (Player == nullptr || Player->GetPawn() == nullptr || Args.Num() == 0)
		{
			return;
		}
		const auto Number = [&Args](int32 I, float Otherwise) { return Args.IsValidIndex(I) ? FCString::Atof(*Args[I]) : Otherwise; };
		for (TObjectIterator<UTDHumanComponent> It; It; ++It)
		{
			FVector Eyes = FVector::ZeroVector;
			FRotator Look = FRotator::ZeroRotator;
			if (It->GetWorld() == World && GetNameSafe(It->GetChildActorClass()).Contains(Args[0]) && It->GetFacing(Number(1, 115.f), Number(2, 0.f), Number(3, 0.f), Eyes, Look))
			{
				Player->ConsoleCommand(TEXT("Ghost"));
				Player->SetControlRotation(Look);
				HoldEyesAt(Player, Eyes, 8);
				UE_LOG(LogTemp, Display, TEXT("[TD mood] close to %s: %s %s"), *Args[0], *Eyes.ToCompactString(), *Look.ToCompactString());
				return;
			}
		}
	}

	/** What is drawn hair by hair just now, and what as cards: strands are the dearest thing in any picture with people. */
	void ListHair(const TArray<FString>& Args, UWorld* World)
	{
		const APlayerController* Player = World != nullptr ? World->GetFirstPlayerController() : nullptr;
		const FVector Eye = Player != nullptr && Player->PlayerCameraManager != nullptr ? Player->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
		int32 Seen = 0, ByHair = 0;
		for (TObjectIterator<UGroomComponent> It; It; ++It)
		{
			if (It->GetWorld() != World || !It->IsRegistered() || It->GroomAsset == nullptr) { continue; }
			const UGroomAsset* Asset = It->GroomAsset;
			const int32 Lod = static_cast<int32>(It->GetForcedLOD());
			FString Kinds;
			bool bStrands = false;
			for (const FHairGroupsLOD& G : Asset->GetHairGroupsLOD())
			{
				for (int32 L = 0; L < G.LODs.Num(); ++L)
				{
					const TCHAR* Kind = !G.LODs[L].bVisible ? TEXT("-") : G.LODs[L].GeometryType == EGroomGeometryType::Strands ? TEXT("S") : G.LODs[L].GeometryType == EGroomGeometryType::Cards ? TEXT("c") : TEXT("m");
					Kinds += L == Lod ? FString::Printf(TEXT("[%s]"), Kind) : FString(Kind);
					bStrands |= (L == Lod || (Lod < 0 && L == 0)) && *Kind == TEXT('S');
				}
				Kinds += TEXT(" ");
			}
			const bool bShown = It->IsVisible();
			Seen += bShown ? 1 : 0;
			ByHair += bShown && bStrands ? 1 : 0;
			UE_LOG(LogTemp, Display, TEXT("[TD hair] %s %s: %s, level %d of %s%.0f cm away, %s"), *GetNameSafe(It->GetOwner()), *It->GetName(), bShown ? TEXT("shown") : TEXT("hidden"), Lod, *Kinds, FVector::Dist(Eye, It->GetComponentLocation()), *Asset->GetName());
		}
		UE_LOG(LogTemp, Display, TEXT("[TD hair] %d shown, %d of them hair by hair"), Seen, ByHair);
	}
	FAutoConsoleCommandWithWorldAndArgs HairCommand(TEXT("TD_Hair"), TEXT("TD_Hair: writes down which hair is drawn as strands and which as cards."), FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&ListHair));

	/** Takes one layer off every face there is, to find out which of them is at fault: TD_Layer eyeshell. The names are those of the mesh's material slots. */
	void HideLayer(const TArray<FString>& Args, UWorld* World)
	{
		UMaterialInterface* Nothing = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/TheDrop/Characters/MetaHumans/Built/Common/Materials/M_Hide.M_Hide"));
		if (Args.Num() < 1 || Nothing == nullptr) { return; }
		int32 Faces = 0;
		TSet<FName> Hidden;
		for (TObjectIterator<USkeletalMeshComponent> It; It; ++It)
		{
			if (It->GetWorld() != World || It->GetSkeletalMeshAsset() == nullptr) { continue; }
			for (const FName Slot : It->GetMaterialSlotNames())
			{
				if (!Slot.ToString().Contains(Args[0])) { continue; }
				It->SetMaterial(It->GetMaterialIndex(Slot), Nothing);
				Hidden.Add(Slot);
				++Faces;
			}
		}
		UE_LOG(LogTemp, Display, TEXT("[TD face] %s: %d layers off, %s"), *Args[0], Faces, *FString::JoinBy(Hidden, TEXT(" "), [](FName N) { return N.ToString(); }));
	}
	FAutoConsoleCommandWithWorldAndArgs LayerCommand(TEXT("TD_Layer"), TEXT("TD_Layer <part of a slot's name>: takes this layer off every face, for a picture."), FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&HideLayer));

	/** Turns his eyes for a picture: degrees up (down is minus), then degrees to the right of where he looks now. */
	void Look(const TArray<FString>& Args, UWorld* World)
	{
		APlayerController* Player = World != nullptr ? World->GetFirstPlayerController() : nullptr;
		if (Player == nullptr || Args.Num() < 1) { return; }
		FRotator To = Player->GetControlRotation();
		To.Pitch = FCString::Atof(*Args[0]);
		To.Yaw += Args.Num() > 1 ? FCString::Atof(*Args[1]) : 0.f;
		Player->SetControlRotation(To);
	}
	FAutoConsoleCommandWithWorldAndArgs LookCommand(TEXT("TD_Look"), TEXT("TD_Look <degrees up> [degrees right]: turns your eyes, for a picture."), FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Look));
	FAutoConsoleCommandWithWorldAndArgs CloseCommand(TEXT("TD_Close"), TEXT("TD_Close <name> [cm] [degrees right] [degrees up]: puts you before somebody's face."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&GoClose));
	FAutoConsoleCommandWithWorldAndArgs MoodCommand(TEXT("TD_Mood"), TEXT("TD_Mood <mood> <strength 0-1> [words]: shows a feeling on whoever is near."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&ShowMood));
}

namespace
{
	TAutoConsoleVariable<int32> StrandsFor(TEXT("TD_Strands"), -1,
		TEXT("Hair that is drawn hair by hair: 0 nobody's, 1 that of whoever stands right before him while the graphics card has the time, 2 everybody's within a few steps; -1: 1 with effects at their best, otherwise 0"));

	TAutoConsoleVariable<float> HairFar(TEXT("TD_HairFar"), 600.f, TEXT("cm: from here on hair, brows and beards sit on the head bone and do not follow the skin any more; 10 shows from close by whether they fit"));

	int32 StrandsNow()
	{
		const int32 Asked = StrandsFor.GetValueOnGameThread();
		return Asked >= 0 ? Asked : Scalability::GetQualityLevels().EffectsQuality >= 3 ? 1 : 0;
	}

	/** Whose hair is drawn hair by hair. However few they are, strands cost a third of a picture: one head at a time, nobody's in a crowd, and nobody's for a while after the card has been late with them. */
	struct FHairShare
	{
		const UWorld* World = nullptr;
		TWeakObjectPtr<const UTDHumanComponent> One;
		double At = -1.0, LateSince = -1.0, NotBefore = 0.0, Pause = 30.0, Gpu = 8.0;

		const UTDHumanComponent* Now(const UWorld& In, const FVector& Eye, const FVector& Ahead, double Lens)
		{
			const double T = In.GetRealTimeSeconds();
			if (World != &In) { *this = FHairShare(); World = &In; }
			if (T - At < 0.15) { return One.Get(); }
			At = T;
			const UTDHumanComponent* Nearest = nullptr;
			double Best = TNumericLimits<double>::Max();
			int32 About = 0;
			for (TObjectIterator<UTDHumanComponent> It; It; ++It)
			{
				FVector Head = FVector::ZeroVector;
				FRotator Look = FRotator::ZeroRotator;
				if (It->GetWorld() != &In || !It->IsVisible() || !It->GetFacing(0.f, 0.f, 0.f, Head, Look)) { continue; }
				const FVector To = Head - Eye;
				const double Far = To.Size() * Lens;
				if (Far < 1.0 || FVector::DotProduct(To.GetSafeNormal(), Ahead) < 0.35) { continue; }
				About += Far < 700.0 ? 1 : 0;
				if (Far < Best) { Best = Far; Nearest = *It; }
			}
			Gpu = FMath::Lerp(Gpu, FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)), 0.2);
			if (One.IsValid() && Gpu > 15.8)
			{
				if (LateSince < 0.0) { LateSince = T; }
				else if (T - LateSince > 1.5) { NotBefore = T + Pause; Pause = FMath::Min(2.0 * Pause, 600.0); LateSince = -1.0; }
			}
			else { LateSince = -1.0; }
			const bool bMay = Nearest != nullptr && Best < (One.Get() == Nearest ? 135.0 : 115.0) && About <= 3 && T >= NotBefore;
			One = bMay ? Nearest : nullptr;
			return One.Get();
		}
	};
	FHairShare HairShare;

	/** Whether its first level of detail is made of cards (td_ue_hair_cards.py sees to that). */
	bool HasNearCards(const UGroomComponent& L)
	{
		const UGroomAsset* Asset = L.GroomAsset;
		if (Asset == nullptr || Asset->GetHairGroupsLOD().Num() == 0) { return false; }
		const TArray<FHairLODSettings>& Of = Asset->GetHairGroupsLOD()[0].LODs;
		return Of.IsValidIndex(1) && Of[1].GeometryType == EGroomGeometryType::Cards;
	}
}

UTDHumanComponent::UTDHumanComponent()
	: Gaze(FMath::Rand())   // no two people blink together
	, Feeling(FMath::Rand())
{
}

void UTDHumanComponent::KeepDetail()
{
	const APlayerController* Player = GetWorld() != nullptr ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (Player == nullptr || Player->PlayerCameraManager == nullptr || Face == nullptr || (Locks.Num() == 0 && Crops.Num() == 0 && !bTucks)) { return; }
	// how far away it looks: a long lens brings a face closer than the feet are
	const APlayerCameraManager& Eye = *Player->PlayerCameraManager;
	const double Lens = FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(Eye.GetFOVAngle(), 10.f, 120.f) * 0.5f));
	const double Far = FVector::Dist(Eye.GetCameraLocation(), Face->GetSocketLocation(HeadBone)) * Lens;
	const int32 Mode = StrandsNow();
	const bool bMine = Mode >= 2 ? Far < 260.0 : Mode == 1 && HairShare.Now(*GetWorld(), Eye.GetCameraLocation(), Eye.GetCameraRotation().Vector(), Lens) == this;
	// 0: hair by hair. 1 and 3: cards, for which the built people have two sets; nothing at all belongs to the levels between and behind them. 4: brows and moustaches are thinner than a point of the picture. 5: beards too
	const double From[] = {HairFar.GetValueOnGameThread(), 1200.0, 2200.0};
	static const int32 Then[] = {1, 3, 4, 5};
	int32 Step = 0;
	while (Step < 3 && Far > From[Step] * (Then[Step] < HairLevel ? 0.9 : 1.0)) { ++Step; }       // a little closer before it goes back
	const int32 Level = bMine ? 0 : Then[Step];
	if (Level == HairLevel) { return; }
	HairLevel = Level;
	for (const TObjectPtr<UGroomComponent>& L : Locks)
	{
		if (L == nullptr) { continue; }
		L->SetForcedLOD(Level == 1 && !HasNearCards(*L) ? 3 : FMath::Min(Level, 3));
		if (!Tucked.Contains(L)) { L->SetVisibility(Level < 4 || L->GetName().StartsWith(TEXT("Hair")) || (Level == 4 && L->GetName().StartsWith(TEXT("Beard")))); }
	}
	// stubble and cropped hair have no cards: farther away they are painted on the skin
	for (const TObjectPtr<UGroomComponent>& L : Crops) { if (L != nullptr) { L->SetForcedLOD(0); L->SetVisibility(Level == 0); } }
	if (SkinSlot != INDEX_NONE) { Face->SetMaterial(SkinSlot, Level == 0 ? NearSkin : PaintedSkin); }
	// what a helmet leaves to be seen, where nobody has made a piece of its own for it: cards would come out through the shell
	if (bTucks) { for (const TObjectPtr<UGroomComponent>& L : Tucked) { if (L != nullptr) { L->SetForcedLOD(0); L->SetVisibility(Level == 0); } } }
}

void UTDHumanComponent::Wears(USkeletalMesh* Kit)
{
	const AActor* Who = GetChildActor();
	UTDWearComponent* Wear = Who != nullptr ? Who->FindComponentByClass<UTDWearComponent>() : nullptr;
	if (Wear != nullptr && Kit != nullptr && Wear->GetSkeletalMeshAsset() != Kit) { Wear->SetSkeletalMeshAsset(Kit); }
}

bool UTDHumanComponent::Dress(UClass* Human, USkeletalMesh* Kit, UStaticMesh* Headgear, const TArray<FName>& HiddenUnderHeadgear)
{
	if (GetChildActorClass() != Human)
	{
		SetChildActorClass(Human);
	}
	AActor* Who = GetChildActor();
	Skin = Who != nullptr ? Cast<USkeletalMeshComponent>(PartNamed(Who, TEXT("Body"))) : nullptr;
	Face = Who != nullptr ? Cast<USkeletalMeshComponent>(PartNamed(Who, TEXT("Face"))) : nullptr;
	OnHead = Who != nullptr ? Cast<UStaticMeshComponent>(PartNamed(Who, TEXT("Helmet"))) : nullptr;
	if (!IsDressed())
	{
		return false;
	}
	Usual = UsualOf(Human).Mood;
	Murmur = UsualOf(Human).Murmur;
	SetRestingMood(FTDRestingMood());
	// The body isn't drawn, but what a person wears, hands included, goes by its bones. From a few metres away on it would stop
	// moving the small ones and the fingers would stay behind as long spikes, so it keeps its finest detail whatever the face does.
	if (ULODSyncComponent* Detail = Who->FindComponentByClass<ULODSyncComponent>())
	{
		const FName Own = Skin->GetFName();
		if (Detail->ComponentsToSync.RemoveAll([Own](const FComponentSync& C) { return C.Name == Own; }) > 0)
		{
			Detail->RefreshSyncComponents();
		}
	}
	Skin->SetForcedLOD(1);   // counted from one
	// The clothes are drawn or not together with the body, which ends at the neck. From so close that only the face is in the
	// picture the collar would be gone.
	Skin->SetBoundsScale(1.5f);
	for (UPrimitiveComponent* P : TInlineComponentArray<UPrimitiveComponent*>(Who))
	{
		P->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // the owner's capsule is what you bump into and look at
	}
	if (Kit != nullptr)
	{
		UTDWearComponent* Wear = Who->FindComponentByClass<UTDWearComponent>();
		if (Wear == nullptr)
		{
			Wear = NewObject<UTDWearComponent>(Who, TEXT("Kit"), RF_Transient);
			Wear->SetupAttachment(Skin);
			Wear->SetSkeletalMeshAsset(Kit);
			Wear->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Wear->RegisterComponent();
		}
		Wear->SetSkeletalMeshAsset(Kit);
	}
	for (const TCHAR* Bone : { TEXT("clavicle_l"), TEXT("clavicle_r") })
	{
		if (bNoShoulders) { Face->HideBoneByName(Bone, PBO_None); }
	}
	if (Headgear != nullptr)
	{
		if (OnHead == nullptr)
		{
			OnHead = NewObject<UStaticMeshComponent>(Who, TEXT("Helmet"), RF_Transient);
			OnHead->SetupAttachment(Face, HeadBone);
			OnHead->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			OnHead->RegisterComponent();
		}
		OnHead->SetStaticMesh(Headgear);
		Fix(OnHead, HeadBone, FTransform::Identity);   // modelled where it sits
	}
	// under a helmet of his own as under a hat that somebody else was measured for
	Tucked.Reset();
	bTucks = false;
	for (const FName& Part : HiddenUnderHeadgear)
	{
		if (USceneComponent* Hair = PartNamed(Who, Part.ToString()))
		{
			Hair->SetVisibility(false);
			if (UGroomComponent* Strands = Cast<UGroomComponent>(Hair)) { Tucked.Add(Strands); }
		}
	}
	// A person is seen in a wet street's mirror from the picture itself. In the ray tracing scene each of them would cost a new acceleration structure every frame, for light nobody can tell from none.
	Locks.Reset();
	Crops.Reset();
	HairLevel = INDEX_NONE;
	SkinSlot = INDEX_NONE;
	const FString Short = GetNameSafe(Human).Mid(3).LeftChop(2);           // BP_Theo_C
	const FString Painted = FString::Printf(TEXT("/Game/TheDrop/Characters/%s/Kit/MI_%s_Face_Painted"), *Short, *Short);
	PaintedSkin = FPackageName::DoesPackageExist(Painted) ? LoadObject<UMaterialInterface>(nullptr, *Painted) : nullptr;
	if (const USkeletalMesh* Head = Face->GetSkeletalMeshAsset(); Head != nullptr && PaintedSkin != nullptr)
	{
		const TArray<FSkeletalMaterial>& All = Head->GetMaterials();
		for (int32 I = 0; I < All.Num(); ++I)
		{
			if (GetNameSafe(All[I].MaterialInterface).Contains(TEXT("Skin_Baked_LOD1"))) { SkinSlot = I; NearSkin = All[I].MaterialInterface; }
		}
	}
	ULODSyncComponent* Sync = Who->FindComponentByClass<ULODSyncComponent>();
	for (UPrimitiveComponent* P : TInlineComponentArray<UPrimitiveComponent*>(Who))
	{
		if (!P->IsA<UStaticMeshComponent>()) { P->SetVisibleInRayTracing(false); }
		UGroomComponent* Groom = Cast<UGroomComponent>(P);
		if (Groom == nullptr || Groom->GroomAsset == nullptr) { continue; }
		// a ponytail has its stray hairs in a group of their own, which has no cards and is not missed
		bool bCards = false;
		for (const FHairGroupsLOD& G : static_cast<const UGroomAsset*>(Groom->GroomAsset)->GetHairGroupsLOD()) { bCards = bCards || (G.LODs.IsValidIndex(2) && G.LODs[2].bVisible); }
		if (Tucked.Contains(Groom) && !bCards) { continue; }
		(bCards ? Locks : Crops).Add(Groom);
		// cards that do not follow the skin (td_ue_hair_cards.py) hang on this bone: the engine puts them there by its name
		if (Face->GetBoneIndex(HeadBone) != INDEX_NONE) { Groom->AttachmentName = HeadBone.ToString(); }
		const FName Own = Groom->GetFName();
		if (Sync != nullptr && Sync->ComponentsToSync.RemoveAll([Own](const FComponentSync& C) { return C.Name == Own; }) > 0) { Sync->RefreshSyncComponents(); }
	}
	if (GetWorld() != nullptr && GetWorld()->IsGameWorld())
	{
		KeepDetail();
		GetWorld()->GetTimerManager().SetTimer(DetailTimer, this, &UTDHumanComponent::KeepDetail, 0.2f, true, FMath::FRandRange(0.05f, 0.2f));
	}
	if (Mist == nullptr && GetWorld() != nullptr && GetWorld()->IsGameWorld())
	{
		Mist = NewObject<UTDBreathMist>(GetOwner(), NAME_None, RF_Transient);
		Mist->RegisterComponent();
		Mist->Start([Self = TWeakObjectPtr<UTDHumanComponent>(this)](FVector& At, FVector& Forward, float& Scared)
		{
			FRotator Look = FRotator::ZeroRotator;
			if (!Self.IsValid() || Self->bUnderWater || !Self->IsVisible() || !Self->GetFacing(0.f, 0.f, 0.f, At, Look))
			{
				return false;
			}
			Forward = -Look.Vector();
			At += 5.0 * Forward + FVector(0.0, 0.0, 2.5);          // where the lips are
			Forward = (Forward - FVector(0.0, 0.0, 0.10)).GetSafeNormal();
			Scared = Self->GetFear();
			return true;
		}, false);
	}
	return true;
}

void UTDHumanComponent::PutOn(UStaticMesh* Hat, USkeletalMesh* Of, float Size, const FVector& Shift, UMaterialInterface* Paint)
{
	AActor* Who = GetChildActor();
	if (Who == nullptr || Hat == nullptr || Face == nullptr || Face->GetSkeletalMeshAsset() == nullptr) { return; }
	if (OnHat == nullptr || OnHat->GetOwner() != Who)
	{
		OnHat = NewObject<UStaticMeshComponent>(Who, TEXT("Hat"), RF_Transient);
		OnHat->SetupAttachment(Face, HeadBone);
		OnHat->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		OnHat->RegisterComponent();
		HatLamp = nullptr;
	}
	OnHat->SetStaticMesh(Hat);
	if (Paint != nullptr) { OnHat->SetMaterial(0, Paint); }                                        // the shell; its webbing and buckles keep their own
	const FVector Mine = RestOf(*Face->GetSkeletalMeshAsset(), HeadBone).GetLocation();
	const FVector Theirs = Of != nullptr ? RestOf(*Of, HeadBone).GetLocation() : Mine;
	Fix(OnHat, HeadBone, FTransform(FQuat::Identity, Mine - Theirs * Size + Shift, FVector(Size)));
	// what grows below its rim is seen: from her own cards with everything above the rim cut away, or as strands of which two thirds stay inside the shell
	const FString Own = GetNameSafe(GetChildActorClass()).Mid(3).LeftChop(2);           // BP_Lena_C
	const FString Piece = FString::Printf(TEXT("/Game/TheDrop/Characters/%s/Kit/SM_%s_HelmetHair"), *Own, *Own);
	UStaticMesh* Below = GetNameSafe(Hat).Contains(TEXT("Helmet")) && FPackageName::DoesPackageExist(Piece) ? LoadObject<UStaticMesh>(nullptr, *Piece) : nullptr;
	if (Below != nullptr)
	{
		// the piece stands for all the hair on the head, whether the level says that it is hidden or not
		if (USceneComponent* Hair = PartNamed(Who, TEXT("Hair")))
		{
			Hair->SetVisibility(false);
			if (UGroomComponent* Strands = Cast<UGroomComponent>(Hair)) { Tucked.AddUnique(Strands); }
		}
		if (BelowHat == nullptr || BelowHat->GetOwner() != Who)
		{
			BelowHat = NewObject<UStaticMeshComponent>(Who, TEXT("BelowHat"), RF_Transient);
			BelowHat->SetupAttachment(Face, HeadBone);
			BelowHat->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			BelowHat->SetVisibleInRayTracing(false);
			BelowHat->RegisterComponent();
		}
		BelowHat->SetStaticMesh(Below);
		Fix(BelowHat, HeadBone, FTransform::Identity);
	}
	for (const TObjectPtr<UGroomComponent>& L : Below != nullptr ? TArray<TObjectPtr<UGroomComponent>>() : Tucked)
	{
		if (L == nullptr) { continue; }
		if (!L->GetIsHairLengthScaleEnabled()) { L->SetHairLengthScaleEnable(true); }
		L->SetHairLengthScale(0.65f);
		bTucks = true;
	}
	if (GetWorld() != nullptr && GetWorld()->IsGameWorld()) { UE_LOG(LogTemp, Display, TEXT("[TD human] %s: helmet on, hair %s"), *Who->GetName(), Below != nullptr ? TEXT("below its rim as cards") : bTucks ? TEXT("cut to its rim") : Tucked.Num() == 0 && Locks.Num() > 0 ? TEXT("as it is") : TEXT("none")); }
	HairLevel = INDEX_NONE;
}

void UTDHumanComponent::PaintHat(UMaterialInterface* With)
{
	if (OnHat != nullptr && With != nullptr) { OnHat->SetMaterial(0, With); }
}

bool UTDHumanComponent::Paint(FName Slot, UMaterialInterface* With)
{
	const AActor* Who = GetChildActor();
	UTDWearComponent* Wear = Who != nullptr ? Who->FindComponentByClass<UTDWearComponent>() : nullptr;
	const int32 Id = Wear != nullptr ? Wear->GetMaterialIndex(Slot) : INDEX_NONE;
	if (Id == INDEX_NONE || With == nullptr) { return false; }
	Wear->SetMaterial(Id, With);
	return true;
}

void UTDHumanComponent::TakeOff(const TArray<FName>& Slots)
{
	const AActor* Who = GetChildActor();
	UTDWearComponent* Wear = Who != nullptr ? Who->FindComponentByClass<UTDWearComponent>() : nullptr;
	const FSkeletalMeshRenderData* Drawn = Wear != nullptr ? Wear->GetSkeletalMeshRenderData() : nullptr;
	if (Drawn == nullptr) { return; }
	for (const FName& Slot : Slots)
	{
		const int32 Id = Wear->GetMaterialIndex(Slot);
		if (Id == INDEX_NONE) { UE_LOG(LogTemp, Warning, TEXT("[TD cast] %s has no slot %s"), *GetNameSafe(Wear->GetSkeletalMeshAsset()), *Slot.ToString()); continue; }
		for (int32 Lod = 0; Lod < Drawn->LODRenderData.Num(); ++Lod)
		{
			const TArray<FSkelMeshRenderSection>& Sections = Drawn->LODRenderData[Lod].RenderSections;
			for (int32 S = 0; S < Sections.Num(); ++S)
			{
				if (Sections[S].MaterialIndex == Id) { Wear->ShowMaterialSection(Id, S, false, Lod); }
			}
		}
	}
}

void UTDHumanComponent::LightLamp(float Candela, const FVector& At, UMaterialInterface* Glass)
{
	if (OnHat == nullptr || Candela <= 0.f) { return; }
	if (HatLamp == nullptr)
	{
		HatLamp = NewObject<USpotLightComponent>(OnHat->GetOwner(), TEXT("HatLamp"), RF_Transient);
		HatLamp->SetupAttachment(OnHat);
		HatLamp->SetMobility(EComponentMobility::Movable);
		HatLamp->SetIntensityUnits(ELightUnits::Candelas);
		HatLamp->SetAttenuationRadius(1500.f);
		HatLamp->SetInnerConeAngle(11.f);
		HatLamp->SetOuterConeAngle(37.f);
		HatLamp->SetSourceRadius(1.2f);
		HatLamp->bUseTemperature = true;
		HatLamp->Temperature = 5600.f;
		HatLamp->VolumetricScatteringIntensity = 0.3f;
		HatLamp->RegisterComponent();
		if (UStaticMesh* Ball = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")); Ball != nullptr && Glass != nullptr)
		{
			UStaticMeshComponent* Shines = NewObject<UStaticMeshComponent>(OnHat->GetOwner(), TEXT("HatGlass"), RF_Transient);
			Shines->SetupAttachment(OnHat);
			Shines->SetStaticMesh(Ball);
			Shines->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Shines->SetCastShadow(false);
			Shines->RegisterComponent();
			Shines->SetRelativeLocation(At - FVector(0.0, 3.0, 0.0));
			Shines->SetRelativeScale3D(FVector(0.021, 0.004, 0.021));
			HatGlass = Shines->CreateDynamicMaterialInstance(0, Glass);
			if (HatGlass != nullptr) { HatGlass->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Glow")), HatGlow); }
		}
	}
	HatLamp->SetRelativeLocationAndRotation(At, FRotator(-14.0, 90.0, 0.0));      // they face +y in the body's space, and look at the ground before them
	HatCandela = Candela;
	DimLamp(1.f);
}

void UTDHumanComponent::DimLamp(float Share)
{
	if (HatLamp == nullptr) { return; }
	HatLamp->SetIntensity(HatCandela * Share);
	HatLamp->SetVisibility(Share > 0.001f);
	if (HatGlass != nullptr) { HatGlass->SetScalarParameterValue(TEXT("Glow"), HatGlow * Share); }
}

bool UTDHumanComponent::GetLamp(FVector& At, FVector& Forward) const
{
	if (HatLamp == nullptr) { return false; }
	At = HatLamp->GetComponentLocation();
	Forward = HatLamp->GetForwardVector();
	return true;
}

void UTDHumanComponent::Fix(USceneComponent* What, FName Bone, const FTransform& InBody)
{
	// the head goes by the face, which turns further than the body does
	USkeletalMeshComponent* On = Bone == HeadBone ? Face : Skin;
	if (What == nullptr || On == nullptr || On->GetSkeletalMeshAsset() == nullptr)
	{
		return;
	}
	if (What->GetAttachParent() != On || What->GetAttachSocketName() != Bone)
	{
		What->AttachToComponent(On, FAttachmentTransformRules::KeepRelativeTransform, Bone);
	}
	What->SetRelativeTransform(InBody * RestOf(*On->GetSkeletalMeshAsset(), Bone).Inverse());
}

void UTDHumanComponent::TakeLoopsBeside(const UAnimSequence* Loop)
{
	Scared = ClipBeside(Loop, TEXT("Scared"));
	Start = ClipBeside(Loop, TEXT("Startle"));
	Steps = ClipBeside(Loop, TEXT("Walk"));
}

USkeletalMeshComponent* UTDHumanComponent::Also(FName Name, USkeletalMesh* What)
{
	AActor* Who = GetChildActor();
	if (Who == nullptr || Skin == nullptr) { return nullptr; }
	UTDWearComponent* Has = Cast<UTDWearComponent>(PartNamed(Who, Name.ToString()));
	if (Has == nullptr)
	{
		if (What == nullptr) { return nullptr; }
		Has = NewObject<UTDWearComponent>(Who, Name, RF_Transient);
		Has->SetupAttachment(Skin);
		Has->SetSkeletalMeshAsset(What);
		Has->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Has->RegisterComponent();
		Has->SetVisibleInRayTracing(false);
	}
	if (What != nullptr) { Has->SetSkeletalMeshAsset(What); }
	Has->SetVisibility(What != nullptr);
	return Has;
}

UStaticMeshComponent* UTDHumanComponent::Hang(FName Name, UStaticMesh* What, FName Bone, const FTransform& InBone)
{
	AActor* Who = GetChildActor();
	USkeletalMeshComponent* On = Bone == HeadBone ? Face : Skin;
	if (Who == nullptr || On == nullptr) { return nullptr; }
	UStaticMeshComponent* Has = Cast<UStaticMeshComponent>(PartNamed(Who, Name.ToString()));
	if (Has == nullptr)
	{
		if (What == nullptr) { return nullptr; }
		Has = NewObject<UStaticMeshComponent>(Who, Name, RF_Transient);
		Has->SetupAttachment(On, Bone);
		Has->SetStaticMesh(What);
		Has->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Has->RegisterComponent();
	}
	if (What != nullptr) { Has->SetStaticMesh(What); Has->SetRelativeTransform(InBone); }
	Has->SetVisibility(What != nullptr);
	return Has;
}

void UTDHumanComponent::Play(UAnimSequence* Loop, float Rate, float BlendSeconds, float StartAt)
{
	if (!IsDressed())
	{
		return;
	}
	UTDBodyAnim* Body = Cast<UTDBodyAnim>(Skin->GetAnimInstance());
	if (Body == nullptr)
	{
		Skin->SetAnimInstanceClass(UTDBodyAnim::StaticClass());
		Body = Cast<UTDBodyAnim>(Skin->GetAnimInstance());
		Face->SetAnimInstanceClass(UTDFaceAnim::StaticClass());
		Face->AddTickPrerequisiteComponent(Skin);
		if (AActor* Owner = GetOwner())
		{
			Skin->AddTickPrerequisiteActor(Owner);      // whoever stands with them turns them first, then the feet are worked out
		}
		TakeLoopsBeside(Loop);
	}
	if (Body != nullptr)
	{
		Body->Play(Loop, Rate, BlendSeconds, StartAt);
		if (bBusy)
		{
			Body->LeaveOnce(0.f);
		}
	}
}

void UTDHumanComponent::LookAround(float DeltaSeconds, bool bAtTheViewer)
{
	UTDFaceAnim* Anim = Face != nullptr ? Cast<UTDFaceAnim>(Face->GetAnimInstance()) : nullptr;
	if (Anim == nullptr)
	{
		return;
	}
	const bool bBreathesIn = WordsIn >= 0.f;
	if (bBreathesIn)
	{
		WordsIn -= DeltaSeconds;
		if (WordsIn < 0.f)
		{
			Speech.Say(TCHAR_TO_UTF8(*Words), WordsSeconds);
		}
	}
	if (Murmur != nullptr && !bBreathesIn && !Speech.IsTalking())
	{
		bMurmurs = false;
		MurmurIn -= DeltaSeconds * (1.f + 2.f * GetFear());      // in fear she clings to it
		if (MurmurIn < 0.f)
		{
			Speech.Say(TCHAR_TO_UTF8(Murmur));
			bMurmurs = true;
			MurmurIn = FMath::FRandRange(8.f, 16.f);
		}
	}
	Speech.Tick(DeltaSeconds);
	TD::Cast::MouthPose Mouth = Speech.Get();
	if (bMurmurs)
	{
		Mouth.Open *= MurmurSize;
		Mouth.Round *= MurmurSize;
		Mouth.Wide *= MurmurSize;
	}
	if (bBreathesIn)
	{
		Mouth.Open = FMath::Max(Mouth.Open, 0.22 * FMath::Sin(UE_DOUBLE_PI * FMath::Clamp(1.0 - WordsIn / BreathBeforeWords, 0.0, 1.0)));
	}
	TD::Cast::MoodInput Said;
	Said.Open = Mouth.Open;
	Said.bTalking = (Speech.IsTalking() && !bMurmurs) || WordsIn >= 0.f;
	if (!Said.bTalking)
	{
		Feeling.Settle();
	}
	// The eyes sit about 6 cm above the head bone and 9 cm in front of it. The face looks along +Y, its right is -X.
	const FTransform Space = Face->GetComponentTransform();
	const FVector From = Face->GetSocketLocation(HeadBone) + Space.TransformVectorNoScale(FVector(0.f, 9.f, 6.f));
	BeAfraid(DeltaSeconds, From);
	Feeling.Tick(DeltaSeconds, Said);
	const TD::Cast::FacePose& Feels = Feeling.Get();

	// frightened people throw their heads round
	Gaze.Spec.HeadSmoothSeconds = FMath::Lerp(0.35, 0.21, Fear.Get());
	TD::Cast::GazeInput In;
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const bool bViewer = bAtTheViewer && Player != nullptr && Player->PlayerCameraManager != nullptr;     // the player's own eyes, or the home screen's camera
	const bool bAtThreat = bThreat && !(bLooksBack && bViewer);
	if (bViewer || bAtThreat)
	{
		const FVector To = Space.InverseTransformVectorNoScale((bAtThreat ? Threat : Player->PlayerCameraManager->GetCameraLocation()) - From);
		In.bHasTarget = true;
		// nobody looks you in the eye all the time: how often they look away, and where to, is part of what they feel
		In.TargetYaw = FMath::RadiansToDegrees(FMath::Atan2(-To.X, To.Y)) + Feels.GlanceYaw;
		In.TargetPitch = FMath::RadiansToDegrees(FMath::Atan2(To.Z, FMath::Max(To.Size2D(), 1.0))) + Feels.GlancePitch;
		In.TargetCm = To.Size();
		if (bAtThreat)
		{
			// what they are afraid of they look at however far away it is, and over the shoulder if they must
			In.TargetYaw = FMath::Clamp(In.TargetYaw, -105.0, 105.0);
			In.TargetCm = FMath::Min(In.TargetCm, 500.0);
		}
	}
	if (FMath::Abs(Feels.GlanceYaw - GlancedAt) > 7.0 && FMath::FRand() < 0.45f)
	{
		Gaze.BlinkNow();                          // lids often close while the eyes go somewhere else
	}
	GlancedAt = Feels.GlanceYaw;
	// tired lids take their time, frightened ones hardly close
	const double Tired = Feeling.GetShare(TD::Cast::Mood::Tired), Afraid = Feeling.GetShare(TD::Cast::Mood::Afraid);
	Gaze.Spec.BlinkSeconds = 0.16 + 0.14 * Tired;
	Gaze.Spec.BlinkMaxSeconds = 7.0 - 2.0 * Tired + 3.0 * Afraid;
	Gaze.Tick(DeltaSeconds, In);
	Held = FMath::FInterpTo(Held, Gaze.IsLooking() ? 0.92f : 0.f, DeltaSeconds, 4.5f);
	TD::Cast::GazePose Look = Gaze.Get();
	if (Face->GetUpVector().Z < 0.5)
	{
		// Whoever lies on their back has something under their head: it can turn, but the eyes have to do the looking up and down.
		const double Sight = Look.HeadPitch + Look.EyePitch;
		Look.HeadPitch = OnPillow + 0.35 * Look.HeadPitch;
		Look.EyePitch = Sight - Look.HeadPitch;
	}
	if (Gone > 0.f)
	{
		Look.Lid = FMath::Max(Look.Lid, static_cast<double>(Gone));
		Look.EyeYaw *= 1.0 - Gone;
		Look.EyePitch = FMath::Lerp(Look.EyePitch, 6.0, static_cast<double>(Gone));
		Look.HeadYaw = FMath::Lerp(Look.HeadYaw, 17.0, static_cast<double>(Gone));
		Look.HeadPitch = FMath::Lerp(Look.HeadPitch, 0.0, static_cast<double>(Gone));
		Held = 0.f;
	}
	if (UTDBodyAnim* Body = Cast<UTDBodyAnim>(Skin->GetAnimInstance()))
	{
		Body->Look = Look;
		Body->Feels = Feels;
		Body->Held = Held;
		Body->Haste = static_cast<float>(Fear.Get());
		Body->bStands = !bLegsBusy && Scared != nullptr && Skin->GetUpVector().Z > 0.5;      // whoever cannot get up has no scared loop
	}
	Anim->Look = Look;
	Anim->Mouth = Mouth;
	Anim->Feels = Feels;
	Anim->Held = Held;
}

void UTDHumanComponent::Walk(float Speed, float CycleCm, float Phase)
{
	UTDBodyAnim* Body = Skin != nullptr ? Cast<UTDBodyAnim>(Skin->GetAnimInstance()) : nullptr;
	if (Body == nullptr || Steps == nullptr)
	{
		return;
	}
	// Whoever was recorded strides out at three metres a second. Mixed with the way they stand, the stride gets as short as their speed has it.
	constexpr float RecordedCycle = 217.f;
	Body->Walk(Steps, Phase, CycleCm / RecordedCycle * FMath::SmoothStep(3.f, 40.f, Speed));
	SetBusy(Speed > 3.f, false);
	if (LogSteps.GetValueOnGameThread() != 0)
	{
		const FVector L = Skin->GetSocketLocation(TEXT("ball_l")), R = Skin->GetSocketLocation(TEXT("ball_r"));
		UE_LOG(LogTemp, Display, TEXT("[TD steps] %s %.3f %.1f %.3f %.1f %.1f %.1f %.1f %.1f %.1f"), *GetNameSafe(GetOwner()), GetWorld()->GetTimeSeconds(), Speed, Phase, L.X, L.Y, L.Z, R.X, R.Y, R.Z);
	}
}

void UTDHumanComponent::SetBusy(bool bLegs, bool bArms)
{
	bBusy = bLegs || bArms;
	bLegsBusy = bLegs;
	if (UTDBodyAnim* Body = Skin != nullptr ? Cast<UTDBodyAnim>(Skin->GetAnimInstance()) : nullptr)
	{
		Body->bStands = Body->bStands && !bLegs;
	}
}

void UTDHumanComponent::BeAfraid(float DeltaSeconds, const FVector& Eyes)
{
	UTDFearSubsystem* Danger = GetWorld()->GetSubsystem<UTDFearSubsystem>();
	if (Danger == nullptr)
	{
		return;
	}
	FVector Where = Threat;
	const float There = Danger->FearAt(Eyes, GetOwner(), Where);
	Fear.Tick(DeltaSeconds, There);
	double Jolt = Fear.TakeStartle();
	if (Danger->GetHeld() >= 0.f)
	{
		Fear.Hold(FMath::FInterpTo(Fear.Get(), static_cast<double>(Danger->GetHeld()), static_cast<double>(DeltaSeconds), 8.0));
		Jolt = 0.0;
	}
	if (StartlesSeen >= 0 && StartlesSeen != Danger->GetStartles())
	{
		Jolt = 1.0;
	}
	StartlesSeen = Danger->GetStartles();
	if (There > 0.15f)
	{
		Threat = Where;                              // and there they go on looking while they calm down
		bThreat = true;
	}
	bThreat = bThreat && Fear.Get() > 0.2;

	// to the threat first, and then for a moment back to whoever is with them
	LookBackIn -= DeltaSeconds;
	if (!bThreat)
	{
		bLooksBack = true;
		LookBackIn = 0.f;
	}
	else if (LookBackIn < 0.f)
	{
		bLooksBack = !bLooksBack;
		LookBackIn = bLooksBack ? FMath::FRandRange(0.5f, 1.0f) : FMath::FRandRange(1.8f, 3.6f);
	}
	Feeling.Frighten(Fear.Get());

	// The body gives way later than the face and comes back slowly. People who stand together would otherwise do it in one frame.
	if ((Fear.Get() > (bScared ? 0.35 : 0.5)) == bScared)
	{
		ChangesIn = bScared ? FMath::FRandRange(0.2f, 2.5f) : FMath::FRandRange(0.02f, 0.25f);
	}
	else
	{
		ChangesIn -= DeltaSeconds;
		bScared = ChangesIn < 0.f ? !bScared : bScared;
	}
	if (Jolt > 0.0)
	{
		JoltIn = FMath::FRandRange(0.03f, 0.18f);
		JoltBy = static_cast<float>(Jolt);
	}
	UTDBodyAnim* Body = Cast<UTDBodyAnim>(Skin->GetAnimInstance());
	if (Body != nullptr && bScared)
	{
		Body->LeaveOnce(StartHolds);
	}
	if (JoltIn >= 0.f)
	{
		JoltIn -= DeltaSeconds;
		if (JoltIn < 0.f)
		{
			Feeling.Start(JoltBy);
			if (Body != nullptr && !bBusy)
			{
				Body->PlayOnce(Start, 0.55f + 0.45f * JoltBy);
			}
			UE_LOG(LogTemp, Display, TEXT("[TD fear] %s starts (%.2f), fear %.2f"), *GetNameSafe(GetOwner()), JoltBy, Fear.Get());
		}
	}
}

float UTDHumanComponent::FaceThreat(float Yaw, float Home, float DeltaSeconds)
{
	const FVector To = Threat - GetComponentLocation();
	const bool bAt = bScared && bThreat && To.Size2D() > 40.0;
	const float Off = FMath::FindDeltaAngleDegrees(Yaw, bAt ? static_cast<float>(To.Rotation().Yaw) : Home);
	// Over the shoulder is far enough for a little. Once they do turn they go all the way, quickly, and they come back in their own time.
	bTurns = FMath::Abs(Off) > (bTurns ? 3.f : bAt ? 55.f : 5.f) && (bAt || !bScared);
	const float Most = (bAt ? 240.f : 65.f) * FMath::Clamp(FMath::Abs(Off) / 50.f, 0.12f, 1.f);
	TurnSpeed = bTurns ? FMath::FInterpConstantTo(TurnSpeed, Most, DeltaSeconds, bAt ? 1100.f : 150.f) : 0.f;
	const float Step = TurnSpeed * DeltaSeconds;
	return Yaw + FMath::Clamp(Off, -Step, Step);
}

bool UTDHumanComponent::GetFacing(float Cm, float Right, float Up, FVector& OutEyes, FRotator& OutLook) const
{
	if (!IsDressed())
	{
		return false;
	}
	const FTransform Space = Face->GetComponentTransform();
	const double R = FMath::DegreesToRadians(Right), U = FMath::DegreesToRadians(Up);
	const FVector Out = Space.TransformVectorNoScale(FVector(-FMath::Sin(R) * FMath::Cos(U), FMath::Cos(R) * FMath::Cos(U), FMath::Sin(U)));
	OutEyes = Face->GetSocketLocation(HeadBone) + Space.TransformVectorNoScale(FVector(0.0, 9.0, -6.0)) + Cm * Out;     // eyes in the upper third
	OutLook = (-Out).Rotation();
	return true;
}

void UTDHumanComponent::SetRestingMood(const FTDRestingMood& Mood)
{
	const FTDRestingMood& Now = Mood.Mood != ETDMood::Unset ? Mood : Usual;
	Feeling.Rest(MoodOf(Now.Mood), Now.Strength, MoodOf(Now.Under), Now.Under != ETDMood::Unset ? Now.UnderStrength : 0.f);
}

void UTDHumanComponent::Say(const FString& Line, float Seconds, ETDMood Mood, float Strength)
{
	Speech.Stop();
	bMurmurs = false;
	MurmurIn = FMath::FRandRange(8.f, 16.f);
	Words = Line;
	WordsSeconds = Seconds;
	WordsIn = BreathBeforeWords;
	if (Mood != ETDMood::Unset)
	{
		Feeling.Feel(MoodOf(Mood), Strength > 0.f ? Strength : PlainStrength);
	}
	UE_LOG(LogTemp, Display, TEXT("[TD mood] %s speaks: %s %.2f"), *GetNameSafe(GetChildActorClass()), *StaticEnum<ETDMood>()->GetNameStringByValue(static_cast<int64>(Mood)), Strength);
}

bool UTDHumanComponent::SayAs(const UWorld* World, const FString& Name, const FString& Line, float Seconds, ETDMood Mood, float Strength)
{
	for (TObjectIterator<UTDHumanComponent> It; It; ++It)
	{
		if (World != nullptr && It->GetWorld() == World && It->IsDressed() && !Name.IsEmpty() && GetNameSafe(It->GetChildActorClass()).Contains(Name))
		{
			It->Say(Line, Seconds, Mood, Strength);
			return true;
		}
	}
	return false;
}

void UTDHumanComponent::Hush()
{
	WordsIn = -1.f;
	Speech.Stop();
}
