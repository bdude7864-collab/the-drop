// THE DROP - can they see him? What light falls on him, how much of it he gives back, how far away the eye is, and whether he moves. Plain logic (no engine types), tested without the
// engine. Metres, seconds, lux, candela. Used in mission 3.2.
#pragma once

namespace TD::Mission
{
// What there is to be seen.
struct Sight
{
	double Lux = 0.0;            // their light, where he is
	double OwnCandela = 0.0;     // his own lamp, as strong as it is towards the one who looks
	double Strips = 0.0;         // 0 to 1: how much of his reflecting tape is still bare
	double WhiteHat = 0.0;       // 0 to 1: how much of a white helmet the mud has left
	double Moves = 0.0;          // m/s
	double Covered = 0.0;        // 0 to 1: behind something
	bool bAgainstLight = false;  // he stands before something bright
};

// Who looks.
struct Looker
{
	double Away = 100.0;         // m
	double Off = 0.0;            // degrees from the middle of what he looks at
	double Wide = 30.0;          // degrees to either side
	double Haze = 0.004;         // per metre: rain and dust in the light
	bool bMachine = false;       // compares two pictures: finds what has changed and what flashes, and nothing else
};

double GivesBack(const Sight& S);                                // cd towards the lamp that lights him: cloth, helmet, strips, his own lamp
double Plain(const Sight& S, const Looker& L);                   // 1: just so that somebody notices after a second and a half; 0: never

// It adds up, and goes again.
class Suspicion
{
public:
	void Tick(double Dt, double HowPlain);
	double Get() const { return Now; }                           // 0 to 1
	bool IsSeen() const { return bSeen; }
	void Forget() { Now = 0.0; bSeen = false; }

	static constexpr double Takes = 1.5;                         // s at 1.0
	static constexpr double Fades = 6.0;                         // s from 1 back to nothing

private:
	double Now = 0.0;
	bool bSeen = false;
};
}  // namespace TD::Mission
