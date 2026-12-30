// THE DROP - crafting tests: shared resources, carry limits, timed work that uses nothing until it's done.
#include "../Source/TheDrop/Inventory/TDCrafting.h"

#include <cstdio>

using namespace TD::Craft;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

// Runs the work at 60 fps until it finishes or Limit seconds pass; returns the seconds taken (or -1).
double RunWork(Work& W, Stock& S, double Limit)
{
	for (double T = 0.0; T < Limit; T += 1.0 / 60.0)
	{
		if (W.Tick(1.0 / 60.0, S))
		{
			return T + 1.0 / 60.0;
		}
	}
	return -1.0;
}

void TestSharedResources()
{
	// what one cache might hold: rags and a little spirit
	Stock S;
	S.Add(Item::Cloth, 3);
	S.Add(Item::Alcohol, 1);
	S.Add(Item::Parts, 4);
	const Refusal Kit = Check(S, *RecipeFor(Item::MedKit));
	const Refusal Flare = Check(S, *RecipeFor(Item::RedFlare));
	Work W;
	W.Start(S, *RecipeFor(Item::MedKit));
	const bool bMade = RunWork(W, S, 10.0) > 0.0;
	const Refusal FlareAfter = Check(S, *RecipeFor(Item::RedFlare));
	char B[200];
	std::snprintf(B, sizeof B, "before: kit %s, flare %s; after the kit: flare %s, cloth %d alcohol %d", RefusalText(Kit),
		RefusalText(Flare), RefusalText(FlareAfter), S.Count(Item::Cloth), S.Count(Item::Alcohol));
	Report("c1 a med kit or a red flare from the same rags and spirit, not both", Kit == Refusal::None
		&& Flare == Refusal::None && bMade && FlareAfter == Refusal::MissingParts && S.Count(Item::MedKit) == 1, B);
}

void TestCarryLimits()
{
	Stock S;
	const int Cloth = S.Add(Item::Cloth, 5), Parts = S.Add(Item::Parts, 40), Rounds = S.Add(Item::Ammo, 20);
	S.Add(Item::MedKit, 2);
	S.Add(Item::Cloth, 0);
	S.Add(Item::Alcohol, 3);
	const Refusal Full = Check(S, *RecipeFor(Item::MedKit));
	char B[200];
	std::snprintf(B, sizeof B, "took cloth %d/5, parts %d/40, rounds %d/20; 3rd med kit: %s", Cloth, Parts, Rounds, RefusalText(Full));
	Report("c2 carry limits: 3 cloth, parts uncapped, 15 rounds, no 3rd med kit", Cloth == 3 && Parts == 40 && Rounds == 15
		&& Full == Refusal::Full && S.Add(Item::Num, 1) == 0 && !S.Take(Item::Cloth, -1), B);
}

void TestMissing()
{
	Stock S;
	S.Add(Item::Blade, 1);
	S.Add(Item::Tape, 1);
	const Recipe& Spike = *RecipeFor(Item::PrySpike);
	const Refusal Why = Check(S, Spike);
	int ShortParts = 0;
	for (const Need& N : Spike.Needs)
	{
		ShortParts += N.What == Item::Parts ? Short(S, N) : 0;
	}
	Work W;
	const Refusal Start = W.Start(S, Spike);
	char B[160];
	std::snprintf(B, sizeof B, "%s, short %d parts, start: %s, busy %d", RefusalText(Why), ShortParts, RefusalText(Start), W.IsBusy());
	Report("c3 a spike without the steel offcut: says what's missing, doesn't start", Why == Refusal::MissingParts
		&& ShortParts == 1 && Start == Refusal::MissingParts && !W.IsBusy(), B);
}

void TestTimedWork()
{
	Stock S;
	S.Add(Item::Battery, 2);
	S.Add(Item::Tape, 2);
	S.Add(Item::Parts, 6);
	Work W;
	W.Start(S, *RecipeFor(Item::Lure));
	const Refusal Again = W.Start(S, *RecipeFor(Item::Lure));
	for (int I = 0; I < 120; ++I)
	{
		W.Tick(1.0 / 60.0, S);   // 2 s in
	}
	const double Half = W.GetProgress();
	const int TapeMid = S.Count(Item::Tape);
	W.Cancel();
	const int TapeCancelled = S.Count(Item::Tape), LuresCancelled = S.Count(Item::Lure);
	W.Start(S, *RecipeFor(Item::Lure));
	W.Tick(-5.0, S);
	const bool bNegSafe = W.IsBusy() && W.GetProgress() == 0.0;
	const double Took = RunWork(W, S, 10.0);
	char B[260];
	std::snprintf(B, sizeof B, "second start: %s; at 2 s %.2f done, tape still %d; cancelled: tape %d, lures %d; "
		"done in %.2f s: lures %d, batteries %d, parts %d", RefusalText(Again), Half, TapeMid, TapeCancelled, LuresCancelled,
		Took, S.Count(Item::Lure), S.Count(Item::Battery), S.Count(Item::Parts));
	Report("c4 work takes its time, uses nothing until done, cancelling loses nothing", Again == Refusal::Busy
		&& Half > 0.45 && Half < 0.55 && TapeMid == 2 && TapeCancelled == 2 && LuresCancelled == 0 && bNegSafe
		&& Took > 3.95 && Took < 4.05 && S.Count(Item::Lure) == 1 && S.Count(Item::Battery) == 1 && S.Count(Item::Parts) == 4, B);
}

void TestStockChangedMidWork()
{
	Stock S;
	S.Add(Item::Cloth, 2);
	S.Add(Item::Alcohol, 1);
	Work W;
	W.Start(S, *RecipeFor(Item::MedKit));
	W.Tick(1.0, S);
	S.Take(Item::Alcohol, 1);   // used elsewhere meanwhile
	const bool bDone = W.Tick(10.0, S);
	char B[160];
	std::snprintf(B, sizeof B, "finished %d, kits %d, cloth %d, busy %d", bDone, S.Count(Item::MedKit), S.Count(Item::Cloth), W.IsBusy());
	Report("c5 if the parts are gone by the end, nothing is made and nothing taken", !bDone && S.Count(Item::MedKit) == 0
		&& S.Count(Item::Cloth) == 2 && !W.IsBusy(), B);
}

void TestOneBigStep()
{
	Stock S;
	S.Add(Item::Blade, 3);
	S.Add(Item::Tape, 3);
	S.Add(Item::Parts, 3);
	Work W;
	W.Start(S, *RecipeFor(Item::PrySpike));
	const bool bFirst = W.Tick(30.0, S);   // a long hitch
	const bool bSecond = W.Tick(30.0, S);
	char B[120];
	std::snprintf(B, sizeof B, "first %d, second %d, spikes %d", bFirst, bSecond, S.Count(Item::PrySpike));
	Report("c6 a long frame finishes one item, once", bFirst && !bSecond && S.Count(Item::PrySpike) == 1, B);
}
} // namespace

int main()
{
	TestSharedResources();
	TestCarryLimits();
	TestMissing();
	TestTimedWork();
	TestStockChangedMidWork();
	TestOneBigStep();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
