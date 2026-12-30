// THE DROP - how somebody walks from point to point: setting off, turning, stopping, waiting. Plain C++17, no Unreal headers (tested offline).
#pragma once

#include <cstddef>
#include <cstdint>

namespace TD::Cast
{
// Centimetres and degrees. Yaw 0 looks along +X, 90 along +Y.
struct WalkPoint
{
	double X = 0.0;
	double Y = 0.0;
	double Wait = 0.0;           // seconds he stands there; 0: he walks past without stopping
	bool bFace = false;          // while he stands there he turns to FaceYaw
	double FaceYaw = 0.0;
};

struct WalkPose
{
	double X = 0.0;
	double Y = 0.0;
	double Yaw = 0.0;            // -180 to 180
	double Speed = 0.0;          // cm/s along Yaw, 0 or more
	double TurnSpeed = 0.0;      // degrees per second, positive to the left (yaw grows)
	double Phase = 0.0;          // of the walking animation, 0 to just under 1: at 0 the left foot comes down, at 0.5 the right one
	int Next = 0;                // the point he is going to or stands at
	bool bStanding = true;
	bool bDone = false;          // he has reached the last point of a path that does not loop
};

class Walk
{
public:
	static constexpr int MostPoints = 16;

	// The length of a whole cycle (two steps) at that speed, in centimetres.
	static double CycleCm(double Speed);

	// Copies the points. False, and nothing changes: Points is null, Count is not 1 to 16, or a coordinate is not finite.
	bool SetPath(const WalkPoint* Points, int Count, bool bLoop);

	// Puts him somewhere, standing still. He goes on from there to the point that is next.
	void Place(double X, double Y, double Yaw);

	void SetPace(double CmPerSecond);      // 40 to 200, at first 120
	void Halt();                           // he stops where he is, and stands until Go
	void Go();
	bool IsHalted() const;

	void Tick(double Dt);
	WalkPose Get() const;

private:
	void Step();
	void MoveFeet(double Turned);
	void Arrive();

	WalkPoint Way[MostPoints];
	WalkPose Now;
	double Pace = 120.0;
	double Rest = 0.0;           // s not stepped through yet
	double Waited = 0.0;
	int Points = 0;
	bool bLoops = false;
	bool bHalted = false;
	bool bWaits = false;
};
} // namespace TD::Cast
