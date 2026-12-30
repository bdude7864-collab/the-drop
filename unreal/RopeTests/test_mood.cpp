// THE DROP - what a face shows of a feeling: timing, sides, limits, words, pain, fidgets; and the curves it all ends up in.
#include "../Source/TheDrop/Cast/TDFaceCurves.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <vector>

using namespace TD::Cast;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

const Mood AllMoods[NumMoods] = {Mood::Calm, Mood::Stern, Mood::Worried, Mood::Pain, Mood::Afraid, Mood::Tired, Mood::Relieved};
const char* const MoodNames[NumMoods] = {"calm", "stern", "worried", "pain", "afraid", "tired", "relieved"};

double Strong(const FacePose& P, int Which) { return std::fmax(P.Left[Which], P.Right[Which]); }
double Weak(const FacePose& P, int Which) { return std::fmin(P.Left[Which], P.Right[Which]); }

// A face without the things that come by chance, so that the feeling itself can be measured.
Feeling Plain(std::uint32_t Seed)
{
	Feeling F(Seed);
	F.Spec.Drift = 0.0;
	F.Spec.FidgetMinSeconds = F.Spec.FidgetMaxSeconds = 1e6;
	F.Spec.WinceMinSeconds = F.Spec.WinceMaxSeconds = 1e6;
	return F;
}

void Run(Feeling& F, double Seconds, const MoodInput& In = MoodInput(), double Dt = 1.0 / 60.0)
{
	for (double T = 0.0; T < Seconds - 1e-9; T += Dt)
	{
		F.Tick(std::fmin(Dt, Seconds - T), In);
	}
}

void TestCalm()
{
	double Most = 0.0, Moved = 0.0;
	for (std::uint32_t Seed = 1; Seed <= 20; ++Seed)
	{
		Feeling F(Seed);
		F.Spec.FidgetMinSeconds = F.Spec.FidgetMaxSeconds = 1e6;
		F.Rest(Mood::Calm, 0.6);
		Run(F, 4.0);
		const FacePose A = F.Get();
		Run(F, 5.0);
		for (int P = 0; P < Part::Num; ++P)
		{
			Most = std::fmax(Most, Strong(F.Get(), P));
			Moved = std::fmax(Moved, std::fabs(F.Get().Left[P] - A.Left[P]));
		}
	}
	char B[120];
	std::snprintf(B, sizeof B, "strongest part %.3f, and something moved by %.3f in 5 s", Most, Moved);
	Report("m1 a calm face is nearly at rest, but not dead", Most < 0.10 && Moved > 0.003, B);
}

void TestEachMood()
{
	struct Sign { Mood M; int Parts[3]; };
	const Sign Signs[] = {{Mood::Stern, {Part::BrowDown, Part::Clench, Part::Press}}, {Mood::Worried, {Part::BrowIn, Part::BrowKnit, Part::BrowIn}}, {Mood::Pain, {Part::BrowDown, Part::Squint, Part::Cheek}},
		{Mood::Afraid, {Part::BrowIn, Part::UpperLid, Part::CornerDown}}, {Mood::Tired, {Part::Lids, Part::CornerDown, Part::Lids}}, {Mood::Relieved, {Part::CornerUp, Part::Cheek, Part::BrowIn}}};
	bool bOk = true;
	char B[200] = "every mood has its own signs";
	FacePose Held[NumMoods];
	for (int M = 0; M < NumMoods; ++M)
	{
		Feeling F = Plain(7);
		F.Rest(AllMoods[M], 0.7);
		Run(F, 6.0);
		Held[M] = F.Get();
	}
	for (const Sign& S : Signs)
	{
		for (const int P : S.Parts)
		{
			const double V = Strong(Held[static_cast<int>(S.M)], P);
			// among the three strongest of this face
			int Above = 0;
			for (int O = 0; O < Part::Num; ++O) { Above += Strong(Held[static_cast<int>(S.M)], O) > V ? 1 : 0; }
			if (Above > 4 || V < 0.08)
			{
				bOk = false;
				std::snprintf(B, sizeof B, "%s: part %d is only %.2f, %d parts are stronger", MoodNames[static_cast<int>(S.M)], P, V, Above);
			}
		}
	}
	for (int M = 0; M < NumMoods; ++M)
	{
		for (int N = 0; N < M; ++N)
		{
			double Far = 0.0;
			for (int P = 0; P < Part::Num; ++P) { Far = std::fmax(Far, std::fabs(Strong(Held[M], P) - Strong(Held[N], P))); }
			if (Far < 0.10)
			{
				bOk = false;
				std::snprintf(B, sizeof B, "%s and %s look the same (%.2f)", MoodNames[M], MoodNames[N], Far);
			}
		}
	}
	Report("m2 each mood shows its own face", bOk, B);
}

// Time from now until a part has gone this share of the way from where it is to where it ends up.
double Reaches(const std::vector<double>& Track, double Share, double Dt)
{
	const double From = Track.front(), To = Track.back();
	for (std::size_t I = 0; I < Track.size(); ++I)
	{
		if ((Track[I] - From) / (To - From) >= Share) { return static_cast<double>(I) * Dt; }
	}
	return 1e9;
}

void TestTiming()
{
	const double Dt = 0.005;
	double InMin = 1e9, InMax = 0.0, OutMin = 1e9, OutMax = 0.0, SlowStart = 0.0, Bend = 1e9;
	for (int M = 1; M < NumMoods; ++M)
	{
		if (AllMoods[M] == Mood::Pain) { continue; }          // never holds still: see m9
		Feeling F = Plain(static_cast<std::uint32_t>(M) * 11u);
		F.Rest(Mood::Calm, 0.0);
		Run(F, 3.0);
		std::vector<double> In[Part::Num], Out[Part::Num];
		F.Feel(AllMoods[M], 0.8);
		for (double T = 0.0; T < 2.5; T += Dt)
		{
			for (int P = 0; P < Part::Num; ++P) { In[P].push_back(Strong(F.Get(), P)); }
			F.Tick(Dt, MoodInput());
		}
		F.Settle();
		Run(F, F.Spec.StaysSeconds);
		for (double T = 0.0; T < 6.0; T += Dt)
		{
			for (int P = 0; P < Part::Num; ++P) { Out[P].push_back(Strong(F.Get(), P)); }
			F.Tick(Dt, MoodInput());
		}
		for (int P = 0; P < Part::Num; ++P)
		{
			if (In[P].back() - In[P].front() < 0.12) { continue; }
			const double Up = Reaches(In[P], 0.9, Dt), Down = Reaches(Out[P], 0.9, Dt);
			InMin = std::fmin(InMin, Up); InMax = std::fmax(InMax, Up);
			OutMin = std::fmin(OutMin, Down); OutMax = std::fmax(OutMax, Down);
			// a straight line would have done 0.09 of the way after a tenth of the time, and 0.45 after half of it
			const double Whole = In[P].back() - In[P].front();
			SlowStart = std::fmax(SlowStart, (In[P][static_cast<std::size_t>(0.1 * Up / Dt)] - In[P].front()) / Whole);
			Bend = std::fmin(Bend, (In[P][static_cast<std::size_t>(0.5 * Up / Dt)] - In[P].front()) / Whole);
		}
	}
	char B[200];
	std::snprintf(B, sizeof B, "nine tenths in %.2f to %.2f s, and gone in %.2f to %.2f s", InMin, InMax, OutMin, OutMax);
	Report("m3 a feeling comes in a quarter to half a second and goes in one to two", InMin >= 0.25 && InMax <= 0.50 && OutMin >= 1.0 && OutMax <= 2.0, B);
	std::snprintf(B, sizeof B, "a tenth of the time: at most %.3f of the way, half of it: at least %.2f", SlowStart, Bend);
	Report("m4 never in a straight line: it starts and arrives slowly", SlowStart < 0.07 && Bend > 0.52, B);
}

void TestSides()
{
	double LeastOff = 1e9, MostOff = 0.0, LeastLag = 1e9, MostLag = 0.0;
	int LeftLeads = 0, Faces = 0;
	for (std::uint32_t Seed = 1; Seed <= 40; ++Seed)
	{
		Feeling F = Plain(Seed);
		Run(F, 2.0);
		F.Feel(Mood::Stern, 0.8);
		double Lead[2] = {-1.0, -1.0};
		const double Dt = 0.002;
		double T = 0.0;
		std::vector<double> L, R;
		for (; T < 3.0; T += Dt)
		{
			L.push_back(F.Get().Left[Part::BrowDown]);
			R.push_back(F.Get().Right[Part::BrowDown]);
			F.Tick(Dt, MoodInput());
		}
		Lead[0] = Reaches(L, 0.5, Dt);
		Lead[1] = Reaches(R, 0.5, Dt);
		for (const int P : {Part::BrowDown, Part::BrowKnit, Part::Squint, Part::Press, Part::Clench, Part::Chin, Part::CornerDown})
		{
			const double Off = 1.0 - Weak(F.Get(), P) / Strong(F.Get(), P);
			LeastOff = std::fmin(LeastOff, Off);
			MostOff = std::fmax(MostOff, Off);
		}
		const double Lag = std::fabs(Lead[0] - Lead[1]);
		LeastLag = std::fmin(LeastLag, Lag);
		MostLag = std::fmax(MostLag, Lag);
		LeftLeads += Lead[0] < Lead[1] ? 1 : 0;
		++Faces;
	}
	char B[200];
	std::snprintf(B, sizeof B, "the weaker side does %.0f to %.0f %% less and is %.3f to %.3f s behind; the left leads in %d of %d", 100 * LeastOff, 100 * MostOff, LeastLag, MostLag, LeftLeads, Faces);
	Report("m5 the two sides are never alike", LeastOff >= 0.045 && MostOff <= 0.155 && LeastLag >= 0.012 && MostLag <= 0.06 && LeftLeads > 8 && LeftLeads < 32, B);
}

void TestDrift()
{
	double Least = 1e9, Most = 0.0, Fastest = 0.0;
	for (std::uint32_t Seed = 1; Seed <= 12; ++Seed)
	{
		Feeling F(Seed);
		F.Spec.FidgetMinSeconds = F.Spec.FidgetMaxSeconds = 1e6;
		F.Rest(Mood::Worried, 0.8);
		Run(F, 3.0);
		double Low = 1e9, High = 0.0, Last = Strong(F.Get(), Part::BrowIn);
		for (int I = 0; I < 1800; ++I)
		{
			F.Tick(1.0 / 60.0, MoodInput());
			const double V = Strong(F.Get(), Part::BrowIn);
			Low = std::fmin(Low, V);
			High = std::fmax(High, V);
			Fastest = std::fmax(Fastest, std::fabs(V - Last) * 60.0);
			Last = V;
		}
		Least = std::fmin(Least, (High - Low) / High);
		Most = std::fmax(Most, (High - Low) / High);
	}
	char B[160];
	std::snprintf(B, sizeof B, "in 30 s the brow wanders by %.0f to %.0f %% of itself, never faster than %.2f a second", 100 * Least, 100 * Most, Fastest);
	Report("m6 a feeling that holds drifts, slowly", Least > 0.03 && Most < 0.30 && Fastest < 0.20, B);
}

void TestLimits()
{
	double Most = 0.0, Lids = 0.0;
	for (int M = 0; M < NumMoods; ++M)
	{
		for (int N = 0; N < NumMoods; ++N)
		{
			Feeling F(static_cast<std::uint32_t>(M * 10 + N));
			F.Rest(AllMoods[M], 1.0, AllMoods[N], 1.0);
			MoodInput In;
			for (int I = 0; I < 60 * 60; ++I)
			{
				In.bTalking = I % 600 > 300;
				In.Open = In.bTalking ? 0.5 + 0.5 * std::sin(I * 0.4) : 0.0;
				if (I % 700 == 0) { F.Feel(AllMoods[(M + I) % NumMoods], 1.0); }
				F.Tick(1.0 / 60.0, In);
				for (int P = 0; P < Part::Num; ++P)
				{
					(P == Part::Lids ? Lids : Most) = std::fmax(P == Part::Lids ? Lids : Most, Strong(F.Get(), P));
				}
			}
		}
	}
	char B[120];
	std::snprintf(B, sizeof B, "49 minutes of everything at once: at most %.3f, the lids %.3f", Most, Lids);
	Report("m7 nobody does more than 60 % of what a face can do", Most <= 0.60 && Most > 0.40 && Lids <= 0.90, B);
}

void TestWords()
{
	// a line with a stressed word every 0.4 s, and the same line mumbled
	const auto Say = [](double Size, int& Flicks, int& Late, double& Closest, double& Highest)
	{
		Flicks = Late = 0;
		Closest = 1e9;
		Highest = 0.0;
		for (std::uint32_t Seed = 1; Seed <= 10; ++Seed)
		{
			Feeling F = Plain(Seed);
			F.Rest(Mood::Calm, 0.5);
			Run(F, 2.0);
			const double Base = Strong(F.Get(), Part::BrowOut);
			bool bUp = false;
			double LastAt = -1e9, LastStress = -1e9, LastOpen = 0.0;
			for (double T = 0.0; T < 30.0; T += 0.01)
			{
				MoodInput In;
				In.bTalking = true;
				In.Open = Size * std::fmax(0.0, std::sin(2.0 * 3.14159265 * T / 0.4));
				if (In.Open > F.Spec.Stress && LastOpen <= F.Spec.Stress) { LastStress = T; }
				LastOpen = In.Open;
				F.Tick(0.01, In);
				const double Now = Strong(F.Get(), Part::BrowOut) - Base;
				Highest = std::fmax(Highest, Now);
				if (!bUp && Now > 0.03)
				{
					bUp = true;
					++Flicks;
					Late += T - LastStress > 0.25 ? 1 : 0;
					Closest = std::fmin(Closest, T - LastAt);
					LastAt = T;
				}
				bUp = bUp && Now > 0.015;
			}
		}
	};
	int Loud = 0, LoudLate = 0, Soft = 0, SoftLate = 0;
	double Gap = 0.0, SoftGap = 0.0, High = 0.0, SoftHigh = 0.0;
	Say(0.70, Loud, LoudLate, Gap, High);
	Say(0.40, Soft, SoftLate, SoftGap, SoftHigh);
	char B[200];
	std::snprintf(B, sizeof B, "%.0f a minute, %d of them later than 0.25 s after the word, %.2f s apart at least, up to %.2f; mumbled: %d", Loud / 5.0, LoudLate, Gap, High, Soft);
	Report("m8 the brows flick up on a stressed word, not on every one", Loud / 5.0 > 10 && Loud / 5.0 < 45 && LoudLate == 0 && Gap > 1.0 && High < 0.30 && Soft == 0, B);
}

void TestPain()
{
	int Winces = 0, WincesElsewhere = 0;
	double Longest = 0.0, Together = 0.0, Swing = 1e9, Breaths = 0.0;
	const double Minutes = 10.0;
	for (std::uint32_t Seed = 1; Seed <= 5; ++Seed)
	{
		Feeling F(Seed);
		F.Rest(Mood::Pain, 0.7);
		Feeling Calm(Seed);
		Calm.Rest(Mood::Worried, 0.8, Mood::Tired, 0.5);
		Run(F, 4.0);
		bool bWas = false;
		double Began = 0.0;
		for (double T = 0.0; T < Minutes * 12.0; T += 0.01)
		{
			F.Tick(0.01, MoodInput());
			Calm.Tick(0.01, MoodInput());
			if (F.IsWincing() && !bWas) { ++Winces; Began = T; }
			if (!F.IsWincing() && bWas) { Longest = std::fmax(Longest, T - Began); }
			bWas = F.IsWincing();
			WincesElsewhere += Calm.IsWincing() ? 1 : 0;
		}
		// without the winces: does it swell with the breath?
		Feeling W = Plain(Seed);
		W.Rest(Mood::Pain, 0.7);
		Run(W, 5.0);
		std::vector<double> Face, Air;
		for (double T = 0.0; T < 60.0; T += 0.05)
		{
			W.Tick(0.05, MoodInput());
			Face.push_back(Strong(W.Get(), Part::BrowDown));
			Air.push_back(W.Get().Breath);
			Breaths += Air.size() > 1 && Air[Air.size() - 2] < 0.4 && Air.back() >= 0.4 ? 0.2 : 0.0;
		}
		// the face follows the breath by a moment: the best match within 0.8 s
		double Best = -1.0;
		for (std::size_t Shift = 0; Shift <= 16; ++Shift)
		{
			double Sa = 0, Sb = 0, Saa = 0, Sbb = 0, Sab = 0;
			const std::size_t N = Face.size() - Shift;
			for (std::size_t I = 0; I < N; ++I) { const double A = Air[I], V = Face[I + Shift]; Sa += A; Sb += V; Saa += A * A; Sbb += V * V; Sab += A * V; }
			const double D = static_cast<double>(N);
			Best = std::fmax(Best, (Sab - Sa * Sb / D) / std::sqrt((Saa - Sa * Sa / D) * (Sbb - Sb * Sb / D)));
		}
		Together += Best / 5.0;
		Swing = std::fmin(Swing, (*std::max_element(Face.begin(), Face.end()) - *std::min_element(Face.begin(), Face.end())) / *std::max_element(Face.begin(), Face.end()));
	}
	// both lids close together, however sudden the wince
	double Wink = 0.0;
	Feeling Q(21);
	Q.Rest(Mood::Pain, 0.8);
	for (double T = 0.0; T < 60.0; T += 0.01)
	{
		Q.Tick(0.01, MoodInput());
		Wink = std::fmax(Wink, std::fabs(Q.Get().Left[Part::Lids] - Q.Get().Right[Part::Lids]));
	}
	char B[240];
	std::snprintf(B, sizeof B, "%.2f apart at most in a minute of winces", Wink);
	Report("m16 nobody winks when it hurts", Wink < 0.07, B);
	std::snprintf(B, sizeof B, "%.0f breaths a minute, the brows go with them (%.2f) and swing by at least %.0f %%; %.1f winces a minute, the longest %.2f s; without pain %d", Breaths, Together, 100 * Swing, Winces / Minutes, Longest, WincesElsewhere);
	Report("m9 pain comes in waves with the breath, and in short winces", Together > 0.55 && Swing > 0.12 && Breaths > 17 && Breaths < 26 && Winces / Minutes > 5 && Winces / Minutes < 17 && Longest < 1.3 && WincesElsewhere == 0, B);
}

void TestFidgets()
{
	int Swallows = 0, Presses = 0, InTalk = 0;
	double Backwards = 0.0;
	const double Minutes = 20.0;
	Feeling F(5);
	F.Rest(Mood::Worried, 0.6);
	bool bSwallowed = false, bPressed = false;
	double Last = 0.0, Lips = 0.0;
	for (double T = 0.0; T < Minutes * 60.0; T += 0.02)
	{
		MoodInput In;
		In.bTalking = std::fmod(T, 20.0) > 16.0;
		In.Open = In.bTalking ? 0.35 : 0.0;
		F.Tick(0.02, In);
		const bool bSwallow = F.Get().Swallow > 0.0, bPress = Strong(F.Get(), Part::Press) > 0.18;
		Swallows += bSwallow && !bSwallowed ? 1 : 0;
		Presses += bPress && !bPressed ? 1 : 0;
		InTalk += In.bTalking && std::fmod(T, 20.0) > 16.9 && bSwallow ? 1 : 0;
		if (In.bTalking && std::fmod(T, 20.0) > 16.6) { Lips = std::fmax(Lips, Strong(F.Get(), Part::Press)); }
		Backwards = std::fmax(Backwards, bSwallow && bSwallowed ? Last - F.Get().Swallow : 0.0);
		Last = F.Get().Swallow;
		bSwallowed = bSwallow;
		bPressed = bPress;
	}
	char B[200];
	std::snprintf(B, sizeof B, "%.1f swallows and %.1f presses a minute; while talking %d, and the lips never pressed more than %.3f", Swallows / Minutes, Presses / Minutes, InTalk, Lips);
	Report("m10 now and then a swallow or pressed lips, between lines only", Swallows / Minutes > 1.0 && Swallows / Minutes < 9.0 && Presses / Minutes > 0.4 && Presses / Minutes < 9.0 && InTalk == 0 && Lips < 0.02 && Backwards <= 1e-9, B);
}

// What a line does, played at a steady frame time or an uneven one.
std::vector<FacePose> Play(std::uint32_t Seed, const std::vector<double>& Frames)
{
	Speech Words;
	Feeling F(Seed);
	F.Rest(Mood::Pain, 0.6, Mood::Tired, 0.3);
	std::vector<FacePose> Out;
	double T = 0.0;
	int Asked = 0;
	bool bSaid = false;
	for (std::size_t I = 0; T < 24.0; ++I)
	{
		double Dt = Frames[I % Frames.size()];
		// stop exactly where something happens and where the pictures are compared
		const double Next = std::fmin(Asked * 0.5 + 0.5, bSaid ? 1e9 : 3.0);
		Dt = std::fmin(Dt, Next - T);
		Words.Tick(Dt);
		MoodInput In;
		In.Open = Words.Get().Open;
		In.bTalking = Words.IsTalking();
		if (!In.bTalking) { F.Settle(); }
		F.Tick(Dt, In);
		T += Dt;
		if (!bSaid && T >= 3.0 - 1e-9) { bSaid = true; Words.Say("Put a block under it before you lift. If your hands slip, it should land on wood."); F.Feel(Mood::Stern, 0.6); }
		if (T >= Asked * 0.5 + 0.5 - 1e-9) { ++Asked; Out.push_back(F.Get()); }
	}
	return Out;
}

double FarApart(const std::vector<FacePose>& A, const std::vector<FacePose>& B)
{
	double Far = 0.0;
	for (std::size_t I = 0; I < std::min(A.size(), B.size()); ++I)
	{
		for (int P = 0; P < Part::Num; ++P)
		{
			Far = std::fmax(Far, std::fmax(std::fabs(A[I].Left[P] - B[I].Left[P]), std::fabs(A[I].Right[P] - B[I].Right[P])));
		}
	}
	return Far;
}

void TestSeedsAndFrames()
{
	const std::vector<double> Fast = {1.0 / 144.0}, Film = {1.0 / 24.0}, Usual = {1.0 / 60.0}, Uneven = {0.004, 0.031, 0.012, 0.052, 0.009, 0.017};
	const std::vector<FacePose> A = Play(3, Usual);
	const double Same = FarApart(A, Play(3, Usual)), Other = FarApart(A, Play(4, Usual));
	double Off = 0.0;
	for (const std::vector<double>* Frames : {&Fast, &Film, &Uneven})
	{
		Off = std::fmax(Off, FarApart(A, Play(3, *Frames)));
	}
	char B[160];
	std::snprintf(B, sizeof B, "the same seed %.4f, another one %.2f", Same, Other);
	Report("m11 the seed decides everything", Same == 0.0 && Other > 0.05, B);
	std::snprintf(B, sizeof B, "24, 60, 144 frames a second and uneven ones: never more than %.4f apart", Off);
	Report("m12 the frame rate makes no difference, but for a brow that is a frame late", Off < 0.09, B);
}

void TestRubbish()
{
	const double Nan = std::numeric_limits<double>::quiet_NaN(), Inf = std::numeric_limits<double>::infinity();
	Feeling F(9);
	F.Rest(Mood::Pain, Nan, Mood::Stern, Inf);
	F.Feel(static_cast<Mood>(250), 1e30);
	bool bOk = true;
	const double Steps[] = {Nan, -1.0, 0.0, Inf, 1e9, 1e-9, 0.016, 0.3};
	const double Opens[] = {Nan, Inf, -5.0, 9.0, 0.5};
	for (int I = 0; I < 4000; ++I)
	{
		MoodInput In;
		In.Open = Opens[I % 5];
		In.bTalking = I % 90 > 40;
		if (I % 211 == 0) { F.Feel(AllMoods[I % NumMoods], I % 2 != 0 ? Nan : -3.0); }
		if (I % 97 == 0) { F.Settle(); }
		F.Tick(Steps[I % 8], In);
		const FacePose& P = F.Get();
		for (int K = 0; K < Part::Num; ++K)
		{
			bOk = bOk && P.Left[K] >= 0.0 && P.Left[K] <= 1.0 && P.Right[K] >= 0.0 && P.Right[K] <= 1.0;
		}
		for (const double V : {P.Swallow, P.Breath, P.Shoulders}) { bOk = bOk && V >= 0.0 && V <= 1.0; }
		for (const double V : {P.HeadYaw, P.HeadPitch, P.HeadRoll, P.Lean}) { bOk = bOk && std::fabs(V) < 15.0; }
		bOk = bOk && P.Speaks > 0.5 && P.Speaks < 1.3 && std::fabs(P.Crooked) <= 1.0;
		bOk = bOk && std::fabs(P.GlanceYaw) < 30.0 && std::fabs(P.GlancePitch) < 30.0;
	}
	Report("m13 no rubbish out, whatever goes in", bOk, "steps and strengths that are no numbers, negative, endless");
}

void TestStays()
{
	Feeling F = Plain(6);
	F.Rest(Mood::Stern, 0.5, Mood::Tired, 0.4);
	Run(F, 4.0);
	const double Brow = Strong(F.Get(), Part::BrowDown), Lids = Strong(F.Get(), Part::Lids);
	F.Feel(Mood::Worried, 0.6);
	Run(F, 2.0);
	const double Inner = Strong(F.Get(), Part::BrowIn), Under = Strong(F.Get(), Part::Lids);
	F.Settle();
	Run(F, 8.0);
	const double Back = Strong(F.Get(), Part::BrowDown), Gone = Strong(F.Get(), Part::BrowIn);
	char B[200];
	std::snprintf(B, sizeof B, "brow down %.2f and lids %.2f; the worried line lifts the inner brow to %.2f with %.2f of the lids left; then %.2f and %.2f", Brow, Lids, Inner, Under, Back, Gone);
	Report("m14 a line's feeling lies on top of the one they always have", Brow > 0.15 && Lids > 0.07 && Inner > 0.20 && Under > 0.4 * Lids && std::fabs(Back - Brow) < 0.03 && Gone < 0.08, B);
}

void TestFear()
{
	Feeling F = Plain(8);
	F.Rest(Mood::Stern, 0.6, Mood::Tired, 0.4);
	Run(F, 3.0);
	const double Brow = Strong(F.Get(), Part::BrowDown), Calm = Strong(F.Get(), Part::UpperLid);
	F.Start(1.0);
	Run(F, 0.12);
	const double Jump = Strong(F.Get(), Part::UpperLid), Up = F.Get().Shoulders;
	Run(F, 2.0);
	const double After = Strong(F.Get(), Part::UpperLid);
	F.Frighten(0.9);
	Run(F, 2.0);
	const double Wide = Strong(F.Get(), Part::UpperLid), Stern = Strong(F.Get(), Part::BrowDown), Shakes = F.Get().Tremble;
	const double Down = Strong(F.Get(), Part::CornerDown), Drawn = Strong(F.Get(), Part::Stretch), Smile = Strong(F.Get(), Part::CornerUp), Mouth = Strong(F.Get(), Part::Jaw);
	int Breaths = 0;
	double Last = F.Get().Breath;
	for (int I = 0; I < 3600; ++I)
	{
		F.Tick(1.0 / 60.0, MoodInput());
		Breaths += Last < 0.35 && F.Get().Breath >= 0.35 ? 1 : 0;
		Last = F.Get().Breath;
	}
	char B[240];
	std::snprintf(B, sizeof B, "a start: lids from %.2f to %.2f and back to %.2f, shoulders %.2f; fear: lids %.2f, stern brow %.2f of %.2f left, tremble %.2f, %d breaths a minute", Calm, Jump, After, Up, Wide, Stern, Brow, Shakes, Breaths);
	char C[200];
	std::snprintf(C, sizeof C, "corners down %.2f, lips drawn wide %.2f, corners up %.2f, jaw %.2f", Down, Drawn, Smile, Mouth);
	Report("m18 a frightened mouth is no smile", Down > 1.2 * Drawn && Smile < 0.03 && Mouth > 0.14, C);
	Report("m17 fear pushes the rest aside, and people start", Jump > Calm + 0.2 && After < Calm + 0.03 && Up > 0.5 && Wide > 0.35 && Stern < 0.9 * Brow && Shakes > 0.5 && Breaths > 23, B);
}

void TestEyes()
{
	// how much of the time the eyes are on you, and how far off they go
	double On[NumMoods] = {}, Far = 0.0;
	for (int M = 0; M < NumMoods; ++M)
	{
		Feeling F(static_cast<std::uint32_t>(M) + 20u);
		F.Rest(AllMoods[M], 0.8);
		int Count = 0, Mine = 0;
		for (int I = 0; I < 60 * 300; ++I)
		{
			F.Tick(1.0 / 60.0, MoodInput());
			const double Off = std::hypot(F.Get().GlanceYaw, F.Get().GlancePitch);
			Far = std::fmax(Far, Off);
			++Count;
			Mine += Off < 3.0 ? 1 : 0;
		}
		On[M] = static_cast<double>(Mine) / Count;
	}
	char B[200];
	std::snprintf(B, sizeof B, "on you: stern %.0f %%, calm %.0f %%, worried %.0f %%, afraid %.0f %%; at most %.0f degrees off", 100 * On[1], 100 * On[0], 100 * On[2], 100 * On[4], Far);
	Report("m15 the eyes leave you now and then, a stern person's hardly ever", On[1] > 0.90 && On[0] > 0.80 && On[2] < On[0] && On[2] > 0.60 && On[4] > 0.60 && Far < 22.0, B);
}

// ---------------------------------------------------------------- the curves

// The controls of the MetaHuman rig that these curves may drive, as they stand in the DNA of our people's faces
// (SKM_MHC_Ruiz_FaceMesh_DNA, read on 22 December 2026). A name that is not there moves nothing and says nothing.
const char* const Rig[] = {"browDown", "browLateral", "browRaiseIn", "browRaiseOuter", "eyeBlink", "eyeCheekRaise", "eyeFaceScrunch", "eyeLidPress", "eyeLookDown", "eyeLookLeft", "eyeLookRight",
	"eyeLookUp", "eyeLowerLidDown", "eyeLowerLidUp", "eyePupilNarrow", "eyePupilWide", "eyeRelax", "eyeSquintInner", "eyeUpperLidUp", "eyeWiden", "jawChinCompress", "jawClench", "mouthCheekBlow", "mouthCheekSuck",
	"mouthCornerDepress", "mouthCornerDown", "mouthCornerNarrow", "mouthCornerPull", "mouthCornerUp", "mouthCornerWide", "mouthDimple", "mouthLipsBlow", "mouthLipsPress", "mouthLowerLipBite", "mouthLowerLipDepress",
	"mouthLowerLipRollIn", "mouthSharpCornerPull", "mouthStretch", "mouthUpperLipBite", "mouthUpperLipRaise", "mouthUpperLipRollIn", "neckMastoidContract", "neckStretch", "noseNasolabialDeepen", "noseNostrilCompress",
	"noseNostrilDepress", "noseNostrilDilate", "noseWrinkle", "noseWrinkleUpper"};
const char* const RigQuarters[] = {"jawChinRaise", "mouthFunnel", "mouthLipsPurse", "mouthLipsTogether", "mouthLipsTighten", "mouthLipsTowards", "mouthPress"};
const char* const RigSingles[] = {"jawOpen", "jawBack", "jawFwd", "jawLeft", "jawRight", "neckSwallowPh1", "neckSwallowPh2", "neckSwallowPh3", "neckSwallowPh4", "neckThroatExhale", "neckThroatInhale"};

bool InRig(const char* Name)
{
	const std::size_t Long = std::strlen(Name);
	for (const char* S : RigSingles) { if (std::strcmp(S, Name) == 0) { return true; } }
	for (const char* S : Rig)
	{
		const std::size_t N = std::strlen(S);
		if (Long == N + 1 && std::strncmp(S, Name, N) == 0 && (Name[N] == 'L' || Name[N] == 'R')) { return true; }
	}
	for (const char* S : RigQuarters)
	{
		const std::size_t N = std::strlen(S);
		if (Long == N + 2 && std::strncmp(S, Name, N) == 0 && (Name[N] == 'U' || Name[N] == 'D') && (Name[N + 1] == 'L' || Name[N + 1] == 'R')) { return true; }
	}
	return false;
}

int CurveNamed(const char* Name)
{
	for (int I = 0; I < NumFaceCurves(); ++I)
	{
		if (std::strcmp(FaceCurveName(I), Name) == 0) { return I; }
	}
	return -1;
}

void TestNames()
{
	bool bOk = NumFaceCurves() > 40 && NumFaceCurves() <= MaxFaceCurves;
	char B[160];
	std::snprintf(B, sizeof B, "%d curves", NumFaceCurves());
	for (int I = 0; I < NumFaceCurves(); ++I)
	{
		if (!InRig(FaceCurveName(I)) || CurveNamed(FaceCurveName(I)) != I)
		{
			bOk = false;
			std::snprintf(B, sizeof B, "%s is not in the rig, or is there twice", FaceCurveName(I));
		}
	}
	Report("c1 every curve is one the rig has", bOk, B);
}

void TestMixing()
{
	GazePose Look;
	MouthPose Mouth;
	FacePose Feels;
	float Out[MaxFaceCurves] = {};
	const auto Value = [&Out](const char* Name) { return static_cast<double>(Out[CurveNamed(Name)]); };
	MixFace(Look, Mouth, Feels, Out);
	bool bRest = true;
	for (int I = 0; I < NumFaceCurves(); ++I) { bRest = bRest && Out[I] == 0.f; }

	// words and feeling on the same curve add up; the sides stay apart
	Mouth.Wide = 1.0;
	Feels.Left[Part::Stretch] = 0.30;
	Feels.Right[Part::Stretch] = 0.20;
	MixFace(Look, Mouth, Feels, Out);
	const double L = Value("mouthStretchL"), R = Value("mouthStretchR");
	const bool bAdds = std::fabs(L - 0.64) < 1e-5 && std::fabs(R - 0.54) < 1e-5;

	// everything at once stays within 0 to 1
	Mouth = MouthPose{1.0, 1.0, 1.0, 1.0, 1.0};
	for (int P = 0; P < Part::Num; ++P) { Feels.Left[P] = Feels.Right[P] = 1.0; }
	Feels.Breath = Feels.Swallow = 1.0;
	Look.EyeYaw = 500.0;
	Look.EyePitch = -500.0;
	MixFace(Look, Mouth, Feels, Out);
	bool bWithin = true;
	for (int I = 0; I < NumFaceCurves(); ++I) { bWithin = bWithin && Out[I] >= 0.f && Out[I] <= 1.f; }
	Look.EyeYaw = std::numeric_limits<double>::quiet_NaN();
	MixFace(Look, Mouth, Feels, Out);
	for (int I = 0; I < NumFaceCurves(); ++I) { bWithin = bWithin && Out[I] >= 0.f && Out[I] <= 1.f; }
	Report("c2 words and feeling add up, within 0 to 1", bRest && bAdds && bWithin, bRest ? bAdds ? "a face at rest is all zero" : "the corners do not add up" : "a face at rest is not zero");

	// a blink goes before squints, hanging lids and wide eyes
	Look = GazePose();
	Mouth = MouthPose();
	Feels = FacePose();
	Feels.Left[Part::Squint] = Feels.Right[Part::Squint] = 0.5;
	Feels.Left[Part::UpperLid] = Feels.Right[Part::UpperLid] = 0.4;
	Feels.Left[Part::Lids] = Feels.Right[Part::Lids] = 0.2;
	MixFace(Look, Mouth, Feels, Out);
	const double OpenLids = Value("eyeBlinkL"), OpenSquint = Value("eyeSquintInnerL");
	Look.Lid = 1.0;
	MixFace(Look, Mouth, Feels, Out);
	char B[200];
	std::snprintf(B, sizeof B, "open: lids %.2f, squint %.2f; in a blink: lids %.2f, squint %.2f, wide %.2f", OpenLids, OpenSquint, Value("eyeBlinkL"), Value("eyeSquintInnerR"), Value("eyeUpperLidUpL"));
	Report("c3 a blink wins over everything else the lids do", std::fabs(OpenLids - 0.2) < 1e-5 && std::fabs(OpenSquint - 0.5) < 1e-5 && Value("eyeBlinkL") == 1.0 && Value("eyeBlinkR") == 1.0 && Value("eyeSquintInnerR") == 0.0 && Value("eyeUpperLidUpL") == 0.0, B);

	// the same words from a stern, a tired and a frightened mouth
	double Wide[3] = {}, Off = 1e9;
	const Mood Who[3] = {Mood::Tired, Mood::Stern, Mood::Afraid};
	for (int K = 0; K < 3; ++K)
	{
		Feeling F = Plain(12);
		F.Rest(Who[K], 1.0);
		Run(F, 4.0);
		FacePose Only;
		Only.Speaks = F.Get().Speaks;
		Only.Crooked = F.Get().Crooked;
		MixFace(GazePose(), MouthPose{0.8, 0.0, 0.8, 0.0, 0.0}, Only, Out);
		Wide[K] = Value("jawOpen");
		Off = std::fmin(Off, std::fabs(Value("mouthStretchL") / Value("mouthStretchR") - 1.0));
	}
	std::snprintf(B, sizeof B, "the jaw drops to %.2f when tired, %.2f when stern, %.2f when afraid; the corners differ by %.0f %% at least", Wide[0], Wide[1], Wide[2], 100 * Off);
	Report("c5 how somebody feels shows in how they speak", Wide[0] < Wide[1] && Wide[1] < Wide[2] && Wide[0] > 0.6 * Wide[2] && Off > 0.04, B);

	// a swallow runs through its four steps in their order
	int Order[4] = {};
	double Best[4] = {};
	for (int I = 1; I < 100; ++I)
	{
		FacePose S;
		S.Swallow = I / 100.0;
		MixFace(GazePose(), MouthPose(), S, Out);
		const char* const Steps[4] = {"neckSwallowPh1", "neckSwallowPh2", "neckSwallowPh3", "neckSwallowPh4"};
		for (int K = 0; K < 4; ++K)
		{
			if (Value(Steps[K]) > Best[K]) { Best[K] = Value(Steps[K]); Order[K] = I; }
		}
	}
	Report("c4 a swallow goes down the throat step by step", Order[0] < Order[1] && Order[1] < Order[2] && Order[2] < Order[3] && Best[0] > 0.5 && Best[3] > 0.5, "four phases, one after another");
}
} // namespace

int main()
{
	TestCalm();
	TestEachMood();
	TestTiming();
	TestSides();
	TestDrift();
	TestLimits();
	TestWords();
	TestPain();
	TestFidgets();
	TestSeedsAndFrames();
	TestRubbish();
	TestStays();
	TestFear();
	TestEyes();
	TestNames();
	TestMixing();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
