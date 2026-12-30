// THE DROP - mission 1.5 tests: the voice that goes, the box in the wrong places and the right one, the light, and things done out of order (Mission/TDMission15),
// with the radio's own rules (Radio/TDRadioSignal) for what is heard where.
// g++ -std=c++17 -Wall -Wextra -Wpedantic -O2 test_mission15.cpp ../Source/TheDrop/Mission/TDMission15.cpp ../Source/TheDrop/Radio/TDRadioSignal.cpp -o test_mission15
#include "../Source/TheDrop/Mission/TDMission15.h"
#include "../Source/TheDrop/Radio/TDRadioSignal.h"

#include <cstdio>

using namespace TD::Mission::DeadAir;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

// The wall as it is: the mast 3 m over the edge, ledges at 23 and 39 m, the shelf at 57 m. From the upper ledge the shelf is out of sight.
struct Play
{
	Mission M;
	Input In;
	std::vector<Cue> All;
	double Time = 0.0;
	double BoxAt = 0.0;       // m under the edge, 0: none
	double Out = 6.0;         // m he stands from the wall on the shelf: under it nothing sees him
	double RadioFor = 0.0;    // s the line that is on the air still takes
	int Waiting = 0;          // lines that wait for a signal

	void Hear()
	{
		const TD::Radio::Spec S;
		const TD::Radio::Point Base{0.0, 0.0, 3.0};
		const TD::Radio::Point Him{0.0, In.bOnShelf ? Out : 1.0, -In.BelowLip};
		TD::Radio::Relay Box{{0.0, 1.0, -BoxAt}, !In.bOnShelf || (BoxAt > 30.0 && Out > 3.0)};
		In.Boxes = BoxAt > 0.0 ? 1 : 0;
		In.Signal = TD::Radio::Strength(S, Base, Him, &Box, In.Boxes);
		In.BoxHears = In.Boxes ? TD::Radio::FromBase(S, Base, Box.Where) : 0.0;
		Box.bSeesListener = BoxAt > 30.0;
		In.ShelfHears = TD::Radio::Strength(S, Base, {0.0, 6.0, -57.0}, &Box, In.Boxes);
	}
	void Run(double Seconds)
	{
		for (double T = 0.0; T < Seconds - 1e-9; T += 0.05)
		{
			Time += 0.05;
			Hear();
			RadioFor -= 0.05;
			if (RadioFor <= 0.0 && Waiting > 0 && In.Signal >= 0.25) { --Waiting; RadioFor = 3.0; }
			In.bRadio = RadioFor > 0.0 || (Waiting > 0 && In.Signal >= 0.25);
			for (const Cue& C : M.Tick(0.05, In))
			{
				All.push_back(C);
				Waiting += C.Kind == CueKind::Radio ? 1 : 0;
			}
		}
	}
	int Count(CueKind Kind, const std::string& Text = "") const
	{
		int N = 0;
		for (const Cue& C : All) { N += C.Kind == Kind && (Text.empty() || C.Text == Text) ? 1 : 0; }
		return N;
	}
	int Index(CueKind Kind, const std::string& Text = "") const
	{
		for (size_t I = 0; I < All.size(); ++I) { if (All[I].Kind == Kind && (Text.empty() || All[I].Text == Text)) { return static_cast<int>(I); } }
		return -1;
	}
	std::string LastPrompt() const
	{
		for (size_t I = All.size(); I-- > 0;) { if (All[I].Kind == CueKind::Prompt) { return All[I].Text; } }
		return "";
	}
	bool At(Step S) const { return M.GetStep() == S; }
	void Go(double From, double To)
	{
		In.bOnRope = true;
		const double D = To > From ? 0.5 : -0.5;
		for (double X = From; D > 0.0 ? X <= To : X >= To; X += D) { In.BelowLip = X; Run(0.45); }
	}
	void Told() { Run(3.0); In.bTold = true; Run(0.5); In.bOnRope = true; Run(1.0); }
	void Shelf() { In.BelowLip = 57.0; In.bOnShelf = true; In.bWeighted = true; Run(1.0); In.bWeighted = false; Run(1.0); In.bOnRope = false; Run(2.0); }
};
}

int main()
{
	char B[220];
	{
		Play P;
		P.Run(1.0);
		const int Early = P.Count(CueKind::Prompt);
		P.Run(2.0);
		std::snprintf(B, sizeof B, "%d help texts in the first second, then \"%s\"", Early, P.LastPrompt().c_str());
		Report("a1 he is told where Moss is, not at once", Early == 0 && P.LastPrompt() == "Moss is at the mast", B);
		P.Told();
		Report("a2 the talk over: the edge, with the rope on", P.At(Step::Over) && P.LastPrompt().find("walk back over") != std::string::npos, P.LastPrompt().c_str());
		P.Go(0.0, 46.0);
		std::snprintf(B, sizeof B, "%d calls, %d still waiting, signal %.2f, step %s", P.Count(CueKind::Radio), P.Waiting, P.In.Signal, StepName(P.M.GetStep()));
		Report("a3 Moss calls three times on the way down and is heard", P.Count(CueKind::Radio) == 3 && P.Waiting == 0, B);
		P.Go(46.0, 48.5);
		std::snprintf(B, sizeof B, "signal %.2f, step %s, \"%s\"", P.In.Signal, StepName(P.M.GetStep()), P.LastPrompt().c_str());
		Report("a4 then nothing gets through, and he is told to go back up", P.At(Step::Set) && P.LastPrompt().find("Back up") != std::string::npos, B);
		P.Run(2.5);
		const int Asked = P.Count(CueKind::Say, "M15_Eli_Moss"), Quiet = P.Count(CueKind::Clicks);
		P.Run(4.7);
		const int Key = P.Count(CueKind::Clicks);
		P.Run(4.0);
		std::snprintf(B, sizeof B, "asked %d, answered then %d, later %d; who %d", Asked, Quiet, Key, P.Count(CueKind::Say, "M15_Eli_Who"));
		Report("a5 alone he calls, and something answers with the key, once", Asked == 1 && Quiet == 0 && Key == 1 && P.Count(CueKind::Say, "M15_Eli_Who") == 1, B);
		P.Run(30.0);
		Report("a6 and only once, however long he hangs there", P.Count(CueKind::Clicks) == 1 && P.Count(CueKind::Say) == 2, "");
		P.Go(48.5, 23.0);
		P.Run(4.0);
		std::snprintf(B, sizeof B, "signal %.2f, back %d, \"%s\"", P.In.Signal, P.Count(CueKind::Radio, "M15_Moss_Back"), P.LastPrompt().c_str());
		Report("a7 back where he hears him: Moss is glad, and the box wants a ledge", P.Count(CueKind::Radio, "M15_Moss_Back") == 1 && P.LastPrompt().find("Find the box a ledge") != std::string::npos, B);
		P.BoxAt = 23.0;
		P.Run(6.0);
		std::snprintf(B, sizeof B, "box hears %.2f, shelf %.2f, step %s, \"%s\"", P.In.BoxHears, P.In.ShelfHears, StepName(P.M.GetStep()), P.LastPrompt().c_str());
		Report("a8 on the upper ledge it hears the top, but the shelf cannot see it", P.At(Step::Set) && P.Count(CueKind::Radio, "M15_Moss_Hidden") == 1 && P.LastPrompt().find("Take it lower") != std::string::npos, B);
		P.BoxAt = 0.0;
		P.Go(23.0, 39.0);
		P.BoxAt = 39.0;
		P.Run(3.0);
		std::snprintf(B, sizeof B, "box hears %.2f, shelf %.2f, step %s, key %d", P.In.BoxHears, P.In.ShelfHears, StepName(P.M.GetStep()), P.Count(CueKind::Clicks));
		Report("a9 on the lower ledge both are true, and the key is not worked again", P.At(Step::Below) && P.Count(CueKind::Radio, "M15_Moss_Box") == 1 && P.Count(CueKind::Clicks) == 1, B);
		P.Go(39.0, 56.0);
		P.Shelf();
		Report("a10 on the shelf he hears him again", P.At(Step::Lip) && P.Count(CueKind::Radio, "M15_Moss_Clear") == 1, StepName(P.M.GetStep()));
		P.In.ToLip = 20.0;
		P.Run(16.0);
		P.In.ToLip = 1.2;
		P.Run(3.0);
		Report("a11 at the place where the bus went over: a light", P.At(Step::Light) && P.LastPrompt().find("Let a light fall") != std::string::npos && P.Count(CueKind::Radio, "M15_Eli_Empty") == 1, P.LastPrompt().c_str());
		P.In.bDropped = true;
		const double From = P.Time;
		P.Run(5.0);
		const int Soon = P.Count(CueKind::LightLands);
		P.In.bLanded = true;
		P.Run(0.2);
		const int Landed = P.Count(CueKind::LightLands);
		P.Run(60.0);
		std::snprintf(B, sizeof B, "said to be down before it is: %d, then: %d; moves %d, out %d, clicks %d; step %s", Soon, Landed, P.Count(CueKind::LightMoves), P.Count(CueKind::LightOut), P.Count(CueKind::Clicks), StepName(P.M.GetStep()));
		Report("a12 it lands, lies there, goes sideways and is out; then the key again", Soon == 0 && Landed == 1 && P.Count(CueKind::LightMoves) == 1 && P.Count(CueKind::LightOut) == 1 && P.Count(CueKind::Clicks) == 2 && P.At(Step::Up), B);
		const int Order[] = {P.Index(CueKind::Radio, "M15_Moss_Count"), P.Index(CueKind::LightLands), P.Index(CueKind::Radio, "M15_Moss_Deep"), P.Index(CueKind::LightMoves), P.Index(CueKind::Radio, "M15_Eli_Moves"),
			P.Index(CueKind::LightOut), P.Index(CueKind::Radio, "M15_Moss_You"), P.Index(CueKind::Radio, "M15_Eli_No"), P.Index(CueKind::Radio, "M15_Ruiz_Up")};
		bool bRight = Order[0] >= 0;
		for (int I = 1; I < 9; ++I) { bRight = bRight && Order[I] > Order[I - 1]; }
		Report("a13 in that order", bRight, "");
		P.In.bCalled = true;
		P.Run(1.0);
		std::snprintf(B, sizeof B, "%.0f s from the light to here", P.Time - From);
		Report("a14 he clips in and calls it: done, once", P.At(Step::Done) && P.Count(CueKind::Done) == 1, B);
	}
	{
		// the box goes on the lower ledge before he has ever lost him
		Play P;
		P.Told();
		P.Go(0.0, 35.0);
		Report("b a the ledge is pointed out to him as he comes to it", P.LastPrompt().find("Z sets the box down") != std::string::npos, P.LastPrompt().c_str());
		P.Go(35.0, 39.0);
		P.BoxAt = 39.0;
		P.Run(2.0);
		const int Early = P.Count(CueKind::Clicks) + P.Count(CueKind::Radio, "M15_Moss_Box");
		P.Run(2.0);
		const int Key = P.Count(CueKind::Clicks), Him = P.Count(CueKind::Radio, "M15_Moss_Box");
		P.Run(3.0);
		const bool bWaits = P.LastPrompt() != "Down to the shelf";
		P.Run(12.0);
		Report("b0 he is not sent on before they have finished", bWaits && P.LastPrompt() == "Down to the shelf", P.LastPrompt().c_str());
		std::snprintf(B, sizeof B, "at once %d, then the key %d and Moss %d, then Moss %d", Early, Key, Him, P.Count(CueKind::Radio, "M15_Moss_Box"));
		Report("b1 a careful man never loses him: while the box looks for the mast somebody works the key, and only then Moss is there", P.At(Step::Below) && Early == 0 && Key == 1 && Him == 0 && P.Count(CueKind::Radio, "M15_Moss_Box") == 1 && P.Count(CueKind::Say) == 0, B);
		P.Go(39.0, 56.0);
		P.Out = 1.6;
		P.Shelf();
		std::snprintf(B, sizeof B, "step %s, \"%s\"", StepName(P.M.GetStep()), P.LastPrompt().c_str());
		Report("b2 where he lands the box cannot see him, and he is told to step out", P.At(Step::Below) && P.LastPrompt().find("Out from under the wall") != std::string::npos, B);
		P.Out = 6.0;
		P.Run(1.0);
		Report("b3 and is heard on the shelf", P.At(Step::Lip), StepName(P.M.GetStep()));
	}
	{
		// he goes all the way down without the box
		Play P;
		P.Told();
		P.Go(0.0, 56.0);
		P.Shelf();
		P.Run(20.0);
		std::snprintf(B, sizeof B, "step %s, \"%s\"", StepName(P.M.GetStep()), P.LastPrompt().c_str());
		Report("c1 on the shelf without a voice: he stays at the box", P.At(Step::Set) && P.LastPrompt().find("Back up") != std::string::npos, B);
		P.BoxAt = 57.0;
		P.Run(5.0);
		std::snprintf(B, sizeof B, "box hears %.2f, says so %d, \"%s\"", P.In.BoxHears, P.Count(CueKind::Say, "M15_Eli_Deaf"), P.LastPrompt().c_str());
		Report("c2 a box on the shelf hears nothing either", P.At(Step::Set) && P.Count(CueKind::Say, "M15_Eli_Deaf") == 1 && P.LastPrompt().find("Take it up") != std::string::npos, B);
	}
	{
		// he takes the box away again after it was right
		Play P;
		P.Told();
		P.Go(0.0, 39.0);
		P.BoxAt = 39.0;
		P.Run(2.0);
		P.BoxAt = 0.0;
		P.Go(39.0, 56.0);
		P.Shelf();
		P.Run(3.0);
		std::snprintf(B, sizeof B, "step %s, \"%s\"", StepName(P.M.GetStep()), P.LastPrompt().c_str());
		Report("d1 without the box the shelf stays silent, and he is told", P.At(Step::Below) && P.LastPrompt().find("wants another place") != std::string::npos, B);
		P.BoxAt = 39.0;
		P.Run(2.0);
		Report("d2 put back: on", P.At(Step::Lip), StepName(P.M.GetStep()));
	}
	{
		bool bAll = true;
		for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bAll = bAll && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
		Report("e1 every step has a name that leads back to it", bAll, "");
		Play P;
		P.M.GoTo(Step::Light);
		P.In.bOnShelf = true;
		P.In.BelowLip = 57.0;
		P.BoxAt = 39.0;
		P.Run(3.0);
		const bool bLight = P.At(Step::Light) && P.Count(CueKind::Say) == 0;
		P.In.bDropped = true;      // and it never says that it is down
		P.Run(70.0);
		Report("e2 the console can start at the light, and a light that got lost is down in the end", bLight && P.At(Step::Up), StepName(P.M.GetStep()));
	}
	{
		Play P;
		P.Told();
		P.In.bBusy = true;
		const int Before = P.Count(CueKind::Prompt);
		P.Go(0.0, 50.0);
		P.Run(5.0);
		const int While = P.Count(CueKind::Prompt);
		P.In.bBusy = false;
		P.Run(1.0);
		Report("f1 help texts wait while he is busy", While == Before && P.Count(CueKind::Prompt) == Before + 1, "");
	}
	std::printf("mission 1.5: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
