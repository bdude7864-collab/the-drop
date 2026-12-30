// THE DROP - see TDFollower.h. Written by Qwen 3.8 27b to our header and rules on Dec 23, 2026; tests: unreal/RopeTests/test_follower.cpp.
#include "TDFollower.h"

#include <algorithm>
#include <cmath>
#include <limits>

namespace TD::Mission
{
namespace
{
double FollowDist(const FollowSpot& a, const FollowSpot& b)
{
	const double dx = b.X - a.X;
	const double dy = b.Y - a.Y;
	return std::hypot(dx, dy);
}

double FollowLength(const FollowSpot& place, const std::vector<FollowSpot>& trail, const FollowSpot& player)
{
	double total = 0.0;
	if (trail.empty())
	{
		return FollowDist(place, player);
	}
	total += FollowDist(place, trail.front());
	for (std::size_t i = 0; i + 1 < trail.size(); ++i)
	{
		total += FollowDist(trail[i], trail[i + 1]);
	}
	total += FollowDist(trail.back(), player);
	return total;
}

FollowSpot FollowAhead(const FollowSpot& place, const std::vector<FollowSpot>& trail, const FollowSpot& player, double d)
{
	if (d <= 0.0)
	{
		return place;
	}
	if (trail.empty())
	{
		const double seg = FollowDist(place, player);
		if (seg <= d)
		{
			return player;
		}
		const double t = d / seg;
		return FollowSpot{ place.X + (player.X - place.X) * t, place.Y + (player.Y - place.Y) * t };
	}
	double remaining = d;
	FollowSpot prev = place;
	for (const FollowSpot& mark : trail)
	{
		const double seg = FollowDist(prev, mark);
		if (seg <= remaining)
		{
			remaining -= seg;
			prev = mark;
		}
		else
		{
			const double t = remaining / seg;
			return FollowSpot{ prev.X + (mark.X - prev.X) * t, prev.Y + (mark.Y - prev.Y) * t };
		}
	}
	const double seg = FollowDist(prev, player);
	if (seg <= remaining)
	{
		return player;
	}
	const double t = remaining / seg;
	return FollowSpot{ prev.X + (player.X - prev.X) * t, prev.Y + (player.Y - prev.Y) * t };
}

double FollowWade(double depth)
{
	if (depth < 0.0)
	{
		depth = 0.0;
	}
	if (depth <= 20.0)
	{
		return 1.0;
	}
	if (depth <= 50.0)
	{
		return 1.0 + (0.72 - 1.0) * (depth - 20.0) / (50.0 - 20.0);
	}
	if (depth <= 100.0)
	{
		return 0.72 + (0.42 - 0.72) * (depth - 50.0) / (100.0 - 50.0);
	}
	if (depth <= 130.0)
	{
		return 0.42 + (0.32 - 0.42) * (depth - 100.0) / (130.0 - 100.0);
	}
	return 0.32;
}

FollowSpot FollowGo(FollowSpot cur, std::vector<FollowSpot>& trail, const FollowSpot& player, double distance)
{
	double rem = distance;
	if (rem <= 0.0)
	{
		return cur;
	}

	while (!trail.empty() && rem > 0.0)
	{
		const FollowSpot& next = trail.front();
		const double seg = FollowDist(cur, next);
		if (seg <= rem)
		{
			rem -= seg;
			cur = next;
			trail.erase(trail.begin());
		}
		else
		{
			const double t = rem / seg;
			cur = FollowSpot{ cur.X + (next.X - cur.X) * t, cur.Y + (next.Y - cur.Y) * t };
			rem = 0.0;
		}
	}

	if (rem > 0.0)
	{
		const double seg = FollowDist(cur, player);
		if (seg <= rem)
		{
			cur = player;
			rem = 0.0;
		}
		else
		{
			const double t = rem / seg;
			cur = FollowSpot{ cur.X + (player.X - cur.X) * t, cur.Y + (player.Y - cur.Y) * t };
			rem = 0.0;
		}
	}

	return cur;
}
} // namespace

void Follower::Begin(const FollowSpot& Him, const FollowSpot& Player)
{
	place_ = Him;
	player_ = Player;
	lastMark_ = Him;
	trail_.clear();
	state_ = FollowState::Standing;
	lastSpeed_ = 0.0;
	callClock_ = 0.0;
	nextCallAt_ = 4.0;
	pendingCalls_ = 0;
	pendingRefusal_ = false;
}

void Follower::Tick(double Dt, const FollowSpot& Player, const std::function<double(const FollowSpot&)>& Depth)
{
	double safeDt = Dt;
	if (!std::isfinite(safeDt) || safeDt < 0.0)
	{
		safeDt = 0.0;
	}
	if (safeDt > 0.25)
	{
		safeDt = 0.25;
	}

	if (safeDt == 0.0)
	{
		lastSpeed_ = 0.0;
		return;
	}

	player_ = Player;

	if (trail_.empty())
	{
		lastMark_ = place_;
	}

	if (FollowDist(Player, lastMark_) >= 20.0)
	{
		trail_.push_back(Player);
		lastMark_ = Player;
	}

	auto depthAt = [&](const FollowSpot& p) -> double
	{
		if (Depth)
		{
			return Depth(p);
		}
		return 0.0;
	};

	if (state_ == FollowState::Refusing)
	{
		const double straight = FollowDist(place_, player_);
		if (straight <= 120.0)
		{
			trail_.clear();
			lastMark_ = place_;
			state_ = FollowState::Standing;
			lastSpeed_ = 0.0;
			Call(safeDt);
			return;
		}

		const FollowSpot ahead = FollowAhead(place_, trail_, player_, 40.0);
		if (depthAt(ahead) <= 125.0)
		{
			state_ = FollowState::Walking;
		}
		else
		{
			lastSpeed_ = 0.0;
			Call(safeDt);
			return;
		}
	}

	double behind = FollowLength(place_, trail_, player_);

	if (state_ == FollowState::Standing)
	{
		if (behind > 130.0)
		{
			state_ = FollowState::Walking;
		}
	}
	else if (state_ == FollowState::Walking)
	{
		if (behind <= 90.0)
		{
			state_ = FollowState::Standing;
		}
	}

	if (state_ == FollowState::Walking)
	{
		const FollowSpot ahead = FollowAhead(place_, trail_, player_, 40.0);
		if (depthAt(ahead) > 125.0)
		{
			state_ = FollowState::Refusing;
			pendingRefusal_ = true;
			lastSpeed_ = 0.0;
			Call(safeDt);
			return;
		}

		const double currentDepth = depthAt(place_);
		const double wade = FollowWade(currentDepth);
		const double hurry = (behind > 250.0) ? 1.25 : 1.0;
		const double speed = 95.0 * wade * hurry;
		const double requested = speed * safeDt;
		const double maxDist = behind - 90.0;

		double moved = 0.0;
		if (maxDist > 0.0)
		{
			moved = std::min(requested, maxDist);
			place_ = FollowGo(place_, trail_, player_, moved);
			if (trail_.empty())
			{
				lastMark_ = place_;
			}
			if (requested >= maxDist)
			{
				state_ = FollowState::Standing;
			}
		}

		lastSpeed_ = moved / safeDt;
		Call(safeDt);
		return;
	}

	lastSpeed_ = 0.0;
	Call(safeDt);
}

// The clock that runs while the player is too far away.
void Follower::Call(double safeDt)
{
	if (FollowDist(place_, player_) <= 600.0)
	{
		callClock_ = 0.0;
		nextCallAt_ = 4.0;
		return;
	}
	callClock_ += safeDt;
	while (callClock_ >= nextCallAt_)
	{
		++pendingCalls_;
		nextCallAt_ += 12.0;
	}
}

FollowSpot Follower::GetPlace() const
{
	return place_;
}

double Follower::GetSpeed() const
{
	return lastSpeed_;
}

FollowState Follower::GetState() const
{
	return state_;
}

double Follower::GetBehind() const
{
	return FollowLength(place_, trail_, player_);
}

std::size_t Follower::GetMarks() const
{
	return trail_.size();
}

bool Follower::TakeRefusal()
{
	if (pendingRefusal_)
	{
		pendingRefusal_ = false;
		return true;
	}
	return false;
}

bool Follower::TakeCall()
{
	if (pendingCalls_ > 0)
	{
		--pendingCalls_;
		return true;
	}
	return false;
}
} // namespace TD::Mission
