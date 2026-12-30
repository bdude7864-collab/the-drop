// THE DROP - the head lamp: white to see by, red to hide by, off. Plain C++17, no Unreal headers (tested offline).
//
// Glims hunt white light and can't see red (design doc: Glims), so the lamp is how you see and how they find you.
// It runs on the scavenged lamp cells: a cell lasts about 15 minutes on white, two hours on red. Below 15 % the beam
// browns out, sagging and stuttering, and at empty it dies. Swapping a cell takes your hands for a few seconds.
#pragma once

#include <cstdint>

namespace TD::Gear
{
enum class LampMode : std::uint8_t
{
	Off,
	White,
	Red
};

struct LampSpec
{
	double WhiteLumens = 450.0;            // a caving lamp on its middle setting
	double RedLumens = 22.0;               // dim and short: enough to find your feet
	double CellSecondsWhite = 15.0 * 60.0;
	double CellSecondsRed = 120.0 * 60.0;
	double LowFraction = 0.15;             // the brown-out starts here
	double LowestOutput = 0.25;            // what's left of the beam just before it dies
	double SwapSeconds = 4.0;
};

class Lamp
{
public:
	LampSpec Spec;

	// Off -> White -> Red -> Off. A dead cell can still be switched, it just gives nothing.
	LampMode Cycle();
	void SetMode(LampMode M) { Mode = M; }
	LampMode GetMode() const { return Mode; }

	// Drains the cell for Dt seconds at the current mode.
	void Tick(double Dt);

	// Light out now, in lumens. Time (seconds, any clock) drives the stutter of a browning-out cell.
	double Lumens(double Time) const;
	// 0..1 of the beam's full strength right now (before the stutter).
	double Strength() const;

	double GetCharge() const { return Charge; }     // 0..1
	bool IsDead() const { return Charge <= 0.0; }
	bool IsLow() const { return Charge < Spec.LowFraction; }
	// Seconds left at the current mode (or white, when off).
	double SecondsLeft() const;
	// A fresh cell.
	void Recharge() { Charge = 1.0; }
	// Not more than so much of it is left, whatever there was.
	void RunDownTo(double C) { if (C < Charge) { Charge = C < 0.0 ? 0.0 : C; } }
	// Light a Glim can see: any white light at all.
	bool IsVisibleToGlims() const { return Mode == LampMode::White && !IsDead(); }

private:
	LampMode Mode = LampMode::Off;
	double Charge = 1.0;
};
} // namespace TD::Gear
