// THE DROP - a haul system: pulleys, a clamp that holds the load, and one pair of hands. Plain C++17, no Unreal headers (tested offline).
#pragma once

#include <cstddef>
#include <cstdint>

namespace TD::Rope
{
// Metres, kilograms, newtons, seconds, degrees.
struct HaulSetup
{
	double LoadKg = 95.0;          // the casualty and the stretcher, 20 to 300
	double SlopeDegrees = 35.0;    // 0 to 90; at 90 it hangs free
	double Friction = 0.35;        // of the load on the slope, 0 to 1.5
	double Length = 12.0;          // the way the load has to come, 1 to 100
	double Travel = 3.0;           // how far the load can come before the running pulley is at the anchor, 0.5 to 10
	int Strands = 3;               // 1, 3 or 5
	int SnagCount = 0;             // 0 to 4
	double Snags[4] = {0.0, 0.0, 0.0, 0.0};   // metres from the start where the load gets caught
};

struct HaulInput
{
	bool bPull = false;
	bool bSetBack = false;         // he sets the running pulley back
	bool bLower = false;           // he lets the load down
	double Strength = 1.0;         // 0 to 1: what his arms give at the moment
	int Helpers = 0;               // 0 to 3 others who pull with him
};

enum class HaulState : std::uint8_t
{
	Holding,       // the clamp holds the load
	Pulling,
	TooHeavy,      // he pulls and nothing moves
	AtTheAnchor,   // the running pulley has come all the way
	SettingBack,
	Lowering,
	Caught,        // he pulls, and the load is caught on something
	Arrived
};

enum class HaulNews : std::uint8_t
{
	Stroke,        // a stroke has begun
	ClampHolds,    // a stroke has ended and the clamp has taken the load
	AtTheAnchor,
	SetBack,       // the running pulley is back in its place
	Caught,
	Free,          // what it was caught on is behind it for good
	Slips,         // the clamp has slipped
	Arrived
};

class Haul
{
public:
	Haul();

	void Begin(const HaulSetup& Setup);
	void Tick(double Dt, const HaulInput& Input);

	HaulState GetState() const { return State; }
	double GetMoved() const { return Moved; }        // m, how far the load has come: 0 to Length
	double GetUsed() const { return Used; }          // m of Travel that are used up: 0 to Travel
	double GetWeight() const { return Weight; }      // N, what the load pulls down the slope with
	double GetHandForce() const { return InHands; }  // N, what is in his hands
	double GetStroke() const;                        // 0 to 1: how far he is in the stroke, 0 between strokes

	// The oldest thing that has happened and has not been told yet. False: nothing. At most 16 wait, the oldest are lost first.
	bool TakeNews(HaulNews& Out);

private:
	static constexpr int MaxSnags = 4;
	static constexpr std::size_t MaxNews = 16;

	void Step(const HaulInput& In);
	void PullOn(double Give);
	void Stroke();
	void EndStroke(bool bSettles);
	void Lower();
	void Slip();
	void Tell(HaulNews What);

	HaulSetup Has;
	double Weight = 0.0;
	double Needed = 0.0;
	double Rest = 0.0;
	double Moved = 0.0;
	double Used = 0.0;
	double InHands = 0.0;
	HaulState State = HaulState::Holding;

	bool bStroke = false;
	double StrokeFor = 0.0;      // s it runs
	double StrokeLong = 1.0;     // s it takes
	double StrokeFrom = 0.0;     // where the load was when it began
	double HandsBack = 0.0;      // s until the next one can begin

	bool bSettingBack = false;
	double BackFor = 0.0;

	bool bCounts[MaxSnags] = {false, false, false, false};
	bool bWasCaught[MaxSnags] = {false, false, false, false};
	double LetDown[MaxSnags] = {0.0, 0.0, 0.0, 0.0};      // m it has been lowered since it was caught there
	int CaughtAt = -1;           // the snag it sits at now
	double CaughtFor = 0.0;      // s he has pulled against it

	HaulNews News[MaxNews] = {};
	std::size_t FirstNews = 0;
	std::size_t NewsWaiting = 0;
};
} // namespace TD::Rope
