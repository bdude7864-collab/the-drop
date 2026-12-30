// THE DROP - mission 4.2 "The Sump" from the wall with a puddle to where there is no wall, without the engine.
#include "Mission/TDMission42.h"

#include <algorithm>
#include <cstdio>
#include <functional>
#include <string>
#include <vector>

using namespace TD::Mission::Sump42;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }

	struct Play
	{
		Mission M;
		Input In;
		double Time = 0.0, Speaks = 0.0, Knows = 0.0, FoundIn = -1.0, TugIn = -1.0;
		std::vector<std::string> Heard, Did, Asks;
		Thing Wanted = Thing::None;
		bool bMayGo = false, bHose = false, bSearches = false, bHead = false;
		// what makes this one different
		std::function<Thing(Thing, int)> Reaches = [](Thing T, int) { return T; };
		int Tries = 0, Answers = 2, Hums = 0, Backs = 0, Pulls = 0, Agains = 0, Tugs = 0;
		bool bGivesIt = true, bTies = true, bCalm = true;

		Play() { In.Plan = TD::Dive::Least(TD::Dive::Passage()); }
		bool Said(const std::string& What) const { return std::find(Heard.begin(), Heard.end(), What) != Heard.end(); }
		int When(const std::string& What) const { const auto It = std::find(Heard.begin(), Heard.end(), What); return It == Heard.end() ? -1 : static_cast<int>(It - Heard.begin()); }
		int Asked(const std::string& Part) const { int N = 0; for (const std::string& S : Asks) { N += S.find(Part) != std::string::npos ? 1 : 0; } return N; }

		void Take(const std::vector<Cue>& Cues)
		{
			for (const Cue& C : Cues)
			{
				switch (C.Kind)
				{
				case CueKind::Say: case CueKind::There: case CueKind::Radio: Heard.push_back(C.Text); Speaks = 1.6; break;
				case CueKind::Prompt: Asks.push_back(C.Text); break;
				case CueKind::Ask: Wanted = M.GetStep() == Step::Check ? M.GetAsked() : M.GetStep() == Step::Share ? Thing::Bottle : Thing::Reel; Knows = 0.0; Tries = 0; break;
				case CueKind::Shut: Did.push_back("Shut"); break;
				case CueKind::Opens: Did.push_back("Opens"); break;
				case CueKind::Knocks: Did.push_back("Knocks"); break;
				case CueKind::Lifts: In.bKneels = false; Did.push_back("Lifts"); break;
				case CueKind::Water: In.bWet = In.bHolds = true; In.In = 0.0; break;
				case CueKind::Slate: if (!C.Text.empty()) { Did.push_back("Slate " + C.Text); } break;
				case CueKind::Squeeze: Did.push_back("Squeeze " + std::to_string(C.Count)); break;
				case CueKind::Tug: ++Tugs; TugIn = Answers > 0 ? 2.0 : -1.0; break;
				case CueKind::Hum: ++Hums; break;
				case CueKind::Back: ++Backs; break;
				case CueKind::Hose: bHose = true; Knows = 0.0; break;
				case CueKind::Breathes: Did.push_back("Breathes"); In.bHolds = false; break;
				case CueKind::Falls: Did.push_back("Falls"); break;
				case CueKind::Ties: Did.push_back("Ties"); FoundIn = 22.0; break;
				case CueKind::Pulls: ++Pulls; break;
				case CueKind::Again: ++Agains; In.bHolds = true; break;
				case CueKind::Head: bHead = true; Knows = 0.0; break;
				default: break;
				}
			}
		}
		void Tick(double Dt = 0.1)
		{
			Time += Dt;
			Speaks -= Dt;
			Knows += Dt;
			In.bSpoken = Speaks > 0.0;
			const Step Now = M.GetStep();
			In.bPlaced = Now == Step::Lamp && M.GetClock() > 4.0;
			In.Hand = Thing::None;
			if (Wanted != Thing::None && Knows > 1.2 && (Speaks < -0.5 || Now != Step::Check)) { In.Hand = Reaches(Wanted, Tries++); Knows = 0.0; if (In.Hand == Wanted) { Wanted = Thing::None; } }
			if (Now == Step::Breath && M.GetClock() > 6.0 && !In.bKneels && !Said("M42_Eli_Shrimp")) { In.bKneels = true; }
			In.Calm = In.bKneels && bCalm ? In.Calm + Dt : 0.0;
			if (In.bWet && Now < Step::Fin) { In.In += (In.In < BrownFrom ? 0.52 : 0.31) * Dt; }
			if (In.bWet && Now == Step::Fin) { In.In = std::min(MeetsAt, In.In + 0.31 * Dt); In.bMeets = In.In >= MeetsAt - 0.1; }
			In.Sight = In.In < BrownFrom + 2.0 ? 9.0 : In.In < 200.0 ? 0.3 : 4.0;
			if (Now == Step::Brown && M.GetClock() > 20.0) { In.bLamp = false; }
			In.Signal = 0;
			if (TugIn > 0.0 && (TugIn -= Dt) <= 0.0) { In.Signal = Answers; }
			In.bGives = bHose && bGivesIt && Knows > 2.0 && Now == Step::Share;
			if (FoundIn > 0.0 && (FoundIn -= Dt) <= 0.0) { In.bFound = In.bHolds = true; }
			if (Now == Step::Up) { In.In += 0.3 * Dt; if (bHead && Knows > 3.0) { In.bUp = true; } }
			Take(M.Tick(Dt, In));
		}
		bool Until(Step S, double Longest) { const double End = Time + Longest; while (Time < End && M.GetStep() < S) { Tick(); } return M.GetStep() >= S; }
	};
}

int main()
{
	{
		Play P;
		std::vector<double> At;
		for (int S = 1; S <= static_cast<int>(Step::Done); ++S) { const bool bThere = P.Until(static_cast<Step>(S), 700.0); At.push_back(P.Time); if (!bThere) { std::printf("   stops before %s\n", StepName(static_cast<Step>(S))); break; } }
		std::printf("   there after");
		for (std::size_t I = 0; I < At.size(); ++I) { std::printf(" %s %.0f", StepName(static_cast<Step>(I + 1)), At[I]); }
		std::printf(" s, %zu lines\n", P.Heard.size());
		Check("m_goes", P.M.GetStep() == Step::Done && P.Time > 600.0 && P.Time < 1500.0, "from the wall to where there is none");
		const char* Order[] = {"M42_Eli_Wall", "M42_Lena_Door", "M42_Moss_Five", "M42_Lena_Put", "M42_Lena_For", "M42_Lena_Seven", "M42_Ask_Loop", "M42_Got_Loop", "M42_Ask_Light", "M42_Got_Light", "M42_Ask_Mask", "M42_Got_Mask",
			"M42_Got_Bottle", "M42_Got_Reel", "M42_Got_Lamp", "M42_Eli_Off", "M42_Lena_Off", "M42_Ask_Lime", "M42_Got_Lime", "M42_Lena_Shut", "M42_Lena_Good", "M42_Lena_Late", "M42_Moss_On", "M42_Lena_Face", "M42_Lena_Boring",
			"M42_Eli_Shrimp", "M42_Lena_Men", "M42_Lena_Hand", "M42_Lena_Rope", "M42_Lena_Both", "M42_Lena_Slow", "M42_Lena_Hose", "M42_Lena_Drain", "M42_Eli_Left", "M42_Lena_Left", "M42_Lena_Counted", "M42_Eli_Side", "M42_Lena_Hear", "M42_Eli_Where", "M42_Lena_Where"};
		int Last = -1;
		bool bOrder = true;
		for (const char* L : Order) { const int I = P.When(L); if (I <= Last) { bOrder = false; std::printf("   %s at %d after %d\n", L, I, Last); } Last = std::max(Last, I); }
		Check("m_order", bOrder && P.Heard.back() == "M42_Lena_Where", "everything is said in its place, and the last word is about the wall");
		const std::vector<std::string> Hands = {"Knocks", "Shut", "Opens", "Squeeze 2", "Lifts", "Slate ends", "Slate ours", "Squeeze 2", "Squeeze 3", "Breathes", "Squeeze 1", "Squeeze 2", "Falls", "Ties"};
		Check("m_hands", P.Did == Hands, "and under water nobody says a word: a slate, and one, two or three");
		Check("m_pumps", P.Hums == 2 && P.Backs == 2, "the pumps run twice, and each time the water comes back");
		Check("m_quiet", P.Agains == 0 && P.Pulls == 0, "whoever does it right is not helped");
	}
	{
		Play P;
		P.Reaches = [](Thing T, int Try) { return T == Thing::Bottle && Try < 2 ? (Try == 0 ? Thing::Reel : Thing::Mask) : T; };
		P.Until(Step::Breath, 400.0);
		Check("k_wrong", P.Said("M42_Is_Reel") && P.Said("M42_Is_Mask") && P.Said("M42_Lena_Again") && P.M.GetWrong() >= 2 && P.M.GetStep() == Step::Breath, "what his hand is on she says, and then he may try again");
	}
	{
		Play P;
		P.Reaches = [](Thing T, int) { return T == Thing::Lime ? Thing::None : T; };
		P.Until(Step::Breath, 400.0);
		Check("k_lime", P.Said("M42_Got_Lime") && P.M.GetStep() == Step::Breath, "the lime is on his back, and she does not wait for ever");
		Play Shut;
		Shut.Until(Step::Check, 200.0);
		bool bBottle = false, bReel = false, bElse = false;
		while (Shut.M.GetStep() == Step::Check && Shut.Time < 500.0)
		{
			Shut.Tick();
			if (Shut.M.AreEyesShut() && Shut.M.GetAsked() != Thing::None) { (Shut.M.GetAsked() == Thing::Bottle ? bBottle : Shut.M.GetAsked() == Thing::Reel ? bReel : bElse) = true; }
		}
		Check("k_shut", bBottle && bReel && !bElse && !Shut.M.AreEyesShut(), "with his eyes shut he finds the two that he will need");
	}
	{
		Play P;
		P.bCalm = false;
		P.Until(Step::Line, 500.0);
		Check("b_calm", P.M.GetStep() == Step::Breath && P.Asked("Do nothing") >= 2, "whoever cannot keep still stays where he is");
		P.bCalm = true;
		Check("b_bored", P.Until(Step::Line, 60.0), "until it is boring");
	}
	{
		Play P;
		P.Answers = 3;
		P.Take(P.M.GoTo(Step::Brown));
		P.In.bWet = P.In.bHolds = true;
		P.In.In = BrownFrom;
		P.Until(Step::Slot, 400.0);
		Check("t_wrong", P.Tugs == 4 && P.M.GetStep() == Step::Slot, "three is not two: she asks again, but not for ever");
		Play Silent;
		Silent.Answers = 0;
		Silent.Take(Silent.M.GoTo(Step::Brown));
		Silent.In.bWet = Silent.In.bHolds = true;
		Silent.In.In = BrownFrom;
		Silent.Until(Step::Slot, 400.0);
		Check("t_none", Silent.Tugs >= 2 && Silent.Tugs <= 4 && Silent.Asked("{call}") >= 1 && Silent.M.GetStep() == Step::Slot, "and whoever does not answer is told how");
		Check("t_lamp", Silent.Asked("{lamp} Lamp off") >= 1, "the lamp shows him mud, and he is told once what to do about it");
	}
	{
		Play P;
		P.Take(P.M.GoTo(Step::Brown));
		P.In.bWet = true;
		P.In.bHolds = false;
		P.In.In = 110.0;
		P.In.Sight = 0.3;
		P.In.bLamp = false;
		double Took = 0.0;
		while (Took < 60.0 && P.Agains == 0) { P.In.In = 110.0; P.Take(P.M.Tick(0.1, P.In)); Took += 0.1; }
		Check("a_astray", P.Agains == 1 && Took > 30.0 && Took < 35.0 && P.Asked("feel for the line") >= 1, "half a minute without the line in the mud, and he comes to with his hand on it");
	}
	{
		Play P;
		P.bGivesIt = false;
		P.Take(P.M.GoTo(Step::Share));
		P.In.bWet = P.In.bHolds = true;
		P.In.bLamp = false;
		P.In.In = MeetsAt;
		P.Reaches = [](Thing T, int Try) { return T == Thing::Bottle && Try == 0 ? Thing::Reel : T; };
		P.Until(Step::Lost, 200.0);
		Check("s_is", P.Asked("is Reel") == 1, "his hand has gone to the wrong thing, and he knows it by the feel");
		P.In.In = 200.0;
		P.Until(Step::Done, 500.0);
		Check("s_self", P.M.GetStep() == Step::Done && P.Said("M42_Lena_Self") && !P.Said("M42_Eli_Left"), "whoever is too slow hears later that she found it herself");
	}
	{
		Play P;
		P.bTies = false;
		P.Take(P.M.GoTo(Step::Lost));
		P.In.bWet = true;
		P.In.bLamp = false;
		P.In.In = MeetsAt;
		P.In.Sight = 0.3;
		P.Wanted = Thing::None;
		P.In.bFound = true;
		for (int I = 0; I < 100; ++I) { P.Take(P.M.Tick(0.1, P.In)); }
		Check("l_first", P.M.GetStep() == Step::Lost && P.Asked("before you go") >= 1, "first the reel, never the other way round");
		P.In.bFound = false;
		P.In.Hand = Thing::Reel;
		P.Take(P.M.Tick(0.1, P.In));
		P.In.Hand = Thing::None;
		for (int I = 0; I < 1000; ++I) { P.Take(P.M.Tick(0.1, P.In)); }
		Check("l_pulls", P.Pulls >= 2 && P.Pulls <= 4, "whoever searches for long is pulled at the leg");
		P.In.bOldEnd = true;
		for (int I = 0; I < 40; ++I) { P.Take(P.M.Tick(0.1, P.In)); }
		Check("l_old", P.Asked("points home") >= 1 && P.M.GetStep() == Step::Lost, "the old end is not the one he wants");
		P.In.bFound = true;
		P.Take(P.M.Tick(0.1, P.In));
		Check("l_found", P.M.GetStep() == Step::Up, "the other one is");
	}
	{
		Play P;
		for (int I = 0; I < static_cast<int>(TD::Dive::Item::Count); ++I) { P.In.Plan.Has[I] += 2; }
		P.Take(P.M.GoTo(Step::Air));
		P.In.In = 228.0;
		P.In.bUp = true;
		P.Until(Step::Done, 200.0);
		Check("p_party", P.Said("M42_Lena_Party") && !P.Said("M42_Lena_Counted"), "what he laid on the sheet is remembered");
	}
	{
		bool bAll = true, bFear = true;
		for (int S = 0; S < static_cast<int>(Step::Done); ++S)
		{
			Play P;
			P.Take(P.M.GoTo(static_cast<Step>(S)));
			static const double From[] = {0, 0, 0, 0, 0, EndsAt, BrownFrom, SlotFrom, SlotTo, MeetsAt, MeetsAt, 196.0, 228.0};
			P.In.In = From[S];
			P.In.bWet = S > static_cast<int>(Step::Line);
			P.In.bHolds = P.In.bWet && S != static_cast<int>(Step::Lost);
			P.In.bLamp = S <= static_cast<int>(Step::Brown);
			while (P.Time < 1500.0 && P.M.GetStep() != Step::Done) { P.Tick(); const double F = P.M.GetFear(); bFear = bFear && F >= 0.0 && F <= 1.0; }
			if (P.M.GetStep() != Step::Done) { bAll = false; std::printf("   from %s it stops at %s\n", StepName(static_cast<Step>(S)), StepName(P.M.GetStep())); }
			if (StepFromName(StepName(static_cast<Step>(S))) != static_cast<Step>(S)) { bAll = false; }
		}
		Check("g_goto", bAll, "from every step one gets to the end");
		Check("g_fear", bFear, "and nobody is more afraid than one can be");
	}
	std::printf("mission 4.2: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
