// THE DROP - tests for Mission/TDPilot: a cord over a flake, a ledge, an eye.
#include "../Source/TheDrop/Mission/TDPilot.h"

#include <cmath>
#include <cstdio>

using namespace TD::Cord;

namespace
{
int Passed = 0, Failed = 0;
void Report(const char* Name, bool bOk, const char* What)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, What);
	++(bOk ? Passed : Failed);
}
void Run(Pilot& P, double S, double Kn) { for (double T = 0.0; T < S; T += 0.02) { P.Tick(0.02, Kn); } }
Pilot Over(Hold H) { Pilot P; (void)P.Send(H, 5.0); Run(P, 5.1, 0.0); return P; }
}

int main()
{
	Pilot P;
	Report("p_bag", P.GetState() == CordState::Bag && !P.Send(Hold::None, 1.0), "it has to be told where to");
	Report("p_flies", P.Send(Hold::Flake, 5.0) && P.GetState() == CordState::Flies && !P.Send(Hold::Eye, 5.0), "one flight at a time");
	Run(P, 4.8, 0.9);
	Run(P, 0.3, 0.0);
	Report("p_lies", P.GetState() == CordState::Lies && P.GetOver() == Hold::Flake, "then the cord lies over it, whoever pulled too early");
	Run(P, 1.0, 0.3);
	Report("p_gently", P.GetState() == CordState::Lies && P.GetProof() == 0.0, "a gentle pull shows nothing");
	Run(P, 0.8, 0.9);
	Report("p_creaks", P.GetState() == CordState::Creaks && P.GetProof() > 0.3, "with all his weight it moves");
	Run(P, 4.0, 0.0);
	Report("p_lets_go", P.GetState() == CordState::Lies && P.GetProof() == 0.0, "who lets go in time has a flake still up there");
	Run(P, 1.7, 0.9);
	Report("p_falls", P.GetState() == CordState::Falls && P.IsGone(Hold::Flake) && P.GetWrong() == 1, "who does not has it on its way");
	Report("p_busy", !P.Send(Hold::Eye, 5.0), "nothing flies while it falls");
	Run(P, 2.5, 0.0);
	Report("p_landed", P.GetState() == CordState::Slid && !P.Send(Hold::Flake, 5.0) && P.Send(Hold::Eye, 5.0), "it does not go up again, the drone does");
	Pilot L = Over(Hold::Ledge);
	Run(L, 1.3, 0.5);
	Report("p_ledge", L.GetState() == CordState::Slid && L.GetWrong() == 1 && L.Send(Hold::Ledge, 5.0), "a ledge lets the cord go, and one may be fooled twice");
	Pilot E = Over(Hold::Eye);
	Run(E, 2.0, 0.92);
	Report("p_not_yet", E.GetState() == CordState::Lies && E.GetProof() > 0.5 && E.GetProof() < 1.0, "two seconds are not three");
	Run(E, 1.2, 0.92);
	Report("p_holds", E.GetState() == CordState::Holds && E.GetWrong() == 0 && !E.Send(Hold::Ledge, 5.0), "an eye holds all of him, and that is that");
	Report("p_time", std::fabs(FallTime(21.2) - 2.08) < 0.01 && FallTime(-1.0) == 0.0, "two seconds from up there");
	Report("p_under", IsUnder(0.8, 1.1) && !IsUnder(1.4, 1.1), "a metre and forty aside is enough");
	std::printf("pilot: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
