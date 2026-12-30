// THE DROP - engine-free player settings: clamping, stepping, parsing, formatting and INI key-value persistence.
// Plain C++17, no Unreal headers, tested offline in unreal/RopeTests/test_settings.cpp and TheDrop.Settings.*.
#pragma once

#include <cstdint>
#include <string>

namespace TD::Settings
{
enum class Field : std::uint8_t
{
	Quality,        // 0 Low, 1 Medium, 2 High, 3 Epic
	WindowMode,     // 0 Fullscreen, 1 Borderless, 2 Windowed
	Brightness,     // display gamma, 1.80 .. 2.60 (default 2.20)
	MasterVolume,   // everything, 0.00 .. 1.00
	VoiceVolume,    // voices, 0.00 .. 1.00
	EffectsVolume,  // effects, 0.00 .. 1.00
	MouseLook,      // mouse sensitivity scale, 0.20 .. 2.50 (default 1.00)
	PadLook,        // pad sensitivity scale, 0.20 .. 2.50 (default 1.00)
	InvertY,        // invert up and down
	HeadMotion,     // head movement scale, 0.00 .. 1.00 (0 = off)
	WordSize,       // words at the foot of the screen: 0 Small, 1 Normal, 2 Large
	Num
};

constexpr int NumFields = static_cast<int>(Field::Num);

struct Values
{
	int Quality = 2;
	int WindowMode = 1;
	double Brightness = 2.20;
	double MasterVolume = 1.0;
	double VoiceVolume = 1.0;
	double EffectsVolume = 1.0;
	double MouseLook = 1.0;
	double PadLook = 1.0;
	bool bInvertY = false;
	double HeadMotion = 1.0;
	int WordSize = 1;
};

// Clamps every field into its valid range and snaps stepped floats cleanly.
void Clamp(Values& V);
Values Clamped(const Values& V);

// Steps a field left (-1) or right (+1). Choice lists wrap; numeric sliders clamp at their ends.
void Step(Values& V, Field Which, int Dir);

// True when the field is a continuous numeric bar rather than discrete named choices.
bool IsSlider(Field Which);

// 0..1 position along a slider (or choice index share).
double Normalized01(const Values& V, Field Which);

// Sets a slider from a 0..1 mouse click/drag position, snapped to the field's step.
void SetNormalized01(Values& V, Field Which, double T01);

// Canonical INI key ("Brightness", "VoiceVolume", ...) and upper-case menu label.
const char* FieldKey(Field Which);
const char* FieldLabel(Field Which);

// Finds a field by INI key or short console alias ("gamma", "voices", "words", "mouse", "pad", "invert", "head", ...).
bool ParseField(const char* Name, Field& Out);

// Parses a value from text (numbers, "75%", "on"/"off", "small"/"normal"/"large", "borderless", "high", ...).
bool SetFromText(Values& V, Field Which, const char* Text);

// Formatted upper-case text for the menu and logs ("HIGH", "2.20", "85 %", "OFF", "LARGE", "BORDERLESS").
std::string FormatValue(const Values& V, Field Which);

// Font scale multiplier for the three steps of words at the foot of the screen (0 Small, 1 Normal, 2 Large).
double WordSizeScale(int StepIndex);

// Key=Value persistence used both offline and for reading/writing GameUserSettings.ini blocks.
std::string Serialize(const Values& V);
int Deserialize(const std::string& Text, Values& InOut);
} // namespace TD::Settings
