// Mission 2.7 "The River": from the hole in the heading to the lights on the wall, the right way and the wrong ways. Offline, no engine.
#include "../Source/TheDrop/Mission/TDMission27.h"

#include <algorithm>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::River;

namespace
{
int Passed = 0, Failed = 0;
void Check(bool bOk, const char* What)
{
	std::printf("%s %s\n", bOk ? "[PASS]" : "[FAIL]", What);
	(bOk ? Passed : Failed)++;
}

struct Player
{
	Mission M;
	Input In;
	std::vector<std::string> Said, Helped;
	std::vector<Cue> All;
	double Speaks = 0.0;

	void Run(double Seconds)
	{
		const double Dt = 0.05;
		for (double S = 0.0; S < Seconds; S += Dt)
		{
			Speaks = (std::max)(0.0, Speaks - Dt);
			In.bSpoken = Speaks > 0.0;
			for (const Cue& C : M.Tick(Dt, In))
			{
				All.push_back(C);
				if (C.Kind == CueKind::Say || C.Kind == CueKind::Shout) { Said.push_back(C.Text); Speaks = 2.0; }
				if (C.Kind == CueKind::Prompt) { Helped.push_back(C.Text); }
			}
			In.Signal = 0;
		}
	}
	void Blow(int Signal, double Then = 1.0) { In.Signal = Signal; Run(Then); }
	bool Heard(const char* Line) const { return std::find(Said.begin(), Said.end(), Line) != Said.end(); }
	bool Was(const char* Text) const { return std::find(Helped.begin(), Helped.end(), Text) != Helped.end(); }
	int Times(const char* Line) const { return static_cast<int>(std::count(Said.begin(), Said.end(), Line)); }
	int Count(CueKind K, int Number = -1) const { return static_cast<int>(std::count_if(All.begin(), All.end(), [K, Number](const Cue& C) { return C.Kind == K && (Number < 0 || C.Number == Number); })); }
	bool Until(Step S, double Most) { while (M.GetStep() != S && Most > 0.0) { Run(0.5); Most -= 0.5; } return M.GetStep() == S; }
	bool Asks(int Signal, double Most) { while (M.GetAsked() != Signal && Most > 0.0) { Run(0.25); Most -= 0.25; } return M.GetAsked() == Signal; }
};

void Counts(Player& P)
{
	P.Run(8.0);
	P.In.bInGap = true;
	P.Run(8.0);
	P.In.bThrough = true;
	P.Run(20.0);
	P.In.Tag = P.In.Seen = 1;
	P.Run(8.0);
	P.In.Seen = 2;
	P.Run(16.0);
	for (int T = 2; T <= 5; ++T) { P.In.Tag = T; P.In.Seen = T + (T < 5 ? 1 : 0); P.Run(9.0); }
	P.In.bHead = true;
}

void Descends(Player& P, bool bBolt = true)
{
	for (double D = 0.0; D < 38.0; D += 0.5) { P.In.Down = D; P.Run(0.5); }
	if (bBolt) { P.In.Seen = 6; P.Run(4.0); P.In.bBolt = true; P.Run(6.0); }
	P.In.Down = 52.0;
	P.In.bRiver = !bBolt;
	P.Run(2.0);
	P.In.bOffRope = true;
	P.Run(4.0);
}

void Lands(Player& P)
{
	P.Blow(4);
	P.Run(14.0);
	P.In.bSheIsDown = true;
	P.Run(6.0);
	P.In.bTwigs = true;
	P.Run(16.0);
	P.In.bGauge = true;
	P.Until(Step::Line, 20.0);
}

void Fixes(Player& P)
{
	P.Run(5.0);
	P.In.bTurned = true;
	P.Run(4.0);
	P.In.Good = 1;
	P.Run(4.0);
	P.In.bThread = true;
	P.In.Good = 2;
	P.Run(4.0);
	P.In.bMoved = true;
	P.Run(5.0);
}
}  // namespace

int main()
{
	{
		Player P;
		Check(P.M.GetStep() == Step::Gap, "it begins at the hole");
		Counts(P);
		Check(P.Heard("M27_Priya_Stuck") && P.Heard("M27_Priya_Nobody"), "through the gap: nobody dug this");
		Check(P.Heard("M27_Eli_One") && P.Heard("M27_Priya_Station") && P.Heard("M27_Priya_Winter"), "one, and from there two: a survey, older than the mud");
		Check(P.Was("Stand still and look round slowly. The next number shines back"), "how to find the next one is said once he stands at one");
		Check(P.Heard("M27_Priya_Slant") && P.Heard("M27_Priya_Hear"), "she says little about the four, and the noise begins");
		Check(P.Until(Step::Signals, 5.0), "then the head of the pitch");
		Check(P.Asks(3, 40.0), "she asks for 'down'");
		P.Blow(2);
		Check(P.Asks(3, 20.0) && P.Heard("M27_Priya_Again"), "wrong: she tells it again, and asks again");
		P.Blow(3);
		Check(P.Asks(4, 20.0), "right: and off the rope?");
		P.Blow(1);
		Check(P.Asks(4, 20.0), "wrong once more, she stays with it");
		P.Blow(4);
		Check(P.Until(Step::Pitch, 30.0) && P.Heard("M27_Priya_Wall"), "agreed; and he is told what to do about water");

		Descends(P);
		Check(P.Heard("M27_Eli_What") && P.Heard("M27_Eli_Walls") && P.Heard("M27_Eli_Under"), "down into the noise, and water underneath");
		Check(P.Heard("M27_Eli_Six") && P.Heard("M27_Eli_Dry"), "the sixth tag has a bolt beside it");
		Check(!P.Heard("M27_Eli_Cold"), "dry boots");
		P.Run(20.0);
		Check(P.M.GetStep() == Step::Pitch && P.Count(CueKind::SheComes) == 0, "she does not come before he has told her");
		Check(P.Was("Tell her that the rope is free"), "and he is reminded of it");
		P.Blow(1);
		Check(P.M.GetStep() == Step::Pitch && P.Count(CueKind::Answers, 1) == 1, "one means stop: she answers it, and stays where she is");
		P.Blow(4);
		Check(P.M.GetStep() == Step::Bank && P.Count(CueKind::Answers, 4) == 1 && P.Count(CueKind::SheComes) == 1, "four: she answers, and comes");
		P.Run(14.0);
		Check(P.Heard("M27_Eli_Star"), "a lamp as small as a star");
		P.In.bSheIsDown = true;
		P.Run(6.0);
		P.In.bTwigs = true;
		P.In.Seen = 9;
		P.Run(24.0);
		Check(P.Heard("M27_Priya_Course") && P.Heard("M27_Priya_Summer") && P.M.GetStep() == Step::Bank, "not here, over there; but first the staff");
		P.In.bGauge = true;
		Check(P.Until(Step::Line, 20.0) && P.Heard("M27_Eli_Staff"), "nought point six two");

		P.Run(4.0);
		P.In.Missed = 1;
		P.Run(4.0);
		P.In.Missed = 2;
		P.Run(4.0);
		P.In.bHooked = true;
		P.Run(8.0);
		Check(P.Heard("M27_Eli_Short") && P.Heard("M27_Eli_Again") && P.Heard("M27_Priya_Bag"), "short, again, got it; a bag goes first");
		P.In.Clear = -0.3;
		P.In.Share = 0.6;
		P.In.Tried = 1;
		P.Run(8.0);
		Check(P.Heard("M27_Priya_Twice") && P.Heard("M27_Priya_Slack"), "too slack: she sees him swim");
		P.In.Clear = 0.5;
		P.In.Share = 1.1;
		P.In.Tried = 2;
		P.Run(6.0);
		Check(P.Heard("M27_Priya_Tight") && P.Times("M27_Priya_Twice") == 1, "too tight: a line has to hang. The rule is told once");
		P.In.Clear = 0.2;
		P.In.Share = 0.87;
		P.In.Tried = 3;
		P.Run(6.0);
		Check(P.Heard("M27_Priya_Right"), "and then it will do");
		P.In.bOnLine = true;
		P.Run(4.0);
		Check(P.M.GetStep() == Step::Over && P.Heard("M27_Eli_Go"), "he goes");
		P.In.NowShare = 0.87;
		P.Run(6.0);
		Check(P.Heard("M27_Eli_Crack"), "in the middle it creaks");
		P.In.bOver = true;
		P.In.bOnLine = false;
		P.Run(4.0);
		Check(P.M.GetStep() == Step::Fix && P.Heard("M27_Eli_Over"), "over; and she cannot hear it");

		P.Blow(4, 6.0);
		Check(P.Count(CueKind::Answers, 1) == 2 && P.Heard("M27_Eli_Stop") && P.Count(CueKind::SheSends) == 0, "four, with the line on the spike: her answer is one");
		Fixes(P);
		Check(P.Heard("M27_Eli_Turns") && P.Heard("M27_Eli_Thread") && P.Heard("M27_Eli_Safe"), "one bolt turns; a hole through the rock is better");
		Check(P.Count(CueKind::SheSends) == 0, "she waits for the signal");
		P.Blow(4);
		Check(P.Count(CueKind::SheSends, 1) == 1 && P.Count(CueKind::SheSends, 2) == 0, "the first bag");
		P.In.Bags = 1;
		P.Run(2.0);
		Check(P.Count(CueKind::SheSends, 2) == 1 && P.Count(CueKind::SheCrosses) == 0, "the second");
		P.In.Bags = 2;
		P.Run(2.0);
		Check(P.Count(CueKind::SheCrosses) == 1, "then she comes herself");
		P.In.bSheIsOver = true;
		P.Run(5.0);
		Check(P.M.GetStep() == Step::Camp && P.Heard("M27_Priya_Washing"), "too old for washing lines");

		P.In.bQuiet = true;
		P.Run(18.0);
		Check(P.Heard("M27_Eli_Quiet") && P.Heard("M27_Priya_Socks"), "round the corner he can hear himself");
		P.In.Camp = 4;
		P.Run(10.0);
		Check(P.M.GetStep() == Step::Camp && P.Heard("M27_Priya_Name") && P.Was("Read the staff from here"), "River Camp; and the staff is still to be read");
		P.In.bRead = true;
		Check(P.Until(Step::Lights, 20.0) && P.Heard("M27_Priya_Seven"), "seven down");
		P.Run(6.0);
		P.In.Shone = 1;
		P.Run(5.0);
		P.In.Shone = 5;
		P.Run(5.0);
		Check(P.Heard("M27_Eli_Look") && P.Heard("M27_Eli_More") && !P.Heard("M27_Priya_Count"), "one, five");
		P.In.Shone = 12;
		Check(P.Until(Step::Done, 60.0) && P.Heard("M27_Priya_Always") && P.Heard("M27_Priya_Fine"), "and more than anybody counts. The fours all lean");
		Check(P.Count(CueKind::Done) == 1 && P.M.GetTumbles() == 0, "done, and nobody had to be pulled out");
		std::vector<std::string> Sorted = P.Said;
		std::sort(Sorted.begin(), Sorted.end());
		Check(std::adjacent_find(Sorted.begin(), Sorted.end(), [](const std::string& A, const std::string& B) { return A == B && A != "M27_Priya_Again"; }) == Sorted.end(), "nothing is said twice");
	}
	{
		Player P;
		P.M.GoTo(Step::Pitch);
		Descends(P, false);
		Check(P.Heard("M27_Eli_Cold") && !P.Heard("M27_Eli_Dry"), "past the bolt: he lands in it, and that is cold");
		Lands(P);
		Check(P.M.GetStep() == Step::Line, "but it goes on all the same");
		P.In.bHooked = true;
		P.Run(4.0);
		P.In.Clear = 0.6;
		P.In.Share = 1.2;
		P.In.bOnLine = true;
		P.Run(3.0);
		Check(P.M.GetStep() == Step::Over, "nobody makes him send a bag");
		P.In.bBroken = true;
		P.In.NowShare = 1.0;
		P.Run(4.0);
		Check(P.Count(CueKind::SheHauls) == 1 && P.Heard("M27_Priya_Got") && P.M.GetTumbles() == 1, "the spike breaks, and she pulls him out");
		P.In.bBackOnBank = true;
		P.In.bOnLine = P.In.bBroken = P.In.bHooked = false;
		P.Run(9.0);
		Check(P.M.GetStep() == Step::Line && P.Heard("M27_Eli_Horn") && P.Heard("M27_Priya_Lower"), "again, with what is left of it");
		P.In.bBackOnBank = false;
		P.In.bHooked = true;
		P.Run(6.0);
		P.In.Clear = 0.1;
		P.In.Share = 0.5;
		P.In.Tried = 1;
		P.Run(8.0);
		P.In.bOnLine = true;
		P.In.NowShare = 0.5;
		P.Run(4.0);
		P.In.NowClear = -0.1;
		P.Run(3.0);
		Check(P.Heard("M27_Eli_Boots"), "wet boots this time");
		P.In.bStuck = true;
		P.Run(4.0);
		Check(P.Count(CueKind::SheHauls) == 2 && P.Times("M27_Eli_Horn") == 1, "stuck in the current: out again, and nothing has broken");
		P.In.bBackOnBank = true;
		P.In.bOnLine = P.In.bStuck = false;
		P.Run(2.0);
		P.In.bBackOnBank = false;
		P.In.bOnLine = true;
		P.Run(1.0);
		P.In.bOver = true;
		Check(P.Until(Step::Fix, 4.0), "third time over");
	}
	{
		Player P;
		P.In.bThrough = true;
		P.Run(3.0);
		P.In.bHead = true;
		P.Run(2.0);
		P.In.Down = 4.0;
		P.Run(2.0);
		Check(P.M.GetStep() == Step::Pitch && P.M.GetAsked() == 0, "who runs past everything and climbs in is not held up");
		P.In.bOffRope = true;
		for (int I = 0; I < 6 && P.M.GetStep() == Step::Pitch; ++I) { P.Blow(5); }
		Check(P.M.GetStep() == Step::Pitch, "five is nothing");
	}
	{
		Player P;
		P.M.GoTo(Step::Line);
		P.Run(4.0);
		P.In.bHooked = true;
		P.Run(8.0);
		P.In.bOnLine = true;
		P.Run(3.0);
		P.In.bOnLine = false;
		P.Run(3.0);
		Check(P.M.GetStep() == Step::Line && P.Times("M27_Priya_Horn") == 1, "he may change his mind and come back; nobody scolds him");
	}
	Check(Judge(0.2, 0.87) == Verdict::Right && Judge(0.0, 0.5) == Verdict::Slack && Judge(0.5, 0.99) == Verdict::Tight, "what she thinks of a line");
	bool bNames = true;
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Check(bNames && StepFromName("nothing") == Step::Done, "the console knows the steps by name");

	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
