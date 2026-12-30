using UnrealBuildTool;

public class TheDrop : ModuleRules
{
	public TheDrop(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput" });

		// UI/: the loading screen is a Slate widget shown by the movie player while maps load
		PrivateDependencyModuleNames.AddRange(new string[] { "MoviePlayer", "Slate", "SlateCore" });

		// creatures find their way round walls on the level's navmesh (Creature/TDGlim)
		PrivateDependencyModuleNames.Add("NavigationSystem");

		// Glass/: broken panes are procedural meshes built from the fracture pattern
		PrivateDependencyModuleNames.Add("ProceduralMeshComponent");

		// Cast/: a MetaHuman's face copies the pose of its body, then looks where it is told
		PrivateDependencyModuleNames.Add("AnimGraphRuntime");

		// Scene/: cutscenes are seen through a film camera with a real lens
		PrivateDependencyModuleNames.Add("CinematicCamera");

		// Cast/: hair is strands only on a face close by, and cards from there on
		PrivateDependencyModuleNames.Add("HairStrandsCore");

		// Settings/: no more pictures a second than the screen can show
		PrivateDependencyModuleNames.Add("RHI");

		// UI/TDFrameLog: how long the game and the drawing thread took
		PrivateDependencyModuleNames.Add("RenderCore");

		// Tests/: packaged-map dependency checks in TheDrop.Assets.ByName
		PrivateDependencyModuleNames.Add("AssetRegistry");

		// Rope/ holds the rope solver (plain C++) and its Unreal component
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
