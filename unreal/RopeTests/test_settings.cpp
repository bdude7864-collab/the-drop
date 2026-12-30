// THE DROP - offline tests for player settings: clamping, stepping, parsing, formatting and INI serialization.
#include "../Source/TheDrop/Settings/TDSettingsData.h"

#include <cmath>
#include <cstdio>
#include <limits>
#include <string>

using namespace TD::Settings;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

bool Near(double A, double B, double Tol = 1e-6)
{
	return std::fabs(A - B) <= Tol;
}

void TestDefaultsAndClamp()
{
	Values V;
	const bool bDef = V.Quality == 2 && V.WindowMode == 1 && Near(V.Brightness, 2.20) && Near(V.MasterVolume, 1.0)
		&& Near(V.VoiceVolume, 1.0) && Near(V.EffectsVolume, 1.0) && Near(V.MouseLook, 1.0) && Near(V.PadLook, 1.0)
		&& !V.bInvertY && Near(V.HeadMotion, 1.0) && V.WordSize == 1;
	Report("s1 sensible defaults out of the box", bDef, FormatValue(V, Field::Quality).c_str());

	Values Bad;
	Bad.Quality = 99;
	Bad.WindowMode = -4;
	Bad.Brightness = 0.2;
	Bad.MasterVolume = -1.5;
	Bad.VoiceVolume = 4.0;
	Bad.EffectsVolume = std::numeric_limits<double>::quiet_NaN();
	Bad.MouseLook = 0.01;
	Bad.PadLook = 9.0;
	Bad.HeadMotion = 0.34;
	Bad.WordSize = 8;
	Clamp(Bad);
	const bool bClamped = Bad.Quality == 3 && Bad.WindowMode == 0 && Near(Bad.Brightness, 1.80)
		&& Near(Bad.MasterVolume, 0.0) && Near(Bad.VoiceVolume, 1.0) && Near(Bad.EffectsVolume, 1.0)
		&& Near(Bad.MouseLook, 0.20) && Near(Bad.PadLook, 2.50) && Near(Bad.HeadMotion, 0.30) && Bad.WordSize == 2;
	Report("s2 out-of-range and NaN values clamp and snap cleanly", bClamped, "all 11 fields bounded");
}

void TestStepsAndSliders()
{
	Values V;
	// Discrete choices wrap around cleanly; sliders stop at their ends instead of blasting from 0 % to 100 %.
	Step(V, Field::Quality, 1);   // High -> Epic
	const int Q1 = V.Quality;
	Step(V, Field::Quality, 1);   // Epic -> Low
	const int Q2 = V.Quality;

	V.MasterVolume = 0.05;
	Step(V, Field::MasterVolume, -1);   // -> 0.00
	const double Zero = V.MasterVolume;
	Step(V, Field::MasterVolume, -1);   // stays 0.00
	const double StillZero = V.MasterVolume;

	Step(V, Field::InvertY, -1);
	const bool bInv1 = V.bInvertY;
	Step(V, Field::InvertY, 1);
	const bool bInv2 = V.bInvertY;

	SetNormalized01(V, Field::Brightness, 0.0);
	const double G0 = V.Brightness;
	SetNormalized01(V, Field::Brightness, 1.0);
	const double G1 = V.Brightness;
	SetNormalized01(V, Field::MouseLook, 0.5);

	Report("s3 choice rows wrap, volume sliders stop at 0 %, mouse bar click snaps",
		Q1 == 3 && Q2 == 0 && Near(Zero, 0.0) && Near(StillZero, 0.0) && bInv1 && !bInv2
		&& Near(G0, 1.80) && Near(G1, 2.60) && Near(Normalized01(V, Field::Brightness), 1.0)
		&& V.MouseLook >= 1.29 && V.MouseLook <= 1.41,
		FormatValue(V, Field::MouseLook).c_str());
}

void TestParsingAndAliases()
{
	Values V;
	Field F = Field::Quality;
	const bool bOk =
		ParseField("gamma", F) && F == Field::Brightness && SetFromText(V, F, "2.45") &&
		ParseField("voices", F) && F == Field::VoiceVolume && SetFromText(V, F, "65%") &&
		ParseField("sfx", F) && F == Field::EffectsVolume && SetFromText(V, F, "40") &&
		ParseField("mouse", F) && F == Field::MouseLook && SetFromText(V, F, "1.4") &&
		ParseField("pad_look", F) && F == Field::PadLook && SetFromText(V, F, "80%") &&
		ParseField("invert", F) && F == Field::InvertY && SetFromText(V, F, "on") &&
		ParseField("head", F) && F == Field::HeadMotion && SetFromText(V, F, "off") &&
		ParseField("words", F) && F == Field::WordSize && SetFromText(V, F, "large") &&
		ParseField("window", F) && F == Field::WindowMode && SetFromText(V, F, "windowed") &&
		ParseField("quality", F) && F == Field::Quality && SetFromText(V, F, "medium") &&
		!ParseField("not_a_setting", F) &&
		!SetFromText(V, Field::Quality, "ultra_potato") &&
		!SetFromText(V, Field::Brightness, "abc");

	const bool bVals = V.Quality == 1 && V.WindowMode == 2 && Near(V.Brightness, 2.45)
		&& Near(V.VoiceVolume, 0.65) && Near(V.EffectsVolume, 0.40) && Near(V.MouseLook, 1.40)
		&& Near(V.PadLook, 0.80) && V.bInvertY && Near(V.HeadMotion, 0.0) && V.WordSize == 2
		&& FormatValue(V, Field::HeadMotion) == "OFF" && FormatValue(V, Field::WordSize) == "LARGE"
		&& WordSizeScale(0) < WordSizeScale(1) && WordSizeScale(1) < WordSizeScale(2);
	Report("s4 TD_Set aliases, percentages and invalid inputs handled", bOk && bVals, FormatValue(V, Field::VoiceVolume).c_str());
}

void TestReadAndWrite()
{
	Values Written;
	Written.Quality = 0;
	Written.WindowMode = 2;
	Written.Brightness = 2.35;
	Written.MasterVolume = 0.85;
	Written.VoiceVolume = 0.70;
	Written.EffectsVolume = 0.55;
	Written.MouseLook = 1.60;
	Written.PadLook = 0.90;
	Written.bInvertY = true;
	Written.HeadMotion = 0.40;
	Written.WordSize = 2;

	const std::string Ini = std::string("[/Script/TheDrop.TDSettings]\n; player choices\n") + Serialize(Written);
	Values ReadBack;
	const int Count = Deserialize(Ini, ReadBack);
	const bool bSame = Count == NumFields && ReadBack.Quality == Written.Quality && ReadBack.WindowMode == Written.WindowMode
		&& Near(ReadBack.Brightness, Written.Brightness) && Near(ReadBack.MasterVolume, Written.MasterVolume)
		&& Near(ReadBack.VoiceVolume, Written.VoiceVolume) && Near(ReadBack.EffectsVolume, Written.EffectsVolume)
		&& Near(ReadBack.MouseLook, Written.MouseLook) && Near(ReadBack.PadLook, Written.PadLook)
		&& ReadBack.bInvertY == Written.bInvertY && Near(ReadBack.HeadMotion, Written.HeadMotion)
		&& ReadBack.WordSize == Written.WordSize;
	Report("s5 INI round-trip preserves all 11 settings", bSame, "11/11 keys restored");
}
} // namespace

int main()
{
	TestDefaultsAndClamp();
	TestStepsAndSliders();
	TestParsingAndAliases();
	TestReadAndWrite();
	std::printf("settings: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
