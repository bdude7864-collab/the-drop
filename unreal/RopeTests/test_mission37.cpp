// Mission 3.7 "The Story Breaks": TD::Mission::News37.
#include "Mission/TDMission37.h"

#include <cstdio>
#include <functional>
#include <string>
#include <vector>

using namespace TD::Mission::News37;
using TD::Story::Pair;
using TD::Story::Sentence;
using TD::Story::Sentences;
using TD::Story::Table;
using TD::Story::Thing;
using TD::Story::Verdict;

static int Passed = 0, Failed = 0;
static void Check(const char* Name, bool bGood, const char* What)
{
	std::printf("[%s] %s  %s\n", bGood ? "PASS" : "FAIL", Name, What);
	(bGood ? Passed : Failed)++;
}

struct Play
{
	Mission M;
	Input In;
	Table On;
	double SpokenFor = 0.0, T = 0.0;
	std::vector<std::string> Said;
	std::vector<CueKind> Did;

	void Take(const std::vector<Cue>& Cues)
	{
		for (const Cue& C : Cues)
		{
			Did.push_back(C.Kind);
			if (!C.Text.empty()) { Said.push_back(C.Text); }
			if (C.Kind == CueKind::Say || C.Kind == CueKind::There || C.Kind == CueKind::Tv) { SpokenFor = 2.0; }
		}
	}
	void Tick()
	{
		constexpr double Dt = 0.1;
		In.bSpoken = SpokenFor > 0.0;
		SpokenFor -= Dt;
		for (int I = 0; I < Sentences; ++I)
		{
			In.Laid[I] = On.Get(static_cast<Sentence>(I));
			In.bOpen[I] = On.CanStillStand(static_cast<Sentence>(I));
		}
		Take(M.Tick(Dt, In));
		In.bTried = false;
		In.Up = Thing::Count;
		T += Dt;
	}
	void For(double Seconds) { for (double S = 0.0; S < Seconds; S += 0.1) { Tick(); } }
	bool Until(const std::function<bool()>& bThat, double Most) { for (double S = 0.0; S < Most; S += 0.1) { if (bThat()) { return true; } Tick(); } return bThat(); }
	Verdict Lay(Sentence S, Thing A, Thing B)
	{
		In.Try.A = A;
		In.Try.B = B;
		In.Was = On.Lay(S, A, B);
		In.bTried = true;
		Tick();
		return In.Was;
	}
	bool Has(const std::string& Text) const { for (const std::string& S : Said) { if (S == Text) { return true; } } return false; }
	int Count(const std::string& Text) const { int N = 0; for (const std::string& S : Said) { N += S == Text ? 1 : 0; } return N; }
	bool Has(CueKind K) const { for (const CueKind D : Did) { if (D == K) { return true; } } return false; }
};

static void ToTable(Play& P) { P.Until([&] { return P.M.GetStep() == Step::Table; }, 120.0); }

int main()
{
	{
		Play P;
		P.For(1.0);
		Check("n_visitor", P.M.GetStep() == Step::Visitor && !P.Has(CueKind::Sheets), "she sits there first");
		Check("n_sheets", P.Until([&] { return P.M.GetStep() == Step::Table; }, 120.0) && P.Has(CueKind::Sheets) && P.Has("M37_Hana_Rule"), "three sheets and one rule");
		P.In.Up = Thing::Core;
		P.For(4.0);
		P.In.Up = Thing::Core;
		P.For(4.0);
		Check("n_of", P.Count("M37_Of_Core") == 1, "each thing is explained once, by the one who knows");
		P.In.Up = Thing::Rope;
		P.Tick();
		P.In.Up = Thing::Film;
		P.For(4.0);
		Check("n_of_last", P.Has("M37_Of_Film") && !P.Has("M37_Of_Rope"), "he took up two things quickly: the last one counts");
		P.Lay(Sentence::Hides, Thing::Rope, Thing::Film);
		P.For(4.0);
		Check("n_us", P.Has("M37_Hana_Us") && !P.Has("M37_Hana_Her"), "that's you saying so");
		P.Lay(Sentence::Drains, Thing::Notebook, Thing::Slate);
		P.For(4.0);
		Check("n_her", P.Has("M37_Hana_Her") && !P.Has("M37_Theo_Hint"), "that's her twice");
		P.Lay(Sentence::Knew, Thing::Gauge, Thing::Bolt);
		P.For(6.0);
		Check("n_same", P.Has("M37_Hana_Same") && P.Has("M37_Theo_Hint"), "both theirs, and Theo helps after three");
		P.Lay(Sentence::Drains, Thing::Core, Thing::Gauge);
		P.For(4.0);
		Check("n_first", P.Has("M37_Hana_Stands") && P.M.GetStep() == Step::Table, "the rock and their own gauge");
		P.Lay(Sentence::Knew, Thing::Core, Thing::Bolt);
		P.For(4.0);
		P.Lay(Sentence::Knew, Thing::Paper, Thing::Bolt);
		P.For(4.0);
		P.Lay(Sentence::Knew, Thing::Names, Thing::Bolt);
		P.For(8.0);
		Check("n_hint", P.Has("M37_Priya_Number") && !P.Has("M37_Priya_Rock"), "Dr Shah helps with one that does not stand yet");
		P.Lay(Sentence::Knew, Thing::Bolt, Thing::Report);
		P.For(4.0);
		P.Lay(Sentence::Hides, Thing::Paper, Thing::Rope);
		Check("n_three", P.Until([&] { return P.M.GetStep() == Step::Face; }, 20.0) && P.Has("M37_Hana_Stands3") && P.Has("M37_Hana_Loud"), "there goes the quiet life");
		P.For(3.0);
		Check("n_not_yet", !P.Has(CueKind::Faces), "they each say what it costs them, first");
		Check("n_faces", P.Until([&] { return P.Has(CueKind::Faces); }, 60.0), "then he may choose");
		P.For(6.0);
		Check("n_who", P.Has("Who says it?") && P.M.GetStep() == Step::Face, "and nobody chooses for him");
		P.In.Chosen = Face::Lena;
		Check("n_lena", P.Until([&] { return P.M.GetStep() == Step::Lamp; }, 30.0) && P.Has("M37_Lena_Me") && P.Has(CueKind::Light), "so let them");
		P.For(16.0);
		Check("n_side", P.Has("M37_Priya_Side"), "from the front nothing can be seen");
		P.In.bInLight = false;
		P.For(4.0);
		Check("n_beam", P.Has("Into the light of her camera") && P.Has("Turn the stone until the lines can be seen, and hold it there"), "and beside the beam nothing at all");
		P.In.bInLight = true;
		P.In.Seen = 2.0;
		P.For(2.0);
		Check("n_hold", P.M.GetStep() == Step::Lamp, "two seconds are not three");
		P.In.Seen = 3.1;
		Check("n_lamp", P.Until([&] { return P.M.GetStep() == Step::Stall; }, 30.0) && P.Has("M37_Hana_Six") && P.Has(CueKind::Later), "got it");
		P.For(8.0);
		Check("n_wait", !P.Has(CueKind::Tv) && P.Has("To Mr Okafor's stall"), "nothing runs before he stands there");
		P.In.bThere = true;
		Check("n_tv", P.Until([&] { return P.M.GetStep() == Step::Answer; }, 120.0) && P.Has("M37_Tv_Core") && P.Has("M37_Tv_Gauge") && P.Has("M37_Tv_Bolt") && P.Has("M37_Tv_Report") && P.Has("M37_Tv_Paper") && P.Has("M37_Tv_Rope"), "what lay there is what runs");
		Check("n_tv_not", !P.Has("M37_Tv_Film") && !P.Has("M37_Tv_Names") && !P.Has("M37_Woman_Name") && P.Has("M37_Tv_FaceLena") && !P.Has("M37_Tv_FacePriya"), "and nothing else, with the face he chose");
		Check("n_answer", P.Until([&] { return P.Has(CueKind::Done); }, 120.0) && P.Has(CueKind::Live) && P.Has(CueKind::Lamps) && P.Has("M37_Carrick_Five"), "five days");
		std::printf("   the whole of it by script: %.0f s\n", P.T);
	}
	{
		Play P;
		ToTable(P);
		P.Lay(Sentence::Hides, Thing::Names, Thing::Film);
		P.For(3.0);
		P.Lay(Sentence::Drains, Thing::Core, Thing::Notebook);
		P.For(3.0);
		P.Lay(Sentence::Knew, Thing::Gauge, Thing::Report);
		P.Until([&] { return P.Has(CueKind::Faces); }, 90.0);
		P.In.Chosen = Face::Eli;
		P.Until([&] { return P.M.GetStep() == Step::Lamp; }, 30.0);
		P.In.Seen = 4.0;
		P.In.bThere = true;
		Check("n_names", P.Until([&] { return P.M.GetStep() == Step::Answer; }, 200.0) && P.Has("M37_Woman_Name") && P.Has("M37_Tv_FaceEli"), "somebody at the stall knows one of the names");
		Check("n_no_hint", !P.Has("M37_Theo_Hint"), "nobody helps somebody who needs no help");
	}
	{
		bool bAll = true, bThere = true;
		for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
		{
			const Step S = static_cast<Step>(I);
			bAll &= StepFromName(StepName(S)) == S;
			Play P;
			P.Take(P.M.GoTo(S));
			P.On.Lay(Sentence::Drains, Thing::Core, Thing::Gauge);
			P.On.Lay(Sentence::Knew, Thing::Bolt, Thing::Report);
			P.On.Lay(Sentence::Hides, Thing::Paper, Thing::Rope);
			P.In.Chosen = Face::Ruiz;
			P.In.Seen = 5.0;
			P.In.bThere = true;
			bThere &= P.Until([&] { return P.Has(CueKind::Done); }, 400.0);
		}
		Check("n_goto", bAll && bThere, "from every step to the end");
		Play Q;
		Q.Take(Q.M.GoTo(Step::Table));
		Q.In.Up = Thing::Names;
		Q.For(3.0);
		Check("n_goto_of", Q.Has("M37_Of_Names") && Q.Has(CueKind::Sheets), "begun at the table, everything on it can still be explained");
	}
	std::printf("mission 3.7: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
