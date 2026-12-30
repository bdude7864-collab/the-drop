// THE DROP - mission 2.7's small rules: over the river on a pulley, dots that shine back, signals on a whistle.
// g++ test_river.cpp ../Source/TheDrop/Rope/TDLineAcross.cpp ../Source/TheDrop/Rope/TDCrossing.cpp ../Source/TheDrop/Mission/TDStations.cpp ../Source/TheDrop/Mission/TDWhistle.cpp
#include "../Source/TheDrop/Mission/TDStations.h"
#include "../Source/TheDrop/Mission/TDWhistle.h"
#include "../Source/TheDrop/Rope/TDCrossing.h"

#include <cmath>
#include <cstdio>

using namespace TD::Rope;
using namespace TD::Mission;

static int Passed = 0, Failed = 0;
static void Check(bool bOk, const char* What)
{
	std::printf("[%s] %s\n", bOk ? "PASS" : "FAIL", What);
	(bOk ? Passed : Failed)++;
}

struct Trip { CrossState End = CrossState::On; double Seconds = 0.0, Lowest = 9.0, Most = 0.0, Fastest = 0.0; };

static Trip Go(double Length, double Pull, double Warm = 1.0, double Holds = 2.3, double FarLower = 0.2)
{
	LineAcross L;
	L.Length = Length;
	L.Rise = -FarLower;
	Crosser W;
	W.Holds = Holds;
	Crossing C;
	C.Begin(L, W);
	Trip T;
	for (; T.Seconds < 120.0 && C.GetState() == CrossState::On; T.Seconds += 1.0 / 60.0)
	{
		C.Tick(1.0 / 60.0, Pull, false, Warm);
		T.Lowest = std::fmin(T.Lowest, C.GetClear());
		T.Most = std::fmax(T.Most, C.GetShare());
		T.Fastest = std::fmax(T.Fastest, std::fabs(C.GetSpeed()));
	}
	T.End = C.GetState();
	return T;
}

int main()
{
	// the line: 40 cm too long at first, 4 cm at a stroke
	const Trip Good = Go(11.72, 1.0);
	std::printf("       right: %.1f s, clear %.2f m, share %.2f, fastest %.1f m/s\n", Good.Seconds, Good.Lowest, Good.Most, Good.Fastest);
	Check(Good.End == CrossState::Over, "hauled as it should be: he gets over");
	Check(Good.Lowest > 0.0, "with dry boots");
	Check(Good.Most > 0.75 && Good.Most < 1.0, "and the spike holds, but not by much");
	Check(Good.Seconds > 8.0 && Good.Seconds < 45.0, "in less than a minute");
	Check(Good.Fastest < 3.0, "at a speed at which one can still think");

	const Trip Tight = Go(11.36, 1.0);
	Check(Tight.End == CrossState::Broken, "hauled as tight as it goes: the spike breaks under him");
	Check(Tight.Lowest > 0.0, "before that it had looked very good");
	Check(Go(11.36, 1.0, 1.0, 9.0).End == CrossState::Over, "on two bolts that hold, the same line is nothing special");

	const Trip Slack = Go(12.24, 1.0);
	std::printf("       slack: %.1f s, clear %.2f m, share %.2f\n", Slack.Seconds, Slack.Lowest, Slack.Most);
	Check(Slack.Lowest < -0.25, "left slack: the river has him by the legs");
	Check(Slack.Seconds > 1.4 * Good.Seconds || Slack.End != CrossState::Over, "and it takes him much longer, or he does not get there");
	const Trip Bathed = Go(12.40, 1.0, 0.5);
	Check(Bathed.End == CrossState::On, "with cold hands and forty centimetres too much he hangs in the middle and stays there");

	{
		LineAcross L;
		L.Length = 11.72;
		Crossing C;
		C.Begin(L, Crosser());
		for (int I = 0; I < 60 * 40; ++I) { C.Tick(1.0 / 60.0, 0.0, false); }
		Check(C.GetState() == CrossState::On && std::fabs(C.GetSpeed()) < 0.02, "who does nothing rolls out and comes to a stand");
		Check(C.GetAlong() > 4.0 && C.GetAlong() < 8.0, "about in the middle");
		const double At = C.GetAlong();
		for (int I = 0; I < 60 * 60 && C.GetState() == CrossState::On; ++I) { C.Tick(1.0 / 60.0, -1.0, false); }
		Check(C.GetState() == CrossState::Back && C.GetAlong() < At, "and can pull himself back again");
		C.Begin(L, Crosser());
		for (int I = 0; I < 60 * 3; ++I) { C.Tick(1.0 / 60.0, 0.0, true); }
		Check(std::fabs(C.GetSpeed()) < 0.01 && C.GetAlong() < 1.4, "with a glove on the rope he stays where he is");
		C.Begin(L, Crosser(), true);
		Check(C.GetAlong() > 10.0, "from the other side it begins at the other end");
	}

	// the dots
	const double Lamp = 1500.0, Over = 0.11;
	auto Ratio = [&](double M, double E) { return DotShine(M, Over, Lamp, E) / RockShine(M, Lamp); };
	Check(Ratio(20.0, 0.0) > 1000.0, "at twenty metres the dot is a thousand times as bright as the rock");
	Check(Ratio(1.0, 0.0) < 15.0, "at one metre it is a bit of tin");
	Check(Ratio(20.0, 0.0) > Ratio(8.0, 0.0) && Ratio(8.0, 0.0) > Ratio(3.0, 0.0), "the farther away, the more it stands out");
	Check(Ratio(10.0, 40.0) < 0.5 * Ratio(10.0, 0.0) && Ratio(10.0, 65.0) <= 0.0, "seen from the side it says less, and then nothing");
	Check(DotShine(40.0, Over, Lamp, 10.0) > 100.0, "across the whole gallery it is still brighter than a sheet of paper in daylight is dark");
	Check(DotShine(10.0, 1.0, Lamp, 0.0) < 0.02 * DotShine(10.0, Over, Lamp, 0.0), "somebody whose lamp stands a metre beside him sees almost nothing of it");
	StationFinder F;
	bool bOnce = false;
	for (int I = 0; I < 20; ++I) { bOnce = F.Tick(0.016, 800.0, 5.0) || bOnce; }
	Check(!bOnce, "a third of a second is not enough");
	int Times = 0;
	for (int I = 0; I < 60; ++I) { Times += F.Tick(0.016, 800.0, 5.0) ? 1 : 0; }
	Check(Times == 1 && F.IsFound(), "half a second is, and it is found once");
	F.Reset();
	for (int I = 0; I < 200; ++I) { F.Tick(0.016, 800.0, 40.0); }
	Check(!F.IsFound(), "something that shines at the edge of the eye is not found");

	// the whistle
	Whistle W;
	auto Send = [&](int N, double Gap)
	{
		Signal Got = Signal::None;
		for (int I = 0; I < N; ++I)
		{
			W.Blow();
			for (double T = 0.0; T < Gap; T += 0.02) { const Signal S = W.Tick(0.02); if (S != Signal::None) { Got = S; } }
		}
		for (double T = 0.0; T < 2.0; T += 0.02) { const Signal S = W.Tick(0.02); if (S != Signal::None) { Got = S; } }
		return Got;
	};
	Check(Send(1, 0.4) == Signal::Stop && Send(2, 0.4) == Signal::Up && Send(3, 0.4) == Signal::Down && Send(4, 0.4) == Signal::RopeFree, "one stop, two up, three down, four off the rope");
	Check(Send(6, 0.3) == Signal::Help && Send(9, 0.3) == Signal::Help, "six is help, and so is anything more");
	Check(Send(5, 0.3) == Signal::Unclear, "five is nothing");
	Check(Send(2, 1.4) == Signal::Stop, "two that are too far apart are two signals of one");
	W.Blow();
	W.Blow();
	Check(W.GetBlasts() == 1, "a key that is held or bounces blows once");
	Check(Send(0, 0.1) == Signal::Stop && !W.IsOpen(), "and silence is silence");

	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
