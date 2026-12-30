// THE DROP - somebody else's survey: small numbered tags on the rock, each with a dot of the stuff that road signs are made of. Plain C++17 (tested offline).
// Such a dot sends light back to where it came from. The lamp sits a hand's breadth over his eyes: from far away he looks almost along its beam, and the dot is by far the
// brightest thing in the cave; from close by it is a bit of tin. That is how one finds the next one: not by going up to things, but by turning round slowly.
#pragma once

namespace TD::Mission
{
double DotReturns(double ObservationDegrees, double EntranceDegrees);     // candela for each lux and square metre
// How bright the dot looks to him, cd/m2: Candela is what the lamp sends that way, LampOverEye in metres
double DotShine(double Metres, double LampOverEye, double Candela, double EntranceDegrees);
double RockShine(double Metres, double Candela, double Albedo = 0.35);    // the rock beside it, in the same light

// He has found one when it has shone long enough where he looks.
class StationFinder
{
public:
	// Next: the number after the last one he stands at. Ratio: dot over rock, 0 if something is in the way. Off: degrees from the middle of his view.
	bool Tick(double Dt, double Ratio, double Off);
	void Reset() { Seen = 0.0; bFound = false; }
	bool IsFound() const { return bFound; }

private:
	double Seen = 0.0;
	bool bFound = false;
};
}  // namespace TD::Mission
