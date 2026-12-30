// THE DROP - mission 4.1 "Last Supplies", see the header.
#include "TDMission41.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission::Supplies41
{
namespace
{
const char* const Names41[] = {"empty", "lay", "send", "blind", "bell", "three", "four", "look", "five", "count", "men", "done"};
enum Once41
{
	Empty41 = 0, Kit41, Holds41, Backwards41, Sent41, Down41, When41, Struck41, Late41, Wire41, Rang41, Code41,
	Off41, Stop41, Wait41, Past41, Landed3, Loose3, Up3, Come4, Landed4, Loose4, Read4, Look4, Lit4, Nine4, Come5, Air5, Turn5, Over5, Landed5, Loose5, Count41, Pumps41, Three41, NotThree41, Answer41,
	Under41, Broke41                                                 // may be said in any of the loads
};
}  // namespace

const char* StepName(Step S) { return Names41[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names41[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

double Draught(double Since)
{
	constexpr double Out = 2.2;
	if (Since < 0.0) { return Out; }
	if (Since < StillFor) { return Out * (std::max)(0.0, 1.0 - Since / 1.5); }
	const double In = Since - StillFor;
	if (In < DrinksFor)
	{
		const double Swell = (std::min)(1.0, In / 3.0) * (std::min)(1.0, (DrinksFor - In) / 4.0);
		return -Swell * (8.0 + 2.2 * std::sin(1.3 * In) + 1.3 * std::sin(3.7 * In + 1.0));
	}
	const double After = In - DrinksFor;
	return After < SpentFor ? 0.0 : Out * (std::min)(1.0, (After - SpentFor) / 3.0);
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
	const auto At = [&Out](K Kind, const char* Text = "") { Cue C; C.Kind = Kind; C.Text = Text; Out.push_back(C); };
	switch (Next)
	{
	case Step::Empty:
		Tell({{2.5, K::There, "M41_Theo_Table", Step::Empty}, {1.0, K::There, "M41_Ruiz_Table", Step::Empty}, {1.2, K::There, "M41_Priya_Lake", Step::Empty}, {0.7, K::There, "M41_Lena_Logger", Step::Empty},
			{1.0, K::Say, "M41_Eli_Walk", Step::Empty}, {0.8, K::There, "M41_Lena_Walk", Step::Empty}, {0.4, K::Cup, "", Step::Empty}, {1.6, K::There, "M41_Lena_Draw", Step::Empty}, {1.0, K::Say, "M41_Eli_Far", Step::Empty},
			{0.6, K::There, "M41_Lena_Far", Step::Empty}, {0.8, K::There, "M41_Priya_Seen", Step::Empty}, {0.9, K::There, "M41_Lena_Seen", Step::Empty}, {1.4, K::There, "M41_Theo_Goes", Step::Empty},
			{0.8, K::There, "M41_Lena_Goes", Step::Empty}, {1.8, K::Say, "M41_Eli_Goes", Step::Empty}, {0.7, K::There, "M41_Lena_Habits", Step::Empty}, {1.2, K::There, "M41_Ruiz_Need", Step::Empty},
			{0.7, K::There, "M41_Lena_Need", Step::Empty}, {0.7, K::Say, "M41_Eli_Me", Step::Empty}, {0.7, K::There, "M41_Lena_Both", Step::Empty}});
		break;
	case Step::Lay:
		At(K::Kit);
		Tell({{0.8, K::There, "M41_Ruiz_Stuff", Step::Lay}, {0.6, K::There, "M41_Theo_Car", Step::Lay}, {1.0, K::There, "M41_Lena_Lay", Step::Lay}});
		break;
	case Step::Send:
		Tell({{1.2, K::There, "M41_Ruiz_Loads", Step::Send}, {0.8, K::There, "M41_Theo_String", Step::Send}, {0.8, K::Say, "M41_Eli_See", Step::Send}, {0.6, K::There, "M41_Theo_Onsetter", Step::Send},
			{0.6, K::Say, "M41_Eli_What", Step::Send}, {0.6, K::There, "M41_Theo_Banksman", Step::Send}, {1.6, K::Down, "", Step::Send}});
		break;
	case Step::Blind: Tell({{2.5, K::Say, "M41_Eli_Foot", Step::Blind}, {0.6, K::Radio, "M41_Ruiz_Lower", Step::Blind}, {0.5, K::Lets, "", Step::Blind}}); break;
	case Step::Bell: At(K::Handle); break;
	case Step::Three: break;
	case Step::Four: At(K::Rope, "4"); Tell({{0.8, K::Say, "M41_Eli_Quick", Step::Four}, {0.9, K::Radio, "M41_Ruiz_Quick", Step::Four}, {1.2, K::Radio, "M41_Ruiz_Mark", Step::Four}, {0.8, K::Radio, "M41_Theo_Push", Step::Four}}); break;
	case Step::Look: break;
	case Step::Five: At(K::Rope, "5"); Tell({{0.8, K::Radio, "M41_Ruiz_Steel", Step::Five}, {0.8, K::Radio, "M41_Theo_Valve", Step::Five}}); break;
	case Step::Count: Tell({{1.0, K::There, "M41_Lena_Count", Step::Count}}); break;
	case Step::Men:
		Tell({{2.5, K::Radio, "M41_Theo_Ring", Step::Men}, {0.8, K::Say, "M41_Eli_Yes", Step::Men}, {0.8, K::Radio, "M41_Theo_Men", Step::Men}, {0.8, K::Say, "M41_Eli_Men", Step::Men}, {1.0, K::Radio, "M41_Theo_Men2", Step::Men}});
		break;
	case Step::Done: At(K::Done); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Beats.clear();
	static const int Upto[] = {0, Kit41, Sent41, Down41, Late41, Off41, Come4, Look4, Come5, Count41, Three41, Under41};
	Told = (1ull << Upto[static_cast<int>(Next)]) - 1ull;
	Wrong = Hits = Falls = 0;
	Aired = -1.0;
	const auto At = [&Out](CueKind Kind) { Cue C; C.Kind = Kind; Out.push_back(C); };
	if (Next > Step::Bell) { At(CueKind::Handle); }
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Empty: return Has(Empty41) && bSilent;
	case Step::Lay: return Has(Holds41) && bSilent;
	case Step::Send: return Has(Sent41) && In.bAtFoot;
	case Step::Blind: return Has(Struck41) && bSilent && Quiet > 0.6;
	case Step::Bell: return Has(Code41) && bSilent;
	case Step::Three: return Has(Up3) && In.bUp && bSilent;
	case Step::Four: return Has(Read4) && bSilent;
	case Step::Look: return Has(Nine4) && In.bUp && bSilent;
	case Step::Five: return Has(Loose5) && bSilent;
	case Step::Count: return Has(Pumps41) && bSilent;
	case Step::Men: return Has(Answer41) && bSilent && Quiet > 5.0;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Judge(const Input& In)
{
	using K = CueKind;
	const Dive::Passage P;
	if (In.Laid.Weighs() <= 0.0) { Tell({{0.4, K::There, "M41_Lena_Nothing", Step::Lay}}); return; }
	const Dive::Verdict V = Dive::Judge(P, In.Laid);
	if (V.bOk)
	{
		if (!Once(Holds41)) { return; }
		Tell({{1.4, K::There, "M41_Lena_Holds", Step::Lay}, {0.7, K::Say, "M41_Eli_Both", Step::Lay}, {0.8, K::There, "M41_Lena_Holds2", Step::Lay}});
		if (In.Laid.Weighs() > 1.35 * Dive::Least(P).Weighs()) { Tell({{0.9, K::There, "M41_Ruiz_Heavy", Step::Lay}, {0.6, K::There, "M41_Theo_Heavy", Step::Lay}}); }
		return;
	}
	std::string Says = V.Lacks;
	const bool bGas = Says == "M41_Lacks_Gas";
	if (bGas) { Says += V.Out <= 0.0 ? "None" : V.Out > 0.7 * P.LengthM ? "Nearly" : ""; }
	Tell({{0.7, K::There, Says, Step::Lay}});
	++Wrong;
	if (Wrong >= 3 && Once(Backwards41)) { Tell({{0.8, K::There, "M41_Theo_Backwards", Step::Lay}}); }
	else if (Wrong >= 5) { Tell({{0.7, K::There, "M41_Hint_" + V.Lacks.substr(std::string("M41_Lacks_").size()), Step::Lay}}); }
}

// It has come to stand on a timber, or has fallen off one.
void Mission::Mishap(const Input& In)
{
	using K = CueKind;
	if (In.bStruck)
	{
		++Hits;
		if (Hits == 1) { Tell({{0.5, K::Radio, "M41_Ruiz_Slack", Now}, {0.3, K::Radio, "M41_Theo_Slack", Now}}); }
		else if (Hits == 2) { Tell({{0.5, K::Radio, "M41_Ruiz_Slack2", Now}}); }
		else if (Hits % 3 == 0) { Tell({{0.5, K::Radio, "M41_Theo_Slack3", Now}}); }
	}
	if (In.bTipped)
	{
		++Falls;
		if (Falls == 1) { Tell({{0.6, K::Radio, "M41_Ruiz_Fell", Now}, {0.5, K::Say, "M41_Eli_Fell", Now}}); }
		if (Now != Step::Three && Once(Broke41)) { Tell({{0.8, K::There, "M41_Lena_Broke", Now}}); }
	}
}

void Mission::Listen(const Input& In)
{
	using K = CueKind;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	const bool bLoads = Now == Step::Three || Now == Step::Four || Now == Step::Five;
	if (bLoads) { Mishap(In); }
	if (bLoads && In.bUnder && In.Depth > 96.0 && Once(Under41)) { Tell({{0.0, K::There, "M41_Priya_Under", Now}}); }
	switch (Now)
	{
	case Step::Empty: if (bSilent && Clock > 1.0) { Once(Empty41); } break;
	case Step::Lay: if (In.bAsked && !Has(Holds41)) { Judge(In); } break;
	case Step::Send: if (bSilent && Clock > 1.0) { Once(Sent41); } break;
	case Step::Blind:
		if (In.Depth > 90.7 && Once(When41)) { Tell({{0.0, K::Say, "M41_Eli_When", Step::Blind}, {0.3, K::Radio, "M41_Moss_Relay", Step::Blind}}); }
		if (In.bStruck && Once(Struck41))
		{
			Tell({{0.6, K::Radio, "M41_Ruiz_What", Step::Bell}, {0.6, K::Say, "M41_Eli_Timber", Step::Bell}, {0.7, K::Radio, "M41_Theo_Late", Step::Bell}, {0.6, K::Radio, "M41_Theo_Boy", Step::Bell}});
		}
		break;
	case Step::Bell:
		if ((In.bNearWire || Clock > 14.0) && !In.bPulled && bSilent && Once(Wire41)) { Tell({{0.2, K::Say, "M41_Eli_Wire", Step::Bell}, {0.4, K::Radio, "M41_Theo_Pull", Step::Bell}}); }
		if (In.bPulled && Once(Rang41))
		{
			Once(Wire41);
			Beats.clear();
			Tell({{1.5, K::Radio, "M41_Ruiz_Bell", Step::Bell}, {0.8, K::Radio, "M41_Moss_Bell", Step::Bell}, {0.8, K::Radio, "M41_Theo_Never", Step::Bell}, {0.6, K::Radio, "M41_Moss_Got", Step::Bell},
				{1.0, K::Radio, "M41_Theo_Code", Step::Bell}, {0.7, K::Say, "M41_Eli_Three", Step::Bell}, {0.7, K::Radio, "M41_Theo_Three", Step::Bell}});
		}
		else if (Has(Rang41) && bSilent) { Once(Code41); }
		break;
	case Step::Three:
		if (Once(Off41)) { Tell({{0.4, K::Radio, "M41_Theo_Off", Step::Three}}); }
		if (In.bLifted && !Has(Landed3) && Once(Stop41)) { Tell({{0.6, K::Radio, "M41_Theo_Stop", Step::Three}}); }
		if (Has(Stop41) && In.bFree && !In.bStands && !Has(Past41) && Once(Wait41)) { Tell({{0.6, K::Radio, "M41_Theo_Wait", Step::Three}}); }
		if (In.bPassed && Once(Past41)) { Tell({{0.2, K::Say, "M41_Eli_Past", Step::Three}}); }
		if (In.bLanded && Once(Landed3)) { Tell({{0.4, K::Say, "M41_Eli_Down", Step::Three}}); }
		if (In.bLoose && Once(Loose3)) { Tell({{0.5, K::There, "M41_Lena_Soup", Step::Three}}); }
		if (Has(Loose3) && In.Rang == 1 && Once(Up3)) { Tell({{0.6, K::Radio, "M41_Ruiz_Up", Step::Three}}); }
		break;
	case Step::Four:
		if (In.bLanded) { Once(Landed4); }
		if (In.bLoose && Once(Loose4)) { Tell({{0.7, K::There, "M41_Lena_Packed", Step::Four}, {0.1, K::Tin, "", Step::Four}}); }
		if (In.bRead && Once(Read4)) { Tell({{0.8, K::Say, "M41_Eli_Tin", Step::Four}, {1.0, K::Say, "M41_Eli_Who", Step::Four}, {1.8, K::Radio, "M41_Ruiz_Look", Step::Four}}); }
		break;
	case Step::Look:
		if ((In.bLooksUp || Clock > 16.0) && Once(Look4)) { Tell({{0.6, K::Lamps, "", Step::Look}}); }
		if (In.bLit && Once(Lit4))
		{
			Tell({{0.8, K::Say, "M41_Eli_Count", Step::Look}, {1.0, K::Radio, "M41_Ruiz_Nine", Step::Look}, {0.8, K::Radio, "M41_Cobb_Home", Step::Look}, {1.0, K::Radio, "M41_Ruiz_Job", Step::Look},
				{0.7, K::Radio, "M41_Cobb_Bell", Step::Look}, {0.9, K::Radio, "M41_Theo_Sandwich", Step::Look}, {0.6, K::Clears, "", Step::Look}});
		}
		else if (Has(Lit4) && bSilent) { Once(Nine4); }
		break;
	case Step::Five:
		if (In.bPassed && Once(Air5)) { Aired = 0.0; Tell({{0.0, K::Air, "", Step::Five}, {1.2, K::There, "M41_Priya_Air", Step::Five}}); }
		if (Aired > StillFor + 1.5 && Once(Turn5)) { Tell({{0.0, K::There, "M41_Priya_Turn", Step::Five}, {0.4, K::Radio, "M41_Moss_Organ", Step::Five}, {0.6, K::Say, "M41_Eli_Swing", Step::Five}, {0.4, K::Radio, "M41_Theo_Hold", Step::Five}}); }
		if (Aired > StillFor + DrinksFor + 1.0 && !In.bLoose && Once(Over5)) { Tell({{0.4, K::There, "M41_Priya_Over", Step::Five}}); }
		if (In.bLanded && Once(Landed5)) { Tell({{0.4, K::Say, "M41_Eli_Last", Step::Five}}); }
		if (In.bLoose) { Once(Loose5); }
		break;
	case Step::Count:
		if (bSilent && Clock > 2.0 && Once(Count41))
		{
			const Dive::Passage P;
			const bool bAll = In.Comes.Weighs() >= In.Laid.Weighs() - 1.0e-6;
			if (bAll) { Tell({{1.6, K::There, "M41_Lena_All", Step::Count}}); }
			else if (Dive::Judge(P, In.Comes).bOk) { Tell({{1.6, K::There, "M41_Lena_Enough", Step::Count}}); }
			else { Tell({{1.6, K::There, "M41_Lena_Short", Step::Count}, {0.8, K::Radio, "M41_Cobb_More", Step::Count}}); }
			Tell({{1.6, K::Say, "M41_Eli_Rain", Step::Count}, {0.8, K::There, "M41_Priya_Pumps", Step::Count}, {1.0, K::There, "M41_Lena_Days", Step::Count}});
		}
		else if (Has(Count41) && bSilent) { Once(Pumps41); }
		break;
	case Step::Men:
		if (bSilent && Clock > 3.0) { Once(Three41); }
		if (In.Rang == 3 && Once(Answer41)) { Once(Three41); Beats.clear(); Tell({{2.4, K::Answer, "", Step::Men}}); }
		else if (In.Rang > 0 && In.Rang < 3 && !Has(Answer41) && bSilent && Once(NotThree41)) { Tell({{0.5, K::Radio, "M41_Theo_NotThree", Step::Men}}); }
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
	const auto Load = [&In](bool bLoosens) -> std::string
	{
		if (In.bLoose) { return bLoosens ? "One ring, and the rope goes up" : ""; }
		if (In.Depth >= 118.0 - 1.0e-3) { return "Unhook it"; }
		if (In.bStands) { return "It stands on a timber. One ring stops them, one more brings it up. {ring} rings, wherever you look"; }
		return In.bFree ? "Two rings let it down. Not while there is a timber under it" : "";
	};
	switch (Now)
	{
	case Step::Lay: return Has(Holds41) ? "" : "Lay on the sheet what brings two people back, then ask Lena";
	case Step::Bell: return Has(Rang41) ? "" : "There's a wire on the wall, with a handle";
	case Step::Three: return Load(true);
	case Step::Four: return Has(Loose4) ? (Has(Read4) ? "" : "Look at the tin") : Load(false);
	case Step::Look: return Has(Look4) ? "" : "Look up the shaft";
	case Step::Five: return Load(false);
	case Step::Men: return Has(Answer41) ? "" : "Three rings";
	default: return "";
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Empty, Out);
	}
	Clock += Dt;
	if (Aired >= 0.0) { Aired += Dt; }
	Speak(Dt, In, Out);
	Listen(In);
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
		Input Quietly = In;                  // what has just happened belonged to the step before
		Quietly.bAsked = Quietly.bPulled = Quietly.bStruck = Quietly.bTipped = Quietly.bLifted = Quietly.bPassed = Quietly.bLanded = false;
		Quietly.Rang = 0;
		if (Now == Step::Four || Now == Step::Five) { Quietly.bLoose = Quietly.bUp = Quietly.bRead = false; }
		Listen(Quietly);
		if (Now == Step::Four || Now == Step::Five) { break; }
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
}  // namespace TD::Mission::Supplies41
