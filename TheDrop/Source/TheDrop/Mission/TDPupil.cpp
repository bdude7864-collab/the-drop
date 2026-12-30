// THE DROP - somebody on a rope who has never done it, see the header.
#include "TDPupil.h"

#include <algorithm>
#include <cmath>

namespace TD::Pupil
{
namespace
{
constexpr double RunsAway = 1.4;         // m/s faster in every second
constexpr double Fastest = 7.0;
constexpr double StopsIn = 0.35;         // s
constexpr double GoesOn = 0.8;           // s after the rope is slack again
constexpr double FreezesUnder = 0.2, ThawsAt = 0.55;

// 0 to 1, always the same for the same two numbers
double Dice(unsigned Seed, unsigned Which)
{
	unsigned X = Seed * 2654435761u + Which * 40503u + 12345u;
	X ^= X >> 16;
	X *= 2246822519u;
	X ^= X >> 13;
	X *= 3266489917u;
	X ^= X >> 16;
	return static_cast<double>(X % 10000u) / 10000.0;
}
}  // namespace

// ------------------------------------------------------------------ Belay
Belay::Belay(unsigned Seed)
{
	RunAt[0] = 41.0 + 6.0 * Dice(Seed, 1);
	RunAt[1] = 27.0 + 6.0 * Dice(Seed, 2);
}

void Belay::Begin()
{
	Now = Does::Comes;
	Above = Wall;
	Speed = In = Slack = Tight = Clock = 0.0;
	Nerve = 0.7;
	Runs = 0;
	bTried = bSeen = bNeeded = false;
}

void Belay::Again()
{
	Now = Does::Comes;
	Above = AgainFrom;
	Speed = 0.0;
	In = -1.0;                                      // he takes a breath first
	Tight = 0.0;
	Nerve = std::max(Nerve, 0.4);
	bNeeded = false;
	// what he has not managed comes again
	Runs = std::max(0, Runs - 1);
	RunAt[Runs] = AgainFrom - 0.6;
	for (int I = Runs + 1; I < 2; ++I) { RunAt[I] = -1.0; }
}

void Belay::SkipTo(double InAbove)
{
	Now = Does::Comes;
	Above = std::min(Wall, std::max(0.05, InAbove));
	Speed = In = Tight = 0.0;
	bTried = Above < TryAt;
	Runs = (RunAt[0] > Above ? 1 : 0) + (RunAt[1] > Above ? 1 : 0);
	bSeen = Above < SeesAt;
}

double Belay::GetHum() const
{
	return Now == Does::Comes || Now == Does::Runs || Now == Does::Tries ? std::min(1.0, Speed / HardAt) : 0.0;
}

// What his nerve is made of. Without anybody's help it comes back as well, only slowly.
void Belay::Feels(double Dt, const Hold& H)
{
	WordIn = std::max(0.0, WordIn - Dt);
	double Per = Now == Does::Frozen ? 0.008 : 0.0;
	if (H.bBeside) { Per += 0.06; }
	if (H.bInFace) { Per -= 0.06; }
	if (H.bTight && !bNeeded && Tight > 1.0) { Per -= 0.04; }
	Nerve += Per * Dt;
	if (H.bWord && WordIn <= 0.0) { Nerve += 0.12; WordIn = 6.0; }
	Nerve = std::min(1.0, std::max(0.0, Nerve));
}

void Belay::Tick(double Dt, const Hold& H)
{
	if (!(Dt > 0.0) || !std::isfinite(Dt) || Now == Does::Waits || Now == Does::Stands || Now == Does::Sat) { return; }
	Dt = std::min(Dt, 0.1);
	Clock += Dt;
	In += Dt;
	Tight = H.bTight ? Tight + Dt : 0.0;
	Feels(Dt, H);

	if (H.bTight && Now != Does::Frozen && Now != Does::Held)
	{
		bNeeded = Now == Does::Runs || Now == Does::Tries;
		if (Now == Does::Runs) { Nerve = std::max(0.25, Nerve - 0.15); }
		if (Now == Does::Tries) { bTried = true; Nerve = std::min(1.0, Nerve + 0.1); }
		Now = Does::Held;
		Slack = 0.0;
	}

	switch (Now)
	{
	case Does::Held:
		Speed = std::max(0.0, Speed - std::max(6.0, Speed / StopsIn) * Dt);
		Slack = H.bTight ? 0.0 : Slack + Dt;
		if (Slack > GoesOn) { Now = Does::Comes; In = 0.0; bNeeded = false; }
		break;
	case Does::Tries:
		Speed = std::max(0.0, Speed - 3.0 * Dt);        // he hangs there and waits
		break;
	case Does::Frozen:
		Speed = std::max(0.0, Speed - 3.0 * Dt);
		if (Nerve >= ThawsAt && !H.bTight) { Now = Does::Comes; In = 0.0; }
		break;
	case Does::Runs:
		Speed = std::min(Fastest, Speed + RunsAway * Dt);
		break;
	case Does::Comes:
	{
		// never quite evenly: he looks at his hands
		const double Wants = In < 0.0 ? 0.0 : Goes * (0.75 + 0.35 * Nerve) * (1.0 + 0.18 * std::sin(1.7 * Clock) * std::sin(0.61 * Clock));
		Speed += (Wants - Speed) * std::min(1.0, 2.2 * Dt);
		if (!bTried && Above <= TryAt) { Now = Does::Tries; }
		else if (Runs < 2 && RunAt[Runs] > 0.0 && Above <= RunAt[Runs]) { Now = Does::Runs; ++Runs; }
		else if (!bSeen && Above <= SeesAt) { bSeen = true; Nerve = std::min(Nerve, 0.12); Now = Does::Frozen; }
		else if (Nerve < FreezesUnder && In > 1.0) { Now = Does::Frozen; }
		break;
	}
	default: break;
	}

	Above -= Speed * Dt;
	if (Above <= 0.0)
	{
		Above = 0.0;
		Now = Speed > HardAt ? Does::Sat : Does::Stands;
		if (Now == Does::Sat) { ++Sat; }
		Speed = 0.0;
	}
}

// ------------------------------------------------------------------ Watch
Watch::Watch(unsigned Seed)
{
	// two of the four slips, in the order in which they can happen
	const int First = static_cast<int>(4.0 * Dice(Seed, 11)) % 4;
	const int Second = (First + 1 + static_cast<int>(3.0 * Dice(Seed, 12)) % 3) % 4;
	const bool bHas[4] = {First == 0 || Second == 0, First == 1 || Second == 1, First == 2 || Second == 2, First == 3 || Second == 3};
	if (bHas[0]) { Way.push_back({Move::Off, Slip::OffFirst}); }
	Way.push_back({Move::Tail, Slip::None});
	Way.push_back({Move::Off, Slip::None});
	if (bHas[1]) { Way.push_back({Move::Chest, Slip::Open}); }
	Way.push_back({Move::Chest, Slip::None});
	if (bHas[2]) { Way.push_back({Move::Hand, Slip::Under}); }
	Way.push_back({Move::Hand, Slip::None});
	if (bHas[3]) { Way.push_back({Move::TailOut, Slip::OutFirst}); }
	Way.push_back({Move::Safety, Slip::None});
	Way.push_back({Move::TailOut, Slip::None});
}

News Watch::Tick(double Dt)
{
	if (!(Dt > 0.0) || !std::isfinite(Dt) || bThrough || bYours) { return News::None; }
	Dt = std::min(Dt, 0.1);
	if (!bMoves)
	{
		if ((Wait -= Dt) > 0.0) { return News::None; }
		if (At >= static_cast<int>(Way.size())) { bThrough = true; return News::Through; }
		bMoves = true;
		In = 0.0;
		return News::Begins;
	}
	In += Dt;
	if (In < MoveFor) { return News::None; }
	bMoves = false;
	Wait = Between;
	if (GetAct().Wrong != Slip::None)
	{
		// nobody has said anything: then somebody looks once more, and he does it again, rightly
		++Missed;
		Wait = Sorts;
		++At;
		return News::Missed;
	}
	++At;
	return News::Done;
}

News Watch::Stop()
{
	if (bThrough || bYours) { return News::None; }
	if (bMoves && GetAct().Wrong != Slip::None)
	{
		++Caught;
		bMoves = false;
		Wait = Sorts;
		++At;                                       // what comes next is the right one
		return News::Caught;
	}
	if (!bMoves && Wait > Between) { return News::None; }      // he has stopped, and is still looking for what was wrong
	++ForNothing;
	if (ForNothing >= 3) { bYours = true; bMoves = false; return News::Yours; }
	// he loses his place, and begins with this move once more
	bMoves = false;
	Wait = Sorts;
	return News::ForNothing;
}

void Watch::Done()
{
	bYours = bMoves = false;
	bThrough = true;
	At = static_cast<int>(Way.size());
}

// ------------------------------------------------------------------ Climber
void Climber::Begin(double InBelow)
{
	Below = InBelow;
	Blind = Sees = 0.0;
	bThere = true;
}

void Climber::Tick(double Dt, bool bWhite, double Gained)
{
	if (!bThere || !(Dt > 0.0) || !std::isfinite(Dt)) { return; }
	Dt = std::min(Dt, 0.1);
	if (std::isfinite(Gained)) { Below += std::max(0.0, Gained); }
	Sees = bWhite ? Sees + Dt : 0.0;
	Blind = bWhite && Sees > 0.6 ? 0.0 : Blind + Dt;
	if (Sees > 0.6) { Below -= ItClimbs * Dt; }
	else if (Blind > 4.0) { Below += 0.08 * Dt; }          // it stands and looks for a while; then it goes a little way back, and round
	Below = std::min(60.0, std::max(0.0, Below));
}

const char* MoveName(Move M)
{
	static const char* const Names[] = {"tail", "off", "chest", "hand", "safety", "tailout"};
	return Names[static_cast<int>(M)];
}

const char* SlipName(Slip S)
{
	static const char* const Names[] = {"none", "offfirst", "open", "under", "outfirst"};
	return Names[static_cast<int>(S)];
}
}  // namespace TD::Pupil