using UnrealBuildTool;
using System.Collections.Generic;

public class TheDropEditorTarget : TargetRules
{
	public TheDropEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("TheDrop");
	}
}
