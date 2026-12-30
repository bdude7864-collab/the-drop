// THE DROP - see TDWinding.h.
#include "Mission/TDWinding.h"

#include <algorithm>
#include <cmath>
#include <cstddef>

namespace TD { namespace Winding {

namespace
{
	constexpr double GWinding = 9.81;
	constexpr double SecondRing = 0.30;             // s between two rings of one signal
	// -1 to 1, slow and quick at once, never the same again within a mission
	double GustWinding(double T) { return 0.45 * std::sin(0.36 * T + 0.4) + 0.25 * std::sin(0.93 * T + 1.9) + 0.18 * std::sin(1.71 * T + 4.0) + 0.12 * std::sin(3.13 * T); }
}

Shaft Brendan()
{
	Shaft S;
	for (const double Z : {92.0, 98.0, 104.0, 110.0}) { Beam B; B.Z = Z; B.X = S.Axis(Z) - 0.10; S.Beams.push_back(B); }
	return S;
}

Rope::Rope(const Shaft& InShaft, const Load& InLoad, double Depth, double Swing, double Phase, Tuning InTuning) : S(InShaft), L(InLoad), T(InTuning), Z(Depth), Paid(Depth)
{
	const double W = std::sqrt(GWinding / (std::max)(Z - 0.5 * L.High, 1.0));
	X = S.RopeX + Swing * std::sin(Phase);
	Vx = Swing * W * std::cos(Phase);
	Y = 0.45 * Swing * std::sin(1.3 * Phase + 0.7);
	Vy = 0.45 * Swing * W * std::cos(1.3 * Phase + 0.7);
	Clock = 7.0 * Phase;
}

bool Rope::Over(int I, double AtX) const { return std::fabs(AtX - S.Beams[I].X) < S.BeamHalf + L.Half; }

int Rope::Next() const
{
	for (std::size_t I = 0; I < S.Beams.size(); ++I)
	{
		if (S.Beams[I].Z - 0.5 * S.BeamHigh >= Z - 1.0e-6) { return static_cast<int>(I); }
	}
	return static_cast<int>(S.Beams.size());
}

void Rope::Ring()
{
	if (Rings == 0) { bBegunMoving = !IsStill(); }
	++Rings;
	SinceRing = 0.0;
	// the first ring stops whatever moves, without waiting whether there will be another one; the second sends it down
	if (Rings == 1 && bBegunMoving) { Wants = Does::Rests; HearsIn = T.Hears; }
	else if (Rings == 2) { Wants = Does::Lowers; HearsIn = T.Hears; }
	else if (Rings == 3) { Wants = Does::Rests; HearsIn = (std::min)(T.Hears, 0.1); }
}

void Rope::Signal(int Count, std::vector<Event>& Out)
{
	Event E;
	E.Is = What::Rang;
	E.Index = Count;
	Out.push_back(E);
	if (Count == 1 && !bBegunMoving) { Wants = Does::Raises; HearsIn = T.Hears; }
}

void Rope::Swings(double Dt, double Draught)
{
	Spin = 1.9 * std::sin(0.13 * Clock) + 0.8 * std::sin(0.31 * Clock + 1.0);
	if (Sits >= 0 || bDown) { Vx = Vy = 0.0; return; }
	const double Long = (std::max)(Z - 0.5 * L.High, 1.0), W2 = GWinding / Long, C = 2.0 * T.Damps * std::sqrt(W2);
	const double Push = 0.35 * 0.5 * 1.25 * L.Area * Draught * std::fabs(Draught) / L.Kg;
	const double Was = X;
	Vx += (-W2 * (X - S.RopeX) - C * Vx + Push * GustWinding(Clock)) * Dt;
	Vy += (-W2 * Y - C * Vy + 0.6 * Push * GustWinding(Clock + 50.0)) * Dt;
	X += Vx * Dt;
	Y += Vy * Dt;
	const double Mid = S.Axis(Z - 0.5 * L.High), West = Mid - S.Half + L.Half, East = Mid + S.Half - L.Half, Side = S.HalfY - L.Half;
	if (X < West) { X = West; Vx = 0.3 * std::fabs(Vx); }
	if (X > East) { X = East; Vx = -0.3 * std::fabs(Vx); }
	if (std::fabs(Y) > Side) { Y = Y > 0.0 ? Side : -Side; Vy = -0.3 * Vy; }
	for (std::size_t I = 0; I < S.Beams.size(); ++I)
	{
		const Beam& B = S.Beams[I];
		if (Z <= B.Z - 0.5 * S.BeamHigh + 1.0e-6 || Z - L.High >= B.Z + 0.5 * S.BeamHigh || !Over(static_cast<int>(I), X)) { continue; }
		const double Way = Was < B.X ? -1.0 : 1.0;
		X = B.X + Way * (S.BeamHalf + L.Half);
		Vx = Way * 0.25 * std::fabs(Vx);
	}
}

void Rope::Goes(double Dt, std::vector<Event>& Out)
{
	const auto Say = [&Out](What Is, int Index, double Hard) { Event E; E.Is = Is; E.Index = Index; E.Hard = Hard; Out.push_back(E); };
	if (Taped > 0.0 && Order == Does::Lowers && Paid + 0.5 * Speed * Speed / T.Stop >= Taped) { Order = Wants = Does::Rests; Taped = 0.0; Hurry = 1.0; }
	const double Wanted = Order == Does::Lowers ? T.LowerMs * Hurry : Order == Does::Raises ? -T.RaiseMs : 0.0;
	const double Rate = (std::fabs(Wanted) < std::fabs(Speed) || Wanted * Speed < 0.0 ? T.Stop : T.Start) * Dt;
	Speed = Speed < Wanted ? (std::min)(Speed + Rate, Wanted) : (std::max)(Speed - Rate, Wanted);
	Paid += Speed * Dt;
	if (bFalls)
	{
		// first it slides off, always to the side from which the rope comes, then it drops as far as there was rope
		const Beam& B = S.Beams[Sits < 0 ? 0 : Sits];
		if (Sits >= 0)
		{
			X -= 0.9 * Dt;
			if (Over(Sits, X)) { return; }
			X = B.X - S.BeamHalf - L.Half;
			Sits = -1;
		}
		Falls += GWinding * Dt;
		Z += Falls * Dt;
		if (Z >= Paid)
		{
			Z = Paid;
			bFalls = false;
			Vx = -0.12;
			Say(What::Tipped, Next() - 1, Z - FellFrom);
		}
		return;
	}
	if (Sits >= 0 || bDown)
	{
		if (Paid < Z)
		{
			Say(What::Lifted, Sits, 0.0);
			Sits = -1;
			bDown = false;
			Z = Paid;
		}
		else if (Sits >= 0 && Paid - Z > T.TipAt)
		{
			bFalls = true;
			Falls = 0.0;
			FellFrom = Z;
		}
		else if (bDown && Paid - Z > 0.6 && Order == Does::Lowers) { Order = Wants = Does::Rests; }       // even without eyes one feels that
		return;
	}
	const double Was = Z;
	double Now = Paid;
	if (Now > Was)
	{
		for (std::size_t I = 0; I < S.Beams.size(); ++I)
		{
			const double Up = S.Beams[I].Z - 0.5 * S.BeamHigh;
			if (Was <= Up + 1.0e-9 && Now > Up && Over(static_cast<int>(I), X))
			{
				Z = Up;
				Sits = static_cast<int>(I);
				Say(What::Struck, Sits, Speed);
				return;
			}
		}
		if (Now >= S.Foot)
		{
			Z = S.Foot;
			bDown = true;
			Say(What::Landed, -1, Speed);
			return;
		}
	}
	else if (Now < Was)
	{
		for (std::size_t I = 0; I < S.Beams.size(); ++I)
		{
			const double Under = S.Beams[I].Z + 0.5 * S.BeamHigh;
			if (Was - L.High >= Under - 1.0e-9 && Now - L.High < Under && Over(static_cast<int>(I), X))
			{
				Z = Paid = Under + L.High;
				Speed = 0.0;
				Order = Wants = Does::Rests;
				Say(What::FromBelow, static_cast<int>(I), 0.0);
				return;
			}
		}
	}
	Z = Now;
	for (std::size_t I = 0; I < S.Beams.size(); ++I)
	{
		const double Under = S.Beams[I].Z + 0.5 * S.BeamHigh;
		if (Was - L.High < Under && Now - L.High >= Under) { Say(What::Passed, static_cast<int>(I), std::fabs(X - S.Beams[I].X) - S.BeamHalf - L.Half); }
	}
}

std::vector<Event> Rope::Tick(double Dt, double Draught)
{
	std::vector<Event> Out;
	const double Vw = Vx;
	for (double Left = (std::min)(Dt, 0.25); Left > 1.0e-9; Left -= 0.01)
	{
		const double H = (std::min)(Left, 0.01);
		Clock += H;
		SinceRing += H;
		if (Rings > 0 && SinceRing >= T.Group) { Signal(Rings, Out); Rings = 0; }
		if (HearsIn >= 0.0)
		{
			HearsIn -= H;
			if (HearsIn < 0.0 && Order != Wants)
			{
				Order = Wants;
				Event E;
				E.Is = Order == Does::Rests ? What::Stops : What::Moves;
				Out.push_back(E);
			}
		}
		Swings(H, Draught);
		Goes(H, Out);
	}
	// it has touched something at its side
	if (Sits < 0 && !bDown && !bFalls && Vw * Vx < 0.0 && std::fabs(Vw) > 0.04 && std::fabs(Vx) < 0.5 * std::fabs(Vw)) { Event E; E.Is = What::Scraped; E.Hard = std::fabs(Vw); Out.push_back(E); }
	return Out;
}

bool Rope::WouldPass() const
{
	if (!IsStill() || Sits >= 0 || bDown || bFalls) { return false; }
	Rope C = *this;
	C.Rings = 0;
	C.Wants = Does::Lowers;
	C.HearsIn = T.Hears + SecondRing;
	const int To = Next();
	for (int I = 0; I < 600; ++I)
	{
		for (const Event& E : C.Tick(0.05))
		{
			if (E.Is == What::Struck) { return false; }
			if (E.Is == What::Landed || (E.Is == What::Passed && E.Index >= To)) { return true; }
		}
	}
	return false;
}

bool Rope::WouldStrike(double Within) const
{
	if (Sits >= 0) { return true; }
	Rope C = *this;
	for (double A = 0.0; A < Within; A += 0.05)
	{
		for (const Event& E : C.Tick(0.05)) { if (E.Is == What::Struck) { return true; } }
	}
	return false;
}

Rope Sent(const Shaft& S, const Load& L, double From, double To, double Swing, int Seed)
{
	constexpr int Ways = 48;
	const auto Comes = [&](int I) { Rope R(S, L, From, Swing, 6.283185307 * I / Ways); R.Mark(To, 1.7); R.Let(Does::Lowers); return R; };
	std::vector<int> Good;
	for (int I = 0; I < Ways; ++I)
	{
		Rope R = Comes(I);
		bool bClear = true;
		for (int N = 0; N < 1200 && bClear && R.Foot() < 87.2; ++N)
		{
			R.Tick(0.05);
			for (const double Z : {80.0, 86.0}) { bClear = bClear && !(R.Foot() > Z - 0.1 && R.Top() < Z + 0.1 && R.GetX() > S.Axis(Z) - 0.10 - S.BeamHalf - L.Half - 0.01); }
		}
		if (bClear) { Good.push_back(I); }
	}
	return Comes(Good.empty() ? 0 : Good[static_cast<std::size_t>(Seed < 0 ? -Seed : Seed) % Good.size()]);
}

bool Onsetter::Tick(double Dt, Rope& On)
{
	Quiet += Dt;
	if (More > 0)
	{
		MoreIn -= Dt;
		if (MoreIn > 0.0) { return false; }
		--More;
		MoreIn = SecondRing;
		Quiet = 0.0;
		On.Ring();
		return true;
	}
	if (On.IsDown() || Quiet < 1.3) { return false; }
	bool bRing = false;
	if (On.IsStill())
	{
		if (On.SitsOn() >= 0) { bRing = true; }                                            // up, off it
		else if (On.WouldPass()) { bRing = true; More = 1; MoreIn = SecondRing; }          // down
	}
	else if (On.GetDoes() == Does::Raises)
	{
		const int I = On.Next();
		const Shaft& S = On.GetShaft();
		bRing = On.SitsOn() < 0 && (I >= static_cast<int>(S.Beams.size()) || On.Foot() < S.Beams[I].Z - 0.7);
	}
	else if (On.SitsOn() >= 0 || On.WouldStrike(1.7)) { bRing = true; }
	if (bRing) { Quiet = 0.0; On.Ring(); }
	return bRing;
}

} }
