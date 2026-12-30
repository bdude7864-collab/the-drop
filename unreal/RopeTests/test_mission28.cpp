// Mission 2.8 "Lena's Notes": three places, the right way and the wrong ways. Offline, no engine.
#include "../Source/TheDrop/Mission/TDMission28.h"

#include <algorithm>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::Notes;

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
				if (C.Kind == CueKind::Say || C.Kind == CueKind::Shout || C.Kind == CueKind::Whisper || C.Kind == CueKind::Radio) { Said.push_back(C.Text); Speaks = 2.0; }
				if (C.Kind == CueKind::Prompt) { Helped.push_back(C.Text); }
			}
		}
	}
	bool Heard(const char* Line) const { return std::find(Said.begin(), Said.end(), Line) != Said.end(); }
	bool Was(const char* Text) const { return std::find(Helped.begin(), Helped.end(), Text) != Helped.end(); }
	int Times(const char* Line) const { return static_cast<int>(std::count(Said.begin(), Said.end(), Line)); }
	int Count(CueKind K, int Number = -1) const { return static_cast<int>(std::count_if(All.begin(), All.end(), [K, Number](const Cue& C) { return C.Kind == K && (Number < 0 || C.Number == Number); })); }
	bool Until(Step S, double Most) { while (M.GetStep() != S && Most > 0.0) { Run(0.5); Most -= 0.5; } return M.GetStep() == S; }
	bool UntilCue(CueKind K, int Number, double Most) { while (Count(K, Number) == 0 && Most > 0.0) { Run(0.5); Most -= 0.5; } return Count(K, Number) > 0; }
	bool TwiceSaid() const
	{
		std::vector<std::string> S = Said;
		std::sort(S.begin(), S.end());
		return std::adjacent_find(S.begin(), S.end()) != S.end();
	}
};

void Reads(Player& P)
{
	P.In.bBook = true;
	P.Run(8.0);
	for (int I = 1; I <= PageCount; ++I) { P.In.Page = I; P.Run(I == 3 ? 28.0 : 12.0); }
}
}  // namespace

int main()
{
	{
		Player P;
		P.Run(8.0);
		Check(P.M.GetStep() == Step::Follow && P.Heard("M28_Priya_Counted"), "sixty-one, and she has not slept");
		P.In.bStaff = true;
		P.Run(6.0);
		P.In.bAtWall = true;
		P.Run(14.0);
		Check(P.Heard("M28_Priya_Day") && P.Heard("M28_Priya_Rope"), "the staff, the noise, the bolts");
		P.In.bOnWall = true;
		P.Run(10.0);
		Check(P.M.GetStep() == Step::Wall && P.Heard("M28_Eli_Quicker"), "one is always on: quicker every time but one");
		P.In.Held = 1;
		P.In.Along = 0.3;
		P.Run(7.0);
		P.In.Held = 3;
		P.In.Along = 0.6;
		P.Run(7.0);
		Check(P.Times("M28_Eli_Held") == 1 && P.Heard("M28_Eli_Down"), "he slips and hangs; it is said once");
		P.In.bBothOff = true;
		P.Run(5.0);
		Check(P.Heard("M28_Eli_Both"), "both off, and nothing happens");
		P.In.bAcross = true;
		P.Run(2.0);
		P.In.bLast = true;
		P.Run(8.0);
		Check(P.M.GetStep() == Step::Crack && P.Heard("M28_Priya_Beside") && P.Was("Look at the rock beside it"), "the last number, and nothing after it");
		P.In.bSeenYellow = true;
		P.Run(8.0);
		Check(P.Heard("M28_Priya_Arm") && P.Was("Reach in"), "something yellow, right at the back");
		Reads(P);
		Check(P.Heard("M28_Priya_You") && P.Heard("M28_Priya_Pint") && P.Heard("M28_Priya_Lake"), "whose it is, and what she did here every week");
		Check(P.Heard("M28_Eli_Page") && P.Heard("M28_Eli_Knows") && P.Heard("M28_Priya_Water"), "the third page, and what it means");
		P.In.Glare = 1;
		P.Run(6.0);
		P.In.Shots = 1;
		P.Run(4.0);
		Check(P.Heard("M28_Priya_Side") && P.Heard("M28_Eli_Shot") && P.Count(CueKind::Leave) == 0, "a very good picture of his lamp, then one that can be read");
		P.In.Shots = 3;
		Check(P.UntilCue(CueKind::Leave, 2, 30.0) && P.Heard("M28_Priya_Up"), "all three: up");
		P.Run(20.0);
		Check(P.M.GetStep() == Step::Pages && P.Count(CueKind::Leave) == 1, "it asks for the next place once, and waits there");
		Check(!P.TwiceSaid(), "nothing was said twice");
	}
	{
		Player P;
		P.In.Place = 2;
		P.Run(14.0);
		Check(P.M.GetStep() == Step::Line && P.Heard("M28_Priya_Milk") && !P.Heard("M28_Eli_Slept"), "the second place begins with the street");
		P.In.bAtLine = true;
		P.In.bHung = true;
		P.Run(5.0);
		Check(P.Heard("M28_Eli_Hang") && P.Was("Pull three times"), "the box hangs on it");
		P.In.Pulls = 3;
		Check(P.UntilCue(CueKind::CutsIt, -1, 25.0) && P.Heard("M28_Moss_Away"), "nobody winds; a voice; and then it comes");
		P.Run(3.0);
		Check(P.Heard("M28_Eli_Run"), "run");
		P.In.bStruck = P.In.bLanded = true;
		P.Run(8.0);
		Check(P.M.GetStep() == Step::Falls && P.Heard("M28_Priya_Struck"), "whoever stays under it does not go on");
		// the actor puts him back to the moment before the three pulls
		P.In.bStruck = P.In.bLanded = false;
		P.In.Pulls = 0;
		P.M.Again();
		P.Run(3.0);
		P.In.Pulls = 3;
		P.Run(40.0);
		Check(P.Count(CueKind::CutsIt) == 2 && P.Times("M28_Priya_Milk") == 1 && P.Times("M28_Eli_Hang") == 1, "again, from the three pulls, and nothing else is told again");
		P.In.bLanded = true;
		P.Run(11.0);
		Check(P.M.GetStep() == Step::Cut && P.Heard("M28_Priya_Here") && P.Was("Look at the end of the rope"), "it lies there, and she answers");
		P.In.bEnd = true;
		Check(P.UntilCue(CueKind::GoesDead, -1, 40.0), "a knife; and the radio goes dead");
		Check(P.UntilCue(CueKind::Leave, 3, 40.0) && P.Heard("M28_Eli_Ours"), "their own rope is still on the wall");
	}
	{
		Player P;
		P.In.Place = 3;
		P.Run(4.0);
		Check(P.M.GetStep() == Step::Hide && P.Was("Up, quietly"), "the third place begins under the edge");
		P.In.bUnderEdge = true;
		P.Run(14.0);
		Check(P.Heard("M28_Eli_Four") && P.Heard("M28_Priya_Book") && P.Was("Find a place for the notebook"), "four people, and they will look everywhere");
		P.In.Hidden = 4;
		P.Run(9.0);
		Check(P.Heard("M28_Eli_Crack") && P.Heard("M28_Eli_Number"), "in a crack, as she did. Sixty-two");
		P.In.bUp = true;
		P.Run(3.0);
		Check(P.M.GetStep() == Step::Rim && P.Count(CueKind::Talks) == 1, "over the edge, and the man with the paper begins");
		P.In.bTalkOver = true;
		P.Run(8.0);
		Check(P.M.GetStep() == Step::Closed && P.Heard("M28_Moss_Kettle") && P.M.GetLampsOut() == 0, "ten minutes, and the kettle");
		P.In.bGate = true;
		P.Run(20.0);
		Check(P.M.GetLampsOut() == LampCount && P.Count(CueKind::LampOut) == LampCount && P.Heard("M28_Moss_Coat"), "the lamps go out, one after another; not the one over the list");
		Check(P.Until(Step::Done, 70.0) && P.Heard("M28_Eli_Label") && !P.Heard("M28_Eli_LabelTaken") && P.Heard("M28_Moss_Church"), "there is a shaft under the church");
		Check(P.Count(CueKind::Done) == 1 && !P.TwiceSaid(), "the end of the second act");
	}
	{
		Player P;
		P.In.Place = 3;
		P.In.bUp = true;                // straight over the edge, with the book in his jacket
		P.Run(2.0);
		P.In.bTaken = P.In.bTalkOver = P.In.bGate = true;
		Check(P.Until(Step::Done, 90.0) && P.Heard("M28_Eli_LabelTaken"), "they have the book, and not the label");
	}
	{
		Player P;
		P.M.GoTo(Step::Wall);
		P.Run(9.0);
		P.In.Along = 0.4;
		P.In.bFell = true;
		P.Run(12.0);
		Check(P.M.GetFalls() == 1 && P.Heard("M28_Priya_Saw"), "both off in the wrong place: she has got his hand");
		P.In.bFell = false;
		P.In.bBackAtStart = true;
		P.In.Along = 0.0;
		P.Run(1.0);
		P.In.bBackAtStart = false;
		P.In.Along = 0.4;
		P.In.bFell = true;
		P.Run(12.0);
		Check(P.M.GetFalls() == 2 && P.M.GetStep() == Step::Wall, "it can happen again");
	}
	Check(Mission::FirstOf(1) == Step::Follow && Mission::FirstOf(2) == Step::Line && Mission::FirstOf(3) == Step::Hide, "each place knows where it begins");
	bool bNames = true;
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Check(bNames && StepFromName("nothing") == Step::Done, "the console knows the steps by name");

	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
