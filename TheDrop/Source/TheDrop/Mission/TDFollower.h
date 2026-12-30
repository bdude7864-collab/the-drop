// THE DROP - somebody who walks behind the player, on the player's own trail. Plain C++17, no Unreal headers (tested offline).
#pragma once

#include <cstddef>
#include <cstdint>
#include <functional>
#include <vector>

namespace TD::Mission
{
struct FollowSpot
{
	double X = 0.0;      // cm
	double Y = 0.0;
};

enum class FollowState : std::uint8_t { Standing, Walking, Refusing };

class Follower
{
public:
	void Begin(const FollowSpot& Him, const FollowSpot& Player);

	// Dt in seconds. Player: where the player stands now. Depth: how deep the water is at a place, in cm (0 is dry). Depth may be empty: then it is dry everywhere.
	void Tick(double Dt, const FollowSpot& Player, const std::function<double(const FollowSpot&)>& Depth);

	FollowSpot GetPlace() const;
	double GetSpeed() const;            // cm/s he really made in the last tick
	FollowState GetState() const;
	double GetBehind() const;           // cm of trail between him and the player, after the last tick
	std::size_t GetMarks() const;       // marks of the trail that are still in front of him
	bool TakeRefusal();                 // true once each time he has begun to refuse
	bool TakeCall();                    // true once for each time he has called after the player

private:
	void Call(double safeDt);

	FollowSpot place_{};
	FollowSpot player_{};
	FollowSpot lastMark_{};
	std::vector<FollowSpot> trail_;
	FollowState state_ = FollowState::Standing;
	double lastSpeed_ = 0.0;
	double callClock_ = 0.0;
	double nextCallAt_ = 4.0;
	std::size_t pendingCalls_ = 0;
	bool pendingRefusal_ = false;
};
} // namespace TD::Mission
