// THE DROP - what a face shows of a feeling, over time. See TDMood.h.
#include "TDMood.h"

#include <algorithm>
#include <cmath>

namespace TD::Cast
{
namespace
{
constexpr double MoodStep = 0.01;      // everything runs in steps of this length, so the frame rate makes no difference

struct MoodRow
{
	double Face[Part::Num];
	double Pitch;                  // how the head is held, degrees
	double Roll;                   // to the side this person likes
	double Shoulders;
	double Breaths;                // a minute
	double Depth;                  // of a breath, 0 to 1
	double Flick;                  // how much the brows go along with the words
	double Nod;                    // and the head
	double GlanceMin;              // seconds from one look away to the next
	double GlanceMax;
	double GlanceFar;              // degrees
	double GlanceDown;             // 0: sideways, 1: down
	double GlanceSeconds;
	double Speaks;                 // how far the mouth goes for its words
};

// Each mood at full strength, before MoodCap holds it back. Lines hardly ever ask for more than two thirds of it. The numbers are
// larger than they sound: at a third of its way a control of the rig is hardly seen from where people stand when they talk.
constexpr MoodRow MoodRows[NumMoods] = {
	// BrowIn BrowOut BrowDown Knit  Squint UpLid Lids  Cheek Nose  LipUp CornUp CornDn Stretch Press Clench Chin  Jaw
	{{0.04, 0.00, 0.03, 0.03, 0.05, 0.00, 0.03, 0.00, 0.00, 0.00, 0.06, 0.00, 0.00, 0.03, 0.03, 0.00, 0.00},          // Calm
		0.0, 0.8, 0.00, 14.0, 0.50, 1.0, 0.8, 4.0, 9.0, 8.0, 0.4, 0.8, 1.0},
	{{0.00, 0.03, 0.72, 0.42, 0.44, 0.08, 0.00, 0.05, 0.08, 0.00, 0.00, 0.24, 0.00, 0.36, 0.50, 0.28, 0.00},          // Stern
		-2.0, 0.0, 0.05, 14.0, 0.50, 0.7, 1.1, 7.0, 14.0, 5.0, 0.3, 0.45, 0.93},
	{{0.85, 0.04, 0.10, 0.52, 0.16, 0.10, 0.00, 0.00, 0.00, 0.00, 0.00, 0.32, 0.12, 0.16, 0.14, 0.26, 0.00},          // Worried
		-0.8, 2.6, 0.22, 17.0, 0.55, 0.9, 0.8, 2.2, 5.5, 11.0, 0.5, 0.75, 1.0},
	{{0.32, 0.00, 0.72, 0.64, 0.64, 0.00, 0.18, 0.52, 0.42, 0.26, 0.00, 0.10, 0.40, 0.26, 0.42, 0.14, 0.08},          // Pain
		0.8, 1.6, 0.40, 22.0, 0.80, 0.4, 0.5, 3.0, 6.5, 12.0, 0.2, 0.9, 0.92},
	{{0.82, 0.40, 0.22, 0.60, 0.08, 0.80, 0.00, 0.00, 0.00, 0.00, 0.00, 0.34, 0.20, 0.00, 0.00, 0.06, 0.24},          // Afraid: with the lips only drawn wide it is a smile from three metres away
		1.2, 0.6, 0.55, 30.0, 0.70, 0.5, 0.5, 1.6, 4.2, 14.0, 0.1, 0.4, 1.08},
	{{0.16, 0.10, 0.02, 0.04, 0.04, 0.00, 0.44, 0.00, 0.00, 0.00, 0.00, 0.26, 0.00, 0.00, 0.00, 0.06, 0.04},          // Tired
		-3.2, 1.4, 0.00, 12.0, 0.65, 0.6, 0.7, 4.0, 9.0, 9.0, 0.9, 1.5, 0.84},
	{{0.34, 0.14, 0.00, 0.00, 0.14, 0.00, 0.12, 0.30, 0.00, 0.00, 0.44, 0.00, 0.04, 0.00, 0.00, 0.00, 0.08},          // Relieved
		-1.0, 1.8, 0.00, 13.0, 0.90, 1.0, 1.0, 3.5, 7.5, 9.0, 0.7, 1.0, 1.0}};

// A short stab of pain, on top of what is there.
constexpr double WinceFace[Part::Num] = {0.05, 0.00, 0.34, 0.26, 0.34, 0.00, 0.78, 0.42, 0.34, 0.20, 0.00, 0.00, 0.32, 0.08, 0.30, 0.06, 0.00};

// The moment somebody starts.
constexpr double JoltFace[Part::Num] = {0.24, 0.28, 0.00, 0.10, 0.00, 0.36, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.18, 0.00, 0.00, 0.00, 0.10};

// The brows and lids are quick, the mouth and the jaw take longer.
constexpr double PartPace[Part::Num] = {0.90, 0.86, 0.90, 0.94, 0.95, 0.84, 1.00, 1.10, 1.10, 1.16, 1.22, 1.26, 1.20, 1.26, 1.36, 1.32, 1.36};

// What is left of a part while the mouth has words to make.
constexpr double PartInTalk[Part::Num] = {1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.9, 0.9, 0.9, 0.6, 0.75, 0.6, 0.6, 0.0, 0.15, 0.25, 0.0};

double MoodClamp(double V, double From, double To) { return std::isfinite(V) ? (std::min)((std::max)(V, From), To) : From; }

double MoodCurve(double U)
{
	U = MoodClamp(U, 0.0, 1.0);
	return U * U * (3.0 - 2.0 * U);
}

// Goes along with V as far as this share of Most and then ever less, but never past it.
double MoodCap(double V, double Most, double Share)
{
	const double Free = Share * Most, Rest = Most - Free;
	return V <= Free ? (std::max)(V, 0.0) : Most - Rest * std::exp(-(V - Free) / Rest);
}

std::uint32_t MoodScramble(std::uint32_t V)
{
	V ^= V >> 16;
	V *= 0x7FEB352Du;
	V ^= V >> 15;
	V *= 0x846CA68Bu;
	return V ^ (V >> 16);
}

double MoodMix(const double (&Share)[NumMoods], double MoodRow::* What)
{
	double Sum = 0.0, Out = 0.0;
	for (int M = 1; M < NumMoods; ++M)
	{
		Sum += Share[M];
		Out += Share[M] * MoodRows[M].*What;
	}
	return Sum >= 1.0 ? Out / Sum : Out + (1.0 - Sum) * MoodRows[0].*What;
}

FacePose MoodBetween(const FacePose& From, const FacePose& To, double U)
{
	const auto Mix = [U](double A, double B) { return A + (B - A) * U; };
	FacePose Out;
	for (int P = 0; P < Part::Num; ++P)
	{
		Out.Left[P] = Mix(From.Left[P], To.Left[P]);
		Out.Right[P] = Mix(From.Right[P], To.Right[P]);
	}
	Out.Swallow = To.Swallow < From.Swallow ? To.Swallow : Mix(From.Swallow, To.Swallow);     // it does not run backwards when it is over
	Out.Breath = Mix(From.Breath, To.Breath);
	Out.Shoulders = Mix(From.Shoulders, To.Shoulders);
	Out.HeadYaw = Mix(From.HeadYaw, To.HeadYaw);
	Out.HeadPitch = Mix(From.HeadPitch, To.HeadPitch);
	Out.HeadRoll = Mix(From.HeadRoll, To.HeadRoll);
	Out.Lean = Mix(From.Lean, To.Lean);
	Out.Tremble = Mix(From.Tremble, To.Tremble);
	Out.Speaks = Mix(From.Speaks, To.Speaks);
	Out.Crooked = To.Crooked;
	Out.GlanceYaw = To.GlanceYaw;                                                             // eyes jump
	Out.GlancePitch = To.GlancePitch;
	return Out;
}
} // namespace

double Feeling::Dice::Roll()
{
	State ^= State << 13;
	State ^= State >> 17;
	State ^= State << 5;
	return State / 4294967296.0;
}

// The exact solution of a critically damped spring: it starts slowly, runs and arrives slowly.
void Feeling::Spring::Step(double Goal, double Seconds)
{
	const double Omega = 3.89 / (std::max)(Seconds, 0.02);
	const double X = At - Goal;
	const double Temp = (Speed + Omega * X) * MoodStep;
	const double Decay = std::exp(-Omega * MoodStep);
	At = Goal + (X + Temp) * Decay;
	Speed = (Speed - Omega * Temp) * Decay;
}

void Feeling::Beat::Start(double InRise, double InStay, double InFall, double InSize)
{
	Clock = 0.0;
	Rise = InRise;
	Stay = InStay;
	Fall = InFall;
	Size = InSize;
}

void Feeling::Beat::Step()
{
	if (Clock >= 0.0)
	{
		Clock += MoodStep;
		Clock = Clock >= Rise + Stay + Fall ? -1.0 : Clock;
	}
}

double Feeling::Beat::Get() const
{
	return Clock < 0.0 ? 0.0 : Size * (Clock < Rise ? MoodCurve(Clock / Rise) : 1.0 - MoodCurve((Clock - Rise - Stay) / Fall));
}

Feeling::Feeling(std::uint32_t Seed)
	: Own(MoodScramble(Seed + 0x9E3779B9u))
{
	std::uint32_t Next = Own;
	for (Dice* D : {&ForWords, &ForBreath, &ForFidgets, &ForGlances})
	{
		Next = MoodScramble(Next + 0x6D2B79F5u);
		D->State = Next != 0u ? Next : 1u;
	}
	Dice Sides;
	Sides.State = MoodScramble(Own ^ 0xA5A5A5A5u) | 1u;
	Sides.Roll();
	for (double& W : Weaker)
	{
		W = Sides.Roll();                         // turned into a share when the spec has its final values
	}
	bLeftStrong[0] = Sides.Roll() < 0.5;
	bLeftStrong[1] = Sides.Roll() < 0.5;
	Lungs = Sides.Roll();
	bIn = Sides.Roll() < 0.5;
	Turned = Sides.Roll() < 0.5 ? -1.0 : 1.0;
	Lag[0] = static_cast<int>(Sides.Roll() * 1000.0);
	Lag[1] = static_cast<int>(Sides.Roll() * 1000.0);
	Crooked = (0.35 + 0.65 * Sides.Roll()) * (bLeftStrong[1] ? -1.0 : 1.0);
}

void Feeling::Rest(Mood Main, double Strength, Mood Under, double UnderStrength)
{
	for (double& R : Resting)
	{
		R = 0.0;
	}
	Resting[static_cast<int>(Under) % NumMoods] = MoodClamp(UnderStrength, 0.0, 1.0);
	Resting[static_cast<int>(Main) % NumMoods] = MoodClamp(Strength, 0.0, 1.0);
}

void Feeling::Feel(Mood What, double Strength)
{
	LineMood = static_cast<Mood>(static_cast<int>(What) % NumMoods);
	LineStrength = MoodClamp(Strength, 0.0, 1.0);
	LineLeft = -1.0;
	Fresh = 1.0;
	if (LineMood == Mood::Relieved && LineStrength > 0.2)
	{
		bIn = true;                               // a deep breath, and out with it
	}
}

void Feeling::Settle()
{
	LineLeft = LineStrength > 0.0 && LineLeft < 0.0 ? Spec.StaysSeconds : LineLeft;
}

void Feeling::Frighten(double Level) { Dread = MoodClamp(Level, 0.0, 1.0); }

void Feeling::Start(double Strength)
{
	if (Jolt.Clock < 0.0)
	{
		Jolt.Start(0.07, 0.10, 0.80, MoodClamp(Strength, 0.0, 1.0));
	}
}

// Smooth and slow, never the same for two people: -1 to 1, a new direction about every Seconds.
double Feeling::Wander(int Channel, double Seconds) const
{
	const double At = Time / Seconds + Channel * 0.37;
	const double Whole = std::floor(At);
	const auto Knot = [this, Channel](double K)
	{
		return MoodScramble(Own + static_cast<std::uint32_t>(Channel) * 0x9E3779B9u + static_cast<std::uint32_t>(static_cast<std::int64_t>(K)) * 0x85EBCA6Bu) / 2147483648.0 - 1.0;
	};
	const double From = Knot(Whole);
	return From + (Knot(Whole + 1.0) - From) * MoodCurve(At - Whole);
}

void Feeling::StepMoods(bool bTalking)
{
	if (LineLeft >= 0.0)
	{
		LineLeft -= MoodStep;
		if (LineLeft < 0.0)
		{
			LineStrength = 0.0;
		}
	}
	const double Under = 1.0 - (1.0 - Spec.UnderLine) * LineStrength;
	const double Line = LineStrength * (1.0 - Spec.Fades * (1.0 - Fresh));
	for (int M = 0; M < NumMoods; ++M)
	{
		const bool bOfLine = M == static_cast<int>(LineMood);
		Want[M] = bOfLine ? (std::max)(Resting[M], Line) : Resting[M] * Under;
		Want[M] = M == static_cast<int>(Mood::Afraid) ? (std::max)(Want[M], Dread) : Want[M] * (1.0 - 0.65 * Dread);
		Share[M] += (Want[M] - Share[M]) * (1.0 - std::exp(-MoodStep / 0.30));
	}
	Talk += ((bTalking ? 1.0 : 0.0) - Talk) * (1.0 - std::exp(-MoodStep / 0.06));
}

void Feeling::StepBreath(double Open, bool bTalking)
{
	const double Period = 60.0 / MoodMix(Share, &MoodRow::Breaths);
	if (bTalking && Open >= 0.02 && Quiet > 0.16)
	{
		Fresh = 1.0;                              // the next phrase
	}
	Fresh *= bTalking ? std::exp(-MoodStep / 1.5) : 1.0;
	Quiet = Open < 0.02 ? Quiet + MoodStep : 0.0;
	if (bTalking && !bWasTalking)
	{
		bIn = true;                               // air for the first words
	}
	if (bIn)
	{
		Lungs += MoodStep / (bTalking ? 0.30 : 0.42 * Period);
		if (Lungs >= 1.0)
		{
			Lungs = 1.0;
			bIn = false;
			Empty = 0.0;
		}
		return;
	}
	Lungs = (std::max)(Lungs - MoodStep / (bTalking ? 5.0 : 0.46 * Period), 0.0);
	Empty = Lungs <= 0.0 ? Empty + MoodStep : 0.0;
	if (bTalking ? Quiet > 0.16 && Lungs < 0.75 : Empty > 0.12 * Period)
	{
		bIn = true;
		Wave = ForBreath.Between(0.35, 1.0);
	}
}

void Feeling::StepWords(double Open, bool bTalking)
{
	Flick.Step();
	Nod.Step();
	Shrug.Step();
	FlickIn -= MoodStep;
	NodIn -= MoodStep;
	const bool bNow = bTalking && Open > (bStressed ? 0.55 * Spec.Stress : Spec.Stress);
	const bool bStarts = bNow && !bStressed;
	bStressed = bNow;
	Effort += ((bNow ? 1.0 : 0.0) - Effort) * (1.0 - std::exp(-MoodStep / (bNow ? 0.07 : 0.28)));
	if (bTalking)
	{
		Listens = Spec.ListensSeconds;
		HeardIn = 1.3;
	}
	else if (Listens > 0.0)
	{
		Listens -= MoodStep;
		HeardIn -= MoodStep;
		if (HeardIn <= 0.0)
		{
			const double Which = ForWords.Roll(), Size = ForWords.Roll(), Long = ForWords.Roll();
			HeardIn = 1.4 + 2.2 * Long;
			if (Which < 0.5 && Nod.Clock < 0.0)
			{
				Nod.Start(0.20 + 0.06 * Long, 0.05, 0.45 + 0.20 * Long, (0.9 + 1.3 * Size) * MoodMix(Share, &MoodRow::Nod));
			}
			else if (Which > 0.72 && Flick.Clock < 0.0)
			{
				Flick.Start(0.18, 0.25 + 0.35 * Long, 0.50, (0.06 + 0.08 * Size) * MoodMix(Share, &MoodRow::Flick));
			}
		}
	}
	if (!bStarts)
	{
		return;
	}
	// always the same number of dice, whatever comes of them: a word that is a little early or late changes nothing after it
	double D[8];
	for (double& V : D)
	{
		V = ForWords.Roll();
	}
	if (D[0] < 0.45 && FlickIn <= 0.0 && Flick.Clock < 0.0)
	{
		Flick.Start(0.11 + 0.04 * D[1], 0.04 + 0.12 * D[2], 0.30 + 0.18 * D[3], (0.12 + 0.12 * D[4]) * MoodMix(Share, &MoodRow::Flick));
		FlickIn = Spec.FlickGapSeconds * (1.0 + D[1]);
	}
	if (D[5] < 0.50 && NodIn <= 0.0 && Nod.Clock < 0.0)
	{
		Nod.Start(0.13 + 0.05 * D[1], 0.03, 0.36 + 0.20 * D[2], (1.0 + 1.6 * D[6]) * MoodMix(Share, &MoodRow::Nod));
		NodIn = 0.7 + 0.9 * D[3];
	}
	if (D[7] < 0.09 && Shrug.Clock < 0.0)
	{
		Shrug.Start(0.20, 0.10 + 0.15 * D[2], 0.50, 0.25 + 0.25 * D[4]);
	}
}

void Feeling::StepFidgets(bool bTalking)
{
	Press.Step();
	Swallow.Step();
	Teeth.Step();
	Wince.Step();
	Jolt.Step();

	const double Pain = Share[static_cast<int>(Mood::Pain)];
	WinceIn = WinceIn < 0.0 ? ForBreath.Between(Spec.WinceMinSeconds, Spec.WinceMaxSeconds) * 0.6 : WinceIn;
	if (Pain > 0.2 && Wince.Clock < 0.0)
	{
		WinceIn -= bTalking ? 0.6 * MoodStep : MoodStep;
		if (WinceIn <= 0.0)
		{
			const double Rise = ForBreath.Between(0.09, 0.15), Stay = ForBreath.Between(0.05, 0.24), Fall = ForBreath.Between(0.45, 0.80);
			Wince.Start(Rise, Stay, Fall, ForBreath.Between(0.45, 1.0) * (std::min)(1.0, 0.35 + Pain) * (bTalking ? 0.65 : 1.0));
			Turned = ForBreath.Between(0.4, 1.0) * (Turned < 0.0 ? -1.0 : 1.0) * (ForBreath.Roll() < 0.25 ? -1.0 : 1.0);
			WinceIn = ForBreath.Between(Spec.WinceMinSeconds, Spec.WinceMaxSeconds);
		}
	}

	FidgetIn = FidgetIn < 0.0 ? ForFidgets.Between(0.3, 1.0) * Spec.FidgetMinSeconds : FidgetIn;
	if (bTalking)
	{
		FidgetIn = (std::max)(FidgetIn, 0.5);
		return;
	}
	if (bWasTalking && ForFidgets.Roll() < 0.55)
	{
		FidgetIn = ForFidgets.Between(0.35, 0.90);        // it has been said: a swallow, or the lips go together
	}
	FidgetIn -= MoodStep;
	if (FidgetIn > 0.0 || Press.Clock >= 0.0 || Swallow.Clock >= 0.0 || Teeth.Clock >= 0.0)
	{
		FidgetIn = (std::max)(FidgetIn, 0.0);
		return;
	}
	const double Uneasy = (std::min)(1.0, Share[static_cast<int>(Mood::Afraid)] + Share[static_cast<int>(Mood::Worried)]);
	const double Hard = (std::min)(1.0, Share[static_cast<int>(Mood::Stern)] + Pain);
	const double Which = ForFidgets.Roll(), Long = ForFidgets.Roll(), Size = ForFidgets.Roll();
	if (Which < 0.30 + 0.35 * Uneasy)
	{
		Swallow.Start(0.24, 0.22 + 0.12 * Long, 0.36, 1.0);
	}
	else if (Which > 1.0 - (0.08 + 0.37 * Hard))
	{
		Teeth.Start(0.18, 0.15 + 0.40 * Long, 0.40, 0.22 + 0.22 * Size);
	}
	else
	{
		Press.Start(0.17 + 0.08 * Size, 0.20 + 0.50 * Long, 0.40 + 0.20 * Long, 0.20 + 0.18 * Size);
	}
	FidgetIn = ForFidgets.Between(Spec.FidgetMinSeconds, Spec.FidgetMaxSeconds) * (1.0 - 0.35 * Uneasy);
}

void Feeling::StepGlance(bool bTalking)
{
	const auto Away = [this](double Seconds)
	{
		const double Far = MoodMix(Share, &MoodRow::GlanceFar) * ForGlances.Between(0.6, 1.2), Down = MoodMix(Share, &MoodRow::GlanceDown);
		const double Side = ForGlances.Roll() < (Turned < 0.0 ? 0.68 : 0.32) ? -1.0 : 1.0;
		AwayYaw = Side * Far * (1.0 - 0.6 * Down * ForGlances.Roll());
		AwayPitch = -Far * Down * ForGlances.Between(0.3, 1.0) + ForGlances.Between(-1.0, 2.0);
		GlanceLeft = Seconds;
	};
	GlanceIn = GlanceIn < 0.0 ? ForGlances.Between(1.0, 3.0) : GlanceIn;
	if (bTalking && !bWasTalking && ForGlances.Roll() < 0.45 * (1.0 - Share[static_cast<int>(Mood::Stern)]))
	{
		Away(ForGlances.Between(0.45, 0.95));             // looking for the words
	}
	else if (GlanceLeft > 0.0)
	{
		GlanceLeft -= MoodStep;
		if (GlanceLeft <= 0.0)
		{
			AwayYaw = AwayPitch = 0.0;
			GlanceIn = ForGlances.Between(MoodMix(Share, &MoodRow::GlanceMin), MoodMix(Share, &MoodRow::GlanceMax));
		}
	}
	else
	{
		GlanceIn = (std::max)(GlanceIn - (Listens > 0.0 && !bTalking ? 0.55 : 1.0) * MoodStep, 0.0);
		if (GlanceIn <= 0.0)
		{
			Away(MoodMix(Share, &MoodRow::GlanceSeconds) * ForGlances.Between(0.6, 1.5));
		}
	}
	FixIn -= MoodStep;
	if (FixIn <= 0.0)
	{
		FixIn = ForGlances.Between(0.5, 2.0);
		FixYaw = ForGlances.Between(-1.4, 1.4);
		FixPitch = ForGlances.Between(-2.2, 0.6);
	}
}

void Feeling::Step(double Open, bool bTalking)
{
	Time += MoodStep;
	StepMoods(bTalking);
	StepBreath(Open, bTalking);
	StepWords(Open, bTalking);
	StepFidgets(bTalking);
	StepGlance(bTalking);
	bWasTalking = bTalking;

	const double Chest = MoodCurve(Lungs);
	const double Hurts = 0.45 + 0.55 * Wave * Chest * (1.0 - 0.4 * Talk);
	// between two waves the lips are held tight, and only at the top of one do they come off the teeth
	const auto Swells = [Hurts](int P)
	{
		return P == Part::LipRaise || P == Part::Stretch || P == Part::Jaw ? Hurts * Hurts : P == Part::Press || P == Part::Chin ? 1.3 - Hurts : Hurts;
	};
	const double Winces = Wince.Get(), Brows = Flick.Get(), Lips = Press.Get(), Jaws = Teeth.Get(), Gulp = Swallow.Get(), Jump = Jolt.Get();
	const double InnerFirst = (std::min)(1.0, Share[static_cast<int>(Mood::Worried)] + Share[static_cast<int>(Mood::Afraid)] + Share[static_cast<int>(Mood::Pain)]);
	Newest = (Newest + 1) % MostLag;
	Before = After;
	for (int P = 0; P < Part::Num; ++P)
	{
		double Goal = 0.0;
		for (int M = 0; M < NumMoods; ++M)
		{
			Goal += Want[M] * MoodRows[M].Face[P] * (M == static_cast<int>(Mood::Pain) ? Swells(P) : 1.0);
		}
		// held back here already, and not only in the end: a feeling that is cut off at the top would seem to come at once and stay for ever
		const double Limit = P == Part::Lids ? Spec.MostLids : Spec.Most + Spec.MostInDread * Dread * Dread;
		Goal = MoodCap(Goal, 0.88 * Limit, 0.7) * (1.0 + Spec.Drift * Wander(P, 2.3 + 0.21 * P));
		Goal += P <= Part::BrowKnit || P == Part::Squint || P == Part::CornerUp || P == Part::Press ? 0.12 * Spec.Drift * (1.0 + Wander(40 + P, 3.1 + 0.17 * P)) : 0.0;
		Parts[P].Step(Goal, (Goal > Parts[P].At ? Spec.ComesSeconds : Spec.GoesSeconds) * PartPace[P]);

		double V = Parts[P].At * (1.0 + (PartInTalk[P] - 1.0) * Talk) * (P <= Part::Squint ? 1.0 + 0.16 * Effort : 1.0);
		switch (P)
		{
		case Part::BrowIn: V += Brows * (0.65 + 0.35 * InnerFirst); break;
		case Part::BrowOut: V += Brows * (1.0 - 0.6 * InnerFirst); break;
		case Part::BrowDown: V *= 1.0 - (std::min)(0.6, 1.5 * Brows); break;
		case Part::Press: V += (1.0 - Talk) * (Lips + 0.16 * Gulp); break;
		case Part::CornerDown: V += (1.0 - Talk) * 0.20 * Lips; break;
		case Part::Chin: V += (1.0 - Talk) * (0.30 * Lips + 0.14 * Gulp); break;
		case Part::Clench: V += (1.0 - Talk) * (Jaws + 0.15 * Lips); break;
		case Part::Squint: V += 0.10 * Jaws; break;
		case Part::Jaw: V *= (1.0 - (std::min)(1.0, 3.0 * (Lips + Jaws) + Gulp)); break;
		default: break;
		}
		V += Winces * WinceFace[P] + Jump * JoltFace[P];
		V *= P == Part::Lids ? 1.0 - Jump : 1.0;
		V = MoodCap(V, Limit, 0.9);
		Past[P][Newest] = V;

		const int Half = P < Part::Nose ? 0 : 1;
		const int Late = static_cast<int>(std::lround((Spec.LagMin + (Spec.LagMax - Spec.LagMin) * (Lag[Half] % 1000) / 1000.0) / MoodStep));
		const double Less = 1.0 - (Spec.SideMin + (Spec.SideMax - Spec.SideMin) * Weaker[P]);
		// both lids close at once, or it is a wink
		const double Weak = P == Part::Jaw ? V : P == Part::Lids ? (0.6 + 0.4 * Less) * V : Less * Past[P][(Newest + MostLag - (std::min)((std::max)(Late, 0), MostLag - 1)) % MostLag];
		After.Left[P] = bLeftStrong[Half] ? V : Weak;
		After.Right[P] = bLeftStrong[Half] ? Weak : V;
	}

	const double Loose = 1.0 + 0.7 * Talk;
	Pitch.Step(MoodMix(Share, &MoodRow::Pitch) + 0.6 * Loose * Wander(60, 2.7), 0.9);
	Roll.Step(MoodMix(Share, &MoodRow::Roll) * (bLeftStrong[1] ? -1.0 : 1.0) + 0.7 * Loose * Wander(61, 3.6), 1.1);
	Lift.Step(MoodMix(Share, &MoodRow::Shoulders), 0.7);
	After.HeadPitch = Pitch.At - Nod.Get() + 1.4 * Winces - 0.5 * Gulp + 3.0 * Jump;
	After.HeadRoll = Roll.At + 1.6 * Turned * Winces;
	After.HeadYaw = 0.8 * Loose * Wander(62, 3.2) + 2.6 * Turned * Winces;
	After.Lean = 0.55 * Nod.Get() + 0.5 * Talk * Wander(63, 2.4);
	After.Swallow = Swallow.Clock >= 0.0 ? Swallow.Far() : 0.0;
	const double Calm = Chest * MoodMix(Share, &MoodRow::Depth);
	After.Breath = Calm + (0.9 - Calm) * Jump;          // whoever starts catches their breath
	After.Speaks = MoodMix(Share, &MoodRow::Speaks);
	After.Crooked = Crooked;
	After.Shoulders = MoodClamp(Lift.At + Shrug.Get() + 0.30 * Winces + 0.8 * Jump, 0.0, 1.0);
	After.Tremble = MoodCurve((Dread - 0.45) / 0.55);
	After.GlanceYaw = AwayYaw + FixYaw;
	After.GlancePitch = AwayPitch + FixPitch;
}

void Feeling::Tick(double Dt, const MoodInput& In)
{
	if (!(Dt > 0.0) || !std::isfinite(Dt))
	{
		return;
	}
	Dt = (std::min)(Dt, 0.25);
	const double Open = MoodClamp(In.Open, 0.0, 1.0);
	const double From = LastOpen, Start = Owed;
	Owed += Dt;
	for (double At = MoodStep; Owed >= MoodStep; Owed -= MoodStep, At += MoodStep)
	{
		Step(From + (Open - From) * MoodClamp((At - Start) / Dt, 0.0, 1.0), In.bTalking);
	}
	LastOpen = Open;
	Shown = MoodBetween(Before, After, Owed / MoodStep);
}
} // namespace TD::Cast
