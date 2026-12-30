// The channel, the float, the three times, the lake, and what Lena makes of him (mission 3.3).
#include "../Source/TheDrop/Mission/TDFloat.h"
#include "../Source/TheDrop/Mission/TDTrust.h"

#include <cmath>
#include <cstdio>
#include <string>

using namespace TD::Water;
using TD::Mission::Trust;
using TD::Mission::Word;

static int Passed = 0, Failed = 0;
static void Report(const char* Id, bool bOk, const std::string& What)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What.c_str());
	++(bOk ? Passed : Failed);
}
static bool Near(double A, double B, double By) { return std::fabs(A - B) <= By; }
static std::string N(double V)
{
	char B[32];
	std::snprintf(B, sizeof B, "%.3f", V);
	return B;
}

// from a metre and a half above the first post to the second, by somebody who presses exactly
static double Run(const Channel& C, double Deep, double Side, unsigned Seed, bool& bHung)
{
	Float F;
	F.Drop(-1.5, Side, Seed);
	double Clock = 0.0, From = -1.0;
	const double Dt = 1.0 / 60.0;
	while (F.GetAlong() < Between && Clock < 200.0)
	{
		F.Tick(Dt, C, Deep);
		Clock += Dt;
		if (From < 0.0 && F.GetAlong() >= 0.0) { From = Clock; }
	}
	bHung = F.HasHung();
	return Clock - From;
}

int main()
{
	const Channel C;
	const double One = DeepFor(C, 42.0), Two = DeepFor(C, 84.0);
	Report("c_one", Near(One, 0.10, 0.002) && Near(Top(C, One), 0.55, 0.01), "one pump: ten centimetres, the top goes at " + N(Top(C, One)));
	Report("c_two", Near(Two, 0.157, 0.002) && Near(Between / Top(C, Two), 14.3, 0.1), "two: " + N(Two) + " m deep, " + N(Between / Top(C, Two)) + " s from post to post");
	Report("c_back", Near(Flow(C, DeepFor(C, 60.0)), 60.0, 0.01), "depth and flow go both ways");
	Report("c_sum", Near(FlowFrom(C, 18.13, One), 42.0, 0.4), "a time, a staff and fifteen off make " + N(FlowFrom(C, 18.13, One)));
	Report("c_walls", TopAt(C, One, 0.0) > TopAt(C, One, 0.5) && TopAt(C, One, 1.0) < 0.5 * TopAt(C, One, 0.0) && TopAt(C, One, -0.8) == TopAt(C, One, 0.8), "slow along the walls, both of them");
	Report("c_dry", Whole(C, 0.0) == 0.0 && Flow(C, -1.0) == 0.0, "no water, no speed");

	int Hung = 0;
	double Least = 99.0, Most = 0.0, Sum = 0.0;
	for (unsigned S = 1; S <= 200; ++S)
	{
		bool bH = false;
		const double T = Run(C, One, 0.1 * (static_cast<double>(S % 5) - 2.0), S * 7919u, bH);
		Hung += bH ? 1 : 0;
		if (!bH) { Least = std::fmin(Least, T); Most = std::fmax(Most, T); }
		Sum += T;
	}
	Report("f_middle", Hung <= 6 && Least > 17.5 && Most < 21.5, "thrown into the middle it hangs in " + std::to_string(Hung) + " of 200 runs, else " + N(Least) + " to " + N(Most) + " s");
	Report("f_mean", Near(Sum / 200.0, 18.4, 0.6), "on the average " + N(Sum / 200.0));
	int AtWall = 0;
	for (unsigned S = 1; S <= 200; ++S)
	{
		bool bH = false;
		(void)Run(C, One, 0.85, S * 104729u, bH);
		AtWall += bH ? 1 : 0;
	}
	Report("f_wall", AtWall > 60, "thrown to the wall it hangs in " + std::to_string(AtWall) + " of 200");
	Float F;
	F.Drop(2.0, 5.0, 0u);
	Report("f_in", F.GetSide() < 1.0 && F.GetAlong() == 2.0 && !F.Hangs(), "it cannot be thrown beside the water");
	F.Tick(0.0, C, One);
	Report("f_still", F.GetAlong() == 2.0, "no time, no way");

	Times T;
	T.Add(18.2, false);
	T.Add(22.0, true);
	Report("t_hung", T.GetGood() == 1 && !T.WasLastGood() && !T.IsDone(), "one that hung on the wall does not count");
	T.Add(18.5, false);
	T.Add(24.0, false);
	Report("t_odd", T.HasOdd() && T.GetGood() == 2 && !T.IsDone() && Near(T.Mean(), 18.35, 0.001), "three that do not agree: the odd one is out");
	T.Add(17.9, false);
	Report("t_done", T.IsDone() && !T.HasOdd() && Near(T.Mean(), 18.2, 0.001), "three that do: the middle of them is " + N(T.Mean()));
	T.Clear();
	T.Add(0.2, false);
	Report("t_slip", T.GetGood() == 0, "pressed twice by mistake");
	Report("t_judge", Judge(18.3, 18.13) == Verdict::Good && Judge(19.6, 18.13) == Verdict::Late && Judge(25.0, 18.13) == Verdict::Guess && Judge(1.0, 0.0) == Verdict::Guess, "good, a little late, a guess");

	const Lake L;
	Report("l_one", Near(FallsAWeek(L, 42.0), 0.302, 0.002) && Near(WeeksLeft(L, 42.0), 30.0, 0.3), "one pump: " + N(WeeksLeft(L, 42.0)) + " weeks, August");
	Report("l_two", Near(WeeksLeft(L, 84.0), 5.8, 0.1), "two: " + N(WeeksLeft(L, 84.0)) + " weeks, February");
	Report("l_five", Near(FallsAWeek(L, 84.0) / FallsAWeek(L, 42.0), 5.2, 0.01), "twice the pump is five times the loss");
	Report("l_none", WeeksLeft(L, 30.0) < 0.0, "with less pumped than runs in it lasts for ever");

	Trust A;
	A.Begin(true, true, 1);
	Report("w_first", A.Left() == "TGN" && A.GetPoints() == 3 && !A.Comes(), "good manners alone do not bring her along");
	A.Hear(Word::Fact);
	A.Hear(Word::ShowTag);
	A.Hear(Word::Fact);
	Report("w_left", A.Left() == "GN" && A.Comes(), "the book and the tag do");
	A.Hear(Word::ShowGirl);
	Report("w_two", A.Left().empty() && A.GetShown() == 2, "two things are enough");
	Trust B;
	B.Begin(false, false, -1);
	B.Hear(Word::Press);
	B.Hear(Word::ShowGauge);
	B.Hear(Word::Fact);
	B.Hear(Word::Press);
	B.Hear(Word::Enough);
	B.HearFebruary();
	Report("w_press", B.Left().empty() && B.GetPoints() == -2 && !B.Comes(), "door open, a guess, and pressed twice: she stays");
	Trust D;
	D.Begin(true, false, 0);
	D.Hear(Word::Fact);
	D.Hear(Word::ShowTag);
	D.Hear(Word::Fact);
	D.HearFebruary();
	Report("w_plain", D.Comes(), "whoever is merely decent gets her along");
	Trust E;
	E.Begin(false, false, 0);
	for (int I = 0; I < 5; ++I) { E.Hear(Word::Quiet); }
	Report("w_quiet", E.GetPoints() == 1, "silence counts twice and no more");
	Word W = Word::Fact;
	Report("w_names", TD::Mission::WordFromName("ShowGirl", W) && W == Word::ShowGirl && !TD::Mission::WordFromName("Nothing", W), "the words of the table");

	std::printf("float and trust: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
