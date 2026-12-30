// THE DROP - mission 4.5 "The Way Back Up" from a white floor to the edge, without the engine.
#include "Mission/TDMission45.h"

#include <algorithm>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::Up45;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }

	struct Play
	{
		Mission M;
		Input In;
		double Time = 0.0, Speaks = 0.0, HangAt = 0.25, CallIn = 0.0, FallsAt = 0.0;
		std::vector<std::string> Heard, Did, Asks, Cards;
		int Mend = 0, Nexts = 0;
		bool bMayClimb = false, bTurns = false, bAwake = true, bHooked = false;

		explicit Play(const TD::WayUp::Bag& Has = TD::WayUp::Bag()) : M(Has) { In.Has = Has; }
		bool Said(const std::string& What) const { return std::find(Heard.begin(), Heard.end(), What) != Heard.end(); }
		int When(const std::string& What) const { const auto It = std::find(Heard.begin(), Heard.end(), What); return It == Heard.end() ? -1 : static_cast<int>(It - Heard.begin()); }
		int Times(const std::string& What) const { return static_cast<int>(std::count(Did.begin(), Did.end(), What)); }
		int Asked(const std::string& Part) const { int N = 0; for (const std::string& S : Asks) { N += S.find(Part) != std::string::npos ? 1 : 0; } return N; }

		void Take(const std::vector<Cue>& Cues)
		{
			for (const Cue& C : Cues)
			{
				switch (C.Kind)
				{
				case CueKind::Say: case CueKind::There: case CueKind::Radio: case CueKind::Far: Heard.push_back(C.Text); Speaks = 1.9; break;
				case CueKind::Prompt: Asks.push_back(C.Text); break;
				case CueKind::Card: Cards.push_back(C.Text); break;
				case CueKind::Goes: Did.push_back("Goes"); break;
				case CueKind::Nods: break;
				case CueKind::Still: Did.push_back("Still"); break;
				case CueKind::Water: Did.push_back("Water"); FallsAt = Time; break;
				case CueKind::Climb: Did.push_back("Climb"); bMayClimb = true; break;
				case CueKind::Cut: Cards.push_back(C.Text); In.Up = 0.0; bMayClimb = false; break;
				case CueKind::Turns: Did.push_back("Turns"); bTurns = true; break;
				case CueKind::Comes: Did.push_back("Comes"); break;
				case CueKind::Next: ++Nexts; break;
				case CueKind::Chord: Did.push_back("Chord"); break;
				case CueKind::Rises: Did.push_back("Rises"); break;
				case CueKind::Dim: Did.push_back("Dim"); break;
				case CueKind::Bright: Did.push_back("Bright"); break;
				case CueKind::Stone: Did.push_back("Stone"); break;
				case CueKind::Echo: Did.push_back("Echo"); break;
				case CueKind::Answer: Did.push_back("Answer"); break;
				case CueKind::Hook: Did.push_back("Hook"); bHooked = true; break;
				case CueKind::Hoist: Did.push_back("Hoist"); break;
				case CueKind::Lamp: Did.push_back("Lamp"); break;
				case CueKind::Holds: Did.push_back("Holds " + C.Text); break;
				case CueKind::Done: Did.push_back("Done"); break;
				}
			}
		}
		void Tick(double Dt = 0.05)
		{
			Time += Dt;
			Speaks -= Dt;
			CallIn -= Dt;
			In.bSpoken = Speaks > 0.0;
			const Step Now = M.GetStep();
			const double C = M.GetClock();
			In.Calls = 0;
			In.bSwept = false;
			if (bAwake)
			{
				if (Now == Step::Falls && M.Floor() > HangAt) { In.bHangs = true; }
				if (Now == Step::Free && bMayClimb) { In.bHangs = true; In.Up += 0.35 * Dt; }
				if (Now == Step::Bolt && bTurns && C > 14.0) { In.Mend = Mend; In.bOverSill = C > 40.0; }
				if (Now == Step::Chapel) { In.bAtYard = Times("Rises") > 0 && C > 30.0; }
				if (Now == Step::Yard) { In.Deep = 0.6; In.bAtSteps = C > 12.0; }
				if (Now == Step::Steps) { In.bSwept = C > 6.0 && C < 6.0 + Dt; In.bAtTop = C > 40.0; }
				if (Now == Step::Row) { In.Along = std::min(1.0, C / 50.0); In.bAtRope = In.Along >= 1.0; In.Deep = 0.7; }
				if (Now == Step::Call && !In.bSpoken && CallIn <= 0.0 && C > 2.0) { In.Calls = 1; CallIn = 5.0; }
				if (Now == Step::Hook && bHooked) { In.bHookHers = In.bHookHers || C > 12.0; In.bHookHis = In.bHookHers && C > 16.0; }
				if (Now == Step::Over) { In.Hoisted = std::min(1.0, C / 20.0); }
				if (Now == Step::Light) { In.bLooksBack = C > 22.0; }
			}
			Take(M.Tick(Dt, In));
		}
		void Run(double Most = 1500.0) { while (Time < Most && M.GetStep() != Step::Done) { Tick(); } }
	};
	TD::WayUp::Bag With(std::initializer_list<const char*> Names) { TD::WayUp::Bag B; for (const char* N : Names) { TD::WayUp::Takes(B, N); } return B; }
}

int main()
{
	{
		Play P(With({"Core", "Drill", "Food", "Batteries", "Aid"}));
		P.Run();
		std::printf("   the whole of it takes %.0f s, %zu lines; the cards:", P.Time, P.Heard.size());
		for (std::string C : P.Cards) { std::replace(C.begin(), C.end(), '\n', ' '); std::printf("  %s", C.c_str()); }
		std::printf("\n");
		Check("a_whole", P.M.GetStep() == Step::Done && P.Time > 330.0 && P.Time < 700.0 && P.Times("Done") == 1 && P.Nexts == 2, "three places, and the edge");
		Check("a_cards", P.Cards.size() == 4 && P.Cards[0].substr(0, 5) == "566 M" && P.Cards[1].substr(0, 5) == "426 M" && P.Cards[2].substr(0, 5) == "113 M" && P.Cards[3].substr(0, 4) == "40 M", "four cards, each of them higher");
		Check("a_story", P.When("M45_Eli_Prints") > P.When("M45_Eli_Over") && P.When("M45_Lena_RopeFree") > P.When("M45_Eli_Yours") && P.When("M45_Eli_New") > P.When("M45_Lena_Seven") && P.When("M45_Ruiz_Again") > P.When("M45_Eli_Moss") && P.When("M45_Eli_Leave") > P.When("M45_Moss_Off"), "one thing after the other");
		Check("a_things", P.Times("Bright") == 1 && P.Times("Holds Core") == 1 && P.Times("Comes") == 0 && P.Said("M45_Lena_Aid") && !P.Said("M45_Lena_Sock") && P.Said("M45_Eli_Flapjack") && !P.Said("M45_Eli_Tea"), "what he has taken along is good for something");
		Check("a_once", std::all_of(P.Heard.begin(), P.Heard.end(), [&P](const std::string& L) { return std::count(P.Heard.begin(), P.Heard.end(), L) == 1; }), "no line twice");
		Check("a_echo", P.Times("Echo") == 3 && P.Times("Answer") == 1, "twice it is only the wall");
		Check("a_dawn", P.M.GetWay().Time() > "06:45" && P.M.GetWay().Time() < "08:00", "and it is morning");
	}
	{
		Play P;
		P.Mend = 2;
		P.Run();
		Check("b_nothing", P.M.GetStep() == Step::Done && P.Times("Comes") == 1 && P.Said("M45_Eli_Gone") && P.Times("Bright") == 0 && P.Said("M45_Eli_Dark") && P.Said("M45_Lena_Sock") && P.Times("Holds Card") == 1, "with nothing in the bag it goes too, and nobody forgets it");
	}
	{
		Play P(With({"Stove", "Slate", "Rope"}));
		P.Mend = 1;
		P.Run();
		Check("c_other", P.M.GetStep() == Step::Done && P.Said("M45_Eli_Tea") && P.Said("M45_Eli_Sling") && P.Times("Holds Slate") == 1 && P.Times("Comes") == 0, "tea, a sling, and a slate");
	}
	{
		// he does not hang himself on it: the water comes to his chest, and no further
		Play P;
		P.HangAt = 9.0;
		double Most = 0.0;
		while (P.Time < 300.0 && P.M.GetStep() < Step::Bolt) { P.Tick(); Most = std::max(Most, P.M.Floor()); }
		std::printf("   the water on the white floor stands at %.2f m when he goes, he is told %d times\n", Most, P.Asked("hang yourself"));
		Check("d_floor", P.M.GetStep() == Step::Bolt && Most > 0.20 && Most <= 1.2 && P.Asked("hang yourself") >= 1, "he may stand in it, and is told that he need not");
	}
	{
		bool bAll = true;
		for (int I = 0; I < static_cast<int>(Step::Done); ++I)
		{
			Play P(With({"Drill"}));
			P.Take(P.M.GoTo(static_cast<Step>(I)));
			if (I > static_cast<int>(Step::Hook)) { P.In.bHookHers = P.In.bHookHis = true; }
			P.Run();
			if (P.M.GetStep() != Step::Done) { bAll = false; std::printf("   from %s it stops at %s\n", StepName(static_cast<Step>(I)), StepName(P.M.GetStep())); }
			if (StepFromName(StepName(static_cast<Step>(I))) != static_cast<Step>(I)) { bAll = false; }
		}
		Check("e_goto", bAll, "it can be begun anywhere, and ends");
		Check("e_places", PlaceOf(Step::Sill) == Place::Floor && PlaceOf(Step::Chapel) == Place::Street && PlaceOf(Step::Row) == Place::Street && PlaceOf(Step::End) == Place::Rim, "each step has its level");
	}
	{
		Play P;
		bool bRange = true;
		while (P.Time < 900.0 && P.M.GetStep() != Step::Done) { P.Tick(); const double F = P.M.GetFear(); bRange = bRange && F >= 0.0 && F <= 1.0; }
		Check("f_range", bRange, "his fear stays between nothing and all of it");
	}
	std::printf("mission 4.5: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
