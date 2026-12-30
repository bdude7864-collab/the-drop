// THE DROP - tests for how tired, hungry and thirsty Eli gets (Body/TDTired): work takes his breath and rest gives it back, the hours make him
// thirsty, hungry and sleepy, and what he would say about it comes once and in the right order.
#include "../Source/TheDrop/Body/TDTired.h"

#include <cmath>
#include <cstdio>
#include <limits>

using namespace TD::Body;

namespace
{
int Passed = 0;
int Failed = 0;

void Check(bool bOk, const char* What, double Got = 0.0)
{
	bOk ? ++Passed : ++Failed;
	std::printf("[%s] %s  %.5f\n", bOk ? "PASS" : "FAIL", What, Got);
}

bool Near(double A, double B, double Eps = 1e-6)
{
	return std::fabs(A - B) <= Eps;
}

TiredWork Work(double Effort, double Load = 0.0, bool bSit = false)
{
	TiredWork W;
	W.Effort = Effort;
	W.LoadKg = Load;
	W.bSitting = bSit;
	return W;
}

TiredSave Put(double Breath, double Awake, double Hunger, double Thirst)
{
	TiredSave S;
	S.Breath = Breath;
	S.AwakeHours = Awake;
	S.Hunger = Hunger;
	S.Thirst = Thirst;
	return S;
}
} // namespace

int main()
{
	const double Nan = std::numeric_limits<double>::quiet_NaN();
	const double Inf = std::numeric_limits<double>::infinity();
	{
		Tired T;
		TiredNews N = TiredNews::Hungry;
		Check(T.GetBreath() == 1.0 && T.GetMost() == 1.0 && !T.IsSpent() && T.GetBreathing() == 0.0 && T.GetClimbSpeed() == 1.0 && T.GetHandTime() == 1.0
			&& T.GetBlur() == 0.0 && !T.TakeNews(N), "t1 fresh at the beginning");
	}
	{
		Tired A, B;
		for (int I = 0; I < 600; ++I) { A.Tick(0.1, Work(0.7, 12.0)); }
		for (int I = 0; I < 3600; ++I) { B.Tick(1.0 / 60.0, Work(0.7, 12.0)); }
		Check(Near(A.GetBreath(), B.GetBreath(), 1e-9) && Near(A.GetThirst(), B.GetThirst(), 1e-12), "t2 the frame rate makes no difference", A.GetBreath() - B.GetBreath());
	}
	{
		Tired T;
		T.Tick(30.0, Work(1.0));                             // (1 - 0.3) / 90 a second
		Check(Near(T.GetBreath(), 1.0 - 30.0 * 0.7 / 90.0, 1e-6), "t3 work takes his breath", T.GetBreath());
		Tired L;
		L.Tick(30.0, Work(1.0, 20.0));                       // P = 1.5
		Check(Near(L.GetBreath(), 1.0 - 30.0 * 1.2 / 90.0, 1e-6), "t4 a load makes it harder", L.GetBreath());
	}
	{
		Tired T, S;
		T.Load(Put(0.2, 0, 0, 0));
		S.Load(Put(0.2, 0, 0, 0));
		T.Tick(9.0, Work(0.0));
		S.Tick(9.0, Work(0.0, 0.0, true));
		Check(Near(T.GetBreath(), 0.4, 1e-4) && Near(S.GetBreath(), 0.6, 1e-4), "t5 rest gives it back, sitting twice as fast", S.GetBreath());
		Tired H;
		H.Load(Put(0.2, 0, 0, 0));
		H.Tick(9.0, Work(0.15));
		Check(Near(H.GetBreath(), 0.3, 1e-4), "t6 slowly while he walks", H.GetBreath());
		Tired E;
		E.Load(Put(0.5, 0, 0, 0));
		E.Tick(60.0, Work(0.3));
		Check(Near(E.GetBreath(), 0.5, 1e-9), "t7 at 0.3 it stays as it is", E.GetBreath());
	}
	{
		Tired T;
		T.Tick(200.0, Work(1.0));
		TiredNews N = TiredNews::Hungry;
		const bool bNews = T.TakeNews(N);
		Check(T.GetBreath() == 0.0 && T.IsSpent() && bNews && N == TiredNews::Spent && !T.TakeNews(N), "t8 spent, and he says so once");
		T.Tick(13.25, Work(0.0));
		const bool bStill = T.IsSpent();
		T.Tick(0.75, Work(0.0));
		Check(bStill && !T.IsSpent() && T.GetBreath() > 0.3, "t9 he has to rest until 0.3", T.GetBreath());
		T.Tick(60.0, Work(1.0));                             // spent again after 40 s: 60 s have gone by since he said it
		const bool bAgain = T.TakeNews(N);
		Check(T.IsSpent() && bAgain && N == TiredNews::Spent, "t10 and says it again a minute later");
		Tired Q;
		Q.Tick(200.0, Work(1.0));
		Q.Tick(30.0, Work(0.0));
		Check(!Q.TakeNews(N), "t11 not when he has his breath back by then");
	}
	{
		Tired T;
		T.Tick(3600.0, Work(0.0));
		Check(Near(T.GetHunger(), 0.1, 1e-9) && Near(T.GetThirst(), 1.0 / 6.0, 1e-9) && Near(T.GetAwakeHours(), 1.0, 1e-9), "t12 an hour of standing still", T.GetThirst());
		Tired W;
		W.Tick(3600.0, Work(0.5));
		Check(Near(W.GetHunger(), 0.2, 1e-9) && Near(W.GetThirst(), 1.0 / 3.0, 1e-9), "t13 an hour of work", W.GetThirst());
		W.Tick(1e9, Work(0.0));
		Check(Near(W.GetAwakeHours(), 2.0, 1e-9), "t14 never more than an hour in one go", W.GetAwakeHours());
	}
	{
		Tired T;
		T.Load(Put(1.0, 24.0, 1.0, 1.0));
		Check(Near(T.GetMost(), 0.25) && Near(T.GetSleepiness(), 1.0) && Near(T.GetHandTime(), 1.6) && T.GetBlur() == 1.0 && Near(T.GetClimbSpeed(), 0.85), "t15 worn out", T.GetClimbSpeed());
		T.Tick(30.0, Work(0.0));
		Check(Near(T.GetBreath(), 0.5, 1e-6), "t16 breath above the most drains away by itself", T.GetBreath());
		T.Tick(30.0, Work(0.0));
		Check(Near(T.GetBreath(), 0.25, 1e-6), "t17 down to the most and no further", T.GetBreath());
		T.Tick(60.0, Work(1.0));
		T.Tick(60.0, Work(0.0));
		Check(!T.IsSpent() && Near(T.GetBreath(), 0.25, 1e-6), "t18 with a most below 0.3 that is enough to go on", T.GetBreath());
	}
	{
		Tired T;
		T.Pass(20.0, false);
		TiredNews N = TiredNews::Spent;
		bool bOk = Near(T.GetAwakeHours(), 20.0) && Near(T.GetHunger(), 1.0) && Near(T.GetThirst(), 1.0) && Near(T.GetBreath(), T.GetMost()) && Near(T.GetSleepiness(), 0.6);
		Check(bOk, "t19 twenty hours of waiting", T.GetBreath());
		const bool b1 = T.TakeNews(N) && N == TiredNews::Thirsty;
		const bool b2 = T.TakeNews(N) && N == TiredNews::Hungry;
		const bool b3 = T.TakeNews(N) && N == TiredNews::Sleepy;
		Check(b1 && b2 && b3 && !T.TakeNews(N), "t20 the most important thing first");
		T.Pass(8.0, true);
		Check(Near(T.GetAwakeHours(), 4.0) && Near(T.GetSleepiness(), 0.0), "t21 eight hours of sleep", T.GetAwakeHours());
		T.Eat(1.0);
		T.Drink(0.5);
		Check(Near(T.GetHunger(), 0.3) && Near(T.GetThirst(), 0.6), "t22 a meal and half a bottle", T.GetThirst());
		T.Eat(Nan);
		T.Drink(-3.0);
		T.Eat(50.0);
		Check(Near(T.GetHunger(), 0.0) && Near(T.GetThirst(), 0.6), "t23 more than one share counts as one", T.GetHunger());
	}
	{
		Tired T;
		T.Load(Put(1.0, 0, 0, 0.4999));
		TiredNews N = TiredNews::Spent;
		const bool bBefore = T.TakeNews(N);
		T.Tick(10.0, Work(0.0));
		const bool bCrossed = T.TakeNews(N) && N == TiredNews::Thirsty;
		T.Drink(0.1);
		T.Load(T.Save());
		T.Drink(0.0);
		Check(!bBefore && bCrossed && !T.TakeNews(N), "t24 thirst is told when the border is crossed");
		Tired Q;
		Q.Load(Put(1.0, 0, 0, 0.4999));
		Q.Tick(10.0, Work(0.0));
		(void)Q.TakeNews(N);
		Q.Drink(0.01);                                       // below the border again
		Q.Tick(200.0, Work(0.0));                            // and over it 172 s later
		Check(Q.GetThirst() > 0.5 && !Q.TakeNews(N), "t25 but not twice within five minutes", Q.GetThirst());
	}
	{
		Tired T;
		T.Load(Put(0.0, 0, 0, 0));
		Check(T.IsSpent() && T.GetBreathing() == 1.0 && Near(T.GetClimbSpeed(), 0.45), "t26 out of breath from a save", T.GetClimbSpeed());
		T.Tick(4.0, Work(0.0, 0.0, true));
		Check(T.GetBreathing() < 1.0 && T.GetBreathing() > 0.7, "t27 the breathing calms with it", T.GetBreathing());
		Tired J;
		J.Load(Put(0.15, 0, 0, 0));
		J.Pass(1.0, false);
		Check(Near(J.GetBreath(), J.GetMost()) && J.GetBreathing() < 0.01, "t28 after an hour he breathes quietly", J.GetBreathing());
	}
	{
		Tired T;
		T.Tick(Nan, Work(1.0));
		T.Tick(-5.0, Work(1.0));
		T.Tick(Inf, Work(1.0));
		TiredWork Odd;
		Odd.Effort = Nan;
		Odd.LoadKg = Inf;
		T.Tick(1.0, Odd);
		T.Pass(Inf, false);
		T.Pass(-2.0, true);
		Check(Near(T.GetBreath(), 1.0, 1e-3) && T.GetAwakeHours() < 0.001, "t29 nonsense does nothing", T.GetAwakeHours());
		TiredSave S = Put(Nan, -4.0, 7.0, Inf);
		T.Load(S);
		Check(T.GetBreath() == 1.0 && T.GetAwakeHours() == 0.0 && T.GetHunger() == 1.0 && T.GetThirst() == 0.0, "t30 a broken save is mended", T.GetHunger());
		T.Reset();
		Check(T.GetHunger() == 0.0 && T.GetBreath() == 1.0, "t31 reset");
	}
	{
		Tired T;
		bool bInside = true;
		unsigned R = 7u;
		for (int I = 0; I < 200000; ++I)
		{
			R = R * 1664525u + 1013904223u;
			const double U = (R >> 8) / 16777216.0;
			if (I % 97 == 0) { T.Pass(12.0 * U, U > 0.5); }
			if (I % 61 == 0) { T.Eat(U); T.Drink(1.0 - U); }
			T.Tick(3.0 * U, Work(U, 60.0 * U, U > 0.8));
			TiredNews N;
			(void)T.TakeNews(N);
			bInside = bInside && T.GetBreath() >= 0.0 && T.GetBreath() <= 1.0 && T.GetMost() >= 0.25 && T.GetMost() <= 1.0 && T.GetBreathing() >= 0.0 && T.GetBreathing() <= 1.0
				&& T.GetClimbSpeed() >= 0.3824 && T.GetClimbSpeed() <= 1.0 && T.GetHandTime() >= 1.0 && T.GetHandTime() <= 1.6 + 1e-12 && T.GetBlur() >= 0.0 && T.GetBlur() <= 1.0
				&& T.GetHunger() <= 1.0 && T.GetThirst() <= 1.0 && T.GetAwakeHours() <= 72.0;
		}
		Check(bInside, "t32 always inside the limits");
	}
	{
		Tired T;
		T.Tick(110.0, Work(1.0));                            // down to 0.14, and he still goes on
		const bool bGoesOn = !T.IsSpent() && T.GetBreath() < 0.2;
		Tired L;
		L.Load(Put(0.2, 0, 0, 0));
		Check(bGoesOn && !L.IsSpent(), "t33 low is not spent: only at 0 he has to stop", T.GetBreath());
		T.Tick(40.0, Work(1.0));
		T.Tick(6.0, Work(0.0));
		Check(T.IsSpent() && T.GetBreath() > 0.1 && T.GetBreath() < 0.2, "t34 and then at the same breath he has to rest", T.GetBreath());
	}
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
