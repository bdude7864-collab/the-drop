// THE DROP - a cord that a drone has laid over something high up, and the pull that shows what it is worth before anybody hangs on it. No engine types: tested in RopeTests/test_pilot.cpp.
// Used in mission 3.5.
#pragma once

namespace TD::Cord
{
enum class Hold { None, Flake, Ledge, Eye };                         // lies loose, slopes, is a hole through the rock
enum class CordState
{
	Bag,        // still under the drone
	Flies,
	Lies,       // over it; nobody has pulled yet
	Creaks,     // it moves
	Falls,      // the flake is on its way down
	Slid,       // the cord has come off
	Holds       // it has held all of him for long enough
};

class Pilot
{
public:
	bool Send(Hold To, double FlightS);                              // not while it flies, not over something that is gone, not once it holds
	void Tick(double Dt, double PullKn);                             // PullKn: what he puts on the cord now
	CordState GetState() const { return State; }
	Hold GetOver() const { return Over; }
	bool IsGone(Hold H) const { return H == Hold::Flake && bFlakeGone; }
	double GetProof() const { return Proof; }                        // 0 to 1: how far the test has come
	double GetFallen() const { return Fallen; }                      // s since the flake let go
	int GetWrong() const { return Wrong; }

private:
	CordState State = CordState::Bag;
	Hold Over = Hold::None;
	double Left = 0.0, Proof = 0.0, Fallen = 0.0;
	int Wrong = 0;
	bool bFlakeGone = false;
};

double FallTime(double HeightM);                                     // s
bool IsUnder(double AsideM, double SizeM);                           // whether what comes down there hits him
}  // namespace TD::Cord
