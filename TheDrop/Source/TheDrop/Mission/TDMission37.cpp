// THE DROP - mission 3.7 "The Story Breaks", see the header.
#include "TDMission37.h"

#include <algorithm>
#include <cctype>

namespace TD::Mission::News37
{
namespace
{
using TD::Story::Hand;
using TD::Story::Sentence;
using TD::Story::Thing;
using TD::Story::Verdict;

const char* const Names37[] = {"visitor", "table", "face", "lamp", "stall", "answer", "done"};
const char* const Faces37[] = {"Priya", "Ruiz", "Lena", "Theo", "Eli", "Nobody"};
enum Once37
{
	Things37 = 0,                                       // one for each of the ten
	Hello37 = TD::Story::Things, Sheets37, Hint37, Hint37b, Hint37c, All37, Said37, Flat37, Seen37, Cabbages37, On37, Shown37, Names37b, Live37, Told37
};

std::string Big(const char* Word)
{
	std::string S(Word);
	if (!S.empty()) { S[0] = static_cast<char>(std::toupper(static_cast<unsigned char>(S[0]))); }
	return S;
}
}  // namespace

const char* StepName(Step S) { return Names37[static_cast<int>(S)]; }
const char* Name(Face F) { return Faces37[static_cast<int>(F)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names37[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

int Standing(const Input& In)
{
	int N = 0;
	for (const TD::Story::Pair& P : In.Laid) { N += P.IsWhole() ? 1 : 0; }
	return N;
}

bool Mission::Once(int Bit)
{
	if (Has(Bit)) { return false; }
	Told |= 1ull << Bit;
	return true;
}

void Mission::Tell(std::initializer_list<Beat> More) { Beats.insert(Beats.end(), More.begin(), More.end()); }

void Mission::Enter(Step Next, std::vector<Cue>& Out)
{
	using K = CueKind;
	Now = Next;
	Clock = Quiet = 0.0;
	HelpIn = T.StartDelay;
	HelpFor.clear();
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	const auto At = [&Out](K Kind) { Cue C; C.Kind = Kind; Out.push_back(C); };
	switch (Next)
	{
	case Step::Visitor:
		Tell({{2.0, K::There, "M37_Hana_Hello", Step::Visitor}, {0.7, K::There, "M37_Ruiz_What", Step::Visitor}, {1.6, K::There, "M37_Moss_Me", Step::Visitor}, {1.2, K::There, "M37_Ruiz_Later", Step::Visitor},
			{1.0, K::There, "M37_Hana_Two", Step::Visitor}, {0.6, K::There, "M37_Theo_Dog", Step::Visitor}, {0.8, K::There, "M37_Hana_Lawyer", Step::Visitor}, {0.8, K::Sheets, "", Step::Visitor},
			{1.0, K::There, "M37_Hana_Drains", Step::Visitor}, {0.9, K::There, "M37_Hana_Knew", Step::Visitor}, {0.9, K::There, "M37_Hana_Hides", Step::Visitor}, {1.2, K::There, "M37_Hana_Rule", Step::Visitor}});
		break;
	case Step::Table: break;
	case Step::Face:
		Tell({{1.2, K::There, "M37_Hana_Face", Step::Face}, {1.4, K::There, "M37_Priya_Post", Step::Face}, {0.6, K::There, "M37_Ruiz_Uniform", Step::Face}, {0.8, K::There, "M37_Theo_Leg", Step::Face},
			{1.6, K::There, "M37_Lena_Found", Step::Face}, {1.4, K::There, "M37_Hana_Who", Step::Face}, {0.1, K::Faces, "", Step::Face}});
		break;
	case Step::Lamp: At(K::Light); Tell({{1.0, K::There, "M37_Hana_Hold", Step::Lamp}}); break;
	case Step::Stall: At(K::Later); Tell({{2.5, K::There, "M37_Okafor_Cabbages", Step::Stall}}); break;
	case Step::Answer: break;
	case Step::Done: At(K::Done); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Beats.clear();
	static const int Upto[] = {0, Hint37, Said37, Flat37, Cabbages37, Live37, Told37 + 1};
	Told = (1ull << Upto[static_cast<int>(Next)]) - 1ull;
	if (Next == Step::Table) { Told &= ~((1ull << Hello37) - 1ull); }          // nobody has said anything about any of them yet
	if (Next == Step::Table || Next == Step::Face) { Cue C; C.Kind = CueKind::Sheets; Out.push_back(C); }
	Wrong = Stood = 0;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Visitor: return Has(Sheets37) && bSilent;
	case Step::Table: return Has(All37) && bSilent;
	case Step::Face: return Has(Said37) && bSilent;
	case Step::Lamp: return Has(Seen37) && bSilent;
	case Step::Stall: return Has(Shown37) && bSilent;
	case Step::Answer: return Has(Told37) && bSilent && Quiet > 2.5;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Judge(const Input& In)
{
	using K = CueKind;
	const char* Says = "";
	switch (In.Was)
	{
	case Verdict::Stands:
	{
		static const char* const Good[] = {"M37_Hana_Stands", "M37_Hana_Stands2", "M37_Hana_Stands3"};
		Says = Good[(std::min)(Stood, 2)];
		++Stood;
		break;
	}
	case Verdict::Twice: Says = "M37_Hana_Twice"; break;
	case Verdict::SaysNothing: Says = "M37_Hana_Nothing"; break;
	case Verdict::Unreadable: Says = "M37_Hana_Read"; break;
	case Verdict::SameHand: Says = "M37_Hana_Same"; break;
	case Verdict::OnlyUs:
	{
		const auto IsHers = [](Thing Th) { return Th == Thing::Notebook || Th == Thing::Slate; };
		Says = IsHers(In.Try.A) && IsHers(In.Try.B) ? "M37_Hana_Her" : "M37_Hana_Us";
		break;
	}
	case Verdict::Missing: return;
	}
	Tell({{0.5, K::There, Says, Step::Table}});
	if (In.Was == Verdict::Stands) { return; }
	++Wrong;
	if (Wrong >= 3 && Once(Hint37)) { Tell({{0.8, K::There, "M37_Theo_Hint", Step::Table}}); }
	else if (Wrong >= 6)
	{
		// one sentence after the other, and never one that stands already
		static const char* const Hints[] = {"M37_Priya_Rock", "M37_Priya_Number", "M37_Priya_Permit"};
		static const int Bits[] = {Hint37b, Hint37c, Hello37};
		for (int I = 0; I < TD::Story::Sentences; ++I)
		{
			if (!In.Laid[I].IsWhole() && Once(Bits[I])) { Tell({{0.8, K::There, Hints[I], Step::Table}}); break; }
		}
	}
}

void Mission::Broadcast(const Input& In)
{
	using K = CueKind;
	static const char* const Lines[] = {"M37_Tv_Drains", "M37_Tv_Knew", "M37_Tv_Hides"};
	Tell({{1.0, K::Tv, "M37_Tv_Evening", Step::Stall}});
	for (int I = 0; I < TD::Story::Sentences; ++I)
	{
		Tell({{0.5, K::Tv, Lines[I], Step::Stall}});
		for (const Thing Th : {In.Laid[I].A, In.Laid[I].B})
		{
			if (Th == Thing::Count) { continue; }
			Tell({{0.4, K::Tv, "M37_Tv_" + Big(TD::Story::Name(Th)), Step::Stall}});
			if (Th == Thing::Names) { Tell({{0.9, K::There, "M37_Woman_Name", Step::Stall}}); }
		}
		if (I == 0) { Tell({{0.6, K::There, "M37_Man_Under", Step::Stall}}); }
	}
	Tell({{0.6, K::Tv, "M37_Tv_Face" + std::string(Name(In.Chosen == Face::Count ? Face::Priya : In.Chosen)), Step::Stall}, {0.6, K::Tv, "M37_Tv_Asked", Step::Stall}});
}

void Mission::Listen(const Input& In)
{
	using K = CueKind;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Visitor: if (bSilent && Clock > 1.0) { Once(Sheets37); } break;
	case Step::Table:
		if (In.Up != Thing::Count && Once(Things37 + static_cast<int>(In.Up)))
		{
			Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [](const Beat& B) { return B.Text.rfind("M37_Of_", 0) == 0; }), Beats.end());      // the last one he took up counts
			Tell({{0.3, K::There, "M37_Of_" + Big(TD::Story::Name(In.Up)), Step::Table}});
			Quiet = 0.0;
		}
		if (In.bTried) { Judge(In); }
		if (Standing(In) >= TD::Story::Sentences && Beats.empty() && Once(All37)) { Tell({{1.2, K::There, "M37_Hana_Loud", Step::Table}}); }
		break;
	case Step::Face:
		if (In.Chosen != Face::Count && Once(Said37))
		{
			Tell({{0.8, K::There, "M37_" + std::string(Name(In.Chosen)) + "_Me", Step::Face}, {1.0, K::There, "M37_Hana_Name", Step::Face}});
			if (In.Chosen == Face::Eli) { Beats[Beats.size() - 2].Kind = K::Say; }
		}
		break;
	case Step::Lamp:
		if (In.Seen <= 0.0 && Clock > 9.0 && bSilent && Once(Flat37)) { Tell({{0.0, K::There, "M37_Priya_Side", Step::Lamp}}); }
		if (In.Seen >= HoldFor && Once(Seen37))
		{
			Beats.clear();
			Tell({{0.2, K::There, "M37_Hana_There", Step::Lamp}, {1.6, K::There, "M37_Hana_Six", Step::Lamp}, {1.4, K::There, "M37_Moss_Mum", Step::Lamp}});
		}
		break;
	case Step::Stall:
		if (In.bThere && Once(Cabbages37)) { Tell({{0.6, K::There, "M37_Okafor_Loud", Step::Stall}}); }
		if (Has(Cabbages37) && bSilent && Once(On37)) { Broadcast(In); }
		else if (Has(On37) && bSilent && Quiet > 1.0) { Once(Shown37); }
		break;
	case Step::Answer:
		if (Once(Live37))
		{
			Tell({{0.8, K::Tv, "M37_Tv_Live", Step::Answer}, {0.6, K::Live, "", Step::Answer}, {1.0, K::Tv, "M37_Carrick_Understand", Step::Answer}, {0.9, K::Tv, "M37_Carrick_Hidden", Step::Answer},
				{0.7, K::Tv, "M37_Tv_Lake", Step::Answer}, {1.6, K::Tv, "M37_Carrick_Listened", Step::Answer}, {1.2, K::Tv, "M37_Carrick_Five", Step::Answer}, {1.4, K::Lamps, "", Step::Answer},
				{4.5, K::There, "M37_Theo_Told", Step::Answer}, {1.8, K::Say, "M37_Eli_Fill", Step::Answer}, {0.8, K::There, "M37_Priya_Fill", Step::Answer}, {1.4, K::There, "M37_Lena_Pumps", Step::Answer},
				{1.6, K::There, "M37_Ruiz_Days", Step::Answer}});
		}
		else if (bSilent) { Once(Told37); }
		break;
	case Step::Done: break;
	}
}

void Mission::Speak(double Dt, const Input& In, std::vector<Cue>& Out)
{
	Quiet = In.bSpoken ? 0.0 : Quiet + Dt;
	if (Beats.empty() || In.bSpoken || Quiet < Beats.front().Wait) { return; }
	Cue C;
	C.Kind = Beats.front().Kind;
	C.Text = Beats.front().Text;
	Beats.erase(Beats.begin());
	Out.push_back(C);
	Quiet = 0.0;
}

std::string Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Table: return Standing(In) < TD::Story::Sentences ? "Two things on every sheet, and not from the same hand" : "";
	case Step::Face: return In.Chosen == Face::Count ? "Who says it?" : "";
	case Step::Lamp: return In.Seen >= HoldFor ? "" : !In.bInLight ? "Into the light of her camera" : "Turn the stone until the lines can be seen, and hold it there";
	case Step::Stall: return In.bThere ? "" : "To Mr Okafor's stall";
	default: return "";
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Visitor, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(In);
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
		Listen(In);
	}
	if (Now == Step::Done || In.bBusy || !Beats.empty() || In.bSpoken) { return Out; }
	const std::string Want = Help(In);
	if (Want != HelpFor)
	{
		HelpFor = Want;
		HelpIn = (std::min)(HelpIn, T.StartDelay);
	}
	HelpIn -= Dt;
	if (HelpIn <= 0.0 && !Want.empty())
	{
		HelpIn = T.RemindEvery;
		Cue C;
		C.Text = Want;
		Out.push_back(C);
	}
	return Out;
}
}  // namespace TD::Mission::News37
