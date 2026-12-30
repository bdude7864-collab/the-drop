// THE DROP - eighteen months of a falling lake, and the box one reads them on, without the engine.
#include "Mission/TDRecord.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>

using namespace TD::Record;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }
	void Print(const Glass& G) { for (int Y = 0; Y < Glass::High; Y += 2) { char L[Glass::Wide + 1]; for (int X = 0; X < Glass::Wide; ++X) { L[X] = G.Is(X, Y) ? (G.Is(X, Y + 1) ? ':' : '\'') : G.Is(X, Y + 1) ? '.' : ' '; } L[Glass::Wide] = 0; std::printf("|%s|\n", L); } }
}

int main(int Count, char** Words)
{
	Story S;
	S.Tries = {3.1, 1.2, 0.4};
	const double Fell = S.HurryFrom + S.HurryDays, End = Now(S), Round = (S.RunsH + S.StandsH) / 24.0;
	std::printf("   %.1f days, %d points, the lake %.1f m lower\n", End, Points(S, End), -Level(S, End));
	Check("r_months", End > 530.0 && End < 570.0 && Points(S, End) > 78000 && Points(S, End) < 82000, "eighteen months, a point every ten minutes");
	bool bDown = true;
	for (double D = 0.0; D < Fell - 0.1; D += 0.05) { bDown = bDown && Level(S, D + 0.05) <= Level(S, D) + 1.0e-9; }
	Check("r_down", bDown, "it only ever goes down until a street falls into it");
	Check("r_week", std::fabs(Steep(S, 100.0) - 1.20) < 0.02 && std::fabs(Level(S, 0.0) - Level(S, Round) - 2.857) < 0.02, "a metre and twenty a week, two metres eighty-six from one ring to the next (3.5)");
	Check("r_stands", Stands(S, S.RunsH / 24.0 + 0.5) && !Stands(S, 5.0) && Steep(S, S.RunsH / 24.0 + 1.0) < 0.2, "for the service it stands still");
	bool bNone = true;
	for (double D = S.HurryFrom; D < Fell; D += 0.1) { bNone = bNone && !Stands(S, D); }
	Check("r_hurry", bNone && std::fabs(Steep(S, S.HurryFrom + 4.0) - 2.40) < 0.03, "then nine days without a step, twice as steep");
	Check("r_street", Level(S, Fell + 1.0) - Level(S, Fell - 0.01) > 0.55 && Level(S, Fell + 0.001) - Level(S, Fell - 0.01) > 0.8, "a street goes in, and it slops about");
	Story Up = S;
	Up.LastUpM = 0.04;
	Check("r_up", Level(Up, Now(Up)) - Level(Up, Now(Up) - Every) > 0.039 && std::fabs(Level(S, End) - Level(S, End - Every)) < 1.0e-6, "and the last point of all goes up");

	Reader R(S);
	Check("b_now", std::fabs(R.At() - End) < 1.0e-9, "the box shows today first");
	double Took = 0.0;
	while (R.At() > 536.0 && Took < 60.0) { R.Turn(0.02, -1.0); Took += 0.02; }
	std::printf("   back by thirty days in %.1f s\n", Took);
	Check("b_turns", Took > 0.4 && Took < 8.0, "a turn of the wheel");
	Check("b_wrong", !R.Press() && R.Tried() == 1 && !R.HasFound(), "in the middle of the hurry it does not begin");
	for (double A = 0.0; A < 60.0 && R.At() > S.HurryFrom + 0.4; A += 0.02) { R.Turn(0.02, -0.3); R.Turn(0.02, 0.0); }
	Check("b_right", R.Press() && R.HasFound(), "there it does");
	Glass G;
	bool bFits = true;
	for (int Z = 0; Z < 5; ++Z) { R.Zoom(Z == 0 ? -4 : 1); R.Show(G); bFits = bFits && G.Count() > 250 && G.Count() < 2600; }
	Check("b_shows", bFits, "whatever is on the glass can be read");
	Reader All(S);
	All.Zoom(1);
	for (double A = 0.0; A < 60.0 && All.At() > S.HurryFrom + 0.2; A += 0.02) { All.Turn(0.02, -0.4); All.Turn(0.02, 0.0); }
	All.Show(G);
	if (Count > 1 && std::strcmp(Words[1], "show") == 0) { Print(G); All.Zoom(-3); All.Show(G); Print(G); }
	Glass T;
	T.Clear();
	T.Text(0, 0, "DAY 531.0 -81.25 M/WEEK");
	Check("g_text", T.Count() > 150 && T.Is(0, 0) && !T.Is(4, 0), "it can write");
	std::printf("record: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
