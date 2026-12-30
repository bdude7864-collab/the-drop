// Offline tests of mission 1.6: the steel prop, the stretcher on its line, and who says what when.
#include "../Source/TheDrop/Mission/TDMission16.h"

#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::Aftershock;

namespace
{
int Passed = 0, Failed = 0;

void Report(const char* What, bool bOk, const char* Note = "")
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", What, Note);
	(bOk ? Passed : Failed)++;
}

constexpr double Dt = 1.0 / 60.0;

// Winds until the creak he was told to stop at, plus how long it takes him to let go.
struct Winder
{
	SteelProp P;
	int Creaks = 0, Kicks = 0;
	double Time = 0.0;
	void Step(bool bWinds)
	{
		P.Tick(Dt, bWinds);
		if (const int C = P.TakeCreak()) { Creaks = C; }
		if (P.TakeKick()) { ++Kicks; Creaks = 0; }
		Time += Dt;
	}
	void Until(int Creak, double Slow)
	{
		while (Creaks < Creak && Time < 60.0) { Step(true); }
		for (double S = 0.0; S < Slow; S += Dt) { Step(true); }
		for (double S = 0.0; S < 1.5; S += Dt) { Step(false); }
	}
};

void TestProp()
{
	Winder A;
	A.Until(2, 0.3);
	char Note[96];
	std::snprintf(Note, sizeof(Note), "after %.1f s", A.Time);
	Report("prop: stopped at the second creak it holds", A.P.Holds() && A.Kicks == 0 && A.Time > 4.0 && A.Time < 12.0, Note);
	Winder B;
	B.Until(1, 0.1);
	Report("prop: left at the first creak it does not hold yet", !B.P.Holds() && B.Creaks == 1);
	B.Until(2, 0.2);
	Report("prop: and he can go on from there", B.P.Holds());
	Winder C;
	double After = 0.0;
	while (C.Creaks < 2) { C.Step(true); }
	while (C.Kicks == 0 && After < 10.0) { C.Step(true); After += Dt; }
	std::snprintf(Note, sizeof(Note), "%.2f s after the second creak", After);
	Report("prop: wound on it kicks out, and he has had a second to stop", C.Kicks == 1 && After > 1.0 && After < 2.5, Note);
	Report("prop: then it is loose again", C.P.GetTurns() == 0.0 && C.P.GetLoad() == 0.0 && C.P.IsKicked());
	for (int i = 0; i < 90; ++i) { C.Step(false); }
	C.Creaks = 0;
	C.Until(2, 0.2);
	Report("prop: and he can do it again", C.P.Holds() && C.Kicks == 1);
	Winder D;
	for (int i = 0; i < 600; ++i) { D.Step(false); }
	Report("prop: nobody winds, nothing happens", D.P.GetTurns() == 0.0 && !D.P.Holds() && D.Creaks == 0);
	SteelProp E1, E2;
	for (int i = 0; i < 180; ++i) { E1.Tick(1.0 / 60.0, true); }
	for (int i = 0; i < 90; ++i) { E2.Tick(1.0 / 30.0, true); }
	Report("prop: the same at 30 and at 60 frames", std::fabs(E1.GetTurns() - E2.GetTurns()) < 0.02);
}

void TestDrag()
{
	Drag D;
	D.Tick(Dt, true, 0.0);
	Report("stretcher: nothing moves before there is a way", D.GetAt() == 0.0 && !D.IsThere() && !D.IsCaught());
	D.Begin(700.0, 420.0);
	int Pulls = 0;
	double Time = 0.0, Fastest = 0.0;
	while (!D.IsCaught() && Time < 60.0)
	{
		D.Tick(Dt, true, 100.0);
		Pulls += D.TakePull() ? 1 : 0;
		Fastest = D.GetSpeed() > Fastest ? D.GetSpeed() : Fastest;
		Time += Dt;
	}
	char Note[96];
	std::snprintf(Note, sizeof(Note), "%d pulls in %.1f s, %.0f cm/s at most", Pulls, Time, Fastest);
	Report("stretcher: comes in pulls as far as the place where it catches", D.IsCaught() && Pulls >= 7 && Pulls <= 10 && Time > 12.0 && Time < 20.0 && Fastest < 100.0, Note);
	for (int i = 0; i < 300; ++i) { D.Tick(Dt, true, 100.0); }
	Report("stretcher: and stays there", std::fabs(D.GetAt() - 420.0) < 0.1 && D.GetSpeed() == 0.0);
	D.Free();
	for (int i = 0; i < 300; ++i) { D.Tick(Dt, false, 100.0); }
	Report("stretcher: lifted over, it waits for his word", !D.IsCaught() && D.GetAt() < 421.0);
	for (int i = 0; i < 300; ++i) { D.Tick(Dt, true, 400.0); }
	Report("stretcher: they do not pull him away from Eli", D.GetAt() < 421.0);
	Time = 0.0;
	while (!D.IsThere() && Time < 60.0) { D.Tick(Dt, true, 100.0); Time += Dt; }
	std::snprintf(Note, sizeof(Note), "%.1f s", Time);
	Report("stretcher: the rest of the way", D.IsThere() && D.GetShare() > 0.99 && Time < 14.0, Note);
	Drag E;
	E.Begin(700.0, 420.0);
	for (int i = 0; i < 40; ++i) { E.Tick(Dt, true, 100.0); }
	const double V = E.GetSpeed();
	for (int i = 0; i < 30; ++i) { E.Tick(Dt, false, 100.0); }
	Report("stretcher: stops within half a second", V > 20.0 && E.GetSpeed() < 0.5);
}

// The mission with somebody who does what he is told; lines take two seconds each.
struct Play
{
	Mission M;
	Input In;
	std::vector<std::string> Said;      // everything in order, with "*" before what is not a line
	std::vector<std::string> Prompts;
	double Speaking = 0.0, Time = 0.0;
	bool bTalkedOver = false, bPromptOver = false, bDone = false;

	void Frame()
	{
		Speaking -= Dt;
		In.bSpoken = Speaking > 0.0;
		Take(M.Tick(Dt, In));
		Time += Dt;
	}
	void Take(const std::vector<Cue>& Cues)
	{
		for (const Cue& C : Cues)
		{
			switch (C.Kind)
			{
			case CueKind::Radio:
			case CueKind::Say:
				bTalkedOver |= Speaking > 0.0;
				Speaking = 2.0;
				Said.push_back(C.Text);
				break;
			case CueKind::Prompt:
				bPromptOver |= Speaking > 0.0;
				Prompts.push_back(C.Text);
				break;
			case CueKind::Clicks: Said.push_back("*clicks" + std::to_string(static_cast<int>(C.Number))); break;
			case CueKind::Knocks: Said.push_back("*knocks" + std::to_string(static_cast<int>(C.Number))); break;
			case CueKind::Tremble: Said.push_back("*tremble"); break;
			case CueKind::Blow: Said.push_back("*blow"); break;
			case CueKind::Slab: Said.push_back("*slab"); break;
			case CueKind::Done: bDone = true; break;
			}
		}
	}
	void For(double S) { for (double t = 0.0; t < S; t += Dt) { Frame(); } }
	bool Until(Step S, double Longest = 90.0)
	{
		for (double t = 0.0; t < Longest && M.GetStep() != S; t += Dt) { Frame(); }
		return M.GetStep() == S;
	}
	int Where(const std::string& What, int From = 0) const
	{
		for (int i = From; i < static_cast<int>(Said.size()); ++i) { if (Said[static_cast<std::size_t>(i)] == What) { return i; } }
		return -1;
	}
	bool Asked(const std::string& Part) const
	{
		for (const std::string& P : Prompts) { if (P.find(Part) != std::string::npos) { return true; } }
		return false;
	}
};

void TestStory()
{
	Play P;
	P.For(14.0);
	Report("story: Theo, Moss and Ruiz speak, then the way is shown", P.Said.size() == 3 && P.Said[0] == "M16_Theo_Two" && P.Prompts.size() == 1 && P.Asked("door of Halloran Court"));
	Report("story: nothing falls while he is far away", P.Where("*blow") < 0 && P.M.GetStep() == Step::Front);
	P.In.ToFront = 7.5;
	P.For(0.1);
	Report("story: he comes round the corner, and it begins", P.M.GetStep() == Step::Shake);
	Report("story: it has been said to the end", P.Until(Step::Listen, 120.0));
	const int Feel = P.Where("M16_Theo_Feel"), Blow = P.Where("*blow"), Else = P.Where("M16_Moss_Else"), Three = P.Where("*clicks3");
	Report("story: he feels it, then it comes", P.Where("*tremble") >= 0 && Feel > P.Where("*tremble") && Blow == Feel + 1);
	Report("story: once for yes, once for hurt, and three times for who is with him", P.Where("*clicks1") > Blow && P.Where("*clicks1", P.Where("M16_Moss_Key")) == P.Where("M16_Moss_Key") + 1 && Three == Else + 1 && P.Where("M16_Moss_Three") == Three + 1);
	Report("story: no help text while they listen for the key", P.Prompts.size() == 1);
	P.For(6.0);
	Report("story: he is told to call and to listen", P.Asked("Call him"));
	P.In.bHeard = true;
	P.For(0.1);
	Report("story: heard, so to the gap", P.M.GetStep() == Step::Gap);
	P.For(9.0);
	Report("story: Ruiz says why it has to be him", P.Where("M16_Ruiz_Gap") > 0 && P.Asked("under the fallen balcony"));
	P.In.bInside = true;
	P.In.ToTheo = 8.0;
	P.For(12.0);
	Report("story: Theo has something to say about the frame", P.M.GetStep() == Step::Reach && P.Where("M16_Theo_Frame") > P.Where("M16_Theo_In"));
	P.In.ToTheo = 2.0;
	P.For(3.0);
	Report("story: beside him, so talk", P.M.GetStep() == Step::Word && P.Asked("Talk to Theo"));
	P.In.bAsked = true;
	P.For(3.0);
	Report("story: the prop", P.M.GetStep() == Step::Prop && P.Asked("Stand the prop"));
	P.In.bStood = true;
	P.For(3.0);
	Report("story: the collar", P.M.GetStep() == Step::Wind && P.Asked("second creak"));
	P.In.Creaks = 1;
	P.For(3.0);
	P.In.Creaks = 2;
	P.For(3.0);
	Report("story: he counts them", P.Where("M16_Theo_One") > 0 && P.Where("M16_Theo_Leave") == P.Where("M16_Theo_One") + 1);
	P.In.Creaks = 0;
	P.In.Kicks = 1;
	P.For(4.0);
	P.In.Creaks = 1;
	P.For(3.0);
	Report("story: it kicks out, he says so and counts from the start", P.Where("M16_Theo_Kick") > 0 && P.Where("M16_Theo_One", P.Where("M16_Theo_Kick")) > 0);
	P.In.Creaks = 2;
	P.In.bHolds = true;
	P.For(5.0);
	P.In.bClear = true;
	P.For(5.0);
	P.In.bSplinted = true;
	P.For(9.0);
	Report("story: held, clear, splinted, and the stretcher comes", P.M.GetStep() == Step::Strap && P.Where("M16_Ruiz_Sled") > P.Where("M16_Theo_Tight") && P.Where("M16_Theo_Tight") > P.Where("M16_Theo_Foot"));
	P.In.bStrapped = true;
	P.For(4.0);
	Report("story: they pull while he holds on", P.M.GetStep() == Step::Pull && P.Asked("and they pull"));
	P.In.Share = 0.6;
	P.In.bCaught = true;
	P.For(16.0);
	Report("story: it catches; in the quiet something knocks, and Theo has heard it before", P.Where("*knocks3") > P.Where("M16_Eli_Caught") && P.Where("M16_Theo_Under") == P.Where("*knocks3") + 1);
	Report("story: how to get it free", P.Asked("over the door frame"));
	P.In.bCaught = false;
	P.For(5.0);
	Report("story: then the ground again, and no staying", P.Where("*tremble", P.Where("*knocks3")) > 0 && P.Where("M16_Theo_Go") > 0);
	P.In.Share = 0.85;
	P.For(1.0);
	Report("story: and behind them the slab comes down", P.Where("*slab") > P.Where("M16_Theo_Go"));
	P.In.Share = 1.0;
	P.In.bThere = true;
	P.For(4.0);
	Report("story: out, after him", P.M.GetStep() == Step::Out && P.Asked("Out, after him"));
	P.In.bOut = true;
	P.For(6.0);
	Report("story: Osei has him, and he wants a word", P.M.GetStep() == Step::Last && P.Where("M16_Osei_Got") > 0 && P.Asked("wants a word"));
	P.In.bEnded = true;
	P.For(0.1);
	Report("story: done, once", P.bDone && P.M.GetStep() == Step::Done);
	Report("story: nobody talked over anybody, no help text over a line", !P.bTalkedOver && !P.bPromptOver);
	int Twice = 0;
	for (std::size_t i = 0; i < P.Said.size(); ++i) { for (std::size_t j = i + 1; j < P.Said.size(); ++j) { Twice += P.Said[i] == P.Said[j] && P.Said[i][0] != '*' && P.Said[i] != "M16_Theo_One" && P.Said[i] != "M16_Theo_Leave" ? 1 : 0; } }
	Report("story: nothing is said twice", Twice == 0);
}

void TestOdd()
{
	Play A;
	A.For(46.0);
	Report("odd: who never goes round the corner feels it all the same", A.M.GetStep() == Step::Shake);
	Play B;
	B.In.ToFront = 5.0;
	B.Until(Step::Listen, 120.0);
	B.In.bInside = true;
	B.In.ToTheo = 8.0;
	B.For(0.1);
	Report("odd: he finds the gap without calling", B.M.GetStep() == Step::Reach);
	Play C;
	C.Take(C.M.GoTo(Step::Pull));
	C.For(4.0);
	Report("odd: the console goes to a step at once", C.M.GetStep() == Step::Pull && C.Said.empty() && C.Asked("and they pull"));
	Play D;
	D.For(20.0);
	D.In.bBusy = true;
	const std::size_t N = D.Prompts.size();
	D.For(24.0);
	Report("odd: no help text while his hands are full", D.Prompts.size() == N);
	Report("names: there and back", StepFromName("wind") == Step::Wind && StepFromName("nonsense") == Step::Done && std::string(StepName(Step::Shake)) == "shake");
}
}  // namespace

int main()
{
	TestProp();
	TestDrag();
	TestStory();
	TestOdd();
	std::printf("mission 1.6: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
