// THE DROP - mission 4.4 "Storm" from under the cliff to the first rope, without the engine. The river and his hands are TDHaul44.
#include "Mission/TDHaul44.h"
#include "Mission/TDMission44.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::Storm44;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }

	struct Play
	{
		Mission M;
		Input In;
		TD::Haul44::River R{9u};
		TD::Haul44::Hauler H;
		double Time = 0.0, Speaks = 0.0, Heard_ = 0.0, UpIn = -1.0, PickIn = 0.0;
		std::vector<std::string> Heard, Did, Asks;
		std::vector<Thing> Wants = {Thing::Core, Thing::Drill, Thing::Bag, Thing::Food};
		bool bMayUnder = false, bRings = false, bSpread = false, bRope = false, bListens = true, bAwake = true, bWasHum = false;
		std::size_t Next = 0;

		Play() { H.Put(StartsAt, StartsAt); }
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
				case CueKind::Say: case CueKind::There: case CueKind::Radio: Heard.push_back(C.Text); Speaks = 1.9; break;
				case CueKind::Prompt: Asks.push_back(C.Text); break;
				case CueKind::Under: bMayUnder = true; break;
				case CueKind::Cut: Did.push_back("Cut"); H.Put(C.Count, C.Count); break;
				case CueKind::Rings: Did.push_back("Rings"); bRings = true; break;
				case CueKind::Spread: Did.push_back("Spread"); bSpread = true; break;
				case CueKind::Tells: Did.push_back("Tells " + C.Text); break;
				case CueKind::Rope: Did.push_back("Rope"); bRope = true; break;
				case CueKind::Out: Did.push_back("Out"); break;
				case CueKind::Done: Did.push_back("Done"); break;
				}
			}
		}
		void Tick(double Dt = 0.05)
		{
			Time += Dt;
			Speaks -= Dt;
			PickIn -= Dt;
			In.bSpoken = Speaks > 0.0;
			const Step Now = M.GetStep();
			In.bPulled = In.bSwept = In.bHeld = false;
			In.Turned = -1;
			if (bAwake)
			{
				if (Now == Step::Lake && bMayUnder) { In.bUnder = true; }
				if (Now == Step::Pull || Now == Step::Smudge)
				{
					R.Tick(Dt, M.Rising(H.Left()));
					Heard_ = R.Hums() > 0.0 ? Heard_ + Dt : 0.0;
					TD::Haul44::Hands W;
					W.bHold = (bListens && Heard_ > 0.4) || H.Tired() > 0.9;
					W.bPull = !W.bHold;
					const TD::Haul44::Did D = H.Tick(Dt, W, R, std::ceil((H.Left() + 0.01) / 10.0) * 10.0);
					In.bPulled = D == TD::Haul44::Did::Pulled;
					In.bSwept = D == TD::Haul44::Did::Swept;
					In.bHeld = bWasHum && R.Hums() <= 0.0 && bListens;
					bWasHum = R.Hums() > 0.0;
					In.Left = H.Left();
					In.Tired = H.Tired();
					if (H.Left() <= 0.0) { UpIn = UpIn < 0.0 ? 3.0 : UpIn - Dt; In.bUp = UpIn < 0.1; }
				}
				if (Now == Step::Bank && bRings) { In.bPhone = true; }
				if (Now == Step::Leave && bSpread && Speaks < -0.4 && PickIn <= 0.0)
				{
					PickIn = 1.6;
					if (Next < Wants.size()) { In.Turned = static_cast<int>(Wants[Next]); In.Pack.Turn(Wants[Next]); ++Next; }
					else if (bRope) { In.bClips = true; }
				}
				if (Now == Step::Lamp) { In.bLooksBack = M.GetClock() > 5.0; }
			}
			Take(M.Tick(Dt, In));
		}
		void Run(double Most = 1500.0) { while (Time < Most && M.GetStep() != Step::Done) { Tick(); } }
	};
}

int main()
{
	{
		Load L;
		const bool bNone = L.Says() == "4 h 50" && !L.IsLate();
		for (int I = 0; I < Things; ++I) { L.Turn(static_cast<Thing>(I)); }
		std::printf("   with all of it %s, %.1f kg\n", L.Says().c_str(), L.Kg());
		const bool bAll = L.IsLate();
		L.Turn(Thing::Rope);
		std::printf("   without the wet rope %s\n", L.Says().c_str());
		const bool bFits = !L.IsLate();
		L.Turn(Thing::Rope);
		L.Turn(Thing::Drill);
		L.Turn(Thing::Bag);
		Check("l_load", bNone && bAll && bFits && !L.IsLate(), "one cannot have all of it, but nearly");
	}
	{
		Play P;
		P.Run();
		std::printf("   the whole of it takes %.0f s, %zu lines\n", P.Time, P.Heard.size());
		Check("a_whole", P.M.GetStep() == Step::Done && P.Time > 300.0 && P.Time < 620.0 && P.Times("Done") == 1 && P.Times("Cut") == 1 && P.Times("Rings") == 1 && P.Times("Out") == 1, "from under the cliff to the first rope");
		Check("a_story", P.When("M44_Lena_Hums") > P.When("M44_Lena_Uphill") && P.When("M44_Priya_Six") > P.When("M44_Moss_Where") && P.When("M44_Lena_Might") > P.When("M44_Lena_Choose"), "one thing after the other");
		Check("a_takes", P.Said("M44_Take_Core") && P.Said("M44_Take_Bag") && !P.Said("M44_Take_Stove") && P.Times("Tells 5 h 01") == 1 && !P.Said("M44_Priya_Late"), "she says what each of them is for, and Dr Shah how long it takes now");
		Check("a_once", std::all_of(P.Heard.begin(), P.Heard.end(), [&P](const std::string& L) { return std::count(P.Heard.begin(), P.Heard.end(), L) == 1; }), "no line twice");
		Check("a_quiet", P.When("M44_Eli_Stone") == P.When("M44_Lena_First") + 1, "nobody speaks under water");
		Check("a_helps", P.Asked("One hand") >= 1 && P.Asked("both hands") >= 1 && P.Asked("telephone") <= 1, "he is told how it goes");
	}
	{
		Play P;
		P.Wants = {Thing::Rope, Thing::Drill, Thing::Bag, Thing::Core, Thing::Food, Thing::Stove, Thing::Aid, Thing::Batteries};
		P.Run();
		Check("b_late", P.M.GetStep() == Step::Done && P.In.Pack.IsLate() && P.Said("M44_Priya_Late"), "whoever takes too much is told, and may");
	}
	{
		Play P;
		P.bListens = false;
		P.Run(3000.0);
		std::printf("   who never holds on needs %.0f s\n", P.Time);
		Check("c_deaf", P.M.GetStep() == Step::Done && P.Asked("hums") >= 2, "who does not hold on is told again, and gets there");
	}
	{
		Play P;
		P.bAwake = false;
		for (int I = 0; I < 4000; ++I) { P.Tick(); }
		Check("d_waits", P.M.GetStep() == Step::Lake && P.Asked("One hand on the line") >= 5, "it waits for him");
	}
	{
		bool bAll = true;
		for (int I = 0; I < static_cast<int>(Step::Done); ++I)
		{
			Play P;
			P.bMayUnder = P.bRings = P.bSpread = P.bRope = false;
			P.Take(P.M.GoTo(static_cast<Step>(I)));
			P.Run();
			if (P.M.GetStep() != Step::Done) { bAll = false; std::printf("   from %s it stops at %s\n", StepName(static_cast<Step>(I)), StepName(P.M.GetStep())); }
			if (StepFromName(StepName(static_cast<Step>(I))) != static_cast<Step>(I)) { bAll = false; }
		}
		Check("e_goto", bAll, "it can be begun anywhere, and ends");
	}
	{
		Play P;
		bool bRange = true;
		while (P.Time < 900.0 && P.M.GetStep() != Step::Done) { P.Tick(); const double F = P.M.GetFear(), W = P.M.Rising(P.In.Left); bRange = bRange && F >= 0.0 && F <= 1.0 && W >= 0.0 && W <= 1.0; }
		Check("f_range", bRange, "fear and river stay between nothing and all of it");
	}
	std::printf("mission 4.4: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
