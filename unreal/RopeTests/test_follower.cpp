// THE DROP - tests for somebody who walks behind the player on his trail (Mission/TDFollower).
#include "../Source/TheDrop/Mission/TDFollower.h"

#include <cmath>
#include <cstdio>
#include <limits>
#include <vector>

using namespace TD::Mission;

namespace
{
int Passed = 0, Failed = 0;
constexpr double Dt = 1.0 / 50.0;
void Check(bool bOk, const char* What, double Got = 0.0) { bOk ? ++Passed : ++Failed; std::printf("[%s] %s  %.5f\n", bOk ? "PASS" : "FAIL", What, Got); }
bool Near(double A, double B, double By = 1e-3) { return std::fabs(A - B) <= By; }
double Far(const FollowSpot& A, const FollowSpot& B) { return std::hypot(A.X - B.X, A.Y - B.Y); }
const std::function<double(const FollowSpot&)> Dry;
std::function<double(const FollowSpot&)> Deep(double Cm) { return [Cm](const FollowSpot&) { return Cm; }; }
// how far P lies from the row of points
double Off(const FollowSpot& P, const std::vector<FollowSpot>& Row)
{
	double Best = 1e18;
	for (std::size_t I = 1; I < Row.size(); ++I)
	{
		const double X = Row[I].X - Row[I - 1].X, Y = Row[I].Y - Row[I - 1].Y, L = X * X + Y * Y;
		double T = L > 0 ? ((P.X - Row[I - 1].X) * X + (P.Y - Row[I - 1].Y) * Y) / L : 0;
		T = T < 0 ? 0 : T > 1 ? 1 : T;
		const double D = Far(P, {Row[I - 1].X + X * T, Row[I - 1].Y + Y * T});
		if (D < Best) { Best = D; }
	}
	return Best;
}
}

int main()
{
	{	// the beginning
		Follower F; F.Begin({0, 0}, {30, 40});
		Check(F.GetState() == FollowState::Standing, "he stands at first");
		Check(Near(F.GetBehind(), 50.0), "behind is the straight distance at first", F.GetBehind());
		Check(F.GetMarks() == 0 && F.GetSpeed() == 0.0, "no marks, no speed");
		Check(!F.TakeCall() && !F.TakeRefusal(), "nothing to tell");
	}
	{	// marks
		Follower F; F.Begin({0, 0}, {0, 0});
		F.Tick(Dt, {19.99, 0}, Dry); Check(F.GetMarks() == 0, "19.99 cm is no mark yet");
		F.Tick(Dt, {20, 0}, Dry); Check(F.GetMarks() == 1, "20 cm is one");
		F.Tick(Dt, {39.9, 0}, Dry); Check(F.GetMarks() == 1, "the next one is counted from the last mark");
		F.Tick(Dt, {110, 0}, Dry); Check(F.GetMarks() == 2, "never more than one in a tick", static_cast<double>(F.GetMarks()));
		Check(Near(F.GetBehind(), 110.0), "behind goes over the marks", F.GetBehind());
		Check(F.GetState() == FollowState::Standing, "110 behind: he still stands");
	}
	{	// when he starts, how fast, where he stops
		Follower F; F.Begin({0, 0}, {130, 0});
		F.Tick(Dt, {130, 0}, Dry); Check(F.GetState() == FollowState::Standing && F.GetPlace().X == 0.0, "130 is not more than 130");
		F.Tick(Dt, {131, 0}, Dry); Check(F.GetState() == FollowState::Walking, "at 131 he goes");
		Check(Near(F.GetSpeed(), 95.0) && Near(F.GetPlace().X, 1.9), "95 cm/s", F.GetPlace().X);
		Check(Near(F.GetBehind(), 129.1), "and behind is what is left", F.GetBehind());
		int N = 0; while (F.GetState() == FollowState::Walking && N < 1000) { F.Tick(Dt, {131, 0}, Dry); ++N; }
		Check(Near(F.GetPlace().X, 41.0) && Near(F.GetBehind(), 90.0), "he stops with exactly 90 between them", F.GetBehind());
		Check(N == 21, "after 41 cm at 95 cm/s", N);
		Check(F.GetSpeed() < 95.0 && F.GetSpeed() > 0.0, "the last step was a short one", F.GetSpeed());
		F.Tick(Dt, {131, 0}, Dry); Check(F.GetSpeed() == 0.0 && F.GetState() == FollowState::Standing, "then he stands and has no speed");
	}
	{	// hurry
		Follower F; F.Begin({0, 0}, {250, 0}); F.Tick(Dt, {250, 0}, Dry); Check(Near(F.GetSpeed(), 95.0), "at 250 no hurry yet", F.GetSpeed());
		Follower G; G.Begin({0, 0}, {251, 0}); G.Tick(Dt, {251, 0}, Dry); Check(Near(G.GetSpeed(), 118.75), "at 251 he hurries", G.GetSpeed());
	}
	{	// water
		const double At[] = {-5, 0, 20, 35, 50, 75, 100, 115, 124.9}, By[] = {1, 1, 1, 0.86, 0.72, 0.57, 0.42, 0.37, 0.337};
		for (int I = 0; I < 9; ++I) { Follower F; F.Begin({0, 0}, {200, 0}); F.Tick(Dt, {200, 0}, Deep(At[I])); Check(Near(F.GetSpeed(), 95.0 * By[I]), "slower in the water", F.GetSpeed()); }
		// deeper where he stands than where he goes: the last part of the curve
		const auto Pool = [](const FollowSpot& S) { return S.X < 10.0 ? 150.0 : 60.0; };
		Follower F; F.Begin({0, 0}, {200, 0}); F.Tick(Dt, {200, 0}, Pool); Check(Near(F.GetSpeed(), 95.0 * 0.32), "130 and deeper", F.GetSpeed());
		const auto Pool2 = [](const FollowSpot& S) { return S.X < 10.0 ? 115.0 : 0.0; };
		Follower G; G.Begin({0, 0}, {200, 0}); G.Tick(Dt, {200, 0}, Pool2); Check(Near(G.GetSpeed(), 95.0 * 0.37), "his own place counts, not the next", G.GetSpeed());
	}
	{	// round corners, never beside the way
		Follower F; FollowSpot P{0, 0}; F.Begin({0, 0}, P); std::vector<FollowSpot> Way{P}; double Most = 0, Least = 1e9; bool bOver = false;
		for (int I = 0; I < 3000; ++I)
		{
			const double T = I * Dt; const int Leg = static_cast<int>(T / 6.0) % 4; const double V = 90.0 * Dt;
			if (Leg == 0) { P.X += V; } else if (Leg == 1) { P.Y += V; } else if (Leg == 2) { P.X += V * 0.6; P.Y -= V * 0.8; } else { P.Y += V; P.X -= V * 0.3; }
			F.Tick(Dt, P, Dry); if (Far(Way.back(), P) >= 20.0) { Way.push_back(P); }
			std::vector<FollowSpot> Row = Way; Row.push_back(P); Most = std::fmax(Most, Off(F.GetPlace(), Row));
			if (I > 200) { Least = std::fmin(Least, F.GetBehind()); } bOver = bOver || F.GetSpeed() > 118.76;
		}
		Check(Most < 1e-6, "he never leaves the player's way", Most);
		Check(Least >= 90.0 - 1e-6, "he never comes nearer than 90 on it", Least);
		Check(!bOver, "never faster than his hurry");
		Check(F.GetBehind() < 135.0, "and he keeps up", F.GetBehind());
	}
	{	// one big step over several marks
		Follower F; F.Begin({0, 0}, {0, 0}); FollowSpot P{0, 0};
		for (int I = 1; I <= 6; ++I) { P.X = 20.0 * I; F.Tick(1e-6, P, Dry); }
		for (int I = 1; I <= 6; ++I) { P.Y = 20.0 * I; F.Tick(1e-6, P, Dry); }
		const double B = F.GetBehind(); const std::size_t M = F.GetMarks(); F.Tick(0.25, P, Dry);
		Check(M == 12 && Near(B, 240.0, 0.01), "twelve marks round a corner", B);
		Check(Near(F.GetPlace().X, 23.75, 0.01) && F.GetPlace().Y == 0.0 && F.GetMarks() == 11, "a step of 23.75 passes one of them", static_cast<double>(F.GetMarks()));
		for (int I = 0; I < 3; ++I) { F.Tick(0.25, P, Dry); }
		Check(Near(F.GetPlace().X, 95.0, 0.01) && F.GetMarks() == 8, "95 cm in a second", F.GetPlace().X);
		for (int I = 0; I < 3; ++I) { F.Tick(0.25, P, Dry); }
		Check(Near(F.GetPlace().X, 120.0) && Near(F.GetPlace().Y, 30.0) && F.GetState() == FollowState::Standing, "round the corner, and 90 before him", F.GetPlace().Y);
	}
	{	// a big step does not go over the 90
		Follower F; F.Begin({0, 0}, {140, 0}); F.Tick(5.0, {140, 0}, Dry); Check(Near(F.GetPlace().X, 23.75), "a long tick counts as a quarter of a second", F.GetPlace().X);
		F.Tick(0.25, {140, 0}, Dry); F.Tick(0.25, {140, 0}, Dry); Check(Near(F.GetPlace().X, 50.0), "and he does not overshoot", F.GetPlace().X);
		Check(Near(F.GetSpeed(), 2.5 / 0.25), "speed is what he really made", F.GetSpeed());
	}
	{	// strange times
		Follower F; F.Begin({0, 0}, {300, 0});
		for (double T : {0.0, -1.0, std::numeric_limits<double>::quiet_NaN(), std::numeric_limits<double>::infinity()}) { F.Tick(T, {350, 70}, Deep(200)); }
		Check(F.GetMarks() == 0 && F.GetPlace().X == 0.0 && Near(F.GetBehind(), 300.0) && F.GetState() == FollowState::Standing && !F.TakeRefusal(), "a tick without a time changes nothing", F.GetBehind());
		F.Tick(Dt, {300, 0}, Dry); Check(F.GetSpeed() > 0, "then he goes"); F.Tick(0.0, {300, 0}, Dry); Check(F.GetSpeed() == 0.0, "no time, no speed");
	}
	{	// too deep
		const auto Hole = [](const FollowSpot& S) { return S.X > 100.0 ? 126.0 : 30.0; };
		Follower F; F.Begin({0, 0}, {240, 0}); int N = 0; while (F.GetState() != FollowState::Refusing && N < 2000) { F.Tick(Dt, {240, 0}, Hole); ++N; }
		Check(F.GetState() == FollowState::Refusing, "he refuses");
		const double X = F.GetPlace().X; Check(X > 58.0 && X <= 62.0, "forty before it gets too deep", X);
		Check(F.GetSpeed() == 0.0, "he does not move in that tick", F.GetSpeed());
		Check(F.TakeRefusal() && !F.TakeRefusal(), "he says so once");
		for (int I = 0; I < 100; ++I) { F.Tick(Dt, {240, 0}, Hole); } Check(F.GetPlace().X == X && !F.TakeRefusal(), "and stays, without saying it again");
		F.Tick(Dt, {240, 0}, Deep(125)); Check(F.GetState() == FollowState::Walking && F.GetPlace().X > X, "the water has fallen to 125: he goes on at once", F.GetPlace().X);
		F.Tick(Dt, {240, 0}, Hole); Check(F.GetState() == FollowState::Refusing && F.TakeRefusal(), "it has risen again: he refuses again");
		F.Tick(Dt, {X + 60, 100}, Hole); Check(F.GetMarks() == 0 && F.GetState() == FollowState::Standing, "the player has come back to 117 cm: a new trail", static_cast<double>(F.GetMarks()));
	}
	{	// somebody comes back for him: the trail begins anew
		const auto Hole = [](const FollowSpot& S) { return S.Y > 60.0 ? 200.0 : 0.0; };
		Follower F; FollowSpot P{0, 0}; F.Begin({0, 0}, P); for (int I = 1; I <= 20; ++I) { P.Y = 20.0 * I; F.Tick(Dt, P, Hole); } int N = 0;
		while (F.GetState() != FollowState::Refusing && ++N < 1000) { F.Tick(Dt, P, Hole); }
		const FollowSpot At = F.GetPlace(); Check(F.GetState() == FollowState::Refusing && F.GetMarks() > 10, "he refuses with a long trail before him", static_cast<double>(F.GetMarks()));
		P = {At.X + 121, At.Y}; F.Tick(Dt, P, Hole); Check(F.GetState() == FollowState::Refusing, "121 away: not yet");
		P = {At.X + 120, At.Y}; F.Tick(Dt, P, Hole); Check(F.GetState() == FollowState::Standing && F.GetMarks() == 0 && Near(F.GetBehind(), 120.0), "at 120 the trail is thrown away", F.GetBehind());
		for (int I = 1; I <= 20; ++I) { P.X += 10; F.Tick(Dt, P, Hole); } Check(F.GetState() == FollowState::Walking && Near(F.GetPlace().Y, At.Y, 1e-6), "and he follows the new way", F.GetPlace().Y);
	}
	{	// a mark right after the trail was thrown away is counted from his own place
		const auto Hole = [](const FollowSpot& S) { return S.X > 60.0 ? 200.0 : 0.0; };
		Follower F; F.Begin({0, 0}, {300, 0}); int N = 0; while (F.GetState() != FollowState::Refusing && ++N < 1000) { F.Tick(Dt, {300, 0}, Hole); }
		const FollowSpot At = F.GetPlace(); F.Tick(Dt, {At.X + 10, At.Y}, Hole); Check(F.GetMarks() == 0 && F.GetState() == FollowState::Standing, "close to him");
		F.Tick(Dt, {At.X + 19, At.Y}, Hole); Check(F.GetMarks() == 0, "19 from him: no mark"); F.Tick(Dt, {At.X + 21, At.Y}, Hole); Check(F.GetMarks() == 1, "21 from him: one");
	}
	{	// calling
		Follower F; F.Begin({0, 0}, {900, 0}); int Calls = 0; double First = -1, Second = -1;
		for (int I = 1; I <= 900; ++I) { F.Tick(Dt, {900, 0}, Deep(300)); if (F.TakeCall()) { ++Calls; (First < 0 ? First : Second) = I * Dt; if (Calls == 2) { break; } } }
		Check(Near(First, 4.0, 0.021), "he calls after four seconds", First); Check(Near(Second, 16.0, 0.021), "and again twelve later", Second);
		Follower G; G.Begin({0, 0}, {600, 0}); int N = 0; for (int I = 0; I < 600; ++I) { G.Tick(Dt, {600, 0}, Deep(300)); N += G.TakeCall(); } Check(N == 0, "600 is not more than 600", N);
		Follower H; H.Begin({0, 0}, {900, 0}); for (int I = 0; I < 190; ++I) { H.Tick(Dt, {900, 0}, Deep(300)); } H.Tick(Dt, {500, 0}, Deep(300)); for (int I = 0; I < 190; ++I) { H.Tick(Dt, {900, 0}, Deep(300)); } Check(!H.TakeCall(), "near once: the clock begins again");
		for (int I = 0; I < 12; ++I) { H.Tick(Dt, {900, 0}, Deep(300)); } Check(H.TakeCall() && !H.TakeCall(), "and runs out later");
		Follower K; K.Begin({0, 0}, {900, 0}); for (int I = 0; I < 70; ++I) { K.Tick(0.25, {900, 0}, Deep(300)); } Check(K.TakeCall() && K.TakeCall() && !K.TakeCall(), "two calls nobody took are told as two");
		K.Begin({0, 0}, {10, 0}); Check(!K.TakeCall() && K.GetMarks() == 0 && K.GetState() == FollowState::Standing, "a new beginning forgets all of it");
	}
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed ? 1 : 0;
}
