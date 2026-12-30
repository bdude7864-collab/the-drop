// THE DROP - a man at the lower end of a long rope that is taken in from above, as plain logic (no engine types). The rope is a spring: the first metres only make it longer, then he leaves the
// floor, and from there on he bounces. Whoever pulls always at the same place of his bounce makes it grow.
#pragma once

namespace TD::Yoyo
{
struct Setup
{
	double Kg = 104.0;            // he and everything on him, 20 to 300
	double Rope = 140.0;          // m from the pulley to the floor he stands on, 5 to 300
	double EA = 26000.0;          // N: a 9 mm caving rope gets 3 % longer under 80 kg
	double Damping = 0.05;        // of critical: what a rope swallows of each bounce
};

enum class Feels
{
	Calm,
	Bounced,        // he says so
	Shaken          // it hurts, and what holds him groans
};

class Load
{
public:
	void Begin(const Setup& In);
	void TakeIn(double Metres);              // so much rope comes in at the top; less than nothing lets it out
	void Tick(double Dt);

	double GetTaken() const { return Taken; }
	double GetUp() const { return Up; }      // m over the floor
	double GetRope() const;                  // m of rope between the pulley and him, unstretched
	double GetStretch() const;               // m it is longer than that now
	double GetPull() const { return Pull; }  // N in it
	double GetPeriod() const;                // s for once up and down
	double GetBounce() const;                // m he goes up and down from the middle; 0 on the floor
	double GetSpeed() const { return Speed; }
	double GetToLift() const;                // m that still have to come in before he leaves the floor
	bool IsOff() const { return Up > 1e-6; }
	Feels GetFeels() const;

private:
	double Stiffness() const;

	Setup Has;
	double Taken = 0.0, Up = 0.0, Speed = 0.0, Pull = 0.0;
	double Owed = 0.0;                       // m that are on their way in: a pull is not a jump
};
}  // namespace TD::Yoyo
