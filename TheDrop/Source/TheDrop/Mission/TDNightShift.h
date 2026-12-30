// THE DROP - the night shift on the rim, by the clock: a lamp that turns, a drill that makes a noise and is quiet again, a camera that flies the wall off strip by strip. Plain logic,
// tested without the engine. Metres (x along the shelf, z up from it), seconds. Used in mission 3.2.
#pragma once

namespace TD::Mission
{
struct ShiftTimes
{
	double Turn = 40.0;              // the lamp comes back after so long
	double Sweeps = 13.0;            // and needs so long from one end of the shelf to the other
	double Beam = 7.0;               // m of the wall that it lights at once (half of that to either side)
	double Lux = 22.0;               // in the middle of it
	double Drills = 240.0;           // noise
	double Rod = 90.0;               // and none, while they change it
	double From = 0.0, To = 72.0;    // the shelf
	double Strip = 6.0;              // m: how wide a strip the camera flies off
	double Climbs = 1.6;             // m/s
	double Up = 14.0, Down = -10.0;  // so far it goes over the shelf and under it, on every strip
};

class NightShift
{
public:
	using Times = ShiftTimes;

	explicit NightShift(Times In = Times()) : T(In) {}

	void Tick(double Dt) { Clock += Dt > 0.0 ? Dt : 0.0; }
	void Set(double To) { Clock = To; }
	double GetClock() const { return Clock; }
	const Times& GetTimes() const { return T; }

	// the lamp
	bool IsLampHere() const;                         // on the shelf at all
	double GetLampAt() const;                        // where its middle is now, m along the shelf
	double GetLux(double X) const;
	double GetLampIn(double X) const;                // s until it comes there again (0: it is there)

	// the drill
	bool IsLoud() const;
	double GetLoudFor() const;                       // s until that changes
	// a stone that is heard when it lands so many seconds from now: does the noise cover it?
	bool Covers(double InSeconds) const;

	// the camera: 0 at its lowest, going up the first strip
	double GetEyeX() const;
	double GetEyeZ() const;
	bool IsEyeStopped() const { return Held > 0.0; }
	void HoldEye(double Seconds);                    // it has seen something new and looks at it
	void TickEye(double Dt);                         // its own clock: it stands still while it looks
	void SetEye(double To) { Eye = To; }

private:
	Times T;
	double Clock = 0.0, Eye = 0.0, Held = 0.0;
};
}  // namespace TD::Mission
