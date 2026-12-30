// THE DROP - mission 4.3 "DW-3" from a lamp that shows nothing to a line that goes up, without the engine.
#include "Mission/TDMission43.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::Well43;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }

	struct Play
	{
		Mission M;
		Input In;
		double Time = 0.0, Speaks = 0.0, Knows = 0.0, Shakes = 0.0, Eye = -1.0, Longest = 0.0, Idle = 0.0;
		Step Where = Step::Float;
		std::vector<std::string> Heard, Did, Asks;
		bool bReader = false, bAwake = true;
		// what makes this one different
		bool bHolds = true, bHides = true, bShowsIt = false, bLampAgain = false, bGuesses = false;
		double LampOffAt = 8.0;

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
				case CueKind::Say: case CueKind::There: Heard.push_back(C.Text); Speaks = 1.8; break;
				case CueKind::Prompt: Asks.push_back(C.Text); break;
				case CueKind::Box: Did.push_back("Box"); break;
				case CueKind::Reader: Did.push_back("Reader"); bReader = true; Knows = 0.0; break;
				case CueKind::Takes: Did.push_back("Takes"); bReader = false; break;
				case CueKind::Pump: Did.push_back("Pump"); Shakes = 28.0; break;
				case CueKind::Still: Did.push_back("Still"); break;
				case CueKind::Struck: Did.push_back("Struck"); break;
				case CueKind::Camera: Did.push_back("Camera"); Eye = 0.0; break;
				case CueKind::Shows: Did.push_back("Shows"); break;
				case CueKind::Beeps: Did.push_back("Beeps"); break;
				case CueKind::Done: Did.push_back("Done"); break;
				}
			}
		}
		void Tick(double Dt = 0.1)
		{
			Time += Dt;
			Speaks -= Dt;
			Knows += Dt;
			In.bSpoken = Speaks > 0.0;
			Idle = In.bSpoken ? 0.0 : Idle + Dt;
			const Step Now = M.GetStep();
			const double C = M.GetClock();
			In.bHit = false;
			if (bAwake)
			{
				if (Now == Step::Float) { In.bLamp = C < LampOffAt; }
				if (Now == Step::Stars) { In.bLooksUp = C > 3.0; }
				if (Now == Step::Dark)
				{
					In.bLamp = bLampAgain && C > 20.0 && C < 24.0;
					In.Far = std::max(0.3, In.Far - 0.5 * Dt);
					In.bTouches = In.Far < 0.6;
				}
				if (Now == Step::Pipe) { In.bLamp = C > 4.0; }
				if (Now == Step::Box) { In.bBox = C > 6.0; }
				if (Now == Step::Read && bReader)
				{
					In.bTurned = Knows > 3.0;
					In.bSteps = Knows > 9.0;
					if (bGuesses && Knows > 12.0 && In.Tried < 2) { In.Tried = Knows > 20.0 ? 2 : 1; }
					In.bFound = Knows > 34.0;
				}
				In.bHolds = Now == Step::Kick && bHolds && Shakes > 0.0 && Shakes < 26.5;
				In.bShakes = Shakes > 0.0;
				if (Shakes > 0.0 && Shakes < 26.0 && !In.bHolds && std::fmod(Shakes, 9.0) < Dt) { In.bHit = true; }
				Shakes -= Dt;
			}
			if (Eye >= 0.0)
			{
				Eye += Dt;
				In.bSees = !bHides && Eye > 20.0 && Eye < 36.0;
				In.bSeen = !bHides && Eye > 22.5;
				In.bShown = In.bSeen && bShowsIt && Eye > 26.0;
				In.bGone = Eye > (bHides ? 60.0 : 48.0);
			}
			In.Dark = In.bLamp ? 0.0 : std::min(1.0, In.Dark + Dt / 14.0);
			In.Share = In.bLamp ? 0.6 : std::min(1.0, In.Share + Dt / 30.0);
			Take(M.Tick(Dt, In));
			if (M.GetStep() == Step::Dark || M.GetStep() == Step::Kick || bReader || Eye >= 0.0) { Idle = 0.0; }
			else { if (Idle > Longest) { Longest = Idle; Where = M.GetStep(); } }
		}
		void Run(double Most = 900.0) { while (Time < Most && M.GetStep() != Step::Done) { Tick(); } }
	};
}

int main()
{
	{
		Play P;
		P.Run();
		std::printf("   the whole of it takes %.0f s, %zu lines, the longest silence %.1f s, at %s\n", P.Time, P.Heard.size(), P.Longest, StepName(P.Where));
		Check("a_whole", P.M.GetStep() == Step::Done && P.Time > 240.0 && P.Time < 480.0 && P.Times("Done") == 1, "from the lamp to the last point");
		Check("a_lamp", P.When("M43_Lena_Lamp") > P.When("M43_Eli_Nothing") && P.When("M43_Eli_Sky") > P.When("M43_Eli_Off"), "his lamp first, then his eyes, then the stars");
		Check("a_story", P.When("M43_Eli_Lunch") > P.When("M43_Lena_Rims") && P.When("M43_Lena_Ninety") > P.When("M43_Lena_Shaft") && P.When("M43_Lena_Once") > P.When("M43_Lena_Hurry") && P.When("M43_Lena_Ever") > P.When("M43_Lena_Nobody"), "one thing after the other");
		Check("a_things", P.Times("Box") == 1 && P.Times("Reader") == 1 && P.Times("Takes") == 1 && P.Times("Pump") == 1 && P.Times("Still") == 1 && P.Times("Camera") == 1 && P.Times("Beeps") == 1, "everything once");
		Check("a_hid", !P.M.WasSeen() && !P.M.WasShown() && P.Said("M43_Lena_Nobody") && !P.Said("M43_Lena_Knows") && P.M.GetHits() == 0 && !P.Said("M43_Eli_Head"), "whoever hides was not there");
		Check("a_quiet", P.Longest < 16.0, "nobody waits for a quarter of a minute without knowing for what");
		Check("a_once", std::all_of(P.Heard.begin(), P.Heard.end(), [&P](const std::string& L) { return std::count(P.Heard.begin(), P.Heard.end(), L) == 1; }), "no line twice");
	}
	{
		Play P;
		P.bHides = false;
		P.Run();
		Check("b_seen", P.M.GetStep() == Step::Done && P.M.WasSeen() && !P.M.WasShown() && P.Said("M43_Lena_Knows") && P.Said("M43_Eli_Me") && !P.Said("M43_Lena_Nobody"), "whoever lets it see him was");
		Play Q;
		Q.bHides = false;
		Q.bShowsIt = true;
		Q.Run();
		Check("b_shown", Q.M.GetStep() == Step::Done && Q.M.WasShown() && Q.Said("M43_Lena_Pipe") && Q.Said("M43_Lena_Read") && !Q.Said("M43_Lena_Knows"), "and what it was shown it has read");
	}
	{
		Play P;
		P.bHolds = false;
		P.Run();
		std::printf("   who does not hold on is hit %d times\n", P.M.GetHits());
		Check("c_hit", P.M.GetStep() == Step::Done && P.M.GetHits() >= 2 && P.Times("Struck") == P.M.GetHits() && P.Said("M43_Lena_In") && P.Said("M43_Eli_Head") && P.Asked("Both arms") >= 1, "it hurts, it is said, and it goes on");
	}
	{
		Play P;
		P.bLampAgain = true;
		P.Run();
		Check("d_lamp", P.M.GetStep() == Step::Done && P.Said("M43_Lena_Out") && !P.Said("M43_Lena_Out2") && P.Asked("nothing to go by") >= 1, "his lamp puts them out, and she says so");
		Play Q;
		Q.LampOffAt = 60.0;
		Q.Run();
		Check("d_long", Q.M.GetStep() == Step::Done && Q.Asked("{lamp} Lamp off") >= 2, "who does not switch it off is told again");
	}
	{
		Play P;
		P.bGuesses = true;
		P.Run();
		Check("e_guess", P.M.GetStep() == Step::Done && P.Said("M43_Lena_Not") && P.Said("M43_Eli_NoStep"), "a wrong mark costs nothing but a word");
	}
	{
		// nobody at the keys: it waits, and says so now and then
		Play P;
		P.bAwake = false;
		for (int I = 0; I < 3000; ++I) { P.Tick(); }
		Check("f_waits", P.M.GetStep() == Step::Float && P.Asked("Lamp off") >= 8 && P.Heard.size() == 2, "it waits for him");
	}
	{
		bool bAll = true;
		for (int I = 0; I < static_cast<int>(Step::Done); ++I)
		{
			Play P;
			P.In.Far = I > 2 ? 0.4 : 40.0;
			P.In.bLamp = I < 1;
			P.In.Dark = I < 2 ? 0.0 : 1.0;
			P.Take(P.M.GoTo(static_cast<Step>(I)));
			P.Run();
			if (P.M.GetStep() != Step::Done) { bAll = false; std::printf("   from %s it stops at %s\n", StepName(static_cast<Step>(I)), StepName(P.M.GetStep())); }
			if (StepFromName(StepName(static_cast<Step>(I))) != static_cast<Step>(I)) { bAll = false; }
		}
		Check("g_goto", bAll, "it can be begun anywhere, and ends");
	}
	{
		Play P;
		bool bRange = true;
		while (P.Time < 600.0 && P.M.GetStep() != Step::Done) { P.Tick(); const double F = P.M.GetFear(); bRange = bRange && F >= 0.0 && F <= 1.0; }
		Check("h_fear", bRange, "his fear stays between nothing and all of it");
	}
	std::printf("mission 4.3: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
