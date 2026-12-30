// Offline tests of mission 2.3: how deep a stone says it is, what holds a rope, boards that carry only where the nails are, and the way through the road.
#include "../Source/TheDrop/Mission/TDMission23.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::Under;
namespace Fall = TD::Mission::Fall;
namespace Knock = TD::Mission::Knock;
namespace Boards = TD::Mission::Boards;

namespace
{
int Passed = 0, Failed = 0;

void Report(const char* What, bool bOk, const std::string& Note = "")
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", What, Note.c_str());
	(bOk ? Passed : Failed)++;
}

constexpr double Dt = 1.0 / 60.0;
constexpr int Post = static_cast<int>(Tie::Post), Black = static_cast<int>(Tie::Beam), Car = static_cast<int>(Tie::Car);

// The world: every spoken line takes 2 s.
struct Run
{
	Mission M;
	Input In;
	Knock::Set Ties{Things()};
	std::vector<Cue> All;
	double Speaks = 0.0, Now = 0.0;
	std::vector<double> When;

	explicit Run(const Packs& P = Packs()) : M(P) { In.Anchors = &Ties; }

	void For(double Seconds)
	{
		for (double S = 0.0; S < Seconds; S += Dt)
		{
			In.bSpoken = Speaks > 0.0;
			Speaks -= Dt;
			Now += Dt;
			for (const Cue& C : M.Tick(Dt, In))
			{
				All.push_back(C);
				When.push_back(Now);
				if (C.Kind == CueKind::Radio || C.Kind == CueKind::Say) { Speaks = 2.0; }
				if (C.Kind == CueKind::Come) { In.bHerDown = true; }
			}
		}
	}
	int Said(const std::string& Text) const
	{
		return static_cast<int>(std::count_if(All.begin(), All.end(), [&](const Cue& C) { return C.Text == Text; }));
	}
	int Count(CueKind K, double Number = -1.0) const
	{
		return static_cast<int>(std::count_if(All.begin(), All.end(), [&](const Cue& C) { return C.Kind == K && (Number < 0.0 || C.Number == Number); }));
	}
	double At(CueKind K) const
	{
		for (size_t I = 0; I < All.size(); ++I) { if (All[I].Kind == K) { return When[I]; } }
		return -1.0;
	}
	// all of it, up to that step, as somebody would who does everything right
	void To(Step S)
	{
		if (S > Step::Morning) { In.bAtCrack = true; For(20.0); }
		if (S > Step::Stone) { ++In.Stones; For(4.0); In.Rope = 1; For(16.0); }
		if (S > Step::Anchor) { Ties.Tie(Post); Ties.TryIt(Post); Ties.Tie(Car); Ties.Chock(Car); Ties.TryIt(Car); For(16.0); }
		if (S > Step::Open) { In.bClipped = true; for (int I = 0; I < Slabs; ++I) { ++In.Open; For(4.0); } For(14.0); }
		if (S > Step::Down) { In.bOnRope = true; for (double D = 0.0; D < Drop; D += 0.5) { In.Depth = D; For(0.5); if (D == 4.0) { In.bWiped = true; For(12.0); } } In.bFeet = In.bOff = true; In.bOnRope = false; For(1.0); }
		if (S > Step::Below) { In.Walked = 5.0; For(26.0); }
	}
};

void TestFall()
{
	Report("fall: 18 m are a bit under two seconds", Fall::Heard(18.0) > 1.94 && Fall::Heard(18.0) < 1.99, std::to_string(Fall::Heard(18.0)));
	bool bBack = true;
	for (double H = 0.5; H < 120.0; H += 3.7) { bBack = bBack && std::abs(Fall::Metres(Fall::Heard(H)) - H) < 1e-6; }
	Report("fall: counted back it is the same depth", bBack);
	Report("fall: nothing falls up", Fall::Heard(-3.0) == 0.0 && Fall::Metres(0.0) < 1e-9);
	Report("fall: 26 m of rope for 18 m", std::abs(Fall::RopeFor(18.0) - 26.0) < 1e-9 && std::abs(Fall::Reach(26.0) - 18.0) < 1e-9);
	Report("fall: a short rope reaches nowhere, not up", Fall::Reach(5.0) == 0.0);
}

void TestKnock()
{
	Knock::Set S(Things());
	Report("knock: iron rings, the beam thuds", S.HitIt(Post) == Knock::Answer::Rings && S.HitIt(Black) == Knock::Answer::Thuds && S.HitIt(Car) == Knock::Answer::Rings);
	Report("knock: there is a caption for each", std::string(Knock::Caption(Knock::Answer::Thuds)) == "(a dull thud)" && std::string(Knock::Caption(Knock::Answer::Hollow)) == "(hollow)");
	Report("knock: what is not tied cannot be tried", S.TryIt(Post) == Knock::Pull::Gives && S.Get(Post) == Knock::Set::State::Free);
	S.Tie(Post);
	Report("tie: one is not enough", S.TryIt(Post) == Knock::Pull::Holds && !S.IsGood());
	S.Tie(Black);
	Report("tie: nothing on the rope that he has not tried", S.Tied() == 2 && !S.IsGood());
	Report("tie: the beam gives, and it is gone", S.TryIt(Black) == Knock::Pull::Gives && S.Get(Black) == Knock::Set::State::Gone && !S.Tie(Black) && S.Tied() == 1);
	S.Tie(Car);
	Report("tie: the car comes along", S.TryIt(Car) == Knock::Pull::Rolls && !S.IsGood());
	S.Chock(Car);
	Report("tie: with a brick behind the wheel it holds", S.TryIt(Car) == Knock::Pull::Holds && S.IsGood());
	S.Untie(Post);
	Report("tie: untied is untied", !S.IsGood() && S.Get(Post) == Knock::Set::State::Free);
	Report("tie: there is no fourth thing", !S.Tie(7) && S.TryIt(-1) == Knock::Pull::Gives && !S.HasHit(9));
}

void TestBoards()
{
	Boards::Walk W;
	int Rotten = 0;
	for (int I = 0; I < 1000; ++I) { Rotten += W.IsRotten(I) ? 1 : 0; }
	Report("boards: about four of ten are rotten", Rotten > 340 && Rotten < 460, std::to_string(Rotten));
	bool bNails = true;
	for (double S = 0.0; S < 40.0; S += 0.07) { for (double Q : {-0.9, 0.0, 0.9}) { bNails = bNails && W.Carries(S, Q) && W.Carries(S, Q + 0.13); } }
	Report("boards: where the nails are they carry, all the way", bNails);
	int Run = 0, Longest = 0;
	for (int I = 0; I < 222; ++I) { Run = W.IsRotten(I) ? 0 : Run + 1; Longest = (std::max)(Longest, Run); }
	Report("boards: nobody gets far between the nails", Longest <= 14, std::to_string(Longest) + " whole boards in a row");
	double Bad = -1.0;
	for (double S = 0.09; S < 10.0 && Bad < 0.0; S += 0.18) { if (!W.Carries(S, 0.45)) { Bad = S; } }
	Report("boards: one gives", Bad > 0.0 && W.Step(Bad, 0.45) && W.GetBroken() == 1 && W.IsHole(Bad, 0.45));
	Report("boards: and gives once", !W.Step(Bad, 0.45) && W.GetBroken() == 1 && !W.Carries(Bad, 0.45));
	Report("boards: the other half of it holds together after that", !W.Step(Bad, -0.45) && W.GetBroken() == 1);
	Report("boards: the nails beside the hole still carry", W.Carries(Bad, 0.9) && W.Carries(Bad, 0.0));
	Report("boards: beside the walk there is nothing", !W.Carries(3.0, 1.3) && std::abs(W.NearestNails(0.7) - 0.9) < 1e-9 && std::abs(W.NearestNails(-3.0) + 0.9) < 1e-9);
}

void TestStone()
{
	Run R;
	R.For(3.0);
	Report("morning: he goes to the crack himself", R.M.GetStep() == Step::Morning);
	R.To(Step::Stone);
	Report("morning: then it is about the stone", R.M.GetStep() == Step::Stone && R.Said("M23_Priya_Breathes") == 1 && R.Said("M23_Priya_Stone") == 1);
	Report("stone: what to do", R.Said("Drop a stone into the crack, and count") == 1);
	const double From = R.Now;
	++R.In.Stones;
	R.For(1.0);
	Report("stone: it touches something, and has not landed", R.Count(CueKind::Touch) == 1 && R.Count(CueKind::Land) == 0);
	R.For(1.5);
	Report("stone: it lands when it lands", R.Count(CueKind::Land, 0.0) == 1 && std::abs(R.At(CueKind::Land) - From - Fall::Heard(Drop)) < 0.04);
	R.For(16.0);
	Report("stone: she has counted", R.Said("M23_Priya_Count") == 1 && R.Said("M23_Priya_Wood") == 1 && R.M.GetStep() == Step::Stone);
	Report("stone: and now a rope", R.Said("Take a rope: the drop, and seven metres for the edge") == 1);
	++R.In.Stones;
	R.For(5.0);
	Report("stone: a second one is no second talk", R.Count(CueKind::Land, 0.0) == 2 && R.Said("M23_Priya_Count") == 1);
	R.In.Rope = 1;
	R.For(3.0);
	Report("stone: with a rope it goes on", R.M.GetStep() == Step::Anchor);
	Run Early;
	Early.In.Rope = 0;
	Early.To(Step::Stone);
	Early.For(30.0);
	Report("stone: nobody goes without having listened", Early.M.GetStep() == Step::Stone);
}

void TestRopes()
{
	Mission M;
	Report("ropes: twenty is short, thirty and fifty reach", !M.Reaches(0) && M.Reaches(1) && M.Reaches(2) && !M.Reaches(-1) && !M.Reaches(3));
	Packs Cut;
	Cut.CutTo = 22.0;
	Mission After(Cut);
	Report("ropes: the one that was cut in 2.1 is short, too", !After.Reaches(1) && After.Reaches(2) && After.RopeLength(1) == 22.0);
	Run R;
	R.To(Step::Down);
	R.In.Rope = 0;
	R.In.bOnRope = true;
	R.In.Depth = 11.0;
	R.For(1.0);
	Report("ropes: over the knot he hangs well", !R.M.AtKnot(R.In));
	R.In.Depth = 12.0;
	R.For(12.0);
	Report("ropes: at the knot he says so, and knows what to do", R.M.AtKnot(R.In) && R.Said("M23_Eli_Short") == 1 && R.Said("Up again, and take a longer rope") >= 1);
	R.In.bOnRope = false;
	R.In.Depth = 0.0;
	R.For(6.0);
	Report("ropes: up again", R.Said("Take a longer rope") == 1 && R.M.GetStep() == Step::Down);
}

void TestAnchor()
{
	Run R;
	R.To(Step::Anchor);
	R.For(8.0);
	Report("anchor: two that hold", R.M.GetStep() == Step::Anchor && R.Said("Knock on what is there. Tie the rope to two things that hold") == 1);
	R.Ties.HitIt(Black);
	R.In.bBeamHit = true;
	R.For(5.0);
	Report("anchor: she hears it, too", R.Said("M23_Priya_Thud") == 1);
	R.Ties.Tie(Post);
	R.Ties.Tie(Black);
	R.For(4.0);
	Report("anchor: tied is not tried", R.Said("Lean back into it, hard, before you trust it") == 1 && R.M.GetStep() == Step::Anchor);
	R.Ties.TryIt(Black);
	R.In.bBeamGone = true;
	R.For(5.0);
	Report("anchor: the beam", R.Said("M23_Eli_Beam") == 1);
	R.Ties.TryIt(Post);
	R.Ties.Tie(Car);
	R.In.bCarRolled = R.Ties.TryIt(Car) == Knock::Pull::Rolls;
	R.For(5.0);
	Report("anchor: the car", R.Said("M23_Eli_Car") == 1);
	R.Ties.Chock(Car);
	R.Ties.TryIt(Car);
	R.For(9.0);
	Report("anchor: a brick, and that is two", R.Said("M23_Eli_Brick") == 1 && R.Said("M23_Eli_Two") == 1 && R.M.GetStep() == Step::Open);
}

void TestOpen()
{
	Run R;
	R.To(Step::Open);
	Report("open: the first slab from firm road", R.M.GetStep() == Step::Open && !R.In.bClipped && R.M.MayOpen(R.In));
	++R.In.Open;
	R.For(1.0);
	Report("open: nobody hears it land yet", R.Count(CueKind::Land) == 1);      // the stone
	R.For(12.0);
	Report("open: then they do, upstairs as well", R.Count(CueKind::Land, 1.0) == 1 && R.Said("M23_Priya_First") == 1 && R.Said("M23_Moss_Noise") == 1);
	Report("open: the next one only clipped in", !R.M.MayOpen(R.In) && R.Said("M23_Priya_Clip") == 1);
	Run Quick;
	Quick.To(Step::Open);
	++Quick.In.Open;
	Quick.For(2.5);
	Quick.In.bClipped = true;
	Quick.For(14.0);
	Report("open: whoever clips in at once is not told to", Quick.Said("M23_Priya_Clip") == 0 && Quick.Said("M23_Priya_First") == 1);
	R.In.bClipped = true;
	R.For(0.1);
	for (int I = 1; I < Slabs; ++I) { R.In.Open += R.M.MayOpen(R.In) ? 1 : 0; R.For(3.0); }
	Report("open: four of them", R.In.Open == Slabs && !R.M.MayOpen(R.In) && R.Count(CueKind::Land, 4.0) == 1);
	R.For(8.0);
	Report("open: and then down", R.M.GetStep() == Step::Down);
}

void TestDown()
{
	Run R;
	R.To(Step::Down);
	R.For(4.0);
	Report("down: over the edge", R.Said("Over the edge, and down") == 1);
	R.In.bOnRope = true;
	R.In.Depth = 2.0;
	R.For(5.0);
	Report("down: by the year", R.Said("M23_Priya_War") == 1);
	R.In.Depth = 4.1;
	R.For(4.0);
	Report("down: mud on the beam", R.Said("There is mud on the beam. Wipe it off") == 1);
	R.In.bWiped = true;
	R.For(12.0);
	Report("down: 1891", R.Said("M23_Eli_Year") == 1);
	R.In.Depth = 7.0;
	R.For(8.0);
	Report("down: nothing round him", R.Said("M23_Eli_Nothing") == 1 && R.M.GetStep() == Step::Down);
	R.In.Depth = Drop;
	R.In.bFeet = true;
	R.For(3.0);
	Report("down: he unclips", R.Said("Unclip with X") == 1 && R.M.GetStep() == Step::Down);
	R.In.bOff = true;
	R.In.bOnRope = false;
	R.For(6.0);
	Report("down: a pavement", R.M.GetStep() == Step::Below && R.Said("M23_Eli_Boards") == 1);
}

void TestBelow()
{
	Run R;
	R.To(Step::Below);
	R.For(8.0);
	Report("below: look first", R.Said("Look at the boards before you walk on them") == 1 && R.Count(CueKind::Come) == 0);
	R.In.Through = 1;
	R.For(6.0);
	Report("below: a leg, and what follows from it", R.Said("M23_Eli_Through") == 1 && R.Said("Walk where the nails are") == 1);
	R.In.Walked = 4.2;
	R.For(16.0);
	Report("below: he calls her down once he knows the way", R.Count(CueKind::Come) == 1 && R.Said("M23_Eli_Nails") == 1 && R.Said("M23_Priya_Down") == 1);
	Report("below: she does not tell him a year that he has read", R.Said("M23_Priya_Missed") == 0);
	R.For(12.0);
	Report("below: upstairs they do not believe it", R.Said("M23_Moss_Under") == 1 && R.Said("M23_Eli_Under") == 1 && R.M.GetStep() == Step::Signs);
	Run Fast;
	Fast.To(Step::Down);
	Fast.In.bOnRope = true;
	Fast.In.Depth = Drop;
	Fast.In.bFeet = Fast.In.bOff = true;
	Fast.In.Walked = 6.0;
	Fast.For(20.0);
	Report("below: whoever slid past the beam hears it from her", Fast.Said("M23_Priya_Missed") == 1 && Fast.Said("M23_Eli_Year") == 0);
}

void TestSigns()
{
	Run R;
	R.To(Step::Signs);
	R.For(8.0);
	Report("signs: first a light", R.M.GetStep() == Step::Signs && R.Said("M23_Priya_Lamp") == 1 && R.Said("Hang the lantern on the old street lamp") == 1 && R.Said("Wipe the mud off the signs") == 0);
	R.In.bLamp = true;
	R.For(6.0);
	Report("signs: then what to do", R.Said("M23_Eli_Lamp") == 1 && R.Said("Wipe the mud off the signs") == 1);
	R.In.bRead[1] = true;
	R.For(4.0);
	R.In.bRead[0] = true;
	R.For(4.0);
	Report("signs: in any order", R.Said("M23_Eli_Row") == 1 && R.Said("M23_Priya_Sign") == 1 && R.Said("M23_Joyce_Field") == 0);
	R.In.bRead[2] = true;
	R.For(9.0);
	Report("signs: on paper it is a field", R.Said("M23_Priya_NoLight") == 1 && R.Said("M23_Joyce_Field") == 1);
	R.For(10.0);
	Report("signs: that was it", R.M.GetStep() == Step::Done && R.Count(CueKind::Done) == 1);
	Packs Alone;
	Alone.bRelay = false;
	Run Q(Alone);
	Q.To(Step::Signs);
	Q.In.bRead[0] = Q.In.bRead[1] = Q.In.bRead[2] = true;
	Q.For(30.0);
	Report("signs: without the relay nobody upstairs says a word, and it ends as well", Q.Count(CueKind::Radio) == 0 && Q.Said("M23_Priya_Field") == 0 && Q.M.GetStep() == Step::Done);
}

void TestGoTo()
{
	bool bNames = true;
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Report("goto: every step has its name", bNames && StepFromName("nonsense") == Step::Done);
	Run R;
	R.M.GoTo(Step::Down);
	R.In.Rope = 1;
	R.In.bClipped = true;
	R.In.Open = Slabs;
	R.For(4.0);
	Report("goto: what lies before it is told", R.M.GetStep() == Step::Down && R.Count(CueKind::Land) == 0 && R.Said("M23_Priya_First") == 0);
	Run All;
	All.To(Step::Done);
	All.In.bRead[0] = All.In.bRead[1] = All.In.bRead[2] = true;
	All.For(30.0);
	Report("all of it, from the crack to the signs", All.M.GetStep() == Step::Done);
	bool bTwice = false;
	for (const Cue& C : All.All) { bTwice = bTwice || ((C.Kind == CueKind::Say || C.Kind == CueKind::Radio) && All.Said(C.Text) > 1); }
	Report("all of it: nobody says anything twice", !bTwice);
}
}  // namespace

int main()
{
	TestFall();
	TestKnock();
	TestBoards();
	TestStone();
	TestRopes();
	TestAnchor();
	TestOpen();
	TestDown();
	TestBelow();
	TestSigns();
	TestGoTo();
	std::printf("mission23: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
