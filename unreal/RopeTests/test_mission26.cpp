// Mission 2.6 "Flood Pulse": the water's own clock, who may stand where, and the mission from the rope to the opening. Offline, no engine.
#include "../Source/TheDrop/Mission/TDMission26.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::FloodPulse;

namespace
{
int Passed = 0, Failed = 0;
void Check(bool bOk, const char* What)
{
	std::printf("%s %s\n", bOk ? "[PASS]" : "[FAIL]", What);
	(bOk ? Passed : Failed)++;
}

// Somebody who plays it: speaks for as long as a sentence takes, and does what the test tells it.
struct Player
{
	Mission M;
	Input In;
	std::vector<std::string> Said;
	std::vector<int> Hours;
	std::vector<Cue> All;
	double Time = 0.0, Flood = -1.0, Speaks = 0.0, Hour = 0.0;
	bool bHerLamp = true, bSleeps = false, bSheIsUp = false, bCanAnswer = false;

	void Run(double Seconds)
	{
		const double Dt = 0.05;
		for (double S = 0.0; S < Seconds; S += Dt)
		{
			Time += Dt;
			if (Flood >= 0.0) { Flood += Dt; }
			Speaks = (std::max)(0.0, Speaks - Dt);
			In.bSpoken = Speaks > 0.0;
			if (M.GetStep() == Step::Wait) { In.Level = M.GetScene() == Scene::Second ? SecondPulse(M.GetSceneClock()) : LevelInHour(Hour); }
			else if (M.GetStep() == Step::Down) { In.Level = LevelInHour(9.0); }
			else { In.Level = Flood >= 0.0 ? LevelAfter(Flood) : -1.0; }
			In.bGantryGone = In.bGantryGone || In.Level > GantryGoes;
			for (const Cue& C : M.Tick(Dt, In))
			{
				All.push_back(C);
				switch (C.Kind)
				{
				case CueKind::Say: Said.push_back(C.Text); Speaks = 2.2; break;
				case CueKind::Flood: Flood = 0.0; break;
				case CueKind::Hour: Hours.push_back(static_cast<int>(C.Number)); Hour = C.Number; In.bChalk = In.bCandle = false; break;
				case CueKind::HerLamp: bHerLamp = C.Number > 0.5; break;
				case CueKind::SheGoes: bSheIsUp = true; break;
				case CueKind::Ask: bCanAnswer = true; break;
				case CueKind::NoAnswer: bCanAnswer = false; In.bAnswers = false; break;
				case CueKind::Sleep: bSleeps = true; break;
				case CueKind::Wake: bSleeps = false; break;
				default: break;
				}
			}
		}
	}
	bool Heard(const char* Line) const { return std::find(Said.begin(), Said.end(), Line) != Said.end(); }
	bool Until(Step S, double Most) { while (M.GetStep() != S && Most > 0.0) { Run(0.5); Most -= 0.5; } return M.GetStep() == S; }
	bool UntilScene(Scene S, double Most) { while ((M.GetStep() != Step::Wait || M.GetScene() != S) && Most > 0.0) { Run(0.5); Most -= 0.5; } return M.GetStep() == Step::Wait && M.GetScene() == S; }
	int Times(const char* Line) const { return static_cast<int>(std::count(Said.begin(), Said.end(), Line)); }
};

void Arrives(Player& P)
{
	P.Run(12.0);
	P.In.bInHouse = true;
	P.Run(8.0);
	P.In.bLines = true;
	P.Run(8.0);
	P.In.bPacket = true;
	P.Run(10.0);
	P.In.bScratch = true;
}
}  // namespace

int main()
{
	// ---- the water
	{
		Check(LevelAfter(0.0) < 0.0 && LevelAfter(92.0) < 0.0, "for a minute and a half the floor stays dry");
		bool bRises = true;
		for (double S = 96.0; S < 400.0; S += 0.5) { bRises = bRises && LevelAfter(S + 0.5) >= LevelAfter(S) - 1e-9; }
		Check(bRises, "then it only rises");
		Check(std::fabs(LevelAfter(500.0) - FirstCrest) < 1e-9, "and stands at its first height");
		Check(LevelAfter(174.0) >= GantryFloor - 1e-9 && FirstCrest > GantryGoes, "the bench on the gantry goes under");
		Check(FirstCrest > Scratch && FirstCrest < LoftFloor, "the scratch goes under, the loft does not");
		Check(SecondCrest > LoftFloor && SecondCrest < LoftFloor + 0.05, "the second time it comes over the loft's floor, by a finger");
		Check(std::fabs(SecondPulse(0.0) - 3.30) < 1e-9 && std::fabs(SecondPulse(90.0) - SecondCrest) < 1e-9, "the third hour begins below and ends at that height");
		Check(LevelInHour(9.0) < 0.3 && LevelInHour(9.0) > 0.0, "after nine hours it is ankle deep");
		Check(LevelInHour(7.0) < LevelInHour(6.0) && LevelInHour(6.0) < LevelInHour(5.0), "it goes down for the rest of the night");
		double Fastest = 0.0;
		for (double S = 96.0; S < 290.0; S += 1.0) { Fastest = (std::max)(Fastest, LevelAfter(S + 1.0) - LevelAfter(S)); }
		Check(Fastest < 0.05, "a ladder is faster than the water");
	}
	// ---- who may stand in it
	{
		Check(FootingIn(0.0, 2.0) == Footing::Dry, "no water, no trouble");
		Check(FootingIn(0.3, 1.4) == Footing::Wades, "ankles and shins: he wades");
		Check(FootingIn(0.5, 1.4) == Footing::Pushed, "knee deep in that current: it pushes him");
		Check(FootingIn(0.8, 1.4) == Footing::Taken, "thigh deep in it: it takes him");
		Check(FootingIn(1.0, 0.1) == Footing::Wades, "waist deep in still water he can stand");
		Check(FootingIn(1.4, 0.0) == Footing::Taken, "over his chest nobody stands");
		const double Knee = 122.0;
		Check(FootingIn(LevelAfter(Knee), CurrentAfter(Knee)) == Footing::Pushed, "when it is at his knees he can still get to the ladder");
		double Gone = 0.0;
		for (double S = 96.0; S < 290.0 && Gone <= 0.0; S += 0.5) { if (FootingIn(LevelAfter(S), CurrentAfter(S)) == Footing::Taken) { Gone = S; } }
		Check(Gone > 125.0 && Gone < 137.0, "about two minutes after the first sign it is too late");
	}
	// ---- the whole of it, with both bags, and he answers
	{
		Player P;
		Arrives(P);
		Check(P.Heard("M26_Priya_Joyce") && P.Heard("M26_Eli_Joyce"), "nobody upstairs any more");
		Check(P.Until(Step::Signs, 60.0), "after the three marks it begins");
		Check(P.Heard("M26_Priya_Sit"), "she has said where one would sit");
		Check(P.Flood >= 0.0 && P.Flood < 1.0, "the water's clock starts with the first sign");
		Check(P.Until(Step::Up, 40.0), "then up");
		P.Run(4.0);
		Check(P.bSheIsUp && P.Heard("M26_Priya_Up") && !P.Heard("M26_Priya_Look"), "she goes first, and she knows where");
		P.Run(14.0);
		P.In.Handed = 1; P.In.bCamp = true;
		P.Run(20.0);
		P.In.Handed = 2;
		P.Run(5.0);
		Check(P.Heard("M26_Priya_Camp") && P.Heard("M26_Priya_Both") && P.Flood < 96.0, "both bags are up there before the floor is wet");
		P.In.bHeIsUp = true;
		Check(P.Until(Step::Rise, 2.0), "he is up");
		Check(P.Until(Step::Wait, 300.0), "the water stands");
		Check(P.Heard("M26_Eli_Pump") && P.Heard("M26_Priya_Bench") && P.Heard("M26_Priya_Hebden") && P.Heard("M26_Priya_Nine"), "the pump, the bench, Mr Hebden, and how long");
		Check(P.M.GetScene() == Scene::Lamps && P.Hours.back() == 1, "the first hour");
		P.Run(30.0);
		Check(P.M.GetScene() == Scene::Lamps && !P.Heard("M26_Priya_Dark"), "nothing goes on while his lamp is on");
		P.In.bLamp = false;
		P.Run(4.0);
		Check(!P.bHerLamp && !P.Heard("M26_Priya_Dark"), "hers goes out too, and for a while nobody says a word");
		Check(P.UntilScene(Scene::Cold, 60.0) && P.Heard("M26_Priya_Hand"), "the second hour");
		P.Run(20.0);
		P.In.bTogether = true;
		Check(P.UntilScene(Scene::Second, 60.0) && P.Heard("M26_Eli_Foil") && !P.Heard("M26_Priya_Physics"), "the third, after the foil bag");
		P.In.bLamp = true; P.In.bTogether = false;
		P.Run(30.0);
		P.In.bBagHigh = true;
		P.Run(39.0);
		Check(P.In.Level > LoftFloor && P.Heard("M26_Eli_Boots") && P.bCanAnswer, "it is over his boots, and she wants to hear something");
		P.In.bAnswers = true;
		P.Run(12.0);
		Check(P.Heard("M26_Eli_Under"), "beans on toast");
		Check(P.UntilScene(Scene::Candle, 80.0) && P.Heard("M26_Priya_Holds"), "it holds; the fifth hour");
		P.Run(12.0);
		P.In.bChalk = true;
		P.Run(6.0);
		P.In.bCandle = true;
		P.Run(8.0);
		Check(P.Heard("M26_Eli_Stub") && !P.bHerLamp, "the stub burns, her lamp is off");
		P.In.bHot = true;
		Check(P.UntilScene(Scene::Mother, 60.0) && P.Heard("M26_Eli_Tin"), "the sixth, after the tin");
		P.In.bAnswers = false;
		P.Run(9.5);
		Check(P.bCanAnswer && P.M.IsAsked(), "she asks whether he has waited before");
		P.In.bAnswers = true;
		Check(P.UntilScene(Scene::Dark, 80.0) && P.Heard("M26_Eli_Up") && !P.Heard("M26_Priya_Fill"), "his mother's film; the seventh");
		P.In.bAnswers = false;
		P.Run(18.0);
		P.In.bAnswers = true;
		Check(P.UntilScene(Scene::Sleep, 80.0) && P.Heard("M26_Priya_Cross") && !P.Heard("M26_Priya_Loud"), "whom she knows; the eighth");
		P.Run(9.5);
		Check(P.bSleeps, "he sleeps");
		Check(P.Until(Step::Down, 60.0) && !P.bSleeps && P.Heard("M26_Priya_No"), "and wakes up because it is quiet");
		P.In.bLamp = true; P.In.bIsDown = true;
		P.Run(14.0);
		P.In.bOpening = true;
		Check(P.Until(Step::Done, 90.0), "the opening, and the river behind it");
		Check(P.M.WasAnswered(0) && P.M.WasAnswered(1) && P.M.WasAnswered(2), "he has answered every time");
		Check(P.Hours == std::vector<int>({1, 2, 3, 5, 6, 7, 8}), "seven scenes, at the right hours");
		bool bOnce = true;
		for (const std::string& L : P.Said) { bOnce = bOnce && P.Times(L.c_str()) == 1; }
		Check(bOnce, "nobody says anything twice");
		Check(P.Time > 420.0 && P.Time < 900.0, "between seven and fifteen minutes of talking and waiting");
	}
	// ---- without the camp bag, and he keeps quiet
	{
		Player P;
		P.Run(12.0);
		P.In.bInHouse = true;
		P.In.bLines = true;
		Check(P.Until(Step::Signs, 200.0), "whoever does not look round is not waited for");
		Check(P.Until(Step::Up, 40.0), "up");
		P.Run(5.0);
		Check(P.Heard("M26_Priya_Look") && !P.Heard("M26_Priya_Up"), "then she has to find the place herself");
		P.Run(15.0);
		P.In.Handed = 1; P.In.bCamp = false;
		P.Run(60.0);
		P.In.bInWater = true;
		P.Run(5.0);
		Check(P.Heard("M26_Priya_Rope") && P.Heard("M26_Eli_Cold") && P.Heard("M26_Priya_Leave"), "a bag of rope, and wet legs");
		P.In.bInWater = false;
		P.In.bHeIsUp = true;
		Check(P.Until(Step::Wait, 300.0), "they wait all the same");
		P.In.bLamp = false;
		Check(P.UntilScene(Scene::Cold, 60.0), "the second hour");
		P.Run(5.0);
		P.In.bTogether = true;
		Check(P.UntilScene(Scene::Second, 60.0) && P.Heard("M26_Priya_Physics") && !P.Heard("M26_Eli_Foil"), "back to back");
		P.In.bLamp = true; P.In.bBagHigh = true; P.In.bTogether = false;
		Check(P.UntilScene(Scene::Candle, 200.0) && P.Heard("M26_Priya_Counts"), "he says nothing, so she counts");
		P.Run(10.0);
		P.In.bChalk = true;
		Check(P.UntilScene(Scene::Mother, 60.0) && !P.Heard("M26_Priya_Tin"), "a line, and no hot water");
		Check(P.UntilScene(Scene::Dark, 80.0) && P.Heard("M26_Priya_Fill") && !P.Heard("M26_Eli_Mum"), "that is all right, he does not have to fill it");
		Check(P.UntilScene(Scene::Sleep, 80.0) && P.Heard("M26_Eli_Loud") && !P.Heard("M26_Priya_Number"), "he has heard nothing");
		Check(P.Until(Step::Down, 90.0), "the water has gone down");
		P.In.bIsDown = P.In.bOpening = true;
		Check(P.Until(Step::Done, 90.0), "done");
		Check(!P.M.WasAnswered(0) && !P.M.WasAnswered(1) && !P.M.WasAnswered(2), "he has not answered once");
	}
	// ---- the console, and after the water has taken him
	{
		Player P;
		for (const Cue& C : P.M.GoTo(Step::Signs)) { if (C.Kind == CueKind::Flood) { P.Flood = 0.0; } }
		Check(P.Flood >= 0.0 && P.M.GetStep() == Step::Signs, "back to the first sign, with a new clock");
		Check(P.Until(Step::Up, 40.0), "and on from there");
		P.M.GoTo(Step::Wait, Scene::Dark);
		Check(P.M.GetScene() == Scene::Dark, "to one scene of the wait");
		Check(StepFromName("rise") == Step::Rise && SceneFromName("mother") == Scene::Mother && StepFromName("x") == Step::Done && SceneFromName("x") == Scene::Count, "names");
		bool bNames = true;
		for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
		for (int I = 0; I < static_cast<int>(Scene::Count); ++I) { bNames = bNames && SceneFromName(SceneName(static_cast<Scene>(I))) == static_cast<Scene>(I); }
		Check(bNames, "every name leads back to its step");
	}
	// ---- help texts: in a hurry they come at once, in a question they do not
	{
		Player P;
		Arrives(P);
		P.Until(Step::Up, 90.0);
		P.All.clear();
		P.Run(3.0);
		bool bHelp = false;
		for (const Cue& C : P.All) { bHelp = bHelp || (C.Kind == CueKind::Prompt && C.Text.find("ladder") != std::string::npos); }
		Check(bHelp, "with the water at the door the help text does not wait");
		P.M.GoTo(Step::Wait, Scene::Mother);
		P.Said.clear();
		while (!P.M.IsAsked()) { P.Run(0.5); }
		P.All.clear();
		P.Run(8.0);
		bool bQuiet = true;
		for (const Cue& C : P.All) { bQuiet = bQuiet && C.Kind != CueKind::Prompt; }
		Check(bQuiet, "nobody explains a question");
	}
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
