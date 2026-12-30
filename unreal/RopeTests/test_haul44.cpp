// THE DROP - hand over hand against a river that rises, without the engine.
#include "Mission/TDHaul44.h"

#include <cmath>
#include <cstdio>

using namespace TD::Haul44;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }

	struct Way { double Took = 0.0, Lost = 0.0, Tired = 0.0; int Swept = 0, Pulls = 0; bool bThere = false; };
	// Listens: he holds on as soon as it hums, after Slow seconds
	Way Goes(double Metres, double Rising, unsigned Seed, bool bListens, double Slow = 0.35)
	{
		River R(Seed);
		Hauler H;
		H.Put(Metres, Metres);
		Way Out;
		double Heard = 0.0, Last = Metres;
		const double Dt = 0.02;
		for (; Out.Took < 900.0 && H.Left() > 0.0; Out.Took += Dt)
		{
			R.Tick(Dt, Rising);
			Heard = R.Hums() > 0.0 ? Heard + Dt : 0.0;
			Hands W;
			W.bHold = bListens && Heard > Slow;
			W.bPull = !W.bHold;
			const double Tie = std::ceil((H.Left() + 0.01) / 10.0) * 10.0;
			const Did D = H.Tick(Dt, W, R, Tie);
			if (D == Did::Swept) { ++Out.Swept; }
			if (H.Left() > Last) { Out.Lost += H.Left() - Last; }
			Last = H.Left();
			Out.Tired = std::fmax(Out.Tired, H.Tired());
		}
		Out.bThere = H.Left() <= 0.0;
		Out.Pulls = H.Pulls();
		return Out;
	}
}

int main()
{
	int Fine = 0, Late = 0, Deaf = 0;
	double Sum = 0.0, DeafLost = 0.0, SumLate = 0.0;
	for (unsigned S = 1; S <= 20; ++S)
	{
		const Way A = Goes(60.0, 0.6, S, true), B = Goes(60.0, 0.6, S, true, 1.75), C = Goes(60.0, 0.6, S, false);
		Fine += A.bThere && A.Swept == 0 ? 1 : 0;
		Late += B.bThere ? 1 : 0;
		Deaf += C.bThere ? 1 : 0;
		Sum += A.Took;
		SumLate += B.Took;
		DeafLost += C.Lost;
	}
	std::printf("   sixty metres: %.0f s for whoever listens, %.0f s for whoever is slow; who never holds on loses %.0f m on the way\n", Sum / 20.0, SumLate / 20.0, DeafLost / 20.0);
	Check("h_listens", Fine == 20 && Sum / 20.0 > 80.0 && Sum / 20.0 < 180.0, "whoever holds on when it hums is never swept off");
	Check("h_slow", Late == 20 && SumLate >= Sum, "whoever is slow gets there too, later");
	Check("h_deaf", DeafLost / 20.0 > 12.0, "who never holds on goes back and forth");
	Check("h_there", Deaf >= 18, "but nobody is stuck there for ever");
	const Way Easy = Goes(37.0, 0.1, 7, true), Hard = Goes(37.0, 1.0, 7, true);
	Check("h_rises", Hard.Took > Easy.Took && Hard.bThere, "the higher the river the longer it takes");
	Check("h_tired", Easy.Tired < 0.95, "his arms last");
	{
		River R(3);
		bool bWarned = true;
		double Hum = 0.0;
		int Gulps = 0;
		bool bWas = false;
		for (double T = 0.0; T < 200.0; T += 0.01)
		{
			R.Tick(0.01, 0.5);
			if (R.Comes() && !bWas) { ++Gulps; bWarned = bWarned && Hum > 1.0; }
			bWas = R.Comes();
			Hum = R.Hums() > 0.0 && !R.Comes() ? Hum + 0.01 : 0.0;
		}
		std::printf("   %d gulps in 200 s\n", Gulps);
		Check("r_warns", bWarned && Gulps > 15 && Gulps < 40, "it never comes without a warning");
	}
	{
		// swept off, the next tie stops him
		River R(5);
		Hauler H;
		H.Put(24.0, 24.0);
		double Most = 0.0;
		for (double T = 0.0; T < 60.0; T += 0.02) { R.Tick(0.02, 1.0); H.Tick(0.02, Hands(), R, 30.0); Most = std::fmax(Most, H.Left()); }
		Check("s_tie", Most <= 30.0 + 1.0e-6 && Most > 29.0, "nobody goes further back than to where it is tied off");
	}
	std::printf("haul44: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
