// THE DROP - mission 4.6 "Daylight", all three of them, without the engine.
#include "Mission/TDMission46.h"

#include <algorithm>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::Day46;
using TD::Daylight::Brought;
using TD::Daylight::Ending;
using TD::Daylight::Proof;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }

	struct Play
	{
		Mission M;
		Input In;
		double Time = 0.0, Speaks = 0.0;
		std::vector<std::string> Heard, Did, Asks, Cards;
		std::vector<int> Puts;
		bool bBolt = false, bRope = false, bWall = false, bHurries = false, bLampTouched = true;

		explicit Play(const std::string& Words) : M(Has(Words)) {}
		static Brought Has(const std::string& Words) { Brought B; Read(B, Words); return B; }
		bool Said(const std::string& What) const { return std::find(Heard.begin(), Heard.end(), What) != Heard.end(); }
		int When(const std::string& What) const { const auto It = std::find(Heard.begin(), Heard.end(), What); return It == Heard.end() ? -1 : static_cast<int>(It - Heard.begin()); }
		int Times(const std::string& What) const { return static_cast<int>(std::count(Did.begin(), Did.end(), What)); }

		void Take(const std::vector<Cue>& Cues)
		{
			for (const Cue& C : Cues)
			{
				switch (C.Kind)
				{
				case CueKind::Say: case CueKind::There: case CueKind::Radio: case CueKind::Far: Heard.push_back(C.Text); Speaks = 2.0; break;
				case CueKind::Prompt: Asks.push_back(C.Text); break;
				case CueKind::Card: Cards.push_back(C.Text); break;
				case CueKind::Looks: Did.push_back("Looks"); break;
				case CueKind::Shows: Did.push_back("Shows " + C.Text); break;
				case CueKind::Rings: Did.push_back("Rings"); break;
				case CueKind::Next: Did.push_back("Next"); break;
				case CueKind::Bolt: Did.push_back("Bolt"); bBolt = true; break;
				case CueKind::Rope: Did.push_back("Rope"); bRope = true; break;
				case CueKind::Goes: Did.push_back("Goes"); break;
				case CueKind::Dusk: Did.push_back("Dusk"); break;
				case CueKind::Wall: Did.push_back("Wall"); bWall = true; break;
				case CueKind::Done: Did.push_back("Done"); break;
				}
			}
		}
		void Tick()
		{
			const double Dt = 1.0 / 30.0;
			Time += Dt;
			Speaks -= Dt;
			In.bSpoken = Speaks > 0.0;
			In.Put = -1;
			if (M.GetStep() == Step::Things)
			{
				// whoever plays badly wants the box first
				for (int I = bHurries ? 3 : 0; I >= 0 && I < 4; I += bHurries ? -1 : 1) { if (M.MayPut(static_cast<Proof>(I)) && (bHurries || !In.bSpoken)) { In.Put = I; break; } }
				if (bHurries && In.Put < 0) { In.Put = 3; }
			}
			In.bAtEdge = M.GetStep() == Step::Edge && M.GetClock() > 6.0;
			In.bBolt = bBolt && M.GetStep() == Step::Bolt && M.GetClock() > 2.0;
			In.bClip = bRope && M.GetStep() == Step::Clip && M.GetClock() > 2.0;
			In.bLamp = bLampTouched;
			if (bWall && M.GetStep() == Step::Night) { In.WallFor = In.WallFor > 0.0 ? 0.0 : (Time > 0.0 ? WallLeft() : 0.0); }
			bool Was[4];
			for (int I = 0; I < 4; ++I) { Was[I] = M.IsDown(static_cast<Proof>(I)); }
			Take(M.Tick(Dt, In));
			for (int I = 0; I < 4; ++I) { if (!Was[I] && M.IsDown(static_cast<Proof>(I))) { Puts.push_back(I); } }
		}
		double WallLeft() { WallClock += 1.0 / 30.0; return WallClock > 18.0 ? 1.0 : 0.0; }
		double WallClock = 0.0;
		bool Until(Step S, double Longest = 400.0) { for (double T = 0.0; T < Longest && M.GetStep() < S; T += 1.0 / 30.0) { Tick(); } return M.GetStep() >= S; }
	};
}

int main()
{
	{
		Play P("full");
		Check("a1", P.Until(Step::Done) && P.Times("Done") == 1 && P.Times("Next") == 1, "with everything: from the cellar to the lights");
		Check("a2", P.Cards.size() == 2 && P.Cards[0] == "NINE DAYS LATER" && P.Cards[1] == "MARCH", "nine days, and then a spring");
		Check("a3", P.Puts == std::vector<int>({0, 1, 2, 3}), "four things, the box the last of them");
		Check("a4", P.Said("M46_Lyle_Clerk") && P.When("M46_Lyle_Harker") < P.When("M46_Lyle_Clerk") && P.Said("M46_Lena_Beside") && !P.Said("M46_Lena_Oil"), "the town clerk, to his face; and the stone is laid beside the stairs");
		Check("a5", P.When("M46_Lyle_Asks") > P.When("M46_Lena_Nine") && P.When("M46_Carrick_Ring") == P.When("M46_Lyle_Asks") + 1 && P.Times("Rings") == 1, "one question, and he would like to ring somebody");
		Check("a6", P.Said("M46_Ruiz_Two") && P.Said("M46_Hana_Charged") && P.Said("M46_Lena_Official") && !P.Said("M46_Hana_Sued") && P.Said("M46_Lyle_Names"), "charged, and the first line of it official; and nineteen people did die");
		Check("a7", P.Times("Shows page") + P.Times("Shows ring") + P.Times("Shows plate") == 0 && P.Times("Bolt") == 1 && P.Times("Rope") == 1 && P.Times("Goes") == 0, "nothing is missing on the table; he drills and clips in");
		Check("a8", P.Times("Dusk") == 1 && P.Times("Wall") == 1 && P.Said("M46_Eli_Leave"), "and the lamp stays on");
		std::printf("       with everything it takes %.0f s\n", P.Time);
	}
	{
		Play P("partial");
		Check("b1", P.Until(Step::Done) && P.M.Which() == Ending::Sued, "with half of it");
		Check("b2", P.Puts == std::vector<int>({1, 3}) && P.Times("Shows page") == 1 && P.Times("Shows plate") == 1 && P.Said("M46_Eli_NoPage") && P.Said("M46_Lena_NoPlate") && P.When("M46_Lena_NoPlate") < P.When("M46_Lyle_Lunch"), "somebody sees the gaps on the table before the box is put into the last one");
		Check("b3", P.Said("M46_Lyle_Grout") && P.Said("M46_Hana_Sued") && P.Said("M46_Lena_NoForm") && P.Times("Bolt") == 1 && !P.Said("M46_Lyle_Names"), "the grout stops, nobody is charged, and they rig it all the same");
	}
	{
		Play P("minimal");
		Check("c1", P.Until(Step::Done) && P.M.Which() == Ending::Delayed && P.Cards.size() == 2 && P.Cards[1] == "SIX WEEKS LATER", "with nothing but the box");
		Check("c2", P.Said("M46_Lena_Weeks") && P.Said("M46_Theo_Lena") && P.Times("Goes") == 1 && P.Times("Bolt") == 0 && P.Times("Rope") == 0 && P.Said("M46_Lena_Free"), "six weeks, and she goes down alone");
		Check("c3", P.Puts == std::vector<int>({3}) && P.Times("Shows page") == 1 && P.Times("Shows ring") == 1 && P.Times("Shows plate") == 1 && P.Said("M46_Lena_Oil"), "one thing on a table for four");
		int Prompts = 0;
		for (const std::string& A : P.Asks) { Prompts += A.find("bolt") != std::string::npos || A.find("Clip") != std::string::npos ? 1 : 0; }
		Check("c4", Prompts == 0, "and nothing asks him to come along");
	}
	{
		Play P("full");
		P.bHurries = true;
		Check("e1", P.Until(Step::Stairs) && P.Puts.back() == 3 && P.Puts.size() == 4, "whoever wants to begin with the box cannot");
		bool bAll = true;
		for (int I = 0; I <= static_cast<int>(Step::Night); ++I)
		{
			for (const char* W : {"full", "partial", "minimal"})
			{
				Play Q(W);
				Q.Take(Q.M.GoTo(static_cast<Step>(I)));
				if (static_cast<Step>(I) == Step::Things) { Q.Take(Q.M.GoTo(Step::Things)); }
				bAll &= Q.Until(Step::Done) && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I);
				if (!bAll) { std::printf("       %s from %s stops at %s\n", W, StepName(static_cast<Step>(I)), StepName(Q.M.GetStep())); break; }
			}
		}
		Check("e2", bAll, "from every step to the end, in all three");
		Play L("minimal");
		L.bLampTouched = false;
		Check("e3", L.Until(Step::Done), "whoever does not touch the lamp has left it on as well");
	}
	std::printf("%d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
