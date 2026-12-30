// THE DROP - what a face shows of a feeling, over time. Plain C++17, no Unreal headers (tested offline:
// unreal/RopeTests/test_mood.cpp).
//
// A feeling comes quickly and leaves slowly, the brows before the mouth, and never the same on both sides. People with a job to
// do hold their faces still, so nothing here goes further than about 60 % of what a face can do. What makes it look alive is
// small: a slow drift while it holds, brows that go up with a word that matters, lips pressed together or a swallow between two
// lines, eyes that leave you for a moment, and pain that comes in waves with the breath.
#pragma once

#include <cstdint>

namespace TD::Cast
{
enum class Mood : std::uint8_t
{
	Calm,
	Stern,
	Worried,
	Pain,
	Afraid,
	Tired,
	Relieved
};
constexpr int NumMoods = 7;

// What moves in a face, as places in FacePose's lists.
namespace Part
{
enum Id
{
	BrowIn,       // the inner end of the brow goes up
	BrowOut,      // the outer end goes up
	BrowDown,     // the whole brow comes down
	BrowKnit,     // the brows draw together
	Squint,       // the lower lid tightens
	UpperLid,     // the upper lid goes up and shows more of the eye
	Lids,         // the lids hang, or are squeezed shut
	Cheek,        // the cheek rises
	Nose,         // the skin over the nose wrinkles
	LipRaise,     // the upper lip comes off the teeth
	CornerUp,     // the corner of the mouth goes up
	CornerDown,   // and down
	Stretch,      // and is drawn out and back
	Press,        // the lips are pressed together
	Clench,       // the jaw muscles tighten
	Chin,         // the chin pushes the lower lip up
	Jaw,          // the mouth stands open a little, to breathe through
	Num
};
}

// All parts run from 0 to 1, where 1 is everything a face can do. Left is the person's own left.
struct FacePose
{
	double Left[Part::Num] = {};
	double Right[Part::Num] = {};
	double Swallow = 0.0;       // how far into a swallow, 0 to 1
	double Breath = 0.0;        // how full the chest is, 0 to 1
	double Shoulders = 0.0;     // how far they are pulled up, 0 to 1
	double HeadYaw = 0.0;       // how the head is held on top of where the gaze turns it, degrees: positive to the right,
	double HeadPitch = 0.0;     // up,
	double HeadRoll = 0.0;      // and leaning to the right shoulder
	double Lean = 0.0;          // the chest comes forward with a word that matters, degrees
	double Tremble = 0.0;       // how much hands and head shake with fear, 0 to 1
	double Speaks = 1.0;        // how far the mouth goes for its words: tired people mumble, stern ones hardly part their lips
	double Crooked = 0.0;       // and which corner of it does more, -1 the left to 1 the right
	double GlanceYaw = 0.0;     // how far the eyes are off the one they look at, degrees
	double GlancePitch = 0.0;
};

struct MoodSpec
{
	double Most = 0.60;               // no part goes further than this ...
	double MostLids = 0.90;           // ... but the lids, which close in pain ...
	double MostInDread = 0.22;        // ... and nobody holds back who is in terror (TDFear)
	double ComesSeconds = 0.32;       // nine tenths of a feeling are there after this long (the mouth takes a little longer)
	double GoesSeconds = 1.40;        // and have gone after this long
	double StaysSeconds = 0.8;        // what a line brought stays this long after its last word
	double UnderLine = 0.55;          // how much of what they feel anyway is left under a line that brings a feeling at full strength
	double Fades = 0.26;              // a feeling is strongest as a phrase begins, and lets go by this much while it runs
	double Drift = 0.12;              // how much the parts wander while a feeling holds, as a share of what is shown
	double SideMin = 0.05;            // how much less the weaker side does
	double SideMax = 0.15;
	double LagMin = 0.02;             // how long the slower side is behind, seconds
	double LagMax = 0.05;
	double Stress = 0.46;             // the jaw has to drop this far for a word to count as stressed
	double FlickGapSeconds = 1.1;     // at least this long from one raised brow to the next
	double ListensSeconds = 9.0;      // after their last word people wait for yours: they look at you, and nod now and then
	double FidgetMinSeconds = 5.0;    // from one swallow or press of the lips to the next, while nobody talks
	double FidgetMaxSeconds = 13.0;
	double WinceMinSeconds = 3.5;     // from one wince to the next, in pain
	double WinceMaxSeconds = 8.5;
};

struct MoodInput
{
	double Open = 0.0;                // how far the jaw has dropped (TDSpeech)
	bool bTalking = false;
};

class Feeling
{
public:
	MoodSpec Spec;

	explicit Feeling(std::uint32_t Seed = 1);

	// What they feel anyway. Two at once if need be: stern, and tired under it.
	void Rest(Mood Main, double Strength, Mood Under = Mood::Calm, double UnderStrength = 0.0);
	// What a line brings with it, on top of that. It stays until Settle, and a moment longer.
	void Feel(Mood What, double Strength);
	void Settle();
	// How frightened they are (TDFear), 0 to 1. Fear pushes everything else aside.
	void Frighten(double Level);
	// Something came out of nothing: eyes wide, shoulders up, head back, for a moment.
	void Start(double Strength);

	void Tick(double Dt, const MoodInput& In);
	const FacePose& Get() const { return Shown; }
	// How much of a mood is there now, 0 to 1.
	double GetShare(Mood What) const { return Share[static_cast<int>(What)]; }
	bool IsWincing() const { return Wince.Clock >= 0.0; }

private:
	static constexpr int MostLag = 8;             // steps the slower side can be behind

	struct Dice
	{
		std::uint32_t State = 1;
		double Roll();                            // 0 up to 1
		double Between(double From, double To) { return From + (To - From) * Roll(); }
	};

	struct Spring
	{
		double At = 0.0;
		double Speed = 0.0;
		void Step(double Goal, double Seconds);   // nine tenths of the way take this long
	};

	// Something that comes and goes by itself: in over Rise, stays, out over Fall.
	struct Beat
	{
		double Clock = -1.0;                      // seconds since it began, below 0 when there is none
		double Rise = 0.1;
		double Stay = 0.0;
		double Fall = 0.3;
		double Size = 0.0;
		void Start(double InRise, double InStay, double InFall, double InSize);
		void Step();
		double Get() const;
		double Far() const { return Clock < 0.0 ? 0.0 : Clock / (Rise + Stay + Fall); }   // 0 to 1 of its time
	};

	void Step(double Open, bool bTalking);
	void StepMoods(bool bTalking);
	void StepBreath(double Open, bool bTalking);
	void StepWords(double Open, bool bTalking);
	void StepFidgets(bool bTalking);
	void StepGlance(bool bTalking);
	double Wander(int Channel, double Seconds) const;

	FacePose Shown;
	FacePose Before;                  // Shown lies between these two steps
	FacePose After;
	double Owed = 0.0;                // seconds not stepped yet
	double Time = 0.0;
	double LastOpen = 0.0;

	double Resting[NumMoods] = {};
	double Want[NumMoods] = {};       // what is felt now, all at once
	double Share[NumMoods] = {};      // the same, following slowly
	Mood LineMood = Mood::Calm;
	double LineStrength = 0.0;
	double Dread = 0.0;
	double LineLeft = -1.0;           // seconds a line's feeling still stays, below 0 while the line runs

	Spring Parts[Part::Num];
	double Past[Part::Num][MostLag] = {};
	int Newest = 0;
	double Weaker[Part::Num] = {};    // how much the weaker side does of what the stronger does
	bool bLeftStrong[2] = {};         // above and below the cheekbones
	int Lag[2] = {};                  // in steps
	double Crooked = 0.0;
	std::uint32_t Own = 0;            // what makes this person's drift their own

	double Lungs = 0.4;
	double Empty = 0.0;               // seconds since the last breath was out
	double Quiet = 0.0;               // seconds the mouth has been shut in the middle of a line
	double Wave = 0.6;                // how much this breath hurts
	bool bIn = true;
	bool bWasTalking = false;
	double Talk = 0.0;                // 0 to 1, follows bTalking
	double Effort = 0.0;              // follows the stressed words
	double Fresh = 1.0;               // 1 where a phrase begins, then less and less

	Beat Flick;                       // the brows go up with a word
	Beat Nod;
	Beat Shrug;
	Beat Wince;
	Beat Press;                       // between two lines: lips together, a swallow, teeth together
	Beat Swallow;
	Beat Teeth;
	Beat Jolt;
	double FlickIn = 0.0;
	double NodIn = 0.0;
	double WinceIn = -1.0;
	double FidgetIn = -1.0;
	bool bStressed = false;
	double Listens = 0.0;             // seconds they still wait for an answer
	double HeardIn = 0.0;             // until they show again that they heard
	double Turned = 0.0;              // which way a wince takes the head, -1 to 1

	double GlanceIn = -1.0;
	double GlanceLeft = 0.0;
	double AwayYaw = 0.0;
	double AwayPitch = 0.0;
	double FixIn = 0.0;               // the eyes go from one of your eyes to the other
	double FixYaw = 0.0;
	double FixPitch = 0.0;

	Spring Pitch;
	Spring Roll;
	Spring Lift;

	Dice ForWords;                    // one each, so that what happens in one place changes nothing in another
	Dice ForBreath;
	Dice ForFidgets;
	Dice ForGlances;
};
} // namespace TD::Cast
