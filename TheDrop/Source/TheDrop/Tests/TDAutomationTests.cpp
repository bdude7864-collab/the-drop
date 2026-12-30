// THE DROP - Unreal Automation Framework suite (TheDrop.<Area>.<Case>).
// Run all tests in one command:
//   UnrealEditor-Cmd.exe "<repo>\TheDrop\TheDrop.uproject" -ExecCmds="Automation RunTests TheDrop;Quit" -unattended -nop4 -nosplash -NullRHI

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "AssetRegistry/AssetData.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Body/TDInjury.h"
#include "Containers/Queue.h"
#include "Gear/TDLamp.h"
#include "HAL/FileManager.h"
#include "Inventory/TDCrafting.h"
#include "Inventory/TDWorkbench.h"
#include "Mission/TDMission11.h"
#include "Mission/TDMissionRow.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Radio/TDRadioSignal.h"
#include "UI/TDGameInstance.h"

#include <cmath>
#include <string>
#include <vector>

namespace
{
constexpr EAutomationTestFlags TDTestFlags =
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

FString NormalizeGamePackagePath(const FString& InLiteral)
{
	FString Trimmed = InLiteral;
	Trimmed.TrimStartAndEndInline();
	if (!Trimmed.StartsWith(TEXT("/Game/")))
	{
		return FString();
	}
	int32 DotIdx = INDEX_NONE;
	if (Trimmed.FindChar(TEXT('.'), DotIdx))
	{
		Trimmed.LeftInline(DotIdx, EAllowShrinking::No);
	}
	while (Trimmed.Len() > 6 && Trimmed.EndsWith(TEXT("/")))
	{
		Trimmed.LeftChopInline(1, EAllowShrinking::No);
	}
	return Trimmed;
}

// Extracts every string literal starting with "/Game/" outside // and /* */ comments.
void ExtractGameLiteralsFromSource(const FString& Code, const FString& RelFile, TMap<FString, TArray<FString>>& OutPackageToSites)
{
	const int32 N = Code.Len();
	int32 I = 0;
	while (I < N)
	{
		const TCHAR C = Code[I];
		// Line comment
		if (C == TEXT('/') && I + 1 < N && Code[I + 1] == TEXT('/'))
		{
			I += 2;
			while (I < N && Code[I] != TEXT('\n'))
			{
				++I;
			}
			continue;
		}
		// Block comment
		if (C == TEXT('/') && I + 1 < N && Code[I + 1] == TEXT('*'))
		{
			I += 2;
			while (I + 1 < N && !(Code[I] == TEXT('*') && Code[I + 1] == TEXT('/')))
			{
				++I;
			}
			I += 2;
			continue;
		}
		// Character literal
		if (C == TEXT('\''))
		{
			++I;
			while (I < N && Code[I] != TEXT('\''))
			{
				if (Code[I] == TEXT('\\') && I + 1 < N)
				{
					I += 2;
				}
				else
				{
					++I;
				}
			}
			++I;
			continue;
		}
		// String literal
		if (C == TEXT('"'))
		{
			++I;
			FString Literal;
			while (I < N && Code[I] != TEXT('"'))
			{
				if (Code[I] == TEXT('\\') && I + 1 < N)
				{
					Literal.AppendChar(Code[I + 1]);
					I += 2;
				}
				else
				{
					Literal.AppendChar(Code[I]);
					++I;
				}
			}
			++I;

			if (Literal.StartsWith(TEXT("/Game/")))
			{
				// Dynamic format patterns ("%s", "%02d"), folder prefixes ending in "/", and ATDRandomSoundEmitter::SoundPath
				// (a base prefix to which "_01", "_02", ... are appended) are expanded explicitly in GatherRuntimeAssembledPaths.
				if (Literal.Contains(TEXT("%")) || Literal.EndsWith(TEXT("/"))
					|| Literal == TEXT("/Game/TheDrop/Audio/Ambience/S_TD_Rockfall"))
				{
					continue;
				}
				const FString Pkg = NormalizeGamePackagePath(Literal);
				if (!Pkg.IsEmpty())
				{
					OutPackageToSites.FindOrAdd(Pkg).AddUnique(RelFile);
				}
			}
			continue;
		}
		++I;
	}
}

void GatherRuntimeAssembledPaths(TMap<FString, TArray<FString>>& OutPackageToSites)
{
	auto Add = [&OutPackageToSites](const FString& Pkg, const TCHAR* Site)
	{
		OutPackageToSites.FindOrAdd(Pkg).AddUnique(FString(Site));
	};

	// Audio/TDRandomSoundEmitter.cpp: SoundPath ("/Game/TheDrop/Audio/Ambience/S_TD_Rockfall") + "_01..05"
	for (int32 I = 1; I <= 5; ++I)
	{
		Add(FString::Printf(TEXT("/Game/TheDrop/Audio/Ambience/S_TD_Rockfall_%02d"), I), TEXT("Audio/TDRandomSoundEmitter.cpp (runtime)"));
	}

	// Body/TDFootstepComponent.cpp & Mission/TDPerson.cpp: "/Game/TheDrop/Audio/Footsteps/<Prefix>_01..N"
	for (int32 I = 1; I <= 6; ++I)
	{
		Add(FString::Printf(TEXT("/Game/TheDrop/Audio/Footsteps/S_TD_Step_Walk_%02d"), I), TEXT("Body/TDFootstepComponent.cpp (runtime)"));
		Add(FString::Printf(TEXT("/Game/TheDrop/Audio/Footsteps/S_TD_Step_Jog_%02d"), I), TEXT("Body/TDFootstepComponent.cpp (runtime)"));
	}
	for (int32 I = 1; I <= 4; ++I)
	{
		Add(FString::Printf(TEXT("/Game/TheDrop/Audio/Footsteps/S_TD_Wade_%02d"), I), TEXT("Body/TDFootstepComponent.cpp (runtime)"));
	}

	// Creature/TDGlim.cpp: Voice("/Game/TheDrop/Audio/Creature/%s.%s")
	for (const TCHAR* Name : {TEXT("S_TD_Glim_Breath"), TEXT("S_TD_Glim_Chitter"), TEXT("S_TD_Glim_Rush"), TEXT("S_TD_Glim_Skitter")})
	{
		Add(FString::Printf(TEXT("/Game/TheDrop/Audio/Creature/%s"), Name), TEXT("Creature/TDGlim.cpp (runtime)"));
	}

	// Creature/TDLooter.cpp: LooterFolder ("/Game/TheDrop/Characters/Looter/") + Kit/* and Move/AS_TD_Looter_*
	Add(TEXT("/Game/TheDrop/Characters/Looter/Kit/SKM_Looter_Kit"), TEXT("Creature/TDLooter.cpp (runtime)"));
	Add(TEXT("/Game/TheDrop/Characters/Looter/Kit/SM_Looter_Head"), TEXT("Creature/TDLooter.cpp (runtime)"));
	for (const TCHAR* Loop : {TEXT("Work"), TEXT("Idle"), TEXT("Walk"), TEXT("Run"), TEXT("Hold"), TEXT("Shoot"), TEXT("Limp")})
	{
		Add(FString::Printf(TEXT("/Game/TheDrop/Characters/Looter/Move/AS_TD_Looter_%s"), Loop), TEXT("Creature/TDLooter.cpp (runtime)"));
	}

	// Mission/TDCourtCreep.cpp: "/Game/TheDrop/Audio/Court/S_TD_Block_Groan_%02d"
	for (int32 I = 1; I <= 2; ++I)
	{
		Add(FString::Printf(TEXT("/Game/TheDrop/Audio/Court/S_TD_Block_Groan_%02d"), I), TEXT("Mission/TDCourtCreep.cpp (runtime)"));
	}

	// World/TDLiveWire.cpp: "/Game/TheDrop/Audio/Court/S_TD_Arc_%02d"
	for (int32 I = 1; I <= 3; ++I)
	{
		Add(FString::Printf(TEXT("/Game/TheDrop/Audio/Court/S_TD_Arc_%02d"), I), TEXT("World/TDLiveWire.cpp (runtime)"));
	}

	// Papers/TDPaperJournalComponent.cpp: Dir ("/Game/TheDrop/Audio/Papers/") + Name
	for (const TCHAR* Sound : {
		TEXT("S_TD_Paper_Pickup"),
		TEXT("S_TD_Paper_Old"),
		TEXT("S_TD_Paper_Bag"),
		TEXT("S_TD_Plate_Scrape"),
		TEXT("S_TD_Paper_PutAway"),
		TEXT("S_TD_Journal_Page")})
	{
		Add(FString::Printf(TEXT("/Game/TheDrop/Audio/Papers/%s"), Sound), TEXT("Papers/TDPaperJournalComponent.cpp (runtime)"));
	}

	// UI/TDGameInstance.cpp: Evidence & Glimpse loading cards ("/Game/TheDrop/UI/Loading/%s.%s") and "/Game/TheDrop/Maps/<Map>"
	for (const TCHAR* CardTex : {
		TEXT("T_TD_Loading_Ev_Courier"),
		TEXT("T_TD_Loading_Ev_Report1894"),
		TEXT("T_TD_Loading_Ev_LenaNotes"),
		TEXT("T_TD_Loading_Ev_CarrickMemo"),
		TEXT("T_TD_Loading_Ev_Diary1893"),
		TEXT("T_TD_Loading_Glimpse_Dark"),
		TEXT("T_TD_Loading_Glimpse_Red"),
		TEXT("T_TD_Loading_Glimpse_White")})
	{
		Add(FString::Printf(TEXT("/Game/TheDrop/UI/Loading/%s"), CardTex), TEXT("UI/TDGameInstance.cpp (runtime)"));
	}
	if (const UTDGameInstance* DefaultGI = GetDefault<UTDGameInstance>())
	{
		for (const FTDLoadingSpot& Spot : DefaultGI->Spots)
		{
			if (!Spot.Map.IsEmpty())
			{
				Add(FString::Printf(TEXT("/Game/TheDrop/Maps/%s"), *Spot.Map), TEXT("UI/TDGameInstance.cpp (Spots)"));
			}
		}
	}
	for (const TD::Mission::RowMission& M : TD::Mission::MissionRow())
	{
		if (M.Level != nullptr && M.Level[0] != '\0')
		{
			Add(FString::Printf(TEXT("/Game/TheDrop/Maps/%s"), UTF8_TO_TCHAR(M.Level)), TEXT("Mission/TDMissionRow.cpp (MissionRow)"));
		}
	}

	// World/TDSlideZone.cpp: "/Game/TheDrop/Environment/L2/SM_L2_Stone_%02d"
	for (int32 I = 1; I <= 6; ++I)
	{
		Add(FString::Printf(TEXT("/Game/TheDrop/Environment/L2/SM_L2_Stone_%02d"), I), TEXT("World/TDSlideZone.cpp (runtime)"));
	}
}

TArray<FString> ReadAlwaysCookDirectories()
{
	TArray<FString> Out;
	TArray<FString> RawEntries;
	GConfig->GetArray(TEXT("/Script/UnrealEd.ProjectPackagingSettings"), TEXT("DirectoriesToAlwaysCook"), RawEntries, GGameIni);
	for (const FString& Entry : RawEntries)
	{
		FString PathVal;
		if (FParse::Value(*Entry, TEXT("Path="), PathVal))
		{
			PathVal.TrimQuotesInline();
			while (PathVal.Len() > 6 && PathVal.EndsWith(TEXT("/")))
			{
				PathVal.LeftChopInline(1, EAllowShrinking::No);
			}
			if (!PathVal.IsEmpty())
			{
				Out.AddUnique(PathVal);
			}
		}
	}
	return Out;
}

bool IsUnderAlwaysCookDirectory(const FString& PackagePath, const TArray<FString>& CookDirs)
{
	for (const FString& Dir : CookDirs)
	{
		if (PackagePath.Equals(Dir, ESearchCase::IgnoreCase))
		{
			return true;
		}
		if (PackagePath.StartsWith(Dir + TEXT("/"), ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

void BuildPackagedRootAndDependencySet(IAssetRegistry& Registry, TSet<FName>& OutPackagedPackages)
{
	TQueue<FName> Queue;
	auto EnqueueRoot = [&OutPackagedPackages, &Queue](const FString& RawPath)
	{
		const FString Pkg = NormalizeGamePackagePath(RawPath);
		if (!Pkg.IsEmpty() && FPackageName::DoesPackageExist(Pkg))
		{
			const FName Name(*Pkg);
			if (!OutPackagedPackages.Contains(Name))
			{
				OutPackagedPackages.Add(Name);
				Queue.Enqueue(Name);
			}
		}
	};

	FString DefaultMap;
	if (GConfig->GetString(TEXT("/Script/EngineSettings.GameMapsSettings"), TEXT("GameDefaultMap"), DefaultMap, GEngineIni))
	{
		EnqueueRoot(DefaultMap);
	}
	FString DefaultGameMode;
	if (GConfig->GetString(TEXT("/Script/EngineSettings.GameMapsSettings"), TEXT("GlobalDefaultGameMode"), DefaultGameMode, GEngineIni))
	{
		EnqueueRoot(DefaultGameMode);
	}
	for (const TD::Mission::RowMission& M : TD::Mission::MissionRow())
	{
		if (M.Level != nullptr && M.Level[0] != '\0')
		{
			EnqueueRoot(FString::Printf(TEXT("/Game/TheDrop/Maps/%s"), UTF8_TO_TCHAR(M.Level)));
		}
	}
	if (const UTDGameInstance* DefaultGI = GetDefault<UTDGameInstance>())
	{
		for (const FTDLoadingSpot& Spot : DefaultGI->Spots)
		{
			// L_M0_RopeLab is the development rope lab, not a player-facing packaged mission map.
			if (!Spot.Map.IsEmpty() && !Spot.Map.Equals(TEXT("L_M0_RopeLab"), ESearchCase::IgnoreCase))
			{
				EnqueueRoot(FString::Printf(TEXT("/Game/TheDrop/Maps/%s"), *Spot.Map));
			}
		}
	}
	// Layer 2 playable map.
	EnqueueRoot(TEXT("/Game/TheDrop/Maps/L_L2_DaltonStreet"));

	FName Current;
	while (Queue.Dequeue(Current))
	{
		TArray<FName> Deps;
		Registry.GetDependencies(Current, Deps, UE::AssetRegistry::EDependencyCategory::Package);
		for (const FName& Dep : Deps)
		{
			if (!OutPackagedPackages.Contains(Dep))
			{
				const FString DepStr = Dep.ToString();
				if (DepStr.StartsWith(TEXT("/Game/")))
				{
					OutPackagedPackages.Add(Dep);
					Queue.Enqueue(Dep);
				}
			}
		}
	}
}
} // namespace

// -----------------------------------------------------------------------------
// 1. TheDrop.Assets.ByName
// -----------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTDAssetsByNameTest, "TheDrop.Assets.ByName", TDTestFlags)
bool FTDAssetsByNameTest::RunTest(const FString& Parameters)
{
	const FString SourceRoot = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("Source/TheDrop"));
	if (!IFileManager::Get().DirectoryExists(*SourceRoot))
	{
		AddError(FString::Printf(TEXT("Source directory not found: %s"), *SourceRoot));
		return false;
	}

	TArray<FString> SourceFiles;
	IFileManager::Get().FindFilesRecursive(SourceFiles, *SourceRoot, TEXT("*.h"), true, false);
	IFileManager::Get().FindFilesRecursive(SourceFiles, *SourceRoot, TEXT("*.cpp"), true, false, false);
	TestTrue(TEXT("Found C++ source files to scan"), SourceFiles.Num() > 20);

	TMap<FString, TArray<FString>> PackageToSites;
	for (const FString& FilePath : SourceFiles)
	{
		FString Rel = FilePath;
		FPaths::MakePathRelativeTo(Rel, *(SourceRoot + TEXT("/")));
		if (Rel.Equals(TEXT("Tests/TDAutomationTests.cpp"), ESearchCase::IgnoreCase))
		{
			continue;
		}
		FString Code;
		if (FFileHelper::LoadFileToString(Code, *FilePath))
		{
			ExtractGameLiteralsFromSource(Code, Rel, PackageToSites);
		}
	}

	GatherRuntimeAssembledPaths(PackageToSites);
	TestTrue(TEXT("Collected /Game/... asset references from C++"), PackageToSites.Num() >= 100);

	const TArray<FString> CookDirs = ReadAlwaysCookDirectories();
	TestTrue(TEXT("Read DirectoriesToAlwaysCook from DefaultGame.ini"), CookDirs.Num() > 0);

	FAssetRegistryModule& AssetRegistryModule = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry"));
	IAssetRegistry& Registry = AssetRegistryModule.Get();
	Registry.SearchAllAssets(/*bSynchronousSearch=*/true);

	TSet<FName> PackagedDependencies;
	BuildPackagedRootAndDependencySet(Registry, PackagedDependencies);

	// Documented optional music slots in Papers/TDPaperJournalComponent.h ("Missing assets are skipped quietly, so the
	// music can be dropped in later"). Still checked for cook-directory coverage so dropping them in cooks them.
	const TSet<FString> DocumentedFutureOptional = {
		TEXT("/Game/TheDrop/Audio/Music/MUS_PaperFound"),
		TEXT("/Game/TheDrop/Audio/Music/MUS_ReadingBed_Loop"),
	};

	TArray<FString> SortedPackages;
	PackageToSites.GetKeys(SortedPackages);
	SortedPackages.Sort();

	int32 CheckedCount = 0;
	for (const FString& Pkg : SortedPackages)
	{
		const FString Sites = FString::Join(PackageToSites[Pkg], TEXT(", "));
		const bool bInCookDir = IsUnderAlwaysCookDirectory(Pkg, CookDirs);
		const bool bInMapGraph = PackagedDependencies.Contains(FName(*Pkg))
			|| Pkg.Equals(TEXT("/Game/TheDrop/Maps/L_M0_RopeLab"), ESearchCase::IgnoreCase);

		if (DocumentedFutureOptional.Contains(Pkg) && !FPackageName::DoesPackageExist(Pkg))
		{
			if (!bInCookDir)
			{
				AddError(FString::Printf(TEXT("Optional future asset %s (%s) is not under DirectoriesToAlwaysCook"), *Pkg, *Sites));
			}
			continue;
		}

		++CheckedCount;
		if (!FPackageName::DoesPackageExist(Pkg))
		{
			AddError(FString::Printf(TEXT("Missing asset referenced by C++: %s (%s)"), *Pkg, *Sites));
			continue;
		}
		if (!bInCookDir && !bInMapGraph)
		{
			AddError(FString::Printf(TEXT("Uncooked asset referenced by C++ (neither in DirectoriesToAlwaysCook nor referenced by a packaged map): %s (%s)"),
				*Pkg, *Sites));
		}
	}

	AddInfo(FString::Printf(TEXT("Verified %d existing C++-referenced /Game packages against disk, %d AlwaysCook folders, and %d packaged-map transitive packages."),
		CheckedCount, CookDirs.Num(), PackagedDependencies.Num()));
	return !HasAnyErrors();
}

// -----------------------------------------------------------------------------
// 2. TheDrop.Mission.Row
// -----------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTDMissionRowTest, "TheDrop.Mission.Row", TDTestFlags)
bool FTDMissionRowTest::RunTest(const FString& Parameters)
{
	const std::vector<TD::Mission::RowMission>& Row = TD::Mission::MissionRow();
	if (!TestTrue(TEXT("MissionRow has at least 3 missions"), Row.size() >= 3))
	{
		return false;
	}

	const UTDGameInstance* DefaultGI = GetDefault<UTDGameInstance>();
	if (!TestNotNull(TEXT("UTDGameInstance CDO exists"), DefaultGI))
	{
		return false;
	}

	TSet<FString> SeenIds;
	TSet<FString> SeenLevels;
	for (size_t I = 0; I < Row.size(); ++I)
	{
		const TD::Mission::RowMission& M = Row[I];
		const FString Id = UTF8_TO_TCHAR(M.Id != nullptr ? M.Id : "");
		const FString Level = UTF8_TO_TCHAR(M.Level != nullptr ? M.Level : "");
		TestFalse(FString::Printf(TEXT("Mission[%d] Id is non-empty"), static_cast<int32>(I)), Id.IsEmpty());
		TestFalse(FString::Printf(TEXT("Mission[%d] Level is non-empty"), static_cast<int32>(I)), Level.IsEmpty());
		TestFalse(FString::Printf(TEXT("Mission Id %s is unique"), *Id), SeenIds.Contains(Id));
		TestFalse(FString::Printf(TEXT("Mission Level %s is unique"), *Level), SeenLevels.Contains(Level.ToLower()));
		SeenIds.Add(Id);
		SeenLevels.Add(Level.ToLower());

		TestEqual(FString::Printf(TEXT("FindMission(%s) finds row entry"), *Id), TD::Mission::FindMission(M.Id), &M);
		TestEqual(FString::Printf(TEXT("MissionInLevel(%s) finds row entry"), *Level), TD::Mission::MissionInLevel(M.Level), &M);
		const std::string UpperLevel = TCHAR_TO_UTF8(*Level.ToUpper());
		TestEqual(FString::Printf(TEXT("MissionInLevel(%s) is case-insensitive"), *Level.ToUpper()),
			TD::Mission::MissionInLevel(UpperLevel), &M);

		const FString MapPkg = FString::Printf(TEXT("/Game/TheDrop/Maps/%s"), *Level);
		TestTrue(FString::Printf(TEXT("Mission %s map package exists (%s)"), *Id, *MapPkg), FPackageName::DoesPackageExist(MapPkg));

		const bool bHasSpot = DefaultGI->Spots.ContainsByPredicate([&Level](const FTDLoadingSpot& S)
		{
			return S.Map.Equals(Level, ESearchCase::IgnoreCase);
		});
		TestTrue(FString::Printf(TEXT("Mission %s (%s) has a loading spot in UTDGameInstance"), *Id, *Level), bHasSpot);

		const TD::Mission::RowMission* Next = TD::Mission::MissionAfter(M.Id);
		if (I + 1 < Row.size())
		{
			TestEqual(FString::Printf(TEXT("Mission %s advances to %s"), *Id, UTF8_TO_TCHAR(Row[I + 1].Id)), Next, &Row[I + 1]);
		}
		else
		{
			TestNull(FString::Printf(TEXT("Last mission %s reaches clean end (nullptr)"), *Id), Next);
		}
	}

	TestNull(TEXT("FindMission(None) is nullptr"), TD::Mission::FindMission("None"));
	TestNull(TEXT("MissionAfter(None) is nullptr"), TD::Mission::MissionAfter("None"));

	for (const FTDLoadingSpot& Spot : DefaultGI->Spots)
	{
		TestFalse(TEXT("Loading spot Map is non-empty"), Spot.Map.IsEmpty());
		TestFalse(FString::Printf(TEXT("Loading spot %s Place is non-empty"), *Spot.Map), Spot.Place.IsEmpty());
		const FString MapPkg = FString::Printf(TEXT("/Game/TheDrop/Maps/%s"), *Spot.Map);
		TestTrue(FString::Printf(TEXT("Loading spot map exists (%s)"), *MapPkg), FPackageName::DoesPackageExist(MapPkg));
		if (!Spot.bNoPicture)
		{
			const FString ImgPkg = NormalizeGamePackagePath(Spot.Image.ToSoftObjectPath().ToString());
			TestTrue(FString::Printf(TEXT("Loading spot %s image exists (%s)"), *Spot.Map, *ImgPkg),
				!ImgPkg.IsEmpty() && FPackageName::DoesPackageExist(ImgPkg));
		}
	}

	return !HasAnyErrors();
}

// -----------------------------------------------------------------------------
// 3. Crafting and the workbench
// -----------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTDCraftingRecipesTest, "TheDrop.Crafting.RecipesAndLimits", TDTestFlags)
bool FTDCraftingRecipesTest::RunTest(const FString& Parameters)
{
	using namespace TD::Craft;

	TestEqual(TEXT("Four craftable recipes"), static_cast<int32>(Recipes().size()), 4);
	TestTrue(TEXT("MedKit is crafted"), IsCrafted(Item::MedKit));
	TestTrue(TEXT("Lure is crafted"), IsCrafted(Item::Lure));
	TestTrue(TEXT("RedFlare is crafted"), IsCrafted(Item::RedFlare));
	TestTrue(TEXT("PrySpike is crafted"), IsCrafted(Item::PrySpike));
	TestFalse(TEXT("RescueFlare is found, never crafted"), IsCrafted(Item::RescueFlare));
	TestFalse(TEXT("RadioRelay is found, never crafted"), IsCrafted(Item::RadioRelay));

	// Shared resources: 3 cloth + 1 alcohol can make either a MedKit or a RedFlare, not both.
	Stock S;
	S.Add(Item::Cloth, 3);
	S.Add(Item::Alcohol, 1);
	TestEqual(TEXT("Can make MedKit before"), Check(S, *RecipeFor(Item::MedKit)), Refusal::None);
	TestEqual(TEXT("Can make RedFlare before"), Check(S, *RecipeFor(Item::RedFlare)), Refusal::None);

	Work W;
	TestEqual(TEXT("Start MedKit craft"), W.Start(S, *RecipeFor(Item::MedKit)), Refusal::None);
	TestTrue(TEXT("Finish MedKit craft"), W.Tick(10.0, S));
	TestEqual(TEXT("Have 1 MedKit"), S.Count(Item::MedKit), 1);
	TestEqual(TEXT("RedFlare now short of spirit/cloth"), Check(S, *RecipeFor(Item::RedFlare)), Refusal::MissingParts);

	// Carry limits and missing-part reporting.
	Stock Cap;
	TestEqual(TEXT("Cloth carry capped at 3"), Cap.Add(Item::Cloth, 5), 3);
	TestEqual(TEXT("Parts uncapped at 40"), Cap.Add(Item::Parts, 40), 40);
	TestEqual(TEXT("Ammo carry capped at 15"), Cap.Add(Item::Ammo, 20), 15);
	Cap.Add(Item::MedKit, 2);
	Cap.Add(Item::Alcohol, 3);
	TestEqual(TEXT("Third MedKit refused as Full"), Check(Cap, *RecipeFor(Item::MedKit)), Refusal::Full);

	Stock SpikeStock;
	SpikeStock.Add(Item::Blade, 1);
	SpikeStock.Add(Item::Tape, 1);
	const Recipe& Spike = *RecipeFor(Item::PrySpike);
	TestEqual(TEXT("PrySpike without steel part refused"), Check(SpikeStock, Spike), Refusal::MissingParts);
	int32 ShortParts = 0;
	for (const Need& N : Spike.Needs)
	{
		if (N.What == Item::Parts)
		{
			ShortParts += Short(SpikeStock, N);
		}
	}
	TestEqual(TEXT("PrySpike reports 1 missing part"), ShortParts, 1);
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTDCraftingWorkTest, "TheDrop.Crafting.TimedWorkAndCancel", TDTestFlags)
bool FTDCraftingWorkTest::RunTest(const FString& Parameters)
{
	using namespace TD::Craft;

	Stock S;
	S.Add(Item::Battery, 2);
	S.Add(Item::Tape, 2);
	S.Add(Item::Parts, 6);

	Work W;
	TestEqual(TEXT("Start Lure craft"), W.Start(S, *RecipeFor(Item::Lure)), Refusal::None);
	TestEqual(TEXT("Second craft refused while Busy"), W.Start(S, *RecipeFor(Item::Lure)), Refusal::Busy);
	TestFalse(TEXT("Halfway tick does not finish"), W.Tick(2.0, S));
	TestTrue(TEXT("Progress near 0.5 at 2 s"), W.GetProgress() > 0.45 && W.GetProgress() < 0.55);
	TestEqual(TEXT("Nothing consumed before completion"), S.Count(Item::Tape), 2);

	W.Cancel();
	TestFalse(TEXT("Cancel clears busy"), W.IsBusy());
	TestEqual(TEXT("Cancel loses no tape"), S.Count(Item::Tape), 2);
	TestEqual(TEXT("Cancel produces no lure"), S.Count(Item::Lure), 0);

	// Re-check stock on finish: losing parts mid-craft aborts cleanly.
	Stock Lost;
	Lost.Add(Item::Cloth, 2);
	Lost.Add(Item::Alcohol, 1);
	Work WLost;
	WLost.Start(Lost, *RecipeFor(Item::MedKit));
	WLost.Tick(1.0, Lost);
	Lost.Take(Item::Alcohol, 1);
	TestFalse(TEXT("Craft aborts if parts spent meanwhile"), WLost.Tick(10.0, Lost));
	TestEqual(TEXT("Remaining cloth untouched on abort"), Lost.Count(Item::Cloth), 2);
	TestFalse(TEXT("Work no longer busy after abort"), WLost.IsBusy());

	// Large single frame completes at most one item.
	Stock Hitch;
	Hitch.Add(Item::Blade, 3);
	Hitch.Add(Item::Tape, 3);
	Hitch.Add(Item::Parts, 3);
	Work WHitch;
	WHitch.Start(Hitch, *RecipeFor(Item::PrySpike));
	TestTrue(TEXT("Long hitch finishes craft once"), WHitch.Tick(30.0, Hitch));
	TestFalse(TEXT("Subsequent hitch does not craft a second item"), WHitch.Tick(30.0, Hitch));
	TestEqual(TEXT("Exactly one PrySpike made"), Hitch.Count(Item::PrySpike), 1);
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTDWorkbenchTest, "TheDrop.Workbench.UpgradesAndTunings", TDTestFlags)
bool FTDWorkbenchTest::RunTest(const FString& Parameters)
{
	using namespace TD::Craft;

	Stock S;
	S.Add(Item::Parts, 30);
	Done Got{};
	const int32 Reflector = UpgradeIndex("LampReflector");
	const int32 Driver = UpgradeIndex("LampDriver");
	const int32 Grip = UpgradeIndex("PistolGrip");
	TestTrue(TEXT("Valid upgrade indices"), Reflector >= 0 && Driver >= 0 && Grip >= 0);
	TestEqual(TEXT("Unknown upgrade returns -1"), UpgradeIndex("NoSuchUpgrade"), -1);

	TestEqual(TEXT("Later upgrade waits for previous"), CheckUpgrade(S, Got, Driver, false), BenchRefusal::NeedsPrevious);
	TestEqual(TEXT("First lamp upgrade allowed"), CheckUpgrade(S, Got, Reflector, false), BenchRefusal::None);
	Got[Reflector] = true;
	S.Take(Item::Parts, Upgrades()[Reflector].Parts);
	TestEqual(TEXT("Completed upgrade refused as Owned"), CheckUpgrade(S, Got, Reflector, false), BenchRefusal::Owned);
	TestEqual(TEXT("Second upgrade refused when short on parts"), CheckUpgrade(S, Got, Driver, false), BenchRefusal::Parts);

	Stock Rich;
	Rich.Add(Item::Parts, 100);
	Done None{}, All{};
	All.fill(true);
	TestEqual(TEXT("Pistol upgrade waits for pistol"), CheckUpgrade(Rich, None, Grip, false), BenchRefusal::NeedsPistol);
	TestEqual(TEXT("Pistol upgrade allowed once pistol owned"), CheckUpgrade(Rich, None, Grip, true), BenchRefusal::None);

	const LampTuning L0 = LampFor(None), L1 = LampFor(All);
	const RopeTuning R0 = RopeFor(None), R1 = RopeFor(All);
	const PistolTuning P0 = PistolFor(None), P1 = PistolFor(All);
	TestEqual(TEXT("Base lamp lumens multiplier is 1"), L0.WhiteLumens, 1.0);
	TestTrue(TEXT("Upgraded lamp white output > 649 lm"), L1.WhiteLumens * 450.0 > 649.0);
	TestEqual(TEXT("Upgraded lamp cell life x1.5"), L1.CellLife, 1.5);
	TestEqual(TEXT("Base rope wear multiplier is 1"), R0.EdgeWear, 1.0);
	TestEqual(TEXT("Upgraded rope wear halved"), R1.EdgeWear, 0.5);
	TestEqual(TEXT("Upgraded rope climb rate x1.15"), R1.ClimbRate, 1.15);
	TestEqual(TEXT("Upgraded rope rig time x0.85"), R1.RigTime, 0.85);
	TestFalse(TEXT("Base pistol has no glow sights"), P0.bGlowSights);
	TestTrue(TEXT("Upgraded pistol has reduced sway and glow sights"), P1.Sway < 1.0 && P1.bGlowSights);
	return !HasAnyErrors();
}

// -----------------------------------------------------------------------------
// 4. Lamp cells
// -----------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTDLampCellsTest, "TheDrop.Lamp.CellsAndBrownOut", TDTestFlags)
bool FTDLampCellsTest::RunTest(const FString& Parameters)
{
	using namespace TD::Gear;

	Lamp L;
	TestEqual(TEXT("Cycle 1 -> White"), L.Cycle(), LampMode::White);
	TestTrue(TEXT("White is visible to Glims"), L.IsVisibleToGlims());
	TestEqual(TEXT("Cycle 2 -> Red"), L.Cycle(), LampMode::Red);
	TestFalse(TEXT("Red is invisible to Glims"), L.IsVisibleToGlims());
	TestEqual(TEXT("Cycle 3 -> Off"), L.Cycle(), LampMode::Off);

	// Run times: 15 min white, 120 min red, 0 drain off.
	Lamp White, Red, Off;
	White.SetMode(LampMode::White);
	Red.SetMode(LampMode::Red);
	White.Tick(900.0);
	Red.Tick(7199.0);
	Off.Tick(3600.0);
	TestTrue(TEXT("White cell dies at 15 min"), White.IsDead() && White.Lumens(0.0) == 0.0);
	TestFalse(TEXT("White dead cell is no longer visible to Glims"), White.IsVisibleToGlims());
	TestFalse(TEXT("Red cell still alive just under 2 h"), Red.IsDead());
	Red.Tick(2.0);
	TestTrue(TEXT("Red cell dies at 2 h"), Red.IsDead());
	TestEqual(TEXT("Off uses no charge"), Off.GetCharge(), 1.0);

	// Brown-out below 15 % and fresh-cell swap.
	Lamp Brown;
	Brown.SetMode(LampMode::White);
	Brown.Tick(0.80 * 900.0);
	TestEqual(TEXT("Full strength at 20 % charge"), Brown.Strength(), 1.0);
	Brown.Tick(0.10 * 900.0);
	const double At10 = Brown.Strength();
	TestTrue(TEXT("Brown-out reduces strength at 10 % charge"), Brown.IsLow() && At10 > 0.6 && At10 < 0.8);
	int32 Dips = 0;
	for (int32 I = 0; I < 1000; ++I)
	{
		if (Brown.Lumens(I * 0.01) < 0.5 * Brown.Spec.WhiteLumens * At10)
		{
			++Dips;
		}
	}
	TestTrue(TEXT("Browning-out cell stutters"), Dips > 20 && Dips < 600);
	Brown.Tick(200.0);
	TestTrue(TEXT("Cell dies after remaining charge"), Brown.IsDead());
	Brown.Recharge();
	TestEqual(TEXT("Fresh cell restores full charge"), Brown.GetCharge(), 1.0);
	TestEqual(TEXT("Fresh cell restores 900 s white runtime"), Brown.SecondsLeft(), 900.0);
	return !HasAnyErrors();
}

// -----------------------------------------------------------------------------
// 5. Injuries
// -----------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTDInjuryModelTest, "TheDrop.Injury.HitsAndTreatment", TDTestFlags)
bool FTDInjuryModelTest::RunTest(const FString& Parameters)
{
	using namespace TD::Body;
	const auto DropSpeed = [](double HeightM) { return std::sqrt(2.0 * 9.81 * HeightM); };

	const double Heights[] = {0.5, 1.0, 2.0, 4.0, 7.0, 12.0};
	const Severity Expect[] = {Severity::None, Severity::Jolt, Severity::Minor, Severity::Serious, Severity::Critical, Severity::Fatal};
	for (int32 I = 0; I < 6; ++I)
	{
		Condition C;
		TestEqual(FString::Printf(TEXT("Drop %.1f m severity"), Heights[I]), C.Land(DropSpeed(Heights[I])), Expect[I]);
	}

	Condition Soft;
	TestEqual(TEXT("Soft ground softens 2 m drop to Jolt"), Soft.Land(DropSpeed(2.0), 0.8), Severity::Jolt);
	TestFalse(TEXT("Winded Jolt needs no med kit"), Soft.CanTreat());
	TestEqual(TEXT("Jolt winds for 1.5 s without lasting walk penalty"), Soft.GetEffects().WindedSeconds, 1.5);

	Condition SwingA, SwingB, GlassA, GlassB, GlimHit;
	TestEqual(TEXT("3.0 m/s swing absorbed by feet/hands"), SwingA.SwingInto(3.0), Severity::None);
	TestEqual(TEXT("5.0 m/s swing into rock is Minor"), SwingB.SwingInto(5.0), Severity::Minor);
	TestEqual(TEXT("1.7 m/s glass break is Jolt"), GlassA.CutBy(1.7), Severity::Jolt);
	TestEqual(TEXT("5.0 m/s glass break is Serious"), GlassB.CutBy(5.0), Severity::Serious);
	TestEqual(TEXT("Glim strike is Serious dislocated shoulder"), GlimHit.Add(Severity::Serious, Cause::Glim), Severity::Serious);
	TestEqual(TEXT("Glim injury label"), FString(UTF8_TO_TCHAR(InjuryLabel(Severity::Serious, Cause::Glim))), FString(TEXT("dislocated shoulder")));

	// Two untreated critical hits are fatal; treating the first prevents death on the second.
	Condition TwoCrit;
	TwoCrit.Catch(13000.0);
	TestEqual(TEXT("Second untreated Critical is Fatal"), TwoCrit.Catch(13000.0), Severity::Fatal);
	TestTrue(TEXT("Condition is dead and untreatable"), TwoCrit.IsDead() && !TwoCrit.Treat().bDone);

	Condition Stabilised;
	Stabilised.Catch(13000.0);
	const Treatment FirstTreat = Stabilised.Treat();
	TestTrue(TEXT("Critical treated down to Serious"), FirstTreat.bDone && FirstTreat.Now == Severity::Serious);
	TestEqual(TEXT("Critical after stabilised Critical is non-fatal Critical"), Stabilised.Catch(13000.0), Severity::Critical);
	TestFalse(TEXT("Stabilised climber survives second catch"), Stabilised.IsDead());
	return !HasAnyErrors();
}

// -----------------------------------------------------------------------------
// 6. TDMission11
// -----------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTDMission11Test, "TheDrop.Mission11.BridgeStepsAndPrompts", TDTestFlags)
bool FTDMission11Test::RunTest(const FString& Parameters)
{
	using namespace TD::Mission;

	auto Run = [](Bridge11& B, double Seconds, const Input11& In, CueKind Kind, std::vector<Cue>* All = nullptr)
	{
		int32 Count = 0;
		for (double T = 0.0; T < Seconds; T += 1.0 / 60.0)
		{
			for (const Cue& C : B.Tick(1.0 / 60.0, In))
			{
				if (C.Kind == Kind)
				{
					++Count;
				}
				if (All != nullptr)
				{
					All->push_back(C);
				}
			}
		}
		return Count;
	};

	Bridge11 B;
	std::vector<Cue> AllCues;
	const Input11 Hang{true, false, 28.5};
	TestEqual(TEXT("Moss comes on radio after 2 s"), Run(B, 2.5, Hang, CueKind::Radio, &AllCues), 1);
	TestEqual(TEXT("Step advances to Down"), B.GetStep(), Step11::Down);

	const Input11 Chord{true, false, 25.3};
	Run(B, 1.0, Chord, CueKind::Radio, &AllCues);
	TestEqual(TEXT("1 s at chord not yet counted"), B.GetStep(), Step11::Down);
	TestEqual(TEXT("2 s at chord triggers Eli + Moss lines"), Run(B, 1.5, Chord, CueKind::Radio, &AllCues), 2);
	TestEqual(TEXT("Step advances to ChangeOver"), B.GetStep(), Step11::ChangeOver);

	const Input11 DescenderUp{true, false, 27.5};
	TestEqual(TEXT("No collapse without ascenders"), Run(B, 2.0, DescenderUp, CueKind::Collapse, &AllCues), 0);

	const Input11 Climbed{true, true, 26.9};
	TestEqual(TEXT("1.6 m climb on ascenders triggers Low Bank collapse"), Run(B, 0.1, Climbed, CueKind::Collapse, &AllCues), 1);
	TestEqual(TEXT("Step advances to Collapse"), B.GetStep(), Step11::Collapse);
	TestEqual(TEXT("Silence for 3 s after collapse"), Run(B, 3.0, Climbed, CueKind::Radio, &AllCues), 0);
	TestEqual(TEXT("Three radio lines at 4 s after collapse"), Run(B, 1.5, Climbed, CueKind::Radio, &AllCues), 3);
	TestEqual(TEXT("Step advances to Out"), B.GetStep(), Step11::Out);

	const Input11 OnDeck{true, true, 31.3};
	TestEqual(TEXT("Climbing onto walkway finishes mission"), Run(B, 0.1, OnDeck, CueKind::Done, &AllCues), 1);
	TestEqual(TEXT("Step is Done"), B.GetStep(), Step11::Done);
	TestEqual(TEXT("Done fires only once"), Run(B, 2.0, OnDeck, CueKind::Done, &AllCues), 0);

	int32 Prompts = 0;
	int32 DistinctPadPrompts = 0;
	for (const Cue& C : AllCues)
	{
		if (C.Kind == CueKind::Prompt)
		{
			++Prompts;
			if (!C.PadText.empty() && C.PadText != C.Text)
			{
				++DistinctPadPrompts;
			}
		}
	}
	TestEqual(TEXT("Four tutorial prompts emitted"), Prompts, 4);
	TestEqual(TEXT("Every tutorial prompt has dedicated pad text"), DistinctPadPrompts, 4);
	return !HasAnyErrors();
}

// -----------------------------------------------------------------------------
// 7. Radio signal
// -----------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTDRadioSignalTest, "TheDrop.Radio.DepthAndRelays", TDTestFlags)
bool FTDRadioSignalTest::RunTest(const FString& Parameters)
{
	using namespace TD::Radio;
	const Spec S;
	const Point Base{0.0, 0.0, 0.0};

	TestEqual(TEXT("Clear at 20 m depth"), Strength(S, Base, {5.0, 0.0, -20.0}, nullptr, 0), 1.0);
	const double MidFade = Strength(S, Base, {5.0, 0.0, -42.0}, nullptr, 0);
	TestTrue(TEXT("Fading around 42 m depth"), MidFade > 0.4 && MidFade < 0.6);
	TestEqual(TEXT("Dead by 55 m depth without relays"), Strength(S, Base, {5.0, 0.0, -55.0}, nullptr, 0), 0.0);
	TestEqual(TEXT("Surface street 300 m away stays clear"), Strength(S, Base, {300.0, 0.0, 10.0}, nullptr, 0), 1.0);

	const Relay Chain[2] = {{{0.0, 0.0, -30.0}, false}, {{0.0, 0.0, -75.0}, true}};
	TestEqual(TEXT("Two-relay chain carries clear signal to 100 m"), Strength(S, Base, {0.0, 0.0, -100.0}, Chain, 2), 1.0);

	const Relay Orphan[1] = {{{0.0, 0.0, -75.0}, true}};
	TestEqual(TEXT("Unfed deep relay passes nothing on"), Strength(S, Base, {0.0, 0.0, -100.0}, Orphan, 1), 0.0);

	const Relay NoSightToEli[2] = {{{0.0, 0.0, -30.0}, false}, {{0.0, 0.0, -75.0}, false}};
	TestEqual(TEXT("Relay hidden from listener delivers 0"), Strength(S, Base, {0.0, 0.0, -100.0}, NoSightToEli, 2), 0.0);

	const bool BlockedLink[4] = {true, false, false, true};
	TestEqual(TEXT("Relays hidden from each other deliver 0"), Strength(S, Base, {0.0, 0.0, -100.0}, Chain, 2, BlockedLink), 0.0);

	const Relay Single[1] = {{{0.0, 0.0, -30.0}, true}};
	TestEqual(TEXT("40 m from relay is 1.0"), Strength(S, Base, {0.0, 0.0, -70.0}, Single, 1), 1.0);
	const double Edge = Strength(S, Base, {0.0, 0.0, -82.0}, Single, 1);
	TestTrue(TEXT("52 m from relay fades around 0.5"), Edge > 0.4 && Edge < 0.6);
	TestEqual(TEXT("65 m from relay is 0.0"), Strength(S, Base, {0.0, 0.0, -95.0}, Single, 1), 0.0);
	return !HasAnyErrors();
}

#endif // WITH_DEV_AUTOMATION_TESTS
