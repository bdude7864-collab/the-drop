// THE DROP - the camera of a cutscene: shots with a path, something to look at, a lens and an unsteady hand. Plain C++17, no Unreal headers
// (tested offline).
#pragma once

#include <cstddef>
#include <cstdint>

namespace TD::Scene
{
// Centimetres on Unreal's axes: X ahead, Y to the right, Z up.
struct Vec
{
	double X = 0.0;
	double Y = 0.0;
	double Z = 0.0;
};

// Where the camera is at one moment of a shot.
struct ShotKey
{
	double Time = 0.0;      // seconds from the beginning of the shot
	Vec At;
	Vec LookAt;
	double Fov = 60.0;      // degrees, across the picture
	double Roll = 0.0;      // degrees, clockwise
};

struct ShotSpec
{
	double Seconds = 4.0;   // how long the shot lasts
	double Hand = 0.0;      // 0 a tripod, 1 a camera held by hand
	double FadeIn = 0.0;    // seconds from black at the beginning
	double FadeOut = 0.0;   // seconds to black at the end
	uint32_t Seed = 1;      // each hand is unsteady in its own way
};

struct CameraPose
{
	Vec At;
	double Yaw = 0.0;       // degrees, -180 to 180: 0 looks along X, 90 along Y
	double Pitch = 0.0;     // degrees, -90 to 90, up is positive
	double Roll = 0.0;
	double Fov = 60.0;
	double Black = 0.0;     // 0 the picture is clear, 1 it is black
	int Shot = -1;          // which shot it is, -1 when nothing plays
	bool bCut = false;      // true in the first tick of every shot
};

class Shots
{
public:
	static constexpr std::size_t MaxShots = 32;
	static constexpr std::size_t MaxKeys = 16;      // in one shot

	// Adds a shot at the end. False, and nothing is changed, if it cannot be used (rule 1).
	bool Add(const ShotSpec& Spec, const ShotKey* Keys, std::size_t NumKeys);
	void Clear();
	std::size_t Num() const;
	double GetSeconds() const;      // all shots together

	void Play(double FromSeconds = 0.0);
	void Stop();
	bool IsPlaying() const;
	void Tick(double Dt);
	const CameraPose& Get() const { return Pose; }

	// A heavy blow or a falling building shakes the picture: Strength 0 to 1, dying away over Seconds.
	void Jolt(double Strength, double Seconds);

	// The pose at a time of the cutscene, without jolts, without changing anything.
	CameraPose At(double Seconds) const;

private:
	struct Take
	{
		ShotSpec Spec;
		ShotKey Keys[MaxKeys];
		std::size_t NumKeys = 0;
		double Begin = 0.0;           // of the cutscene
		double Phase[6][3] = {};      // of the hand's waves
	};

	struct Blow
	{
		double Strength = 0.0;
		double Seconds = 0.0;
		double Age = -1.0;            // below 0: this place is free
		double Size() const;
	};

	std::size_t Which(double Seconds) const;
	CameraPose Look(const Take& Shot, double Time) const;
	void Aim(const Take& Shot, double Time, std::size_t Key, double& Yaw, double& Pitch) const;
	void Shake(CameraPose& Out) const;
	void EndBlows();

	Take Takes[MaxShots];
	std::size_t Count = 0;
	double Total = 0.0;
	double Now = 0.0;
	bool bPlaying = false;
	Blow Blows[4];
	CameraPose Pose;
};
} // namespace TD::Scene
