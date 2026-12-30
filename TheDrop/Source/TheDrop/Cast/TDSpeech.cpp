// THE DROP - how the mouth moves while somebody says a line. See TDSpeech.h.
#include "TDSpeech.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>

namespace TD::Cast
{
namespace
{
enum MouthShapeId
{
	VowelA, VowelE, VowelI, VowelO, VowelU, VowelEE, VowelOO, VowelAI, VowelOA, VowelAU,
	LipsM, TeethF, LipsW, TongueR, LipsSh, TeethS, TongueL, ThroatK
};
constexpr MouthPose MouthShapes[] = {
	{0.75, 0.00, 0.15, 0.0, 0.0}, {0.40, 0.00, 0.45, 0.0, 0.0}, {0.30, 0.00, 0.60, 0.0, 0.0}, {0.60, 0.55, 0.00, 0.0, 0.0},
	{0.35, 0.60, 0.00, 0.0, 0.0}, {0.25, 0.00, 0.85, 0.0, 0.0}, {0.30, 0.90, 0.00, 0.0, 0.0}, {0.55, 0.00, 0.45, 0.0, 0.0},
	{0.55, 0.70, 0.00, 0.0, 0.0}, {0.70, 0.35, 0.00, 0.0, 0.0},
	{0.00, 0.00, 0.00, 1.0, 0.0}, {0.10, 0.00, 0.00, 0.0, 1.0}, {0.15, 0.85, 0.00, 0.0, 0.0}, {0.20, 0.45, 0.00, 0.0, 0.0},
	{0.20, 0.60, 0.00, 0.0, 0.0}, {0.10, 0.00, 0.50, 0.0, 0.0}, {0.25, 0.00, 0.20, 0.0, 0.0}, {0.30, 0.00, 0.10, 0.0, 0.0}};

enum class SpeechMark { End, Letter, Digit, Gap, Comma, Stop };

// Goes through a line byte by byte and hands out what matters in it.
struct SpeechReader
{
	const unsigned char* P = nullptr;
	bool bAfterSpace = false;
	char Value = 0;                    // the letter in lower case, or the digit

	static char Plain(unsigned char Lead, unsigned char Next)
	{
		if (Lead == 0xC5)
		{
			return Next == 0x81 || Next == 0x82 ? 'l' : 0;
		}
		if (Lead != 0xC3 || Next < 0x80 || Next > 0xBF)
		{
			return 0;
		}
		const int N = Next & 0x1F;     // small letters lie 0x20 above the large ones
		return N <= 0x05 ? 'a' : N == 0x07 ? 'c' : N >= 0x08 && N <= 0x0B ? 'e' : N >= 0x0C && N <= 0x0F ? 'i'
			: N == 0x11 ? 'n' : N >= 0x12 && N <= 0x16 ? 'o' : N >= 0x19 && N <= 0x1C ? 'u' : 0;
	}

	SpeechMark Next()
	{
		for (;;)
		{
			const unsigned char C = *P;
			if (C == 0)
			{
				return SpeechMark::End;
			}
			const bool bSpaceBefore = bAfterSpace;
			bAfterSpace = C == ' ';
			++P;
			if ((C >= 'a' && C <= 'z') || (C >= 'A' && C <= 'Z'))
			{
				Value = static_cast<char>(C | 0x20);
				return SpeechMark::Letter;
			}
			if (C >= '0' && C <= '9')
			{
				Value = static_cast<char>(C);
				return SpeechMark::Digit;
			}
			switch (C)
			{
			case '\'':
				continue;
			case ',': case ';': case ':':
				return SpeechMark::Comma;
			case '-':
				return bSpaceBefore ? SpeechMark::Comma : SpeechMark::Gap;
			case '.': case '!': case '?':
				return SpeechMark::Stop;
			case '[':
				while (*P != 0 && *P != ']')
				{
					++P;
				}
				P += *P != 0 ? 1 : 0;
				bAfterSpace = true;
				return SpeechMark::Gap;
			case 0xC3: case 0xC5:
				if (const char Letter = Plain(C, *P))
				{
					++P;
					Value = Letter;
					return SpeechMark::Letter;
				}
				return SpeechMark::Gap;
			case 0xE2:
				if (P[0] == 0x80 && P[1] != 0)
				{
					const unsigned char Last = P[1];
					if (Last == 0x99 || Last == 0x93 || Last == 0x94 || Last == 0xA6)
					{
						P += 2;
						if (Last == 0x99)
						{
							continue;
						}
						return Last == 0xA6 ? SpeechMark::Stop : SpeechMark::Comma;
					}
				}
				return SpeechMark::Gap;
			default:
				return SpeechMark::Gap;
			}
		}
	}
};

int VowelShape(char First, char Second)
{
	const auto Is = [First, Second](const char* Pairs)
	{
		for (; *Pairs != 0; Pairs += 2)
		{
			if (Pairs[0] == First && Pairs[1] == Second)
			{
				return true;
			}
		}
		return false;
	};
	if (Second != 0)
	{
		if (Is("eeeaieeiey")) { return VowelEE; }
		if (Is("ooouueuieu")) { return VowelOO; }
		if (Is("aiayae")) { return VowelAI; }
		if (Is("oaoe")) { return VowelOA; }
		if (Is("au")) { return VowelAU; }
	}
	return First == 'a' ? VowelA : First == 'e' ? VowelE : First == 'o' ? VowelO : First == 'u' ? VowelU : VowelI;
}

int ConsonantShape(char First, char Second)
{
	if (Second == 'h')
	{
		return First == 't' ? TongueL : First == 'p' ? TeethF : First == 'w' ? LipsW : LipsSh;
	}
	switch (First)
	{
	case 'm': case 'b': case 'p': return LipsM;
	case 'f': case 'v': return TeethF;
	case 'w': return LipsW;
	case 'q': return Second == 'u' ? LipsW : ThroatK;
	case 'r': return TongueR;
	case 'j': return LipsSh;
	case 's': case 'z': case 'x': return TeethS;
	case 'c': return Second == 'k' ? ThroatK : TeethS;
	case 'n': return Second == 'g' ? ThroatK : TongueL;
	case 'l': case 't': case 'd': return TongueL;
	default: return ThroatK;            // k g h, and y at the start of a word
	}
}

bool IsOneConsonant(char First, char Second)
{
	return First == Second || (Second == 'h' && std::strchr("tscpw", First) != nullptr) || (First == 'c' && Second == 'k')
		|| (First == 'n' && Second == 'g') || (First == 'q' && Second == 'u');
}

double SpeechCurve(double U)
{
	U = (std::min)((std::max)(U, 0.0), 1.0);
	return U * U * (3.0 - 2.0 * U);
}

double SpeechPart(double T, double From, double To)
{
	return To > From ? (T - From) / (To - From) : 1.0;
}

MouthPose SpeechBetween(const MouthPose& From, const MouthPose& To, double U)
{
	const double K = SpeechCurve(U);
	return MouthPose{From.Open + (To.Open - From.Open) * K, From.Round + (To.Round - From.Round) * K, From.Wide + (To.Wide - From.Wide) * K,
		From.Shut + (To.Shut - From.Shut) * K, From.Bite + (To.Bite - From.Bite) * K};
}
} // namespace

// The letters of one word, wherever they stand: in the line itself or in the name of a digit.
struct Speech::Word
{
	SpeechReader At;
	char Now = 0;                      // 0: the word is over

	explicit Word(const SpeechReader& Start) : At(Start) {}
	void Step()
	{
		SpeechReader Ahead = At;
		if (Ahead.Next() == SpeechMark::Letter)
		{
			At = Ahead;
			Now = At.Value;
		}
		else
		{
			Now = 0;
		}
	}
};

void Speech::AddSound(int Shape, double Strength, double Seconds, int Pause)
{
	const bool bPause = Pause > 0 && Count > 0;
	if (Parts + (bPause ? 2 : 1) > MaxParts)
	{
		Parts = MaxParts;              // full: nothing shorter gets in after it either
		return;
	}
	Parts += bPause ? 2 : 1;
	Sound& S = Sounds[Count++];
	S.Start = Length + (bPause ? (Pause > 1 ? Spec.StopSeconds : Spec.CommaSeconds) : Pause == 0 && Count > 1 ? Spec.SpaceSeconds : 0.0);
	S.End = S.Start + Seconds;
	S.Shape = static_cast<std::uint8_t>(Shape);
	S.Strength = static_cast<float>(Strength);
	S.bAfterPause = bPause;
	Length = S.End;
}

// Pause: what lies before the word: 0 a gap, 1 a comma, 2 a full stop. Inside a word it is -1.
void Speech::AddWord(Word W, int Pause)
{
	int Vowels = 0;
	bool bFirst = true, bAfterConsonant = false;
	for (W.Step(); W.Now != 0;)
	{
		const char First = W.Now;
		const bool bVowel = std::strchr("aeiou", First) != nullptr || (First == 'y' && !bFirst);
		bFirst = false;
		W.Step();
		char Second = 0;
		if (bVowel)
		{
			while (W.Now != 0 && std::strchr("aeiouy", W.Now) != nullptr)
			{
				Second = Second != 0 ? Second : W.Now;
				W.Step();
			}
			if (First == 'e' && Second == 0 && W.Now == 0 && bAfterConsonant && Vowels > 0)
			{
				return;                // late, stone
			}
			AddSound(VowelShape(First, Second), Vowels == 0 ? 1.0 : Spec.Unstressed, Spec.VowelSeconds, Pause);
			++Vowels;
		}
		else
		{
			if (W.Now != 0 && IsOneConsonant(First, W.Now))
			{
				Second = W.Now;
				W.Step();
			}
			AddSound(ConsonantShape(First, Second), 1.0, Spec.ConsonantSeconds, Pause);
		}
		bAfterConsonant = !bVowel;
		Pause = -1;
	}
}

void Speech::Say(const char* Utf8, double Seconds)
{
	static const char* const Digits[] = {"oh", "wun", "too", "three", "for", "five", "siks", "seven", "ate", "nine"};
	Count = Parts = 0;
	Time = Length = 0.0;
	Closing = -1.0;
	Pose = MouthPose();
	SpeechReader R;
	R.P = reinterpret_cast<const unsigned char*>(Utf8 != nullptr ? Utf8 : "");
	int Pause = 0;
	bool bInWord = false;
	for (SpeechReader Before = R; Parts < MaxParts; Before = R)
	{
		const SpeechMark M = R.Next();
		if (M == SpeechMark::End)
		{
			break;
		}
		if (M == SpeechMark::Letter)
		{
			if (!bInWord)
			{
				AddWord(Word(Before), Pause);
				Pause = 0;
			}
			bInWord = true;
			continue;
		}
		bInWord = false;
		if (M == SpeechMark::Digit)
		{
			SpeechReader Name;
			Name.P = reinterpret_cast<const unsigned char*>(Digits[R.Value - '0']);
			AddWord(Word(Name), Pause);
			Pause = 0;
		}
		else
		{
			Pause = (std::max)(Pause, M == SpeechMark::Stop ? 2 : M == SpeechMark::Comma ? 1 : 0);
		}
	}
	double Factor = 1.0;
	if (Length > 0.0 && std::isfinite(Seconds) && Seconds > 0.0)
	{
		Factor = (std::min)((std::max)(Seconds / Length, 0.6), 1.6);
	}
	for (int Index = 0; Index < Count; ++Index)
	{
		Sounds[Index].Start *= Factor;
		Sounds[Index].End *= Factor;
	}
	Length *= Factor;
	Settle = Spec.SettleSeconds * Factor;
}

void Speech::Stop()
{
	Left = Pose;
	Closing = 0.0;
	Count = Parts = 0;
	Time = Length = 0.0;
}

MouthPose Speech::ShapeOf(int Index) const
{
	MouthPose S = MouthShapes[Sounds[Index].Shape];
	const double K = static_cast<double>(Sounds[Index].Strength);
	S.Open *= K;
	S.Round *= K;
	S.Wide *= K;
	return S;
}

MouthPose Speech::At(double T) const
{
	const MouthPose Rest;
	if (Count == 0 || T <= 0.0 || T >= Length)
	{
		return Rest;
	}
	const auto Middle = [this](int Index) { return 0.5 * (Sounds[Index].Start + Sounds[Index].End); };
	int Next = 0;                      // the first sound whose middle is still to come
	while (Next < Count && Middle(Next) <= T)
	{
		++Next;
	}
	if (Next == 0)
	{
		return SpeechBetween(Rest, ShapeOf(0), SpeechPart(T, 0.0, Middle(0)));
	}
	if (Next == Count)
	{
		return SpeechBetween(ShapeOf(Count - 1), Rest, SpeechPart(T, Middle(Count - 1), Length));
	}
	const Sound& Last = Sounds[Next - 1];
	const Sound& Coming = Sounds[Next];
	if (!Coming.bAfterPause)
	{
		return SpeechBetween(ShapeOf(Next - 1), ShapeOf(Next), SpeechPart(T, Middle(Next - 1), Middle(Next)));
	}
	const double Half = 0.5 * (Last.End + Coming.Start);
	const double Quiet = (std::min)(Last.End + Settle, Half), Wakes = (std::max)(Coming.Start - Settle, Half);
	return T < Quiet ? SpeechBetween(ShapeOf(Next - 1), Rest, SpeechPart(T, Middle(Next - 1), Quiet))
		: T > Wakes ? SpeechBetween(Rest, ShapeOf(Next), SpeechPart(T, Wakes, Middle(Next))) : Rest;
}

void Speech::Tick(double Dt)
{
	if (!std::isfinite(Dt) || Dt <= 0.0)
	{
		return;
	}
	if (Closing >= 0.0)
	{
		Closing += Dt;
		Pose = SpeechBetween(Left, MouthPose(), SpeechPart(Closing, 0.0, Spec.SettleSeconds));
		Closing = Closing >= Spec.SettleSeconds ? -1.0 : Closing;
		return;
	}
	Time = (std::min)(Time + Dt, Length);
	Pose = At(Time);
}
} // namespace TD::Cast
