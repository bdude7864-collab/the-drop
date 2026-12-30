// THE DROP - feet: they stand still while they stand, and whoever turns round takes steps.
#include "../Source/TheDrop/Cast/TDFooting.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>

using namespace TD::Cast;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

double Turn(double From, double To)
{
	const double D = std::fmod(To - From, 360.0);
	return D > 180.0 ? D - 360.0 : D < -180.0 ? D + 360.0 : D;
}

// Where a body that faces Yaw wants its feet: Wide apart, the left one Ahead.
void Stance(double Yaw, double Wide, double Ahead, Foot (&Out)[2])
{
	const double R = Yaw * 3.14159265358979 / 180.0, C = std::cos(R), S = std::sin(R);
	for (int I = 0; I < 2; ++I)
	{
		const double Side = I == 0 ? -0.5 * Wide : 0.5 * Wide, Front = I == 0 ? Ahead : -Ahead;
		Out[I].X = 100.0 + Front * C - Side * S;
		Out[I].Y = -40.0 + Front * S + Side * C;
		Out[I].Z = 9.0;
		Out[I].Yaw = Yaw + (I == 0 ? -12.0 : 12.0);
	}
}

struct Seen
{
	double Slid = 0.0;          // cm, of a foot that stands
	double BothUp = 0.0;        // seconds in which no foot stands
	double MostTwist = 0.0;     // degrees between a foot and where the body wants it
	double MostAway = 0.0;      // cm
	double Highest = 0.0;
	double Restless = 0.0;      // the last second in which a foot moved
	int Again = 0;              // the same foot twice, one after the other
};

template<class F> Seen Watch(Footing& Feet, double Seconds, double Dt, double Haste, F Wants)
{
	Seen Out;
	Foot Want[2];
	int LastSide = -1;
	bool bWasUp[2] = {false, false};
	for (double T = 0.0; T < Seconds; T += Dt)
	{
		const Foot Before[2] = {Feet.Get(0), Feet.Get(1)};
		const bool bFirst = T == 0.0;
		Wants(T, Want);
		Feet.Tick(Dt, Want, Haste);
		bool bUp[2];
		for (int S = 0; S < 2; ++S)
		{
			const Foot& Now = Feet.Get(S);
			bUp[S] = Feet.GetAir(S) > 0.0;
			const double Moved = std::hypot(Now.X - Before[S].X, Now.Y - Before[S].Y);
			if (!bUp[S] && !bWasUp[S] && !bFirst)
			{
				Out.Slid += Moved;
			}
			if (bUp[S] && !bWasUp[S])
			{
				Out.Again += LastSide == S ? 1 : 0;
				LastSide = S;
			}
			Out.Restless = Moved > 1e-9 && !bFirst ? T : Out.Restless;
			Out.MostTwist = (std::max)(Out.MostTwist, std::fabs(Turn(Now.Yaw, Want[S].Yaw)));
			Out.MostAway = (std::max)(Out.MostAway, std::hypot(Now.X - Want[S].X, Now.Y - Want[S].Y));
			Out.Highest = (std::max)(Out.Highest, Now.Z - Want[S].Z);
		}
		Out.BothUp += bUp[0] && bUp[1] ? Dt : 0.0;
		bWasUp[0] = bUp[0];
		bWasUp[1] = bUp[1];
	}
	return Out;
}

void TestStands()
{
	Footing Feet;
	const Seen S = Watch(Feet, 20.0, 1.0 / 60.0, 0.0, [](double T, Foot (&Want)[2])
	{
		Stance(6.0 * std::sin(1.3 * T), 28.0 + 3.0 * std::sin(0.9 * T), 4.0 + 2.0 * std::sin(0.7 * T), Want);
	});
	char B[200];
	std::snprintf(B, sizeof B, "a body that sways for 20 s: slid %.3f cm, %d steps", S.Slid, Feet.GetSteps());
	Report("t1 somebody who sways keeps the feet where they are", S.Slid == 0.0 && Feet.GetSteps() == 0, B);
}

void TestTurns()
{
	char B[300];
	Footing Feet;
	// round by 180 degrees in terror, with a start and an end that are not sudden
	const auto Yaw = [](double T) { const double U = (std::min)(T / 0.95, 1.0); return 180.0 * U * U * (3.0 - 2.0 * U); };
	const Seen S = Watch(Feet, 3.0, 1.0 / 60.0, 1.0, [&Yaw](double T, Foot (&Want)[2]) { Stance(Yaw(T), 32.0, 6.0, Want); });
	Foot Want[2];
	Stance(180.0, 32.0, 6.0, Want);
	const double Left = (std::max)(std::hypot(Feet.Get(0).X - Want[0].X, Feet.Get(0).Y - Want[0].Y), std::hypot(Feet.Get(1).X - Want[1].X, Feet.Get(1).Y - Want[1].Y));
	std::snprintf(B, sizeof B, "%d steps, quiet after %.2f s, slid %.3f cm, both feet up %.2f s, at most %.0f degrees and %.0f cm behind, %.1f cm off in the end, the same foot twice: %d", Feet.GetSteps(), S.Restless, S.Slid, S.BothUp, S.MostTwist,
		S.MostAway, Left, S.Again);
	Report("t2 whoever whirls round takes some quick steps", Feet.GetSteps() >= 4 && Feet.GetSteps() <= 9 && S.Slid < 0.01 && S.BothUp < 0.35 && S.MostTwist < 75.0 && S.MostAway < 32.0 && S.Restless < 1.7 && Left < 7.0 && S.Again <= 1, B);
	const int Before = Feet.GetSteps();
	const Seen Home = Watch(Feet, 5.0, 1.0 / 60.0, 0.1, [](double T, Foot (&W)[2]) { Stance(180.0 - 60.0 * (std::min)(T, 3.0), 28.0, 3.0, W); });
	std::snprintf(B, sizeof B, "%d steps in 3 s, slid %.3f cm, both feet up %.2f s, at most %.0f degrees behind, lifted by %.1f cm", Feet.GetSteps() - Before, Home.Slid, Home.BothUp, Home.MostTwist, Home.Highest);
	Report("t3 and slower ones on the way back", Feet.GetSteps() - Before >= 5 && Feet.GetSteps() - Before <= 12 && Home.Slid < 0.01 && Home.BothUp < 0.2 && Home.MostTwist < 60.0 && Home.Highest > 5.0 && Home.Highest < 6.0, B);
}

void TestStance()
{
	Footing Feet;
	// from one loop into another whose feet stand wider and one before the other
	const Seen S = Watch(Feet, 3.0, 1.0 / 60.0, 0.8, [](double T, Foot (&Want)[2])
	{
		const double U = (std::min)((std::max)((T - 0.5) / 0.35, 0.0), 1.0);
		Stance(0.0, 24.0 + 18.0 * U, 14.0 * U, Want);
	});
	char B[200];
	std::snprintf(B, sizeof B, "%d steps, slid %.3f cm, both feet up %.2f s, quiet after %.2f s", Feet.GetSteps(), S.Slid, S.BothUp, S.Restless);
	Report("t4 from one stance to another it takes a step with each foot", Feet.GetSteps() >= 2 && Feet.GetSteps() <= 4 && S.Slid < 0.01 && S.BothUp < 0.12 && S.Restless < 1.5, B);
}

void TestPlaces()
{
	Footing Feet;
	Foot Want[2];
	Stance(0.0, 28.0, 0.0, Want);
	Feet.Tick(0.016, Want, 0.0);
	for (Foot& F : Want) { F.X += 500.0; }
	Feet.Tick(0.016, Want, 0.0);
	const bool bThere = Feet.Get(0).X == Want[0].X && Feet.GetAir(0) == 0.0 && Feet.GetSteps() == 0;
	for (Foot& F : Want) { F.X += 40.0; }
	Feet.Reset();
	Feet.Tick(0.016, Want, 0.0);
	Report("t5 whoever is put somewhere else stands there at once", bThere && Feet.Get(1).X == Want[1].X, "five metres on, and after a new start");
	int Steps[2];
	double X[2];
	const double Rates[2] = {1.0 / 30.0, 1.0 / 144.0};
	for (int I = 0; I < 2; ++I)
	{
		Footing One;
		Watch(One, 3.0, Rates[I], 0.5, [](double T, Foot (&W)[2]) { Stance((std::min)(T * 150.0, 150.0), 30.0, 5.0, W); });
		Steps[I] = One.GetSteps();
		X[I] = One.Get(0).X;
	}
	char B[160];
	std::snprintf(B, sizeof B, "%d and %d steps, %.1f cm apart", Steps[0], Steps[1], std::fabs(X[0] - X[1]));
	Report("t6 much the same at every frame rate", std::abs(Steps[0] - Steps[1]) <= 1 && std::fabs(X[0] - X[1]) < 7.0, B);
	const double Nan = std::numeric_limits<double>::quiet_NaN(), Inf = std::numeric_limits<double>::infinity();
	Footing Odd;
	Stance(0.0, 28.0, 0.0, Want);
	Odd.Tick(0.016, Want, 0.5);
	bool bOk = true;
	for (const double V : {Nan, Inf, -Inf, 1e300, -5.0, 0.0})
	{
		Foot Wrong[2] = {Want[0], Want[1]};
		Wrong[1].Yaw = V;
		Odd.Tick(0.016, Wrong, V);
		Odd.Tick(V, Want, V);
		for (int S = 0; S < 2; ++S)
		{
			bOk = bOk && std::isfinite(Odd.Get(S).X) && std::isfinite(Odd.Get(S).Yaw) && std::isfinite(Odd.Get(S).Z);
		}
	}
	Report("t7 no rubbish out, whatever goes in", bOk, "directions, times and haste that are no numbers, negative, endless");
}

double Away(const LegPoint& A, const LegPoint& B) { return std::sqrt((A.X - B.X) * (A.X - B.X) + (A.Y - B.Y) * (A.Y - B.Y) + (A.Z - B.Z) * (A.Z - B.Z)); }

void TestLeg()
{
	const LegPoint Forward{0.0, 1.0, 0.0};
	const Leg Bent{{10.0, 0.0, 90.0}, {11.0, 9.0, 49.0}, {12.0, -2.0, 9.0}}, Straight{{10.0, 0.0, 90.0}, {10.0, 0.0, 48.0}, {10.0, 0.0, 6.0}};
	bool bOk = true;
	double Worst = 0.0, Least = 1e9;
	for (const Leg& Was : {Bent, Straight})
	{
		for (double X = -20.0; X <= 40.0; X += 5.0)
		{
			for (double Y = -25.0; Y <= 25.0; Y += 5.0)
			{
				const LegPoint To{X, Y, 14.0};
				LegPoint Bend;
				const Leg Now = BendLeg(Was, To, Forward, Bend);
				const double Upper = std::fabs(Away(Now.Hip, Now.Knee) - Away(Was.Hip, Was.Knee)), Lower = std::fabs(Away(Now.Knee, Now.Ankle) - Away(Was.Knee, Was.Ankle));
				Worst = (std::max)({Worst, Upper, Lower});
				const bool bReach = Away(Was.Hip, To) < (Away(Was.Hip, Was.Knee) + Away(Was.Knee, Was.Ankle)) * 0.999;
				bOk = bOk && (!bReach || Away(Now.Ankle, To) < 1e-6);
				Least = (std::min)(Least, Bend.Y);
			}
		}
	}
	LegPoint Same;
	const Leg As = BendLeg(Bent, Bent.Ankle, Forward, Same);
	char B[200];
	std::snprintf(B, sizeof B, "bones %.1e cm longer at most, the knee points forward by %.2f at least, left alone it moves %.3f cm", Worst, Least, Away(As.Knee, Bent.Knee));
	Report("t8 a leg reaches, keeps its length and bends at the knee", bOk && Worst < 1e-6 && Least > 0.5 && Away(As.Knee, Bent.Knee) < 0.35, B);
	LegPoint Bend;
	const Leg Far = BendLeg(Bent, LegPoint{10.0, 60.0, 0.0}, Forward, Bend);
	std::snprintf(B, sizeof B, "%.1f cm from the hip", Away(Far.Hip, Far.Ankle));
	Report("t9 what is out of reach it comes near", std::isfinite(Far.Knee.X) && Away(Far.Hip, Far.Ankle) > 80.0 && std::fabs(Away(Far.Hip, Far.Knee) - Away(Bent.Hip, Bent.Knee)) < 1e-6, B);
}
} // namespace

int main()
{
	TestStands();
	TestTurns();
	TestStance();
	TestPlaces();
	TestLeg();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
