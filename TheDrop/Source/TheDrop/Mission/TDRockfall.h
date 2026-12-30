// THE DROP - stones that come down a wall: a pause, pebbles, a warning, then the stones. Plain C++17, no Unreal headers (tested offline).
#pragma once

#include <cstddef>
#include <cstdint>

namespace TD::Mission
{
enum class RockSize : std::uint8_t { Pebbles, Small, Medium, Large };

struct RockfallSetup
{
	int Lanes = 5;               // 3 to 9
	double Quiet = 24.0;         // s at least between two falls at Unrest 0
	double Busy = 9.0;           // the same at Unrest 1
	double Warning = 1.6;        // s at least between the first pebbles and the first stone
	std::uint32_t Seed = 1;
};

struct RockfallInput
{
	double Unrest = 0.35;        // 0 to 1
	int Lane = -1;               // the one he is in, -1: he is not on this wall
	bool bSheltered = false;
	bool bHold = false;          // nothing new may begin: somebody speaks, or he has just been hit
};

struct RockfallDrop
{
	RockSize Size = RockSize::Pebbles;
	int Lane = 0;
	double Off = 0.0;            // -0.5 to 0.5 of a lane, from its middle
};

class Rockfall
{
public:
	Rockfall();

	void Begin(const RockfallSetup& Setup);
	void Tick(double Dt, const RockfallInput& Input);
	void Force(RockSize Size, int Lane);      // the mission wants one: the pebbles at once, the stone after the warning
	bool TakeDrop(RockfallDrop& Out);         // the oldest of what has begun to fall and has not been told yet
	bool IsWarning() const;                   // pebbles have come and the first stone has not
	bool IsFalling() const;                   // a fall is under way: from its pebbles to its last stone
	double GetDanger(int Lane) const;         // 0 to 1

private:
	static constexpr int MaxLanes = 9;
	static constexpr std::size_t MaxDrops = 16;

	double Next();
	void Step(const RockfallInput& In);
	void BeginFall(const RockfallInput& In, int HisLane);
	void DropStone(int HisLane);
	void Put(RockSize InSize, int InLane, double InOff);
	void MarkDanger(int InLane);
	int Beside(int From, bool bLeft) const;

	RockfallSetup Has;
	std::uint32_t X = 1;
	double Rest = 0.0;
	double Paused = 0.0;         // the pause clock
	double Free = 2.0;           // s since nobody held the stones back
	double Share = 0.0;          // R: how much longer than it must be this pause is
	double Danger[MaxLanes] = {};
	RockfallDrop Drops[MaxDrops];
	std::size_t First = 0;
	std::size_t Waiting = 0;
	// the fall under way
	bool bFalling = false;
	int FallLane = 0;
	RockSize Main = RockSize::Small;
	int Stones = 0;
	int Fallen = 0;
	double Time = 0.0;
	double NextAt = 0.0;
};
} // namespace TD::Mission
