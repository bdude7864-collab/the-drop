// Offline tests of mission 2.2: a place for a camp and what is wrong with it, three numbers that need the dark, and what the packs change.
#include "../Source/TheDrop/Mission/TDCampSite.h"
#include "../Source/TheDrop/Mission/TDMission22.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace TD::Mission::Below;
namespace Camp = TD::Mission::Camp;

namespace
{
int Passed = 0, Failed = 0;

void Report(const char* What, bool bOk, const std::string& Note = "")
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", What, Note.c_str());
	(bOk ? Passed : Failed)++;
}

constexpr double Dt = 1.0 / 60.0;

const Camp::Site Awning{"under the awning", 0.8, -1.0, 2, 0.0};
const Camp::Site Shelter{"behind the bus shelter", 0.0, 9.0, 1, 0.0};
const Camp::Site Terrace{"the end of the terrace", 0.0, -1.0, 2, 0.5};

Packs Full()
{
	Packs P;
	P.bGasMeter = P.bStove = P.bDryClothes = P.bTarpaulin = P.bBags = P.bCamera = P.bRelay = true;
	return P;
}

// The world: every spoken line takes 2 s.
struct Run
{
	Mission M;
	Input In;
	std::vector<Cue> All;
	double Speaks = 0.0;

	explicit Run(const Packs& P = Full()) : M(P) {}

	void For(double Seconds)
	{
		for (double S = 0.0; S < Seconds; S += Dt)
		{
			In.bSpoken = Speaks > 0.0;
			Speaks -= Dt;
			for (const Cue& C : M.Tick(Dt, In))
			{
				All.push_back(C);
				if (C.Kind == CueKind::Radio || C.Kind == CueKind::Say) { Speaks = 2.0; }
			}
		}
	}
	int Count(CueKind K) const
	{
		return static_cast<int>(std::count_if(All.begin(), All.end(), [K](const Cue& C) { return C.Kind == K; }));
	}
	int Said(const std::string& Line) const
	{
		return static_cast<int>(std::count_if(All.begin(), All.end(), [&Line](const Cue& C) { return C.Text == Line; }));
	}
	double Last(CueKind K) const
	{
		double Out = -1.0;
		for (const Cue& C : All) { if (C.Kind == K) { Out = C.Number; } }
		return Out;
	}
	bool Is(Step S) const { return M.GetStep() == S; }
	void Skip(Step S) { for (const Cue& C : M.GoTo(S)) { All.push_back(C); } }

	void Hold(int Station, double Seconds, bool bLamp = false)
	{
		In.Holds = Station;
		In.bLamp = bLamp;
		For(Seconds);
		In.Holds = -1;
		In.bLamp = true;
	}
	void Put(int At, const Camp::Site* S)
	{
		In.BagAt = At;
		In.Site = S;
	}
};

void Sites()
{
	using F = Camp::Fault;
	Report("site: a wall behind it, nothing above it, two ways out", Camp::WillDo(Terrace) && Camp::Judge(Terrace).empty());
	Report("site: half a cornice", Camp::Judge(Awning) == std::vector<F>{F::Overhead});
	Report("site: water comes before the way out", (Camp::Judge(Shelter) == std::vector<F>{F::Water, F::Trap}));
	Camp::Site All{"", 0.9, 0.0, 0, 8.0};
	Report("site: everything at once, the gravest first", (Camp::Judge(All) == std::vector<F>{F::Overhead, F::Water, F::Trap, F::Wind}));
	Report("site: a line right at the floor is a line", !Camp::WillDo({"", 0.0, 0.0, 2, 0.0}));
	Report("site: where one sees it", Camp::WhereToSee(F::Overhead) == Camp::Look::Up && Camp::WhereToSee(F::Water) == Camp::Look::Floor
		&& Camp::WhereToSee(F::Trap) == Camp::Look::Back && Camp::WhereToSee(F::Wind) == Camp::Look::Nowhere);

	Camp::Waiting W(7.0, 16.0);
	int First = 0, Second = 0;
	double At1 = 0.0, At2 = 0.0;
	W.PutDown(Awning);
	for (double S = 0.0; S < 60.0; S += Dt)
	{
		const int Sign = W.Tick(Dt);
		if (Sign == 1) { ++First; At1 = S; }
		if (Sign == 2) { ++Second; At2 = S; }
	}
	Report("waiting: a sign, and one that nobody misses, each once", First == 1 && Second == 1 && std::fabs(At1 - 7.0) < 0.1 && std::fabs(At2 - 16.0) < 0.1);
	W.PickUp();
	Report("waiting: whoever picks it up hears no more", W.Tick(100.0) == 0 && !W.IsDown());
	W.PutDown(Awning);
	Report("waiting: and it begins again when he puts it down again", W.Tick(7.5) == 1);
	W.PutDown(Terrace);
	int Any = 0;
	for (double S = 0.0; S < 60.0; S += Dt) { Any += W.Tick(Dt); }
	Report("waiting: a good place says nothing", Any == 0 && W.GetFor() > 59.0);
	Report("waiting: no time and nonsense do nothing", W.Tick(0.0) == 0 && W.Tick(-3.0) == 0 && W.Tick(std::nan("")) == 0 && std::isfinite(W.GetFor()));
}

void Down()
{
	Run R;
	R.For(30.0);
	Report("hang: he hangs until he is down", R.Is(Step::Hang) && R.Said("M22_Moss_Down") == 1 && R.Said("M22_Eli_No") == 1);
	R.In.bFeet = true;
	R.For(3.0);
	Report("hang: on his feet, and still on the rope", R.Is(Step::Hang) && R.Said("Unclip with X") == 1);
	R.In.bDown = true;
	R.For(20.0);
	Report("street: nobody says anything before she is down", R.Is(Step::Street) && R.Said("M22_Priya_Milk") == 0);
	R.In.bHerDown = true;
	R.For(5.0);
	Report("street: nor for a while after", R.Said("M22_Priya_Milk") == 0 && R.Is(Step::Street));
	R.For(20.0);
	Report("street: then the milk, and how it fell", R.Said("M22_Priya_Milk") == 1 && R.Said("M22_Eli_Milk") == 1 && R.Said("M22_Priya_Lift") == 1 && R.Is(Step::Survey));
	Report("street: no help text there", R.Said("Down to the street") >= 1 && std::none_of(R.All.begin(), R.All.end(), [](const Cue& C) { return C.Kind == CueKind::Prompt && C.Text.empty(); }));

	Run Quick;
	Quick.In.bDown = true;
	Quick.For(1.0);
	Report("hang: whoever is quicker than the lines does not hear them down there", Quick.Is(Step::Street) && Quick.Said("M22_Moss_Down") == 0);
	Quick.For(30.0);
	Report("hang: not later either", Quick.Said("M22_Moss_Down") == 0 && Quick.Said("M22_Eli_No") == 0);
}

void Survey()
{
	Run R;
	R.Skip(Step::Survey);
	R.For(6.0);
	Report("survey: she says what she needs", R.Said("M22_Priya_Staff") == 1);
	R.Hold(0, 6.0, true);
	Report("survey: with the lamp on there is no number, and she asks for the dark", R.M.Readings() == 0 && R.Said("M22_Priya_Lamp") == 1);
	R.Hold(0, 30.0, true);
	Report("survey: now and then, not all the time", R.Said("M22_Priya_Lamp") >= 2 && R.Said("M22_Priya_Lamp") <= 4);
	R.Hold(0, 5.0);
	Report("survey: half the time is half a number", R.M.Readings() == 0 && R.M.GetReading() > 0.4 && R.M.GetReading() < 0.6);
	R.For(8.0);
	Report("survey: it goes when he goes", R.M.GetReading() < 0.01);
	R.For(20.0);
	const int Moved = R.Said("M22_Priya_Moved");
	R.Hold(0, 10.5);
	R.For(6.0);
	Report("survey: ten seconds of dark, one number", R.M.HasReading(Station::Lamp) && R.Count(CueKind::Reading) == 1 && R.Said("M22_Priya_Read1") == 1);
	Report("survey: 'you moved' at most once for it", Moved <= 1);
	Report("survey: at the first place nothing is heard", R.Count(CueKind::Heard) == 0);
	R.Hold(0, 20.0);
	Report("survey: the same place again gives nothing more", R.M.Readings() == 1 && R.Count(CueKind::Reading) == 1);
	R.Hold(2, 11.0);
	R.For(12.0);
	Report("survey: at the second something stops dripping, and they talk about it", R.Count(CueKind::Heard) == 1 && R.Last(CueKind::Heard) == 1.0 && R.Said("M22_Priya_Drip") == 1 && R.Said("M22_Eli_Drip") == 1);
	Report("survey: at the crack the meter has a number", R.Said("M22_Priya_Gas") == 1 && R.Said("M22_Eli_Smell") == 0);
	Report("survey: still two of three", R.Is(Step::Survey));
	R.Hold(1, 11.0);
	R.For(20.0);
	Report("survey: at the third they both hear it, and neither says so", R.Count(CueKind::Heard) == 2 && R.Last(CueKind::Heard) == 2.0 && R.Said("M22_Priya_Drip") == 1 && R.Said("M22_Priya_Light") == 1);
	Report("survey: that was the last", R.Is(Step::Place));

	Run Two;
	Two.Skip(Step::Survey);
	Two.For(6.0);
	Two.Hold(0, 6.0);
	Two.Hold(1, 6.0);
	Report("survey: half a number here and half there is none", Two.M.Readings() == 0);

	Packs Bare;
	Run Poor(Bare);
	Poor.Skip(Step::Survey);
	Poor.For(6.0);
	Poor.Hold(2, 11.0);
	Poor.For(10.0);
	Report("survey: without the meter he smells it", Poor.Said("M22_Eli_Smell") == 1 && Poor.Said("M22_Priya_Smell") == 1 && Poor.Said("M22_Priya_Gas") == 0);
}

void Place()
{
	Run R;
	R.Skip(Step::Place);
	R.For(12.0);
	Report("place: he knows what to ask of one", R.Said("M22_Eli_Place") == 1 && R.Said("Find a place for the night. Look up, at the floor, and back") == 1);
	R.Put(0, &Awning);
	R.For(9.0);
	Report("place: the first sign", R.Count(CueKind::Sign) == 1 && R.Last(CueKind::Sign) == 1.0 && R.Said("M22_Priya_Grit") == 1 && R.Is(Step::Place));
	R.For(12.0);
	Report("place: and then nobody can miss it", R.Count(CueKind::Sign) == 2 && R.Said("M22_Eli_Not") == 1 && R.Is(Step::Place));
	R.For(8.0);
	Report("place: and what to do about it", R.Said("Pick the bag up again: not here") == 1);
	R.Put(-1, nullptr);
	R.For(5.0);
	Report("place: they have moved once", R.M.GetMoved() == 1);
	R.Put(1, &Shelter);
	R.For(9.0);
	Report("place: wet boots", R.Said("M22_Priya_Wet") == 1);
	R.Put(2, &Terrace);
	R.For(3.0);
	Report("place: straight to the next one is a move too, and a good one needs a moment", R.M.GetMoved() == 2 && R.Is(Step::Place));
	R.For(6.0);
	Report("place: here", R.Is(Step::Camp) && R.Said("M22_Eli_Here") <= 1);
	R.For(60.0);
	Report("place: said once", R.Said("M22_Eli_Here") == 1);
}

void Set()
{
	Run R;
	R.Skip(Step::Camp);
	R.For(40.0);
	Report("camp: it waits for what is in the packs", R.Is(Step::Camp) && R.Said("Set up the camp") >= 1);
	Report("camp: nothing is missed that they have", R.Said("M22_Eli_NoTarp") == 0 && R.Said("M22_Priya_Cold") == 0 && R.Said("M22_Eli_NoRadio") == 0);
	R.In.bSetUp[0] = R.In.bSetUp[1] = R.In.bSetUp[2] = true;
	R.For(20.0);
	Report("camp: tea", R.Said("M22_Priya_Tea") == 1 && R.M.IsWarm(R.In) && R.Is(Step::Camp));
	R.In.bSetUp[3] = true;
	R.For(8.0);
	Report("camp: Moss hears them breathing, and Joyce has the pictures", R.Said("M22_Moss_Hear") == 1 && R.Said("M22_Joyce_Pictures") == 1);
	Report("camp: a while in it before anything else", R.Is(Step::Camp));
	R.For(20.0);
	Report("lights: then two white lights", R.Is(Step::Lights) && R.Count(CueKind::WhiteLights) == 1 && R.Said("M22_Priya_Lights") == 1);
	R.For(30.0);
	Report("lights: they wait for him to look", R.Is(Step::Lights) && R.Count(CueKind::Shade) == 0);
	R.In.bSeen = true;
	R.For(3.0);
	Report("lights: her hand over the lamp", R.Count(CueKind::Shade) == 1);
	R.For(30.0);
	Report("lights: three, and nobody that Moss knows of", R.Said("M22_Eli_Count") == 1 && R.Said("M22_Priya_Who") == 1 && R.Said("M22_Moss_Nobody") == 1 && R.Is(Step::Done));
	Report("done: they sleep", R.Count(CueKind::Done) == 1 && R.Last(CueKind::Done) == 1.0);

	Packs With = Full();
	With.bMoss = true;
	Run J(With);
	J.Skip(Step::Camp);
	for (bool& One : J.In.bSetUp) { One = true; }
	J.In.bSeen = true;
	J.For(90.0);
	Report("moss came along: Joyce has the radio", J.Said("M22_Joyce_Hear") == 1 && J.Said("M22_Moss_Hear") == 0 && J.Said("M22_Joyce_Nobody") == 1 && J.Is(Step::Done));

	Packs Bare;
	Run P(Bare);
	P.Skip(Step::Camp);
	P.In.bSeen = true;
	P.For(120.0);
	Report("bare: nothing to set up, everything missed aloud", P.Said("M22_Eli_NoTarp") == 1 && P.Said("M22_Priya_Cold") == 1 && P.Said("M22_Eli_NoRadio") == 1);
	Report("bare: no word over the radio", P.Count(CueKind::Radio) == 0 && P.Said("M22_Eli_NotOurs") == 1);
	Report("bare: one of them sits up", P.Is(Step::Done) && P.Last(CueKind::Done) == 0.0 && !P.M.CanSleep());
	Report("bare: what they do not have cannot stand", !P.M.Needs(Part::Stove) && !P.M.IsWarm(P.In));
}

void Found()
{
	Run R;
	R.Skip(Step::Survey);
	R.For(6.0);
	R.In.Found = 1;
	R.For(8.0);
	Report("found: a name in it", R.Said("M22_Eli_Found") == 1 && R.Said("M22_Priya_Found") == 1);
	R.In.Found = 3;
	R.For(8.0);
	Report("found: not said again", R.Said("M22_Eli_Found") == 1);
	Run None;
	None.Skip(Step::Survey);
	None.Hold(0, 11.0); None.For(8.0);
	None.Hold(1, 11.0); None.For(12.0);
	None.Hold(2, 11.0); None.For(12.0);
	Report("found: nobody has to find anything", None.Is(Step::Place) && None.Said("M22_Eli_Found") == 0);
}

void Names()
{
	bool bAll = true;
	for (int I = 0; I < static_cast<int>(Step::Done); ++I) { bAll &= StepFromName(StepName(static_cast<Step>(I))) == static_cast<Step>(I); }
	Report("names: every step by its own", bAll && StepFromName("lunch") == Step::Done);
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		Run R;
		R.Skip(static_cast<Step>(I));
		R.For(2.0);
		bAll &= R.M.GetStep() >= static_cast<Step>(I);
	}
	Report("names: one can begin anywhere", bAll);
	Run Whole;
	Whole.For(15.0);
	Whole.In.bDown = Whole.In.bHerDown = true;
	Whole.For(40.0);
	for (int I = 0; I < 3; ++I) { Whole.Hold(I, 11.0); Whole.For(14.0); }
	Whole.For(10.0);
	Whole.Put(2, &Terrace);
	Whole.For(10.0);
	for (bool& One : Whole.In.bSetUp) { One = true; }
	Whole.For(40.0);
	Whole.In.bSeen = true;
	Whole.For(40.0);
	Report("whole: from the rope to the lights", Whole.Is(Step::Done) && Whole.Count(CueKind::Done) == 1 && Whole.Count(CueKind::Reading) == 3 && Whole.M.GetMoved() == 0);
}
}  // namespace

int main()
{
	Sites();
	Down();
	Survey();
	Place();
	Set();
	Found();
	Names();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
