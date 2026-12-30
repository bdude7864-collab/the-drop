// Tests for mission 2.5 "Bad Air": the mission's steps and lines.
#include <algorithm>
#include <cstdio>
#include <string>
#include <vector>

#include "../Source/TheDrop/Mission/TDMission25.h"

using namespace TD::Mission::BadAir;

namespace
{
int Failed = 0, Passed = 0;
constexpr double Dt = 1.0 / 60.0;

void Report(const char* Name, bool bOk)
{
	std::printf("%s %s\n", bOk ? "[PASS]" : "[FAIL]", Name);
	(bOk ? Passed : Failed)++;
}

// The world: every spoken line takes 2 s.
struct Run
{
	Mission M;
	Input In;
	std::vector<Cue> All;
	double Speaks = 0.0;

	explicit Run(const Packs& P = Packs()) : M(P) {}

	void For(double Seconds)
	{
		for (double S = 0.0; S < Seconds; S += Dt)
		{
			In.bSpoken = Speaks > 0.0;
			Speaks -= Dt;
			for (const Cue& C : M.Tick(Dt, In))
			{
				All.push_back(C);
				if (C.Kind == CueKind::Radio || C.Kind == CueKind::Say) { Speaks = 2.0; }
			}
		}
	}
	bool Said(const std::string& Text) const { return std::any_of(All.begin(), All.end(), [&](const Cue& C) { return C.Text == Text && C.Kind != CueKind::Prompt; }); }
	bool Helped(const std::string& Part) const { return std::any_of(All.begin(), All.end(), [&](const Cue& C) { return C.Kind == CueKind::Prompt && C.Text.find(Part) != std::string::npos; }); }
	int Count(CueKind K) const { return static_cast<int>(std::count_if(All.begin(), All.end(), [K](const Cue& C) { return C.Kind == K; })); }
	int Last(const std::string& Text) const
	{
		for (int I = static_cast<int>(All.size()) - 1; I >= 0; --I) { if (All[static_cast<std::size_t>(I)].Text == Text) { return I; } }
		return -1;
	}
	Step At() const { return M.GetStep(); }

	void ToDoor() { For(8.0); In.bAtDoor = true; For(18.0); In.Read = 1; For(3.0); In.Read = 2; For(6.0); }
	void ToDrift() { ToDoor(); In.bDoor = true; For(1.0); }
	void ToDown()
	{
		ToDrift();
		In.Along = 9.0;
		For(3.0);
		In.Looked = 1;
		For(9.0);
		In.Looked = 2;
		For(5.0);
		In.bSheReads = true;
		For(8.0);
	}
	void ToFresh() { ToDown(); In.bPulls = true; For(12.0); In.bPulls = false; In.Breaths = 1; For(6.0); In.bPulls = true; For(10.0); In.bSheIsUp = true; In.bPulls = false; For(0.5); }
	void ToAir() { ToFresh(); For(45.0); }
	void ToCache()
	{
		ToAir();
		In.bFan = In.bDuct = In.bWayOut = true;
		For(12.0);
		In.bRuns = true;
		For(10.0);
		In.Burn = 4;
		In.bLowest = true;
		For(9.0);
	}
	void ToBack() { ToCache(); In.bLine = true; For(16.0); In.bBox = true; For(12.0); In.bWinze = true; For(16.0); }
};
}  // namespace

int main()
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (StepFromName(StepName(static_cast<Step>(I))) != static_cast<Step>(I)) { Report("every step has its name", false); }
	}
	Report("a step that does not exist", StepFromName("nowhere") == Step::Done);
	{
		Run R;
		R.For(9.0);
		Report("he hears it, she says where", R.Said("M25_Eli_Again") && R.Said("M25_Priya_Yard") && R.At() == Step::Knock);
		Report("help: after the knocking", R.Helped("knocking"));
		R.In.bAtDoor = true;
		R.For(20.0);
		Report("the wall, the door, the glass, Joyce, the meter", R.At() == Step::Door && R.Said("M25_Priya_Stopping") && R.Said("M25_Joyce_Glass") && R.Last("M25_Priya_Meter") > R.Last("M25_Joyce_Glass"));
		Report("help: high first", R.Helped("up high") && !R.Helped("down low"));
		R.In.Read = 1;
		R.For(5.0);
		Report("twenty point eight, and now low", R.Said("M25_Eli_High") && R.Helped("down low"));
		R.In.Read = 2;
		R.For(8.0);
		Report("lower down it is less", R.Said("M25_Eli_Low") && R.Said("M25_Priya_Low") && R.Helped("wedge"));
		R.In.bDoor = true;
		R.For(0.1);
		Report("in", R.At() == Step::Drift);
	}
	{
		Run R;
		R.For(8.0);
		R.In.bAtDoor = R.In.bDoor = true;
		R.For(0.1);
		Report("he does not have to wait for anybody's sentence", R.At() == Step::Drift);
	}
	{
		Run R;
		R.ToDrift();
		R.For(4.0);
		Report("help: duck, the door is low", R.Helped("Duck") && !R.Helped("bolt"));
		R.In.Along = 2.0;
		R.For(4.0);
		Report("help: look at the bolt", R.Helped("bolt"));
		R.In.Looked = 1;
		R.For(9.0);
		Report("not from 1894; she goes on to the next", R.Said("M25_Eli_Steel") && R.Said("M25_Priya_Carrick") && R.Count(CueKind::SheGoes) == 1);
		R.In.Looked = 2;
		R.For(5.0);
		Report("and ahead to the third", R.Said("M25_Priya_Next") && R.Count(CueKind::SheGoes) == 2 && R.All.back().Number == 3.0);
		R.For(30.0);
		Report("as long as she is on her way nothing happens to her", R.Count(CueKind::SheFalls) == 0 && R.At() == Step::Drift);
		R.In.bSheReads = true;
		R.For(3.0);
		Report("she begins to read it out", R.Said("M25_Priya_Third") && R.Count(CueKind::SheFalls) == 0);
		R.For(4.0);
		Report("and is down, once", R.Count(CueKind::SheFalls) == 1 && R.At() == Step::Down);
		R.For(2.0);
		Report("he calls her", R.Said("M25_Eli_Priya"));
		Report("help: at once, and with both hands", R.Helped("Hold E") && std::any_of(R.All.begin(), R.All.end(), [](const Cue& C) { return C.PadText.find("Hold X") != std::string::npos; }));
		R.In.bPulls = true;
		R.For(12.0);
		R.In.bPulls = false;
		R.In.Breaths = 1;
		R.For(4.0);
		Report("it is on the floor, only on the floor", R.Said("M25_Eli_Pull") && R.Said("M25_Eli_Lying") && R.At() == Step::Down);
		R.In.bPulls = true;
		R.In.bSheIsUp = true;
		R.For(0.2);
		Report("not before he has put her down", R.At() == Step::Down);
		R.In.bPulls = false;
		R.For(0.2);
		Report("she is out of it, and comes round", R.At() == Step::Fresh && R.Count(CueKind::SheWakes) == 1);
		R.For(45.0);
		Report("they talk it over, then the fan", R.Said("M25_Priya_Damp") && R.Said("M25_Eli_Rule") && R.At() == Step::Air && R.Said("M25_Priya_Upright"));
	}
	{
		Run R;
		R.ToAir();
		R.For(8.0);
		Report("help: the fan", R.At() == Step::Air && R.Helped("Fetch the fan"));
		R.In.bFan = true;
		R.For(3.0);
		Report("help: the duct", R.Helped("end of the duct"));
		R.In.bDuct = true;
		R.In.AtChest = 0.3;
		R.In.AtFace = 0.01;
		R.For(6.0);
		Report("the meter shouts and he stands: his nose is fine", R.Said("M25_Eli_Shouting") && R.Helped("second door"));
		R.In.bRuns = true;
		R.For(6.0);
		Report("a fan without a way out: off with it", R.Said("M25_Priya_Off") && R.Helped("Turn the fan off") && !R.Said("M25_Priya_Candle"));
		R.In.bRuns = false;
		R.In.bWayOut = true;
		R.For(6.0);
		Report("the second door: it pulls", R.Said("M25_Eli_Draught") && R.Helped("Start the fan"));
		R.In.bRuns = true;
		R.For(8.0);
		Report("now the stubs", R.Said("M25_Priya_Candle") && R.Helped("Light the stubs"));
		R.In.bOneWentOut = true;
		R.For(4.0);
		Report("one goes out", R.Said("M25_Eli_Pinched"));
		R.In.Burn = 3;
		R.For(20.0);
		Report("three of them are not enough", R.At() == Step::Air);
		R.In.Burn = 4;
		R.In.bLowest = true;
		R.For(8.0);
		Report("the lowest one burns: on", R.At() == Step::Cache && R.Said("M25_Eli_Burns") && R.Said("M25_Priya_NotKneeling"));
		R.For(3.0);
		Report("help: what she was reading", R.Helped("what she was reading"));
		R.In.bWinze = true;
		R.In.bBox = true;
		R.For(40.0);
		Report("in any order, but not without the writing", R.At() == Step::Cache && R.Said("M25_Eli_Up") && R.Said("M25_Priya_Meant"));
		R.In.bLine = true;
		R.For(16.0);
		Report("don't kneel", R.Said("M25_Priya_Line") && R.Said("M25_Priya_Sevens") && R.At() == Step::Back);
	}
	{
		Run R;
		R.ToBack();
		R.For(14.0);
		Report("Joyce: where does it all go?", R.At() == Step::Back && R.Said("M25_Joyce_Rods") && R.Said("M25_Priya_Question") && R.Said("M25_Priya_Behind"));
		Report("help: back to the yard", R.Helped("Back to the yard"));
		R.In.bOut = true;
		R.For(3.0);
		Report("help: the wedge", R.Helped("put the wedge in"));
		Report("nothing knocks before that", R.Count(CueKind::Knock) == 0);
		R.In.bShut = true;
		R.For(8.0);
		Report("it goes nowhere, and it is quiet", R.Said("M25_Eli_Wedge") && R.Count(CueKind::Knock) == 0);
		R.For(8.0);
		Report("three times", R.Count(CueKind::Knock) == 3);
		R.For(14.0);
		Report("he put the wedge in", R.Said("M25_Eli_Did") && R.At() == Step::Done && R.Count(CueKind::Done) == 1);
		R.For(60.0);
		Report("and that is that", R.Count(CueKind::Knock) == 3 && R.Count(CueKind::Done) == 1);
	}
	{
		Packs P;
		P.bRelay = P.bMeter = false;
		Run R(P);
		R.ToBack();
		R.In.bOut = R.In.bShut = true;
		R.For(50.0);
		Report("without the meter: a candle, and it goes small", R.Said("M25_Priya_NoMeter") && R.Said("M25_Eli_FlameLow") && !R.Said("M25_Eli_Low") && R.Helped("Hold a candle in"));
		Report("without the relay: no Joyce, and nobody answers her", !R.Said("M25_Joyce_Glass") && !R.Said("M25_Joyce_Rods") && !R.Said("M25_Priya_Question"));
		Report("it can be finished all the same", R.At() == Step::Done);
	}
	{
		Run R;
		R.ToDown();
		std::vector<Cue> Out = R.M.GoTo(Step::Down);
		Report("once more from where she lies", R.At() == Step::Down && !Out.empty() && Out.front().Kind == CueKind::SheFalls);
		R.In.bPulls = false;
		R.In.Breaths = 0;
		R.All.clear();
		R.For(3.0);
		Report("he calls her again, and nobody falls twice", R.Said("M25_Eli_Priya") && R.Count(CueKind::SheFalls) == 0);
		R.M.GoTo(Step::Air);
		R.For(12.0);
		Report("the console goes anywhere", R.At() == Step::Air && R.Said("M25_Priya_Fan"));
	}
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
