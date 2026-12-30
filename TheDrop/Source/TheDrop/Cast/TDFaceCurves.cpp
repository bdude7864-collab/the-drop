// THE DROP - puts together what a MetaHuman's face does. See TDFaceCurves.h.
#include "TDFaceCurves.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace TD::Cast
{
namespace
{
// The eye controls run from 0 to 1; at 1 the eye has turned this far (degrees).
constexpr double EyeFullSide = 40.0;
constexpr double EyeFullUp = 30.0;
constexpr double EyeFullDown = 35.0;

enum class CurveKind { Both, Quarters };       // a left and a right one, or upper left, upper right, lower left, lower right

struct CurveRow
{
	const char* Name;
	CurveKind Kind;
	double Open, Round, Wide, Shut, Bite;      // what the words do with it. People hardly open their mouths when they talk.
	int First;                                 // the parts of the feeling that move it, and how far; -1: none
	double FirstShare;
	int Second;
	double SecondShare;
};

constexpr CurveRow CurveRows[] = {
	{"browRaiseIn", CurveKind::Both, 0, 0, 0, 0, 0, Part::BrowIn, 1.0, -1, 0},
	{"browRaiseOuter", CurveKind::Both, 0, 0, 0, 0, 0, Part::BrowOut, 1.0, -1, 0},
	{"browDown", CurveKind::Both, 0, 0, 0, 0, 0, Part::BrowDown, 1.0, -1, 0},
	{"browLateral", CurveKind::Both, 0, 0, 0, 0, 0, Part::BrowKnit, 1.0, -1, 0},
	{"eyeCheekRaise", CurveKind::Both, 0, 0, 0, 0, 0, Part::Cheek, 1.0, -1, 0},
	{"noseWrinkle", CurveKind::Both, 0, 0, 0, 0, 0, Part::Nose, 1.0, -1, 0},
	{"mouthStretch", CurveKind::Both, 0, 0, 0.34, 0, 0, Part::Stretch, 1.0, -1, 0},
	{"mouthCornerPull", CurveKind::Both, 0, 0, 0.10, 0, 0, Part::CornerUp, 1.0, -1, 0},
	{"mouthCornerDepress", CurveKind::Both, 0, 0, 0, 0, 0, Part::CornerDown, 1.0, -1, 0},
	{"mouthUpperLipRaise", CurveKind::Both, 0.10, 0, 0.16, 0, 0.14, Part::LipRaise, 1.0, -1, 0},
	{"mouthLowerLipDepress", CurveKind::Both, 0.30, 0, 0.16, 0, 0, Part::Stretch, 0.30, Part::Jaw, 0.60},
	{"mouthLowerLipBite", CurveKind::Both, 0, 0, 0, 0, 0.62, -1, 0, -1, 0},
	{"mouthFunnel", CurveKind::Quarters, 0, 0.52, 0, 0, 0, -1, 0, -1, 0},
	{"mouthLipsPurse", CurveKind::Quarters, 0, 0.44, 0, 0, 0, -1, 0, -1, 0},
	{"mouthLipsTogether", CurveKind::Quarters, 0, 0, 0, 1.0, 0, -1, 0, -1, 0},
	{"mouthPress", CurveKind::Quarters, 0, 0, 0, 0.30, 0, Part::Press, 1.0, -1, 0},
	{"jawClench", CurveKind::Both, 0, 0, 0, 0, 0, Part::Clench, 1.0, -1, 0},
	{"jawChinRaiseD", CurveKind::Both, 0, 0, 0, 0, 0, Part::Chin, 1.0, -1, 0},
	{"jawChinRaiseU", CurveKind::Both, 0, 0, 0, 0, 0, Part::Chin, 0.5, -1, 0}};

// What stands alone or needs more than adding up. The order is that of MixFace.
constexpr const char* CurveSingles[] = {"jawOpen", "eyeBlinkL", "eyeBlinkR", "eyeSquintInnerL", "eyeSquintInnerR", "eyeUpperLidUpL", "eyeUpperLidUpR",
	"eyeLookLeftL", "eyeLookLeftR", "eyeLookRightL", "eyeLookRightR", "eyeLookUpL", "eyeLookUpR", "eyeLookDownL", "eyeLookDownR",
	"noseNostrilDilateL", "noseNostrilDilateR", "neckSwallowPh1", "neckSwallowPh2", "neckSwallowPh3", "neckSwallowPh4"};

struct CurveNames
{
	char Text[MaxFaceCurves][40];
	int Count = 0;

	CurveNames()
	{
		for (const char* Name : CurveSingles)
		{
			std::snprintf(Text[Count++], sizeof Text[0], "%s", Name);
		}
		for (const CurveRow& Row : CurveRows)
		{
			if (Row.Kind == CurveKind::Quarters)
			{
				std::snprintf(Text[Count++], sizeof Text[0], "%sUL", Row.Name);
				std::snprintf(Text[Count++], sizeof Text[0], "%sUR", Row.Name);
				std::snprintf(Text[Count++], sizeof Text[0], "%sDL", Row.Name);
				std::snprintf(Text[Count++], sizeof Text[0], "%sDR", Row.Name);
			}
			else
			{
				std::snprintf(Text[Count++], sizeof Text[0], "%sL", Row.Name);
				std::snprintf(Text[Count++], sizeof Text[0], "%sR", Row.Name);
			}
		}
	}
};

const CurveNames& AllCurveNames()
{
	static const CurveNames Names;
	return Names;
}

float CurveValue(double V)
{
	return std::isfinite(V) ? static_cast<float>((std::min)((std::max)(V, 0.0), 1.0)) : 0.f;
}
} // namespace

int NumFaceCurves() { return AllCurveNames().Count; }

const char* FaceCurveName(int Index) { return Index >= 0 && Index < NumFaceCurves() ? AllCurveNames().Text[Index] : ""; }

void MixFace(const GazePose& Look, const MouthPose& Said, const FacePose& Feels, float (&Out)[MaxFaceCurves])
{
	// lips that have to meet do meet, whatever the mood
	const double Far = std::isfinite(Feels.Speaks) ? (std::min)((std::max)(Feels.Speaks, 0.0), 1.5) : 1.0;
	const MouthPose Mouth{Said.Open * Far, Said.Round * (0.5 + 0.5 * Far), Said.Wide * Far, Said.Shut, Said.Bite};
	const double Skew = std::isfinite(Feels.Crooked) ? 0.09 * (std::min)((std::max)(Feels.Crooked, -1.0), 1.0) : 0.0;
	int Next = 0;
	const auto Put = [&Out, &Next](double V) { Out[Next++] = CurveValue(V); };

	Put(0.46 * Mouth.Open + 0.05 * Mouth.Shut + 0.5 * (Feels.Left[Part::Jaw] + Feels.Right[Part::Jaw]));

	// Shut is shut: while a blink runs nothing holds the lids open or pulls at them.
	const double Blink = static_cast<double>(CurveValue(Look.Lid)), Free = 1.0 - Blink;
	Put(Blink + Free * Feels.Left[Part::Lids]);
	Put(Blink + Free * Feels.Right[Part::Lids]);
	Put(Free * Feels.Left[Part::Squint]);
	Put(Free * Feels.Right[Part::Squint]);
	Put(Free * Feels.Left[Part::UpperLid]);
	Put(Free * Feels.Right[Part::UpperLid]);

	const double Right = Look.EyeYaw / EyeFullSide, Up = Look.EyePitch / EyeFullUp, Down = -Look.EyePitch / EyeFullDown;
	Put(-Right);
	Put(-Right);
	Put(Right);
	Put(Right);
	Put(Up);
	Put(Up);
	Put(Down);
	Put(Down);

	// air goes in through the nose, harder when it hurts
	const double Nostrils = 0.30 * Feels.Breath;
	Put(Nostrils + 0.5 * Feels.Left[Part::Nose]);
	Put(Nostrils + 0.5 * Feels.Right[Part::Nose]);
	// a swallow runs down the throat in four steps
	for (int Phase = 0; Phase < 4; ++Phase)
	{
		Put(Feels.Swallow > 0.0 ? 0.75 * (std::max)(0.0, 1.0 - std::fabs(Feels.Swallow - (0.22 + 0.19 * Phase)) / 0.20) : 0.0);
	}

	for (const CurveRow& Row : CurveRows)
	{
		const double Words = Row.Open * Mouth.Open + Row.Round * Mouth.Round + Row.Wide * Mouth.Wide + Row.Shut * Mouth.Shut + Row.Bite * Mouth.Bite;
		const auto Side = [&Row, Words](const double (&Feel)[Part::Num], double Share)
		{
			return Share * Words + (Row.First >= 0 ? Row.FirstShare * Feel[Row.First] : 0.0) + (Row.Second >= 0 ? Row.SecondShare * Feel[Row.Second] : 0.0);
		};
		const double Bent = Row.Kind == CurveKind::Both ? Skew : 0.0;                 // the corners, not the rim of the lips
		const double L = Side(Feels.Left, 1.0 - Bent), R = Side(Feels.Right, 1.0 + Bent);
		for (int Half = 0; Half < (Row.Kind == CurveKind::Quarters ? 2 : 1); ++Half)
		{
			Put(L);
			Put(R);
		}
	}
}
} // namespace TD::Cast
