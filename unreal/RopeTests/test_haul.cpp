// THE DROP - tests for the haul system (Rope/TDHaul): strokes, the clamp that holds, the running pulley that has to be set back, snags, and
// the load that arrives.
#include "../Source/TheDrop/Rope/TDHaul.h"

#include <cmath>
#include <cstdio>
#include <limits>

using namespace TD::Rope;

namespace
{
int Passed = 0;
int Failed = 0;
constexpr double Step = 1.0 / 60.0;

void Check(bool bOk, const char* What, double Got = 0.0)
{
	bOk ? ++Passed : ++Failed;
	std::printf("[%s] %s  %.5f\n", bOk ? "PASS" : "FAIL", What, Got);
}

bool Near(double A, double B, double By = 1e-6) { return std::fabs(A - B) <= By; }

HaulInput Pull(double Strength = 1.0, int Helpers = 0)
{
	HaulInput I;
	I.bPull = true;
	I.Strength = Strength;
	I.Helpers = Helpers;
	return I;
}

HaulInput Lower()
{
	HaulInput I;
	I.bLower = true;
	return I;
}

HaulInput Back()
{
	HaulInput I;
	I.bSetBack = true;
	return I;
}

void Run(Haul& H, double Seconds, const HaulInput& I)
{
	const int N = static_cast<int>(std::lround(Seconds * 60.0));
	for (int K = 0; K < N; ++K) { H.Tick(Step, I); }
}

int Count(Haul& H, HaulNews What)
{
	int N = 0;
	HaulNews Got;
	while (H.TakeNews(Got)) { N += Got == What ? 1 : 0; }
	return N;
}

// Pulls, setting back whenever it has to be, until the load is at M or the time is up.
void Up(Haul& H, double M, double Most = 200.0)
{
	for (double T = 0.0; T < Most && H.GetMoved() < M - 1e-9 && H.GetState() != HaulState::Arrived && H.GetState() != HaulState::Caught; T += Step)
	{
		H.Tick(Step, H.GetState() == HaulState::AtTheAnchor || H.GetState() == HaulState::SettingBack ? Back() : Pull());
	}
}
} // namespace

int main()
{
	const double Nan = std::numeric_limits<double>::quiet_NaN();
	const double Weight = 95.0 * 9.81 * (std::sin(35.0 / 57.29577951308232) + 0.35 * std::cos(35.0 / 57.29577951308232));
	const double Needed = Weight / 2.4;
	const double T1 = 0.7 + 0.9 * (Needed / 420.0) * (Needed / 420.0);
	{
		Haul H;
		Check(H.GetState() == HaulState::Holding && H.GetMoved() == 0.0 && Near(H.GetWeight(), Weight), "h1 at the beginning the clamp holds", H.GetWeight());
		HaulSetup S;
		S.LoadKg = Nan;
		S.SlopeDegrees = 90.0;
		S.Friction = -3.0;
		S.Strands = 4;
		H.Begin(S);
		Check(Near(H.GetWeight(), 95.0 * 9.81), "h2 hanging free he weighs what he weighs, nonsense is mended", H.GetWeight());
	}
	{
		Haul H;
		H.Tick(Nan, Pull());
		H.Tick(-1.0, Pull());
		H.Tick(0.0, Pull());
		Check(H.GetMoved() == 0.0 && H.GetState() == HaulState::Holding, "h3 no time, nothing happens");
		bool bSmooth = true;
		double Last = 0.0;
		for (int K = 0; K < 60; ++K)
		{
			H.Tick(Step, Pull());
			const double D = H.GetMoved() - Last;
			bSmooth = bSmooth && D > 0.0 && D <= 0.2 * 1.5 / T1 / 60.0 + 1e-6 && H.GetState() == HaulState::Pulling && Near(H.GetHandForce(), Needed);
			Last = H.GetMoved();
		}
		const double U = 1.0 / T1;
		Check(bSmooth && Near(H.GetMoved(), 0.2 * U * U * (3.0 - 2.0 * U)) && Near(H.GetStroke(), U), "h4 a stroke moves it smoothly", H.GetMoved());
		Run(H, 0.5, Pull());
		Check(Near(H.GetMoved(), 0.18) && Near(H.GetUsed(), 0.18) && H.GetStroke() == 0.0 && H.GetHandForce() == 0.0 && H.GetState() == HaulState::Pulling, "h5 then the clamp has it and his hands go back", H.GetMoved());
		HaulNews A = HaulNews::Arrived, B = HaulNews::Arrived, C = HaulNews::Arrived;
		const bool bA = H.TakeNews(A), bB = H.TakeNews(B), bC = H.TakeNews(C);
		Check(bA && bB && !bC && A == HaulNews::Stroke && B == HaulNews::ClampHolds, "h6 and it is told in this order");
		Run(H, 0.3, Pull());
		Check(H.GetMoved() > 0.18 && H.GetStroke() > 0.0, "h7 the next stroke comes by itself", H.GetMoved());
	}
	{
		Haul H;
		Run(H, 0.6, Pull());
		const double U = 0.6 / T1;
		H.Tick(Step, HaulInput());
		Check(Near(H.GetMoved(), 0.2 * U * U * (3.0 - 2.0 * U) - 0.02) && H.GetState() == HaulState::Holding && H.GetStroke() == 0.0, "h8 a broken stroke keeps what it won, less the slack", H.GetMoved());
		const double Was = H.GetMoved();
		Run(H, 0.05, Pull());
		H.Tick(Step, HaulInput());
		Check(Near(H.GetMoved(), Was), "h9 it never settles behind where the stroke began", H.GetMoved() - Was);
	}
	{
		Haul A, B;
		for (int K = 0; K < 1200; ++K) { A.Tick(Step, Pull()); }
		for (int K = 0; K < 200; ++K) { B.Tick(0.1, Pull()); }
		Check(Near(A.GetMoved(), B.GetMoved(), 1e-9) && A.GetMoved() > 1.5, "h10 the frame rate makes no difference", A.GetMoved() - B.GetMoved());
	}
	{
		Haul H;
		Run(H, 60.0, Pull());
		Check(H.GetMoved() == 3.0 && H.GetUsed() == 3.0 && H.GetState() == HaulState::AtTheAnchor && Near(H.GetHandForce(), 420.0), "h11 the running pulley is at the anchor", H.GetMoved());
		Check(Count(H, HaulNews::AtTheAnchor) == 1, "h12 which is told once");
		H.Tick(Step, Back());
		Check(H.GetState() == HaulState::SettingBack, "h13 he sets it back");
		Run(H, 2.3, Pull());
		Check(H.GetState() == HaulState::SettingBack && H.GetMoved() == 3.0, "h14 nothing hurries that");
		Run(H, 0.3, HaulInput());
		Check(H.GetUsed() == 0.0 && H.GetMoved() == 3.0 && H.GetState() == HaulState::Holding && Count(H, HaulNews::SetBack) == 1, "h15 and it can come on again", H.GetUsed());
		Run(H, 1.0, Pull());
		Check(H.GetMoved() > 3.05, "h16 as it does", H.GetMoved());
	}
	{
		Haul H;
		Run(H, 2.0, Pull(0.0));
		Check(H.GetMoved() == 0.0 && H.GetState() == HaulState::TooHeavy && Near(H.GetHandForce(), 147.0), "h17 worn out he cannot move it", H.GetHandForce());
		Run(H, 1.0, Pull(1.0, 1));
		Check(Near(H.GetMoved(), 0.18), "h18 two pull faster", H.GetMoved());
		Run(H, 30.0, Pull());
		const double Was = H.GetMoved();
		Run(H, 2.0, Lower());
		Check(Near(Was - H.GetMoved(), 0.5, 0.021) && H.GetState() == HaulState::Lowering && Near(H.GetMoved(), H.GetUsed(), 1e-9), "h19 it goes down when he lets it", Was - H.GetMoved());
		Run(H, 60.0, Lower());
		Check(H.GetMoved() == 0.0 && H.GetUsed() == 0.0 && H.GetState() == HaulState::Lowering, "h20 and no farther than to the bottom", H.GetMoved());
	}
	{
		HaulSetup S;
		S.SnagCount = 1;
		S.Snags[0] = 1.0;
		Haul H;
		H.Begin(S);
		Run(H, 15.0, Pull());
		Check(H.GetState() == HaulState::Caught || Near(H.GetMoved(), 0.5, 0.5), "h21 the load gets caught", H.GetMoved());
		H.Begin(S);
		for (int K = 0; K < 3000 && H.GetState() != HaulState::Caught; ++K) { H.Tick(Step, Pull()); }
		Check(H.GetState() == HaulState::Caught && H.GetMoved() == 1.0, "h22 exactly there", H.GetMoved());
		Check(Count(H, HaulNews::Caught) == 1, "h23 which is told once");
		Run(H, 2.0, Pull());
		Run(H, 1.0, HaulInput());
		Run(H, 1.9, Pull());
		Check(H.GetMoved() == 1.0, "h24 pulling does not help", H.GetMoved());
		Run(H, 0.2, Pull());
		Check(Count(H, HaulNews::Slips) == 1 && H.GetMoved() < 0.75, "h25 after four seconds of it the clamp slips", H.GetMoved());
		for (int K = 0; K < 3000 && H.GetState() != HaulState::Caught; ++K) { H.Tick(Step, Pull()); }
		Check(H.GetState() == HaulState::Caught && H.GetMoved() == 1.0, "h26 and it is caught again", H.GetMoved());
		Run(H, 0.9, Lower());
		Check(Count(H, HaulNews::Free) == 0, "h27 a little down is not enough", H.GetMoved());
		Run(H, 0.2, Lower());
		Check(Count(H, HaulNews::Free) == 1, "h28 a quarter of a metre is", H.GetMoved());
		Up(H, 1.5);
		Check(H.GetMoved() > 1.4 && H.GetState() != HaulState::Caught, "h29 then it comes past", H.GetMoved());
	}
	{
		HaulSetup S;
		S.Length = 5.0;
		Haul H;
		H.Begin(S);
		Up(H, 5.0);
		Check(H.GetState() == HaulState::Arrived && H.GetMoved() == 5.0, "h30 it arrives", H.GetMoved());
		Check(Count(H, HaulNews::Arrived) == 1, "h31 which is told once");
		Run(H, 3.0, Lower());
		Check(H.GetState() == HaulState::Arrived && H.GetMoved() == 5.0 && H.GetHandForce() == 0.0, "h32 and stays", H.GetMoved());
	}
	{
		HaulSetup S;
		S.Travel = 1.0;
		S.SnagCount = 1;
		S.Snags[0] = 1.0;
		Haul H;
		H.Begin(S);
		for (int K = 0; K < 3000 && H.GetMoved() < 1.0; ++K) { H.Tick(Step, Pull()); }
		HaulNews Got = HaulNews::Stroke, Last = HaulNews::Stroke;
		while (H.TakeNews(Got)) { Last = Got; }
		Check(H.GetMoved() == 1.0 && Last == HaulNews::AtTheAnchor, "h33 the anchor comes before the snag at the same height");
		HaulSetup One;
		One.Strands = 1;
		One.SlopeDegrees = 0.0;
		One.Friction = 0.2;
		H.Begin(One);
		Run(H, 1.0, Pull());
		Check(Near(H.GetWeight(), 95.0 * 9.81 * 0.2) && Near(H.GetMoved(), 0.58), "h34 one strand moves it three times as far", H.GetMoved());
	}
	{
		Haul H;
		for (int K = 0; K < 60 * 60; ++K) { H.Tick(Step, K % 20 < 15 ? Pull() : HaulInput()); }
		int N = 0;
		HaulNews Got;
		while (H.TakeNews(Got)) { ++N; }
		Check(N == 16, "h35 no more than sixteen news wait", N);
	}
	{
		unsigned R = 7u;
		bool bInside = true;
		double Worst = 0.0;
		for (int N = 0; N < 200; ++N)
		{
			R = R * 1664525u + 1013904223u;
			HaulSetup S;
			S.LoadKg = 20.0 + (R >> 4) % 120u;
			S.SlopeDegrees = (R >> 9) % 91u;
			S.Length = 2.0 + (R >> 13) % 12u;
			S.Travel = 0.5 + (R >> 17) % 4u;
			S.Strands = 1 + 2 * static_cast<int>((R >> 20) % 3u);
			S.SnagCount = static_cast<int>((R >> 22) % 5u);
			for (int I = 0; I < 4; ++I) { S.Snags[I] = 0.4 + I * 1.3; }
			Haul H;
			H.Begin(S);
			double Was = 0.0;
			for (int K = 0; K < 2400; ++K)
			{
				if (K % 37 == 0) { R = R * 1664525u + 1013904223u; }
				HaulInput I;
				const unsigned What = (R >> 11) % 8u;
				I.bPull = What < 5u;
				I.bLower = What == 5u;
				I.bSetBack = What >= 6u || H.GetState() == HaulState::AtTheAnchor;
				I.Strength = ((R >> 6) % 11u) / 10.0;
				I.Helpers = static_cast<int>((R >> 25) % 5u) - 1;
				H.Tick(Step, I);
				const double D = H.GetMoved() - Was;
				Worst = D > Worst ? D : Worst;
				bInside = bInside && std::isfinite(H.GetMoved()) && H.GetMoved() >= 0.0 && H.GetMoved() <= S.Length && H.GetUsed() >= 0.0 && H.GetUsed() <= S.Travel && H.GetStroke() >= 0.0
					&& H.GetStroke() <= 1.0 && H.GetHandForce() >= 0.0 && D <= 0.6 / S.Strands * 1.5 / 0.7 / 60.0 + 1e-6 && D >= -0.55;
				Was = H.GetMoved();
			}
		}
		Check(bInside, "h36 always inside the limits, whatever he does", Worst);
	}
	std::printf("haul: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
