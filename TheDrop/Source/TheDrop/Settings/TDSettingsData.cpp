// THE DROP - engine-free player settings. See TDSettingsData.h.
#include "TDSettingsData.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace TD::Settings
{
namespace
{
	constexpr double GammaMin = 1.80;
	constexpr double GammaMax = 2.60;
	constexpr double GammaStep = 0.05;

	constexpr double LookMin = 0.20;
	constexpr double LookMax = 2.50;
	constexpr double LookStep = 0.10;

	constexpr double VolStep = 0.05;
	constexpr double HeadStep = 0.10;

	double SafeSnap(double Value, double Fallback, double Lo, double Hi, double Quantum)
	{
		if (!std::isfinite(Value))
		{
			Value = Fallback;
		}
		const double C = (std::max)(Lo, (std::min)(Hi, Value));
		const double Snapped = Lo + std::round((C - Lo) / Quantum) * Quantum;
		return (std::max)(Lo, (std::min)(Hi, Snapped));
	}

	std::string TrimLower(const char* S)
	{
		if (S == nullptr)
		{
			return {};
		}
		const char* Begin = S;
		while (*Begin != '\0' && std::isspace(static_cast<unsigned char>(*Begin)))
		{
			++Begin;
		}
		const char* End = Begin + std::strlen(Begin);
		while (End > Begin && std::isspace(static_cast<unsigned char>(*(End - 1))))
		{
			--End;
		}
		std::string Out;
		Out.reserve(static_cast<std::size_t>(End - Begin));
		for (const char* P = Begin; P < End; ++P)
		{
			const unsigned char Ch = static_cast<unsigned char>(*P);
			if (Ch != '_' && Ch != '-')
			{
				Out.push_back(static_cast<char>(std::tolower(Ch)));
			}
		}
		return Out;
	}

	bool ParseNumber(const char* Raw, double& Out, bool& bOutPercent)
	{
		bOutPercent = false;
		if (Raw == nullptr)
		{
			return false;
		}
		while (*Raw != '\0' && std::isspace(static_cast<unsigned char>(*Raw)))
		{
			++Raw;
		}
		if (*Raw == '\0')
		{
			return false;
		}
		char* EndPtr = nullptr;
		const double Val = std::strtod(Raw, &EndPtr);
		if (EndPtr == Raw || !std::isfinite(Val))
		{
			return false;
		}
		while (*EndPtr != '\0' && std::isspace(static_cast<unsigned char>(*EndPtr)))
		{
			++EndPtr;
		}
		if (*EndPtr == '%')
		{
			bOutPercent = true;
			++EndPtr;
			while (*EndPtr != '\0' && std::isspace(static_cast<unsigned char>(*EndPtr)))
			{
				++EndPtr;
			}
		}
		if (*EndPtr != '\0')
		{
			return false;
		}
		Out = Val;
		return true;
	}
} // namespace

void Clamp(Values& V)
{
	V.Quality = (std::max)(0, (std::min)(3, V.Quality));
	V.WindowMode = (std::max)(0, (std::min)(2, V.WindowMode));
	V.Brightness = SafeSnap(V.Brightness, 2.20, GammaMin, GammaMax, GammaStep);
	V.MasterVolume = SafeSnap(V.MasterVolume, 1.0, 0.0, 1.0, VolStep);
	V.VoiceVolume = SafeSnap(V.VoiceVolume, 1.0, 0.0, 1.0, VolStep);
	V.EffectsVolume = SafeSnap(V.EffectsVolume, 1.0, 0.0, 1.0, VolStep);
	V.MouseLook = SafeSnap(V.MouseLook, 1.0, LookMin, LookMax, LookStep);
	V.PadLook = SafeSnap(V.PadLook, 1.0, LookMin, LookMax, LookStep);
	V.HeadMotion = SafeSnap(V.HeadMotion, 1.0, 0.0, 1.0, HeadStep);
	V.WordSize = (std::max)(0, (std::min)(2, V.WordSize));
}

Values Clamped(const Values& V)
{
	Values Copy = V;
	Clamp(Copy);
	return Copy;
}

void Step(Values& V, Field Which, int Dir)
{
	if (Dir == 0)
	{
		return;
	}
	const int Sign = Dir > 0 ? 1 : -1;
	Clamp(V);
	switch (Which)
	{
	case Field::Quality:
		V.Quality = (V.Quality + Sign + 4) % 4;
		break;
	case Field::WindowMode:
		V.WindowMode = (V.WindowMode + Sign + 3) % 3;
		break;
	case Field::Brightness:
		V.Brightness += Sign * GammaStep;
		break;
	case Field::MasterVolume:
		V.MasterVolume += Sign * VolStep;
		break;
	case Field::VoiceVolume:
		V.VoiceVolume += Sign * VolStep;
		break;
	case Field::EffectsVolume:
		V.EffectsVolume += Sign * VolStep;
		break;
	case Field::MouseLook:
		V.MouseLook += Sign * LookStep;
		break;
	case Field::PadLook:
		V.PadLook += Sign * LookStep;
		break;
	case Field::InvertY:
		V.bInvertY = !V.bInvertY;
		break;
	case Field::HeadMotion:
		V.HeadMotion += Sign * HeadStep;
		break;
	case Field::WordSize:
		V.WordSize = (V.WordSize + Sign + 3) % 3;
		break;
	default:
		break;
	}
	Clamp(V);
}

bool IsSlider(Field Which)
{
	switch (Which)
	{
	case Field::Brightness:
	case Field::MasterVolume:
	case Field::VoiceVolume:
	case Field::EffectsVolume:
	case Field::MouseLook:
	case Field::PadLook:
	case Field::HeadMotion:
		return true;
	default:
		return false;
	}
}

double Normalized01(const Values& Raw, Field Which)
{
	const Values V = Clamped(Raw);
	switch (Which)
	{
	case Field::Quality: return V.Quality / 3.0;
	case Field::WindowMode: return V.WindowMode / 2.0;
	case Field::Brightness: return (V.Brightness - GammaMin) / (GammaMax - GammaMin);
	case Field::MasterVolume: return V.MasterVolume;
	case Field::VoiceVolume: return V.VoiceVolume;
	case Field::EffectsVolume: return V.EffectsVolume;
	case Field::MouseLook: return (V.MouseLook - LookMin) / (LookMax - LookMin);
	case Field::PadLook: return (V.PadLook - LookMin) / (LookMax - LookMin);
	case Field::InvertY: return V.bInvertY ? 1.0 : 0.0;
	case Field::HeadMotion: return V.HeadMotion;
	case Field::WordSize: return V.WordSize / 2.0;
	default: return 0.0;
	}
}

void SetNormalized01(Values& V, Field Which, double T01)
{
	const double T = std::isfinite(T01) ? (std::max)(0.0, (std::min)(1.0, T01)) : 0.0;
	switch (Which)
	{
	case Field::Quality: V.Quality = static_cast<int>(std::round(T * 3.0)); break;
	case Field::WindowMode: V.WindowMode = static_cast<int>(std::round(T * 2.0)); break;
	case Field::Brightness: V.Brightness = GammaMin + T * (GammaMax - GammaMin); break;
	case Field::MasterVolume: V.MasterVolume = T; break;
	case Field::VoiceVolume: V.VoiceVolume = T; break;
	case Field::EffectsVolume: V.EffectsVolume = T; break;
	case Field::MouseLook: V.MouseLook = LookMin + T * (LookMax - LookMin); break;
	case Field::PadLook: V.PadLook = LookMin + T * (LookMax - LookMin); break;
	case Field::InvertY: V.bInvertY = T >= 0.5; break;
	case Field::HeadMotion: V.HeadMotion = T; break;
	case Field::WordSize: V.WordSize = static_cast<int>(std::round(T * 2.0)); break;
	default: break;
	}
	Clamp(V);
}

const char* FieldKey(Field Which)
{
	switch (Which)
	{
	case Field::Quality: return "Quality";
	case Field::WindowMode: return "WindowMode";
	case Field::Brightness: return "Brightness";
	case Field::MasterVolume: return "MasterVolume";
	case Field::VoiceVolume: return "VoiceVolume";
	case Field::EffectsVolume: return "EffectsVolume";
	case Field::MouseLook: return "MouseLook";
	case Field::PadLook: return "PadLook";
	case Field::InvertY: return "InvertY";
	case Field::HeadMotion: return "HeadMotion";
	case Field::WordSize: return "WordSize";
	default: return "";
	}
}

const char* FieldLabel(Field Which)
{
	switch (Which)
	{
	case Field::Quality: return "PICTURE QUALITY";
	case Field::WindowMode: return "WINDOW";
	case Field::Brightness: return "BRIGHTNESS";
	case Field::MasterVolume: return "VOLUME: EVERYTHING";
	case Field::VoiceVolume: return "VOLUME: VOICES";
	case Field::EffectsVolume: return "VOLUME: EFFECTS";
	case Field::MouseLook: return "MOUSE SENSITIVITY";
	case Field::PadLook: return "PAD SENSITIVITY";
	case Field::InvertY: return "INVERT UP AND DOWN";
	case Field::HeadMotion: return "HEAD MOVEMENT";
	case Field::WordSize: return "WORDS AT FOOT";
	default: return "";
	}
}

bool ParseField(const char* Name, Field& Out)
{
	const std::string K = TrimLower(Name);
	if (K.empty())
	{
		return false;
	}
	if (K == "quality" || K == "picturequality" || K == "preset") { Out = Field::Quality; return true; }
	if (K == "windowmode" || K == "window" || K == "fullscreen") { Out = Field::WindowMode; return true; }
	if (K == "brightness" || K == "gamma") { Out = Field::Brightness; return true; }
	if (K == "mastervolume" || K == "volume" || K == "master" || K == "everything") { Out = Field::MasterVolume; return true; }
	if (K == "voicevolume" || K == "voices" || K == "voice" || K == "speech") { Out = Field::VoiceVolume; return true; }
	if (K == "effectsvolume" || K == "effects" || K == "sfx") { Out = Field::EffectsVolume; return true; }
	if (K == "mouselook" || K == "mouse" || K == "mousesensitivity") { Out = Field::MouseLook; return true; }
	if (K == "padlook" || K == "pad" || K == "padsensitivity" || K == "gamepad") { Out = Field::PadLook; return true; }
	if (K == "inverty" || K == "invert" || K == "invertupanddown") { Out = Field::InvertY; return true; }
	if (K == "headmotion" || K == "head" || K == "headmovement" || K == "bob") { Out = Field::HeadMotion; return true; }
	if (K == "wordsize" || K == "words" || K == "subtitles" || K == "subtitlesize") { Out = Field::WordSize; return true; }
	return false;
}

bool SetFromText(Values& V, Field Which, const char* Text)
{
	const std::string T = TrimLower(Text);
	if (T.empty())
	{
		return false;
	}

	double Num = 0.0;
	bool bPct = false;
	const bool bHasNum = ParseNumber(Text, Num, bPct);

	switch (Which)
	{
	case Field::Quality:
		if (T == "low" || T == "0") { V.Quality = 0; return true; }
		if (T == "medium" || T == "mid" || T == "1") { V.Quality = 1; return true; }
		if (T == "high" || T == "2") { V.Quality = 2; return true; }
		if (T == "epic" || T == "3") { V.Quality = 3; return true; }
		return false;

	case Field::WindowMode:
		if (T == "fullscreen" || T == "full" || T == "0") { V.WindowMode = 0; return true; }
		if (T == "borderless" || T == "windowedfullscreen" || T == "1") { V.WindowMode = 1; return true; }
		if (T == "windowed" || T == "window" || T == "2") { V.WindowMode = 2; return true; }
		return false;

	case Field::InvertY:
		if (T == "on" || T == "true" || T == "yes" || T == "1") { V.bInvertY = true; return true; }
		if (T == "off" || T == "false" || T == "no" || T == "0") { V.bInvertY = false; return true; }
		return false;

	case Field::WordSize:
		if (T == "small" || T == "0") { V.WordSize = 0; return true; }
		if (T == "normal" || T == "medium" || T == "1") { V.WordSize = 1; return true; }
		if (T == "large" || T == "big" || T == "2") { V.WordSize = 2; return true; }
		return false;

	case Field::Brightness:
		if (!bHasNum) { return false; }
		V.Brightness = Num;
		Clamp(V);
		return true;

	case Field::MasterVolume:
	case Field::VoiceVolume:
	case Field::EffectsVolume:
	case Field::HeadMotion:
	{
		if (Which == Field::HeadMotion && (T == "off" || T == "false" || T == "none"))
		{
			V.HeadMotion = 0.0;
			return true;
		}
		if (Which == Field::HeadMotion && (T == "on" || T == "true" || T == "full"))
		{
			V.HeadMotion = 1.0;
			return true;
		}
		if (!bHasNum) { return false; }
		const double Scaled = (bPct || Num > 1.0) ? (Num / 100.0) : Num;
		if (Which == Field::MasterVolume) { V.MasterVolume = Scaled; }
		else if (Which == Field::VoiceVolume) { V.VoiceVolume = Scaled; }
		else if (Which == Field::EffectsVolume) { V.EffectsVolume = Scaled; }
		else { V.HeadMotion = Scaled; }
		Clamp(V);
		return true;
	}

	case Field::MouseLook:
	case Field::PadLook:
	{
		if (!bHasNum) { return false; }
		const double Scaled = (bPct || Num > 10.0) ? (Num / 100.0) : Num;
		if (Which == Field::MouseLook) { V.MouseLook = Scaled; }
		else { V.PadLook = Scaled; }
		Clamp(V);
		return true;
	}

	default:
		return false;
	}
}

std::string FormatValue(const Values& Raw, Field Which)
{
	const Values V = Clamped(Raw);
	char Buf[64];
	switch (Which)
	{
	case Field::Quality:
	{
		static const char* Names[4] = {"LOW", "MEDIUM", "HIGH", "EPIC"};
		return Names[V.Quality];
	}
	case Field::WindowMode:
	{
		static const char* Names[3] = {"FULLSCREEN", "BORDERLESS", "WINDOWED"};
		return Names[V.WindowMode];
	}
	case Field::Brightness:
		std::snprintf(Buf, sizeof(Buf), "%.2f", V.Brightness);
		return Buf;
	case Field::MasterVolume:
		std::snprintf(Buf, sizeof(Buf), "%d %%", static_cast<int>(std::lround(V.MasterVolume * 100.0)));
		return Buf;
	case Field::VoiceVolume:
		std::snprintf(Buf, sizeof(Buf), "%d %%", static_cast<int>(std::lround(V.VoiceVolume * 100.0)));
		return Buf;
	case Field::EffectsVolume:
		std::snprintf(Buf, sizeof(Buf), "%d %%", static_cast<int>(std::lround(V.EffectsVolume * 100.0)));
		return Buf;
	case Field::MouseLook:
		std::snprintf(Buf, sizeof(Buf), "%d %%", static_cast<int>(std::lround(V.MouseLook * 100.0)));
		return Buf;
	case Field::PadLook:
		std::snprintf(Buf, sizeof(Buf), "%d %%", static_cast<int>(std::lround(V.PadLook * 100.0)));
		return Buf;
	case Field::InvertY:
		return V.bInvertY ? "ON" : "OFF";
	case Field::HeadMotion:
		if (V.HeadMotion <= 0.001)
		{
			return "OFF";
		}
		std::snprintf(Buf, sizeof(Buf), "%d %%", static_cast<int>(std::lround(V.HeadMotion * 100.0)));
		return Buf;
	case Field::WordSize:
	{
		static const char* Names[3] = {"SMALL", "NORMAL", "LARGE"};
		return Names[V.WordSize];
	}
	default:
		return "";
	}
}

double WordSizeScale(int StepIndex)
{
	const int ClampedStep = (std::max)(0, (std::min)(2, StepIndex));
	static const double Scales[3] = {0.86, 1.00, 1.22};
	return Scales[ClampedStep];
}

std::string Serialize(const Values& Raw)
{
	const Values V = Clamped(Raw);
	char Buf[512];
	std::snprintf(Buf, sizeof(Buf),
		"Quality=%s\n"
		"WindowMode=%s\n"
		"Brightness=%.2f\n"
		"MasterVolume=%.2f\n"
		"VoiceVolume=%.2f\n"
		"EffectsVolume=%.2f\n"
		"MouseLook=%.2f\n"
		"PadLook=%.2f\n"
		"InvertY=%s\n"
		"HeadMotion=%.2f\n"
		"WordSize=%s\n",
		FormatValue(V, Field::Quality).c_str(),
		FormatValue(V, Field::WindowMode).c_str(),
		V.Brightness,
		V.MasterVolume,
		V.VoiceVolume,
		V.EffectsVolume,
		V.MouseLook,
		V.PadLook,
		V.bInvertY ? "True" : "False",
		V.HeadMotion,
		FormatValue(V, Field::WordSize).c_str());
	return Buf;
}

int Deserialize(const std::string& Text, Values& InOut)
{
	int Applied = 0;
	std::size_t Pos = 0;
	while (Pos < Text.size())
	{
		std::size_t End = Text.find('\n', Pos);
		if (End == std::string::npos)
		{
			End = Text.size();
		}
		std::string Line = Text.substr(Pos, End - Pos);
		if (!Line.empty() && Line.back() == '\r')
		{
			Line.pop_back();
		}
		Pos = End + 1;

		std::size_t First = 0;
		while (First < Line.size() && std::isspace(static_cast<unsigned char>(Line[First])))
		{
			++First;
		}
		if (First >= Line.size() || Line[First] == ';' || Line[First] == '#' || Line[First] == '[')
		{
			continue;
		}
		const std::size_t Eq = Line.find('=', First);
		if (Eq == std::string::npos)
		{
			continue;
		}
		const std::string Key = Line.substr(First, Eq - First);
		const std::string Val = Line.substr(Eq + 1);
		Field Which = Field::Quality;
		if (ParseField(Key.c_str(), Which) && SetFromText(InOut, Which, Val.c_str()))
		{
			++Applied;
		}
	}
	Clamp(InOut);
	return Applied;
}
} // namespace TD::Settings
