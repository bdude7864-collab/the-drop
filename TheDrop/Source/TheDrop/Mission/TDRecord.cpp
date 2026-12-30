// THE DROP - see TDRecord.h.
#include "Mission/TDRecord.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace TD { namespace Record {

namespace
{
	double ClampRecord(double X, double A, double B) { return X < A ? A : X > B ? B : X; }

	// four wide, six high, one row of dots a line, the leftmost dot the highest bit
	struct Sign { char C; unsigned char Rows[5]; };
	const Sign Signs[] = {
		{'0', {6, 9, 9, 9, 6}}, {'1', {2, 6, 2, 2, 7}}, {'2', {14, 1, 6, 8, 15}}, {'3', {14, 1, 6, 1, 14}}, {'4', {9, 9, 15, 1, 1}}, {'5', {15, 8, 14, 1, 14}}, {'6', {6, 8, 14, 9, 6}}, {'7', {15, 1, 2, 4, 4}}, {'8', {6, 9, 6, 9, 6}},
		{'9', {6, 9, 7, 1, 6}}, {'A', {6, 9, 15, 9, 9}}, {'B', {14, 9, 14, 9, 14}}, {'C', {7, 8, 8, 8, 7}}, {'D', {14, 9, 9, 9, 14}}, {'E', {15, 8, 14, 8, 15}}, {'F', {15, 8, 14, 8, 8}}, {'G', {7, 8, 11, 9, 7}}, {'H', {9, 9, 15, 9, 9}},
		{'I', {7, 2, 2, 2, 7}}, {'K', {9, 10, 12, 10, 9}}, {'L', {8, 8, 8, 8, 15}}, {'M', {9, 15, 15, 9, 9}}, {'N', {9, 13, 15, 11, 9}}, {'O', {6, 9, 9, 9, 6}}, {'P', {14, 9, 14, 8, 8}}, {'R', {14, 9, 14, 10, 9}}, {'S', {7, 8, 6, 1, 14}},
		{'T', {7, 2, 2, 2, 2}}, {'U', {9, 9, 9, 9, 6}}, {'V', {9, 9, 9, 6, 6}}, {'W', {9, 9, 15, 15, 9}}, {'X', {9, 9, 6, 9, 9}}, {'Y', {9, 9, 7, 1, 6}}, {'.', {0, 0, 0, 0, 4}}, {'-', {0, 0, 14, 0, 0}}, {'+', {0, 4, 14, 4, 0}}, {':', {0, 4, 0, 4, 0}},
		{'/', {1, 2, 4, 8, 8}}};
}

constexpr double Reader::Windows[4];

double Now(const Story& S) { return S.HurryFrom + S.HurryDays + S.SinceDays; }

int Points(const Story& S, double Day) { return static_cast<int>(std::floor(ClampRecord(Day, 0.0, Now(S)) / Every + 1.0e-6)); }

bool Stands(const Story& S, double Day)
{
	if (Day < 0.0) { return false; }
	const double Fell = S.HurryFrom + S.HurryDays;
	if (Day >= S.HurryFrom) { return Day >= Fell; }
	const double Round = (S.RunsH + S.StandsH) / 24.0;
	return std::fmod(Day, Round) >= S.RunsH / 24.0;
}

double Level(const Story& S, double Day)
{
	Day = ClampRecord(Day, 0.0, Now(S));
	const double Fell = S.HurryFrom + S.HurryDays, Round = (S.RunsH + S.StandsH) / 24.0, Runs = S.RunsH / 24.0, ADay = S.FallPerWeek / 7.0;
	const double Calm = std::min(Day, S.HurryFrom), Rounds = std::floor(Calm / Round);
	double H = -ADay * (Rounds * Runs + std::min(Calm - Rounds * Round, Runs));
	if (Day > S.HurryFrom) { H -= ADay * S.HurryTimes * (std::min(Day, Fell) - S.HurryFrom); }
	if (Day < Fell) { return H; }
	// a street: it goes up at once, slops about for some hours, and stays there
	const double Hours = (Day - Fell) * 24.0;
	H += S.JumpM * (1.0 + 0.55 * std::exp(-Hours / 2.5) * std::cos(5.1 * Hours));
	// each time he tries them it takes a finger's breadth, and it does not come back
	for (const double Ago : S.Tries) { if (Day >= Now(S) - Ago) { H -= 0.012; } }
	if (Day >= Now(S) - 0.5 * Every) { H += S.LastUpM; }
	return H;
}

double Steep(const Story& S, double Day)
{
	const double A = std::max(0.0, Day - 1.0), B = std::min(Now(S), Day + 1.0);
	return B - A > 1.0e-6 ? (Level(S, A) - Level(S, B)) / (B - A) * 7.0 : 0.0;
}

// ------------------------------------------------------------------ the dots
void Glass::Put(int X, int Y, bool bOn) { if (X >= 0 && Y >= 0 && X < Wide && Y < High) { Dots[static_cast<std::size_t>(Y * Wide + X)] = bOn; } }
bool Glass::Is(int X, int Y) const { return X >= 0 && Y >= 0 && X < Wide && Y < High && Dots[static_cast<std::size_t>(Y * Wide + X)]; }
int Glass::Count() const { return static_cast<int>(std::count(Dots.begin(), Dots.end(), true)); }

void Glass::Line(int X0, int Y0, int X1, int Y1)
{
	const int N = std::max(1, std::max(std::abs(X1 - X0), std::abs(Y1 - Y0)));
	for (int I = 0; I <= N; ++I) { Put(X0 + (X1 - X0) * I / N, Y0 + (Y1 - Y0) * I / N); }
}

void Glass::Text(int X, int Y, const std::string& Says)
{
	for (const char C : Says)
	{
		for (const Sign& G : Signs)
		{
			if (G.C != C) { continue; }
			for (int R = 0; R < 5; ++R) { for (int K = 0; K < 4; ++K) { if ((G.Rows[R] >> (3 - K)) & 1) { Put(X + K, Y + R); } } }
		}
		X += 5;
	}
}

// ------------------------------------------------------------------ the box
Reader::Reader(const Story& InStory) : S(InStory), Day(Now(InStory)) {}

void Reader::Turn(double Dt, double Wheel)
{
	const double W = ClampRecord(Wheel, -1.0, 1.0);
	if (std::fabs(W) < 0.05) { Speed = 0.0; return; }
	// a glass a second at first a tenth of that
	Speed = std::min(1.0, Speed + Dt / 1.6);
	Day = ClampRecord(Day + W * Dt * Shows() * (0.06 + 0.40 * Speed * Speed), 0.0, Now(S));
}

void Reader::Zoom(int By) { Window = static_cast<int>(ClampRecord(Window + By, 0, 3)); }

bool Reader::Press()
{
	if (bFound) { return true; }
	// within a day of where the last step should have been and was not, or of where it gets steep
	const double Round = (S.RunsH + S.StandsH) / 24.0, Missed = std::floor(S.HurryFrom / Round) * Round + S.RunsH / 24.0;
	bFound = std::fabs(Day - S.HurryFrom) < 1.0 || (Missed > S.HurryFrom && std::fabs(Day - Missed) < 0.7);
	if (!bFound) { ++Wrong; }
	return bFound;
}

void Reader::Show(Glass& G) const
{
	G.Clear();
	constexpr int Top = 9, Foot = Glass::High - 9;
	const double Span = Shows(), End = Now(S), From = ClampRecord(Day - 0.5 * Span, 0.0, std::max(0.0, End - Span)), PerDot = Span / Glass::Wide;
	double Hi = -1.0e9, Lo = 1.0e9;
	for (int X = 0; X < Glass::Wide; ++X) { const double L = Level(S, From + PerDot * (X + 0.5)); Hi = std::max(Hi, L); Lo = std::min(Lo, L); }
	const double Room = std::max(Hi - Lo, 0.10);
	const auto Y = [&](double L) { return Foot - 2 - static_cast<int>(std::lround((L - Lo) / Room * (Foot - Top - 4))); };
	int Was = Y(Level(S, From + 0.5 * PerDot));
	for (int X = 0; X < Glass::Wide; ++X) { const int Here = Y(Level(S, From + PerDot * (X + 0.5))); G.Line(std::max(0, X - 1), Was, X, Here); Was = Here; }
	for (int X = 0; X < Glass::Wide; X += 2) { G.Put(X, Top - 1); G.Put(X, Foot + 1); }
	const int Mark = static_cast<int>(ClampRecord(std::floor((Day - From) / PerDot), 0.0, Glass::Wide - 1.0));
	for (int R = Top; R <= Foot; R += 3) { G.Put(Mark, R); }
	char Line[48];
	std::snprintf(Line, sizeof(Line), "DAY %.1f", Day);
	G.Text(1, 1, Line);
	std::snprintf(Line, sizeof(Line), "%+.2f M", Level(S, Day));
	G.Text(Glass::Wide - 5 * static_cast<int>(std::string(Line).size()) - 1, 1, Line);
	std::snprintf(Line, sizeof(Line), "%.2f M/WEEK", Steep(S, Day));
	G.Text(1, Glass::High - 6, Line);
	std::snprintf(Line, sizeof(Line), "%d", Points(S, Day));
	G.Text(Glass::Wide - 5 * static_cast<int>(std::string(Line).size()) - 1, Glass::High - 6, Line);
}

} }
