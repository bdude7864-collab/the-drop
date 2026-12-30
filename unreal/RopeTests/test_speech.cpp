// THE DROP - how the mouth moves while somebody says a line: sounds from spelling, timing, pauses, limits.
#include "../Source/TheDrop/Cast/TDSpeech.h"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>
#include <limits>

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

struct Sound
{
	bool bVowel;
	double V[5];
	double Size = 1.0;
};

Sound Vow(double O, double R, double W) { return Sound{true, {O, R, W, 0, 0}, 1.0}; }
Sound Con(double O, double R, double W, double S = 0, double B = 0) { return Sound{false, {O, R, W, S, B}, 1.0}; }
Sound Weak(Sound S) { S.Size = 0.70; return S; }

const Sound A = Vow(.75, 0, .15), E = Vow(.40, 0, .45), I = Vow(.30, 0, .60), O = Vow(.60, .55, 0), EE = Vow(.25, 0, .85), OO = Vow(.30, .90, 0), AI = Vow(.55, 0, .45), OA = Vow(.55, .70, 0), AU = Vow(.70, .35, 0);
const Sound M = Con(0, 0, 0, 1), F = Con(.10, 0, 0, 0, 1), W = Con(.15, .85, 0), R = Con(.20, .45, 0), SH = Con(.20, .60, 0), S = Con(.10, 0, .50), L = Con(.25, 0, .20), K = Con(.30, 0, .10);

double Far(const MouthPose& P, const double* V, double Size)
{
	const double D[5] = {P.Open - V[0] * Size, P.Round - V[1] * Size, P.Wide - V[2] * Size, P.Shut - V[3], P.Bite - V[4]};
	double Worst = 0;
	for (double X : D) { Worst = std::fmax(Worst, std::fabs(X)); }
	return Worst;
}

double Size(const MouthPose& P) { return std::fmax(std::fmax(P.Open, P.Round), std::fmax(P.Wide, std::fmax(P.Shut, P.Bite))); }

// Gap < 0 stands for a space, or a pause of that many seconds, between two words.
struct Word { std::initializer_list<Sound> Sounds; double PauseBefore; };

// Says the line and compares length and every middle with what it should be.
bool Says(const char* Text, std::initializer_list<Word> Words, char* Why, std::size_t N)
{
	const SpeechSpec Spec;
	double T = 0;
	Speech X;
	X.Say(Text);
	double Now = 0;
	int Index = 0;
	for (const Word& Wd : Words)
	{
		T += Wd.PauseBefore;
		for (const Sound& Sd : Wd.Sounds)
		{
			const double Len = Sd.bVowel ? Spec.VowelSeconds : Spec.ConsonantSeconds;
			const double Mid = T + Len / 2;
			X.Tick(Mid - Now);
			Now = Mid;
			const double Off = Far(X.Get(), Sd.V, Sd.Size);
			if (Off > 1e-6)
			{
				std::snprintf(Why, N, "\"%s\": sound %d is off by %.3f (Open %.2f Round %.2f Wide %.2f Shut %.2f Bite %.2f)", Text, Index, Off, X.Get().Open, X.Get().Round, X.Get().Wide, X.Get().Shut, X.Get().Bite);
				return false;
			}
			T += Len;
			++Index;
		}
	}
	if (std::fabs(X.GetSeconds() - T) > 1e-9)
	{
		std::snprintf(Why, N, "\"%s\" takes %.4f s, should be %.4f", Text, X.GetSeconds(), T);
		return false;
	}
	std::snprintf(Why, N, "\"%s\" %d sounds, %.3f s", Text, Index, T);
	return true;
}

struct Case { const char* Text; std::initializer_list<Word> Words; };

void All(const char* Name, std::initializer_list<Case> Cases)
{
	char Why[300] = "";
	bool bOk = true;
	for (const Case& C : Cases)
	{
		if (!Says(C.Text, C.Words, Why, sizeof Why)) { bOk = false; break; }
	}
	Report(Name, bOk, Why);
}

void TestNothing()
{
	bool bOk = true;
	for (const char* T : {static_cast<const char*>(nullptr), "", "   ", "...", "[Back away]", "?! - ,", "\xE2\x80\xA6", "[never closed, all of it"})
	{
		Speech X;
		X.Say(T);
		bOk = bOk && !X.IsTalking() && X.GetSeconds() == 0.0;
		X.Tick(0.05);
		bOk = bOk && Size(X.Get()) == 0.0;
	}
	Report("s1 nothing to say, nothing moves", bOk, "null, empty, dots, stage directions");
}

void TestTimes()
{
	Speech X;
	const auto Len = [&X](const char* T) { X.Say(T); return X.GetSeconds(); };
	const double G = 0.065 + 0.130, On = 0.130 + 0.065;
	struct { const char* T; double Gap; } C[] = {{"go on", .045}, {"go, on", .28}, {"go. on", .55}, {"go ... on", .55}, {"go, - on", .28}, {"go! , on", .55}, {"go-on", .045}, {"go - on", .28}, {"go \xE2\x80\x93 on", .28}, {"go\xE2\x80\x94on", .28}, {"go\xE2\x80\xA6 on", .55}, {"go\n\"on\"", .045}, {"go [nods] on", .045}, {"- go on!", .045}, {"...go on, ", .045}, {"go: on;", .28}};
	bool bOk = true;
	char B[200] = "16 lines";
	for (const auto& Q : C)
	{
		const double Got = Len(Q.T);
		if (std::fabs(Got - (G + On + Q.Gap)) > 1e-9)
		{
			std::snprintf(B, sizeof B, "\"%s\" takes %.4f s, should be %.4f", Q.T, Got, G + On + Q.Gap);
			bOk = false;
			break;
		}
	}
	Report("s7 spaces, commas, stops and dashes take their time", bOk, B);
}

void TestPause()
{
	Speech X;
	X.Say("go. on");
	const double End = 0.195, Next = 0.195 + 0.55;
	double Now = 0, Worst = 0;
	bool bMoving = false;
	for (double T = 0.001; T < X.GetSeconds(); T += 0.001)
	{
		X.Tick(T - Now);
		Now = T;
		if (T >= End + 0.0901 && T <= Next - 0.0901) { Worst = std::fmax(Worst, Size(X.Get())); }
		if (T > End && T < End + 0.08) { bMoving = bMoving || Size(X.Get()) > 0.05; }
	}
	Speech Y;
	Y.Say("go, on");   // 0.28 s: at rest between 0.09 after and 0.09 before
	Y.Tick(0.195 + 0.14);
	const double Middle = Size(Y.Get());
	Speech Z;
	Z.Spec.CommaSeconds = 0.10;   // shorter than twice the settling: at rest only in the middle
	Z.Say("go, on");
	Z.Tick(0.195 + 0.05);
	const double Short = Size(Z.Get());
	Z.Tick(0.02);
	const double After = Size(Z.Get());
	char B[200];
	std::snprintf(B, sizeof B, "in the stop at most %.4f, in the comma %.4f, in a short pause %.4f then %.3f", Worst, Middle, Short, After);
	Report("s8 the mouth rests in a pause and closes softly", Worst < 1e-9 && bMoving && Middle < 1e-9 && Short < 1e-9 && After > 1e-3, B);
}

void TestStretch()
{
	const char* T = "Hold on to the rope, Eli.";
	Speech X;
	X.Say(T);
	const double Own = X.GetSeconds();
	const double Ask[] = {Own * 1.2, Own * 10, Own * 0.1, 0.0, -3.0, std::numeric_limits<double>::quiet_NaN(), std::numeric_limits<double>::infinity()};
	const double Want[] = {Own * 1.2, Own * 1.6, Own * 0.6, Own, Own, Own, Own};
	bool bOk = Own > 1.0;
	for (int Q = 0; Q < 7; ++Q)
	{
		X.Say(T, Ask[Q]);
		bOk = bOk && std::fabs(X.GetSeconds() - Want[Q]) < 1e-9;
	}
	Speech P, Q;
	P.Say(T);
	Q.Say(T, Own * 1.5);
	double Worst = 0;
	for (int N = 1; N < 60; ++N)
	{
		P.Tick(Own / 60);
		Q.Tick(Own * 1.5 / 60);
		const double V[5] = {P.Get().Open, P.Get().Round, P.Get().Wide, P.Get().Shut, P.Get().Bite};
		Worst = std::fmax(Worst, Far(Q.Get(), V, 1.0));
	}
	char B[160];
	std::snprintf(B, sizeof B, "own length %.2f s; stretched, the same movement within %.5f", Own, Worst);
	Report("s9 a line lasts as long as asked, within reason", bOk && Worst < 1e-6, B);
}

void TestTicks()
{
	const char* T = "Three still missing. Hollis, five C. Stop at every floor, call out, then listen!";
	Speech Slow, Quick;
	Slow.Say(T);
	Quick.Say(T);
	double Worst = 0, Jump = 0;
	MouthPose Was;
	bool bTalks = Slow.IsTalking();
	const double Len = Slow.GetSeconds();
	const int Ms = static_cast<int>(Len * 1000.0) - 1;
	for (int N = 1; N <= Ms; ++N)
	{
		Quick.Tick(0.001);
		if (N % 32 == 0)
		{
			Slow.Tick(0.032);
			const double V[5] = {Quick.Get().Open, Quick.Get().Round, Quick.Get().Wide, Quick.Get().Shut, Quick.Get().Bite};
			Worst = std::fmax(Worst, Far(Slow.Get(), V, 1.0));
		}
		const double V[5] = {Was.Open, Was.Round, Was.Wide, Was.Shut, Was.Bite};
		Jump = std::fmax(Jump, Far(Quick.Get(), V, 1.0));
		Was = Quick.Get();
		bTalks = bTalks && Quick.IsTalking();
	}
	const MouthPose Before = Quick.Get();
	for (double Bad : {0.0, -1.0, std::numeric_limits<double>::quiet_NaN(), std::numeric_limits<double>::infinity(), -std::numeric_limits<double>::infinity()}) { Quick.Tick(Bad); }
	const bool bSame = std::memcmp(&Before, &Quick.Get(), sizeof(MouthPose)) == 0 && Quick.IsTalking();
	Quick.Tick(0.01);
	const bool bOver = !Quick.IsTalking() && Size(Quick.Get()) == 0.0;
	Quick.Tick(1e9);
	char B[220];
	std::snprintf(B, sizeof B, "%.2f s; 31 or 1000 a second differ by %.6f; largest step in a millisecond %.3f; bad steps change nothing %d; over %d", Len, Worst, Jump, bSame, bOver);
	Report("s10 the frame rate makes no difference, no jumps, a clean end", bTalks && Worst < 1e-6 && Jump < 0.045 && bSame && bOver && !Quick.IsTalking(), B);
}

void TestStop()
{
	Speech X;
	X.Say("mama");
	X.Tick(0.13);
	const double Open = X.Get().Open;
	X.Stop();
	const bool bQuiet = !X.IsTalking() && X.GetSeconds() == 0.0 && std::fabs(X.Get().Open - Open) < 1e-9;
	X.Tick(0.045);
	const double Half = X.Get().Open;
	X.Tick(0.046);
	const double Rest = Size(X.Get());
	X.Stop();
	X.Tick(0.01);
	X.Say("mama");
	const bool bAgain = X.IsTalking() && std::fabs(X.GetSeconds() - 0.39) < 1e-9;
	X.Tick(0.13);
	char B[160];
	std::snprintf(B, sizeof B, "open %.2f, half way %.2f, then %.4f; again %d", Open, Half, Rest, bAgain);
	Report("s11 broken off, the mouth closes; the next line starts anew", bQuiet && Half > 0.3 * Open && Half < 0.7 * Open && Rest < 1e-9 && bAgain && std::fabs(X.Get().Open - 0.75) < 1e-6, B);
}

void TestFuzz()
{
	std::uint32_t Seed = 77;
	const auto Rand = [&Seed]() { Seed ^= Seed << 13; Seed ^= Seed >> 17; Seed ^= Seed << 5; return Seed; };
	bool bOk = true;
	for (int N = 0; N < 3000 && bOk; ++N)
	{
		const std::size_t Len = Rand() % (N % 50 == 0 ? 4000 : 90);
		char* T = static_cast<char*>(std::malloc(Len + 1));   // the exact size: reading past the zero is caught
		static const char Some[] = "aeiouymbpfvthshqu.,- '[]7\xE2\x80\x99\xC3\xA9\xC5";
		for (std::size_t Q = 0; Q < Len; ++Q)
		{
			const char C = Rand() % 3 == 0 ? static_cast<char>(Rand() & 255) : Some[Rand() % (sizeof Some - 1)];
			T[Q] = C == 0 ? 'a' : C;
		}
		T[Len] = 0;
		Speech X;
		X.Say(T, Rand() % 4 == 0 ? (Rand() % 100) * 0.1 : 0.0);
		std::free(T);
		bOk = bOk && std::isfinite(X.GetSeconds()) && X.GetSeconds() >= 0.0 && X.GetSeconds() <= 640 * 0.55 * 1.6;
		for (int Q = 0; Q < 40; ++Q)
		{
			X.Tick((Rand() % 1000) * 0.0004);
			const MouthPose& P = X.Get();
			for (double V : {P.Open, P.Round, P.Wide, P.Shut, P.Bite}) { bOk = bOk && std::isfinite(V) && V >= 0.0 && V <= 1.0; }
		}
	}
	static char Long[20001];
	for (int Q = 0; Q < 20000; ++Q) { Long[Q] = Q % 2 == 0 ? 'b' : 'a'; }
	Speech X;
	X.Say(Long);
	const double Most = 320 * 0.195;
	char B[160];
	std::snprintf(B, sizeof B, "3000 lines of rubbish; a word of 20000 letters takes %.2f s (640 sounds: %.2f)", X.GetSeconds(), Most);
	Report("s12 any bytes at all, and never more than 640 sounds", bOk && std::fabs(X.GetSeconds() - Most) < 1e-6, B);
}
} // namespace

int main()
{
	const double Sp = 0.045;
	TestNothing();
	All("s2 letters and stress", {{"mama", {{{M, A, M, Weak(A)}, 0}}}, {"Go on", {{{K, O}, 0}, {{O, L}, Sp}}}, {"RIVER", {{{R, I, F, Weak(E), R}, 0}}}, {"sun", {{{S, Vow(.35, .60, 0), L}, 0}}}});
	All("s3 two letters, one sound", {{"ship", {{{SH, I, M}, 0}}}, {"quick", {{{W, I, K}, 0}}}, {"thing", {{{L, I, K}, 0}}}, {"check", {{{SH, E, K}, 0}}}, {"graph", {{{K, R, A, F}, 0}}}, {"what", {{{W, A, L}, 0}}}, {"tree", {{{L, R, EE}, 0}}}, {"boat", {{{M, OA, L}, 0}}}, {"rain", {{{R, AI, L}, 0}}}, {"haul", {{{K, AU, L}, 0}}}, {"book", {{{M, OO, K}, 0}}}, {"queue", {{{W, OO}, 0}}}, {"lion", {{{L, I, L}, 0}}}});
	All("s4 the silent e", {{"late", {{{L, A, L}, 0}}}, {"stone", {{{S, L, O, L}, 0}}}, {"the", {{{L, E}, 0}}}, {"phone", {{{F, O, L}, 0}}}, {"rope", {{{R, O, M}, 0}}}, {"edge", {{{E, L, K}, 0}}}, {"tie", {{{L, EE}, 0}}}, {"me be", {{{M, E}, 0}, {{M, E}, Sp}}}});
	All("s5 double consonants, y", {{"letter", {{{L, E, L, Weak(E), R}, 0}}}, {"boss", {{{M, O, S}, 0}}}, {"yes", {{{K, E, S}, 0}}}, {"my", {{{M, I}, 0}}}, {"day", {{{L, AI}, 0}}}, {"hurry", {{{K, Vow(.35, .60, 0), R, Weak(I)}, 0}}}, {"eye", {{{EE}, 0}}}});
	All("s6 apostrophes, accents, digits", {{"don't", {{{L, O, L, L}, 0}}}, {"don\xE2\x80\x99t", {{{L, O, L, L}, 0}}}, {"na\xC3\xAFve", {{{L, AI, F}, 0}}}, {"\xC5\x81\xC3\xB3" "dz", {{{L, O, L, S}, 0}}}, {"2", {{{L, OO}, 0}}}, {"10", {{{W, Vow(.35, .60, 0), L}, 0}, {{O, K}, Sp}}}, {"7", {{{S, E, F, Weak(E), L}, 0}}}, {"2A", {{{L, OO}, 0}, {{A}, Sp}}}, {"CO2", {{{S, O}, 0}, {{L, OO}, Sp}}}, {"9", {{{L, I, L}, 0}}}});
	TestTimes();
	TestPause();
	TestStretch();
	TestTicks();
	TestStop();
	TestFuzz();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
