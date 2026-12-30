// THE DROP - conversation tests: lines that move on, choices that wait, Eli's replies, outcomes, walking off.
#include "../Source/TheDrop/Talk/TDTalk.h"

#include <cstdio>

using namespace TD::Talk;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

// 0 "What do you want?" (choices: 0 -> 1, 1 -> 2, 2 -> end)   1 "Rescue. Down here." -> 3   2 "Pass through somewhere
// else." (ends)   3 "Go on, then." (outcome, ends)
void Build(Line* L)
{
	L[0].Seconds = 2.0;
	L[0].NumChoices = 3;
	L[0].ChoiceNext[0] = 1;
	L[0].ChoiceNext[1] = 2;
	L[0].ChoiceNext[2] = -1;
	L[1].Seconds = 2.0;
	L[1].Next = 3;
	L[2].Seconds = 2.0;
	L[3].Seconds = 2.0;
	L[3].bOutcome = true;
}

struct Heard
{
	int NewLines = 0, Replies = 0, Ended = 0, Outcomes = 0, Last = -1;
};

void Run(Runner& R, Heard& H, double Seconds)
{
	for (double T = 0.0; T < Seconds; T += 0.05)
	{
		switch (R.Tick(0.05))
		{
		case Event::NewLine:
			++H.NewLines;
			H.Last = R.Current();
			H.Outcomes += R.HasOutcome() ? 1 : 0;
			break;
		case Event::Replying: ++H.Replies; break;
		case Event::Ended: ++H.Ended; break;
		default: break;
		}
	}
}

void TestWaits()
{
	char Buf[160];
	Line L[4];
	Build(L);
	Runner R;
	Heard H;
	const bool bStarted = R.Start(L, 4, 0);
	Run(R, H, 30.0);
	const bool bOk = bStarted && H.NewLines == 1 && H.Ended == 0 && R.GetPhase() == Phase::Choosing && R.Current() == 0;
	std::snprintf(Buf, sizeof(Buf), "30 s on a line with choices: %d line(s) said, ended %d, %s", H.NewLines, H.Ended,
		R.GetPhase() == Phase::Choosing ? "still your turn" : "moved on");
	Report("t1 a line with choices waits for you", bOk, Buf);
}

void TestPath()
{
	char Buf[200];
	Line L[4];
	Build(L);
	Runner R;
	Heard H;
	R.Start(L, 4, 0);
	Run(R, H, 0.5);
	const bool bCutIn = R.Choose(0);          // before he's finished: allowed
	Run(R, H, 1.0);
	const bool bReplying = R.GetPhase() == Phase::Reply && R.Picked() == 0 && H.Replies == 1;
	Run(R, H, 1.0);                           // Eli's 1.5 s are up: line 1
	const bool bOne = R.Current() == 1;
	Run(R, H, 2.1);                           // line 3, with its outcome
	const bool bThree = R.Current() == 3 && H.Outcomes == 1;
	Run(R, H, 3.0);
	const bool bOk = bCutIn && bReplying && bOne && bThree && H.Ended == 1 && !R.IsTalking() && H.NewLines == 3;
	std::snprintf(Buf, sizeof(Buf), "cut in %d, Eli replies %d, then line 1 %d, line 3 with its outcome %d (told %d time), ended %d",
		bCutIn, bReplying, bOne, bThree, H.Outcomes, H.Ended);
	Report("t2 pick one: Eli says it, it goes where that leads, the outcome is told once", bOk, Buf);
}

void TestOtherWays()
{
	char Buf[200];
	Line L[4];
	Build(L);
	Runner A, B;
	Heard HA, HB;
	A.Start(L, 4, 0);
	Run(A, HA, 3.0);
	const bool bBad = !A.Choose(3) && !A.Choose(-1) && A.GetPhase() == Phase::Choosing;
	A.Choose(1);                              // "just passing through": line 2, then it ends, no outcome
	Run(A, HA, 6.0);
	B.Start(L, 4, 0);
	Run(B, HB, 3.0);
	B.Choose(2);                              // [leave]: Eli says it and that's that
	Run(B, HB, 3.0);
	const bool bOk = bBad && HA.Last == 2 && HA.Ended == 1 && HA.Outcomes == 0 && HB.NewLines == 1 && HB.Ended == 1;
	std::snprintf(Buf, sizeof(Buf), "a choice that isn't there refused %d; second choice: last line %d, ended %d, outcomes %d; leave: ended %d",
		bBad, HA.Last, HA.Ended, HA.Outcomes, HB.Ended);
	Report("t3 the other choices, and one the line doesn't have", bOk, Buf);
}

void TestSkipAndStop()
{
	char Buf[200];
	Line L[4];
	Build(L);
	Runner R;
	Heard H;
	R.Start(L, 4, 1);                         // from line 1: two lines that move on by themselves
	Run(R, H, 0.3);
	const bool bSkipped = R.Skip();
	Run(R, H, 0.2);
	const bool bOn = R.Current() == 3;
	R.Stop();                                 // you walk off
	Run(R, H, 0.2);
	const bool bNoSkipChoices = [&] { Runner C; C.Start(L, 4, 0); Heard HC; Run(C, HC, 0.3); return !C.Skip(); }();
	Runner Bad;
	const bool bRefused = !Bad.Start(L, 4, 7) && !Bad.IsTalking();
	const bool bOk = bSkipped && bOn && H.Ended == 1 && !R.IsTalking() && bNoSkipChoices && bRefused;
	std::snprintf(Buf, sizeof(Buf), "skipped %d, on to line 3 at once %d, walked off: ended %d; can't skip a choice %d; a start that isn't there refused %d",
		bSkipped, bOn, H.Ended, bNoSkipChoices, bRefused);
	Report("t4 skip a line, walk off, and a start that isn't there", bOk, Buf);
}

void TestRing()
{
	char Buf[160];
	Line L[2];
	L[0].Seconds = 0.0;
	L[0].Next = 1;
	L[1].Seconds = 0.0;
	L[1].Next = 0;                            // a table that points round in a ring
	Runner R;
	Heard H;
	R.Start(L, 2, 0);
	Run(R, H, 60.0);
	const bool bOk = !R.IsTalking() && H.Ended == 1 && H.NewLines <= 200;
	std::snprintf(Buf, sizeof(Buf), "two lines pointing at each other: stopped after %d lines, ended %d", H.NewLines, H.Ended);
	Report("t5 a ring in the table is stopped", bOk, Buf);
}

void TestReading()
{
	char Buf[160];
	const double Short = ReadingSeconds(4), Mid = ReadingSeconds(60), Long = ReadingSeconds(400);
	const bool bOk = Short >= 1.5 && Mid > 4.0 && Mid < 6.0 && Long <= 9.0;
	std::snprintf(Buf, sizeof(Buf), "\"Go.\" %.1f s, a 60-character line %.1f s, a paragraph %.1f s", Short, Mid, Long);
	Report("t6 reading time for a line with no recording", bOk, Buf);
}
} // namespace

int main()
{
	TestWaits();
	TestPath();
	TestOtherWays();
	TestSkipAndStop();
	TestRing();
	TestReading();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
