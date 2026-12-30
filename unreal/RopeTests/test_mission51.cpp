// Mission 5.1 "First Official Line": TD::Mission::First51, played with the real pupil.
#include "Mission/TDMission51.h"

#include <cstdio>
#include <functional>
#include <string>
#include <vector>

using namespace TD::Mission::First51;
using namespace TD::Pupil;

static int Passed = 0, Failed = 0;
static void Check(const char* Name, bool bGood, const char* What)
{
	std::printf("[%s] %s  %s\n", bGood ? "PASS" : "FAIL", Name, What);
	(bGood ? Passed : Failed)++;
}

constexpr double Dt = 0.05;

// Somebody who plays it: with better or worse ears, and with or without an eye for red.
struct Play
{
	Mission M;
	Input In;
	Belay B;
	Watch W;
	Climber C;
	bool bMoves = false, bClimbs = false, bTight = false;
	double SpokenFor = 0.0, T = 0.0, Hears = 0.0;
	std::vector<std::string> Said;
	std::vector<CueKind> Did;

	explicit Play(unsigned Seed = 1) : B(Seed), W(Seed) {}

	void Take(const std::vector<Cue>& Cues)
	{
		for (const Cue& X : Cues)
		{
			Did.push_back(X.Kind);
			if (!X.Text.empty()) { Said.push_back(X.Text); }
			if (X.Kind == CueKind::Say || X.Kind == CueKind::Radio || X.Kind == CueKind::There) { SpokenFor = 1.6; }
			if (X.Kind == CueKind::Goes) { B.Begin(); }
			if (X.Kind == CueKind::Again) { B.Again(); }
			if (X.Kind == CueKind::Moves) { bMoves = true; }
			if (X.Kind == CueKind::Climbs) { bClimbs = true; }
			if (X.Kind == CueKind::Light) { C.Begin(); }
			if (X.Kind == CueKind::Back) { C.Begin(26.0); }
		}
	}

	// The world goes on by a moment. Hold: what his hands and his lamp do.
	void Tick(const Hold& H = Hold())
	{
		In.bSpoken = SpokenFor > 0.0;
		SpokenFor -= Dt;
		T += Dt;
		B.Tick(Dt, H);
		In.Does = B.GetDoes();
		In.Runs = B.GetRuns();
		In.bHelps = H.bBeside || H.bWord;
		In.News = News::None;
		if (bMoves)
		{
			In.Act = W.GetAct();
			In.News = W.Tick(Dt);
			if (In.News == News::Begins) { In.Act = W.GetAct(); }
		}
		const double Gains = bClimbs && !C.IsClose() ? 0.35 * Dt : 0.0;
		In.Up += Gains;
		C.Tick(Dt, In.bWhite, Gains);
		In.bClimbing = C.IsClimbing();
		In.bClose = C.IsClose();
		In.bLost = C.IsLost();
		In.bTouched = C.HasTouched();
		Take(M.Tick(Dt, In));
	}

	void For(double S) { for (double K = 0.0; K < S; K += Dt) { Tick(); } }
	bool Until(const std::function<bool()>& Yes, double AtMost)
	{
		for (double S = 0.0; S < AtMost; S += Dt)
		{
			if (Yes()) { return true; }
			Tick();
		}
		return Yes();
	}
	bool Reaches(Step S, double AtMost) { return Until([this, S] { return M.GetStep() == S; }, AtMost); }

	// The player says stop. What comes of it is said in the same moment.
	void Stops()
	{
		In.Act = W.GetAct();
		In.News = W.Stop();
		Take(M.Tick(0.0, In));
	}

	// He holds the rope as somebody does who listens, and helps when nothing goes any more.
	bool Holds(double Reacts, bool bLamp, bool bTalks, double AtMost)
	{
		for (double S = 0.0; S < AtMost && M.GetStep() == Step::Come; S += Dt)
		{
			Hears = B.GetSpeed() > 1.7 ? Hears + Dt : 0.0;
			if (Hears > Reacts) { bTight = true; }
			if (bTight && B.GetSpeed() <= 0.0) { bTight = false; }
			Hold H;
			H.bTight = bTight;
			const bool bFrozen = B.GetDoes() == Does::Frozen;
			H.bBeside = bFrozen && bLamp;
			H.bWord = bFrozen && bTalks;
			if (H.bWord && static_cast<int>(S / Dt) % 120 == 0) { ++In.Words; }
			Tick(H);
		}
		return M.GetStep() > Step::Come;
	}

	bool Has(const char* Text) const { return Count(Text) > 0; }
	int Count(const char* Text) const
	{
		int N = 0;
		for (const std::string& S : Said) { N += S == Text ? 1 : 0; }
		return N;
	}
	bool Did_(CueKind K) const
	{
		for (const CueKind D : Did) { if (D == K) { return true; } }
		return false;
	}
	int Where(const char* Text) const
	{
		for (std::size_t I = 0; I < Said.size(); ++I) { if (Said[I] == Text) { return static_cast<int>(I); } }
		return -1;
	}
};

static void AtTheEdge()
{
	Check("m_names", StepFromName("change") == Step::Change && std::string(StepName(Step::Lip)) == "lip" && StepFromName("nonsense") == Step::Done, "steps have names");
	Play P;
	Check("m_meet", P.Reaches(Step::Check, 60.0) && P.Has("M51_Lena_Form") && P.Has("M51_Callum_Book2") && P.Has("M51_Theo_Check"), "the form, the whole book, and: check him");
	P.In.Fault = 3;
	P.For(4.0);
	Check("m_told", P.Has("Look him over: legs, waist, chest, helmet, descender"), "what there is to look at");
	P.In.bSeen[0] = P.In.bSeen[1] = P.In.bSeen[2] = P.In.bSeen[4] = true;
	P.For(14.0);
	P.In.bReady = true;
	P.Tick();
	P.In.bReady = false;
	P.For(4.0);
	Check("m_four", P.Has("M51_Theo_Four") && P.M.GetStep() == Step::Check, "ready after four: that wasn't five");
	Check("m_good_ones", P.Has("M51_Eli_Legs") && P.Has("M51_Eli_Descender") && !P.Has("M51_Eli_Helmet") && !P.Has("M51_Callum_Bad"), "what is good is good");
	P.In.bSeen[3] = true;
	P.For(9.0);
	Check("m_fault", P.Has("M51_Eli_HelmetBad") && P.Where("M51_Eli_Again") > P.Where("M51_Callum_Bad") && P.Has("Watch him do it again"), "the strap is open, and he does it himself");
	P.In.bReady = true;
	P.Tick();
	P.In.bReady = false;
	P.For(4.0);
	Check("m_not_yet", P.Has("M51_Theo_Still") && P.M.GetStep() == Step::Check, "found is not put right");
	P.In.bRight = true;
	Check("m_goes", P.Reaches(Step::Over, 40.0) && P.Where("M51_Eli_Wont") > P.Where("M51_Theo_Found"), "he can stay; I won't be looking the other way");
	bool bEach = true;
	for (const int F : {0, 1, 3, 4})
	{
		Play Q;
		Q.M.GoTo(Step::Check);
		Q.In.Fault = F;
		for (bool& S : Q.In.bSeen) { S = true; Q.For(3.0); }
		Q.In.bRight = true;
		bEach &= Q.Reaches(Step::Over, 60.0) && Q.Count("M51_Callum_Bad") == 1;
	}
	Check("m_each_fault", bEach, "whichever of the four it is");
}

static void OnTheRope()
{
	Play P(2);
	P.M.GoTo(Step::Over);
	P.For(3.0);
	Check("r_onto", P.Has("Onto the rope: [R]. Down to the shelf: hold [E]"), "he goes first");
	for (P.In.Down = 0.0; P.In.Down < 57.0; P.In.Down += 1.1 * Dt) { P.Tick(); }
	Check("r_colours", P.Has("M51_Moss_Both") && P.Has("M51_Eli_Colour2") && P.Has("M51_Lena_Water2"), "a both on the board, colours, and how high the lake stands");
	Check("r_not_yet", P.M.GetStep() == Step::Over, "he has to be off the rope");
	P.In.bOnShelf = true;
	Check("r_hold", P.Reaches(Step::Hold, 20.0), "rope free");
	P.For(12.0);
	Check("r_brake", P.Has("M51_Theo_Brake2") && P.Has("Take hold of his rope") && !P.Did_(CueKind::Goes), "nobody goes before somebody has the rope");
	P.In.bHands = true;
	Check("r_goes", P.Until([&] { return P.Did_(CueKind::Goes); }, 10.0) && P.Until([&] { return P.Has("M51_Callum_Try"); }, 20.0), "he goes three metres and wants to be stopped");
	P.For(30.0);
	Check("r_waits", P.M.GetStep() == Step::Hold && P.B.GetDoes() == Does::Tries, "and waits for it");
	Hold H;
	H.bTight = true;
	for (int I = 0; I < 30; ++I) { P.Tick(H); }
	Check("r_works", P.Reaches(Step::Come, 15.0) && P.Has("M51_Eli_Works"), "it always works");
	Check("r_down", P.Holds(0.8, true, false, 200.0) && P.M.GetStep() == Step::Shelf, "and down");
	Check("r_twice", P.Count("M51_Callum_Fast") == 1 && P.Count("M51_Callum_Fast2") == 1 && P.Where("M51_Callum_Held") > P.Where("M51_Callum_Fast") && P.Has("M51_Eli_Hot"), "twice it got away from him, and he says thank you");
	Check("r_frozen", P.Has("M51_Callum_Cant") && P.Has("M51_Callum_Going") && !P.Has("M51_Theo_Look"), "with a lamp beside him he gets over it, and nobody has to say how");
	Check("r_free", P.Where("M51_Callum_Free2") > P.Where("M51_Theo_Louder") && P.Where("M51_Theo_Louder") > P.Where("M51_Callum_Free"), "rope free, louder");
	Check("r_never_sat", !P.Has("M51_Callum_Sat"), "and never sat down hard");

	Play Q(4);
	Q.M.GoTo(Step::Come);
	Q.B.Begin();
	Q.B.SkipTo(50.0);
	Check("r_asleep", Q.Until([&] { return Q.Did_(CueKind::Again); }, 120.0) && Q.Has("M51_Theo_Again") && Q.M.GetStep() == Step::Come, "nobody listens: he sits down hard, and it is again");
	Check("r_again", Q.Holds(0.8, false, false, 260.0) && Q.Count("M51_Callum_Sat") == 1, "the second time somebody does");
	Check("r_hint", Q.Has("M51_Theo_Look") && Q.Has("M51_Theo_Say"), "whoever does not know what to do with somebody who is frozen hears it from Theo");

	Play S(6);
	S.M.GoTo(Step::Come);
	S.B.Begin();
	S.B.SkipTo(25.0);
	Check("r_words", S.Holds(0.8, false, true, 200.0) && S.Has("M51_Callum_Breakfast") && S.Has("M51_Callum_Study"), "toast, and what he studies now");
	Check("r_words_going", S.Where("M51_Callum_Going") > S.Where("M51_Callum_Study"), "what he was asked he still answers before he goes on");
	Check("r_words_order", S.Where("M51_Callum_Breakfast") > S.Where("M51_Eli_Breakfast") && S.Where("M51_Eli_Study") > S.Where("M51_Callum_Breakfast"), "a question at a time");
}

static void TheMoves()
{
	bool bAll = true, bClean = true;
	for (unsigned Seed = 1; Seed <= 40; ++Seed)
	{
		Play P(Seed);
		P.M.GoTo(Step::Change);
		for (double S = 0.0; S < 200.0 && P.M.GetStep() == Step::Change; S += Dt)
		{
			P.Tick();
			if (P.W.IsMoving() && P.W.GetAct().Wrong != Slip::None && P.W.GetShare() > 0.4) { P.Stops(); }
		}
		bAll &= P.M.GetStep() == Step::Up && P.W.GetCaught() == 2;
		bClean &= P.Has("M51_Eli_AllSix") && !P.Has("M51_Eli_Wait") && !P.Has("M51_Callum_What") && P.Did_(CueKind::Climbs);
	}
	Check("c_watched", bAll && bClean, "two stops, both right, and he is still here: forty times");

	Play P(5);
	P.M.GoTo(Step::Change);
	Check("c_asleep", P.Reaches(Step::Up, 200.0) && P.Count("M51_Eli_Wait") == 2 && P.W.GetMissed() == 2, "nobody said stop: Eli sees it too late, twice, and it goes on all the same");

	Play Q(5);
	Q.M.GoTo(Step::Change);
	Q.In.bWith = true;
	int Stops = 0;
	for (double S = 0.0; S < 200.0 && !Q.W.IsYours(); S += Dt)
	{
		Q.Tick();
		if (Q.W.IsMoving() && Q.W.GetAct().Wrong == Slip::None && Q.W.GetShare() > 0.3) { Q.Stops(); ++Stops; }
	}
	Q.For(4.0);
	Check("c_nervous", Stops == 3 && Q.Count("M51_Callum_What") == 1 && Q.Count("M51_Callum_Which2") == 1 && Q.Has("M51_Callum_Yours"), "three stops for nothing: you do it, then");
	Check("c_yours", Q.M.GetStep() == Step::Change && Q.Has("Do it for him"), "and it is his to do");
	Q.W.Done();
	Q.In.News = News::Through;
	Q.Take(Q.M.Tick(0.0, Q.In));
	Check("c_yours_done", Q.Reaches(Step::Up, 20.0) && Q.Has("M51_Callum_Watched"), "I'd have got it");
}

static void TheWayUp()
{
	Play P(3);
	P.Take(P.M.GoTo(Step::Up));
	Check("u_climbs", P.Did_(CueKind::Climbs), "he goes first");
	Check("u_talk", P.Reaches(Step::Lamp, 200.0) && P.Has("M51_Callum_Dry2") && P.Where("M51_Eli_Lamps") > P.Where("M51_Callum_Dry2"), "something always does; and lamps on");
	P.In.bWhite = true;
	Check("u_who", P.Until([&] { return P.Has("M51_Moss_Two"); }, 40.0) && P.Did_(CueKind::Light) && P.Where("M51_Callum_Who") > P.Where("M51_Eli_Two"), "two; and then who's that?");
	Check("u_coming", P.Until([&] { return P.Has("M51_Callum_Coming"); }, 20.0), "it is on our rope");
	P.In.bWhite = false;
	Check("u_stops", P.Until([&] { return P.Has("M51_Callum_Lamp"); }, 10.0) && P.Has("M51_Eli_Stopped"), "lamp out, and it stops");
	P.In.bRed = true;
	Check("u_red", P.Until([&] { return P.Has("M51_Callum_Red"); }, 10.0), "go red");
	Check("u_lost", P.Until([&] { return P.Has("M51_Callum_Loud"); }, 60.0) && !P.Did_(CueKind::Back), "it does not know where they are; don't tell it");
	P.In.bOver = true;
	Check("u_lip", P.Reaches(Step::Lip, 5.0), "over the lip");
	Check("u_two", P.Reaches(Step::Done, 60.0) && P.Where("M51_Theo_Form") > P.Where("M51_Eli_Nobody") && P.Did_(CueKind::Tugs) && P.Did_(CueKind::Done), "it says two here, three tugs, and black");
	bool bLast = false;
	for (const CueKind D : P.Did) { bLast = D == CueKind::Tugs ? true : bLast && !(D == CueKind::Say || D == CueKind::There || D == CueKind::Radio); }
	Check("u_quiet", bLast, "after the tugs nobody says a word");

	Play Q(3);
	Q.Take(Q.M.GoTo(Step::Lamp));
	Q.bClimbs = true;
	Q.In.Up = SeenAt;
	Q.In.bWhite = true;
	Check("u_white", Q.Until([&] { return Q.Did_(CueKind::Back); }, 120.0) && Q.Has("M51_Callum_Near") && Q.Has("M51_Callum_Helmet") && Q.M.GetStep() == Step::Lamp, "white all the way: it hasn't got a helmet on, and then it is black");
	Check("u_told", Q.Until([&] { return Q.Has("M51_Callum_Lamp"); }, 10.0) && Q.C.GetBelow() > 15.0, "after that he has understood it: it goes for the lamp");
	Q.In.bWhite = false;
	Q.In.bRed = true;
	Q.For(60.0);
	int Backs = 0;
	for (const CueKind D : Q.Did) { Backs += D == CueKind::Back ? 1 : 0; }
	Check("u_second", Backs == 1 && Q.Has("M51_Eli_Lost"), "and red works the second time as well");
}

// Whoever begins somewhere gets to the end from there.
static void FromEverywhere()
{
	bool bAll = true;
	for (int S = 0; S < static_cast<int>(Step::Done); ++S)
	{
		Play P(static_cast<unsigned>(S) + 11u);
		P.Take(P.M.GoTo(static_cast<Step>(S)));
		P.In.Fault = 4;
		if (static_cast<Step>(S) == Step::Come) { P.B.Begin(); P.B.SkipTo(50.0); }
		if (static_cast<Step>(S) == Step::Lamp) { P.In.Up = SeenAt; P.bClimbs = true; }
		for (double T = 0.0; T < 900.0 && P.M.GetStep() != Step::Done; T += Dt)
		{
			const Step Now = P.M.GetStep();
			Hold H;
			if (Now == Step::Check) { for (bool& B : P.In.bSeen) { B = true; } P.In.bRight = T > 8.0; }
			if (Now == Step::Over) { P.In.Down += 1.1 * Dt; P.In.bOnShelf = P.In.Down > 57.0; }
			if (Now >= Step::Hold) { P.In.bHands = true; P.In.bWith = true; }
			H.bTight = (P.B.GetDoes() == Does::Tries || P.B.GetSpeed() > 2.0) && Now <= Step::Come;
			H.bBeside = P.B.GetDoes() == Does::Frozen;
			P.In.bRed = Now >= Step::Lamp;
			P.In.bOver = P.In.Up > Wall;
			P.Tick(H);
		}
		if (P.M.GetStep() != Step::Done) { std::printf("       stuck in %s when begun at %s\n", StepName(P.M.GetStep()), StepName(static_cast<Step>(S))); }
		bAll &= P.M.GetStep() == Step::Done;
	}
	Check("e_everywhere", bAll, "from every step to the end");
}

int main()
{
	AtTheEdge();
	OnTheRope();
	TheMoves();
	TheWayUp();
	FromEverywhere();
	std::printf("mission 5.1: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
