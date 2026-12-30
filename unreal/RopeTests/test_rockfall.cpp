// THE DROP - tests for the stones that come down a wall (Mission/TDRockfall): the pause, the pebbles, the warning, who gets hit by what.
#include "../Source/TheDrop/Mission/TDRockfall.h"

#include <cmath>
#include <cstdio>
#include <limits>
#include <vector>

using namespace TD::Mission;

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

// The random numbers as the rules have them, on their own here, so the tests know what must come.
struct Dice
{
	std::uint32_t X;
	explicit Dice(std::uint32_t Seed) : X(Seed != 0 ? Seed : 1) {}
	double Next()
	{
		X ^= X << 13;
		X ^= X >> 17;
		X ^= X << 5;
		return static_cast<double>(X) / 4294967296.0;
	}
};

struct Seen
{
	double At;
	RockfallDrop What;
};

RockfallInput On(int Lane, double Unrest = 0.35)
{
	RockfallInput I;
	I.Lane = Lane;
	I.Unrest = Unrest;
	return I;
}

// Runs for so many seconds and writes down what fell in which step.
std::vector<Seen> Run(Rockfall& R, const RockfallInput& In, double Seconds, double& Clock)
{
	std::vector<Seen> Out;
	const int N = static_cast<int>(std::lround(Seconds * 60.0));
	for (int i = 0; i < N; ++i)
	{
		R.Tick(Step, In);
		Clock += Step;
		RockfallDrop D;
		while (R.TakeDrop(D))
		{
			Out.push_back({Clock, D});
		}
	}
	return Out;
}

int Beside(int From, bool bLeft, int Lanes)
{
	const int To = bLeft ? From - 1 : From + 1;
	return To >= 0 && To < Lanes ? To : (bLeft ? From + 1 : From - 1);
}

// The first steps are counted: a time that has to be reached is reached in this step.
int StepsFor(double Seconds) { return static_cast<int>(std::ceil((Seconds - 1e-9) * 60.0 - 1e-7)); }

void TestFirstFallExactly()
{
	int Right = 0, Lanes = 0, Sizes = 0, Times = 0, Offs = 0, Counts = 0;
	constexpr int Seeds = 240;
	for (int S = 1; S <= Seeds; ++S)
	{
		RockfallSetup Set;
		Set.Seed = static_cast<std::uint32_t>(S * 7919);
		Set.Lanes = 3 + S % 7;
		Rockfall R;
		R.Begin(Set);
		const double Unrest = (S % 11) / 10.0;
		const int His = S % Set.Lanes;
		Dice Roll(Set.Seed);
		const double Share = Roll.Next();
		const double Pause = (Set.Quiet + (Set.Busy - Set.Quiet) * Unrest) * (1.0 + 0.6 * Share);
		const double A = Roll.Next(), B = Roll.Next(), C = Roll.Next(), D = Roll.Next(), E = Roll.Next(), F = Roll.Next();
		const int Lane = A < 0.45 ? His : A < 0.80 ? Beside(His, B < 0.5, Set.Lanes) : static_cast<int>(B * Set.Lanes);
		const bool bLarge = C < 0.12 * Unrest, bMedium = !bLarge && C < 0.12 * Unrest + 0.15 + 0.25 * Unrest;
		const RockSize Main = bLarge ? RockSize::Large : bMedium ? RockSize::Medium : RockSize::Small;
		const int Stones = bLarge ? 2 + static_cast<int>(D * 3.0) : bMedium ? 1 + static_cast<int>(D * 3.0) : 2 + static_cast<int>(D * 4.0);
		double Clock = 0.0;
		const std::vector<Seen> Got = Run(R, On(His, Unrest), Pause + 7.5, Clock);      // the shortest pause that can follow is longer than the rest of this
		if (Got.size() < 2) { continue; }
		++Right;
		const int Began = StepsFor(Pause);
		Lanes += Got[0].What.Lane == Lane && Got[0].What.Size == RockSize::Pebbles;
		Offs += Near(Got[0].What.Off, F - 0.5);
		Sizes += Got[1].What.Size == Main;
		bool bCount = static_cast<int>(Got.size()) == Stones + 1;
		bool bTimes = std::lround(Got[0].At * 60.0) == Began;
		int Now = StepsFor(Set.Warning * (1.0 + 0.5 * E));
		for (std::size_t i = 1; i < Got.size(); ++i)
		{
			const double G = Roll.Next(), H = Roll.Next();
			bTimes = bTimes && std::lround(Got[i].At * 60.0) == Began + Now;
			const bool bMoved = Got[i].What.Size == RockSize::Large && Lane == His;
			bCount = bCount && (i == 1 || Got[i].What.Size == RockSize::Small) && Got[i].What.Lane == (bMoved ? Beside(Lane, G < 0.5, Set.Lanes) : Lane) && Near(Got[i].What.Off, G - 0.5);
			Now += StepsFor(0.12 + 0.5 * H);
		}
		Times += bTimes;
		Counts += bCount;
	}
	Check(Right == Seeds, "first fall: one comes with every seed", Right);
	Check(Lanes == Seeds, "first fall: the pebbles come down the lane the dice say", Lanes);
	Check(Offs == Seeds, "first fall: and where in it", Offs);
	Check(Sizes == Seeds, "first fall: the first stone has the size the dice say", Sizes);
	Check(Counts == Seeds, "first fall: as many stones as they say, small after the first, in their lane", Counts);
	Check(Times == Seeds, "first fall: every one in its step", Times);
}

void TestLongNight()
{
	RockfallSetup Set;
	Set.Seed = 4242;
	Rockfall R;
	R.Begin(Set);
	double Clock = 0.0;
	const std::vector<Seen> Got = Run(R, On(2, 0.8), 3600.0 * 8, Clock);
	int Falls = 0, Mine = 0, Next = 0, Large = 0, Medium = 0, LargeOnHim = 0, Early = 0, Close = 0, Outside = 0;
	double Pebbles = -100.0, Last = -100.0;
	bool bFirst = false;
	const double MinPause = Set.Quiet + (Set.Busy - Set.Quiet) * 0.8;
	for (const Seen& S : Got)
	{
		Outside += S.What.Lane < 0 || S.What.Lane >= 5 || S.What.Off < -0.5 || S.What.Off >= 0.5;
		if (S.What.Size == RockSize::Pebbles)
		{
			++Falls;
			Mine += S.What.Lane == 2;
			Next += S.What.Lane == 1 || S.What.Lane == 3;
			Close += S.At - Last < MinPause - 1e-6;
			Pebbles = S.At;
			bFirst = true;
			continue;
		}
		if (bFirst) { Early += S.At - Pebbles < Set.Warning - 1e-6; bFirst = false; }
		Last = S.At;
		Large += S.What.Size == RockSize::Large;
		Medium += S.What.Size == RockSize::Medium;
		LargeOnHim += S.What.Size == RockSize::Large && S.What.Lane == 2;
	}
	Check(Falls > 1200 && Falls < 1900, "a long night: about a fall every 19 s at 0.8", Falls);
	Check(Early == 0, "a long night: never a stone before its warning is over", Early);
	Check(Close == 0, "a long night: never two falls closer than the pause", Close);
	Check(Outside == 0, "a long night: every lane and place exists", Outside);
	Check(LargeOnHim == 0 && Large > 60, "a long night: the big ones come, and never on him", Large);
	Check(Near(static_cast<double>(Mine) / Falls, 0.45 + 0.20 * 0.2, 0.05), "a long night: about half of them in his lane", static_cast<double>(Mine) / Falls);
	Check(Near(static_cast<double>(Next) / Falls, 0.35 + 0.20 * 0.4, 0.05), "a long night: most others beside him", static_cast<double>(Next) / Falls);
	Check(Near(static_cast<double>(Medium) / Falls, 0.35, 0.05), "a long night: a third with a medium one", static_cast<double>(Medium) / Falls);
}

void TestWho()
{
	Rockfall R;
	double Clock = 0.0;
	Check(Run(R, On(-1, 1.0), 600.0, Clock).empty(), "nobody on the wall: nothing falls");
	Rockfall Fresh;
	double A = 0.0, B = 0.0;
	const std::vector<Seen> Late = Run(R, On(1, 1.0), 40.0, A), New = Run(Fresh, On(1, 1.0), 40.0, B);
	Check(!Late.empty() && !New.empty() && Late.size() == New.size() && Near(Late[0].At, New[0].At), "and the pause has not run on without him", Late.empty() ? -1.0 : Late[0].At);
	Rockfall Edge;
	double C = 0.0;
	Rockfall Same;
	double D = 0.0;
	const std::vector<Seen> Far = Run(Edge, On(77, 1.0), 200.0, C), Four = Run(Same, On(4, 1.0), 200.0, D);
	bool bSame = Far.size() == Four.size() && !Far.empty();
	for (std::size_t i = 0; bSame && i < Far.size(); ++i) { bSame = Far[i].What.Lane == Four[i].What.Lane && Near(Far[i].At, Four[i].At); }
	Check(bSame, "a lane beyond the last one counts as the last one", static_cast<double>(Far.size()));
}

void TestHold()
{
	Rockfall R;
	RockfallInput In = On(2, 1.0);
	In.bHold = true;
	double Clock = 0.0;
	Check(Run(R, In, 120.0, Clock).empty() && !R.IsFalling(), "held back: nothing begins");
	In.bHold = false;
	Clock = 0.0;
	const std::vector<Seen> After = Run(R, In, 3.0, Clock);
	Check(!After.empty() && std::lround(After[0].At * 60.0) == 120, "two seconds after it is let go the pebbles come: the pause had long run out", After.empty() ? -1.0 : After[0].At);
	// what is under way falls, also while it is held back
	Rockfall Q;
	Q.Force(RockSize::Medium, 1);
	In.bHold = true;
	Clock = 0.0;
	const std::vector<Seen> Under = Run(Q, In, 5.0, Clock);
	Check(Under.size() == 2 && Under[1].What.Size == RockSize::Medium, "what is under way comes down all the same", static_cast<double>(Under.size()));
	// the two seconds count from the last moment of it
	Rockfall P;
	RockfallInput Free = On(2, 1.0), Held = Free;
	Held.bHold = true;
	double T = 0.0;
	Run(P, Held, 60.0, T);
	int Early = 0;
	for (int i = 0; i < 12; ++i)
	{
		Early += static_cast<int>(Run(P, Free, 1.9, T).size());
		Early += static_cast<int>(Run(P, Held, Step, T).size());
	}
	Check(Early == 0, "a word now and then puts it off again", Early);
}

void TestForce()
{
	RockfallSetup Set;
	Set.Warning = 2.0;
	Rockfall R;
	R.Begin(Set);
	R.Force(RockSize::Large, 3);
	RockfallDrop D;
	Check(R.TakeDrop(D) && D.Size == RockSize::Pebbles && D.Lane == 3 && Near(D.Off, 0.0), "force: the pebbles are there at once, in the middle", D.Lane);
	Check(R.IsWarning() && R.IsFalling(), "force: the warning runs");
	double Clock = 0.0;
	std::vector<Seen> Got = Run(R, On(-1), 10.0, Clock);
	Check(Got.size() == 1 && Got[0].What.Size == RockSize::Large && Got[0].What.Lane == 3 && std::lround(Got[0].At * 60.0) == 120, "force: one stone, exactly when the warning is over, also with nobody there", Got.empty() ? -1.0 : Got[0].At);
	Check(!R.IsFalling() && !R.IsWarning(), "force: and then it is over");
	Clock = 0.0;
	R.Force(RockSize::Large, 0);
	Got = Run(R, On(0), 4.0, Clock);
	Check(Got.size() == 2 && Got[1].What.Lane == 1, "force: a big one over him goes beside him: at the wall's end there is only one side", Got.size() == 2 ? Got[1].What.Lane : -1.0);
	Clock = 0.0;
	R.Force(RockSize::Medium, 2);
	Got = Run(R, On(2), 4.0, Clock);
	Check(Got.size() == 2 && Got[1].What.Lane == 2, "force: a smaller one stays in its lane", Got.size() == 2 ? Got[1].What.Lane : -1.0);
	R.Force(RockSize::Small, 99);
	Check(R.TakeDrop(D) && D.Lane == 4, "force: a lane that does not exist is the last one", D.Lane);
	R.Force(RockSize::Small, -5);
	Check(R.TakeDrop(D) && D.Lane == 0 && !R.TakeDrop(D), "force: or the first one, and the fall before is dropped", D.Lane);
	Clock = 0.0;
	Got = Run(R, On(-1), 6.0, Clock);
	Check(Got.size() == 1 && Got[0].What.Lane == 0, "force: only the last one's stone comes", static_cast<double>(Got.size()));
	R.Force(RockSize::Medium, 1);
	R.Force(RockSize::Pebbles, 3);
	Clock = 0.0;
	Got = Run(R, On(-1), 6.0, Clock);
	Check(Got.size() == 2 && Got[1].What.Lane == 3 && Got[1].What.Size == RockSize::Pebbles && !R.IsFalling(), "force: pebbles alone, and nothing after them", static_cast<double>(Got.size()));
}

void TestForceDrawsNothing()
{
	RockfallSetup Set;
	Set.Seed = 99;
	Rockfall A, B;
	A.Begin(Set);
	B.Begin(Set);
	B.Force(RockSize::Pebbles, 1);
	RockfallDrop D;
	B.TakeDrop(D);
	double Ca = 0.0, Cb = 0.0;
	const std::vector<Seen> Ga = Run(A, On(2, 0.5), 300.0, Ca), Gb = Run(B, On(2, 0.5), 300.0, Cb);
	bool bSame = Ga.size() == Gb.size() && Ga.size() > 10;
	for (std::size_t i = 0; bSame && i < Ga.size(); ++i) { bSame = Near(Ga[i].At, Gb[i].At) && Ga[i].What.Lane == Gb[i].What.Lane && Near(Ga[i].What.Off, Gb[i].What.Off); }
	Check(bSame, "pebbles the mission wants do not change what the dice bring", static_cast<double>(Ga.size()));
}

void TestDanger()
{
	Rockfall R;
	Check(Near(R.GetDanger(0), 0.0) && Near(R.GetDanger(-1), 0.0) && Near(R.GetDanger(40), 0.0), "danger: none at first, none where there is no lane");
	R.Force(RockSize::Medium, 2);
	Check(Near(R.GetDanger(2), 1.0) && Near(R.GetDanger(1), 0.35) && Near(R.GetDanger(3), 0.35) && Near(R.GetDanger(0), 0.0) && Near(R.GetDanger(4), 0.0), "danger: one in its lane, a third beside it", R.GetDanger(1));
	double Clock = 0.0;
	Run(R, On(2), 1.5, Clock);
	Check(Near(R.GetDanger(2), 1.0) && R.IsWarning(), "danger: it stays up while the warning runs", R.GetDanger(2));
	Run(R, On(2), 0.1, Clock);          // the stone falls in this one's last step
	Check(!R.IsFalling() && Near(R.GetDanger(2), 1.0 - Step / 1.2) && Near(R.GetDanger(1), 0.35 - Step / 1.2), "danger: it begins to fade in the step in which the stone falls", R.GetDanger(2));
	Run(R, On(-1), 0.6 - Step, Clock);
	Check(Near(R.GetDanger(2), 0.5), "danger: half of it 0.6 s later", R.GetDanger(2));
	Run(R, On(-1), 1.0, Clock);
	Check(Near(R.GetDanger(2), 0.0) && Near(R.GetDanger(1), 0.0), "danger: then none", R.GetDanger(2));
	R.Force(RockSize::Large, 0);
	Clock = 0.0;
	Run(R, On(0), 1.6, Clock);
	Check(Near(R.GetDanger(1), 1.0 - Step / 1.2), "danger: where the big one passes him it is as high", R.GetDanger(1));
	R.Force(RockSize::Small, 4);
	Check(Near(R.GetDanger(0), 0.0) && Near(R.GetDanger(1), 0.0) && Near(R.GetDanger(4), 1.0) && Near(R.GetDanger(3), 0.35), "danger: a new fall forgets the old one", R.GetDanger(0));
	const double Before = R.GetDanger(4);
	R.Force(RockSize::Pebbles, 0);
	Check(Near(R.GetDanger(4), Before) && Near(R.GetDanger(0), 0.0), "danger: pebbles alone change none", R.GetDanger(4));
}

void TestTime()
{
	const double Pieces[] = {1.0 / 60.0, 1.0 / 144.0, 1.0 / 37.0, 0.25, 1.0};
	std::vector<RockfallDrop> Want;
	bool bAll = true;
	std::size_t N = 0;
	for (double Dt : Pieces)
	{
		RockfallSetup Set;
		Set.Seed = 777;
		Rockfall R;
		R.Begin(Set);
		std::vector<RockfallDrop> Got;
		const long Ticks = std::lround(400.0 / Dt);
		for (long i = 0; i < Ticks; ++i)
		{
			R.Tick(Dt, On(1, 0.6));
			RockfallDrop D;
			while (R.TakeDrop(D)) { Got.push_back(D); }
		}
		if (Want.empty()) { Want = Got; N = Got.size(); }
		const std::size_t M = Got.size() < N ? Got.size() : N;
		bAll = bAll && M + 2 >= N && M > 20;          // the rest of a piece may hold the last ones back
		for (std::size_t i = 0; i < M; ++i) { bAll = bAll && Got[i].Lane == Want[i].Lane && Got[i].Size == Want[i].Size && Near(Got[i].Off, Want[i].Off); }
	}
	Check(bAll, "time: in whatever pieces it comes, the same stones fall", static_cast<double>(N));
	Rockfall R;
	const double Bad[] = {0.0, -1.0, std::numeric_limits<double>::quiet_NaN(), std::numeric_limits<double>::infinity()};
	R.Force(RockSize::Medium, 2);
	RockfallDrop D;
	R.TakeDrop(D);
	for (int i = 0; i < 500; ++i) { for (double B : Bad) { R.Tick(B, On(2)); } }
	Check(R.IsWarning() && !R.TakeDrop(D), "time: what is no time does nothing");
	Rockfall L;
	L.Tick(1e6, On(2, 0.0));
	L.Tick(1e6, On(2, 0.0));
	const bool bTwenty = !L.IsFalling() && !L.TakeDrop(D);
	L.Tick(1e6, On(2, 0.0));
	Check(bTwenty && L.TakeDrop(D), "time: more than ten seconds count as ten: a pause of 24 s is over with the third", 30.0);
}

void TestLimits()
{
	const double Nan = std::numeric_limits<double>::quiet_NaN();
	RockfallSetup Wild;
	Wild.Lanes = 1000;
	Wild.Quiet = Nan;
	Wild.Busy = 1e9;
	Wild.Warning = -4.0;
	Wild.Seed = 0;
	Rockfall R, S;
	R.Begin(Wild);
	RockfallSetup Tame;
	Tame.Lanes = 9;
	Tame.Busy = 24.0;
	Tame.Warning = 0.5;
	Tame.Seed = 1;
	S.Begin(Tame);
	double A = 0.0, B = 0.0;
	const std::vector<Seen> Ga = Run(R, On(8, 0.5), 400.0, A), Gb = Run(S, On(8, 0.5), 400.0, B);
	bool bSame = Ga.size() == Gb.size() && Ga.size() > 10;
	for (std::size_t i = 0; bSame && i < Ga.size(); ++i) { bSame = Near(Ga[i].At, Gb[i].At) && Ga[i].What.Lane == Gb[i].What.Lane; }
	Check(bSame, "limits: a setup out of all bounds is brought back into them", static_cast<double>(Ga.size()));
	Rockfall P, Q;
	A = B = 0.0;
	const std::vector<Seen> Gp = Run(P, On(2, Nan), 300.0, A), Gq = Run(Q, On(2, 0.0), 300.0, B);
	bSame = Gp.size() == Gq.size() && Gp.size() > 5;
	for (std::size_t i = 0; bSame && i < Gp.size(); ++i) { bSame = Near(Gp[i].At, Gq[i].At); }
	Check(bSame, "limits: an unrest that is no number is none", static_cast<double>(Gp.size()));
	RockfallSetup Few;
	Few.Lanes = -3;
	Rockfall F;
	F.Begin(Few);
	F.Force(RockSize::Small, 7);
	RockfallDrop D;
	Check(F.TakeDrop(D) && D.Lane == 2, "limits: three lanes at least", D.Lane);
}

void TestDrops()
{
	Rockfall R;
	for (int i = 0; i < 40; ++i) { R.Force(RockSize::Pebbles, i % 5); }
	RockfallDrop D;
	int N = 0;
	bool bNewest = true;
	while (R.TakeDrop(D)) { bNewest = bNewest && D.Lane == (24 + N) % 5; ++N; }
	Check(N == 16 && bNewest, "drops: sixteen wait, the oldest are lost", N);
	Check(!R.TakeDrop(D), "drops: then there are none");
}

void TestAgain()
{
	RockfallSetup Set;
	Set.Seed = 31337;
	Rockfall R;
	R.Begin(Set);
	double A = 0.0, B = 0.0;
	const std::vector<Seen> One = Run(R, On(3, 0.9), 500.0, A);
	R.Force(RockSize::Large, 1);
	R.Begin(Set);
	Check(!R.IsFalling() && Near(R.GetDanger(1), 0.0), "again: begin clears what is under way");
	const std::vector<Seen> Two = Run(R, On(3, 0.9), 500.0, B);
	bool bSame = One.size() == Two.size() && One.size() > 20;
	for (std::size_t i = 0; bSame && i < One.size(); ++i) { bSame = Near(One[i].At, Two[i].At) && One[i].What.Lane == Two[i].What.Lane && One[i].What.Size == Two[i].What.Size; }
	Check(bSame, "again: the same seed, the same night", static_cast<double>(One.size()));
}
}

int main()
{
	TestFirstFallExactly();
	TestLongNight();
	TestWho();
	TestHold();
	TestForce();
	TestForceDrawsNothing();
	TestDanger();
	TestTime();
	TestLimits();
	TestDrops();
	TestAgain();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
