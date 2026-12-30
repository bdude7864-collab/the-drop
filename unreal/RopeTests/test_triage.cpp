// THE DROP - tests for looking a casualty over (Mission/TDTriage): the questions, the tourniquet, the strength that runs out, the band.
#include "../Source/TheDrop/Mission/TDTriage.h"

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

TriageFacts Who(bool bWalks, bool bBleeds, bool bTalks, bool bPenetrating = false, bool bBreathes = true, double Minutes = 6.0)
{
	TriageFacts F;
	F.bWalks = bWalks;
	F.bBleeds = bBleeds;
	F.bTalks = bTalks;
	F.bPenetrating = bPenetrating;
	F.bBreathes = bBreathes;
	F.BleedMinutes = Minutes;
	return F;
}

void Run(Triage& T, double Seconds, bool bAsking, bool bPressing)
{
	const int N = static_cast<int>(std::lround(Seconds * 60.0));
	for (int i = 0; i < N; ++i) { T.Tick(Step, bAsking, bPressing); }
}

// Everything that has been answered, as letters: W B T P R, big for yes.
std::vector<char> Told(Triage& T)
{
	std::vector<char> Out;
	TriageAsk What;
	bool bYes;
	while (T.TakeAnswer(What, bYes))
	{
		const char* Letters = bYes ? "WBTPR" : "wbtpr";
		Out.push_back(Letters[static_cast<int>(What)]);
	}
	return Out;
}

bool Is(const std::vector<char>& A, const char* B)
{
	std::size_t N = 0;
	while (B[N] != 0) { ++N; }
	bool bSame = A.size() == N;
	for (std::size_t i = 0; bSame && i < N; ++i) { bSame = A[i] == B[i]; }
	return bSame;
}

void TestWays()
{
	Triage T;
	T.Begin(Who(true, false, true));
	Run(T, 5.0, true, false);
	Check(Is(Told(T), "W") && T.GetAsk() == TriageAsk::Done && T.GetRightBand() == 3, "who walks: one question, green", T.GetRightBand());
	T.Begin(Who(false, false, true));
	Run(T, 5.0, true, false);
	Check(Is(Told(T), "wbTp") && T.GetRightBand() == 2, "who talks and has nothing through the chest: yellow", T.GetRightBand());
	T.Begin(Who(false, false, true, true));
	Run(T, 5.0, true, false);
	Check(Is(Told(T), "wbTP") && T.GetRightBand() == 1, "who is hit through the chest: red", T.GetRightBand());
	T.Begin(Who(false, false, false));
	Run(T, 5.0, true, false);
	Check(Is(Told(T), "wbtR") && T.GetRightBand() == 1, "who does not talk but breathes: red", T.GetRightBand());
	T.Begin(Who(false, false, false, false, false));
	Run(T, 5.0, true, false);
	Check(Is(Told(T), "wbtr") && T.GetRightBand() == 0 && Near(T.GetStrength(), 0.0), "who does not breathe: none of the three", T.GetRightBand());
	T.Begin(Who(true, true, true));
	Check(T.GetRightBand() == 1, "who walks and bleeds badly: red all the same", T.GetRightBand());
	Run(T, 2.0, true, false);
	Check(Is(Told(T), "W") && T.GetAsk() == TriageAsk::Done, "and the first question is the last one there too");
	T.Begin(Who(true, false, true, true, false));
	Run(T, 5.0, true, false);
	Check(Is(Told(T), "wbtr") && T.GetRightBand() == 3, "no breath, no steps and no words, whatever the facts say; the band goes by the facts", T.GetRightBand());
}

void TestQuestionTime()
{
	Triage T;
	T.Begin(Who(false, false, true));
	Run(T, 35.0 * Step, true, false);
	Check(T.GetAsk() == TriageAsk::Walking && Near(T.GetAsking(), 35.0 / 36.0), "35 steps: not yet", T.GetAsking());
	Run(T, Step, true, false);
	Check(T.GetAsk() == TriageAsk::Bleeding && Near(T.GetAsking(), 0.0) && Is(Told(T), "w"), "36 steps: the answer, and the next question from the beginning", T.GetAsking());
	Run(T, 0.4, true, false);
	Run(T, 0.1, false, false);
	Check(Near(T.GetAsking(), (0.4 - 0.2) / 0.6), "looking away: it goes back twice as fast", T.GetAsking());
	Run(T, 1.0, false, false);
	Check(Near(T.GetAsking(), 0.0) && T.GetAsk() == TriageAsk::Bleeding, "down to nothing, at the same question", T.GetAsking());
	Run(T, 0.6 * 3, true, false);
	Check(T.GetAsk() == TriageAsk::Done, "three more questions");
	Run(T, 1.0, true, false);
	Check(Near(T.GetAsking(), 0.0) && Is(Told(T), "bTp"), "after the last one nothing runs", T.GetAsking());
}

void TestTourniquet()
{
	Triage T;
	T.Begin(Who(false, true, true));
	Check(T.IsBleeding() && !T.NeedsHands(), "it bleeds, and he does not know yet");
	Run(T, 1.2, true, false);
	Check(T.NeedsHands() && Is(Told(T), "wB") && T.GetAsk() == TriageAsk::Talking, "he has seen it");
	Run(T, 10.0, true, false);
	Check(T.GetAsk() == TriageAsk::Talking && Near(T.GetAsking(), 0.0), "now nothing else goes on");
	Run(T, 2.0, true, true);
	Check(Near(T.GetPressing(), 0.5) && T.IsBleeding(), "two seconds: half of it", T.GetPressing());
	Run(T, 2.0, false, false);
	Check(Near(T.GetPressing(), 0.25), "let go: it comes loose half as fast", T.GetPressing());
	Run(T, 3.0 - Step, false, true);
	Check(T.IsBleeding() && T.NeedsHands(), "one step before the end it still bleeds", T.GetPressing());
	Run(T, Step, false, true);
	Check(!T.IsBleeding() && !T.NeedsHands() && Near(T.GetPressing(), 1.0), "it is on", T.GetPressing());
	Run(T, 20.0, false, false);
	Check(Near(T.GetPressing(), 1.0) && !T.IsBleeding(), "and stays on", T.GetPressing());
	Run(T, 1.2, true, false);
	Check(T.GetAsk() == TriageAsk::Done && Is(Told(T), "Tp"), "then the other questions");
	Check(T.GetRightBand() == 1, "red, also after it has been stopped", T.GetRightBand());
	// somebody who sees the blood himself does not wait for the question
	T.Begin(Who(false, true, true));
	Run(T, 4.0, false, true);
	Check(!T.IsBleeding() && Is(Told(T), ""), "it can go on before a word is asked");
	Run(T, 2.4, true, false);
	Check(Is(Told(T), "wBTp") && !T.NeedsHands(), "the answer is yes all the same, and it keeps nobody");
	T.Begin(Who(false, false, true));
	Run(T, 10.0, false, true);
	Check(Near(T.GetPressing(), 0.0) && Near(T.GetStrength(), 1.0), "where nothing bleeds there is nothing to press", T.GetPressing());
	// the question does not go back while his hands are needed
	T.Begin(Who(false, true, true));
	Run(T, 1.2, true, false);
	Told(T);
	Run(T, 4.0, false, true);
	Run(T, 0.3, true, false);
	Check(Near(T.GetAsking(), 0.5), "after it the next question runs", T.GetAsking());
}

void TestBusyHands()
{
	// asking and pressing in the same step: the tourniquet's part comes first, so the step that closes it already asks on
	Triage T;
	T.Begin(Who(false, true, true));
	Run(T, 1.2, true, false);
	Run(T, 4.0 - Step, true, true);
	Check(Near(T.GetAsking(), 0.0) && T.NeedsHands(), "held up until the last step", T.GetAsking());
	Run(T, Step, true, true);
	Check(Near(T.GetAsking(), 1.0 / 36.0), "and in that step it goes on", T.GetAsking());
}

void TestStrength()
{
	Triage T;
	T.Begin(Who(false, true, true, false, true, 2.0));
	Run(T, 60.0, false, false);
	Check(Near(T.GetStrength(), 0.5), "bleeding: half of it after half the time", T.GetStrength());
	const double Before = T.GetStrength();
	Run(T, 2.0, false, true);
	Check(Near(Before - T.GetStrength(), 2.0 / 120.0 * 0.25), "with a hand on it a quarter as fast", Before - T.GetStrength());
	Run(T, 2.0, false, true);
	const double Low = T.GetStrength();
	Check(!T.IsBleeding() && Low < 0.5, "stopped", Low);
	Run(T, 30.0, false, false);
	Check(Near(T.GetStrength(), Low + 30.0 / 600.0, 1e-4), "then it comes back slowly", T.GetStrength());
	Run(T, 600.0, false, false);
	Check(Near(T.GetStrength(), 0.6), "to six tenths and no further", T.GetStrength());
	T.Begin(Who(false, true, true, false, true, 60.0));
	Run(T, 10.0, false, true);
	const double High = T.GetStrength();
	Run(T, 100.0, false, false);
	Check(High > 0.99 && Near(T.GetStrength(), High), "stopped early: it stays where it is", T.GetStrength());
	T.Begin(Who(false, true, true, false, true, 0.5));
	Run(T, 31.0, false, false);
	Check(Near(T.GetStrength(), 0.0) && T.IsBleeding(), "too late: nothing is left, and it still bleeds", T.GetStrength());
	Run(T, 1.2, true, false);
	Run(T, 4.0, false, true);
	Check(T.GetStrength() < 1e-3 && !T.IsBleeding(), "stopped at the bottom", T.GetStrength());
	Run(T, 1.8, true, false);
	const std::vector<char> A = Told(T);
	Check(Is(A, "wBTp"), "with a little strength back they answer again", static_cast<double>(A.size()));
	T.Begin(Who(true, true, true, false, true, 0.5));
	Run(T, 31.0, false, false);
	Run(T, 1.2, true, false);
	Check(Is(Told(T), "wB"), "who could walk does not any more when nothing is left");
	T.Begin(Who(false, false, true));
	Run(T, 900.0, false, false);
	Check(Near(T.GetStrength(), 1.0), "who never bled is as strong as before", T.GetStrength());
	T.Begin(Who(false, true, false, false, false));
	Run(T, 60.0, false, true);
	Check(Near(T.GetStrength(), 0.0) && !T.IsBleeding(), "no breath, no strength, also after the tourniquet", T.GetStrength());
}

void TestBand()
{
	Triage T;
	Check(T.GetBand() == 0, "band: none at first");
	T.SetBand(3);
	Check(T.GetBand() == 3, "band: before a question is asked", T.GetBand());
	Run(T, 5.0, true, false);
	Check(T.GetBand() == 3 && T.GetRightBand() == 2, "band: a wrong one stays until he changes it", T.GetBand());
	T.SetBand(4);
	T.SetBand(-1);
	Check(T.GetBand() == 3, "band: there are no others", T.GetBand());
	T.SetBand(2);
	T.SetBand(1);
	Check(T.GetBand() == 1, "band: another one", T.GetBand());
	T.SetBand(0);
	Check(T.GetBand() == 0, "band: off again", T.GetBand());
	T.SetBand(1);
	T.Begin(Who(false, false, true));
	Check(T.GetBand() == 0 && T.GetAsk() == TriageAsk::Walking && Is(Told(T), ""), "begin: everything from the beginning");
}

void TestTime()
{
	const double Pieces[] = {1.0 / 144.0, 1.0 / 37.0, 0.25, 1.0, 4.0};
	bool bAll = true;
	double Want = -1.0;
	for (double Dt : Pieces)
	{
		Triage T;
		T.Begin(Who(false, true, true, false, true, 3.0));
		const long N = std::lround(48.0 / Dt);
		for (long i = 0; i < N; ++i) { T.Tick(Dt, true, false); }
		Want = Want < 0.0 ? T.GetStrength() : Want;
		bAll = bAll && Near(T.GetStrength(), Want, 2.0 * Step / 180.0) && T.GetAsk() == TriageAsk::Talking;
	}
	Check(bAll && Near(Want, 1.0 - 48.0 / 180.0, 2.0 * Step / 180.0), "time: in whatever pieces it comes", Want);
	Triage T;
	T.Begin(Who(false, true, true));
	const double Bad[] = {0.0, -1.0, std::numeric_limits<double>::quiet_NaN(), std::numeric_limits<double>::infinity(), -std::numeric_limits<double>::infinity()};
	for (int i = 0; i < 500; ++i) { for (double B : Bad) { T.Tick(B, true, true); } }
	Check(Near(T.GetPressing(), 0.0) && Near(T.GetAsking(), 0.0) && Near(T.GetStrength(), 1.0), "time: what is no time does nothing", T.GetStrength());
	T.Tick(1e9, false, false);
	Check(Near(T.GetStrength(), 1.0 - 10.0 / 360.0), "time: more than ten seconds count as ten", T.GetStrength());
}

void TestLimits()
{
	Triage A, B;
	const double Minutes[] = {std::numeric_limits<double>::quiet_NaN(), std::numeric_limits<double>::infinity(), -3.0, 1e9};
	const double Means[] = {6.0, 6.0, 0.5, 60.0};
	bool bAll = true;
	for (int i = 0; i < 4; ++i)
	{
		A.Begin(Who(false, true, true, false, true, Minutes[i]));
		B.Begin(Who(false, true, true, false, true, Means[i]));
		Run(A, 12.0, false, false);
		Run(B, 12.0, false, false);
		bAll = bAll && Near(A.GetStrength(), B.GetStrength(), 1e-12) && A.GetStrength() < 1.0;
	}
	Check(bAll, "limits: the minutes are brought into their bounds", A.GetStrength());
	Triage New, Def;
	Def.Begin(TriageFacts());
	Run(New, 2.0, true, false);
	Run(Def, 2.0, true, false);
	Check(New.GetAsk() == Def.GetAsk() && New.GetRightBand() == Def.GetRightBand() && Near(New.GetAsking(), Def.GetAsking()), "limits: a new one is as after begin", New.GetAsking());
}

void TestWildHour()
{
	std::uint32_t X = 12345;
	Triage T;
	T.Begin(Who(false, true, true, true, true, 4.0));
	bool bAll = true;
	double Last = 1.0;
	bool bStopped = false;
	for (int i = 0; i < 200000; ++i)
	{
		X ^= X << 13;
		X ^= X >> 17;
		X ^= X << 5;
		T.Tick((X % 97) / 1500.0, (X & 1024u) != 0, (X & 2048u) != 0);
		const double S = T.GetStrength();
		bAll = bAll && S >= 0.0 && S <= 1.0 && T.GetPressing() >= 0.0 && T.GetPressing() <= 1.0 && T.GetAsking() >= 0.0 && T.GetAsking() <= 1.0;
		bAll = bAll && !(bStopped && T.IsBleeding()) && (S <= Last + 1e-12 || !T.IsBleeding());
		bStopped = bStopped || !T.IsBleeding();
		Last = S;
	}
	Check(bAll, "an hour of wild hands: every number inside its bounds, and what is stopped stays stopped", Last);
}
}

int main()
{
	TestWays();
	TestQuestionTime();
	TestTourniquet();
	TestBusyHands();
	TestStrength();
	TestBand();
	TestTime();
	TestLimits();
	TestWildHour();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
