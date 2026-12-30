// Tests for mission 2.4 "Old Low Bank": what can be read by which light, chalk strokes, what they can prove, and the mission's steps and lines.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

#include "../Source/TheDrop/Mission/TDEvidence.h"
#include "../Source/TheDrop/Mission/TDMission24.h"
#include "../Source/TheDrop/Mission/TDRelief.h"
#include "../Source/TheDrop/Mission/TDTally.h"

using namespace TD::Mission;
using namespace TD::Mission::LowBank;
using Evidence::Item;
using Evidence::Worth;
using Relief::Why;

namespace
{
int Failed = 0;
constexpr double Dt = 1.0 / 60.0;

void Report(const char* Name, bool bOk)
{
	std::printf("%s %s\n", bOk ? "[PASS]" : "[FAIL]", Name);
	if (!bOk) { ++Failed; }
}

// The world: every spoken line takes 2 s.
struct Run
{
	Mission M;
	Input In;
	Evidence::Set Has;
	std::vector<Cue> All;
	std::vector<double> When;
	double Speaks = 0.0, Now = 0.0;

	explicit Run(const Packs& P = Packs()) : M(P) { In.Has = &Has; }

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
			}
		}
	}
	void Shoot(Item Of, Why How = Why::Fine)
	{
		++In.Shots;
		In.Of = Of;
		In.Last = How;
		if (How == Why::Fine) { Has.Give(Of, M.Gives()); }
	}
	int Said(const std::string& Text) const
	{
		return static_cast<int>(std::count_if(All.begin(), All.end(), [&](const Cue& C) { return C.Text == Text; }));
	}
	int Count(CueKind K) const
	{
		return static_cast<int>(std::count_if(All.begin(), All.end(), [&](const Cue& C) { return C.Kind == K; }));
	}
	double At(const std::string& Text) const
	{
		for (size_t I = 0; I < All.size(); ++I) { if (All[I].Text == Text) { return When[I]; } }
		return -1.0;
	}
	double Nth(CueKind K, int N) const
	{
		for (size_t I = 0; I < All.size(); ++I) { if (All[I].Kind == K && --N < 0) { return When[I]; } }
		return -1.0;
	}
	// all of it, up to that step, as somebody would who does everything right
	void To(Step S)
	{
		if (S > Step::Air) { For(12.0); In.Along = 25.0; For(5.0); In.Off = Boards; For(1.0); }
		if (S > Step::Down) { In.bOnSteps = true; For(12.0); In.bOnSteps = false; In.bInYard = true; For(1.0); }
		if (S > Step::Yard) { For(16.0); }
		if (S > Step::Papers)
		{
			In.bDoor = true;
			In.Where = Room::Office;
			For(8.0);
			Shoot(Item::Pages); For(8.0);
			In.bTurned = true;
			Shoot(Item::Last); For(10.0);
			In.bHeadLamp = false;
			In.bLantern = true;
			Shoot(Item::Pressed); For(16.0);
			In.Where = Room::Lamps;
			For(10.0);
			In.Strokes = Empty; ++In.Counts;
			For(9.0);
			Shoot(Item::Tallies);
			For(1.0);
			In.Where = Room::Outside;
			For(4.0);
		}
		if (S > Step::Chapel) { In.Where = Room::Chapel; For(14.0); Shoot(Item::Names); For(24.0); }
	}
};

void TestRelief()
{
	using namespace Relief;
	const Light Front{75.0, 60.0, 6.0}, Side{40.0, 60.0, 95.0}, Low{12.0, 60.0, 130.0}, Shelf{48.0, 60.0, 80.0};
	Report("light: wet paper from straight above is a picture of the lamp", Read(Kind::Ink, {Front}) == Why::Glare);
	Report("light: from the side one can read it", Read(Kind::Ink, {Side}) == Why::Fine);
	Report("light: and with the lantern beside it as well, though the lamp shines on it", Read(Kind::Ink, {Side, Low}) == Why::Fine);
	Report("light: pressed writing is not there by the head lamp, straight or slanting", Read(Kind::Pressed, {Front}) == Why::Flat && Read(Kind::Pressed, {Side}) == Why::Flat);
	Report("light: it is there by a lantern that stands low", Read(Kind::Pressed, {Low}) == Why::Fine);
	Report("light: and gone again when the head lamp goes on", Read(Kind::Pressed, {Low, Front}) == Why::Flat && Read(Kind::Pressed, {Low, Side}) == Why::Flat);
	Report("light: from the shelf it is too high", Read(Kind::Pressed, {Shelf}) == Why::Flat);
	Report("light: none at all is dark", Read(Kind::Ink, {}) == Why::Dark && Read(Kind::Pressed, {{12.0, 0.5, 90.0}}) == Why::Dark);
	Report("light: from under the edge of the table nothing arrives", Falls({{-8.0, 100.0, 90.0}}) == 0.0 && Read(Kind::Ink, {{-8.0, 100.0, 90.0}}) == Why::Dark);
	double Was = 2.0;
	bool bFalls = true;
	for (double E = 2.0; E < 90.0; E += 2.0) { const double C = Contrast({{E, 50.0, 90.0}}); bFalls = bFalls && C <= Was + 1e-9 && C >= 0.0 && C <= 1.0; Was = C; }
	Report("light: the lower it stands, the more there is to see", bFalls && Contrast({{4.0, 50.0, 90.0}}) == 1.0);
	Report("light: between 8 and 20 degrees pressed writing can be read, at 25 no more", Read(Kind::Pressed, {{8.0, 60.0, 90.0}}) == Why::Fine && Read(Kind::Pressed, {{20.0, 60.0, 90.0}}) == Why::Fine && Read(Kind::Pressed, {{25.0, 60.0, 90.0}}) == Why::Flat);
	Report("light: a glimmer from the front does not spoil it", Read(Kind::Pressed, {Low, {80.0, 2.0, 90.0}}) == Why::Fine);
	Report("hold: a hand that breathes is still, one that turns away is not", Hold{3.0, 5.0}.IsStill() && !Hold{12.0, 2.0}.IsStill() && !Hold{1.0, 30.0}.IsStill());
}

void TestTally()
{
	using Tally::Chalk;
	Chalk C;
	for (int I = 0; I < 19; ++I) { C.Add(); }
	Report("chalk: nineteen are three fives and four", C.Get() == 19 && C.Fives() == 3);
	bool bApart = true, bAcross = true;
	for (int I = 1; I < 60; ++I)
	{
		const Tally::Stroke A = Chalk::Place(I - 1), B = Chalk::Place(I);
		if (I % 5 != 4 && I % 5 != 0) { bApart = bApart && B.X - A.X > 1.2 && B.X - A.X < 3.2; }
		if (I % 5 == 4) { bAcross = bAcross && B.Lean > 50.0; }
		else { bAcross = bAcross && std::abs(B.Lean) < 6.0; }
	}
	Report("chalk: four side by side, the fifth across them", bApart && bAcross);
	Report("chalk: after thirty a new row", Chalk::Place(30).Z < Chalk::Place(29).Z - 8.0 && Chalk::Place(30).X < 5.0);
	for (int I = 0; I < 100; ++I) { C.Add(); }
	Report("chalk: the wall is full at sixty, and it rubs out", C.Get() == 60 && (C.Rub(), C.Get() == 0));
}

void TestEvidence()
{
	Evidence::Set S;
	Report("evidence: nothing at first", S.Count() == 0 && !S.TheyKnew() && !S.TheyLied() && !S.HoldsUp());
	S.Give(Item::Pressed, Worth::Copied);
	S.Give(Item::Last, Worth::Photographed);
	Report("evidence: the page and what was pressed through: they knew", S.TheyKnew() && !S.TheyLied() && !S.HoldsUp());
	S.Give(Item::Tallies, Worth::Photographed);
	S.Give(Item::Names, Worth::Photographed);
	Report("evidence: a copy among them does not hold up", S.TheyLied() && !S.HoldsUp());
	S.Give(Item::Pressed, Worth::Photographed);
	S.Give(Item::Pressed, Worth::Copied);
	Report("evidence: a picture makes it hold, and nothing gets worse again", S.HoldsUp() && S.Get(Item::Pressed) == Worth::Photographed);
	const std::string Line = S.Write();
	const Evidence::Set Back = Evidence::Set::Read(Line);
	bool bSame = true;
	for (int I = 0; I < Evidence::Items; ++I) { bSame = bSame && Back.Get(static_cast<Item>(I)) == S.Get(static_cast<Item>(I)); }
	Report("evidence: written down and read again", bSame && Back.Write() == Line);
	Report("evidence: nonsense gives nothing", Evidence::Set::Read("").Count() == 0 && Evidence::Set::Read("plan;pressed=2").Count() == 0 && Evidence::Set::Read("evidence;pressed=7;names=22;last=").Count() == 0);
}

void TestWay()
{
	Run R;
	R.For(12.0);
	Report("air: they filled it in, but there is air", R.Said("M24_Priya_Filled") == 1 && R.Said("M24_Eli_Air") == 1 && R.Said("Find out where the air goes") == 1);
	R.In.Along = 24.0;
	R.For(6.0);
	Report("air: between the houses, behind boards", R.Said("M24_Eli_Ginnel") == 1 && R.Said("Put the bar behind the boards") == 1);
	R.In.Off = 2;
	R.For(3.0);
	Report("air: two of three are not enough", R.M.GetStep() == Step::Air);
	R.In.Off = 3;
	R.For(0.1);
	Report("air: the third", R.M.GetStep() == Step::Down);
	R.In.bOnSteps = true;
	R.For(14.0);
	Report("down: the ginnel, the timber, and the steps", R.Said("M24_Priya_Ginnel") == 1 && R.Said("M24_Eli_Timber") == 1 && R.Said("M24_Priya_Steps") == 1 && R.At("M24_Eli_Timber") < R.At("M24_Priya_Steps"));
	R.In.bOnSteps = false;
	R.In.bInYard = true;
	R.For(16.0);
	Report("yard: a pit, and what is printed about it", R.Said("M24_Priya_Yard") == 1 && R.Said("M24_Eli_Pit") == 1 && R.Said("M24_Joyce_Print") == 1 && R.Said("M24_Priya_Print") == 1 && R.M.GetStep() == Step::Papers);
	R.For(4.0);
	Report("yard: two places to look at", R.Said("Look at the pit office and the lamp room") == 1);
	Packs P;
	P.bRelay = false;
	Run Q(P);
	Q.To(Step::Papers);
	Report("yard: without the relay nothing from upstairs, and no answer to it", Q.Count(CueKind::Radio) == 0 && Q.Said("M24_Priya_Print") == 0 && Q.M.GetStep() == Step::Papers);
	Run H;
	H.To(Step::Yard);
	H.In.Where = Room::Lamps;
	H.For(0.2);
	Report("yard: whoever walks straight on is not held up", H.M.GetStep() == Step::Papers);
}

void TestPapers()
{
	Run R;
	R.To(Step::Papers);
	R.In.bDoor = true;
	R.For(4.0);
	R.In.Where = Room::Office;
	R.For(8.0);
	Report("office: the door, and not with the fingers", R.Said("M24_Eli_Door") == 1 && R.Said("M24_Priya_Touch") == 1 && R.Said("Photograph the report. Hold still") == 1);
	R.Shoot(Item::Pages, Why::Glare);
	R.For(4.0);
	R.Shoot(Item::Pages, Why::Glare);
	R.For(4.0);
	R.Shoot(Item::Pages, Why::Shaken);
	R.For(4.0);
	Report("office: what was wrong with a picture is said once", R.Said("M24_Priya_Glare") == 1 && R.Said("M24_Priya_Moved") == 1 && !R.Has.Is(Item::Pages) && R.Said("M24_Priya_Page2") == 0);
	R.Shoot(Item::Pages);
	R.For(8.0);
	Report("office: a stone took above four seconds, theirs took two", R.Said("M24_Priya_Page2") == 1 && R.Said("M24_Eli_Four") == 1 && R.Said("Turn the page") == 1);
	R.In.bTurned = true;
	R.For(3.0);
	Report("office: the last page", R.Said("Photograph the last page") == 1);
	R.Shoot(Item::Last);
	R.For(12.0);
	Report("office: one is gone, and he leaned on it when he wrote", R.Said("M24_Priya_Page3") == 1 && R.Said("M24_Eli_Cut") == 1 && R.Said("M24_Priya_Leaned") == 1);
	R.Shoot(Item::Pressed, Why::Flat);
	R.For(4.0);
	Report("office: blank, and nobody says why yet", R.Said("M24_Priya_Blank") == 1 && R.Said("M24_Priya_LampOff") == 0);
	R.Shoot(Item::Pressed, Why::Flat);
	R.For(4.0);
	Report("office: the second time: without the head lamp", R.Said("M24_Priya_LampOff") == 1 && R.Said("M24_Priya_Lower") == 0);
	R.In.bHeadLamp = false;
	R.Shoot(Item::Pressed, Why::Flat);
	R.For(4.0);
	Report("office: and lower", R.Said("M24_Priya_Lower") == 1 && R.Said("Head lamp off, lantern down beside the desk pad") == 1);
	R.Shoot(Item::Pressed);
	R.For(18.0);
	Report("office: what was on the page that is gone", R.Said("M24_Priya_Read1") == 1 && R.Said("M24_Priya_Read2") == 1 && R.Said("M24_Eli_Knew") == 1 && R.Said("M24_Priya_Knew") == 1 && R.M.GetStep() == Step::Papers);
	R.For(4.0);
	Report("office: there is one more place", R.Said("There is a lamp room across the yard") == 1);
	R.Shoot(Item::Plan);
	R.For(8.0);
	Report("office: the plan, for whoever looks at the wall", R.Said("M24_Priya_Plan") == 1 && R.Said("M24_Eli_Plan") == 1);
	R.In.Where = Room::Lamps;
	R.For(14.0);
	Report("lamp room: what a tally is", R.Said("M24_Priya_Tally") == 1 && R.Said("M24_Priya_Count") == 1 && R.Said("Chalk a stroke for every empty hook") == 1);
	R.In.Strokes = 3;
	R.For(3.0);
	Report("lamp room: when he has them all", R.Said("Put the chalk down when you have them all") == 1);
	R.In.Strokes = 18;
	++R.In.Counts;
	R.For(4.0);
	Report("lamp room: eighteen: count again", R.Said("M24_Priya_Wrong") == 1 && !R.M.IsCounted() && R.M.GetStep() == Step::Papers);
	R.In.Strokes = 19;
	++R.In.Counts;
	R.For(12.0);
	Report("lamp room: nineteen, and now a picture of it", R.Said("M24_Priya_Right") == 1 && R.Said("M24_Eli_Disused") == 1 && R.M.IsCounted() && R.Said("Photograph the board") == 1 && R.M.GetStep() == Step::Papers);
	R.Shoot(Item::Tallies);
	R.For(2.0);
	Report("lamp room: that was all of it", R.M.GetStep() == Step::Chapel);

	Run W;
	W.To(Step::Papers);
	W.In.Where = Room::Lamps;
	W.For(12.0);
	W.In.Strokes = 7;
	++W.In.Counts;
	W.For(5.0);
	++W.In.Counts;
	W.For(8.0);
	Report("lamp room: twice wrong, and she says the number", W.Said("M24_Priya_Mine") == 1 && W.M.IsCounted() && W.Said("M24_Priya_Right") == 0);
	Report("lamp room first: the office is still to come", W.M.GetStep() == Step::Papers);

	Packs P;
	P.bCamera = false;
	Run N(P);
	N.To(Step::Papers);
	N.In.bDoor = true;
	N.In.Where = Room::Office;
	N.For(8.0);
	Report("no camera: she writes, and it takes longer and is worth less", N.Said("M24_Priya_NoCamera") == 1 && N.Said("M24_Priya_Touch") == 0 && N.M.Gives() == Worth::Copied && N.M.Takes() > 3.0);
	Packs L;
	L.bRelay = false;
	Run D(L);
	D.To(Step::Chapel);
	Report("no relay: she cannot know the day it came down, only the day they were told", D.Said("M24_Priya_Ninth") == 1 && D.Said("M24_Priya_Knew") == 0);
}

void TestChapel()
{
	Run R;
	R.To(Step::Chapel);
	Report("chapel: what is left", R.M.GetStep() == Step::Chapel && R.Said("M24_Eli_Left") == 1);
	R.In.Where = Room::Chapel;
	R.In.bHeadLamp = true;
	R.For(16.0);
	Report("chapel: cut out of the rock, and something on the rail", R.Said("M24_Eli_Chapel") == 1 && R.Said("M24_Priya_Chapel") == 1 && R.Said("M24_Priya_Rail") == 1 && R.Said("Look at the rail") == 1);
	R.Shoot(Item::Names, Why::Flat);
	R.For(4.0);
	Report("chapel: by now he knows how: nobody tells him again what was said at the desk", R.M.GetStep() == Step::Chapel);
	R.In.bHeadLamp = false;
	R.Shoot(Item::Names);
	R.For(26.0);
	Report("chapel: nineteen names, one is fourteen", R.Said("M24_Priya_Webb") == 1 && R.Said("M24_Eli_Webb") == 1 && R.Said("M24_Priya_Nineteen") == 1 && R.Said("M24_Priya_Candles") == 1 && R.M.GetStep() == Step::Camp);
}

void TestCamp()
{
	Run R;
	R.To(Step::Camp);
	R.For(12.0);
	Report("camp: they stop here", R.M.GetStep() == Step::Camp && R.Said("M24_Eli_Camp") == 1 && R.Said("M24_Eli_Roof") == 1 && R.Said("Set up the camp") == 1 && !R.M.MayPlay());
	R.In.Parts = CampParts;
	R.For(6.0);
	Report("camp: does it still", R.Said("M24_Priya_Harmonium") == 1 && R.M.MayPlay());
	for (int I = 1; I <= Notes; ++I) { R.In.Keys = I; R.For(1.5); }
	Report("camp: three notes, a key that says nothing, and silence", R.Count(CueKind::Knock) == 0);
	R.For(8.0);
	const double A = R.Nth(CueKind::Knock, 0), B = R.Nth(CueKind::Knock, 1), C = R.Nth(CueKind::Knock, 2);
	Report("camp: something counts to three", R.Count(CueKind::Knock) == Knocks && std::abs((B - A) - (C - B)) < 0.05 && B - A > 0.8 && B - A < 1.6);
	Report("camp: nobody spoke in between", R.At("M24_Priya_Timber") > C);
	R.For(14.0);
	Report("camp: timber does not count to three", R.Said("M24_Eli_Three") == 1 && R.M.GetStep() == Step::Done && R.Count(CueKind::Done) == 1);
}

void TestGoTo()
{
	bool bNames = true;
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I) { bNames = bNames && StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Report("goto: every step has its name", bNames && StepFromName("nonsense") == Step::Done);
	Run R;
	R.M.GoTo(Step::Camp);
	R.In.Parts = CampParts;
	R.For(20.0);
	R.In.Keys = Notes;
	R.For(20.0);
	Report("goto: from the camp to the end", R.M.GetStep() == Step::Done);
	Run Q;
	Q.M.GoTo(Step::Papers);
	Q.In.Where = Room::Office;
	Q.In.bDoor = true;
	Q.For(8.0);
	Report("goto: into the papers, nothing from before is said", Q.Said("M24_Priya_Filled") == 0 && Q.Said("M24_Joyce_Print") == 0 && Q.Said("M24_Priya_Touch") == 1);
}
}  // namespace

int main()
{
	TestRelief();
	TestTally();
	TestEvidence();
	TestWay();
	TestPapers();
	TestChapel();
	TestCamp();
	TestGoTo();
	std::printf("mission 2.4: %s\n", Failed == 0 ? "all passed" : "FAILED");
	return Failed == 0 ? 0 : 1;
}
